# FogRoute AI
"""Expiring family links with separate read and update tokens."""
import json
import os
import secrets
import sqlite3
import time
from contextlib import closing


def client(service):
    import boto3
    from botocore.config import Config
    return boto3.client(service, config=Config(connect_timeout=3, read_timeout=12,
                                               retries={"max_attempts":0}))


def store(key, record=None):
    table = os.getenv("TABLE")
    if table:
        db = client("dynamodb")
        if record:
            db.put_item(TableName=table, Item={"id":{"S":key}, "data":{"S":json.dumps(record)},
                                               "ttl":{"N":str(record["expires"])}})
            return
        row = db.get_item(TableName=table, Key={"id":{"S":key}}, ConsistentRead=True).get("Item")
        return json.loads(row["data"]["S"]) if row else None
    with closing(sqlite3.connect(os.getenv("DB","trips.db"))) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS trips(id TEXT PRIMARY KEY,data TEXT,expires INTEGER)")
        db.execute("DELETE FROM trips WHERE expires<=?", (int(time.time()),))
        if record:
            db.execute("INSERT OR REPLACE INTO trips VALUES(?,?,?)",
                       (key,json.dumps(record),record["expires"]))
        else:
            row = db.execute("SELECT data FROM trips WHERE id=?", (key,)).fetchone()
            return json.loads(row[0]) if row else None


def read(key):
    row = store(key)
    if row and row["expires"] > time.time():
        return row


def publish(p, result):
    key = p.get("id")
    if key:
        old = read(key)
        if not old or not secrets.compare_digest(old["secret"], p.get("secret","")):
            raise PermissionError()
        secret = old["secret"]
    else:
        key, secret = secrets.token_urlsafe(18), secrets.token_urlsafe(24)
    view = {k:p[k] for k in ("start","hub","end","mode")}
    view.update(arrival=result["pick"]["arrival"] if result["visibility"] is not None else "Unknown",
                service=result["pick"]["name"], status=result["status"], updated=int(time.time()))
    store(key, dict(view=view, secret=secret, expires=int(time.time())+86400))
    return dict(id=key, secret=secret)
