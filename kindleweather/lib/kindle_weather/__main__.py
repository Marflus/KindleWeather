"""Draws the dashboard: python3 -m kindle_weather --output dashboard.png

On failure the previous dashboard is kept and the error line is printed for
station.sh, such as "Error E1: Weather service unreachable". Details go to stderr.
"""

from __future__ import annotations

import argparse
import sys
import time
import traceback
from pathlib import Path

from kindle_weather.config import CONFIG_PATH, Config, load_config, read_state, save_state
from kindle_weather.errors import RENDER_FAILED, WEATHER_UNREACHABLE, ErrorCode, classify
from kindle_weather.render import SCREEN_SIZE, render_dashboard, render_error
from kindle_weather.schedule import next_refresh
from kindle_weather.weather import Place, WeatherError, fetch_forecast, lookup_place_name

# The network may need a moment right after Wi-Fi connects.
NETWORK_RETRIES = 3
NETWORK_RETRY_SECONDS = 10


def main() -> None:
    parser = argparse.ArgumentParser(prog="kindle_weather")
    parser.add_argument("--config", type=Path, default=CONFIG_PATH)
    parser.add_argument("--output", type=Path, default=Path("dashboard.png"))
    parser.add_argument("--battery", type=int)
    args = parser.parse_args()

    for attempt in range(NETWORK_RETRIES + 1):
        try:
            draw(args.config, args.output, args.battery)
            return
        except Exception as error:
            failure = classify(error)
            print(f"{failure.message}: {error or type(error).__name__}", file=sys.stderr)
            if failure is WEATHER_UNREACHABLE and attempt < NETWORK_RETRIES:
                time.sleep(NETWORK_RETRY_SECONDS)
                continue
            if failure is RENDER_FAILED:
                traceback.print_exc()
            if not args.output.exists():
                draw_error(args.config, args.output, failure, str(error))
            print(failure.message)
            return


def draw(config_path: Path, output: Path, battery: int | None) -> None:
    config = load_config(config_path)
    place = Place(place_name(config), config.latitude, config.longitude)
    forecast = fetch_forecast(place, config.units)
    save_state(utc_offset=round(forecast.observed_at.utcoffset().total_seconds()))
    image = render_dashboard(
        forecast,
        config.language,
        size=config.display_size,
        orientation=config.orientation,
        icon_set=config.icon_set,
        clock=config.clock,
        theme=config.theme,
        next_update=next_refresh(forecast.observed_at, config),
        battery=battery,
    )
    image.save(output)


def place_name(config: Config) -> str:
    """The name from config.json, or else looked up once and kept in state.json."""
    if config.place_name:
        return config.place_name
    key = f"{config.latitude},{config.longitude},{config.language.code}"
    saved = read_state().get("place")
    if isinstance(saved, dict) and saved.get("key") == key:
        return saved["name"]
    try:
        name = lookup_place_name(config.latitude, config.longitude, config.language.code)
    except WeatherError as error:
        print(f"place name not found: {error}", file=sys.stderr)
        return f"{config.latitude:.2f}, {config.longitude:.2f}"
    save_state(place={"key": key, "name": name})
    return name


def draw_error(config_path: Path, output: Path, failure: ErrorCode, detail: str) -> None:
    try:
        config = load_config(config_path)
        size, orientation, theme = config.display_size, config.orientation, config.theme
    except Exception:
        size, orientation, theme = SCREEN_SIZE, "portrait", "light"
    try:
        render_error(failure, detail, size, orientation, theme).save(output)
    except Exception:
        # Without cairo station.sh shows the error line alone.
        traceback.print_exc()


if __name__ == "__main__":
    main()
