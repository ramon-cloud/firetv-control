"""Helpers for Fire TV Control."""

from __future__ import annotations

from .const import DEFAULT_APPS, DEFAULT_CHANNELS


def parse_mapping(text: str | None, fallback: dict[str, str]) -> dict[str, str]:
    """Parse lines of 'Name = target' into a dict.

    '#' starts a comment, empty lines are ignored. Targets may be a package
    name, an URI, or 'package|uri'.
    """
    if not text or not text.strip():
        return dict(fallback)
    result: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            continue
        name, target = line.split("=", 1)
        name = name.strip()
        target = target.strip()
        if name and target:
            result[name] = target
    return result or dict(fallback)


def apps_from_options(options: dict) -> dict[str, str]:
    return parse_mapping(options.get("apps"), DEFAULT_APPS)


def channels_from_options(options: dict) -> dict[str, str]:
    return parse_mapping(options.get("channels"), DEFAULT_CHANNELS)
