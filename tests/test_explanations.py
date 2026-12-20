# FogRoute AI
import os
from unittest import TestCase
from unittest.mock import patch
from backend.api import explain
from backend.journey import plan
from tests.test_journey import TRIP


class ExplanationTests(TestCase):
    @patch.dict(os.environ, MODEL_ID="")
    def test_tradeoffs(self):
        fog = dict(TRIP, mode="fog")
        self.assertIn("₹150 more and arrives 5 h 50 min earlier", explain(plan(fog))["text"])
        night = explain(plan(dict(fog, choice="Night train")))["text"]
        self.assertIn("10 min short", night)
        self.assertIn("saves ₹150 and arrives 5 h 50 min later", night)

    @patch.dict(os.environ, MODEL_ID="test", TABLE="Trips")
    @patch("backend.api.client")
    def test_limit(self, client):
        client.return_value.update_item.side_effect = RuntimeError("limit")
        self.assertEqual(explain(plan(TRIP))["source"], "Local rules")
        client.return_value.converse.assert_not_called()

    @patch.dict(os.environ, MODEL_ID="test", TABLE="Trips")
    @patch("backend.api.client")
    def test_truncated(self, client):
        client.return_value.converse.return_value = dict(
            output={"message":{"content":[{"text":"unfinished"}]}}, stopReason="max_tokens")
        self.assertEqual(explain(plan(TRIP))["source"], "Local rules")
        client.return_value.update_item.assert_called_once()
        client.return_value.converse.assert_called_once()

    @patch.dict(os.environ, MODEL_ID="test")
    @patch("backend.api.client")
    @patch("backend.journey.weather", side_effect=TimeoutError)
    def test_missing_weather(self, weather, client):
        self.assertEqual(explain(plan(dict(TRIP,mode="live")))["source"], "Local rules")
        client.assert_not_called()
