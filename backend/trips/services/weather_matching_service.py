
from bisect import bisect_left
from datetime import datetime, timezone
import math


def read_weather_value(hourly, key, index):
    """Read a valid numeric weather value."""

    try:
        value = float(hourly[key][index])

        if not math.isfinite(value) or value < 0:
            return None

        return value

    except (KeyError, IndexError, TypeError, ValueError):
        return None


def sample_weather_at(hourly, target_time):
    """Extract weather conditions for a UTC arrival time."""

    target = datetime.fromisoformat(target_time)

    if target.utcoffset() is None:
        raise ValueError("Target time must include a timezone.")

    target = target.astimezone(timezone.utc)

    times = [
        datetime.fromisoformat(t).replace(
            tzinfo=timezone.utc
        )
        for t in hourly.get("time", [])
    ]

    # Do not extrapolate beyond available forecast data.
    if not times or target < times[0] or target > times[-1]:
        return {
            "status": "unknown",
            "reason": "Outside available forecast window.",
            "wind_mph": None,
            "rain_in_hr": None,
            "snow_in_hr": None,
        }

    index = bisect_left(times, target)

    # Wind speed interpolation.
    wind = read_weather_value(
        hourly, "wind_speed_10m", index
    )

    if times[index] != target:

        previous_wind = read_weather_value(
            hourly, "wind_speed_10m", index - 1
        )

        if previous_wind is not None and wind is not None:
            ratio = (
                (target - times[index - 1]).total_seconds()
                / (times[index] - times[index - 1]).total_seconds()
            )

            wind = previous_wind + ratio * (
                wind - previous_wind
            )

        else:
            wind = None

    # Rain and snowfall are preceding-hour accumulations.
    rain = read_weather_value(hourly, "rain", index)
    showers = read_weather_value(hourly, "showers", index)
    snow = read_weather_value(hourly, "snowfall", index)

    total_rain = (
        rain + showers
        if rain is not None and showers is not None
        else None
    )

    available = all(
        value is not None
        for value in (wind, total_rain, snow)
    )

    return {
        "status": "available" if available else "unknown",
        "precipitation_hour_end": times[index].isoformat(),
        "wind_mph": wind,
        "rain_in_hr": total_rain,
        "snow_in_hr": snow,
    }


def match_weather_to_etas(forecasts):
    """Attach ETA-specific weather to each checkpoint."""

    results = []

    for checkpoint in forecasts:

        weather = sample_weather_at(
            checkpoint["hourly"],
            checkpoint["eta"],
        )

        results.append({
            **checkpoint,
            "weather": weather,
        })

    return results
    