# FogRoute AI | Winter Hacks demo

**Target runtime 2:50** · Record the app window at 1280 × 860 or larger. The italic lines are screen directions. Read only the quoted lines.

## Before recording

- For a cloud recording, first restore the API endpoint and Lambda concurrency, then verify the demo. Live traffic can use credits. The local planner also works while AWS is paused. If using it, identify the local run and show the deployed AWS resources separately.
- Start with English, Balanced, Clear day, Delhi → Lucknow → Patna, 04:00 IST and 25 minutes. Prepare the family tab using **Share trip** and close the dialog. Keep the traveller tab open.
- Prepare a cropped AWS CloudFormation Resources tab for the Sydney stack, the Lambda function overview and the [architecture diagram](architecture.png). Show resource types. Hide account identifiers, URLs containing trip tokens, email addresses, credentials and logs.
- Capture the live weather and explanation separately if necessary. Trim loading time. Use the Gemini line only if a model-selected tip appears.

## 0:00–0:15 | The problem

*Open on the route map. Point to Lucknow.*

> You're on your way home from Delhi to Patna. Fog delays your train. You have fifteen minutes to change platforms in Lucknow, but you need twenty-five. What do you tell the person waiting for you?

## 0:15–0:35 | The original journey

*Show the form, transfer time and clear-day timeline.*

> This is FogRoute. I enter both legs of my trip and the time I need to change platforms. On a clear day, I arrive at ten thirty. After the transfer, I still have a hundred and eighty-five minutes before the next train.

## 0:35–0:58 | The missed connection

*Select Simulate fog. Trace 13:45, 14:00 and 14:10 on the timeline.*

> Now watch what happens at eighty metres of visibility. We simulate a delay of three hours and fifteen minutes. My train arrives at one forty-five. The connection leaves at two. I'm ready at two ten. The risk meter reaches a hundred because the connection is already missed in this scenario.

## 0:58–1:23 | The decision

*Select Fastest arrival, then Lowest fare. Leave the night train selected.*

> FogRoute filters out the services I can't catch. If I want to arrive tonight, the Intercity gets me there at nine twenty for an extra four hundred and fifty rupees. If I choose the lowest fare, the night train saves me a hundred and fifty rupees. I arrive at three ten tomorrow morning.

## 1:23–1:42 | Explanation in two languages

*Click Explain choice, show the fare comparison, then switch to हिन्दी.*

> The planner calculates the difference of five hours and fifty minutes. Gemini selects a practical tip from a list of relevant actions. I can switch to Hindi and keep the same journey, fare and explanation.

## 1:42–1:58 | Family update

*Switch to the existing family tab. Show the night train and next-day ETA, then return to the planner.*

> My family can see the new arrival time without calling me. This view checks for updates every five seconds. The link expires twenty-four hours after the last update.

## 1:58–2:13 | Weather and limitations

*Return to English. Select Live weather and point to the reading and timestamp.*

> Open-Meteo supplies current weather at the interchange. Our timetables, fares and delays are simulated. The risk score is an illustrative index. Travellers should check actual departures with their operator.

## 2:13–2:42 | Show AWS

*Show the deployed CloudFormation stack and Lambda overview, then the diagram. Point to API Gateway, Lambda, DynamoDB and Parameter Store as each is mentioned.*

> We deployed FogRoute in Sydney using AWS SAM and CloudFormation. API Gateway sends requests to our Python Lambda function. Lambda checks transfer times and ranks the alternatives. DynamoDB stores the family updates and counts daily AI requests. Parameter Store holds the encrypted Gemini key. If the AI service fails, the traveller still gets the calculated comparison.

## 2:42–2:50 | Closing

*Finish on the fog scenario with both alternatives visible and the project name in frame.*

> FogRoute helps you choose the next train home and lets your family know when to expect you.

## Submission check

Export a video strictly shorter than three minutes. Upload to YouTube as **Unlisted** or **Public**. Test playback and the repository link in a signed-out browser. Include the [write-up and AI disclosure](submission.md) in the official form. Submit once per team before the deadline.
