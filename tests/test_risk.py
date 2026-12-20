# FogRoute AI
from unittest import TestCase
from backend.journey import connection_risk, plan
from tests.test_journey import TRIP


class RiskTests(TestCase):
    def test_unavailable_and_missed(self):
        self.assertIsNone(connection_risk(None, 0, 140))
        self.assertEqual(connection_risk(80, 195, -10), {"score":100, "level":"High"})
        self.assertLess(connection_risk(0, 195, 0)["score"], 100)

    def test_inputs_and_bands(self):
        self.assertEqual(connection_risk(4800, 0, 185), {"score":0, "level":"Low"})
        self.assertEqual(connection_risk(800, 60, 30)["level"], "Moderate")
        for cases in [[(v, 15, 40) for v in (2000, 1000, 500, 80)],
                      [(900, d, 40) for d in (0, 15, 60, 135, 195)],
                      [(900, 60, m) for m in (90, 50, 25, 0, -5)]]:
            scores = [connection_risk(*args)["score"] for args in cases]
            self.assertEqual(scores, sorted(scores))
            self.assertGreater(scores[-1], scores[0])

    def test_preference_does_not_change_original_risk(self):
        fog = dict(TRIP, mode="fog")
        for priority in ("fastest", "cheapest", "buffer", "balanced"):
            self.assertEqual(plan(dict(fog, preference=priority))["risk"], plan(fog)["risk"])
