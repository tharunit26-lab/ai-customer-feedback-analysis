# System Architecture

## Overview

The solution combines a custom sentiment classification model
with an Amazon Bedrock foundation model to analyze synthetic
retail product reviews.

The architecture separates model training, model approval,
automated deployment and application execution.

## 1. Model Training and Approval

```mermaid
flowchart TD
    A[Synthetic Review Dataset] --> B[Amazon S3]
    B --> C[SageMaker Preprocessing]
    C --> D[Training - TF-IDF and Logistic Regression]
    D --> E[Model Evaluation]
    E --> F{Accuracy and Macro F1 >= 80%}
    F -->|Fail| G[Registration Blocked]
    F -->|Pass| H[SageMaker Model Registry]
    H --> I[Pending Manual Approval]
    I --> J[Approved Model Version]
```

Training uses SageMaker Processing jobs with CPU instances
to accommodate the available AWS Free plan quotas.

## 2. Automated Deployment

```mermaid
flowchart TD
    A[GitHub Actions - Manual Trigger] --> B[AWS IAM OIDC Role]
    B --> C{Selected Model Approved?}
    C -->|No| D[Deployment Blocked]
    C -->|Yes| E[Retrieve Approved Model Artifact]
    E --> F[Package Model and Inference Handler]
    F --> G[Amazon S3 Deployment Artifact]
    G --> H[SageMaker Serverless Endpoint]
    H --> I[Authenticated Inference Tests]
    I --> J[Integrated Application Tests]
    J --> K[Capture Verification Evidence]
    K --> L[Automatic Resource Cleanup]
```

The deployment preserves the approved model bytes and verifies
their SHA-256 hash during repackaging. The registered container
image digest is reused.

The endpoint uses 2048 MB memory and maximum concurrency of 1.
No provisioned concurrency is configured.

## 3. Application Runtime

```mermaid
flowchart TD
    A[Python CLI - Synthetic Review] --> B[PII Sanitization]
    B --> C[Authenticated SageMaker Inference]
    C --> D{Prediction Successful?}
    D -->|No| E[Safe Error Response]
    D -->|Yes| F[Sentiment Classification]
    F --> G[Amazon Bedrock Nova Micro]
    H[Bedrock Guardrail Version 1] -.-> G
    G --> I{Response Completed Safely?}
    I -->|No| J[Partial Response - Sentiment Only]
    I -->|Yes| K[Pydantic JSON Validation]
    K --> L{Valid Schema?}
    L -->|No| J
    L -->|Yes| M[Sentiment, Summary and Recommendations]
```

The application uses Boto3 with authenticated AWS requests.
Sensitive information is sanitized before cloud inference.

## 4. Technology Stack

| Component | Technology |
|---|---|
| Application | Python 3.11 CLI |
| Custom ML model | TF-IDF and Logistic Regression |
| ML orchestration | SageMaker Pipelines |
| Artifact storage | Amazon S3 |
| Model governance | SageMaker Model Registry |
| Model serving | SageMaker Serverless Inference |
| Foundation model | Amazon Nova Micro |
| AI safety | PII sanitization and Bedrock Guardrails |
| Output validation | Pydantic |
| CI/CD | GitHub Actions |
| Authentication | AWS IAM and GitHub OIDC |
| Testing | Pytest |

## 5. Security and Reliability

- Private S3 storage with default encryption.
- Scoped IAM permissions and temporary CI/CD credentials.
- Explicit model approval before deployment.
- Authenticated SageMaker inference.
- PII sanitization before foundation model invocation.
- Published Bedrock Guardrail configuration.
- Strict structured JSON output validation.
- Bounded SDK timeouts and safe dependency failure handling.
- Automatic endpoint cleanup after verification.

## 6. Design Limitations

- The dataset is synthetic and does not establish production accuracy.
- Regex-based PII sanitization cannot identify every form of PII.
- The sentiment classifier is not a malicious-input detector.
- Integrated safety testing confirms that unsafe or unavailable
  insights are withheld, but does not independently identify
  the exact rejection cause.
- Serverless inference may experience cold-start latency.
- The prototype has no persistent endpoint, frontend or database.
- SageMaker network isolation is not enabled.
- No production load or availability guarantees are claimed.

## 7. Deployment Evidence

Successful integrated workflow:

https://github.com/tharunit26-lab/ai-customer-feedback-analysis/actions/runs/52327365617

See [Evidence Index](evidence/README.md) for verification results.
