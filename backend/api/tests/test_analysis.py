import unittest
from datetime import datetime, timezone

from api.services.analysis import analyze_route, floor_hour
from api.services.checkpoints import build_checkpoints
from api.services.geo import cumulative_miles
from api.services.weather import location_key

LINE = [[0.0, 0.0], [0.5, 0.0], [1.0, 0.0]]  # ~69 miles east along the equator
TOTAL = cumulative_miles(LINE)[-1]
DEPART = datetime(2026, 12, 10, 8, 30, tzinfo=timezone.utc)


def flat_series(wind=10.0, rain=0.0, snow=0.0, hours=60):
    return {"wind": [wind] * hours, "rain": [rain] * hours, "snow": [snow] * hours}


class AnalyzeRouteTests(unittest.TestCase):
    def setUp(self):
        self.cps = build_checkpoints(LINE, TOTAL, 7200, 25, DEPART)
        self.route = {"id": "r1", "number": 1, "distance_mi": TOTAL, "duration_s": 7200, "checkpoints": self.cps}
        self.base = floor_hour(DEPART)

    def series_for(self, overrides=None):
        out = {location_key(c["lat"], c["lon"]): flat_series() for c in self.cps}
        for i, s in (overrides or {}).items():
            out[location_key(self.cps[i]["lat"], self.cps[i]["lon"])] = s
        return out

    def test_weather_is_read_at_each_checkpoints_eta_not_departure(self):
        # checkpoint 1 is reached ~43 min after the 08:30 departure -> hour index 1 (09:00 rounded from 09:13)
        wind = [10.0] * 60
        wind[1] = 50.0  # only the 09:00 hour is windy
        result = analyze_route(self.route, self.series_for({1: {**flat_series(), "wind": wind}}), self.base, 35_000)
        self.assertEqual(result["checkpoints"][1]["risk"]["label"], "No Travel")  # 50 mph + 35,000 lb
        self.assertEqual(result["checkpoints"][0]["risk"]["label"], "Low")

    def test_stats_use_miles_not_checkpoint_counts(self):
        result = analyze_route(self.route, self.series_for({1: flat_series(wind=40)}), self.base, 20_000)
        stats = result["stats"]
        self.assertEqual(stats["high_miles"], 25.0)  # checkpoint 1 covers 25 of the ~69 miles
        self.assertEqual(stats["severe_miles"], 0.0)

    def test_missing_weather_is_excluded_and_reported(self):
        series = flat_series()
        series["wind"][1] = None
        result = analyze_route(self.route, self.series_for({1: series}), self.base, 20_000)
        self.assertIsNone(result["checkpoints"][1]["risk"])
        self.assertEqual(result["stats"]["unavailable_checkpoints"], 1)
        self.assertAlmostEqual(result["stats"]["covered_miles"], TOTAL - 25.0, places=1)

    def test_forecast_arrays_cover_0_to_48_hours(self):
        result = analyze_route(self.route, self.series_for(), self.base, 20_000)
        forecast = result["checkpoints"][0]["forecast"]
        for key in ("wind", "rain", "snow", "risk"):
            self.assertEqual(len(forecast[key]), 49)
