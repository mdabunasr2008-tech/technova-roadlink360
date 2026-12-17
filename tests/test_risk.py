import unittest

from roadlink.config import Config
from roadlink.risk import Level, Observation, evaluate, stopping_distance_m


class RiskTests(unittest.TestCase):
    def setUp(self):
        self.cfg = Config()

    def obs(self, speed, dist, ped=False, approaching=True):
        return Observation(ts=0.0, speed_kmh=speed, approaching=approaching,
                           distance_m=dist, pedestrian_in_zone=ped)

    def test_stopping_distance(self):
        # 10 m/s: 10*1.5 + 100/(2*3.4)
        self.assertAlmostEqual(stopping_distance_m(10.0, 1.5, 3.4), 15 + 100 / 6.8, places=6)

    def test_stopping_distance_rejects_bad_deceleration(self):
        with self.assertRaises(ValueError):
            stopping_distance_m(10.0, 1.5, 0.0)

    def test_blueprint_example_eta_is_four_seconds(self):
        a = evaluate(self.obs(36, 40, ped=True), self.cfg)
        self.assertAlmostEqual(a.eta_s, 4.0, places=6)
        self.assertEqual(a.level, Level.WARNING)
        self.assertEqual(a.code, "PED_WARNING")

    def test_close_vehicle_with_pedestrian_is_critical(self):
        a = evaluate(self.obs(36, 30, ped=True), self.cfg)
        self.assertEqual(a.level, Level.CRITICAL)
        self.assertIn("PEDESTRIAN", a.text)

    def test_slow_distant_vehicle_with_pedestrian_is_no_risk(self):
        self.assertEqual(evaluate(self.obs(10, 40, ped=True), self.cfg).level, Level.NONE)

    def test_speeding_alone_is_advisory(self):
        a = evaluate(self.obs(55, 60), self.cfg)
        self.assertEqual(a.level, Level.ADVISORY)
        self.assertTrue(a.speeding)

    def test_speeding_outside_advisory_range_is_ignored(self):
        self.assertEqual(evaluate(self.obs(55, 150), self.cfg).level, Level.NONE)

    def test_receding_vehicle_is_ignored(self):
        self.assertEqual(evaluate(self.obs(80, 10, ped=True, approaching=False), self.cfg).level, Level.NONE)

    def test_stationary_target_is_ignored(self):
        self.assertEqual(evaluate(self.obs(1.0, 10, ped=True), self.cfg).level, Level.NONE)

    def test_missing_distance_uses_trigger_distance(self):
        a = evaluate(Observation(0.0, 36, True, None, True), self.cfg)
        self.assertAlmostEqual(a.eta_s, self.cfg.assumed_distance_m / 10.0)


if __name__ == "__main__":
    unittest.main()
