"""Seconds until the next refresh, for station.sh: python3 -m kindle_weather.schedule

Hours are the ones of the place: the Kindle's clock may be in another time zone,
so the UTC offset of the last forecast is kept in state.json.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from kindle_weather.config import Config, load_config, read_state


def next_refresh(now: datetime, config: Config) -> datetime:
    when = now + timedelta(minutes=config.refresh_minutes)
    if config.night_pause and _paused(when.hour, config.night_pause):
        end = when.replace(hour=config.night_pause[1], minute=0, second=0, microsecond=0)
        when = end if end > when else end + timedelta(days=1)
    return when


def _paused(hour: int, pause: tuple[int, int]) -> bool:
    start, end = pause
    # Over midnight, such as from 23 to 6
    return start <= hour < end if start < end else hour >= start or hour < end


def local_now() -> datetime:
    offset = read_state().get("utc_offset")
    if not isinstance(offset, int):
        return datetime.now().astimezone()
    return datetime.now(timezone(timedelta(seconds=offset)))


if __name__ == "__main__":
    now = local_now()
    print(round((next_refresh(now, load_config()) - now).total_seconds()))
