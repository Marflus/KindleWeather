"""The KUAL menu and its settings buttons.

python3 -m kindle_weather.settings SETTING VALUE   saves a setting, then rewrites the menu
python3 -m kindle_weather.settings                 rewrites the menu from config.json
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from kindle_weather.config import CONFIG_PATH, EXTENSION_DIR, Config, load_config

MENU_PATH = EXTENSION_DIR / "menu.json"

# Setting: menu title, keys in config.json, values and their names (KUAL needs ASCII)
SETTINGS = {
    "language": ("Language", ("language",), {"en": "English", "fr": "Francais"}),
    "orientation": (
        "Orientation",
        ("display", "orientation"),
        {"portrait": "Portrait", "landscape": "Landscape"},
    ),
    "icons": (
        "Icons",
        ("display", "icons"),
        {"classic": "Classic", "weather-icons": "Weather Icons", "material": "Material"},
    ),
    "theme": ("Theme", ("display", "theme"), {"light": "Light", "dark": "Dark"}),
    "units": (
        "Units",
        ("units",),
        {"metric": "Metric (C, km/h)", "imperial": "Imperial (F, mph)"},
    ),
    "clock": ("Clock", ("clock",), {"24h": "24-hour", "12h": "12-hour (AM/PM)"}),
    "refresh": (
        "Refresh",
        ("refresh_minutes",),
        {
            15: "Every 15 minutes",
            30: "Every 30 minutes",
            60: "Every hour",
            120: "Every 2 hours",
            180: "Every 3 hours",
            360: "Every 6 hours",
            720: "Every 12 hours",
            1440: "Every 24 hours",
        },
    ),
    "night": ("Night pause", ("night_pause", "enabled"), {False: "Off", True: "On"}),
    "night_from": ("Pause from", ("night_pause", "from"), {h: f"{h}:00" for h in range(24)}),
    "night_to": ("Pause until", ("night_pause", "to"), {h: f"{h}:00" for h in range(24)}),
}


def current_values(config: Config) -> dict:
    return {
        "language": config.language.code,
        "orientation": config.orientation,
        "icons": config.icon_set,
        "theme": config.theme,
        "units": config.units,
        "clock": config.clock,
        "refresh": config.refresh_minutes,
        "night": config.night_pause_enabled,
        "night_from": config.night_pause_hours[0],
        "night_to": config.night_pause_hours[1],
    }


def change(setting: str, value: str) -> None:
    _, keys, values = SETTINGS[setting]
    matches = [choice for choice in values if str(choice) == value]
    if not matches:
        raise ValueError(f"{setting} must be one of {tuple(values)}")
    raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    *parents, key = keys
    section = raw
    for parent in parents:
        section = section.setdefault(parent, {})
    section[key] = matches[0]
    _write(CONFIG_PATH, json.dumps(raw, indent=2, ensure_ascii=False) + "\n")


def write_menu() -> None:
    current = current_values(load_config())
    settings = []
    for priority, (setting, (title, _, values)) in enumerate(SETTINGS.items(), start=1):
        choices = [
            {
                "name": name,
                "priority": index,
                "action": f"sh bin/set.sh {setting} {value}",
                # KUAL stays in the submenu; the title shows the new value
                # the next time KUAL opens.
                "internal": f"status {title}: {name}, saved",
                "status": False,
                "checked": True,
                "exitmenu": False,
            }
            for index, (value, name) in enumerate(values.items(), start=1)
        ]
        value = current[setting]
        name = values.get(value, f"Every {value} minutes" if isinstance(value, int) else value)
        settings.append({"name": f"{title}: {name}", "priority": priority, "items": choices})
    items = [
        {"name": "Start weather station", "priority": 1, "action": "sh bin/start.sh"},
        {"name": "Settings", "priority": 2, "items": settings},
        {"name": "Diagnostic", "priority": 3, "action": "sh bin/diagnose.sh"},
        {
            "name": "Update KindleWeather",
            "priority": 4,
            "action": "sh bin/update.sh",
            "internal": "status Updating KindleWeather...",
            "status": False,
            "exitmenu": False,
        },
    ]
    menu = {"items": [{"name": "KindleWeather", "priority": 1, "items": items}]}
    _write(MENU_PATH, json.dumps(menu, indent=2) + "\n")


def _write(path: Path, text: str) -> None:
    # Through a temporary file, so KUAL never reads half a file.
    temporary = path.with_name(path.name + ".tmp")
    with open(temporary, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)
    os.replace(temporary, path)


if __name__ == "__main__":
    if len(sys.argv) == 3:
        change(sys.argv[1], sys.argv[2])
    write_menu()
