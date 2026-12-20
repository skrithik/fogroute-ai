# FogRoute AI
"""Scenario engine. Service offsets are minutes from scheduled interchange arrival."""
import json
import time
from datetime import datetime, timedelta
from functools import lru_cache
from urllib.request import urlopen

HUBS = {"Lucknow": (26.85,80.95), "Kanpur": (26.45,80.33)}
FIRST = {"Delhi":390, "Agra":300}
LAST = {"Patna":360, "Varanasi":250}
SERVICES = [
    ("Original train",210,0,0),
    ("Express bus",265,55,850),
    ("Intercity rail",315,-25,450),
    ("Night train",600,40,300),
]


@lru_cache(maxsize=8)
def weather(hub, bucket):
    lat, lon = HUBS[hub]
    url = (f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
           "&current=temperature_2m,visibility&timezone=Asia%2FKolkata")
    with urlopen(url, timeout=5) as response:
        now = json.load(response)["current"]
    stamp = datetime.fromisoformat(now["time"]).strftime("%Y-%m-%d %H:%M")
    return int(now["visibility"]), float(now["temperature_2m"]), stamp


def conditions(mode, hub):
    if mode == "fog":
        return 80, 6, "Simulation"
    if mode == "clear":
        return 4800, 13, "Sample"
    if mode != "live":
        raise ValueError()
    try:
        return weather(hub, int(time.time()/600))
    except (OSError, ValueError, KeyError, TypeError):
        return None, None, "Unavailable"


def connection_risk(visibility, delay, margin):
    """Illustrative 0–100 index for the original connection, not a probability."""
    if visibility is None:
        return None
    # Up to 65 points for using up an hour of slack, 20 for delay, 15 for fog.
    slack_points = round(65 * (1 - min(60, max(0, margin)) / 60))
    delay_points = round(20 * min(1, delay / 195))
    fog_points = round(15 * (1 - min(1, max(0, visibility) / 2000)))
    score = 100 if margin < 0 else min(99, slack_points + delay_points + fog_points)
    level = "High" if score >= 70 else "Moderate" if score >= 35 else "Low"
    return dict(score=score, level=level)


def plan(p):
    start, hub, end = p["start"], p["hub"], p["end"]
    transfer = int(p["transfer"])
    depart = datetime.strptime(p["depart"], "%Y-%m-%dT%H:%M")
    if hub not in HUBS or not 5 <= transfer <= 90 or not 2020 <= depart.year <= 2099:
        raise ValueError()
    first = FIRST[start] - (45 if hub == "Kanpur" else 0)
    last = LAST[end] + (45 if hub == "Kanpur" else 0)
    vis, temp, stamp = conditions(p["mode"], hub)
    delay = next((d for limit,d in [(200,195),(500,135),(1000,60),(2000,15)]
                  if vis is not None and vis < limit), 0)

    def at(offset):
        return (depart + timedelta(minutes=first+offset)).strftime("%d %b · %H:%M")

    options = []
    for name, offset, extra, fare in SERVICES:
        buffer = offset - delay - transfer
        if buffer < 0 or (name == "Express bus" and vis is not None and vis < 200):
            continue
        score = offset + extra + fare/10 + 3*max(0,45-buffer)
        options.append(dict(name=name, leave=at(offset), arrival=at(offset+last+extra),
                            arrival_minutes=offset+last+extra, cost=fare, buffer=buffer, score=score))
    # Break ties by the balanced score, then fixture order.
    preference = p.get("preference", "balanced")
    ranks = {
        "balanced": lambda item: item["score"],
        "fastest": lambda item: item["arrival_minutes"],
        "cheapest": lambda item: item["cost"],
        "buffer": lambda item: -item["buffer"],
    }
    if not isinstance(preference, str) or preference not in ranks:
        raise ValueError()
    options.sort(key=lambda item: (ranks[preference](item), item["score"]))
    chosen = p.get("choice") or options[0]["name"]
    pick = next((item for item in options if item["name"] == chosen), None)
    if not pick:
        raise ValueError()
    margin = 210 - delay - transfer
    status = "Missed" if margin < 0 else "Tight" if margin < 30 else "On track"
    advice = f"{pick['name']} gives you {pick['buffer']} min to spare and reaches {end} at {pick['arrival']} IST."
    if vis is None:
        status, advice = "Unknown", "Weather unavailable. Switch to a sample scenario or retry."
    return dict(risk=connection_risk(vis, delay, margin),
                preference=preference, visibility=vis, temp=temp, stamp=stamp, delay=delay, margin=margin,
                status=status, options=options, pick=pick, advice=advice,
                ready=at(delay+transfer), scheduled=at(0), expected=at(delay), connection=at(210))
