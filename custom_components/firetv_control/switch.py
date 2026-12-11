"""Switch platform for Fire TV Control (automatic power off)."""

from __future__ import annotations

import logging

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DEFAULT_AUTO_OFF_MINUTES, MS_PER_MINUTE, NEVER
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
    async_add_entities([FireTvAutoOffSwitch(coordinator, entry)])


class FireTvAutoOffSwitch(FireTvEntity, SwitchEntity):
    """Enable/disable the automatic power off (sleep timeout)."""

    _attr_name = "Automatisches Ausschalten"
    _attr_icon = "mdi:timer"

    def __init__(
        self, coordinator: FireTvCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_auto_off"

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        if not data:
            return None
        sleep = data.get("sleep_timeout")
        if sleep is None:
            return None
        return sleep not in (NEVER, 0)

    async def async_turn_on(self, **kwargs) -> None:
        value = DEFAULT_AUTO_OFF_MINUTES * MS_PER_MINUTE
        await self._client.set_setting("system", "screen_off_timeout", value)
        await self._client.set_setting("secure", "sleep_timeout", value)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs) -> None:
        await self._client.set_setting("system", "screen_off_timeout", NEVER)
        await self._client.set_setting("secure", "sleep_timeout", NEVER)
        await self.coordinator.async_request_refresh()
