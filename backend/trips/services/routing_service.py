
import os

import httpx


ROUTING_URL = "https://api.simplerouting.io/osrm/route/v1/hgv"


class RoutingError(Exception):
    """Raised when the routing service fails."""


def get_truck_routes(
    origin: dict[str, float],
    destination: dict[str, float],
) -> list[dict]:

    api_key = os.getenv("SIMPLEROUTING_API_KEY")

    if not api_key:
        raise RoutingError(
            "SIMPLEROUTING_API_KEY is not configured."
        )

    # OSRM requires longitude,latitude coordinate order.
    coordinates = (
        f"{origin['longitude']},{origin['latitude']};"
        f"{destination['longitude']},{destination['latitude']}"
    )

    url = f"{ROUTING_URL}/{coordinates}"

    params = {
        "alternatives": 2,
        "steps": "true",
        "geometries": "geojson",
        "overview": "full",
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
    }

    try:
        response = httpx.get(
            url,
            params=params,
            headers=headers,
            timeout=30.0,
        )

        response.raise_for_status()
        data = response.json()

    except httpx.TimeoutException as exc:
        raise RoutingError(
            "Routing API request timed out."
        ) from exc

    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 401:
            message = "Invalid routing API key."
        elif exc.response.status_code == 403:
            message = "Routing API access denied."
        elif exc.response.status_code == 429:
            message = "Routing API rate limit exceeded."
        else:
            message = (
                f"Routing API returned HTTP "
                f"{exc.response.status_code}."
            )

        raise RoutingError(message) from exc

    except httpx.RequestError as exc:
        raise RoutingError(
            "Unable to connect to routing API."
        ) from exc

    except ValueError as exc:
        raise RoutingError(
            "Routing API returned invalid JSON."
        ) from exc

    if data.get("code") != "Ok":
        raise RoutingError(
            data.get("message", "No valid truck route found.")
        )

    routes = data.get("routes", [])

    if not routes:
        raise RoutingError("No truck routes were returned.")

    return routes
