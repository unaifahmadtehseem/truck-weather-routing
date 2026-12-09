import unittest

from api.services.risk import (
    HIGH, LOW, MODERATE, NO_TRAVEL, SEVERE,
    apply_load_rules, assess_conditions, average_label, classify_rain, classify_snow, classify_wind,
    summarize_levels,
)


class WindTests(unittest.TestCase):
    def test_boundaries(self):
        cases = {
            0: LOW, 24.9: LOW, 25: MODERATE, 34.9: MODERATE, 35: HIGH, 44.9: HIGH,
            45: SEVERE, 54.9: SEVERE, 55: NO_TRAVEL, 80: NO_TRAVEL,
        }
        for mph, expected in cases.items():
            with self.subTest(mph=mph):
                self.assertEqual(classify_wind(mph), expected)


class RainTests(unittest.TestCase):
    def test_boundaries(self):
        cases = {
            0: LOW, 0.099: LOW, 0.10: MODERATE, 0.249: MODERATE,
            0.25: HIGH,  # overlap in the PDF -> higher risk
            0.499: HIGH, 0.50: SEVERE, 1.00: SEVERE, 1.01: NO_TRAVEL,
        }
        for rate, expected in cases.items():
            with self.subTest(rate=rate):
                self.assertEqual(classify_rain(rate), expected)


class SnowTests(unittest.TestCase):
    def test_boundaries(self):
        cases = {
            0: LOW, 0.49: LOW, 0.5: MODERATE, 0.99: MODERATE, 1.0: HIGH,
            1.99: HIGH, 2.0: SEVERE, 3.0: SEVERE, 3.01: NO_TRAVEL,
        }
        for rate, expected in cases.items():
            with self.subTest(rate=rate):
                self.assertEqual(classify_snow(rate), expected)


class LoadRuleTests(unittest.TestCase):
    def test_wind_55_is_no_travel_for_any_load(self):
        self.assertEqual(apply_load_rules(55, 1, LOW), NO_TRAVEL)

    def test_45_to_54_wind_no_travel_only_above_30000(self):
        self.assertEqual(apply_load_rules(45, 30_000, SEVERE), SEVERE)  # exactly 30,000 -> not triggered
        self.assertEqual(apply_load_rules(45, 30_001, SEVERE), NO_TRAVEL)
        self.assertEqual(apply_load_rules(54, 50_000, SEVERE), NO_TRAVEL)

    def test_35_to_44_wind_severe_only_above_40000(self):
        self.assertEqual(apply_load_rules(35, 40_000, HIGH), HIGH)  # exactly 40,000 -> not triggered
        self.assertEqual(apply_load_rules(35, 40_001, HIGH), SEVERE)
        self.assertEqual(apply_load_rules(44, 60_000, HIGH), SEVERE)

    def test_below_35_wind_has_no_load_rule(self):
        self.assertEqual(apply_load_rules(34, 80_000, MODERATE), MODERATE)

    def test_load_rule_never_lowers_risk(self):
        # heavy rain already makes this Severe-or-worse; a 35-44 mph wind rule must not weaken it
        self.assertEqual(apply_load_rules(40, 50_000, NO_TRAVEL), NO_TRAVEL)


class CombinationTests(unittest.TestCase):
    def test_worst_condition_wins(self):
        a = assess_conditions(wind_mph=10, rain_in_hr=0.6, snow_in_hr=0.5, load_lb=20_000)
        self.assertEqual(a.level, SEVERE)
        self.assertIn("Rain", a.reason)

    def test_other_conditions_do_not_weaken_risk(self):
        a = assess_conditions(wind_mph=46, rain_in_hr=0.0, snow_in_hr=0.0, load_lb=20_000)
        self.assertEqual(a.level, SEVERE)
        b = assess_conditions(wind_mph=46, rain_in_hr=0.12, snow_in_hr=0.6, load_lb=20_000)
        self.assertEqual(b.level, SEVERE)

    def test_heavy_load_raises_wind_to_no_travel(self):
        a = assess_conditions(wind_mph=50, rain_in_hr=0, snow_in_hr=0, load_lb=35_000)
        self.assertEqual(a.level, NO_TRAVEL)
        self.assertIn("raises risk", a.reason)

    def test_heavy_load_raises_high_wind_to_severe(self):
        a = assess_conditions(wind_mph=38, rain_in_hr=0, snow_in_hr=0, load_lb=45_000)
        self.assertEqual(a.level, SEVERE)

    def test_calm_is_low(self):
        self.assertEqual(assess_conditions(5, 0, 0, 80_000).level, LOW)


class SummaryTests(unittest.TestCase):
    def test_miles_and_average(self):
        s = summarize_levels([LOW, HIGH, SEVERE, None], [10, 10, 5, 99])
        self.assertEqual(s["high_miles"], 10)
        self.assertEqual(s["severe_miles"], 5)
        self.assertEqual(s["covered_miles"], 25)
        self.assertEqual(s["unavailable_checkpoints"], 1)
        self.assertAlmostEqual(s["avg_risk"], (0 * 10 + 2 * 10 + 3 * 5) / 25, places=3)
        self.assertEqual(s["worst_label"], "Severe")

    def test_average_label(self):
        self.assertEqual(average_label(0.49), "Low")
        self.assertEqual(average_label(0.5), "Moderate")
        self.assertEqual(average_label(3.6), "No Travel")
