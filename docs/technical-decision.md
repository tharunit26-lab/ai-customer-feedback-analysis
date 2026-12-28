# Technical Decision Note

## Architecture and Model Selection

The solution separates custom ML training, model governance,
automated deployment and foundation model integration.

TF-IDF and Logistic Regression were selected because they
provide lightweight, reproducible sentiment classification
without GPU infrastructure. Amazon Nova Micro generates
summaries and product improvement recommendations without
requiring a separately hosted foundation model.

SageMaker Processing jobs execute preprocessing, training
and evaluation using available CPU quotas. Serverless
inference minimizes idle infrastructure and operational cost.

## Model Release Criteria

Registration requires validation accuracy and macro F1
of at least 80%. Both metrics are required to balance overall
correctness and performance across sentiment classes.

The cloud model achieved 85.56% accuracy and 85.39% macro F1.
The poor local baseline failed the gate with 33.33% accuracy
and 16.67% macro F1.

The local held-out evaluation achieved 73.33% accuracy and
73.40% macro F1, demonstrating limited generalization.
The synthetic dataset does not establish production readiness.

Eligible models require manual registry approval before
deployment. GitHub Actions uses OIDC temporary credentials,
checks approval status and verifies deployed model provenance.

## Foundation Model Safety

PII sanitization removes recognized sensitive patterns before
cloud inference. Bedrock Guardrails provide an additional
safety layer for harmful content, prompt attacks and selected
PII categories. Pydantic enforces a strict JSON output schema.

Regex sanitization cannot detect every form of PII. Only
synthetic reviews and fabricated personal information are
used in this prototype.

## Reliability and Failure Handling

SDK requests use bounded timeouts and retry limits.
SageMaker failure returns a controlled error without invoking
Bedrock. Bedrock failure, blocked content or invalid output
returns sentiment only, without unvalidated AI insights.

All 97 local tests passed. Live AWS verification demonstrated
authenticated inference, successful foundation model
integration and safe withholding of insights.

## Rollback and Cost Management

Deployment uses an explicitly approved model version.
A failed release can be replaced by redeploying the previous
approved version and repeating identity, health and inference
checks. Live rollback was not performed.

The serverless endpoint uses 2048 MB memory and maximum
concurrency of one, without provisioned concurrency.
Temporary deployment resources are automatically deleted
after verification. No active endpoints remained after testing.

The implementation remains within the AWS Free plan
constraints without requiring a paid plan upgrade.
