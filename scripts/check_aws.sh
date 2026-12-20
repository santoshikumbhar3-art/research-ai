#!/usr/bin/env bash
# READ-ONLY pre-flight. Creates nothing and costs nothing. Run on your machine after `aws configure` / `aws sso login`.
set -uo pipefail
R="${AWS_REGION:-ap-south-1}"
echo "== identity =="; aws sts get-caller-identity || { echo "No working credentials."; exit 1; }
echo "== region: $R =="
echo "== Bedrock embedding model (Titan v2) =="; aws bedrock list-foundation-models --region "$R" --query "modelSummaries[?modelId=='amazon.titan-embed-text-v2:0'].[modelId,modelLifecycle.status]" --output text
echo "== Bedrock text models (Nova) =="; aws bedrock list-foundation-models --region "$R" --by-output-modality TEXT --query "modelSummaries[?contains(modelId,'nova')].modelId" --output text
echo "== inference profiles (apac.*) =="; aws bedrock list-inference-profiles --region "$R" --query "inferenceProfileSummaries[?starts_with(inferenceProfileId,'apac.')].inferenceProfileId" --output text
echo "== S3 Vectors available? =="; aws s3vectors list-vector-buckets --region "$R" --max-results 1 >/dev/null && echo "s3vectors API reachable in $R" || echo "s3vectors NOT available/allowed in $R"
echo "== budgets =="; aws budgets describe-budgets --account-id "$(aws sts get-caller-identity --query Account --output text)" --query "Budgets[].BudgetName" --output text 2>&1 | head -3
echo "Reminder: Bedrock model ACCESS must be granted/enabled for your account separately; listing a model does not prove you can invoke it."
