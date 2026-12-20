# FogRoute AI
import os
import tempfile
from unittest import TestCase
from unittest.mock import patch
from backend.api import api, handler
from tests.test_journey import TRIP


class ApiTests(TestCase):
    def test_link(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, DB=d+"/test.db", TABLE=""):
            _, key = api("POST","/api/share",TRIP)
            path = "/api/trip/"+key["id"]
            self.assertNotIn("secret",api("GET",path,{})[1])
            with self.assertRaises(PermissionError):
                api("POST","/api/share",dict(TRIP,id=key["id"]))
            api("POST","/api/share",dict(TRIP,**key,mode="fog"))
            self.assertEqual(api("GET",path,{})[1]["status"], "Missed")
            with patch("backend.storage.time.time",return_value=9999999999):
                self.assertEqual(api("GET",path,{})[0],404)

    def test_invalid_json(self):
        r = handler(dict(rawPath="/api/plan", requestContext={"http":{"method":"POST"}},body="["))
        self.assertEqual(r["statusCode"],400)

    def test_explain(self):
        with patch.dict(os.environ,MODEL_ID="example"), patch("backend.api.client") as sdk:
            sdk.return_value.converse.return_value={"output":{"message":{"content":[{"text":"test"}]}}}
            self.assertEqual(api("POST","/api/explain",TRIP)[1]["text"],"test")
            sdk.return_value.converse.side_effect = TimeoutError
            self.assertEqual(api("POST","/api/explain",TRIP)[1]["source"],"Local rules")
