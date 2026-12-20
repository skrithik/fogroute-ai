# FogRoute AI
import io
import json
import os
from unittest import TestCase
from unittest.mock import patch
from backend.api import api
from tests.test_journey import TRIP


@patch.dict(os.environ, GEMINI_PARAMETER="/fogroute/demo/gemini-key", TABLE="Trips")
@patch("backend.api.HTTPSConnection")
@patch("backend.api.client")
class GeminiTests(TestCase):
    def test_request(self, client, connection):
        client.return_value.get_parameter.return_value = {"Parameter":{"Value":"test-secret"}}
        parts = [{"thought":True,"text":"internal"}, {"text":"rebook"}]
        response = io.BytesIO(json.dumps({"candidates":[dict(finishReason="STOP",
                                                             content=dict(parts=parts))]}).encode())
        response.status = 200
        connection.return_value.getresponse.return_value = response
        _, reply = api("POST","/api/explain",dict(TRIP,mode="fog",secret="private-token"))
        self.assertEqual(reply["source"],"Google Gemini tip")
        self.assertIn("Check rebooking",reply["text"])
        self.assertIn("नई सीट",reply["text_hi"])
        self.assertIn("10 मिनट कम",reply["text_hi"])
        self.assertIn("₹150",reply["text_hi"])
        self.assertIn("5 घंटे 50 मिनट पहले",reply["text_hi"])
        connection.return_value.request.assert_called_once()
        self.assertIn("10 min short",reply["text"])
        client.return_value.update_item.assert_called_once()
        client.return_value.get_parameter.assert_called_once_with(
            Name="/fogroute/demo/gemini-key", WithDecryption=True)
        request = connection.return_value.request.call_args.kwargs
        self.assertNotIn("private-token",request["body"])
        self.assertNotIn("test-secret",request["body"])
        self.assertEqual(request["headers"]["x-goog-api-key"],"test-secret")

    def test_reject_invented_margin(self, client, connection):
        client.return_value.get_parameter.return_value = {"Parameter":{"Value":"test-secret"}}
        parts = [{"text":"You have 10 more minutes to catch the train."}]
        response = io.BytesIO(json.dumps({"candidates":[dict(finishReason="STOP",
                                                             content=dict(parts=parts))]}).encode())
        response.status = 200
        connection.return_value.getresponse.return_value = response
        _, reply = api("POST","/api/explain",dict(TRIP,mode="fog"))
        self.assertEqual(reply["source"],"Local rules")
        self.assertIn("10 min short",reply["text"])

    def test_hindi_comparison_without_ai(self, client, connection):
        with patch.dict(os.environ, GEMINI_PARAMETER="", MODEL_ID=""):
            _, reply = api("POST","/api/explain",dict(TRIP,mode="fog",preference="cheapest"))
            self.assertIn("₹150 की बचत",reply["text_hi"])
            self.assertIn("5 घंटे 50 मिनट बाद",reply["text_hi"])
            self.assertIn("बिना अतिरिक्त",api("POST","/api/explain",TRIP)[1]["text_hi"])
            with patch("backend.journey.weather",side_effect=TimeoutError):
                _, offline = api("POST","/api/explain",dict(TRIP,mode="live"))
                self.assertIn("उपलब्ध नहीं", offline["text_hi"])
        connection.assert_not_called()

    def test_rate_limit(self, client, connection):
        client.return_value.get_parameter.return_value = {"Parameter":{"Value":"test-secret"}}
        connection.return_value.getresponse.return_value.status = 429
        self.assertEqual(api("POST","/api/explain",TRIP)[1]["source"],"Local rules")

    def test_missing_parameter(self, client, connection):
        client.return_value.get_parameter.side_effect = RuntimeError()
        self.assertEqual(api("POST","/api/explain",TRIP)[1]["source"],"Local rules")
        connection.assert_not_called()
