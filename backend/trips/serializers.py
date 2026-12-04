
import math
from datetime import datetime

from rest_framework import serializers


class RouteRequestSerializer(serializers.Serializer):
    origin = serializers.CharField(
        max_length=500,
        trim_whitespace=True,
    )

    destination = serializers.CharField(
        max_length=500,
        trim_whitespace=True,
    )


class MapCoordinatesSerializer(serializers.Serializer):
    latitude = serializers.FloatField(
        min_value=-90,
        max_value=90,
    )

    longitude = serializers.FloatField(
        min_value=-180,
        max_value=180,
    )


class TripAnalysisRequestSerializer(RouteRequestSerializer):

    departure_time = serializers.CharField()

    load_weight = serializers.FloatField(
        min_value=0,
    )

    interval_miles = serializers.ChoiceField(
        choices=[10, 25, 50],
        default=25,
    )

    origin_coordinates = MapCoordinatesSerializer(
        required=False,
        allow_null=True,
    )

    destination_coordinates = MapCoordinatesSerializer(
        required=False,
        allow_null=True,
    )

    def validate_departure_time(self, value):
        try:
            departure = datetime.fromisoformat(value)
        except ValueError:
            raise serializers.ValidationError(
                "Invalid departure date/time."
            )

        if departure.utcoffset() is None:
            raise serializers.ValidationError(
                "Departure time must include a timezone."
            )

        return departure

    def validate_load_weight(self, value):
        if not math.isfinite(value):
            raise serializers.ValidationError(
                "Invalid load weight."
            )

        return value


class ReverseGeocodeSerializer(serializers.Serializer):

    latitude = serializers.FloatField(
        min_value=-90,
        max_value=90,
    )

    longitude = serializers.FloatField(
        min_value=-180,
        max_value=180,
    )
