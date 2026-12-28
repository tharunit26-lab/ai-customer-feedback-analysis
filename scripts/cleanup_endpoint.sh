#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:?Model version required}"

[[ "$VERSION" =~ ^[1-9][0-9]*$ ]]

export AWS_DEFAULT_REGION="us-east-1"
export AWS_PAGER=""

test "$(aws sts get-caller-identity \
  --query Account --output text)" = "362223162420"

SUFFIX="${VERSION}-${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}"

MODEL="review-sentiment-model-${SUFFIX}"
CONFIG="review-sentiment-config-${SUFFIX}"
ENDPOINT="review-sentiment-endpoint-${SUFFIX}"

delete_resource() {
  local resource="$1"
  local name="$2"
  local result

  if result=$(aws sagemaker "delete-${resource}" \
    "--${resource}-name" "$name" 2>&1); then
    echo "Deletion requested: $name"
  elif [[ "$result" == *"ValidationException"* ]] &&
       [[ "$result" == *"Could not find"* ||
          "$result" == *"does not exist"* ]]; then
    echo "Resource already absent: $name"
  else
    echo "$result" >&2
    return 1
  fi
}

echo "Cleaning up endpoint..."

delete_resource endpoint "$ENDPOINT"

aws sagemaker wait endpoint-deleted \
  --endpoint-name "$ENDPOINT"

echo "Cleaning up endpoint configuration..."

delete_resource endpoint-config "$CONFIG"

echo "Cleaning up SageMaker model..."

delete_resource model "$MODEL"

echo "Resource cleanup completed successfully."
