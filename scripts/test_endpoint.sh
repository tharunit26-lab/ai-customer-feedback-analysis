#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:?Model version required}"

export AWS_DEFAULT_REGION="us-east-1"
export AWS_PAGER=""

SUFFIX="${VERSION}-${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}"

MODEL="review-sentiment-model-${SUFFIX}"
CONFIG="review-sentiment-config-${SUFFIX}"
ENDPOINT="review-sentiment-endpoint-${SUFFIX}"

WORK="artifacts/deployment/v${VERSION}"
MANIFEST="${WORK}/manifest.json"

mkdir -p "$WORK/evidence"

echo "Verifying deployed endpoint..."

aws sagemaker describe-endpoint \
  --endpoint-name "$ENDPOINT" \
  > "$WORK/evidence/endpoint.json"

aws sagemaker describe-endpoint-config \
  --endpoint-config-name "$CONFIG" \
  > "$WORK/evidence/endpoint-config.json"

aws sagemaker describe-model \
  --model-name "$MODEL" \
  > "$WORK/evidence/model.json"

test "$(jq -r '.EndpointStatus' \
  "$WORK/evidence/endpoint.json")" = "InService"

test "$(jq -r '.EndpointConfigName' \
  "$WORK/evidence/endpoint.json")" = "$CONFIG"

test "$(jq -r '.ProductionVariants[0].ModelName' \
  "$WORK/evidence/endpoint-config.json")" = "$MODEL"

test "$(jq -r '.PrimaryContainer.Image' \
  "$WORK/evidence/model.json")" = "$(jq -r '.image' "$MANIFEST")"

HASH=$(jq -r '.deployment_sha256' "$MANIFEST")

EXPECTED_URI="s3://ai-review-analysis-362223162420-us-east-1/review-analysis/deployment/v${VERSION}/${HASH}/model.tar.gz"

test "$(jq -r '.PrimaryContainer.ModelDataUrl' \
  "$WORK/evidence/model.json")" = "$EXPECTED_URI"

echo "Deployed model verification passed."

invoke() {
  local review="$1"
  local expected="$2"
  local output="$WORK/evidence/${expected}.json"

  aws sagemaker-runtime invoke-endpoint \
    --endpoint-name "$ENDPOINT" \
    --content-type application/json \
    --accept application/json \
    --cli-binary-format raw-in-base64-out \
    --cli-read-timeout 120 \
    --body "$(jq -nc --arg review "$review" '{review:$review}')" \
    "$output"

  cat "$output"
  echo

  test "$(jq -r '.sentiment' "$output")" = "$expected"
}

invoke "Excellent quality and very comfortable" "Positive"

invoke "The battery stopped working after two hours" "Negative"

invoke "The package contains two cables" "Neutral"

echo "All authenticated inference tests passed."

echo "Testing unauthenticated access..."

if aws sagemaker-runtime invoke-endpoint \
  --endpoint-name "$ENDPOINT" \
  --content-type application/json \
  --cli-binary-format raw-in-base64-out \
  --body '{"review":"Excellent product"}' \
  --no-sign-request \
  "$WORK/evidence/unsigned-response.json" \
  > "$WORK/evidence/unauthenticated-test.log" 2>&1; then

  echo "SECURITY FAILURE: Unauthenticated request succeeded."
  exit 1
fi

cat "$WORK/evidence/unauthenticated-test.log"

grep -Ei 'MissingAuthenticationToken|AccessDenied|Unauthorized|UnrecognizedClient|Forbidden|InvalidSignature' \
  "$WORK/evidence/unauthenticated-test.log"

echo "Unauthenticated access correctly rejected."
