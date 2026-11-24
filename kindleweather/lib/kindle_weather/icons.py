"""The three icon sets: drawn shapes, and two icon fonts in icons/."""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Tuple, Union

from kindle_weather.canvas import Canvas, Font
from kindle_weather.graphics import (
    INK,
    draw_droplet,
    draw_leaf,
    draw_moon,
    draw_sun_horizon,
    draw_thermometer,
    draw_uv,
    draw_weather_icon,
    draw_wind,
)

FONT_DIR = Path(__file__).parent / "icons"
DEFAULT_ICON_SET = "classic"

# A weather code, or a name: "sunrise", "wind", "uv"... "moon0" to "moon7"
Icon = Union[int, str]
Box = Tuple[float, float, float, float]


class IconSet(ABC):
    # True if the moon icons draw the lit part in ink rather than the shadow
    moon_draws_lit = False

    def __init__(self) -> None:
        self._bounds_cache: dict[tuple[Icon, float], Box] = {}

    @abstractmethod
    def _paint(self, draw, icon: Icon, x: float, y: float, size: float, fill: int) -> None:
        """Paint icon around (x, y), within 3 * size of it."""

    def _bounds(self, icon: Icon, size: float) -> Box:
        key = (icon, size)
        if key not in self._bounds_cache:
            # Drawn once on a scratch canvas to measure the ink.
            extent = math.ceil(size * 3)
            scratch = Canvas(2 * extent, 2 * extent)
            self._paint(scratch, icon, extent, extent, size, INK)
            left, top, right, bottom = scratch.picture().ink_bbox()
            self._bounds_cache[key] = (left - extent, top - extent, right - extent, bottom - extent)
        return self._bounds_cache[key]

    def _fit(self, icon: Icon, box: Box) -> float:
        left, top, right, bottom = box
        width, height = right - left, bottom - top
        if isinstance(icon, int):
            # In a square, so that all weather icons get the same size.
            width = height = min(width, height)
        reference = 100
        ink_left, ink_top, ink_right, ink_bottom = self._bounds(icon, reference)
        return reference * min(width / (ink_right - ink_left), height / (ink_bottom - ink_top))

    def ink_size(self, icon: Icon, box: Box) -> tuple[float, float]:
        left, top, right, bottom = self._bounds(icon, self._fit(icon, box))
        return right - left, bottom - top

    def draw(self, draw, icon: Icon, box: Box, fill: int = INK) -> None:
        size = self._fit(icon, box)
        ink_left, ink_top, ink_right, ink_bottom = self._bounds(icon, size)
        x = (box[0] + box[2]) / 2 - (ink_left + ink_right) / 2
        y = (box[1] + box[3]) / 2 - (ink_top + ink_bottom) / 2
        self._paint(draw, icon, x, y, size, fill)


class DrawnIcons(IconSet):
    def _paint(self, draw, icon: Icon, x: float, y: float, r: float, fill: int) -> None:
        if icon == "humidity":
            draw_droplet(draw, x, y, r, fill=fill)
        elif icon == "wind":
            draw_wind(draw, x, y, r, fill=fill)
        elif icon in ("sunrise", "sunset"):
            draw_sun_horizon(draw, x, y, r, rising=icon == "sunrise", fill=fill)
        elif icon == "feels_like":
            draw_thermometer(draw, x, y, r, fill=fill)
        elif icon == "uv":
            draw_uv(draw, x, y, r, fill=fill)
        elif icon == "air":
            draw_leaf(draw, x, y, r, fill=fill)
        elif isinstance(icon, str) and icon.startswith("moon"):
            draw_moon(draw, x, y, r, int(icon[4:]) / 8, fill=fill)
        elif isinstance(icon, int):
            draw_weather_icon(draw, icon, x, y, r)
        else:
            raise KeyError(icon)


class FontIcons(IconSet):
    def __init__(
        self,
        font_file: str,
        weather: dict[int, int],
        details: dict[str, int],
        moon_draws_lit: bool = False,
    ):
        super().__init__()
        self.moon_draws_lit = moon_draws_lit
        self.font_path = str(FONT_DIR / font_file)
        self.weather = weather
        self.details = details
        self.fallback = weather[0]

    def _glyph(self, icon: Icon) -> str:
        if isinstance(icon, str):
            return chr(self.details[icon])
        return chr(self.weather.get(icon, self.fallback))

    def _paint(self, draw, icon: Icon, x: float, y: float, size: float, fill: int) -> None:
        draw.text((x, y), self._glyph(icon), font=Font(self.font_path, size), fill=fill)


def _moons(*glyphs: int) -> dict[str, int]:
    return {f"moon{phase}": glyph for phase, glyph in enumerate(glyphs)}


def _by_code(groups: dict[tuple[int, ...], int]) -> dict[int, int]:
    return {code: glyph for codes, glyph in groups.items() for code in codes}


# Weather Icons 2.1.0 by Erik Flowers
WEATHER_ICONS = FontIcons(
    "weathericons.ttf",
    weather=_by_code(
        {
            (0,): 0xF00D,  # day-sunny
            (1,): 0xF00C,  # day-sunny-overcast
            (2,): 0xF002,  # day-cloudy
            (3,): 0xF013,  # cloudy
            (45, 48): 0xF014,  # fog
            (51, 53, 55): 0xF01C,  # sprinkle
            (56, 57): 0xF0B5,  # sleet
            (61, 63, 65): 0xF019,  # rain
            (66, 67): 0xF017,  # rain-mix
            (71, 73, 75, 77, 85, 86): 0xF01B,  # snow
            (80, 81, 82): 0xF01A,  # showers
            (95, 99): 0xF01E,  # thunderstorm
            (96,): 0xF015,  # hail
        }
    ),
    details={
        "sunrise": 0xF051,
        "sunset": 0xF052,
        "humidity": 0xF07A,
        "wind": 0xF050,
        "feels_like": 0xF055,  # thermometer
        "uv": 0xF072,  # hot
        "air": 0xF074,  # smog
        **_moons(0xF0EB, 0xF0D2, 0xF0D6, 0xF0D9, 0xF0DD, 0xF0E0, 0xF0E4, 0xF0E7),
    },
)

# Material Design Icons 7.4.47, only these glyphs
MATERIAL_ICONS = FontIcons(
    "materialdesignicons-weather.ttf",
    weather=_by_code(
        {
            (0,): 0xF0599,  # weather-sunny
            (1, 2): 0xF0595,  # weather-partly-cloudy
            (3,): 0xF0590,  # weather-cloudy
            (45, 48): 0xF0591,  # weather-fog
            (51, 53, 55, 61, 63, 80, 81): 0xF0597,  # weather-rainy
            (65, 82): 0xF0596,  # weather-pouring
            (56, 57, 66, 67): 0xF067F,  # weather-snowy-rainy
            (71, 73, 77, 85): 0xF0598,  # weather-snowy
            (75, 86): 0xF0F36,  # weather-snowy-heavy
            (95,): 0xF0593,  # weather-lightning
            (96,): 0xF0592,  # weather-hail
            (99,): 0xF067E,  # weather-lightning-rainy
        }
    ),
    details={
        "sunrise": 0xF059C,
        "sunset": 0xF059B,
        "humidity": 0xF058E,
        "wind": 0xF059D,
        "feels_like": 0xF050F,  # thermometer
        "uv": 0xF17FF,  # sun-wireless-outline
        "air": 0xF032A,  # leaf
        **_moons(0xF0F64, 0xF0F67, 0xF0F61, 0xF0F68, 0xF0F62, 0xF0F66, 0xF0F63, 0xF0F65),
    },
    moon_draws_lit=True,
)

ICON_SETS: dict[str, IconSet] = {
    "classic": DrawnIcons(),
    "weather-icons": WEATHER_ICONS,
    "material": MATERIAL_ICONS,
}
