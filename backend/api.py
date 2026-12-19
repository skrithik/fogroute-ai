import json
import os
import re
from http.client import HTTPSConnection
from pathlib import Path
from .journey import plan
from .storage import client, publish, read

WEB = Path(__file__).resolve().parents[1] / "frontend"
FILES = {"/route-map.js":("route-map.js","text/javascript"),
         "/":("index.html","text/html"), "/planner.js":("planner.js","text/javascript"),
         "/styles.css":("styles.css","text/css")}


def reserve_request():
    """Count attempts atomically across all Lambda instances, resetting at UTC midnight."""
    table = os.getenv("TABLE")
    if not table:
        return
    import time
    day = int(time.time()) // 86400
    client("dynamodb").update_item(
        TableName=table, Key={"id": {"S": f"usage-{day}"}},
        UpdateExpression="SET #expiry = :expiry ADD attempts :one",
        ConditionExpression="attribute_not_exists(attempts) OR attempts < :limit",
        ExpressionAttributeNames={"#expiry": "ttl"},
        ExpressionAttributeValues={":expiry": {"N": str((day+2)*86400)},
                                   ":one": {"N": "1"}, ":limit": {"N": "100"}})


def comparison(result):
    margin = result["margin"]
    pick = result["pick"]
    if margin < 0:
        reason = f"You are {-margin} min short of the original connection."
    else:
        reason = f"The original connection leaves {margin} min after your transfer."
    if pick["name"] == "Original train":
        return reason + " Keeping it costs nothing extra and gets you there earliest."
    other = min((o for o in result["options"] if o != pick), key=lambda o:o["score"])
    diff = pick["arrival_minutes"] - other["arrival_minutes"]
    fare = pick["cost"] - other["cost"]
    return (f"{reason} Compared with {other['name']}, {pick['name']} "
            f"{'costs' if fare > 0 else 'saves'} ₹{abs(fare)}{' more' if fare > 0 else ''} "
            f"and arrives {abs(diff)//60} h {abs(diff)%60} min {'later' if diff > 0 else 'earlier'}.")


def gemini(result, facts):
    # The model selects an applicable tip. Journey status and numbers always come from the planner.
    tips = {"verify": "Check the operator’s departure board before travel."}
    if result["margin"] < 0:
        tips["rebook"] = "Check rebooking availability before cancelling your original ticket."
    if result["pick"]["buffer"] < 30:
        tips["transfer"] = "Check the platform and transfer route before arrival."
    if result["pick"]["arrival"][:6] != result["expected"][:6]:
        tips["overnight"] = "Arrange onward transport for the next day."
    if result["visibility"] < 200:
        tips["fog"] = "Check for further fog delays before leaving the station."
    prompt = ("Choose the most useful next action for this simulated traveller. "
              "Prefer a specific action over generic advice. Return only the matching ID. "
              + facts + " " + result["advice"] + " Choices: " + json.dumps(tips))
    key = client("ssm").get_parameter(
        Name=os.environ["GEMINI_PARAMETER"], WithDecryption=True)["Parameter"]["Value"]
    connection = HTTPSConnection("generativelanguage.googleapis.com", timeout=14)
    try:
        payload = dict(contents=[dict(parts=[dict(text=prompt)])],
                       generationConfig=dict(maxOutputTokens=512, responseMimeType='text/x.enum',
                                             responseSchema=dict(type='STRING', enum=list(tips))))
        connection.request("POST", "/v1beta/models/gemini-3.1-flash-lite:generateContent",
                           body=json.dumps(payload),
                           headers={"Content-Type":"application/json", "x-goog-api-key":key})
        response = connection.getresponse()
        if response.status != 200:
            print("Gemini HTTP status", response.status)
            return None
        candidate = json.load(response)["candidates"][0]
        if candidate.get("finishReason") != "STOP":
            return None
        text = " ".join(part["text"] for part in candidate["content"]["parts"]
                        if not part.get("thought") and "text" in part).strip()
        if text in tips:
            return dict(source="Google Gemini tip", text=tips[text] + " " + facts)
    finally:
        connection.close()


def explain(result):
    if result["visibility"] is None:
        return dict(source="Local rules", text=result["advice"])
    facts = comparison(result)
    if os.getenv("GEMINI_PARAMETER") or os.getenv("MODEL_ID"):
        try:
            reserve_request()
            prompt = ("Explain this simulated choice in two short plain-text sentences. "
                      "Keep the exact numbers and service names. Do not add facts. "
                      + facts + " " + result["advice"])
            if os.getenv("GEMINI_PARAMETER"):
                return gemini(result, facts) or dict(source="Local rules", text=facts)
            reply = client("bedrock-runtime").converse(
                modelId=os.environ["MODEL_ID"], messages=[dict(role="user",content=[dict(text=prompt)])],
                inferenceConfig=dict(maxTokens=128, temperature=0))
            text = reply["output"]["message"]["content"][0]["text"].strip()
            if text and reply.get("stopReason", "end_turn") == "end_turn":
                return dict(source="Amazon Bedrock", text=text)
        except Exception as exc:
            print("Explanation fallback:", type(exc).__name__)
    return dict(source="Local rules", text=facts)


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
