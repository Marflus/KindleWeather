"""Error codes shown on the Kindle. E6 (no Wi-Fi) and E7 (no Python) come from bin/common.sh."""

from __future__ import annotations

from dataclasses import dataclass

from kindle_weather.config import ConfigError
from kindle_weather.weather import ServiceError, ServiceUnreachable, WeatherError


@dataclass(frozen=True)
class ErrorCode:
    code: str
    text: str

    @property
    def message(self) -> str:
        return f"Error {self.code}: {self.text}"


WEATHER_UNREACHABLE = ErrorCode("E1", "Weather service unreachable")
WEATHER_SERVICE = ErrorCode("E2", "Weather service error")
INVALID_WEATHER_DATA = ErrorCode("E3", "Invalid weather data")
INVALID_CONFIG = ErrorCode("E4", "Invalid configuration")
RENDER_FAILED = ErrorCode("E5", "Dashboard rendering failed")


def classify(error: Exception) -> ErrorCode:
    if isinstance(error, ConfigError):
        return INVALID_CONFIG
    if isinstance(error, ServiceUnreachable):
        return WEATHER_UNREACHABLE
    if isinstance(error, ServiceError):
        return WEATHER_SERVICE
    if isinstance(error, WeatherError):
        return INVALID_WEATHER_DATA
    return RENDER_FAILED
