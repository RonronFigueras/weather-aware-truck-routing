
import os
import math
import httpx


ROUTING_URL = "https://api.simplerouting.io/osrm/route/v1/hgv"


class RoutingError(Exception):
    """Raised when the routing service fails."""


def is_valid_route(route: dict) -> bool:
    """Check whether the routing provider returned usable route data."""

    try:
        distance = float(route.get("distance", 0))
        duration = float(route.get("duration", 0))

        geometry = route.get("geometry") or {}
        coordinates = geometry.get("coordinates", [])

        if not math.isfinite(distance) or distance <= 0:
            return False

        if not math.isfinite(duration) or duration <= 0:
            return False

        if geometry.get("type") != "LineString":
            return False

        if not isinstance(coordinates, list) or len(coordinates) < 2:
            return False

        points = []

        for coordinate in coordinates:
            if not isinstance(coordinate, (list, tuple)) or len(coordinate) < 2:
                return False

            longitude = float(coordinate[0])
            latitude = float(coordinate[1])

            if not math.isfinite(longitude) or not math.isfinite(latitude):
                return False

            if not (-180 <= longitude <= 180):
                return False

            if not (-90 <= latitude <= 90):
                return False

            points.append((longitude, latitude))

        return any(point != points[0] for point in points[1:])

    except (TypeError, ValueError):
        return False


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

    valid_routes = [
        route for route in routes
        if is_valid_route(route)
    ]

    if not valid_routes:
        raise RoutingError(
            "No valid truck routes were returned. "
            "Please check your selected locations or "
            "HGV routing coverage."
        )

    return valid_routes
