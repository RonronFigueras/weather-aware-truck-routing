
from .checkpoint_service import METERS_PER_MILE
from .risk_engine import RISK_LEVELS


def summarize_route(route, checkpoints):
    """Calculate distance-weighted route risk metrics."""

    if len(checkpoints) < 2:
        raise ValueError("At least two checkpoints are required.")

    risk_distances = {
        level: 0.0
        for level in RISK_LEVELS.values()
    }

    total_distance = float(route["distance"])
    weighted_risk = 0.0

    scores = [
        checkpoint["risk"]["score"]
        for checkpoint in checkpoints
    ]

    for start, end in zip(checkpoints, checkpoints[1:]):

        segment_distance = (
            end["distance_meters"]
            - start["distance_meters"]
        )

        if segment_distance <= 0:
            raise ValueError("Invalid checkpoint distance.")

        start_score = start["risk"]["score"]
        end_score = end["risk"]["score"]

        # Determine conservative segment risk.
        if 4 in (start_score, end_score):
            segment_score = 4

        elif None in (start_score, end_score):
            segment_score = None

        else:
            segment_score = max(start_score, end_score)

        level = RISK_LEVELS[segment_score]

        risk_distances[level] += segment_distance

        if segment_score is not None:
            weighted_risk += (
                segment_distance * segment_score
            )

    risk_miles = {
        level: distance / METERS_PER_MILE
        for level, distance in risk_distances.items()
    }

    has_no_travel = 4 in scores
    has_unknown = None in scores

    return {
        "distance_miles": (
            total_distance / METERS_PER_MILE
        ),
        "duration_seconds": route["duration"],
        "low_miles": risk_miles["low"],
        "moderate_miles": risk_miles["moderate"],
        "high_miles": risk_miles["high"],
        "severe_miles": risk_miles["severe"],
        "no_travel_miles": risk_miles["no_travel"],
        "unknown_miles": risk_miles["unknown"],
        "average_risk": (
            None if has_unknown
            else weighted_risk / total_distance
        ),
        "has_no_travel": has_no_travel,
        "has_unknown_weather": has_unknown,
        "eligible": not has_no_travel and not has_unknown,
    }


def rank_routes(route_results):
    """Rank eligible routes using assessment priorities."""

    eligible_routes = [
        route
        for route in route_results
        if route["summary"]["eligible"]
    ]

    ranked = sorted(
        eligible_routes,
        key=lambda route: (
            route["summary"]["severe_miles"],
            route["summary"]["high_miles"],
            route["summary"]["average_risk"],
            route["summary"]["duration_seconds"],
        ),
    )

    return {
        "recommended_route_id": (
            ranked[0]["route_id"]
            if ranked else None
        ),
        "ranked_route_ids": [
            route["route_id"]
            for route in ranked
        ],
    }
