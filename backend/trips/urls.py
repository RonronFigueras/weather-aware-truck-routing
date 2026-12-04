from django.urls import path

from .views import (
    health_check,
    generate_routes,
    analyze_trip_view,
)


urlpatterns = [
    path("health/", health_check, name="health-check"),
    path("routes/", generate_routes, name="generate-routes"),
    path("analyze/", analyze_trip_view, name="analyze-trip"),
]