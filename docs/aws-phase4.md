# Phase 4: SageMaker pipeline

Status: execution `umen71mwt2kn` started on 2026-12-28 using the active Free plan.
All three jobs use one `ml.t3.medium` Processing instance (existing quota: 4),
30 GB volume and 900-second runtime limit. Training runs the same Scikit-learn
function inside a Processing job and packages `model.tar.gz`; no Training-job
quota is needed. No plan upgrade or additional quota requests.

The pipeline is `Preprocess → Train → Evaluate → ValidationGate → Register/Fail`.
It reads the existing raw CSV and family manifest from S3 and reuses Phase 2 splitting
and Phase 3 model code. Both validation metrics must be >= 0.80. Only the passing
branch registers, with `PendingManualApproval`. No endpoint or manual approval step.

AWS documents [Scikit-learn 1.4-2](https://docs.aws.amazon.com/sagemaker/latest/dg/sklearn.html)
and a [Python 3.12 container release](https://github.com/aws/sagemaker-scikit-learn-container/releases).
Use one verified managed image for all jobs and the registry; record its digest
before execution. Retrain with its bundled Scikit-learn 1.4.2; do not load the local
1.7.2 model into it or install the local requirements over its packages. Cloud
metrics may differ. Local held-out accuracy **73.33%**, macro F1 **73.40%** remain a
documented limitation; this pipeline never evaluates or tunes on the test split.

## Restore access and check prerequisites (read-only)

```sh
aws sso login
aws sts get-caller-identity
aws configure get region
aws service-quotas list-service-quotas --service-code sagemaker --region us-east-1 --query "Quotas[contains(QuotaName, 'ml.m5')].[QuotaName,Value]"
```

Then identify the project bucket and execution role. Check bucket region, encryption
and public-access blocking; role trust, S3 prefix access, job/registry permissions,
and caller `iam:PassRole`. Inspect the managed image using ECR and test the container
locally if available (Docker daemon was not running during the initial check).
No cloud run is authorized until these checks and explicit spending confirmation.

## Prepare locally

Set `REVIEW_BUCKET`, `REVIEW_ROLE_ARN` and `REVIEW_IMAGE` to verified values.
The initial image candidate is
`683313688378.dkr.ecr.us-east-1.amazonaws.com/sagemaker-scikit-learn:1.4-2-cpu-py3`;
its availability/digest still needs authenticated verification.

```sh
python3 pipelines/build.py --bucket "$REVIEW_BUCKET" --role-arn "$REVIEW_ROLE_ARN" --image-uri "$REVIEW_IMAGE"
.venv/bin/python -m pytest -q tests/test_pipeline.py
```

The builder makes local JSON, a source bundle and IAM templates under
`artifacts/cloud/`. It makes no AWS calls and adds no SDK dependencies. The AWS CLI
submits the standard [pipeline step definition](https://docs.aws.amazon.com/sagemaker/latest/dg/build-and-manage-steps-types.html).

## After explicit confirmation only

Planned maximum per run: three sequential `ml.t3.medium` processing jobs, one instance each, 30 GB volumes, 900-second runtime
limits. Compute, S3 requests/storage and CloudWatch logs can incur charges;
see [AWS pricing](https://aws.amazon.com/sagemaker/ai/pricing/). No persistent compute.
Quota limits and capacity must permit one instance of each job type.

If a new bucket/role is needed, review the generated IAM templates first. Create
only project-dedicated resources; do not modify a shared role:

```sh
aws s3api create-bucket --bucket "$REVIEW_BUCKET" --region us-east-1
aws s3api put-public-access-block --bucket "$REVIEW_BUCKET" --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws iam create-role --role-name ReviewAnalysisSageMakerRole --assume-role-policy-document file://artifacts/cloud/trust.json
aws iam put-role-policy --role-name ReviewAnalysisSageMakerRole --policy-name ReviewAnalysisPipeline --policy-document file://artifacts/cloud/execution-policy.json
```

Reuse verified existing resources instead when supplied. Upload only project data/code:

```sh
aws s3 cp data/raw/reviews.csv "s3://$REVIEW_BUCKET/review-analysis/raw/reviews.csv"
aws s3 cp data/raw/review_families.json "s3://$REVIEW_BUCKET/review-analysis/raw/review_families.json"
aws s3 cp artifacts/cloud/code/ "s3://$REVIEW_BUCKET/review-analysis/code/" --recursive
aws s3 cp artifacts/cloud/source.tar.gz "s3://$REVIEW_BUCKET/review-analysis/source.tar.gz"
aws sagemaker create-model-package-group --model-package-group-name review-sentiment --region us-east-1
aws sagemaker create-pipeline --pipeline-name review-analysis --role-arn "$REVIEW_ROLE_ARN" --pipeline-definition file://artifacts/cloud/pipeline.json --region us-east-1
aws sagemaker start-pipeline-execution --pipeline-name review-analysis --region us-east-1
```

For an existing pipeline use `update-pipeline` with the same arguments; do not
recreate an existing package group. Record the execution ARN and use
`describe-pipeline-execution` and `list-pipeline-execution-steps` with
`--pipeline-execution-arn`. Download the evaluation JSON from the reported S3
output and verify the package's `PendingManualApproval` status with
`describe-model-package`. These are future checks, not completed evidence.

## Cleanup

Stop an active run with `stop-pipeline-execution --pipeline-execution-arn ...`.
After preserving evidence, delete project model-package versions, then the package
group, and the `review-analysis` pipeline. Remove only the `review-analysis/` S3
prefix; delete the bucket only if created solely for this assignment. Delete the
project role's inline policy and role only if newly created. Remove project job log
streams or set a short retention period; do not delete shared SageMaker log groups.
Completed jobs leave no running endpoint, but stored artifacts/logs remain chargeable.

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
