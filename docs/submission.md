# FogRoute AI — Winter Hacks submission

**Project name** — FogRoute AI

**One-line pitch** — A bilingual winter travel planner that shows when fog costs you a connection and helps you choose the next train home.

**Repository** — [github.com/skrithik/fogroute-ai](https://github.com/skrithik/fogroute-ai)

## Short write-up

A traveller going home from Delhi to Patna reaches Lucknow at 13:45. The next train leaves at 14:00. Fifteen minutes sounds possible, but changing platforms takes 25. FogRoute shows that ten-minute shortfall and answers the next question. Is getting home tonight worth another ₹150?

We built a planner in English and Hindi for eight routes across northern India. It checks transfer time, removes connections the traveller cannot make and ranks alternatives by arrival, extra fare, transfer buffer or a balance of all three. In our dense-fog demo, the Intercity reaches Patna at 21:20. The night train saves ₹150 and arrives at 03:10 the next day. A family link shows the revised arrival time.

AWS API Gateway routes requests to a Python Lambda function that serves the app and calculates every recommendation. DynamoDB stores expiring journey updates and counts AI requests. Lambda retrieves the Gemini key from AWS Systems Manager Parameter Store. We deployed the stack with AWS SAM and CloudFormation.

Open-Meteo supplies current weather. Timetables, fares and delays are simulated. The risk index is illustrative.

**AI disclosure** — We used OpenAI Codex for planning, development, localisation, testing, deployment and documentation. Google Gemini selects a contextual tip from predefined choices. The journey engine calculates the times, fares and rankings.

[Data, software and licence credits](credits.md)
