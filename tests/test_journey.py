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
