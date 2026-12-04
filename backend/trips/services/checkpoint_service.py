
import math
from bisect import bisect_left


EARTH_RADIUS_METERS = 6371000
METERS_PER_MILE = 1609.344


def haversine_distance(point_a, point_b):
    """Calculate geographic distance in meters."""

    lon1, lat1 = map(math.radians, point_a)
    lon2, lat2 = map(math.radians, point_b)

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = min(1.0, max(0.0, a))

    return (
        2
        * EARTH_RADIUS_METERS
        * math.asin(math.sqrt(a))
    )


def generate_checkpoints(
    geometry,
    distance_meters,
    interval_miles=25,
):
    """Generate distance-based checkpoints along a route."""

    if interval_miles not in (10, 25, 50):
        raise ValueError("Interval must be 10, 25, or 50 miles.")

    if geometry.get("type") != "LineString":
        raise ValueError("Invalid route geometry.")

    coordinates = geometry.get("coordinates", [])

    if len(coordinates) < 2:
        raise ValueError("Route must contain at least two points.")

    if not math.isfinite(distance_meters) or distance_meters <= 0:
        raise ValueError("Invalid route distance.")

    # Calculate cumulative geometry distances.
    cumulative = [0.0]

    for index in range(1, len(coordinates)):
        segment_distance = haversine_distance(
            coordinates[index - 1],
            coordinates[index],
        )

        cumulative.append(
            cumulative[-1] + segment_distance
        )

    geometry_distance = cumulative[-1]

    if geometry_distance <= 0:
        raise ValueError("Route geometry has zero length.")

    # Generate target checkpoint distances.
    interval_meters = interval_miles * METERS_PER_MILE

    targets = [0.0]
    current_distance = interval_meters

    while current_distance < distance_meters - 0.000001:
        targets.append(current_distance)
        current_distance += interval_meters

    targets.append(distance_meters)

    checkpoints = []

    for index, target in enumerate(targets):

        if target == 0:
            longitude, latitude = coordinates[0]

        elif target == distance_meters:
            longitude, latitude = coordinates[-1]

        else:
            geometry_target = (
                target / distance_meters
            ) * geometry_distance

            segment_index = bisect_left(
                cumulative,
                geometry_target,
            )

            start = coordinates[segment_index - 1]
            end = coordinates[segment_index]

            segment_start = cumulative[segment_index - 1]
            segment_end = cumulative[segment_index]

            ratio = (
                (geometry_target - segment_start)
                / (segment_end - segment_start)
            )

            longitude = start[0] + ratio * (end[0] - start[0])
            latitude = start[1] + ratio * (end[1] - start[1])

        checkpoints.append({
            "checkpoint_id": index + 1,
            "latitude": latitude,
            "longitude": longitude,
            "distance_meters": target,
            "distance_miles": round(
                target / METERS_PER_MILE, 2
            ),
        })

    return checkpoints
