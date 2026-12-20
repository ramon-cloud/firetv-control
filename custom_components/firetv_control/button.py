"""Button platform for Fire TV Control."""

from __future__ import annotations

import logging
import os
from datetime import datetime
from typing import Awaitable, Callable

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_HOST, KEYCODES
from .coordinator import FireTvCoordinator
from .entity import FireTvEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: FireTvCoordinator = hass.data["firetv_control"][
        entry.entry_id
    ]["coordinator"]

    async def _home() -> None:
        await coordinator.client.press_key(KEYCODES["home"])

    async def _screensaver() -> None:
        await coordinator.client.shell(
            "am startservice -n "
            "com.amazon.ftv.screensaver/.app.services.ScreensaverService"
        )

    async def _screenshot() -> None:
        data = await coordinator.client.screenshot()
        host = entry.data.get(CONF_HOST, "firetv")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        directory = hass.config.path("www", "firetv")
        path = os.path.join(directory, f"{host}_{stamp}.png")
        os.makedirs(directory, exist_ok=True)
        await hass.async_add_executor_job(_write_file, path, data)
        _LOGGER.info("Screenshot saved to %s", path)

    async def _restore_dev_mode() -> None:
        await coordinator.client.restore_developer_mode()
        _LOGGER.info("Developer mode restored on Fire TV")
        await coordinator.async_request_refresh()

    async_add_entities(
        [
            FireTvButton(
                coordinator,
                entry,
                "Startseite",
                "button_home",
                "mdi:home",
                _home,
            ),
            FireTvButton(
                coordinator,
                entry,
                "Bildschirmschoner",
                "button_screensaver",
                "mdi:image-multiple-outline",
                _screensaver,
            ),
            FireTvButton(
                coordinator,
                entry,
                "Screenshot",
                "button_screenshot",
                "mdi:camera",
                _screenshot,
            ),
            FireTvButton(
                coordinator,
                entry,
                "Entwicklermodus wiederherstellen",
                "button_restore_dev_mode",
                "mdi:bug-check",
                _restore_dev_mode,
            ),
        ]
    )


def _write_file(path: str, data: bytes) -> None:
    with open(path, "wb") as handle:
        handle.write(data)


class FireTvButton(FireTvEntity, ButtonEntity):
    """Simple action button."""

    def __init__(
        self,
        coordinator: FireTvCoordinator,
        entry: ConfigEntry,
        name: str,
        unique_suffix: str,
        icon: str,
        action: Callable[[], Awaitable[None]],
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{entry.entry_id}_{unique_suffix}"
        self._action = action

    async def async_press(self) -> None:
        await self._action()
