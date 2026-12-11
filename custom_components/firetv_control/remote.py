"""Remote platform for Fire TV Control."""

from __future__ import annotations

import logging
from collections.abc import Iterable
from typing import Any

from homeassistant.components.remote import RemoteEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import KEYCODES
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
    async_add_entities([FireTvRemote(coordinator, entry)])


class FireTvRemote(FireTvEntity, RemoteEntity):
    """Fire TV remote control."""

    _attr_name = "Fernbedienung"
    _attr_icon = "mdi:remote-tv"
    _attr_supported_features = 0

    def __init__(
        self, coordinator: FireTvCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_remote"

    @property
    def is_on(self) -> bool:
        data = self.coordinator.data or {}
        return bool(data.get("power_on"))

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._client.press_key(KEYCODES["wake"])
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._client.press_key(KEYCODES["sleep"])
        await self.coordinator.async_request_refresh()

    async def async_send_command(
        self, command: Iterable[str], **kwargs: Any
    ) -> None:
        for item in command:
            key = str(item).strip().lower()
            code = KEYCODES.get(key)
            if code is None:
                if key.isdigit():
                    code = int(key)
                else:
                    _LOGGER.warning("Unknown remote command: %s", item)
                    continue
            await self._client.press_key(code)
        await self.coordinator.async_request_refresh()
