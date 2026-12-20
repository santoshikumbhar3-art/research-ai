#!/usr/bin/env bash
# UNTESTED against a real account. Creates PAID AWS resources. Refuses to run without CONFIRM_COSTS=yes.
# Usage: CONFIRM_COSTS=yes BUDGET_EMAIL=you@example.com ./scripts/deploy_aws.sh
set -euo pipefail
cd "$(dirname "$0")/.."
: "${BUDGET_EMAIL:?set BUDGET_EMAIL}"
[ "${CONFIRM_COSTS:-}" = "yes" ] || { echo "Refusing: review docs/AWS_DEPLOYMENT.md cost notes, then set CONFIRM_COSTS=yes."; exit 1; }
R="${AWS_REGION:-ap-south-1}"; STACK="${STACK:-rip}"; ACCT=$(aws sts get-caller-identity --query Account --output text)
echo "[1/5] Deploying base stack (no App Runner service yet)"
aws cloudformation deploy --region "$R" --stack-name "$STACK" --template-file infra/template.yaml \
  --capabilities CAPABILITY_IAM --parameter-overrides BudgetAlertEmail="$BUDGET_EMAIL" ProjectName="$STACK"
out() { aws cloudformation describe-stacks --region "$R" --stack-name "$STACK" --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }
REPO=$(out EcrRepositoryUri)
echo "[2/5] Building and pushing backend image to $REPO"
aws ecr get-login-password --region "$R" | docker login --username AWS --password-stdin "${ACCT}.dkr.ecr.${R}.amazonaws.com"
docker build --platform linux/amd64 -t "$REPO:latest" backend && docker push "$REPO:latest"
echo "[3/5] Creating App Runner service"
aws cloudformation deploy --region "$R" --stack-name "$STACK" --template-file infra/template.yaml \
  --capabilities CAPABILITY_IAM --parameter-overrides BudgetAlertEmail="$BUDGET_EMAIL" ProjectName="$STACK" BackendImageUri="$REPO:latest"
API=$(out BackendUrl)
echo "[4/5] Building and uploading frontend (API: $API)"
(cd frontend && VITE_API_URL="$API" VITE_AUTH_MODE=cognito VITE_COGNITO_REGION="$R" VITE_COGNITO_CLIENT_ID="$(out UserPoolClientId)" npm ci && npm run build)
aws s3 sync frontend/dist "s3://$(out FrontendBucketName)" --delete
echo "[5/5] Verify yourself:  curl $API/api/health   and open $(out FrontendUrl)"
echo "Create a user:  aws cognito-idp admin-create-user --user-pool-id $(out UserPoolId) --username you@example.com --region $R"
