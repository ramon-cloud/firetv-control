"""Sensor platform for Fire TV Control."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import PLAYBACK_STATES
from .coordinator import FireTvCoordinator
from .entity import FireTvEntity
from .utils import apps_from_options

_LOGGER = logging.getLogger(__name__)

_PLAY_LABELS = {
    "playing": "Spielt",
    "paused": "Pausiert",
    "buffering": "Puffert",
    "stopped": "Gestoppt",
    "idle": "Keine Wiedergabe",
    "error": "Fehler",
}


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
            FireTvSensor(
                coordinator,
                entry,
                "Aktuelle App",
                "app",
                "mdi:application-outline",
                lambda c: _app_name(c),
            ),
            FireTvSensor(
                coordinator,
                entry,
                "Wiedergabe",
                "playback",
                "mdi:play-pause",
                lambda c: _playback_label(c),
            ),
            FireTvSensor(
                coordinator,
                entry,
                "Zustand",
                "power",
                "mdi:power",
                lambda c: _power_label(c),
            ),
            FireTvSensor(
                coordinator,
                entry,
                "Modell",
                "model",
                "mdi:information-outline",
                lambda c: c.model,
            ),
            FireTvSensor(
                coordinator,
                entry,
                "Entwicklermodus",
                "developer_mode",
                "mdi:bug-outline",
                lambda c: _dev_mode_label(c),
            ),
        ]
    )


def _dev_mode_label(coordinator: FireTvCoordinator) -> str | None:
    data = coordinator.data
    if not data:
        return None
    return "An" if data.get("dev_mode_enabled") else "Aus"


def _app_name(coordinator: FireTvCoordinator) -> str | None:
    package = (coordinator.data or {}).get("app_package")
    if not package:
        return None
    apps = apps_from_options(coordinator.config_entry.options)
    for name, target in apps.items():
        if target.split("|")[0] == package:
            return name
    return package


def _playback_label(coordinator: FireTvCoordinator) -> str:
    data = coordinator.data or {}
    if not data.get("power_on"):
        return "Aus"
    state = data.get("playback_state")
    if state is None:
        return "Unbekannt"
    return _PLAY_LABELS.get(PLAYBACK_STATES.get(int(state), "idle"), "Unbekannt")


def _power_label(coordinator: FireTvCoordinator) -> str:
    data = coordinator.data or {}
    if not data.get("power_on"):
        return "Standby"
    return "An"


class FireTvSensor(FireTvEntity, SensorEntity):
    """Generic value sensor."""

    def __init__(
        self,
        coordinator: FireTvCoordinator,
        entry: ConfigEntry,
        name: str,
        unique_suffix: str,
        icon: str,
        value_fn: Callable[[FireTvCoordinator], Any],
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{entry.entry_id}_{unique_suffix}"
        self._value_fn = value_fn

    @property
    def native_value(self) -> Any:
        return self._value_fn(self.coordinator)
