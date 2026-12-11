"""Data update coordinator for Fire TV Control."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .adb import FireTvAuthError, FireTvClient, FireTvConnectionError, FireTvError
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class FireTvCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Poll the Fire TV state."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: FireTvClient
    ) -> None:
        interval = int(
            entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        )
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(seconds=interval),
        )
        self.client = client
        self.model: str | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            if self.model is None:
                self.model = await self.client.get_model()
            return await self.client.get_status()
        except FireTvAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FireTvConnectionError as err:
            raise UpdateFailed(str(err)) from err
        except FireTvError as err:
            raise UpdateFailed(str(err)) from err
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Unexpected error: {err}") from err
