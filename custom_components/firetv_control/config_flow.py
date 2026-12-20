"""Config and options flow for Fire TV Control."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback

from .adb import FireTvAuthError, FireTvClient, FireTvConnectionError
from .const import (
    CONF_ADBKEY,
    CONF_APPS,
    CONF_CHANNELS,
    CONF_DEV_MODE_GUARD,
    CONF_HOST,
    CONF_NAME,
    CONF_PORT,
    CONF_SCAN_INTERVAL,
    DEFAULT_ADBKEY,
    DEFAULT_APPS,
    DEFAULT_CHANNELS,
    DEFAULT_DEV_MODE_GUARD,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _apps_text() -> str:
    return "\n".join(f"{name}={pkg}" for name, pkg in DEFAULT_APPS.items())


def _channels_text() -> str:
    return "\n".join(f"{name}={pkg}" for name, pkg in DEFAULT_CHANNELS.items())


class FireTvConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            client = FireTvClient(
                host,
                int(user_input.get(CONF_PORT, DEFAULT_PORT)),
                user_input.get(CONF_ADBKEY, DEFAULT_ADBKEY),
            )
            try:
                await client.connect()
                model = await client.get_model()
            except FireTvAuthError:
                errors["base"] = "auth"
            except FireTvConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected error during setup")
                errors["base"] = "unknown"
            else:
                await client.close()
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
                name = user_input.get(CONF_NAME) or f"Fire TV {model or host}"
                return self.async_create_entry(
                    title=name,
                    data={
                        CONF_HOST: host,
                        CONF_PORT: int(user_input.get(CONF_PORT, DEFAULT_PORT)),
                        CONF_NAME: name,
                        CONF_ADBKEY: user_input.get(
                            CONF_ADBKEY, DEFAULT_ADBKEY
                        ),
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST): str,
                vol.Optional(CONF_PORT, default=DEFAULT_PORT): vol.All(
                    int, vol.Range(min=1, max=65535)
                ),
                vol.Optional(CONF_NAME): str,
                vol.Optional(CONF_ADBKEY, default=DEFAULT_ADBKEY): str,
            }
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self.hass.config_entries.async_get_entry(
            self.context["entry_id"]
        )
        assert entry is not None
        if user_input is not None:
            client = FireTvClient(
                entry.data[CONF_HOST],
                entry.data.get(CONF_PORT, DEFAULT_PORT),
                entry.data.get(CONF_ADBKEY, DEFAULT_ADBKEY),
            )
            try:
                await client.connect()
                await client.close()
            except (FireTvAuthError, FireTvConnectionError):
                errors["base"] = "auth"
            else:
                self.hass.config_entries.async_update_entry(
                    entry, data=entry.data
                )
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> OptionsFlow:
        return FireTvOptionsFlow()


class FireTvOptionsFlow(OptionsFlow):
    """Options: polling interval, app and channel lists."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = self.config_entry.options
        schema = vol.Schema(
            {
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=options.get(
                        CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                    ),
                ): vol.All(int, vol.Range(min=5, max=600)),
                vol.Optional(
                    CONF_APPS,
                    default=options.get(CONF_APPS, _apps_text()),
                ): str,
                vol.Optional(
                    CONF_CHANNELS,
                    default=options.get(CONF_CHANNELS, _channels_text()),
                ): str,
                vol.Optional(
                    CONF_DEV_MODE_GUARD,
                    default=options.get(
                        CONF_DEV_MODE_GUARD, DEFAULT_DEV_MODE_GUARD
                    ),
                ): bool,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
