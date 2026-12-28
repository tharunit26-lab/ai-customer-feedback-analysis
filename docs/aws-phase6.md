# Automated model deployment

## Architecture

GitHub Actions uses OIDC to assume ReviewAnalysisGitHubDeployRole
without permanent AWS access keys.

The workflow accepts a registered model version, verifies approval,
preserves the approved model bytes, packages the inference handler,
and deploys a SageMaker Serverless endpoint.

## Deployment

1. Open GitHub Actions.
2. Select Deploy Sentiment Model.
3. Run the workflow with model version 1.
4. Verify deployment, model identity and inference results.
5. Confirm automatic resource cleanup.

## Serverless configuration

- Region: us-east-1
- Memory: 2048 MB
- Maximum concurrency: 1
- Model server workers: 1
- No provisioned concurrency

## Verification

The successful workflow verified:

- Approved model version and artifact integrity.
- Endpoint, model configuration and container image.
- Positive, Negative and Neutral predictions.
- application/json response content type.
- Rejection of unsigned inference requests.

## Rollback strategy

If a future model version fails deployment or inference tests,
stop its release and select the previous known-good approved
model version in GitHub Actions.

For example, redeploy version 1 if version 2 fails.

Verify the endpoint reaches InService, confirm the model version
and artifact identity, and repeat authenticated inference tests.

The current prototype uses temporary endpoints rather than
persistent production traffic. Rollback means redeploying a
previous approved version, not switching live traffic.

Live rollback has not been performed.

## Cleanup

The workflow deletes the endpoint, endpoint configuration
and hosting model after testing.

Verify independently:

    aws sagemaker list-endpoints --profile ai-assignment --region us-east-1

Expected: no active endpoints.

Registry versions and S3 artifacts are retained for reproducibility.

## Evidence

Successful execution:
https://github.com/tharunit26-lab/ai-customer-feedback-analysis/actions/runs/52323129848

AWS CLI inference is verified. Application-level Boto3 inference
remains pending.
