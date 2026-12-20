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
from .const import (
    CONF_DEV_MODE_GUARD,
    CONF_SCAN_INTERVAL,
    DEFAULT_DEV_MODE_GUARD,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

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
        self._last_boot_completed: bool | None = None
        self._restore_attempts = 0

    @property
    def dev_mode_guard(self) -> bool:
        """Whether the developer mode should be restored automatically."""
        return bool(
            (self.config_entry.options or {}).get(
                CONF_DEV_MODE_GUARD, DEFAULT_DEV_MODE_GUARD
            )
        )

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            if self.model is None:
                self.model = await self.client.get_model()
            data = await self.client.get_status()
        except FireTvAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FireTvConnectionError as err:
            raise UpdateFailed(str(err)) from err
        except FireTvError as err:
            raise UpdateFailed(str(err)) from err
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Unexpected error: {err}") from err

        await self._check_developer_mode(data)
        return data

    async def _check_developer_mode(self, data: dict[str, Any]) -> None:
        """Re-enable ADB / developer mode after a reboot or a reset."""
        if not self.dev_mode_guard:
            self._restore_attempts = 0
            return

        boot_now = data.get("boot_completed", True)
        previous = self._last_boot_completed
        self._last_boot_completed = boot_now

        if previous is True and not boot_now:
            _LOGGER.info("Fire TV reboot detected")
            self._restore_attempts = 0
            return
        if not boot_now:
            return

        if not data.get("dev_mode_enabled"):
            if self._restore_attempts >= 3:
                _LOGGER.warning(
                    "Developer mode still off after %s attempts",
                    self._restore_attempts,
                )
                return
            self._restore_attempts += 1
            _LOGGER.info(
                "Developer mode is off - restoring (%s/3)",
                self._restore_attempts,
            )
            try:
                await self.client.restore_developer_mode()
            except FireTvError as err:
                _LOGGER.warning("Could not restore developer mode: %s", err)
            return

        self._restore_attempts = 0
