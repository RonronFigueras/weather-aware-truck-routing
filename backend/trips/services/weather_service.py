
import hashlib
import json

import httpx
from django.core.cache import cache


WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

BATCH_SIZE = 40
WEATHER_CACHE_SECONDS = 1800

HOURLY_VARIABLES = (
    "wind_speed_10m,rain,showers,snowfall"
)


class WeatherError(Exception):
    """Raised when weather forecast retrieval fails."""


def _weather_cache_key(batch):
    coordinates = [
        [
            round(float(checkpoint["latitude"]), 5),
            round(float(checkpoint["longitude"]), 5),
        ]
        for checkpoint in batch
    ]

    payload = {
        "coordinates": coordinates,
        "hourly": HOURLY_VARIABLES,
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
        "forecast_days": 7,
    }

    encoded = json.dumps(
        payload,
        sort_keys=True,
    ).encode("utf-8")

    digest = hashlib.sha256(encoded).hexdigest()

    return f"weather_forecast:{digest}"


def _fetch_weather_batch(client, batch):
    cache_key = _weather_cache_key(batch)

    # Reuse previously retrieved forecasts.
    cached_data = cache.get(cache_key)

    if cached_data is not None:
        return cached_data

    params = {
        "latitude": ",".join(
            str(c["latitude"]) for c in batch
        ),
        "longitude": ",".join(
            str(c["longitude"]) for c in batch
        ),
        "hourly": HOURLY_VARIABLES,
        "wind_speed_unit": "mph",
        "precipitation_unit": "inch",
        "timezone": "GMT",
        "forecast_days": 7,
    }

    try:
        response = client.get(
            WEATHER_URL,
            params=params,
        )

        response.raise_for_status()
        data = response.json()

    except httpx.TimeoutException as exc:
        raise WeatherError(
            "Weather API request timed out."
        ) from exc

    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            retry_after = exc.response.headers.get(
                "Retry-After"
            )

            message = (
                "Weather provider rate limit reached. "
                "Please wait before trying again."
            )

            if retry_after:
                message += f" Retry-After: {retry_after}"

            raise WeatherError(message) from exc

        raise WeatherError(
            f"Weather API returned HTTP "
            f"{exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise WeatherError(
            "Unable to connect to weather API."
        ) from exc

    except ValueError as exc:
        raise WeatherError(
            "Invalid weather API response."
        ) from exc

    if isinstance(data, dict):
        data = [data]

    if not isinstance(data, list) or len(data) != len(batch):
        raise WeatherError(
            "Unexpected number of weather forecasts."
        )

    for forecast in data:
        if (
            not isinstance(forecast, dict)
            or "hourly" not in forecast
            or "hourly_units" not in forecast
        ):
            raise WeatherError(
                "Hourly forecast data is missing."
            )

    # Cache only valid responses.
    cache.set(
        cache_key,
        data,
        timeout=WEATHER_CACHE_SECONDS,
    )

    return data


def fetch_hourly_forecasts(checkpoints):
    """Retrieve hourly forecasts with 30-minute caching."""

    if not checkpoints:
        return []

    forecasts = []

    with httpx.Client(timeout=30.0) as client:

        for start in range(0, len(checkpoints), BATCH_SIZE):

            batch = checkpoints[start:start + BATCH_SIZE]

            data = _fetch_weather_batch(client, batch)

            for checkpoint, forecast in zip(batch, data):

                forecasts.append({
                    **checkpoint,
                    "hourly": forecast["hourly"],
                    "hourly_units": forecast["hourly_units"],
                })

    return forecasts
