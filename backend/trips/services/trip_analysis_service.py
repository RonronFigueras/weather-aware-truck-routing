
import math
from datetime import datetime, timezone

from .geocoding_service import geocode_address
from .routing_service import get_truck_routes
from .checkpoint_service import generate_checkpoints
from .eta_service import add_checkpoint_etas
from .weather_service import fetch_hourly_forecasts
from .weather_matching_service import match_weather_to_etas
from .risk_engine import add_checkpoint_risks
from .recommendation_service import summarize_route, rank_routes


def analyze_trip(
    origin_address,
    destination_address,
    departure_time: datetime,
    load_weight,
    interval_miles=25,
    origin_coordinates=None,
    destination_coordinates=None,
):
    """Execute the complete weather-aware trip analysis."""

    # Validate trip parameters.
    if departure_time.utcoffset() is None:
        raise ValueError("Departure time must include a timezone.")

    if interval_miles not in (10, 25, 50):
        raise ValueError("Invalid checkpoint interval.")

    load_weight = float(load_weight)

    if not math.isfinite(load_weight) or load_weight < 0:
        raise ValueError("Invalid load weight.")

    departure_time = departure_time.astimezone(timezone.utc)

    # Step 1: Resolve origin and destination.
    origin = (
        {
            **origin_coordinates,
            "display_name": origin_address,
        }
        if origin_coordinates is not None
        else geocode_address(origin_address)
    )

    destination = (
        {
            **destination_coordinates,
            "display_name": destination_address,
        }
        if destination_coordinates is not None
        else geocode_address(destination_address)
    )

    # Step 2: Generate route alternatives.
    routes = get_truck_routes(origin, destination)

    all_checkpoints = []
    checkpoint_ranges = []

    # Step 3: Generate checkpoints and calculate ETAs.
    for route in routes:

        checkpoints = generate_checkpoints(
            route["geometry"],
            route["distance"],
            interval_miles,
        )

        checkpoints = add_checkpoint_etas(
            checkpoints,
            route,
            departure_time,
        )
        start = len(all_checkpoints)

        all_checkpoints.extend(checkpoints)

        end = len(all_checkpoints)

        checkpoint_ranges.append((start, end))

    # Step 4: Retrieve weather in batches across all routes.
    forecasts = fetch_hourly_forecasts(all_checkpoints)

    # Step 5: Match weather to checkpoint ETAs.
    matched_checkpoints = match_weather_to_etas(forecasts)

    route_results = []

    for index, route in enumerate(routes):

        start, end = checkpoint_ranges[index]

        checkpoints = matched_checkpoints[start:end]

        # Step 6: Calculate checkpoint risk.
        checkpoints = add_checkpoint_risks(
            checkpoints,
            load_weight,
        )

        # Step 7: Calculate route risk summary.
        summary = summarize_route(route, checkpoints)

        route_results.append({
            "route_id": index + 1,
            "distance_meters": route["distance"],
            "duration_seconds": route["duration"],
            "geometry": route["geometry"],
            "checkpoints": checkpoints,
            "checkpoint_count": len(checkpoints),
            "arrival_time": checkpoints[-1]["eta"],
            "summary": summary,
        })

    # Step 8: Rank routes.
    recommendation = rank_routes(route_results)

    warnings = []

    if len(route_results) < 3:
        warnings.append(
            "Fewer than three route alternatives are available."
        )

    if recommendation["recommended_route_id"] is None:
        warnings.append(
            "No route qualifies for recommendation under the risk rules."
        )

    return {
        "origin": origin,
        "destination": destination,
        "departure_time": departure_time.isoformat(),
        "load_weight": load_weight,
        "interval_miles": interval_miles,
        "route_count": len(route_results),
        "routes": route_results,
        "recommendation": recommendation,
        "warnings": warnings,
    }
