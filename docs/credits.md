# FogRoute credits

## Data and artwork

- **Weather data by [Open-Meteo](https://open-meteo.com/)** under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The non-commercial demo uses the [free API terms](https://open-meteo.com/en/terms). FogRoute displays current visibility and temperature with local timestamps, including in the live weather screenshot. We convert visibility to whole metres and apply our own illustrative delay thresholds.
- **[Natural Earth](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-rivers-lake-centerlines/)** provides the [public-domain](https://www.naturalearthdata.com/about/terms-of-use/) 1:10m river data. We clipped, simplified and projected river coordinates into the SVG map. The straight lines between cities illustrate the itinerary.
- The timetable, fares, risk weights and delay rules are demo fixtures. Screenshots show FogRoute with sample journeys. The architecture diagram was drawn for this project.

## Software

The repository references these tools and packages. They are installed separately or provided by the runtime.

| Software | Use | Licence |
| --- | --- | --- |
| Python 3.13 | Backend and scripts | [PSF License and included notices](https://docs.python.org/3.13/license.html) |
| SQLite | Local trip storage | [Public domain](https://www.sqlite.org/copyright.html) |
| [Boto3](https://github.com/boto/boto3), [Botocore](https://github.com/boto/botocore), [AWS CRT for Python](https://github.com/awslabs/aws-crt-python) | AWS service clients and local authentication | [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) |
| [AWS SAM CLI](https://github.com/aws/aws-sam-cli) and [AWS CLI](https://github.com/aws/aws-cli/tree/v2) | Infrastructure validation, deployment and operations | [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) |
| [Playwright for Python](https://github.com/microsoft/playwright-python) | Browser testing and screenshot capture in Microsoft Edge | [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0) |

## Hosted services and AI assistance

AWS hosts the demo under the [AWS service terms](https://aws.amazon.com/service-terms/). The optional Google Gemini integration follows the [Gemini API terms](https://ai.google.dev/gemini-api/terms). Gemini selects from predefined actions. The app supplies the English and Hindi wording.

OpenAI Codex was used for project planning, coding, debugging, browser and API tests, localisation, deployment and documentation. The original challenge was inspired by the Fog Mode prompt in the WeMakeDevs Winter Hacks brief.
