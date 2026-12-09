import unittest

from api.services.recommendation import recommend


def route(rid, number, severe, high, avg, duration_s, no_travel=0.0):
    return {
        "id": rid, "number": number, "duration_s": duration_s,
        "stats": {"severe_miles": severe, "high_miles": high, "avg_risk": avg, "no_travel_miles": no_travel},
    }


class RecommendationTests(unittest.TestCase):
    def test_fewest_severe_miles_beats_everything_else(self):
        result = recommend([
            route("a", 1, 12.0, 0.0, 0.1, 3000),   # fastest, best on every other metric
            route("b", 2, 0.0, 90.0, 1.8, 9000),   # slower, much more high risk, but no severe miles
        ])
        self.assertEqual(result["recommended_id"], "b")
        self.assertIn("severe-risk miles", result["explanation"])
        self.assertIn("0.0 mi vs 12.0 mi on Route 1", result["explanation"])

    def test_high_miles_break_a_severe_tie(self):
        result = recommend([route("a", 1, 0, 40, 0.5, 3000), route("b", 2, 0, 31, 0.9, 4000)])
        self.assertEqual(result["recommended_id"], "b")
        self.assertIn("high-risk miles", result["explanation"])

    def test_average_risk_breaks_a_severe_and_high_tie(self):
        result = recommend([route("a", 1, 0, 10, 0.80, 3000), route("b", 2, 0, 10, 0.55, 4000)])
        self.assertEqual(result["recommended_id"], "b")
        self.assertIn("average risk", result["explanation"])

    def test_travel_time_is_last_tiebreaker(self):
        result = recommend([route("a", 1, 0, 10, 0.5, 5400), route("b", 2, 0, 10, 0.5, 4800)])
        self.assertEqual(result["recommended_id"], "b")
        self.assertIn("shortest travel time", result["explanation"])
        self.assertIn("1h 20m vs 1h 30m", result["explanation"])

    def test_floating_point_noise_does_not_decide_a_tie(self):
        result = recommend([route("a", 1, 0.0000001, 10.04, 0.5, 5400), route("b", 2, 0.0, 10.0, 0.5, 4800)])
        self.assertEqual(result["recommended_id"], "b")  # tie on severe/high/avg -> faster route wins
        self.assertIn("shortest travel time", result["explanation"])

    def test_identical_routes_pick_lowest_number(self):
        result = recommend([route("b", 2, 0, 0, 0.0, 100), route("a", 1, 0, 0, 0.0, 100)])
        self.assertEqual(result["recommended_id"], "a")

    def test_single_route(self):
        result = recommend([route("a", 1, 0, 0, 0.0, 100)])
        self.assertEqual(result["recommended_id"], "a")
        self.assertIn("Only one route", result["explanation"])

    def test_ranking_notes_explain_losers(self):
        result = recommend([route("a", 1, 12.0, 0, 0.1, 3000), route("b", 2, 0.0, 0, 0.2, 3500)])
        loser = [r for r in result["ranking"] if r["id"] == "a"][0]
        self.assertEqual(loser["rank"], 2)
        self.assertIn("More severe-risk miles than Route 2", loser["note"])

    def test_warns_when_recommended_route_has_no_travel_miles(self):
        result = recommend([route("a", 1, 0, 0, 1.0, 100, no_travel=8.0)])
        self.assertEqual(len(result["warnings"]), 1)
        self.assertIn("No Travel", result["warnings"][0])
