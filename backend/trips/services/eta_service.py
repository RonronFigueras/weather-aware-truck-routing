
from bisect import bisect_left
from datetime import datetime, timedelta, timezone
import math


def build_time_profile(route):
    """Build cumulative distance and travel-time profiles."""

    total_distance = float(route["distance"])
    total_duration = float(route["duration"])

    if (
        not math.isfinite(total_distance)
        or not math.isfinite(total_duration)
        or total_distance <= 0
        or total_duration <= 0
    ):
        raise ValueError("Invalid route distance or duration.")

    distances = [0.0]
    durations = [0.0]

    for leg in route.get("legs", []):
        for step in leg.get("steps", []):
            distance = float(step.get("distance", 0))
            duration = float(step.get("duration", 0))

            if (
                not math.isfinite(distance)
                or not math.isfinite(duration)
                or distance < 0
                or duration < 0
            ):
                raise ValueError("Invalid route step.")

            distances.append(distances[-1] + distance)
            durations.append(durations[-1] + duration)

    # Use route-level estimation if step data is unavailable
    # or does not reasonably match the route totals.
    if (
        distances[-1] <= 0
        or durations[-1] <= 0
        or not math.isclose(
            distances[-1], total_distance, rel_tol=0.02
        )
        or not math.isclose(
            durations[-1], total_duration, rel_tol=0.02
        )
    ):
        return (
            [0.0, total_distance],
            [0.0, total_duration],
            "distance_proportional",
        )

    # Normalize small differences caused by rounding.
    distances = [
        d / distances[-1] * total_distance
        for d in distances
    ]

    durations = [
        t / durations[-1] * total_duration
        for t in durations
    ]

    return distances, durations, "route_steps"


def add_checkpoint_etas(
    checkpoints,
    route,
    departure_time: datetime,
):
    """Calculate an estimated arrival time for each checkpoint."""

    if departure_time.utcoffset() is None:
        raise ValueError("Departure time must include a timezone.")

    departure_time = departure_time.astimezone(timezone.utc)

    distances, durations, method = build_time_profile(route)

    results = []

    for checkpoint in checkpoints:
        target = checkpoint["distance_meters"]

        if target <= 0:
            elapsed_seconds = 0.0

        elif target >= distances[-1]:
            elapsed_seconds = durations[-1]

        else:
            index = bisect_left(distances, target)

            start_distance = distances[index - 1]
            end_distance = distances[index]

            start_time = durations[index - 1]
            end_time = durations[index]

            ratio = (
                (target - start_distance)
                / (end_distance - start_distance)
            )

            elapsed_seconds = (
                start_time
                + ratio * (end_time - start_time)
            )

        arrival_time = departure_time + timedelta(
            seconds=elapsed_seconds
        )

        results.append({
            **checkpoint,
            "elapsed_seconds": round(elapsed_seconds, 2),
            "eta": arrival_time.isoformat(),
            "eta_method": method,
        })

    return results
