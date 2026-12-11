"""Media player platform for Fire TV Control."""

from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.media_player import (
    MediaPlayerDeviceClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import KEYCODES
from .coordinator import FireTvCoordinator
from .entity import FireTvEntity
from .utils import apps_from_options

_LOGGER = logging.getLogger(__name__)

_STATE_MAP = {
    0: MediaPlayerState.IDLE,
    1: MediaPlayerState.IDLE,
    2: MediaPlayerState.PAUSED,
    3: MediaPlayerState.PLAYING,
    4: MediaPlayerState.PLAYING,
    5: MediaPlayerState.BUFFERING,
    6: MediaPlayerState.BUFFERING,
    7: MediaPlayerState.IDLE,
    8: MediaPlayerState.BUFFERING,
    9: MediaPlayerState.BUFFERING,
    10: MediaPlayerState.BUFFERING,
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: FireTvCoordinator = hass.data["firetv_control"][
        entry.entry_id
    ]["coordinator"]
    async_add_entities([FireTvMediaPlayer(coordinator, entry)])


class FireTvMediaPlayer(FireTvEntity, MediaPlayerEntity):
    """Representation of the Fire TV as a media player."""

    _attr_name = None
    _attr_device_class = MediaPlayerDeviceClass.TV
    _attr_supported_features = (
        MediaPlayerEntityFeature.TURN_ON
        | MediaPlayerEntityFeature.TURN_OFF
        | MediaPlayerEntityFeature.SELECT_SOURCE
        | MediaPlayerEntityFeature.PLAY
        | MediaPlayerEntityFeature.PAUSE
        | MediaPlayerEntityFeature.STOP
        | MediaPlayerEntityFeature.NEXT_TRACK
        | MediaPlayerEntityFeature.PREVIOUS_TRACK
        | MediaPlayerEntityFeature.VOLUME_STEP
        | MediaPlayerEntityFeature.VOLUME_MUTE
    )

    def __init__(
        self, coordinator: FireTvCoordinator, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_media_player"

    @property
    def _apps(self) -> dict[str, str]:
        return apps_from_options(self._entry.options)

    @property
    def state(self) -> MediaPlayerState | None:
        data = self.coordinator.data
        if not data:
            return None
        if not data.get("power_on"):
            return MediaPlayerState.OFF
        playback = data.get("playback_state")
        if playback is None:
            return MediaPlayerState.IDLE
        return _STATE_MAP.get(int(playback), MediaPlayerState.IDLE)

    @property
    def source(self) -> str | None:
        data = self.coordinator.data or {}
        package = data.get("app_package")
        if not package:
            return None
        for name, pkg in self._apps.items():
            if pkg.split("|")[0] == package:
                return name
        return package

    @property
    def source_list(self) -> list[str]:
        return list(self._apps)

    @property
    def media_title(self) -> str | None:
        return self.source

    async def async_turn_on(self) -> None:
        await self._client.press_key(KEYCODES["wake"])
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self) -> None:
        await self._client.press_key(KEYCODES["sleep"])
        await self.coordinator.async_request_refresh()

    async def async_select_source(self, source: str) -> None:
        target = self._apps.get(source)
        if not target:
            return
        package, _, uri = target.partition("|")
        await self._client.launch_app(package.strip())
        if uri.strip():
            await self._client.launch_uri(uri.strip())
        await self.coordinator.async_request_refresh()

    async def async_media_play(self) -> None:
        await self._client.press_key(KEYCODES["play_pause"])
        await self.coordinator.async_request_refresh()

    async def async_media_pause(self) -> None:
        await self._client.press_key(KEYCODES["play_pause"])
        await self.coordinator.async_request_refresh()

    async def async_media_play_pause(self) -> None:
        await self._client.press_key(KEYCODES["play_pause"])
        await self.coordinator.async_request_refresh()

    async def async_media_stop(self) -> None:
        await self._client.press_key(KEYCODES["stop"])
        await self.coordinator.async_request_refresh()

    async def async_media_next_track(self) -> None:
        await self._client.press_key(KEYCODES["next"])

    async def async_media_previous_track(self) -> None:
        await self._client.press_key(KEYCODES["previous"])

    async def async_volume_up(self) -> None:
        await self._client.press_key(KEYCODES["volume_up"])

    async def async_volume_down(self) -> None:
        await self._client.press_key(KEYCODES["volume_down"])

    async def async_mute_volume(self, mute: bool) -> None:
        await self._client.press_key(KEYCODES["mute"])
