# FogRoute AI
from unittest import TestCase
from unittest.mock import patch
from backend.journey import plan

TRIP = dict(start="Delhi", hub="Lucknow", end="Patna", depart="2026-12-19T04:00",
            transfer=25, mode="clear")


class JourneyTests(TestCase):
    def test_clear(self):
        self.assertEqual(plan(TRIP)["margin"], 185)

    def test_fog(self):
        r = plan(dict(TRIP, mode="fog"))
        self.assertEqual((r["margin"], r["pick"]["name"]), (-10, "Intercity rail"))
        self.assertEqual(len(r["options"]), 2)

    def test_invalid(self):
        for field, value in [("transfer",0), ("hub","Mumbai"), ("depart","bad"), ("choice","bad")]:
            with self.assertRaises(ValueError):
                plan({**TRIP, field:value})

    def test_midnight(self):
        self.assertIn("20 Dec", plan(dict(TRIP, depart="2026-12-19T22:00"))["scheduled"])

    @patch("backend.journey.weather", side_effect=TimeoutError)
    def test_offline(self, _):
        self.assertEqual(plan(dict(TRIP, mode="live"))["status"], "Unknown")

    @patch("backend.journey.weather", return_value=(300,7,"test"))
    def test_tight(self, _):
        self.assertEqual(plan(dict(TRIP, mode="live", transfer=60))["status"], "Tight")

    def test_priorities(self):
        for priority, clear, fog in [
            ("balanced", "Original train", "Intercity rail"),
            ("fastest", "Original train", "Intercity rail"),
            ("cheapest", "Original train", "Night train"),
            ("buffer", "Night train", "Night train"),
        ]:
            for mode, expected in [("clear", clear), ("fog", fog)]:
                with self.subTest(priority=priority, mode=mode):
                    r = plan(dict(TRIP, mode=mode, preference=priority))
                    self.assertEqual(r["pick"]["name"], expected)
                    self.assertTrue(all(o["buffer"] >= 0 for o in r["options"]))

    def test_manual_override(self):
        r = plan(dict(TRIP, mode="fog", preference="cheapest", choice="Intercity rail"))
        self.assertEqual(r["options"][0]["name"], "Night train")
        self.assertEqual(r["pick"]["name"], "Intercity rail")
        with self.assertRaises(ValueError):
            plan(dict(TRIP, preference="unknown"))
