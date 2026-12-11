"""Base entity for Fire TV Control."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .adb import FireTvClient
from .const import CONF_HOST, CONF_NAME, CONF_PORT, DOMAIN
from .coordinator import FireTvCoordinator


class FireTvEntity(CoordinatorEntity[FireTvCoordinator]):
    """Common base for all Fire TV entities."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: FireTvCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._client: FireTvClient = coordinator.client
        host = entry.data[CONF_HOST]
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.data.get(CONF_NAME) or f"Fire TV {host}",
            manufacturer="Amazon",
            model=coordinator.model or "Fire TV",
            configuration_url=(
                f"http://{host}:{entry.data.get(CONF_PORT, 5555)}/"
            ),
        )
