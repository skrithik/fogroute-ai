# AWS rehearsal checklist

These steps are pending. Deployment creates a public API and can incur charges. Use a sandbox or a dedicated account, confirm region and budget, and keep the optional model disabled for the first run.

1. Install AWS CLI and SAM CLI and authenticate to the chosen account.
2. From the repository root run the full suite and confirm the intended AWS identity.
3. Validate and deploy the generated ZIP through SAM.

```powershell
.\.venv\Scripts\python.exe -B -m unittest
aws login --profile fogroute --region ap-southeast-2
$env:AWS_PROFILE = "fogroute"
aws sts get-caller-identity --region ap-southeast-2
sam validate --lint --region ap-southeast-2 --template-file infrastructure/template.json
sam deploy --guided --template-file infrastructure/template.json --stack-name fogroute-demo --region ap-southeast-2
```

Review changes before confirming. Keep ModelId empty initially. The stack uses API Gateway HTTP API, Python Lambda and a DynamoDB table with expiry. The ZIP relies on the Lambda runtime AWS SDK.

4. Open the Url stack output. Repeat the README demo with the family page on a second device. Check DynamoDB expiry values and Lambda errors. Do not record private tokens.
5. For optional explanations, check regional model access and cost first. Use a direct foundation model ID supporting Converse. Review access controls and rate limits before enabling paid inference on the public endpoint. Verify the Amazon Bedrock label and fallback separately.
6. Record under three minutes. Show the problem, fog simulation, comparison, family update and AWS resources. Distinguish sample data from live weather. Verify student status, repository access for judges, writeup and video before submitting.
7. After judging, remove unneeded resources with `sam delete --stack-name fogroute-demo --region ap-southeast-2` and review remaining logs and deployment artifacts.
