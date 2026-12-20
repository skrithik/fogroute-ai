# FogRoute AI
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile
from backend.storage import store


class PackageTests(TestCase):
    def test_bundle(self):
        subprocess.run([sys.executable,"infrastructure/package_app.py"],check=True)
        folder = Path("infrastructure")
        template = json.loads((folder/"template.json").read_text(encoding="utf-8-sig"))
        props = template["Resources"]["Planner"]["Properties"]
        with tempfile.TemporaryDirectory() as d, ZipFile(folder/props["CodeUri"]) as z:
            self.assertEqual(len(z.namelist()),9)
            z.extractall(d)
            subprocess.run([sys.executable,"-B","-c", """
from backend.api import handler, FILES
for path in FILES:
    result = handler(dict(rawPath=path,requestContext={'http':{'method':'GET'}}))
    assert result['statusCode'] == 200 and result['body']
"""],cwd=d,check=True)

    def test_dynamodb_contract(self):
        import boto3
        from botocore.stub import Stubber
        db = boto3.client("dynamodb",region_name="ap-south-1",aws_access_key_id="test",
                          aws_secret_access_key="test")
        record = {"expires":1234}
        item = {"id":{"S":"key"},"ttl":{"N":"1234"},"data":{"S":json.dumps(record)}}
        with Stubber(db) as stub, patch("backend.storage.client",return_value=db), \
                patch.dict("os.environ",TABLE="Trips"):
            stub.add_response("put_item",{},dict(TableName="Trips",Item=item))
            stub.add_response("get_item",{"Item":item},dict(TableName="Trips",Key={"id":{"S":"key"}},ConsistentRead=True))
            store("key",record)
            self.assertEqual(store("key"),record)
            stub.assert_no_pending_responses()
