
from django.test import SimpleTestCase

from trips.services.risk_engine import classify_checkpoint


class RiskEngineTests(SimpleTestCase):

    def classify(self, wind=0, rain=0, snow=0, load=0):
        return classify_checkpoint(
            {
                "wind_mph": wind,
                "rain_in_hr": rain,
                "snow_in_hr": snow,
            },
            load,
        )

    def test_wind_thresholds(self):
        cases = [
            (24.99, "low"),
            (25, "moderate"),
            (34.99, "moderate"),
            (35, "high"),
            (44.99, "high"),
            (45, "severe"),
            (54.99, "severe"),
            (55, "no_travel"),
        ]

        for wind, expected in cases:
            with self.subTest(wind=wind):
                self.assertEqual(
                    self.classify(wind=wind)["level"],
                    expected,
                )

    def test_rain_thresholds(self):
        cases = [
            (0.099, "low"),
            (0.10, "moderate"),
            (0.249, "moderate"),
            (0.25, "high"),
            (0.499, "high"),
            (0.50, "severe"),
            (1.00, "severe"),
            (1.001, "no_travel"),
        ]

        for rain, expected in cases:
            with self.subTest(rain=rain):
                self.assertEqual(
                    self.classify(rain=rain)["level"],
                    expected,
                )

    def test_snow_thresholds(self):
        cases = [
            (0.499, "low"),
            (0.5, "moderate"),
            (0.999, "moderate"),
            (1.0, "high"),
            (1.999, "high"),
            (2.0, "severe"),
            (3.0, "severe"),
            (3.001, "no_travel"),
        ]

        for snow, expected in cases:
            with self.subTest(snow=snow):
                self.assertEqual(
                    self.classify(snow=snow)["level"],
                    expected,
                )

    def test_load_weight_rules(self):

        # 45-54 mph and load > 30,000 lb.
        self.assertEqual(
            self.classify(wind=50, load=30000)["level"],
            "severe",
        )

        self.assertEqual(
            self.classify(wind=50, load=30001)["level"],
            "no_travel",
        )

        # 35-44 mph and load > 40,000 lb.
        self.assertEqual(
            self.classify(wind=40, load=40000)["level"],
            "high",
        )

        self.assertEqual(
            self.classify(wind=40, load=40001)["level"],
            "severe",
        )

    def test_highest_weather_risk_wins(self):
        result = self.classify(
            wind=25,
            rain=0.30,
            snow=0,
        )

        self.assertEqual(result["level"], "high")

    def test_missing_weather_returns_unknown(self):
        result = self.classify(
            wind=None,
            rain=0,
            snow=0,
        )

        self.assertEqual(result["level"], "unknown")

    def test_no_travel_overrides_missing_weather(self):
        result = self.classify(
            wind=55,
            rain=None,
            snow=0,
        )

        self.assertEqual(result["level"], "no_travel")

    def test_invalid_load_weight(self):
        with self.assertRaises(ValueError):
            self.classify(wind=20, load=-1)

        with self.assertRaises(ValueError):
            self.classify(wind=20, load=float("nan"))

from trips.services.recommendation_service import (
    summarize_route,
    rank_routes,
)

from trips.services.checkpoint_service import METERS_PER_MILE


class RouteRecommendationTests(SimpleTestCase):

    def make_route(
        self,
        route_id,
        severe,
        high,
        average,
        duration,
        eligible=True,
    ):
        return {
            "route_id": route_id,
            "summary": {
                "severe_miles": severe,
                "high_miles": high,
                "average_risk": average,
                "duration_seconds": duration,
                "eligible": eligible,
            },
        }

    def test_fewest_severe_miles_has_priority(self):

        route_a = self.make_route(1, 10, 0, 0.0, 1000)
        route_b = self.make_route(2, 0, 50, 3.0, 5000)

        result = rank_routes([route_a, route_b])

        self.assertEqual(
            result["recommended_route_id"], 2
        )

    def test_fewest_high_miles_has_second_priority(self):

        route_a = self.make_route(1, 0, 20, 0.0, 1000)
        route_b = self.make_route(2, 0, 5, 3.0, 5000)

        result = rank_routes([route_a, route_b])

        self.assertEqual(
            result["recommended_route_id"], 2
        )

    def test_lowest_average_risk_has_third_priority(self):

        route_a = self.make_route(1, 0, 0, 0.8, 1000)
        route_b = self.make_route(2, 0, 0, 0.3, 5000)

        result = rank_routes([route_a, route_b])

        self.assertEqual(
            result["recommended_route_id"], 2
        )

    def test_shortest_time_breaks_final_tie(self):

        route_a = self.make_route(1, 0, 0, 0.5, 1200)
        route_b = self.make_route(2, 0, 0, 0.5, 900)

        result = rank_routes([route_a, route_b])

        self.assertEqual(
            result["recommended_route_id"], 2
        )

    def test_ineligible_routes_are_excluded(self):

        route_a = self.make_route(
            1, 0, 0, 0.0, 500, eligible=False
        )

        route_b = self.make_route(
            2, 5, 10, 1.5, 2000
        )

        result = rank_routes([route_a, route_b])

        self.assertEqual(
            result["recommended_route_id"], 2
        )

    def test_no_eligible_route_returns_none(self):

        routes = [
            self.make_route(1, 0, 0, 0.0, 500, False),
            self.make_route(2, 0, 0, 0.0, 600, False),
        ]

        result = rank_routes(routes)

        self.assertIsNone(
            result["recommended_route_id"]
        )

        self.assertEqual(
            result["ranked_route_ids"], []
        )

    def test_route_risk_exposure_uses_segment_distance(self):

        route = {
            "distance": 20 * METERS_PER_MILE,
            "duration": 3600,
        }

        checkpoints = [
            {
                "distance_meters": 0,
                "risk": {"score": 0},
            },
            {
                "distance_meters": 10 * METERS_PER_MILE,
                "risk": {"score": 2},
            },
            {
                "distance_meters": 20 * METERS_PER_MILE,
                "risk": {"score": 3},
            },
        ]

        summary = summarize_route(route, checkpoints)

        self.assertAlmostEqual(
            summary["high_miles"], 10
        )

        self.assertAlmostEqual(
            summary["severe_miles"], 10
        )

        self.assertAlmostEqual(
            summary["average_risk"], 2.5
        )

    def test_unknown_weather_makes_route_ineligible(self):

        route = {
            "distance": 20 * METERS_PER_MILE,
            "duration": 3600,
        }

        checkpoints = [
            {
                "distance_meters": 0,
                "risk": {"score": 0},
            },
            {
                "distance_meters": 10 * METERS_PER_MILE,
                "risk": {"score": None},
            },
            {
                "distance_meters": 20 * METERS_PER_MILE,
                "risk": {"score": 0},
            },
        ]

        summary = summarize_route(route, checkpoints)

        self.assertTrue(summary["has_unknown_weather"])
        self.assertFalse(summary["eligible"])
        self.assertIsNone(summary["average_risk"])

    def test_no_travel_exposure_makes_route_ineligible(self):

        route = {
            "distance": 10 * METERS_PER_MILE,
            "duration": 1800,
        }

        checkpoints = [
            {
                "distance_meters": 0,
                "risk": {"score": 0},
            },
            {
                "distance_meters": 10 * METERS_PER_MILE,
                "risk": {"score": 4},
            },
        ]

        summary = summarize_route(route, checkpoints)

        self.assertTrue(summary["has_no_travel"])
        self.assertFalse(summary["eligible"])
        self.assertAlmostEqual(
            summary["no_travel_miles"], 10
        )
