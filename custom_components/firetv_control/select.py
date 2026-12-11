"""Select platform for Fire TV Control (App and channel selection)."""

from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import FireTvCoordinator
from .entity import FireTvEntity
from .utils import apps_from_options, channels_from_options

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: FireTvCoordinator = hass.data["firetv_control"][
        entry.entry_id
    ]["coordinator"]
    async_add_entities(
        [
            FireTvAppSelect(coordinator, entry),
            FireTvChannelSelect(coordinator, entry),
        ]
    )


async def _start_target(client, target: str) -> None:
    package, _, uri = target.partition("|")
    if package.strip():
        await client.launch_app(package.strip())
    if uri.strip():
        await client.launch_uri(uri.strip())


class FireTvAppSelect(FireTvEntity, SelectEntity):
    """Start an app on the Fire TV."""

    _attr_name = "Start-App"
    _attr_icon = "mdi:apps"

    def __init__(
        self, coordinator: FireTvCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_app_select"

    @property
    def options(self) -> list[str]:
        return list(apps_from_options(self._entry.options))

    @property
    def current_option(self) -> str | None:
        package = (self.coordinator.data or {}).get("app_package")
        if not package:
            return None
        for name, target in apps_from_options(self._entry.options).items():
            if target.split("|")[0] == package:
                return name
        return None

    async def async_select_option(self, option: str) -> None:
        target = apps_from_options(self._entry.options).get(option)
        if not target:
            return
        await _start_target(self._client, target)
        await self.coordinator.async_request_refresh()


class FireTvChannelSelect(FireTvEntity, SelectEntity):
    """Pick a channel/app from the configured list."""

    _attr_name = "Sender"
    _attr_icon = "mdi:television-classic"

    def __init__(
        self, coordinator: FireTvCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_channel_select"
        self._current: str | None = None

    @property
    def options(self) -> list[str]:
        return list(channels_from_options(self._entry.options))

    @property
    def current_option(self) -> str | None:
        return self._current

    async def async_select_option(self, option: str) -> None:
        target = channels_from_options(self._entry.options).get(option)
        if not target:
            return
        await _start_target(self._client, target)
        self._current = option
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
