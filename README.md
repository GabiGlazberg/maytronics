# Funny Jokes API

FastAPI service that fetches a joke, scores it with Amazon Nova Lite through Bedrock, and stores the joke and evaluation in DynamoDB.

## Start the complete demo

Requirements: Docker, Terraform, and AWS credentials for account `437458439508`. The service uses region `eu-north-1`, model `amazon.nova-lite-v1:0`, and DynamoDB table `funny-jokes`.

Export the credentials supplied for the exercise. Do not commit real values:

```bash
export AWS_ACCESS_KEY_ID="YOUR_ACCESS_KEY"
export AWS_SECRET_ACCESS_KEY="YOUR_SECRET_KEY"
```

From the repository root, run:

```bash
./scripts/demo.sh
```

The script runs `terraform apply`, builds the multi-stage Docker image, and starts the API at:

- Swagger UI: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

Use `POST /jokes` in Swagger to fetch, score, and save a joke. Use `GET /jokes` or `GET /jokes/{joke_id}` to read saved jokes. Press `Ctrl+C` to stop and remove the container.

A successful Bedrock evaluation has `evaluation.status` set to `scored` and includes both `score` and `critique`. A `failed` status means the joke was saved but the Bedrock request was rejected or unavailable.

To remove the DynamoDB table afterward:

```bash
terraform -chdir=terraform destroy
```
