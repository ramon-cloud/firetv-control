"""Services for Fire TV Control."""

from __future__ import annotations

import base64
import logging
import os
from datetime import datetime
from typing import Any

import voluptuous as vol

from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
)
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er

from .adb import FireTvClient, FireTvError
from .const import DOMAIN, KEYCODES, MS_PER_MINUTE, NEVER
from .utils import channels_from_options

_LOGGER = logging.getLogger(__name__)

SERVICE_SEND_KEY = "send_key"
SERVICE_LAUNCH_APP = "launch_app"
SERVICE_LAUNCH_URI = "launch_uri"
SERVICE_SELECT_CHANNEL = "select_channel"
SERVICE_SET_AUTO_OFF = "set_auto_off"
SERVICE_SCREENSHOT = "screenshot"
SERVICE_SHELL = "shell"
SERVICE_RESTORE_DEVELOPER_MODE = "restore_developer_mode"

ATTR_ENTITY_ID = "entity_id"

SCHEMA_TARGET = {vol.Optional(ATTR_ENTITY_ID): cv.entity_id}


def _resolve(
    hass: HomeAssistant, call: ServiceCall
) -> tuple[FireTvClient, dict[str, Any]] | None:
    """Find the client for the given entity."""
    data = hass.data.get(DOMAIN, {})
    entity_id = call.data.get(ATTR_ENTITY_ID)

    if entity_id:
        registry = er.async_get(hass)
        registry_entry = registry.async_get(entity_id)
        if registry_entry and registry_entry.config_entry_id:
            entry_data = data.get(registry_entry.config_entry_id)
            if entry_data:
                entry = hass.config_entries.async_get_entry(
                    registry_entry.config_entry_id
                )
                return entry_data["client"], {
                    "entry": entry,
                    "options": entry.options if entry else {},
                }

    if len(data) == 1:
        entry_id, entry_data = next(iter(data.items()))
        entry = hass.config_entries.async_get_entry(entry_id)
        return entry_data["client"], {
            "entry": entry,
            "options": entry.options if entry else {},
        }

    _LOGGER.error("Cannot resolve Fire TV instance for %s", entity_id)
    return None


async def async_setup_services(hass: HomeAssistant) -> None:
    """Register integration services once."""
    if hass.data.get(f"{DOMAIN}_services"):
        return
    hass.data[f"{DOMAIN}_services"] = True

    async def _send_key(call: ServiceCall) -> None:
        resolved = _resolve(hass, call)
        if not resolved:
            return
        client, _ = resolved
        key = str(call.data["key"])
        code = KEYCODES.get(key)
        if code is None:
            if key.isdigit():
                code = int(key)
            else:
                raise vol.Invalid(f"Unknown key: {key}")
        await client.press_key(code)

    async def _launch_app(call: ServiceCall) -> None:
        resolved = _resolve(hass, call)
        if not resolved:
            return
        client, _ = resolved
        package = call.data["package"]
        activity = call.data.get("activity")
        if activity:
            await client.shell(f"am start -n {package}/{activity}")
        else:
            await client.launch_app(package)

    async def _launch_uri(call: ServiceCall) -> None:
        resolved = _resolve(hass, call)
        if not resolved:
            return
        client, _ = resolved
        await client.launch_uri(call.data["uri"])

    async def _select_channel(call: ServiceCall) -> None:
        resolved = _resolve(hass, call)
        if not resolved:
            return
        client, info = resolved
        channel = call.data["channel"]
        channels = channels_from_options(info.get("options") or {})
        target = channels.get(channel, channel)
        if "|" in target:
            package, uri = target.split("|", 1)
            if package.strip():
                await client.launch_app(package.strip())
            await client.launch_uri(uri.strip())
        else:
            await client.open_target(target)

    async def _set_auto_off(call: ServiceCall) -> None:
        resolved = _resolve(hass, call)
        if not resolved:
            return
        client, _ = resolved
        minutes = int(call.data["minutes"])
        value = NEVER if minutes <= 0 else minutes * MS_PER_MINUTE
        await client.set_setting("secure", "sleep_timeout", value)
        await client.set_setting("system", "screen_off_timeout", value)

    async def _screenshot(call: ServiceCall) -> ServiceResponse:
        resolved = _resolve(hass, call)
        if not resolved:
            return {"path": None}
        client, info = resolved
        data = await client.screenshot()
        entry = info.get("entry")
        host = entry.data.get("host", "firetv") if entry else "firetv"
        path = call.data.get("path")
        if call.data.get("return_base64"):
            return {
                "path": None,
                "image_base64": base64.b64encode(data).decode(),
            }
        if not path:
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            directory = "/config/www/firetv"
            path = os.path.join(directory, f"{host}_{stamp}.png")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        await hass.async_add_executor_job(_write_file, path, data)
        return {"path": path}

    async def _shell(call: ServiceCall) -> ServiceResponse:
        resolved = _resolve(hass, call)
        if not resolved:
            return {"output": None}
        client, _ = resolved
        try:
            output = await client.shell(call.data["command"])
        except FireTvError as err:
            return {"output": None, "error": str(err)}
        return {"output": output}

    async def _restore_developer_mode(call: ServiceCall) -> ServiceResponse:
        resolved = _resolve(hass, call)
        if not resolved:
            return {"enabled": None}
        client, _ = resolved
        try:
            return await client.restore_developer_mode()
        except FireTvError as err:
            return {"enabled": None, "error": str(err)}

    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_KEY,
        _send_key,
        schema=vol.Schema(
            {**SCHEMA_TARGET, vol.Required("key"): vol.Any(str, int)}
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LAUNCH_APP,
        _launch_app,
        schema=vol.Schema(
            {
                **SCHEMA_TARGET,
                vol.Required("package"): str,
                vol.Optional("activity"): str,
            }
        ),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_LAUNCH_URI,
        _launch_uri,
        schema=vol.Schema({**SCHEMA_TARGET, vol.Required("uri"): str}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SELECT_CHANNEL,
        _select_channel,
        schema=vol.Schema({**SCHEMA_TARGET, vol.Required("channel"): str}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_AUTO_OFF,
        _set_auto_off,
        schema=vol.Schema({**SCHEMA_TARGET, vol.Required("minutes"): int}),
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SCREENSHOT,
        _screenshot,
        schema=vol.Schema(
            {
                **SCHEMA_TARGET,
                vol.Optional("path"): str,
                vol.Optional("return_base64", default=False): bool,
            }
        ),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SHELL,
        _shell,
        schema=vol.Schema({**SCHEMA_TARGET, vol.Required("command"): str}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_RESTORE_DEVELOPER_MODE,
        _restore_developer_mode,
        schema=vol.Schema(SCHEMA_TARGET),
        supports_response=SupportsResponse.OPTIONAL,
    )


def _write_file(path: str, data: bytes) -> None:
    with open(path, "wb") as handle:
        handle.write(data)
