from .serializers import (
    TripAnalysisRequestSerializer,
    RouteRequestSerializer,
    ReverseGeocodeSerializer,
)
from .services.trip_analysis_service import analyze_trip
from .services.weather_service import WeatherError

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .serializers import RouteRequestSerializer

from .services.geocoding_service import (
    geocode_address,
    reverse_geocode_coordinates,
    GeocodingError,
    LocationNotFoundError,
)

from .services.routing_service import (
    get_truck_routes,
    RoutingError,
)


@api_view(["GET"])
def health_check(request):
    return Response({
        "status": "ok",
        "service": "weather-aware-truck-routing-api",
        "message": "Backend is running."
    })


@api_view(["POST"])
def generate_routes(request):

    serializer = RouteRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    origin_address = serializer.validated_data["origin"]
    destination_address = serializer.validated_data["destination"]

    try:
        # Step 1: Geocode origin and destination
        origin = geocode_address(origin_address)
        destination = geocode_address(destination_address)

        # Step 2: Generate truck routes
        routes = get_truck_routes(origin, destination)

    except LocationNotFoundError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_404_NOT_FOUND,
        )

    except (GeocodingError, RoutingError) as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    # Step 3: Normalize route results
    route_results = []

    for index, route in enumerate(routes, start=1):
        route_results.append({
            "route_id": index,
            "distance_meters": route.get("distance"),
            "duration_seconds": route.get("duration"),
            "geometry": route.get("geometry"),
            "legs": route.get("legs", []),
        })

    # Step 4: Return response
    return Response({
        "origin": origin,
        "destination": destination,
        "route_count": len(route_results),
        "routes": route_results,
    })




@api_view(["POST"])
def analyze_trip_view(request):

    serializer = TripAnalysisRequestSerializer(
        data=request.data
    )

    serializer.is_valid(raise_exception=True)

    data = serializer.validated_data

    try:
        result = analyze_trip(
            origin_address=data["origin"],
            destination_address=data["destination"],
            departure_time=data["departure_time"],
            load_weight=data["load_weight"],
            interval_miles=data["interval_miles"],
            origin_coordinates=data.get("origin_coordinates"),
            destination_coordinates=data.get("destination_coordinates"),
        )

    except LocationNotFoundError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_404_NOT_FOUND,
        )

    except (
        GeocodingError,
        RoutingError,
        WeatherError,
    ) as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    except ValueError:
        return Response(
            {"error": "Unable to analyze route data."},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    return Response(
        result,
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
def reverse_geocode_view(request):

    serializer = ReverseGeocodeSerializer(
        data=request.data
    )

    serializer.is_valid(raise_exception=True)

    data = serializer.validated_data

    try:
        result = reverse_geocode_coordinates(
            latitude=data["latitude"],
            longitude=data["longitude"],
        )

    except LocationNotFoundError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_404_NOT_FOUND,
        )

    except GeocodingError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_502_BAD_GATEWAY,
        )

    except ValueError as exc:
        return Response(
            {"error": str(exc)},
            status=status.HTTP_400_BAD_REQUEST,
        )

    return Response(
        result,
        status=status.HTTP_200_OK,
    )
