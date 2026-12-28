# Implementation plan and assessment requirements

## Assignment context

University of Moratuwa, MSc in Data Science and AI, Applied AI Deployment.
**Title:** AI-Powered Product Review Analysis for Online Retail.

Build a simple prototype that helps online retailers and business analysts
understand customer sentiments and identify product improvement opportunities.
Focus on MLOps, automated deployment, security, reliability and safe foundation
model integration rather than advanced machine learning algorithms.

## Functional requirements

1. Accept an online retail product review and classify it as Positive, Negative
   or Neutral with a custom ML model.
2. Use a managed foundation model to generate a concise review summary and
   actionable product improvement recommendations.

## Required technology stack

| Area | Technology |
| --- | --- |
| Cloud / language | AWS / Python |
| ML framework / algorithm | Scikit-learn / TF-IDF and Logistic Regression |
| Dataset | Synthetic online retail product reviews in CSV format |
| Data and artifact storage | Amazon S3 |
| ML pipeline | Amazon SageMaker AI Pipelines |
| Registry / serving | SageMaker Model Registry / SageMaker Endpoint |
| Foundation model / safety | Amazon Bedrock / Amazon Bedrock Guardrails |
| CI/CD | GitHub Actions |
| AWS authentication | IAM roles and temporary credentials |
| GitHub authentication to AWS | OIDC |
| AWS SDK | Boto3 |
| Output validation / testing | Pydantic / Pytest |
| Interface | Simple Python CLI |

## Complete assessment rubric (100 marks)

### A. Model Deployment and Inference — 50 marks

**A1. Automated cloud ML pipeline — 10 marks**

- Preprocess the dataset.
- Train the ML model.
- Evaluate model performance.
- Automate the workflow using SageMaker Pipelines.

**A2. Evaluation-based registration gate and failure test — 10 marks**

- Use accuracy and macro F1-score as evaluation metrics.
- Initially propose minimum thresholds of 80% for both metrics and justify them.
- Register the model only when both evaluation criteria are satisfied.
- Demonstrate a local test where a poorly performing model fails the evaluation
  gate and registration is prevented.

**A3. Model registry, versioning and approval — 10 marks**

- Register successful models in SageMaker Model Registry.
- Use `PendingManualApproval` as the initial approval status.
- Demonstrate manual approval and model version management.

**A4. Separate CI/CD deployment workflow — 10 marks**

- Implement a separate GitHub Actions deployment workflow.
- Authenticate using AWS IAM and GitHub OIDC.
- Accept a specific registered model version as input.
- Verify approval status before deployment.
- Deploy only approved models.
- Perform deployment verification and smoke testing.

**A5. Authenticated inference and deployed model verification — 7 marks**

- Invoke the deployed model using authenticated AWS SDK requests.
- Demonstrate successful authorized inference.
- Demonstrate rejection of unauthorized inference.
- Verify the deployed model version.

**A6. Rollback strategy and verification — 3 marks**

- Document how to redeploy a previously approved model version.
- Explain health checks, inference tests and version verification after rollback.
- A live rollback is not required.

### B. Foundation Model Integration — 40 marks

**B1. Successful managed foundation model integration — 10 marks**

- Integrate Amazon Bedrock.
- Generate product review summaries and product improvement recommendations.

**B2. Output validation — 8 marks**

- Require structured JSON responses.
- Validate required fields, data types and length restrictions using Pydantic.
- Reject invalid responses.

**B3. Sensitive data protection and PII handling — 8 marks**

- Remove sensitive information before sending data to the foundation model.
- Handle fabricated email addresses, phone numbers and other sensitive information.
- Demonstrate before-and-after sanitization using synthetic data.

**B4. Output safety and guardrails — 8 marks**

- Configure Amazon Bedrock Guardrails.
- Protect against prompt attacks and harmful content.
- Prevent unsafe or unvalidated outputs from reaching users.
- Demonstrate a blocked response.

**B5. Safe dependency failure handling — 6 marks**

- Handle API timeouts, access errors and service unavailability.
- Implement safe fallback responses.
- If Bedrock fails, retain the successful ML sentiment prediction.
- If the ML endpoint fails, mark sentiment analysis as unavailable.
- If validation or guardrail checks fail, withhold the generated response.
- Implement deterministic failure tests using mocks.

### C. Documentation and Reproducibility — 10 marks

- **C1 — 3 marks:** Architecture diagram.
- **C2 — 3 marks:** Source code repository, configurations and execution instructions.
- **C3 — 4 marks:** Demonstration video and supporting evidence.

## Final submission checklist

A single GitHub repository must contain:

- [ ] Complete source code.
- [x] Synthetic test and training data (raw CSV tracked; splits reproducible locally).
- [ ] Version-controlled ML pipeline configurations.
- [ ] GitHub Actions CI/CD configurations.
- [ ] AWS setup and deployment instructions.
- [ ] Complete automated tests (data and local model/gate tests implemented; later phases pending).
- [ ] Architecture diagram.
- [x] Initial README.md (expand as implementation proceeds).
- [ ] One-page technical decision note.
- [ ] Supporting evidence links.
- [ ] Identification of reused code and original contributions (initial note in README).
- [ ] Link to a recorded demonstration video of no more than five minutes.

The one-page technical decision note must explain architectural decisions,
evaluation criteria, model registration and release, foundation model safety
controls, failure handling and rollback verification.

## Implementation principles

- Keep the architecture as simple as possible.
- Use managed AWS services rather than unnecessary infrastructure.
- Do not introduce Kubernetes, ECS, API Gateway, databases or frontend frameworks
  unless absolutely necessary.
- Use only synthetic data and fabricated PII.
- Do not use proprietary company data or implementations.
- Never commit AWS credentials, API keys or secrets.
- Minimize AWS costs.
- Complete local development and testing before provisioning AWS resources.
- Use reproducible configurations and pin compatible dependency versions.
- Verify AWS service availability, SDK compatibility and relevant quotas before
  cloud implementation.
- Do not provision billable AWS resources without explicit user confirmation.
- Include cleanup instructions for all provisioned resources.
- Never fabricate evaluation results, test results or deployment evidence.
- Write clean, beginner-friendly Python code with clear explanations.

## Complete implementation roadmap

| Phase | Scope | Assessment alignment | Status |
| --- | --- | --- | --- |
| 1 | Repository setup and project scaffolding | C2; foundation for C3 | Complete and approved |
| 2 | Synthetic dataset generation, preprocessing and dataset splitting | A1, C2 | Complete and approved |
| 3 | Local ML model training, evaluation and registration gate testing | A1, A2 | Complete and approved |
| 4 | AWS infrastructure prerequisites and SageMaker training pipeline | A1, A2, C2 | Complete - cloud pipeline succeeded |
| 5 | Model registry, versioning and manual approval | A3 | Complete - model v1 manually approved |
| 6 | GitHub Actions deployment workflow and authenticated inference | A4, A5, A6 | Deployment verified; SDK integration and documentation pending |
| 7 | Amazon Bedrock integration | B1 | Not started |
| 8 | PII sanitization, output validation, guardrails and dependency failure testing | B2–B5 | Not started |
| 9 | Documentation, evidence collection, demonstration preparation and resource cleanup | C1–C3, A6; evidence for A/B | Not started |

Phase sequencing does not override safety prerequisites: develop and mock-test
cloud-facing components locally before provisioning their resources or making
live calls. Safety controls must protect any user-facing foundation model output;
Phase 7 integration work can remain local/mocked until Phase 8 controls exist.

## Working agreement

Act as a senior MLOps and DevSecOps implementation partner. Implement incrementally,
one phase at a time. Before each phase explain what will be implemented, why it is
required and which assessment criteria it satisfies. After every phase:

1. Execute relevant tests/checks and explain actual results.
2. Document execution commands.
3. Identify supporting evidence to capture.
4. Update implementation progress.
5. Wait for user confirmation before proceeding to the next phase.

The student must be able to understand, reproduce and explain the implementation
during assessment. Phases 1–3 are approved; Phase 4 preparation is authorized.
Do not provision billable resources without separate confirmation, deploy an
endpoint or start Phase 5.
From Phase 3 onward, keep code, documentation and tests minimal and focused on
assignment requirements; avoid unnecessary abstractions or additional ML frameworks.

## Phase 1 execution record — 2026-12-27

- Inspected the workspace and parent instruction locations. Repository initially
  contained README.md and Git metadata; the README had an uncommitted user edit.
  Its repository identifier was preserved while expanding the documentation.
- Observed Python 3.11.9, pip 25.1.1 and AWS CLI 2.36.0 on macOS ARM64. AWS CLI
  reports its own Python 3.14.6 runtime, distinct from the project Python.
- Created the local virtual environment and initial project directories,
  requirements, ignore rules, README, planning document and agent instructions.
- Dependencies are introduced per phase. The initial Pytest pin is not a claim
  that the later Scikit-learn/SageMaker/Boto3/Pydantic stack is compatible yet.
- Validation: dependency installation succeeded after approved network access;
  `pip check`, package compilation, scaffold/link checks and Git whitespace checks
  passed. Pytest 9.0.3 runs, but collects zero tests (expected exit 5 for an empty
  scaffold). No application tests are claimed. See docs/evidence/README.md.
- No AWS API calls, resources, data generation, model training or workflows created.

Reproduction commands are in README.md. Evidence to capture: the project file
tree, Python/Pytest versions, dependency check and whitespace check outputs, and
the Git diff showing the scaffold. No model/deployment evidence exists yet.

## Phase 2 execution record — 2026-12-27

- User approved Phase 1 and authorized Phase 2 only.
- Added 100 authored scenarios across electronics, clothing, furniture, household
  appliances and sports accessories. Each has independently written Positive,
  Negative and factual Neutral statements rendered in two lengths.
- Generated 600 unique English review texts: 200 per sentiment, 120 per category,
  40 per category/sentiment combination. Lengths: 8–27 words, mean 16.84.
- Added strict CSV/schema checks, whitespace/Unicode normalisation, missing/invalid
  row removal with audit counts, duplicate removal and conflicting-record errors.
  The clean generated corpus retained all 600 rows with zero removals.
- Kept scenario families and detected near-duplicates together. With seed 42,
  grouped stratification produced train=420 (140/class), validation=90 (30/class),
  test=90 (30/class). All categories are balanced within each split.
- Detected 300 near-duplicate pairs, all within splits; zero identical or detected
  near-identical reviews cross split boundaries. There are 100 indivisible families.
  The lexical detector is not a universal semantic paraphrase guarantee.
- Standard-library implementation; pinned already-installed Pytest dependencies.
  No ML dependency or model fitting was introduced.
- Tests cover schema, missing values, invalid labels, duplicates/conflicts,
  exact stratification, family/similarity leakage, corrupted provenance, CLI use,
  changed seeds and byte-for-byte reproducibility. Actual output is linked in the
  evidence index: **45 passed in 3.20 seconds**. Dependency and source-compilation
  checks also passed.
- Read docs/dataset.md for design, limits and exact commands; README documents
  generation, preparation and testing. Evidence includes the observed JSON report
  and Pytest output. Capture these plus representative labelled CSV rows for the
  assessment. There are still no training metrics or cloud deployment evidence.
- Stop here: Phase 3 requires explicit approval; no AWS resources provisioned.

## Phase 3 execution record — 2026-12-27

- Trained one TF-IDF + Logistic Regression pipeline on the existing 420 training
  rows, with fixed settings and no hyperparameter search. Saved with Joblib.
- Validation (90 rows): accuracy 0.8555555555555555, macro F1 0.8538663926642069.
  Both exceed 0.80, so the local registration eligibility gate passes.
- Most-frequent-class baseline: accuracy 0.3333333333333333, macro F1
  0.16666666666666666; gate rejected it and the command exited 1.
- Held-out test (90 rows), assessed once without tuning: accuracy
  0.7333333333333333, macro F1 0.7339585018529317. These lower results limit claims
  of generalisation; no thresholds, dataset contents or model settings were changed.
- Three local sample predictions matched intended Positive, Negative and Neutral
  labels. Full suite: 52 passed (seven new essential model/gate test cases).
- Dependency installation initially encountered a SciPy 1.15.3 native import error;
  SciPy 1.17.1 resolved it. Final pins passed local checks; cloud compatibility is pending.
- README contains commands and threshold rationale. Evidence index links actual
  evaluation JSON, inference output and Pytest output; capture these for A1/A2/C2.
- All split hashes still match Phase 2. No AWS calls or registration occurred.
  Stop here and await Phase 4 approval.

## Phase 4 progress — 2026-12-27 (not yet executed in AWS)

- Prepared standard SageMaker pipeline JSON builder and thin adapter reusing existing
  preprocessing, training and evaluation code. No additional Python dependencies.
- Pipeline: preprocess S3 data → train → validate → AND gate (both >= 0.80) →
  register as PendingManualApproval, otherwise Fail. No endpoint step.
- Local checks: two passed in 3.62s; builder and compilation checks passed. These
  do not establish AWS service acceptance or managed-container compatibility.
- Region us-east-1; authentication blocked by expired SSO. IAM, bucket, quota and
  image verification are pending. Docker CLI exists but its daemon is not running.
- Setup, proposed CPU jobs/runtime limits and cleanup are in docs/aws-phase4.md.
  No uploads, resources, pipeline execution or registry packages were created.
- Retain Phase 3 held-out accuracy 73.33% and macro F1 73.40%; do not tune on test data.
- Next: renew SSO, verify prerequisites, obtain spending approval, execute and
  capture actual results. Phase 4 remains incomplete until those steps finish.

## Phase 4 provisioning update — 2026-12-27

User explicitly approved required resources and the bounded Phase 4 run.
Using profile `ai-assignment`, account `362223162420`, region `us-east-1`:
- Created bucket `ai-review-analysis-362223162420-us-east-1`; all public access blocked and AES256 default encryption verified.
- Created `ReviewAnalysisSageMakerRole` with project-scoped inline policy and uploaded project code/data.
- Created pipeline `review-analysis` (definition accepted by AWS) and empty package group `review-sentiment`.
- Pinned verified managed image digest `sha256:b77026dc1972b759579139314c03482103809a80fa52e2ee696c52e1270a626d`.
- Training quota L-611FA074 and processing quota L-0307F515 are both zero. Requested increases to one each; both PENDING.
- No pipeline execution, training/processing jobs, registered model versions or endpoints started. Runtime compatibility remains unproven until execution.
- Local held-out limitation remains 73.33% accuracy / 73.40% macro F1.
- Next: check quota requests, then resume the already-authorized Phase 4 run; do not request spending approval again for this scope. Phase 5 remains unauthorized.

## Current cost constraint — 2026-12-28

Stay on the AWS Free plan: no upgrade, no out-of-pocket spending, and no further quota requests. Use the smallest compatible instances with existing quotas, bounded job durations and no idle endpoints. Earlier provisioning approval is subject to these constraints.
Read-only API confirmed ACTIVE FREE plan with USD 99.999072 credits remaining; reported expiry 2027-01-02 04:17:23 UTC. Profile ai-assignment is authenticated. Availability of suitable job quotas is being checked; credits alone do not guarantee service access. Save evidence before plan expiry.

Quota check 2026-12-28: existing ml.t3.medium processing quota is 4; t3.large is 4 and t3.xlarge is 2. No positive CPU training-job quotas appeared; positive training quotas were GPU types. Prefer CPU processing steps (including calling the existing training function) over unnecessary GPUs. This requires adapting the pipeline training step and packaging model output, not changing the ML algorithm. No jobs started during this check.

## Phase 4-6 execution record - 2026-12-28

This record supersedes earlier pending provisioning and execution notes.

### Phase 4 - Cloud ML pipeline

- SageMaker pipeline: review-analysis.
- Execution ID: umen71mwt2kn.
- Used existing ml.t3.medium Processing capacity.
- Preprocessing, training, evaluation, validation gate and
  model registration completed successfully.
- Validation accuracy: 85.56%.
- Validation macro F1: 85.39%.
- Both exceeded the 80% registration threshold.
- Held-out results remain 73.33% accuracy and 73.40% macro F1.
- No account upgrade or additional quota request was required
  for the successful execution.

### Phase 5 - Model registry

- Model package group: review-sentiment.
- Registered model version: 1.
- Initial status: PendingManualApproval.
- Model version 1 was manually approved.

### Phase 6 - Automated deployment

- GitHub Actions authenticates using IAM and OIDC.
- Deployment accepts a specific approved model version.
- Original model bytes are preserved and verified using SHA256.
- Deployment package adds a custom inference handler.
- SageMaker Serverless: 2048 MB memory, maximum concurrency 1.
- Python import failure resolved using explicit PYTHONPATH.
- Model server configured with one worker.
- Positive, Negative and Neutral inference tests passed.
- Response content type verified as application/json.
- Unsigned inference rejected with MissingAuthenticationTokenException.
- Endpoint, endpoint configuration and hosting model deleted.
- Independent endpoint listing confirmed zero active endpoints.

Successful workflow:
https://github.com/tharunit26-lab/ai-customer-feedback-analysis/actions/runs/52323129848

Remaining:
- Boto3 application-level inference integration.
- Rollback documentation and final evidence review.
- Bedrock integration, safety controls and final demonstration.


## Final implementation status - 2026-12-28

This status supersedes earlier roadmap and progress entries.

| Phase | Status |
|---|---|
| Phase 1 - Project setup | Completed |
| Phase 2 - Synthetic dataset | Completed |
| Phase 3 - Local ML model and evaluation | Completed |
| Phase 4 - SageMaker pipeline | Completed |
| Phase 5 - Model registry and approval | Completed |
| Phase 6 - CI/CD and authenticated deployment | Completed |
| Phase 7 - Foundation model and AI safety | Completed |
| Phase 8 - Application integration and testing | Completed |
| Phase 9 - Documentation and submission | In progress |

### Verified results

- Cloud pipeline: all five steps succeeded.
- Cloud validation accuracy: 85.56%.
- Cloud validation macro F1: 85.39%.
- Model version 1: Completed and Approved.
- Bedrock Guardrail version 1: READY.
- Local tests: 97 passed.
- Authenticated cloud inference: verified.
- Unsigned inference: rejected.
- Live foundation model integration: verified.
- Safe partial application response: verified.
- Automatic endpoint cleanup: verified.
- Architecture document: completed.
- Technical decision note: completed.
- README and assessment mapping: updated.
- Final AWS API evidence: collected.

### Remaining work

- Prepare the demonstration guide.
- Review and commit final documentation.
- Perform a bounded interactive CLI demonstration.
- Record the submission video within five minutes.
- Clean up remaining project AWS resources.
- Verify final repository and submission readiness.

Do not repeat training or provisioning unnecessarily.
Do not upgrade the AWS Free plan.
