
from functools import lru_cache
from threading import Lock
from time import monotonic, sleep
from typing import Any

import httpx


NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"

USER_AGENT = "weather-aware-truck-routing/1.0"

_request_lock = Lock()
_last_request_time = 0.0


class GeocodingError(Exception):
    """Raised when the geocoding service fails."""


class LocationNotFoundError(GeocodingError):
    """Raised when an address cannot be found."""


def _respect_rate_limit() -> None:
    """Limit requests to one per second."""

    global _last_request_time

    with _request_lock:
        elapsed = monotonic() - _last_request_time

        if elapsed < 1.0:
            sleep(1.0 - elapsed)

        _last_request_time = monotonic()


@lru_cache(maxsize=256)
def _search_location(query: str) -> dict[str, Any]:
    _respect_rate_limit()

    try:
        response = httpx.get(
            NOMINATIM_URL,
            params={
                "q": query,
                "format": "jsonv2",
                "limit": 1,
                "addressdetails": 1,
            },
            headers={
                "User-Agent": USER_AGENT,
                "Accept-Language": "en",
            },
            timeout=10.0,
        )

        response.raise_for_status()
        results = response.json()

    except httpx.TimeoutException as exc:
        raise GeocodingError(
            "Geocoding service timed out."
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise GeocodingError(
            f"Geocoding service returned HTTP {exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise GeocodingError(
            "Unable to connect to geocoding service."
        ) from exc

    if not results:
        raise LocationNotFoundError(
            f"Location not found: {query}"
        )

    result = results[0]

    try:
        return {
            "latitude": float(result["lat"]),
            "longitude": float(result["lon"]),
            "display_name": result["display_name"],
        }

    except (KeyError, TypeError, ValueError) as exc:
        raise GeocodingError(
            "Invalid location data received."
        ) from exc


def geocode_address(address: str) -> dict[str, Any]:
    """Convert an address into geographic coordinates."""

    if not address or not address.strip():
        raise ValueError("Address cannot be empty.")

    normalized_address = " ".join(address.split())

    return _search_location(normalized_address)


@lru_cache(maxsize=256)
def reverse_geocode_coordinates(
    latitude: float,
    longitude: float,
) -> dict[str, Any]:
    """Convert selected map coordinates into a readable address."""

    if not (
        -90 <= latitude <= 90
        and -180 <= longitude <= 180
    ):
        raise ValueError("Invalid map coordinates.")

    _respect_rate_limit()

    try:
        response = httpx.get(
            "https://nominatim.openstreetmap.org/reverse",
            params={
                "lat": latitude,
                "lon": longitude,
                "format": "jsonv2",
                "addressdetails": 1,
                "zoom": 18,
            },
            headers={
                "User-Agent": USER_AGENT,
                "Accept-Language": "en",
            },
            timeout=10.0,
        )

        response.raise_for_status()
        result = response.json()

    except httpx.TimeoutException as exc:
        raise GeocodingError(
            "Reverse geocoding service timed out."
        ) from exc

    except httpx.HTTPStatusError as exc:
        raise GeocodingError(
            f"Reverse geocoding returned HTTP {exc.response.status_code}."
        ) from exc

    except httpx.RequestError as exc:
        raise GeocodingError(
            "Unable to connect to reverse geocoding service."
        ) from exc

    if not result.get("display_name"):
        raise LocationNotFoundError(
            "No address found at the selected map location."
        )

    return {
        "latitude": latitude,
        "longitude": longitude,
        "display_name": result["display_name"],
    }
