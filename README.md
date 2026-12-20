# FogRoute AI

**Can you still make your connection in dense fog?** FogRoute shows how much time you have after changing platforms, compares the next available services and gives family members a link to your revised arrival time.

[Watch the demo on YouTube](https://youtu.be/1NPE0zHO4Fc) · [Open the live demo](https://s77r74pbn0.execute-api.ap-southeast-2.amazonaws.com/) · [Architecture](#architecture) · [Run locally](#run-locally) · [Deploy on AWS](docs/deployment.md)

Built for **WeMakeDevs Winter Hacks 2026**.

A train that arrives 15 minutes before the next departure looks like a valid connection. If it takes 25 minutes to change platforms, the traveller is already 10 minutes short. FogRoute accounts for that transfer, filters out unreachable services and compares the remaining options by arrival time and extra fare.

**How AWS fits.** API Gateway routes requests to a Python Lambda function in Sydney. Lambda calculates the journey and saves shared arrival times in DynamoDB. The family view checks for changes every five seconds. AWS SAM defines the [infrastructure](infrastructure/template.json).

![Delhi to Patna via Lucknow in dense fog. The traveller is ten minutes short and has two replacement trains.](docs/screenshots/fog-disruption.png)

> **Demo data** — Train and bus services, fares and delays are simulated. Live weather uses current conditions at the interchange. Confirm travel plans with the operator.

## English / हिन्दी

Choose **हिन्दी** in the header to switch languages without losing the selected journey or requesting another AI tip. The browser remembers your choice. A family link created in Hindi opens in Hindi, and the viewer can switch independently.

**हिन्दी में आज़माएँ** — ऊपर भाषा की सूची में **हिन्दी** चुनें। फिर **कोहरा दिखाएँ** दबाएँ और **प्राथमिकता** में **सबसे कम किराया** चुनकर देखें कि कौन सी ट्रेन सुझाई जाती है।

[View the Hindi planner](docs/screenshots/hindi.png)

## Try the winter journey

1. **Plan a clear day.** Select **Clear day** and **Fastest arrival**. Keep Delhi → Lucknow → Patna, leave at 04:00 IST and allow 25 minutes to change platforms. Select **Plan trip**. A 10:30 arrival leaves 185 minutes to spare before the 14:00 departure.
2. **Share the trip.** Select **Share trip**, then **Open family view** in another tab. Leave the original planner open so it can publish changes.
3. **Simulate fog.** At 80 m visibility the model adds 195 minutes. You reach Lucknow at 13:45, but you need until 14:10 to change platforms. The timeline shows exactly where the connection breaks.
4. **Compare the alternatives.** Change **Prioritise** from **Fastest arrival** to **Lowest fare** to switch from Intercity rail to the night train. Select **Explain choice**. The family view checks for the new arrival time every five seconds.
5. **Try live weather.** Select **Live weather**, change the interchange to Kanpur and select **Plan trip**. Select a map marker to inspect its details.

| Replacement | Leaves Lucknow | Reaches Patna | Time after transfer | Extra fare |
| --- | --- | --- | --- | --- |
| Intercity rail | 15:45 | 21:20 | 95 min | ₹450 |
| Night train | 20:30 | 03:10 next day | 380 min | ₹300 |

**The choice** — Spend ₹150 more to arrive 5 hours and 50 minutes earlier, or save the money and arrange an overnight pickup.

![The night train selected alongside the faster Intercity service](docs/screenshots/alternatives.png)

### What the traveller and family see

| [Clear day](docs/screenshots/clear-day.png) | [Live weather](docs/screenshots/live-weather.png) |
| --- | --- |
| ![On-track connection and four services](docs/screenshots/clear-day.png) | ![Current interchange visibility, temperature and reading time](docs/screenshots/live-weather.png) |

**Explain choice** combines a suggested next action with a comparison calculated by the journey engine.

![Night train explanation comparing the cost and arrival time](docs/screenshots/explanation.png)

| Family view | Mobile planner |
| --- | --- |
| <img src="docs/screenshots/family.png" width="460" alt="Family view showing the revised 03:10 arrival"> | <a href="docs/screenshots/mobile.png"><img src="docs/screenshots/mobile.png" width="185" alt="Full planner at a 390-pixel viewport"></a> |

## Architecture

![FogRoute request flow from two browsers through API Gateway to Lambda, DynamoDB, Parameter Store, Open-Meteo and Gemini](docs/architecture.svg)

[Download the PNG](docs/architecture.png) · [View the AWS SAM template](infrastructure/template.json)

| Component | Responsibility |
| --- | --- |
| [Browser](frontend/) | HTML, CSS, JavaScript and SVG render the route, timeline, service cards and family view. No frontend build step. |
| [API Gateway and Lambda](backend/api.py) | One HTTP API serves the frontend and JSON endpoints from a Python 3.13 function in Sydney. |
| [DynamoDB](backend/storage.py) | Stores expiring trip snapshots and an atomic daily counter for AI attempts. Local runs use SQLite for sharing. |
| [Open-Meteo](https://open-meteo.com/) | Supplies current visibility and temperature for the selected interchange. The visible planner refreshes live conditions every ten minutes. |
| Parameter Store and Gemini | Lambda retrieves the encrypted key and asks Gemini 3.1 Flash-Lite to select a tip from an allowed list. The browser receives the explanation without the key. |

### How recovery works

The [journey engine](backend/journey.py) applies the same rules to each service. Times are measured in minutes from the scheduled arrival at the interchange.

```text
buffer = departure − expected arrival − transfer time
score  = arrival + extra fare in rupees / 10 + 3 × max(0, 45 − buffer)
```

- A negative buffer rules out a service. A buffer under 30 minutes marks a feasible original connection as tight.
- The simulated delay is 195, 135, 60, 15 or 0 minutes for visibility below 200 m, 500 m, 1 km, 2 km or otherwise, applying the first matching threshold. The demo excludes the bus below 200 m.
- In **Balanced** mode, the lowest score wins. Each ₹10 counts as one minute, and each minute below a 45-minute buffer adds three minutes to the score. **Fastest** and **Cheapest** are calculated separately across feasible options.
- The planner computes every fare, time and ranking. The deployed app allows up to 100 AI attempts per UTC day across users. If the model times out, returns an invalid tip or reaches the limit, the calculated comparison still works.

### Preferences and risk

**Fastest arrival** sorts by arrival across dates. **Lowest fare** sorts by extra cost. **Most transfer time** maximises the minutes left after changing platforms. Ties use the balanced score. Changing the preference selects the new recommendation, and you can still choose a different feasible service.

The risk meter describes the **original connection**. Its score is an illustrative index. It cannot predict the probability of a missed train or assess travel safety. It adds up to 65 points as the transfer buffer falls from 60 minutes to zero, 20 as the delay grows to 195 minutes, and 15 as visibility drops from 2 km to zero. These factors overlap because the delay model uses visibility.

Scores under 35 are low, 35–69 moderate and 70–99 high. A missed connection scores 100. Missing weather hides the index.

### Scope and privacy

The demo covers eight routes between Delhi or Agra, Lucknow or Kanpur, and Patna or Varanasi. City markers use geographic coordinates. The lines illustrate connections, and the rivers use [Natural Earth data](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-rivers-lake-centerlines/).

Live weather is a current observation even for a future departure. The delay thresholds are illustrative. A weather outage shows an unknown status. FogRoute does not book tickets, track vehicles or receive railway updates.

Anyone with a family link can read the snapshot for 24 hours after the last update. A separate update token stays in the planner tab. Stopping updates or reloading leaves the last snapshot readable until expiry. Use sample journeys. **Explain choice** can send calculated journey details to Google.

## Run locally

Use Python 3.13, Microsoft Edge and PowerShell from the repository root. The default local demo needs no cloud credentials.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -B -m unittest
.\.venv\Scripts\python.exe -B -m backend.local_server
```

Open [localhost on port 8765](http://127.0.0.1:8765/). Keep the terminal running. Local family links work on the same machine. The clear and fog scenarios run offline. Live weather requires internet access.

The [test suite](tests/) checks transfer arithmetic, invalid input, midnight arrivals, weather failures, sharing permissions, model fallbacks, responsive browser behaviour and the Lambda package. It builds `build/fogroute.zip` and uses simulated cloud responses.

For deployment, optional Gemini setup, cost controls and cleanup, follow the [AWS guide](docs/deployment.md).

## AI assistance and credits

OpenAI Codex assisted with planning, implementation, debugging, Hindi localisation, testing, AWS deployment and documentation. Google Gemini selects a travel tip at runtime. Python calculates the risk index, ranks feasible services and computes all time and fare comparisons.

See [third-party credits and usage terms](docs/credits.md) for the map, weather data, software and hosted APIs.

## Future work

- Connect to an authorised timetable and disruption feed with timestamps for each update.
- Calibrate delay estimates against historical trips and show uncertainty.
- Add station-specific transfer times for accessible routes and platform changes.
