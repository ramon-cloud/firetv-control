"""Async ADB client for Fire TV devices."""

from __future__ import annotations

import asyncio
import logging
import os
import re
from typing import Any

from adb_shell.adb_device_async import AdbDeviceTcpAsync
from adb_shell.auth.keygen import keygen
from adb_shell.auth.sign_pythonrsa import PythonRSASigner

_LOGGER = logging.getLogger(__name__)

APP_RE = re.compile(r"mCurrentFocus=.*?\s([A-Za-z0-9_.]+)/[A-Za-z0-9_.$]+")
PLAY_RE = re.compile(r"state=PlaybackState \{state=(\d+)")
WAKE_RE = re.compile(r"mWakefulness=(\w+)")

STATUS_COMMAND = (
    "dumpsys window | grep -m1 mCurrentFocus; echo '@@SEP@@'; "
    "dumpsys media_session | grep -m1 -o 'state=PlaybackState {state=[0-9]*'; "
    "echo '@@SEP@@'; "
    "dumpsys power | grep -m1 mWakefulness=; echo '@@SEP@@'; "
    "settings get system screen_off_timeout; "
    "settings get secure sleep_timeout; "
    "settings get secure screensaver_enabled; "
    "echo '@@SEP@@'; "
    "getprop sys.boot_completed; echo '@@SEP@@'; "
    "getprop sys.usb.config; getprop sys.usb.state; "
    "getprop persist.sys.adb.enable; echo '@@SEP@@'; "
    "settings get global development_settings_enabled"
)

DEVELOPER_MODE_SETTINGS = (
    ("global", "adb_enabled", "1"),
    ("global", "development_settings_enabled", "1"),
    ("global", "adb_wifi_enabled", "1"),
)


class FireTvError(Exception):
    """Base error for the Fire TV client."""


class FireTvAuthError(FireTvError):
    """Raised when the device rejects the ADB key (needs confirmation on TV)."""


class FireTvConnectionError(FireTvError):
    """Raised when the device cannot be reached."""


class FireTvClient:
    """Small async wrapper around adb-shell for Fire TV devices."""

    def __init__(
        self,
        host: str,
        port: int = 5555,
        key_path: str = "/config/firetv_control/adbkey",
    ) -> None:
        self.host = host
        self.port = port
        self.key_path = key_path
        self._device: AdbDeviceTcpAsync | None = None
        self._lock = asyncio.Lock()

    # ------------------------------------------------------------------ key
    def ensure_key(self) -> None:
        """Create the ADB key pair if it does not exist yet."""
        directory = os.path.dirname(self.key_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        if not os.path.exists(self.key_path) or not os.path.exists(
            f"{self.key_path}.pub"
        ):
            _LOGGER.info("Creating new ADB key at %s", self.key_path)
            keygen(self.key_path)

    # ------------------------------------------------------------- transport
    async def connect(self) -> None:
        """Open the ADB connection."""
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, self.ensure_key)
        signer = await loop.run_in_executor(
            None, PythonRSASigner.FromRSAKeyPath, self.key_path
        )
        device = AdbDeviceTcpAsync(
            self.host, self.port, default_transport_timeout_s=10
        )
        try:
            await asyncio.wait_for(
                device.connect(
                    rsa_keys=[signer],
                    auth_timeout_s=20,
                ),
                timeout=35,
            )
        except asyncio.TimeoutError as err:
            raise FireTvConnectionError(
                f"Timeout while connecting to {self.host}:{self.port}"
            ) from err
        except Exception as err:  # noqa: BLE001 - adb-shell raises bare exceptions
            message = str(err).lower()
            if "unauthorized" in message or "authentic" in message:
                raise FireTvAuthError(
                    "ADB key not authorised. Confirm the debugging dialog on the TV."
                ) from err
            raise FireTvConnectionError(
                f"Cannot connect to {self.host}:{self.port}: {err}"
            ) from err
        self._device = device
        _LOGGER.debug("Connected to Fire TV %s:%s", self.host, self.port)

    async def close(self) -> None:
        """Close the connection."""
        device, self._device = self._device, None
        if device is not None:
            try:
                await device.close()
            except Exception:  # noqa: BLE001
                pass

    async def _get_device(self) -> AdbDeviceTcpAsync:
        if self._device is None:
            await self.connect()
        assert self._device is not None
        return self._device

    async def shell(self, command: str, timeout: float = 20.0) -> str:
        """Run a shell command, reconnecting once if the transport died."""
        async with self._lock:
            try:
                device = await self._get_device()
                return await asyncio.wait_for(device.shell(command), timeout)
            except FireTvError:
                raise
            except Exception as err:  # noqa: BLE001
                _LOGGER.debug("Shell failed (%s), reconnecting", err)
                await self.close()
                try:
                    device = await self._get_device()
                    return await asyncio.wait_for(device.shell(command), timeout)
                except Exception as err2:  # noqa: BLE001
                    await self.close()
                    raise FireTvConnectionError(str(err2)) from err2

    # ---------------------------------------------------------------- actions
    async def press_key(self, code: int) -> None:
        await self.shell(f"input keyevent {code}")

    async def launch_app(self, package: str) -> None:
        """Start the launcher activity of an app (works without knowing it)."""
        await self.shell(
            f"monkey -p {package} -c android.intent.category.LAUNCHER 1"
        )

    async def launch_uri(self, uri: str) -> None:
        await self.shell(
            f'am start -a android.intent.action.VIEW -d "{uri}"'
        )

    async def open_target(self, target: str) -> None:
        """Start a package or an URI."""
        if target.startswith(("http://", "https://", "market://")):
            await self.launch_uri(target)
        else:
            await self.launch_app(target)

    async def get_setting(self, namespace: str, key: str) -> str:
        return (await self.shell(f"settings get {namespace} {key}")).strip()

    async def set_setting(self, namespace: str, key: str, value: Any) -> None:
        await self.shell(f"settings put {namespace} {key} {value}")

    async def get_model(self) -> str:
        return (await self.shell("getprop ro.product.model")).strip()

    async def get_developer_status(self) -> dict[str, Any]:
        """Read boot state and the ADB / developer mode settings."""
        raw = await self.shell(
            "getprop sys.boot_completed; echo '@@SEP@@'; "
            "getprop sys.usb.config; "
            "getprop sys.usb.state; "
            "getprop persist.sys.adb.enable; echo '@@SEP@@'; "
            "settings get global adb_enabled; "
            "settings get global development_settings_enabled; "
            "settings get global adb_wifi_enabled"
        )
        parts = raw.split("@@SEP@@")
        boot_raw = parts[0].strip().splitlines() if len(parts) > 0 else []
        prop_lines = parts[1].strip().splitlines() if len(parts) > 1 else []
        setting_lines = parts[2].strip().splitlines() if len(parts) > 2 else []

        def _value(lines: list[str], index: int) -> str | None:
            if len(lines) <= index:
                return None
            value = lines[index].strip()
            return None if value in ("", "null") else value

        boot = _value(boot_raw, 0)
        props = {
            "sys.usb.config": _value(prop_lines, 0),
            "sys.usb.state": _value(prop_lines, 1),
            "persist.sys.adb.enable": _value(prop_lines, 2),
        }
        settings = {
            "adb_enabled": _value(setting_lines, 0),
            "development_settings_enabled": _value(setting_lines, 1),
            "adb_wifi_enabled": _value(setting_lines, 2),
        }
        return {
            "boot_completed": boot == "1",
            "props": props,
            "settings": settings,
            "enabled": _dev_mode_active(props, settings),
        }

    async def restore_developer_mode(self) -> dict[str, Any]:
        """Re-enable ADB debugging and the developer settings."""
        commands = [
            f"settings put {namespace} {key} {value}"
            for namespace, key, value in DEVELOPER_MODE_SETTINGS
        ]
        commands.append("setprop persist.sys.adb.enable y")
        await self.shell("; ".join(commands))
        return await self.get_developer_status()

    async def screenshot(self) -> bytes:
        """Return a PNG screenshot (fails while DRM content is playing)."""
        async with self._lock:
            device = await self._get_device()
            data = await asyncio.wait_for(
                device.exec_out("screencap -p", decode=False), 40
            )
        if not data:
            raise FireTvError(
                "Screenshot leer - vermutlich DRM-Inhalt (Netflix/Prime) aktiv"
            )
        return bytes(data)

    # ----------------------------------------------------------------- status
    async def get_status(self) -> dict[str, Any]:
        """Fetch app, playback, power and screen settings in one round trip."""
        raw = await self.shell(STATUS_COMMAND)
        parts = raw.split("@@SEP@@")
        focus = parts[0] if len(parts) > 0 else ""
        media = parts[1] if len(parts) > 1 else ""
        power = parts[2] if len(parts) > 2 else ""
        settings_raw = parts[3] if len(parts) > 3 else ""

        app_match = APP_RE.search(focus)
        play_match = PLAY_RE.search(media)
        wake_match = WAKE_RE.search(power)

        values = [line.strip() for line in settings_raw.strip().splitlines() if line.strip()]
        screen_off = _to_int(values[0] if len(values) > 0 else None)
        sleep = _to_int(values[1] if len(values) > 1 else None)
        screensaver = values[2] if len(values) > 2 else "1"

        dev_parts = parts[4].split("@@SEP@@") if len(parts) > 4 else []
        boot = dev_parts[0].strip() if len(dev_parts) > 0 else ""
        prop_lines = dev_parts[1].strip().splitlines() if len(dev_parts) > 1 else []
        dev_setting = dev_parts[2].strip() if len(dev_parts) > 2 else ""
        dev_props = {
            "sys.usb.config": prop_lines[0].strip() if len(prop_lines) > 0 else None,
            "sys.usb.state": prop_lines[1].strip() if len(prop_lines) > 1 else None,
            "persist.sys.adb.enable": (
                prop_lines[2].strip() if len(prop_lines) > 2 else None
            ),
        }
        dev_settings = {
            "adb_enabled": "1",
            "development_settings_enabled": (
                None if dev_setting in ("", "null") else dev_setting
            ),
        }

        wakefulness = wake_match.group(1) if wake_match else "Unknown"
        return {
            "app_package": app_match.group(1) if app_match else None,
            "playback_state": int(play_match.group(1)) if play_match else None,
            "wakefulness": wakefulness,
            "power_on": wakefulness == "Awake",
            "screen_off_timeout": screen_off,
            "sleep_timeout": sleep,
            "screensaver_enabled": screensaver == "1",
            "boot_completed": boot == "1",
            "dev_props": dev_props,
            "dev_settings": dev_settings,
            "dev_mode_enabled": _dev_mode_active(dev_props, dev_settings),
        }


def _dev_mode_active(
    props: dict[str, Any], settings: dict[str, Any]
) -> bool:
    """True when ADB debugging is active (or would return after a reboot)."""
    if settings.get("adb_enabled") == "1":
        return True
    usb = str(props.get("sys.usb.config") or props.get("sys.usb.state") or "")
    if "adb" in usb:
        return True
    return props.get("persist.sys.adb.enable") == "y"



def _to_int(value: str | None) -> int | None:
    if value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None
