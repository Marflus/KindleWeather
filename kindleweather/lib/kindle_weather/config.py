"""Reads config.json, and state.json where the station keeps what it learned."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from kindle_weather.icons import DEFAULT_ICON_SET, ICON_SETS
from kindle_weather.language import LANGUAGES, Language

EXTENSION_DIR = Path(__file__).resolve().parents[2]
CONFIG_PATH = EXTENSION_DIR / "config.json"
STATE_PATH = EXTENSION_DIR / "state.json"

ORIENTATIONS = ("portrait", "landscape")
UNITS = ("metric", "imperial")
CLOCKS = ("24h", "12h")
THEMES = ("light", "dark")


class ConfigError(ValueError):
    pass


@dataclass(frozen=True)
class Config:
    language: Language
    latitude: float
    longitude: float
    place_name: str | None
    display_size: tuple[int, int]
    orientation: str
    icon_set: str
    theme: str
    units: str
    clock: str
    refresh_minutes: int
    night_pause_enabled: bool
    night_pause_hours: tuple[int, int]

    @property
    def night_pause(self) -> tuple[int, int] | None:
        start, end = self.night_pause_hours
        return self.night_pause_hours if self.night_pause_enabled and start != end else None


def load_config(path: Path = CONFIG_PATH) -> Config:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ConfigError(f"cannot read {path}: {error}") from error
    _require(isinstance(raw, dict), "the configuration must be a JSON object")

    language = raw.get("language", "en")
    _require(language in LANGUAGES, f"language must be one of {sorted(LANGUAGES)}")

    location = raw.get("location", {})
    _require(isinstance(location, dict), "location must be an object")
    latitude, longitude = location.get("latitude"), location.get("longitude")
    _require(
        _number(latitude) and -90 <= latitude <= 90,
        "location.latitude is required, a number from -90 to 90",
    )
    _require(
        _number(longitude) and -180 <= longitude <= 180,
        "location.longitude is required, a number from -180 to 180",
    )
    name = location.get("name")
    _require(name is None or isinstance(name, str), "location.name must be text")

    display = raw.get("display", {})
    _require(isinstance(display, dict), "display must be an object")
    width, height = display.get("width", 1072), display.get("height", 1448)
    _require(
        isinstance(width, int) and isinstance(height, int) and width > 0 and height > 0,
        "display.width and display.height must be positive integers",
    )
    orientation = display.get("orientation", "portrait")
    _require(orientation in ORIENTATIONS, f"display.orientation must be one of {ORIENTATIONS}")
    icon_set = display.get("icons", DEFAULT_ICON_SET)
    _require(icon_set in ICON_SETS, f"display.icons must be one of {tuple(ICON_SETS)}")
    theme = display.get("theme", "light")
    _require(theme in THEMES, f"display.theme must be one of {THEMES}")

    units = raw.get("units", "metric")
    _require(units in UNITS, f"units must be one of {UNITS}")
    clock = raw.get("clock", "24h")
    _require(clock in CLOCKS, f"clock must be one of {CLOCKS}")
    refresh_minutes = raw.get("refresh_minutes", 60)
    _require(
        isinstance(refresh_minutes, int) and 5 <= refresh_minutes <= 1440,
        "refresh_minutes must be a number of minutes, from 5 to 1440",
    )

    night_pause = raw.get("night_pause", {})
    _require(isinstance(night_pause, dict), "night_pause must be an object")
    enabled = night_pause.get("enabled", False)
    start, end = night_pause.get("from", 23), night_pause.get("to", 6)
    _require(isinstance(enabled, bool), "night_pause.enabled must be true or false")
    _require(
        all(isinstance(hour, int) and 0 <= hour <= 23 for hour in (start, end)),
        "night_pause.from and night_pause.to must be hours, from 0 to 23",
    )

    return Config(
        language=LANGUAGES[language],
        latitude=latitude,
        longitude=longitude,
        place_name=name.strip() if name and name.strip() else None,
        display_size=(width, height),
        orientation=orientation,
        icon_set=icon_set,
        theme=theme,
        units=units,
        clock=clock,
        refresh_minutes=refresh_minutes,
        night_pause_enabled=enabled,
        night_pause_hours=(start, end),
    )


def read_state() -> dict:
    try:
        state = json.loads(STATE_PATH.read_text())
    except (OSError, ValueError):
        return {}
    return state if isinstance(state, dict) else {}


def save_state(**values) -> None:
    STATE_PATH.write_text(json.dumps({**read_state(), **values}))


def _number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _require(condition: object, message: str) -> None:
    if not condition:
        raise ConfigError(message)
