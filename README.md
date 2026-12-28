# AI-Powered Product Review Analysis for Online Retail

Repository: `ai-customer-feedback-analysis`.

University of Moratuwa — MSc in Data Science and AI, Applied AI Deployment.
This prototype will help retailers and business analysts understand customer
sentiment and identify product improvements. The emphasis is MLOps, secure
deployment, reliability and safe foundation model integration.

## Current status

- Phases 1-5: Completed.
- Phase 6: Automated cloud deployment and security tests passed.
- Approved model: review-sentiment version 1.
- SageMaker Serverless inference: all three sentiment tests passed.
- Unauthenticated requests are rejected.
- Automatic resource cleanup verified; no active endpoints.
- Application-level SDK integration and rollback documentation pending.
- Phases 7-9: Bedrock integration, safety and final documentation pending.

[Successful deployment evidence](https://github.com/tharunit26-lab/ai-customer-feedback-analysis/actions/runs/52323129848)

See [PLANNING.md](PLANNING.md) for the roadmap and
[AGENTS.md](AGENTS.md) for development instructions.

## Planned behavior and stack

A Python CLI will accept a synthetic retail review. TF-IDF and Scikit-learn
Logistic Regression will classify it as Positive, Negative or Neutral. Amazon
Bedrock will produce a concise summary and actionable improvement recommendations,
protected by PII sanitization, Bedrock Guardrails and Pydantic JSON validation.

AWS services: S3, SageMaker AI Pipelines, Model Registry and Endpoint, and Bedrock.
GitHub Actions will deploy an explicitly selected, manually approved model version
using IAM roles and OIDC temporary credentials. Boto3 will make authenticated
inference requests. Pytest will test local behavior and mocked dependency failures.

## Local setup

Run from the repository root using Python 3.11 (initially verified on 3.11.9):

```sh
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -m pytest -q
git diff --check
```

Requirements pin Scikit-learn, Joblib, their dependencies and Pytest for Python
3.11.9. AWS SDK and validation packages will be added when their phases begin.
Pytest 9.0.3 supports Python 3.11 according to its
[PyPI metadata](https://pypi.org/project/pytest/9.0.3/); installation and `pip check`
provide local compatibility checks. AWS CLI is optional for local development and no AWS
credentials are needed for these commands.

## Generate, preprocess and split the dataset

Run from the repository root (no AWS access or credentials needed):

```sh
PYTHONPATH=src .venv/bin/python -m review_analysis.dataset generate --seed 42
PYTHONPATH=src .venv/bin/python -m review_analysis.dataset prepare --seed 42
.venv/bin/python -m pytest -q
.venv/bin/python -m pip check
```

The first command writes [reviews.csv](data/raw/reviews.csv) and a
[family manifest](data/raw/review_families.json). The second cleans the data and
writes `cleaned_reviews.csv`, `train.csv`, `validation.csv`, `test.csv` and
`dataset_report.json` under `data/processed/`. The outputs are overwritten when
rerun. Raw data and generation sources are version controlled; processed files
are ignored and reproducible. Use `--help` for path options.

| Dataset | Reviews | Positive | Negative | Neutral |
| --- | ---: | ---: | ---: | ---: |
| Full corpus | 600 | 200 | 200 | 200 |
| Training | 420 | 140 | 140 | 140 |
| Validation | 90 | 30 | 30 | 30 |
| Testing | 90 | 30 | 30 | 30 |

Each of the five categories has 120 reviews. The corpus covers 100 authored
scenarios, each with three sentiment statements in short and expanded forms.
Related versions stay together during splitting; lexical similarity checks also
join accidental near-duplicates. Observed cross-split matches: **zero** under the
documented detection rules. Reviews contain 8–27 words. The 600 rows are not 600
independent customer observations, and future scores will describe this synthetic
exercise, not production performance.

Preprocessing audits missing/invalid rows and removes exact duplicates. Conflicting
IDs or labels cause errors. If groups cannot meet the exact split quotas, splitting
fails rather than allowing overlap. See [the dataset guide](docs/dataset.md) for
label definitions, similarity thresholds, limitations and Phase 3 handoff rules.

## Train, evaluate and run local inference

Use the existing splits; do not regenerate or change them to improve model scores.
From the repository root:

```sh
PYTHONPATH=src .venv/bin/python -m review_analysis.train
PYTHONPATH=src .venv/bin/python -m review_analysis.evaluate --require-eligible
PYTHONPATH=src .venv/bin/python -m review_analysis.evaluate --split test --data data/processed/test.csv --output artifacts/test.json
PYTHONPATH=src .venv/bin/python -m review_analysis.predict --review "The shirt feels soft and comfortable, and the stitching has held up well." --review "The headphones stopped working after two days and the cable is broken." --review "The bottle has a screw cap and holds seven hundred millilitres."
```

Training fits one Scikit-learn pipeline: TF-IDF word unigrams/bigrams followed by
Logistic Regression (`C=1`, `lbfgs`, `max_iter=1000`, seed 42). Only training review
text is fitted; IDs and categories are excluded. No hyperparameter search is used.
The model is saved to `artifacts/model.joblib`; evaluation writes `validation.json`
and `test.json` alongside it. These local artifacts are ignored by Git. Load only
trusted Joblib files, using the pinned environment.

Both **validation accuracy >= 0.80 AND macro F1 >= 0.80** are required, using
unrounded scores. Accuracy measures overall correctness; macro F1 gives each class
equal weight. The proposed 80% floor is substantially above the balanced dataset's
33.33% constant-class baseline, while remaining an initial prototype criterion,
not a production guarantee. Test metrics are a final assessment and do not decide
registration eligibility. No tuning follows test evaluation.

`--require-eligible` exits 1 if validation fails, so a subsequent command chained
with `&&` will not run. A saved model is not automatically eligible or registered.
Run the held-out assessment separately even if the validation gate fails.

Demonstrate the failing baseline gate:

```sh
PYTHONPATH=src .venv/bin/python -m review_analysis.train --baseline
PYTHONPATH=src .venv/bin/python -m review_analysis.evaluate --model artifacts/baseline.joblib --output artifacts/baseline-validation.json --require-eligible
.venv/bin/python -m pytest -q
```

The baseline always predicts the most frequent training class (a deterministic
tie on this balanced data). Its gate command is expected to exit 1 and print
`Registration blocked`. Actual metrics and test output are in the
[evidence index](docs/evidence/README.md). These are local eligibility checks;
SageMaker registration is not implemented yet. Training and evaluation accept
explicit input/output paths (`--help`) for reuse in future SageMaker steps.

Actual results: validation accuracy **85.56%**, macro F1 **85.39%** (gate passes);
held-out test accuracy **73.33%**, macro F1 **73.40%**. The lower test scores show
limited generalisation despite validation eligibility. No tuning or dataset changes
followed test evaluation. Baseline: **33.33%** accuracy, **16.67%** macro F1 (blocked).
All **52 tests passed**, including seven new model/gate cases.

## Repository layout

Phase 4 setup and execution commands: [SageMaker pipeline](docs/aws-phase4.md).
The builder reuses existing code and requires no additional Python packages.
Two local adapter/gate checks passed; live pipeline results are still pending.

```text
src/review_analysis/   Data preparation, training, evaluation and inference
tests/                Data quality, reproducibility and essential model/gate tests
data/raw/             Version-controlled synthetic CSV and family manifest
data/processed/       Ignored generated splits
configs/              Authored scenario bank; pipeline configuration comes later
pipelines/            SageMaker definition builder and thin job adapter
scripts/              Future local, deployment and verification commands
.github/workflows/    Future CI and separate deployment workflows
docs/dataset.md        Data design, label policy and limitations
docs/evidence/        Evidence index, dataset report and actual test output
artifacts/            Ignored generated models and evaluation outputs
PLANNING.md           Complete requirements, roadmap and progress
AGENTS.md             Instructions for future development sessions
requirements.txt      Phase-specific pinned direct dependencies
```

## Safety, costs and reproducibility

- Use only synthetic reviews and fabricated PII; never use company data.
- Never commit credentials, API keys, tokens or secrets. `.gitignore` is a first
  layer, not a secret scanner; review diffs and evidence before committing.
- Complete local development and tests before provisioning. Explicit user
  confirmation is required before creating billable AWS resources.
- Before cloud work, verify region/service/model availability, quotas and SDK /
  SageMaker container compatibility. These checks have not happened yet.
- Keep infrastructure minimal; no frontend, databases, Kubernetes, ECS or API Gateway.
- Future resource instructions must include cleanup steps. Phase 1 creates only
  local files and an ignored virtual environment. Phase 2 also produces local data;
  there is nothing in AWS to clean up.

## Submission and evidence

[Evidence index](docs/evidence/README.md) records actual checks and remaining
evidence. Architecture, AWS setup, rollback/cleanup instructions, the one-page
technical decision note and a demonstration video of at most five minutes are
pending. Do not treat planned behavior as demonstrated behavior.

Original contributions so far: project-specific planning, scaffolding, authored
synthetic scenarios, data/model utilities and tests prepared with Codex assistance for
student review. No external application code or customer reviews have been copied.
Pytest is a third-party dependency (MIT); future reused code must record
its source, license and adaptations separately from original contributions.
The model uses the public APIs of [Scikit-learn](https://pypi.org/project/scikit-learn/1.7.2/)
and [Joblib](https://pypi.org/project/joblib/1.5.3/) (BSD-3-Clause); no external
application code was copied.
