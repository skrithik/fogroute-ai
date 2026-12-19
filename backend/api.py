import json
import os
import re
from pathlib import Path
from .journey import plan
from .storage import client, publish, read

WEB = Path(__file__).resolve().parents[1] / "frontend"
FILES = {"/":("index.html","text/html"), "/planner.js":("planner.js","text/javascript"),
         "/styles.css":("styles.css","text/css")}


def explain(result):
    if os.getenv("MODEL_ID") and result["visibility"] is not None:
        try:
            prompt = ("Explain the selected simulated connection in two sentences. "
                      "Include extra cost and buffer. Use only these facts. " + json.dumps(result))
            reply = client("bedrock-runtime").converse(
                modelId=os.environ["MODEL_ID"], messages=[dict(role="user",content=[dict(text=prompt)])],
                inferenceConfig=dict(maxTokens=160))
            return dict(source="Amazon Bedrock", text=reply["output"]["message"]["content"][0]["text"])
        except Exception:
            print("Bedrock unavailable, using local explanation")
    pick = result["pick"]
    extra = f" Extra fare ₹{pick['cost']}. Original margin {result['margin']} min."
    return dict(source="Local rules", text=result["advice"] + (extra if result["visibility"] is not None else ""))


def api(method, path, p):
    if method == "POST" and path in ("/api/plan","/api/explain","/api/share"):
        result = plan(p)
        if path == "/api/share":
            return 200, publish(p,result)
        if path == "/api/explain":
            return 200, explain(result)
        return 200, result
    if method == "GET" and re.fullmatch("/api/trip/[A-Za-z0-9_-]{24}", path):
        record = read(path.split("/")[-1])
        if record:
            return 200, record["view"]
    return 404, dict(error="Trip not found or expired.")


def handler(event, context=None):
    path = event["rawPath"]
    method = event["requestContext"]["http"]["method"]
    mime = "application/json"
    try:
        if method == "GET" and path in FILES:
            filename, mime = FILES[path]
            code, body = 200, (WEB / filename).read_text(encoding="utf-8-sig")
        else:
            raw = event.get("body") or "{}"
            if len(raw)>4096:
                raise ValueError()
            data = json.loads(raw)
            if not isinstance(data,dict):
                raise ValueError()
            code, result = api(method,path,data)
            body = json.dumps(result)
    except PermissionError:
        code, body = 403, '{"error":"Link expired or invalid."}'
    except (ValueError,TypeError,KeyError,OverflowError):
        code, body = 400, '{"error":"Check your route, date and transfer time."}'
    except Exception:
        code, body = 500, '{"error":"Service unavailable. Try again."}'
    return dict(statusCode=code, body=body, headers={"Content-Type":mime+"; charset=utf-8",
                "Cache-Control":"no-store","Referrer-Policy":"no-referrer"})
