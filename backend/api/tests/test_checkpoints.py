import unittest
from datetime import datetime, timezone

from api.services.checkpoints import build_checkpoints, segment_miles
from api.services.geo import cumulative_miles, thin_for_display

DEPART = datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc)
# ~69.1 miles due east along the equator (1 degree of longitude)
LINE = [[0.0, 0.0], [0.25, 0.0], [0.5, 0.0], [0.75, 0.0], [1.0, 0.0]]
TOTAL_MI = cumulative_miles(LINE)[-1]


class CheckpointTests(unittest.TestCase):
    def test_spacing_and_destination(self):
        cps = build_checkpoints(LINE, TOTAL_MI, 7200, 25, DEPART)
        self.assertEqual([c["distance_mi"] for c in cps[:3]], [0.0, 25.0, 50.0])
        self.assertAlmostEqual(cps[-1]["distance_mi"], TOTAL_MI, places=1)
        self.assertEqual(cps[-1]["lon"], 1.0)
        self.assertEqual(len(cps), 4)

    def test_points_lie_on_the_route(self):
        cps = build_checkpoints(LINE, TOTAL_MI, 7200, 10, DEPART)
        for c in cps:
            self.assertAlmostEqual(c["lat"], 0.0, places=6)
        self.assertAlmostEqual(cps[1]["lon"], 10 / TOTAL_MI, places=3)

    def test_eta_progresses_with_distance(self):
        cps = build_checkpoints(LINE, TOTAL_MI, 7200, 25, DEPART)
        self.assertEqual(cps[0]["eta"], "2026-12-10T08:00:00Z")
        self.assertEqual(cps[-1]["eta"], "2026-12-10T10:00:00Z")
        elapsed = [c["elapsed_s"] for c in cps]
        self.assertEqual(elapsed, sorted(elapsed))
        self.assertAlmostEqual(cps[1]["elapsed_s"], 7200 * 25 / TOTAL_MI, delta=2)

    def test_segment_durations_shape_the_eta(self):
        # first segment takes 3x longer than the others -> 25 miles is reached later than at constant speed
        slow_first = [3000, 1000, 1000, 1000]
        cps = build_checkpoints(LINE, TOTAL_MI, 6000, 25, DEPART, slow_first)
        constant = build_checkpoints(LINE, TOTAL_MI, 6000, 25, DEPART)
        self.assertGreater(cps[1]["elapsed_s"], constant[1]["elapsed_s"])
        self.assertEqual(cps[-1]["elapsed_s"], 6000)

    def test_mismatched_durations_fall_back_to_constant_speed(self):
        a = build_checkpoints(LINE, TOTAL_MI, 6000, 25, DEPART, [1, 2])
        b = build_checkpoints(LINE, TOTAL_MI, 6000, 25, DEPART)
        self.assertEqual(a, b)

    def test_deterministic(self):
        self.assertEqual(build_checkpoints(LINE, TOTAL_MI, 7200, 10, DEPART), build_checkpoints(LINE, TOTAL_MI, 7200, 10, DEPART))

    def test_no_checkpoint_hugging_the_destination(self):
        cps = build_checkpoints(LINE, 50.2, 3600, 25, DEPART)  # 50.0 is within 0.5 mi of the end
        self.assertEqual([c["distance_mi"] for c in cps], [0.0, 25.0, 50.2])

    def test_degenerate_geometry_raises(self):
        with self.assertRaises(ValueError):
            build_checkpoints([[0, 0]], 10, 100, 10, DEPART)


class SegmentMilesTests(unittest.TestCase):
    def test_sums_to_total(self):
        d = [0, 25, 50, 69.1]
        self.assertAlmostEqual(sum(segment_miles(d, 69.1)), 69.1, places=6)

    def test_origin_and_destination_cover_half_segments(self):
        self.assertEqual(segment_miles([0, 25, 50], 50), [12.5, 25.0, 12.5])


class ThinningTests(unittest.TestCase):
    def test_keeps_endpoints_and_drops_close_points(self):
        coords = [[0, 0], [0.0001, 0], [0.0002, 0], [0.5, 0], [1.0, 0]]
        thinned = thin_for_display(coords, min_gap_mi=1)
        self.assertEqual(thinned[0], [0.0, 0.0])
        self.assertEqual(thinned[-1], [0.0, 1.0])
        self.assertLess(len(thinned), len(coords))
