"""Constants for the Fire TV Control integration."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "firetv_control"
VERSION: Final = "0.2.0"

PLATFORMS: Final = [
    "media_player",
    "remote",
    "switch",
    "number",
    "select",
    "sensor",
    "button",
    "update",
]

CONF_HOST: Final = "host"
CONF_PORT: Final = "port"
CONF_NAME: Final = "name"
CONF_ADBKEY: Final = "adbkey"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_APPS: Final = "apps"
CONF_CHANNELS: Final = "channels"
CONF_DEV_MODE_GUARD: Final = "dev_mode_guard"

DEFAULT_PORT: Final = 5555
DEFAULT_SCAN_INTERVAL: Final = 30
DEFAULT_ADBKEY: Final = "/config/firetv_control/adbkey"
DEFAULT_AUTO_OFF_MINUTES: Final = 15
DEFAULT_DEV_MODE_GUARD: Final = True

DEV_MODE_PROPS: Final = ("sys.usb.config", "sys.usb.state", "persist.sys.adb.enable")

# Android uses Integer.MAX_VALUE for "never"
NEVER: Final = 2147483647
MS_PER_MINUTE: Final = 60000

GITLAB_BASE: Final = "https://gitlab.ramon-pfeiffer.de"
GITLAB_PROJECT_PATH: Final = "ramon/firetv-control"
GITLAB_PROJECT_ENC: Final = "ramon%2Ffiretv-control"
RELEASES_URL: Final = (
    f"{GITLAB_BASE}/api/v4/projects/{GITLAB_PROJECT_ENC}/releases"
)

DEFAULT_APPS: Final = {
    "Startseite": "com.amazon.firebat",
    "Netflix": "com.netflix.ninja",
    "Prime Video": "com.amazon.avod",
    "YouTube": "com.amazon.firetv.youtube",
    "Disney+": "com.disney.disneyplus",
    "Waipu TV": "de.exaring.waipu.firetv.live",
    "ARD Mediathek": "de.swr.ard.avp.mobile.android.amazon",
    "ZDF": "com.zdf.android.mediathek",
    "Arte": "tv.arte.plus7",
    "Apple TV": "com.apple.atve.amazon.appletv",
    "Emby": "com.mb.android",
}

DEFAULT_CHANNELS: Final = {
    "Waipu TV": "de.exaring.waipu.firetv.live",
    "ZDF": "com.zdf.android.mediathek",
    "ARD": "de.swr.ard.avp.mobile.android.amazon",
    "Arte": "tv.arte.plus7",
    "Netflix": "com.netflix.ninja",
}

KEYCODES: Final = {
    "power": 26,
    "wake": 224,
    "sleep": 223,
    "home": 3,
    "back": 4,
    "up": 19,
    "down": 20,
    "left": 21,
    "right": 22,
    "select": 23,
    "ok": 23,
    "menu": 82,
    "info": 165,
    "search": 84,
    "play_pause": 85,
    "stop": 86,
    "next": 87,
    "previous": 88,
    "rewind": 89,
    "fast_forward": 90,
    "volume_up": 24,
    "volume_down": 25,
    "mute": 164,
    "settings": 176,
}

PLAYBACK_STATES: Final = {
    0: "idle",
    1: "stopped",
    2: "paused",
    3: "playing",
    4: "playing",
    5: "buffering",
    6: "buffering",
    7: "error",
    8: "buffering",
    9: "buffering",
    10: "buffering",
}
