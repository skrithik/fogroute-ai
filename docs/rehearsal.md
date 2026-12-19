# Deploy and verify FogRoute on AWS

The demo runs in Sydney (`ap-southeast-2`). A new deployment creates a public endpoint and may consume AWS credits. Use a dedicated account or sandbox and review proposed changes before accepting them.

## Build and deploy

Install the AWS CLI and SAM CLI. Complete the environment setup in the [README](../README.md#run-locally). Run these commands from the repository root in PowerShell.

```powershell
.\.venv\Scripts\python.exe -B -m unittest
.\.venv\Scripts\python.exe -B infrastructure/package_app.py
aws configure set region ap-southeast-2 --profile fogroute
aws login --profile fogroute --region ap-southeast-2
$env:AWS_PROFILE = "fogroute"
aws sts get-caller-identity --region ap-southeast-2
sam validate --lint --region ap-southeast-2 --template-file infrastructure/template.json
sam deploy --guided --template-file infrastructure/template.json --stack-name fogroute-demo --region ap-southeast-2 --profile fogroute
```

Check the account identity before deploying. For a first deployment without AI, leave `ModelId` empty and set `EnableGemini` to `no`. The planner still provides a calculated comparison. SAM uploads the ZIP to S3 and provisions API Gateway, Lambda, an execution role and DynamoDB. The Lambda runtime supplies the AWS SDK.

## Optional Gemini tips

The hosted demo uses Gemini. The alternative Bedrock integration is inactive. Use a separate Google project and check its quota and billing settings. The masked Windows setup utility creates a Standard SecureString at `/fogroute/demo/gemini-key` in Sydney. It does not overwrite an existing parameter. Keep the key out of Git, screenshots and command arguments.

```powershell
.\.venv\Scripts\python.exe -B infrastructure/configure_gemini.py
sam deploy --template-file infrastructure/template.json --stack-name fogroute-demo --profile fogroute --region ap-southeast-2 --resolve-s3 --capabilities CAPABILITY_IAM --confirm-changeset --parameter-overrides EnableGemini=yes
```

Only enable this after the parameter exists. To disable Gemini, repeat the deployment with `EnableGemini=no`. The 100-attempt daily limit applies to model requests. It does not cap AWS traffic, storage or logging costs.

## Verify

1. Open the stack's **Url** output. Follow the [demo sequence](../README.md#try-the-winter-journey) and check the 185-minute buffer changes to a 10-minute shortfall.
2. Check a second browser updates after choosing the night train. Keep the family URL and update token private.
3. Check **Explain choice**. The JSON response from `POST /api/explain` includes the source. The interface shows just the tip and comparison. An unavailable model falls back to local rules.
4. Inspect the AWS Free Tier balance and service usage before leaving the endpoint public. Close family tabs when finished to stop polling.

## Cleanup

After judging, if the deployment is no longer needed, review the stack and any trip data you want to retain before running the following command. Deleting the stack can delete the trip table and removes the public demo.

```powershell
sam delete --stack-name fogroute-demo --region ap-southeast-2 --profile fogroute
```

Review remaining deployment artifacts, CloudWatch logs and the separately created Parameter Store key. Revoke the Google key if it is no longer needed.
