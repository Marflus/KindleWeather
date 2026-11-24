"""Forecast from Open-Meteo, and the place name from OpenStreetMap."""

from __future__ import annotations

import json
import os
import ssl
import urllib.error
import urllib.request
from dataclasses import dataclass, replace
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode, urlsplit

from kindle_weather import dns

# The Kindle's Python sometimes can't resolve host names on its own.
dns.install()

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AIR_QUALITY_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
REVERSE_URL = "https://nominatim.openstreetmap.org/reverse"
REQUEST_TIMEOUT = 20
HEADERS = {"User-Agent": "KindleWeather (github.com/Marflus/KindleWeather)"}

# Python on the Kindle may come without root certificates: use the system's.
SYSTEM_CERTIFICATES = (
    "/etc/ssl/certs/ca-certificates.crt",
    "/etc/ssl/cert.pem",
    "/etc/pki/tls/certs/ca-bundle.crt",
    "/etc/ssl/ca-bundle.pem",
)

WINDOW_HOURS = 24
UPCOMING_DAYS = 7

# WMO weather codes
FOG_CODES = frozenset({45, 48})
DRIZZLE_CODES = frozenset({51, 53, 55, 56, 57})
RAIN_CODES = frozenset({61, 63, 65, 66, 67, 80, 81, 82})
SNOW_CODES = frozenset({71, 73, 75, 77, 85, 86})
THUNDERSTORM_CODES = frozenset({95, 96, 99})

# Most important first
PRECIPITATION_KINDS = ("snow", "storm", "rain")


def precipitation_kind(code: int) -> str | None:
    if code in SNOW_CODES:
        return "snow"
    if code in THUNDERSTORM_CODES:
        return "storm"
    if code in DRIZZLE_CODES or code in RAIN_CODES:
        return "rain"
    return None


class WeatherError(RuntimeError):
    pass


class ServiceUnreachable(WeatherError):
    pass


class ServiceError(WeatherError):
    pass


@dataclass(frozen=True)
class Place:
    name: str
    latitude: float
    longitude: float


@dataclass(frozen=True)
class HourlyForecast:
    hour: int
    temperature: float
    feels_like: float
    weather_code: int
    humidity: int
    wind_speed: float


@dataclass(frozen=True)
class DayForecast:
    date: date
    weather_code: int
    temperature_max: float
    temperature_min: float


@dataclass(frozen=True)
class Forecast:
    place_name: str
    observed_at: datetime
    temperature_unit: str
    wind_unit: str
    today: DayForecast
    sunrise: str | None
    sunset: str | None
    hours: list[HourlyForecast]
    # The hour after the 24 hours, to close the temperature curve.
    window_end: HourlyForecast | None
    upcoming_days: list[DayForecast]
    uv_index: float | None = None
    air_quality: int | None = None

    @property
    def current(self) -> HourlyForecast:
        return self.hours[0]

    @property
    def precipitation_risk(self) -> str | None:
        kinds = {precipitation_kind(entry.weather_code) for entry in self.hours}
        return next((kind for kind in PRECIPITATION_KINDS if kind in kinds), None)


def lookup_place_name(latitude: float, longitude: float, language: str) -> str:
    """Name of the town at these coordinates."""
    answer = get_json(
        REVERSE_URL,
        {
            "lat": latitude,
            "lon": longitude,
            "zoom": 10,
            "format": "jsonv2",
            "accept-language": language,
        },
    )
    try:
        return answer["display_name"].split(",")[0].strip()
    except (KeyError, AttributeError, TypeError) as error:
        raise WeatherError(f"no place found at {latitude}, {longitude}") from error


def fetch_forecast(place: Place, units: str) -> Forecast:
    imperial = units == "imperial"
    raw = get_json(
        FORECAST_URL,
        {
            "latitude": place.latitude,
            "longitude": place.longitude,
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,sunrise,sunset,"
            "uv_index_max",
            "hourly": "temperature_2m,apparent_temperature,weather_code,relative_humidity_2m,"
            "wind_speed_10m",
            "temperature_unit": "fahrenheit" if imperial else "celsius",
            "wind_speed_unit": "mph" if imperial else "kmh",
            "timezone": "auto",
            "forecast_days": UPCOMING_DAYS + 1,
        },
    )
    forecast = parse_forecast(raw, place.name)
    return replace(forecast, air_quality=fetch_air_quality(place))


def fetch_air_quality(place: Place) -> int | None:
    try:
        answer = get_json(
            AIR_QUALITY_URL,
            {"latitude": place.latitude, "longitude": place.longitude, "current": "european_aqi"},
        )
        return round(answer["current"]["european_aqi"])
    except (WeatherError, KeyError, TypeError, ValueError):
        return None


def moon_phase(day: date) -> float:
    """0 is the new moon, 0.5 the full moon."""
    # Days since the new moon of 2000-01-06 18:14 UTC, over the lunar month.
    days = (day - date(2000, 1, 6)).days + 0.5 - 18.23 / 24
    return days / 29.530588853 % 1


def parse_forecast(raw: dict, place_name: str, now: datetime | None = None) -> Forecast:
    try:
        return _parse_forecast(raw, place_name, now)
    except (KeyError, IndexError, TypeError, ValueError) as error:
        raise WeatherError(f"unexpected forecast data: {error!r}") from error


def _parse_forecast(raw: dict, place_name: str, now: datetime | None) -> Forecast:
    # The offset rather than the zone name: the Kindle has no time zone database.
    now = now or datetime.now(timezone(timedelta(seconds=raw["utc_offset_seconds"])))
    hourly, daily = raw["hourly"], raw["daily"]

    def hour_entry(index: int) -> HourlyForecast:
        return HourlyForecast(
            hour=int(hourly["time"][index][11:13]),
            temperature=hourly["temperature_2m"][index],
            feels_like=hourly["apparent_temperature"][index],
            weather_code=hourly["weather_code"][index],
            humidity=hourly["relative_humidity_2m"][index],
            wind_speed=hourly["wind_speed_10m"][index],
        )

    def day_entry(index: int) -> DayForecast:
        return DayForecast(
            date=date.fromisoformat(daily["time"][index]),
            weather_code=daily["weather_code"][index],
            temperature_max=daily["temperature_2m_max"][index],
            temperature_min=daily["temperature_2m_min"][index],
        )

    current_hour = now.strftime("%Y-%m-%dT%H:00")
    try:
        start = hourly["time"].index(current_hour)
    except ValueError:
        raise WeatherError(f"no hourly forecast for {current_hour}") from None
    end = start + WINDOW_HOURS
    today = daily["time"].index(now.strftime("%Y-%m-%d"))
    last_day = min(today + UPCOMING_DAYS, len(daily["time"]) - 1)

    return Forecast(
        place_name=place_name,
        observed_at=now,
        temperature_unit=raw["hourly_units"]["temperature_2m"],
        wind_unit=raw["hourly_units"]["wind_speed_10m"].replace("mp/h", "mph"),
        today=day_entry(today),
        sunrise=_clock_time(daily["sunrise"][today]),
        sunset=_clock_time(daily["sunset"][today]),
        hours=[hour_entry(i) for i in range(start, min(end, len(hourly["time"])))],
        window_end=hour_entry(end) if end < len(hourly["time"]) else None,
        upcoming_days=[day_entry(i) for i in range(today + 1, last_day + 1)],
        uv_index=daily.get("uv_index_max", [None] * (today + 1))[today],
    )


def _clock_time(iso_datetime: str | None) -> str | None:
    return iso_datetime[11:16] if iso_datetime else None


def tls_context() -> ssl.SSLContext:
    context = ssl.create_default_context()
    if not context.cert_store_stats()["x509_ca"]:
        for path in SYSTEM_CERTIFICATES:
            if os.path.exists(path):
                context.load_verify_locations(cafile=path)
                break
        else:
            if os.path.isdir("/etc/ssl/certs"):
                context.load_verify_locations(capath="/etc/ssl/certs")
    return context


def get_json(url: str, params: dict) -> dict:
    host = urlsplit(url).hostname
    request = urllib.request.Request(f"{url}?{urlencode(params)}", headers=HEADERS)
    try:
        with urllib.request.urlopen(
            request, timeout=REQUEST_TIMEOUT, context=tls_context()
        ) as response:
            body = response.read()
    except urllib.error.HTTPError as error:
        raise ServiceError(_http_error_message(error)) from error
    except (urllib.error.URLError, OSError) as error:
        raise ServiceUnreachable(f"{host}: {getattr(error, 'reason', error)}") from error
    try:
        return json.loads(body)
    except ValueError as error:
        raise WeatherError(f"{host} did not answer with JSON") from error


def _http_error_message(error: urllib.error.HTTPError) -> str:
    message = f"HTTP {error.code} {error.reason or ''}".rstrip()
    try:
        # Open-Meteo explains rejected requests in "reason".
        reason = json.loads(error.read()).get("reason")
    except (ValueError, AttributeError, OSError):
        reason = None
    return f"{message}: {reason}" if reason else message
