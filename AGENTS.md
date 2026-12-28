# Project instructions

## Context and scope

University of Moratuwa MSc in Data Science and AI, Applied AI Deployment.
Project: AI-Powered Product Review Analysis for Online Retail. Read README.md and
PLANNING.md before editing. PLANNING.md contains the full rubric and progress.
Optimize for a simple, explainable prototype demonstrating MLOps, security,
reliability and safe managed foundation model integration, not advanced ML.

## Phase boundaries

- Work on one authorized phase at a time. Phase 3 is approved; Phase 4 is authorized
  for preparation. Cloud spending is NOT approved. SSO renewal and prerequisite
  checks are pending. Do not start Phase 5 or deploy an endpoint.
- From Phase 3 onward, keep implementation minimal and beginner-friendly. Avoid
  unnecessary abstractions, documentation, tests or extra ML frameworks.
- Before each phase, explain implementation, purpose and assessment criteria.
- After each phase, run relevant checks, explain actual results, document exact
  commands, identify evidence to capture and update progress in PLANNING.md.
- Stop and wait for the user's confirmation before starting the next phase.
- Never provision billable AWS resources without explicit user confirmation.
  Phase approval alone does not authorize cloud expenditure.
- Complete local development/testing before provisioning. Verify current AWS
  service availability, model access, SDK/container compatibility and quotas
  before cloud implementation. Document region and cost assumptions then.

## Technical choices

- Python 3.11, Scikit-learn TF-IDF + Logistic Regression; three sentiment classes:
  Positive, Negative, Neutral. Synthetic retail review CSV only.
- AWS S3, SageMaker AI Pipelines, Model Registry, SageMaker Endpoint, Bedrock and
  Bedrock Guardrails. Boto3 for authenticated calls, Pydantic for output validation.
- Simple Python CLI, GitHub Actions CI/CD, IAM roles and temporary credentials;
  GitHub-to-AWS authentication must use OIDC.
- No Kubernetes, ECS, API Gateway, databases or frontend frameworks unless the
  user agrees they are necessary. Keep costs low and provide resource cleanup.
- Pin compatible dependencies as introduced; distinguish local and SageMaker
  runtime requirements. Do not claim untested compatibility.

## Required behavior for later phases

- Preprocess, train and evaluate via SageMaker Pipelines. Initially propose and
  justify accuracy >= 0.80 AND macro F1 >= 0.80. Registration must be prevented
  when either fails; demonstrate a local failure test.
- Register passing models as PendingManualApproval. Show versions and manual
  approval. A separate deployment workflow must accept a specific model version,
  verify approval, deploy only approved versions, smoke-test and verify identity.
- Demonstrate authorized SDK inference and rejection of unauthorized inference.
  Document redeployment of an earlier approved version with health, inference and
  version checks; a live rollback is not required.
- Sanitize fabricated sensitive information before sending reviews to Bedrock.
  Require JSON and validate fields, types and lengths using Pydantic. Apply
  Guardrails for prompt attacks and harmful content; show a blocked response.
- Withhold unsafe or invalid generated content. Bedrock failure must preserve a
  successful sentiment result; ML endpoint failure means sentiment unavailable.
  Mock timeouts, access errors and unavailability deterministically.

## Development and evidence

- Preserve existing user changes. Use readable, beginner-friendly Python, small
  functions and explanations that the student can reproduce during assessment.
- Use a local `.venv`. Setup: `python3 -m venv .venv`, then
  `.venv/bin/python -m pip install -r requirements.txt`.
- Check dependencies with `.venv/bin/python -m pip check`, run implemented tests
  with `.venv/bin/python -m pytest`, and check whitespace with `git diff --check`.
  Phase 2 includes data tests; an empty suite (pytest exit 5) is not success.
- Never commit AWS credentials, secrets, real PII or proprietary material. Review
  diffs and evidence; do not print credential files or sensitive environment values.
- Never fabricate metrics, test outcomes, cloud execution or deployment evidence.
  Record pending evidence honestly in docs/evidence/README.md.
- Track reused code sources, licenses and adaptations, original contributions and
  AI assistance. Maintain reproduction instructions and the final submission list.
- Final documentation includes architecture, one-page technical decision note,
  setup/deployment/cleanup/rollback instructions and a video link (<= 5 minutes).

## Phase 2 data handoff

- Read docs/dataset.md before modifying the corpus. The 600 reviews come from 100
  scenario families and have balanced labels/categories. The short and expanded
  versions are related observations, not independent customer samples.
- Regenerate raw CSV and its family manifest together with
  `PYTHONPATH=src .venv/bin/python -m review_analysis.dataset generate --seed 42`.
- Prepare with
  `PYTHONPATH=src .venv/bin/python -m review_analysis.dataset prepare --seed 42`.
  Outputs under data/processed/ are ignored and reproducible.
- Preserve scenario groups and detected similarity groups across 420/90/90
  train/validation/test splits. Never force ratios by breaking groups. The simple
  splitter fails when exact group-stratified quotas cannot be met.
- Later use only review_text as model input. Fit text transformations on training
  only, tune on validation and reserve test data for final evaluation. IDs,
  categories and the family manifest are not model features.
- Record real results in docs/evidence/. Synthetic scores cannot establish
  production generalisation; lexical similarity checks do not detect all semantic
  paraphrases. No training or AWS work was performed during Phase 2.

## Phase 3 handoff

- `train`, `evaluate` and `predict` modules provide local commands documented in README.
- Fixed TF-IDF (word unigrams/bigrams) + Logistic Regression pipeline; no tuning.
- Gate uses validation accuracy AND macro F1 >= 0.80. `--require-eligible` exits 1
  when blocked. This is eligibility only; actual registry integration is pending.
- Observed validation: 85.56% accuracy / 85.39% macro F1; test: 73.33% / 73.40%.
  Do not hide the lower held-out results or use them to tune this model.
- Baseline failed the gate; 52 tests passed. Existing data splits are unchanged.
- Local dependency pins work on Python 3.11.9; SageMaker runtime compatibility
  remains a Phase 4 check. No AWS resources exist from this implementation.

## Phase 4 handoff

- Read docs/aws-phase4.md. Local builder and adapter are prepared; two checks passed.
- Default region is us-east-1; STS failed with expired SSO. Account, role, bucket,
  quotas and managed image availability/runtime have NOT been verified.
- User was asked to run `aws sso login` and supply a project bucket/role.
- Verify prerequisites and container compatibility, then request explicit approval
  for the documented three-job run and S3/log costs before any provisioning/upload.
- Builder artifacts currently contain example bucket/role values. Rebuild with
  verified values before submission. No actual cloud results exist yet.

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

This update supersedes earlier SSO/spending-pending notes. Existing approval covers the bounded Phase 4 run.

## Current cost constraint — 2026-12-28

Stay on the AWS Free plan: no upgrade, no out-of-pocket spending, and no further quota requests. Use the smallest compatible instances with existing quotas, bounded job durations and no idle endpoints. Earlier provisioning approval is subject to these constraints.
Read-only API confirmed ACTIVE FREE plan with USD 99.999072 credits remaining; reported expiry 2027-01-02 04:17:23 UTC. Profile ai-assignment is authenticated. Availability of suitable job quotas is being checked; credits alone do not guarantee service access. Save evidence before plan expiry.

Quota check 2026-12-28: existing ml.t3.medium processing quota is 4; t3.large is 4 and t3.xlarge is 2. No positive CPU training-job quotas appeared; positive training quotas were GPU types. Prefer CPU processing steps (including calling the existing training function) over unnecessary GPUs. This requires adapting the pipeline training step and packaging model output, not changing the ML algorithm. No jobs started during this check.

## Current handoff - 2026-12-28

This section supersedes earlier phase and authorization status notes.

- Phases 1-5 completed successfully.
- Phase 6 cloud deployment and security verification passed.
- Approved model: review-sentiment version 1.
- Serverless deployment uses 2048 MB and concurrency 1.
- All three authenticated sentiment predictions passed.
- Unsigned inference was rejected.
- Automatic endpoint cleanup independently verified.
- Boto3 application integration remains pending.
- Deployment and rollback guide: docs/aws-phase6.md.
- Next phase: Amazon Bedrock integration after user confirmation.
- Develop and mock-test safety controls before exposing FM outputs.
- Stay on AWS Free plan. No upgrade, additional quota requests,
  out-of-pocket spending or idle endpoints.
- Use only the personal ai-assignment AWS profile.

## Latest handover - 2026-12-28

This section supersedes earlier implementation handovers.

Phases 1-8 are complete and verified.
Phase 9 documentation and submission work is in progress.

Read these files before continuing:

- README.md
- PLANNING.md
- docs/architecture.md
- docs/technical-decision.md
- docs/evidence/README.md

### Current verified state

- AWS account: 362223162420
- AWS profile: ai-assignment
- AWS region: us-east-1
- Account plan: AWS Free plan
- Pipeline: review-analysis
- Approved model: review-sentiment version 1
- Foundation model: amazon.nova-micro-v1:0
- Guardrail: eqht6z98oojm, version 1
- Local test suite: 97 passing tests
- No active SageMaker endpoints after integration testing.

Successful integrated workflow:

https://github.com/tharunit26-lab/ai-customer-feedback-analysis/actions/runs/52327365617

### Instructions for continuation

- Do not repeat completed implementation phases.
- Do not retrain the model unnecessarily.
- Do not request additional AWS quotas.
- Do not upgrade the AWS account plan.
- Never use company AWS accounts or company data.
- Use synthetic reviews for demonstration.
- Preserve verified evidence and model provenance.
- Keep any demonstration endpoint temporary.
- Delete temporary resources immediately after demonstration.
- Never commit credentials or unreviewed raw execution logs.
- Do not claim live rollback or interactive CLI success
  until actually demonstrated.

Remaining tasks are demonstration preparation, final repository
review, video recording and AWS resource cleanup.
