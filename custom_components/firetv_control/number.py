"""Number platform for Fire TV Control (timeouts)."""

from __future__ import annotations

import logging

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import MS_PER_MINUTE, NEVER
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
    async_add_entities(
        [
            FireTvTimeoutNumber(
                coordinator,
                entry,
                namespace="secure",
                key="sleep_timeout",
                name="Auto-Off-Timeout",
                icon="mdi:power-sleep",
                unique_suffix="sleep_timeout",
                status_key="sleep_timeout",
            ),
            FireTvTimeoutNumber(
                coordinator,
                entry,
                namespace="system",
                key="screen_off_timeout",
                name="Bildschirm aus nach",
                icon="mdi:monitor-off",
                unique_suffix="screen_off_timeout",
                status_key="screen_off_timeout",
            ),
        ]
    )


class FireTvTimeoutNumber(FireTvEntity, NumberEntity):
    """Minutes until standby / screen off. 0 = never."""

    _attr_native_min_value = 0
    _attr_native_max_value = 1440
    _attr_native_step = 5
    _attr_native_unit_of_measurement = "min"
    _attr_mode = NumberMode.BOX

    def __init__(
        self,
        coordinator: FireTvCoordinator,
        entry: ConfigEntry,
        namespace: str,
        key: str,
        name: str,
        icon: str,
        unique_suffix: str,
        status_key: str,
    ) -> None:
        super().__init__(coordinator, entry)
        self._namespace = namespace
        self._key = key
        self._status_key = status_key
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{entry.entry_id}_{unique_suffix}"

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        if not data:
            return None
        value = data.get(self._status_key)
        if value is None:
            return None
        if value == NEVER:
            return 0
        return round(value / MS_PER_MINUTE)

    async def async_set_native_value(self, value: float) -> None:
        minutes = int(value)
        raw = NEVER if minutes <= 0 else minutes * MS_PER_MINUTE
        await self._client.set_setting(self._namespace, self._key, raw)
        await self.coordinator.async_request_refresh()
