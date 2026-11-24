"""Dashboard texts, one JSON file per language in languages/."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

LANGUAGES_DIR = Path(__file__).parent / "languages"


@dataclass(frozen=True)
class Language:
    code: str
    weekdays: tuple[str, ...]
    short_weekdays: tuple[str, ...]
    months: tuple[str, ...]
    long_date: str
    timestamp: str
    labels: dict[str, str]
    weather: dict[int, str]
    uv_levels: tuple[str, ...]
    air_levels: tuple[str, ...]
    moon_phases: tuple[str, ...]

    def format_long_date(self, moment: datetime) -> str:
        return self.long_date.format(
            weekday=self.weekdays[moment.weekday()],
            day=moment.day,
            month=self.months[moment.month - 1],
            year=moment.year,
        )

    def format_short_date(self, day: date) -> str:
        return f"{self.short_weekdays[day.weekday()]} {day.day}"

    def format_updated_at(self, moment: datetime, time: str) -> str:
        return self.labels["updated"].format(moment.strftime(self.timestamp.replace("%H:%M", time)))

    def describe(self, weather_code: int) -> str:
        return self.weather.get(weather_code, self.labels["variable"])


def _load(path: Path) -> Language:
    data = json.loads(path.read_text(encoding="utf-8"))
    return Language(
        code=path.stem,
        weekdays=tuple(data["weekdays"]),
        short_weekdays=tuple(data["short_weekdays"]),
        months=tuple(data["months"]),
        long_date=data["long_date"],
        timestamp=data["timestamp"],
        labels=data["labels"],
        weather={int(code): text for code, text in data["weather"].items()},
        uv_levels=tuple(data["uv_levels"]),
        air_levels=tuple(data["air_levels"]),
        moon_phases=tuple(data["moon_phases"]),
    )


LANGUAGES = {path.stem: _load(path) for path in sorted(LANGUAGES_DIR.glob("*.json"))}
