
import httpx


WEATHER_URL = "https://api.open-meteo.com/v1/forecast"

BATCH_SIZE = 40


class WeatherError(Exception):
    """Raised when weather forecast retrieval fails."""


def fetch_hourly_forecasts(checkpoints):
    """Retrieve hourly forecasts for multiple checkpoints."""

    if not checkpoints:
        return []

    forecasts = []

    with httpx.Client(timeout=30.0) as client:

        for start in range(0, len(checkpoints), BATCH_SIZE):

            batch = checkpoints[start:start + BATCH_SIZE]

            params = {
                "latitude": ",".join(
                    str(c["latitude"]) for c in batch
                ),
                "longitude": ",".join(
                    str(c["longitude"]) for c in batch
                ),
                "hourly": (
                    "wind_speed_10m,"
                    "rain,"
                    "showers,"
                    "snowfall"
                ),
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

            for checkpoint, forecast in zip(batch, data):

                if "hourly" not in forecast:
                    raise WeatherError(
                        "Hourly forecast data is missing."
                    )

                forecasts.append({
                    **checkpoint,
                    "hourly": forecast["hourly"],
                    "hourly_units": forecast["hourly_units"],
                })

    return forecasts
