# Evidence index

Only record observed outcomes. Review logs/screenshots for credentials and real
PII before committing or sharing. Use fabricated PII for sanitization examples.

## Phase 1 — local scaffold

Observed on 2026-12-27, macOS ARM64, Python 3.11.9:

| Command / check | Actual result |
| --- | --- |
| `python3 -m venv .venv` | Created local virtual environment |
| `.venv/bin/python -m pip install -r requirements.txt` | Sandbox network restriction prevented package lookup |
| `.venv/bin/python -m pip install --no-cache-dir -r requirements.txt` | Succeeded after network permission; Pytest 9.0.3 installed |
| `.venv/bin/python -m pip check` | No broken requirements found |
| `.venv/bin/python -m pytest --version` | pytest 9.0.3 |
| `.venv/bin/python -m pytest` | Zero tests collected; exit 5, expected for this scaffold |
| `.venv/bin/python -m compileall -q src` | Passed |
| `git diff --check` | Passed |
| `git check-ignore .venv/example .env .aws/credentials artifacts/model.joblib data/processed/train.csv` | All five paths ignored |
| One-off local scaffold inspection | Expected directories and local Markdown links exist; documentation whitespace valid |

Installed transitive versions observed: iniconfig 2.3.1, packaging 26.4,
pluggy 1.7.0 and Pygments 2.21.1. These are an execution record, not a lockfile.
The virtual environment's pip is 24.0; the system interpreter's pip is 25.1.1.

Capture the repository tree and these terminal outputs for supporting evidence:

```sh
rg --files --hidden -g '!.git/**' -g '!.venv/**'
python3 --version
.venv/bin/python -m pytest --version
.venv/bin/python -m pip check
git diff --check
git status --short
```

This record describes observed local checks, not attached screenshots or external
evidence links. No application test suite exists yet; no model evaluation or AWS
deployment had run at the end of Phase 1.

## Phase 2 — local synthetic data and splits

Observed on 2026-12-27 using Python 3.11.9 and Pytest 9.0.3. Evidence files:

- [Actual dataset report](phase2-dataset-report.json), copied from the completed
  preparation run's `data/processed/dataset_report.json`.
- [Actual Pytest output](phase2-pytest.txt), captured from the terminal run.
- [Raw synthetic CSV](../../data/raw/reviews.csv),
  [family manifest](../../data/raw/review_families.json) and
  [authored scenarios](../../configs/review_scenarios.psv).
- [Dataset design and limitations](../dataset.md).

| Check | Actual result |
| --- | --- |
| Corpus | 600 rows, 600 unique review IDs and normalised review texts |
| Sentiment | 200 Positive, 200 Negative, 200 Neutral |
| Categories | Five categories, 120 rows each; 40 of each sentiment per category |
| Length | 8–27 words; mean 16.84 |
| Preprocessing | All 600 rows retained; zero missing/invalid/duplicate removals |
| Training | 420 rows, 140 per sentiment, 84 per category |
| Validation | 90 rows, 30 per sentiment, 18 per category |
| Testing | 90 rows, 30 per sentiment, 18 per category |
| Group isolation | 100 scenario families; no family crosses splits |
| Lexical similarity | 300 near-duplicate pairs within splits; zero across splits |
| Tests | 45 passed in 3.20 seconds; exit 0 |
| Reproducibility | Tests confirmed byte-identical regeneration and preparation outputs |
| Dependencies | Offline installation of existing pins succeeded; no broken requirements |
| Compilation / whitespace | Passed |

Executed commands (from repository root):

```sh
PYTHONPATH=src .venv/bin/python -m review_analysis.dataset generate
PYTHONPATH=src .venv/bin/python -m review_analysis.dataset prepare
.venv/bin/python -m pip install --no-index -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q > docs/evidence/phase2-pytest.txt
.venv/bin/python -m compileall -q src tests
git diff --check
```

Both data commands default to seed 42; README also shows the explicit seed option.
`--no-index` succeeded because the pinned dependencies were already installed;
use the ordinary README installation command for a fresh environment.

Capture representative labelled reviews, the report, test output and the split
counts for the assessment. The report's SHA-256 fields identify the source and
split files; generated splits are ignored but reproducible from tracked sources.
No cloud calls, training or evaluation took place. These checks establish local
data quality and splitting behavior, not model accuracy or production validity.

## Phase 3 — local model and eligibility gate

Observed on 2026-12-27, Python 3.11.9, Scikit-learn 1.7.2:

| Evaluation | Accuracy | Macro F1 | Validation gate |
| --- | ---: | ---: | --- |
| [Validation](phase3-validation.json), 90 rows | 85.56% | 85.39% | Eligible |
| [Constant-class baseline](phase3-baseline-validation.json), 90 rows | 33.33% | 16.67% | Blocked; command exit 1 |
| [Held-out test](phase3-test.json), 90 rows | 73.33% | 73.40% | Not used for eligibility |

The test was evaluated once with the unchanged final model. Its scores fall below
80%, showing limited generalisation even though the validation gate passes. No
tuning, threshold reduction or split changes followed. The reports contain exact
metrics and model/data hashes; all split hashes match Phase 2 evidence.

- [Inference output](phase3-inference.json): three sample reviews predicted as
  Positive, Negative and Neutral, matching their intended labels.
- [Pytest output](phase3-pytest.txt): **52 passed in 26.16s**, including seven new
  gate and persistence cases. Baseline test confirms exit 1, preventing a subsequent
  registration command chained with `&&`. No real registry call was made.
- Model files: ignored local `artifacts/model.joblib` and `artifacts/baseline.joblib`.
- Commands: README's training, evaluation, baseline and inference blocks were run.
  Test output was captured with
  `.venv/bin/python -m pytest -q > docs/evidence/phase3-pytest.txt`.
- `pip check` passed. The first run failed during SciPy 1.15.3 import on this Mac;
  installing the pinned 1.17.1 wheel resolved it before successful training/testing.
  Source compilation and whitespace checks passed. No AWS resources were provisioned.

Capture the linked metrics, rejected baseline gate output and inference examples
for assessment. Actual SageMaker registration/approval remains future work.

## Phase 4 — preparation only

- Configured region: us-east-1. `aws sts get-caller-identity` failed with
  `Token has expired and refresh failed`; no account identity was verified.
- [Local checks](phase4-local-checks.txt): two passed in 3.62s. Tested gate wiring
  and the adapter's preprocessing/training/validation path in the local environment.
- Builder generated example pipeline JSON/code bundle locally; compilation and
  whitespace checks passed. No new dependencies or AWS writes.
- [Setup/run/cleanup commands](../aws-phase4.md). Managed image, role, bucket and
  quotas still require verification after SSO login; live results are **pending**.
- No execution ARN, cloud metrics or registered package exists from this phase.
  Capture them only after explicit spending approval and actual execution.

## Remaining evidence (not yet captured)

| Requirement | Evidence to collect |
| --- | --- |
| A1 | Successful pipeline steps and execution identifier |
| A2 | Cloud registration conditional on the gate (local metrics/failure test above) |
| A3 | Registry versions, PendingManualApproval and manual approval |
| A4 | OIDC deployment workflow, rejected unapproved version and successful smoke test |
| A5 | Authorized inference, unauthorized rejection and deployed version identity |
| A6 | Rollback procedure with health, inference and version checks; no live rollback required |
| B1 | Bedrock-generated summary and recommendations |
| B2 | Structured JSON validation success and invalid response rejection |
| B3 | Synthetic PII before-and-after sanitization |
| B4 | Guardrail configuration and blocked response |
| B5 | Deterministic mocked timeout/access/unavailability tests and safe fallbacks |
| C1–C2 | Architecture, reproducible instructions, configuration and technical decision note |
| C3 | Supporting evidence links and demonstration video <= 5 minutes |

Demonstration video link: pending recording.
Supporting external evidence links: pending capture.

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

## Phase 6 - Cloud deployment evidence

Date: 2026-12-28

- Successful deployment and security verification:
  https://github.com/tharunit26-lab/ai-customer-feedback-analysis/actions/runs/52323129848
- Three authenticated inference tests passed.
- JSON response content type verified.
- Unsigned inference rejected with MissingAuthenticationTokenException.
- Automatic cleanup completed.
- Independent endpoint listing returned an empty list.
- Raw evidence downloaded locally under evidence/phase6/.
- Raw logs require sensitive-information review before publication.
