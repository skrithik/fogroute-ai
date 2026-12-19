# FogRoute AI

A winter connection planner for travellers changing trains in Lucknow or Kanpur. See how visibility affects a sample transfer, compare rail and bus options, and share a revised arrival time with family.

## Run locally on Windows

Use Python 3.13 and Microsoft Edge. From the repository root in PowerShell run

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -B -m unittest
.\.venv\Scripts\python.exe -B -m backend.local_server
```

Open http://127.0.0.1:8765/ and keep the terminal running. The browser test uses headless Edge. The suite runs offline after dependency installation and builds the Lambda ZIP.

## Explore the demo

1. Keep Delhi → Lucknow → Patna at 04:00 IST with a 25-minute transfer. The original connection has 185 spare minutes.
2. Share the trip and open the family link in another tab.
3. Simulate fog. Visibility drops to 80 m. A modelled delay of 195 minutes makes the original connection infeasible by 10 minutes.
4. Compare Intercity rail with the cheaper night service. Choose a service and watch the family tab update within about five seconds. Explain choice summarises the selected service.
5. Switch to live weather for current interchange conditions. Weather failure shows an unknown status. The visible planner refreshes live conditions every ten minutes.

## Model and limitations

Times, fares and delays are fixtures anchored to the entered departure. No booking, live railway feed or vehicle tracking. The diagram is schematic. Current weather from [Open-Meteo](https://open-meteo.com/) is a scenario input even for future departures. Do not use this demo for actual travel decisions.

Visibility below 200, 500, 1000 and 2000 metres corresponds to 195, 135, 60 and 15 minutes of delay respectively, applying the first matching threshold. Otherwise delay is zero. These are illustrative assumptions. The planner rejects negative buffers and excludes the bus under 200 m. It ranks remaining services by arrival minutes plus one minute per ₹10 extra fare and three minutes per minute of buffer below 45.

Family links are readable by anyone holding the URL. Updates require a separate token held in the planner tab. Stopping or reloading the planner leaves the last snapshot available until 24 hours after its last update. Local links work only on the same machine. Avoid real personal information.

## Architecture

- frontend/ contains HTML, CSS and browser JavaScript.
- backend/journey.py calculates transfers and scores services. backend/api.py serves assets and JSON through the same handler locally and in Lambda.
- backend/storage.py uses SQLite locally and DynamoDB when TABLE is configured.
- tests/ covers journey logic, API permissions, browser flows, packaged assets and stubbed AWS calls.
- infrastructure/ holds the SAM template and packaging script. See [rehearsal checklist](docs/rehearsal.md).

The local explanation uses deterministic rules. With a compatible regional foundation model configured, Amazon Bedrock can explain the selected option. Model errors fall back to rules. Ranking never depends on generated text.
