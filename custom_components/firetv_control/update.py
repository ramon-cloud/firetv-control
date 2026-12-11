"""Update entity backed by GitLab releases."""

from __future__ import annotations

import logging
import os
import shutil
import tarfile
import tempfile

import aiohttp
from homeassistant.components.update import UpdateEntity, UpdateEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    GITLAB_BASE,
    GITLAB_PROJECT_ENC,
    GITLAB_PROJECT_PATH,
    RELEASES_URL,
    VERSION,
)
from .coordinator import FireTvCoordinator
from .entity import FireTvEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: FireTvCoordinator = hass.data[DOMAIN][entry.entry_id][
        "coordinator"
    ]
    async_add_entities([FireTvUpdateEntity(coordinator, entry)])


def _version_tuple(value: str) -> tuple[int, ...]:
    parts: list[int] = []
    for chunk in value.lstrip("v").replace("-", ".").split("."):
        digits = "".join(ch for ch in chunk if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


class FireTvUpdateEntity(FireTvEntity, UpdateEntity):
    """Check GitLab releases for a newer version."""

    _attr_name = "Integration"
    _attr_title = "Fire TV Control"
    _attr_supported_features = UpdateEntityFeature.INSTALL

    def __init__(
        self, coordinator: FireTvCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_update"
        self._attr_installed_version = VERSION
        self._attr_latest_version = VERSION
        self._attr_release_url = f"{GITLAB_BASE}/{GITLAB_PROJECT_PATH}"
        self._release_notes: str | None = None
        self._latest_tag: str | None = None

    async def async_update(self) -> None:
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(RELEASES_URL, timeout=20) as resp:
                if resp.status != 200:
                    _LOGGER.debug("Release check failed: HTTP %s", resp.status)
                    return
                releases = await resp.json()
        except (aiohttp.ClientError, TimeoutError) as err:
            _LOGGER.debug("Release check error: %s", err)
            return

        newest: tuple[tuple[int, ...], dict] | None = None
        for release in releases:
            tag = release.get("tag_name") or ""
            if not tag or release.get("upcoming_release"):
                continue
            parsed = _version_tuple(tag)
            if newest is None or parsed > newest[0]:
                newest = (parsed, release)
        if newest is None:
            return

        tag = newest[1]["tag_name"]
        description = newest[1].get("description") or ""
        if _version_tuple(tag) > _version_tuple(VERSION):
            self._attr_latest_version = tag.lstrip("v")
            self._release_notes = description
            self._latest_tag = tag
            self._attr_release_url = newest[1].get(
                "_links", {}
            ).get("self", self._attr_release_url)
        else:
            self._attr_latest_version = VERSION

    async def async_release_notes(self) -> str | None:
        return self._release_notes

    async def async_install(
        self, version: str | None, backup: bool, **kwargs
    ) -> None:
        tag = self._latest_tag or f"v{version}"
        url = (
            f"{GITLAB_BASE}/api/v4/projects/{GITLAB_PROJECT_ENC}"
            f"/repository/archive.tar.gz?sha={tag}"
        )
        session = async_get_clientsession(self.hass)
        async with session.get(url, timeout=120) as resp:
            resp.raise_for_status()
            payload = await resp.read()

        target = self.hass.config.path("custom_components", DOMAIN)
        await self.hass.async_add_executor_job(
            _extract, payload, target, DOMAIN
        )
        _LOGGER.warning(
            "Fire TV Control %s installed - Home Assistant restart required",
            tag,
        )
        await self.coordinator.async_request_refresh()


def _extract(payload: bytes, target: str, domain: str) -> None:
    """Extract custom_components/<domain> from the archive into target."""
    with tempfile.TemporaryDirectory() as tmp:
        archive = os.path.join(tmp, "release.tar.gz")
        with open(archive, "wb") as handle:
            handle.write(payload)
        with tarfile.open(archive, "r:gz") as tar:
            tar.extractall(tmp, filter="data")
        source = None
        for root, dirs, _files in os.walk(tmp):
            if os.path.basename(root) == domain and "manifest.json" in os.listdir(root):
                source = root
                break
        if not source:
            raise RuntimeError("Integration not found in archive")
        for name in os.listdir(source):
            src = os.path.join(source, name)
            dst = os.path.join(target, name)
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)
