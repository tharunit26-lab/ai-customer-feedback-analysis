#!/usr/bin/env bash
set -euo pipefail

VERSION="${1:?Model version required}"

[[ "$VERSION" =~ ^[1-9][0-9]*$ ]]

ACCOUNT="362223162420"
REGION="us-east-1"
BUCKET="ai-review-analysis-${ACCOUNT}-${REGION}"

export AWS_DEFAULT_REGION="$REGION"
export AWS_PAGER=""

MANIFEST="artifacts/deployment/v${VERSION}/manifest.json"

IMAGE=$(jq -r '.image' "$MANIFEST")
PACKAGE=$(jq -r '.deployment_package' "$MANIFEST")
PACKAGE_ARN=$(jq -r '.model_package_arn' "$MANIFEST")
HASH=$(jq -r '.deployment_sha256' "$MANIFEST")

SUFFIX="${VERSION}-${GITHUB_RUN_ID:?}-${GITHUB_RUN_ATTEMPT:?}"

MODEL="review-sentiment-model-${SUFFIX}"
CONFIG="review-sentiment-config-${SUFFIX}"
ENDPOINT="review-sentiment-endpoint-${SUFFIX}"

ROLE="arn:aws:iam::${ACCOUNT}:role/ReviewAnalysisSageMakerRole"

S3_URI="s3://${BUCKET}/review-analysis/deployment/v${VERSION}/${HASH}/model.tar.gz"

test "$(aws sts get-caller-identity \
  --query Account --output text)" = "$ACCOUNT"

STATUS=$(aws sagemaker describe-model-package \
  --model-package-name "$PACKAGE_ARN" \
  --query ModelApprovalStatus \
  --output text)

test "$STATUS" = "Approved"

echo "Uploading deployment package..."
aws s3 cp "$PACKAGE" "$S3_URI"

CONTAINER=$(jq -n \
  --arg image "$IMAGE" \
  --arg uri "$S3_URI" \
  --arg region "$REGION" \
  '{
    Image: $image,
    ModelDataUrl: $uri,
    Environment: {
      SAGEMAKER_PROGRAM: "inference.py",
      PYTHONPATH: "/opt/ml/model/code",
      SAGEMAKER_MODEL_SERVER_WORKERS: "1",
      SAGEMAKER_SUBMIT_DIRECTORY: "/opt/ml/model/code",
      SAGEMAKER_REGION: $region
    }
  }')

echo "Creating SageMaker model..."
aws sagemaker create-model \
  --model-name "$MODEL" \
  --execution-role-arn "$ROLE" \
  --primary-container "$CONTAINER" \
  --tags \
    "Key=ModelPackageArn,Value=$PACKAGE_ARN" \
    "Key=DeploymentSHA256,Value=$HASH"

VARIANTS=$(jq -n \
  --arg model "$MODEL" \
  --slurpfile config configs/deployment/serverless.json \
  '[{
    VariantName: "AllTraffic",
    ModelName: $model,
    ServerlessConfig: $config[0]
  }]')

echo "Creating endpoint configuration..."
aws sagemaker create-endpoint-config \
  --endpoint-config-name "$CONFIG" \
  --production-variants "$VARIANTS"

echo "Creating serverless endpoint..."
aws sagemaker create-endpoint \
  --endpoint-name "$ENDPOINT" \
  --endpoint-config-name "$CONFIG"

echo "Waiting for endpoint..."
if ! aws sagemaker wait endpoint-in-service \
  --endpoint-name "$ENDPOINT"; then

  echo "Endpoint deployment failed. Collecting diagnostics..."

  EVIDENCE="artifacts/deployment/v${VERSION}/evidence"
  mkdir -p "$EVIDENCE"

  aws sagemaker describe-endpoint \
    --endpoint-name "$ENDPOINT" \
    | tee "$EVIDENCE/deployment-failure.json"

  exit 1
fi

echo "Endpoint deployment successful: $ENDPOINT"
