# Connecting to AWS (ap-south-1)

**Nothing here has been executed against a real account.** Do these steps in order and stop at any failure.

## 1. Pre-flight (free, read-only)
```bash
aws configure sso   # or aws configure; prefer SSO / short-lived credentials
./scripts/check_aws.sh
```
Confirm: valid identity; Titan Embeddings V2 and your chosen LLM (or an `apac.*` inference profile) are listed **and** model access is enabled for the account; the `s3vectors` API works in ap-south-1. If S3 Vectors or a model is unavailable in Mumbai, either change region (`AWS_REGION`, `RIP_AWS_REGION`) or models (`RIP_EMBED_MODEL_ID`, `RIP_LLM_MODEL_ID`). `amazon.nova-lite-v1:0` / `apac.amazon.nova-lite-v1:0` are defaults I could not verify.

## 2. Billing
A payment method is required before paid services can be used. Add it yourself in the Billing console. Then set the budget alert (the template creates one: `BudgetLimitUsd`, `BudgetAlertEmail`). Budgets alert; they do **not** stop spending.

## 3. Cost drivers (check current AWS pricing — no figures are asserted here)
Bedrock token charges (embeddings at ingest, LLM per question); S3 Vectors storage/PUT/query; App Runner provisioned instance (bills while running); CloudFront + S3 (small); CloudWatch Logs; ECR storage; Cognito (free tier then per-MAU).

## 4. Template caveat
`cfn-lint` warns that `AWS::AppRunner::Service` is from a service **in maintenance mode since 2026-03-31**. Verify AWS's current guidance; ECS on Fargate is the likely alternative (not included here). Also confirm `AWS::S3Vectors::*` resource properties against current docs — lint passed, but nothing was deployed.

## 5. Deploy
```bash
CONFIRM_COSTS=yes BUDGET_EMAIL=you@example.com ./scripts/deploy_aws.sh
```
Creates the stack, builds/pushes the image (needs Docker), creates App Runner, uploads the frontend, prints verification commands. Create users with `aws cognito-idp admin-create-user …` (the UI cannot handle the forced-password-change challenge; set a permanent password with `admin-set-user-password --permanent`).

## 6. Verify and calibrate
```bash
cd backend
RIP_MODE=aws RIP_S3_BUCKET=… RIP_S3_VECTOR_BUCKET=… RUN_AWS_INTEGRATION=1 python -m pytest tests/integration_aws
RIP_MODE=aws … python -m eval.run --mode aws     # then tune RIP_MIN_SCORE
```
Before real use, replace SQLite with a durable metadata store (e.g. DynamoDB).

## Teardown
`aws cloudformation delete-stack --stack-name rip` (the documents bucket is `Retain`; empty and delete it manually).
