"""Build a SageMaker pipeline JSON and code bundle locally. No AWS calls."""

import argparse
import json
from pathlib import Path
import shutil
import tarfile


def ref(path):
    return {"Get": path}


def join(*values):
    return {"Std:Join": {"On": "/", "Values": list(values)}}


def definition(bucket, role, image):
    base = f"s3://{bucket}/review-analysis"
    run = join(base, "runs", ref("Execution.PipelineExecutionId"))

    def source(step, output):
        return ref(f"Steps.{step}.ProcessingOutputConfig.Outputs['{output}'].S3Output.S3Uri")

    def input_data(name, uri, local):
        return {"InputName": name, "S3Input": {
            "S3Uri": uri, "LocalPath": f"/opt/ml/processing/{local}",
            "S3DataType": "S3Prefix", "S3InputMode": "File",
            "S3DataDistributionType": "FullyReplicated",
        }}

    def processing(name, mode, inputs, outputs):
        return {"Name": name, "Type": "Processing", "Arguments": {
            "RoleArn": role,
            "AppSpecification": {"ImageUri": image,
                "ContainerEntrypoint": ["python3", "/opt/ml/processing/code/cloud_step.py"],
                "ContainerArguments": ["--step", mode]},
            "Environment": {"PYTHONPATH": "/opt/ml/processing/code"},
            "ProcessingResources": {"ClusterConfig": {
                "InstanceCount": 1, "InstanceType": "ml.t3.medium", "VolumeSizeInGB": 30}},
            "StoppingCondition": {"MaxRuntimeInSeconds": 900},
            "ProcessingInputs": [input_data("code", base + "/code/", "code"), *inputs],
            "ProcessingOutputConfig": {"Outputs": [
                {"OutputName": output, "S3Output": {
                    "S3Uri": join(run, name, output), "LocalPath": local,
                    "S3UploadMode": "EndOfJob"}} for output, local in outputs
            ]},
        }}

    preprocess = processing("Preprocess", "preprocess", [
        input_data("raw", ref("Parameters.InputDataUri"), "input")
    ], [("data", "/opt/ml/processing/output")])
    training = processing("Train", "train", [
        input_data("train", join(source("Preprocess", "data"), "train.csv"), "train")
    ], [("model", "/opt/ml/processing/model")])
    model = join(source("Train", "model"), "model.tar.gz")
    evaluation = processing("Evaluate", "evaluate", [
        input_data("model", model, "model"),
        input_data("validation", join(source("Preprocess", "data"), "validation.csv"), "validation"),
    ], [("evaluation", "/opt/ml/processing/evaluation")])
    evaluation["PropertyFiles"] = [{"PropertyFileName": "ValidationMetrics",
                                    "OutputName": "evaluation", "FilePath": "validation.json"}]
    register = {"Name": "Register", "Type": "RegisterModel", "Arguments": {
        "ModelPackageGroupName": "review-sentiment",
        "ModelApprovalStatus": "PendingManualApproval",
        "ModelPackageDescription": "Validation-gated synthetic-review prototype; local held-out accuracy 73.33%, macro F1 73.40%.",
        "InferenceSpecification": {
            "Containers": [{"Image": image, "ModelDataUrl": model}],
            "SupportedContentTypes": ["application/json"],
            "SupportedResponseMIMETypes": ["application/json"],
        },
        "ModelMetrics": {"ModelQuality": {"Statistics": {
            "ContentType": "application/json", "S3Uri": join(source("Evaluate", "evaluation"), "validation.json")}}},
    }}
    gate = {"Name": "ValidationGate", "Type": "Condition", "Arguments": {
        "Conditions": [{"Type": "GreaterThanOrEqualTo", "LeftValue": {
            "Std:JsonGet": {"PropertyFile": ref("Steps.Evaluate.PropertyFiles.ValidationMetrics"),
                            "Path": f"metrics.{metric}"}}, "RightValue": 0.8}
            for metric in ("accuracy", "macro_f1")],
        "IfSteps": [register],
        "ElseSteps": [{"Name": "RejectModel", "Type": "Fail",
                       "Arguments": {"ErrorMessage": "Both validation metrics must reach 0.80; registration blocked."}}],
    }}
    return {"Version": "2020-12-01", "Metadata": {},
            "Parameters": [{"Name": "InputDataUri", "Type": "String", "DefaultValue": base + "/raw/"}],
            "Steps": [preprocess, training, evaluation, gate]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--role-arn", required=True)
    parser.add_argument("--image-uri", required=True, help="Verified AWS managed sklearn image, same runtime for all steps")
    args = parser.parse_args()
    output = Path("artifacts/cloud")
    code = output / "code"
    code.mkdir(parents=True, exist_ok=True)
    shutil.copyfile("pipelines/cloud_step.py", code / "cloud_step.py")
    shutil.copytree("src/review_analysis", code / "review_analysis", dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__"))
    with tarfile.open(output / "source.tar.gz", "w:gz") as archive:
        for path in sorted(code.rglob("*.py")):
            archive.add(path, arcname=str(path.relative_to(code)))
    (output / "pipeline.json").write_text(
        json.dumps(definition(args.bucket, args.role_arn, args.image_uri), indent=2) + "\n")
    account = args.role_arn.split(":")[4]
    region = args.image_uri.split(".")[3]
    sm = f"arn:aws:sagemaker:{region}:{account}"
    documents = {
        "trust.json": {"Version": "2012-10-17", "Statement": [{
            "Effect": "Allow", "Principal": {"Service": "sagemaker.amazonaws.com"},
            "Action": "sts:AssumeRole", "Condition": {"StringEquals": {"aws:SourceAccount": account}}
        }]},
        "execution-policy.json": {"Version": "2012-10-17", "Statement": [
            {"Effect": "Allow", "Action": ["s3:ListBucket", "s3:GetBucketLocation"],
             "Resource": f"arn:aws:s3:::{args.bucket}"},
            {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"],
             "Resource": f"arn:aws:s3:::{args.bucket}/review-analysis/*"},
            {"Effect": "Allow", "Action": ["sagemaker:CreateTrainingJob", "sagemaker:DescribeTrainingJob",
                "sagemaker:StopTrainingJob", "sagemaker:CreateProcessingJob", "sagemaker:DescribeProcessingJob",
                "sagemaker:StopProcessingJob", "sagemaker:AddTags"],
             "Resource": [sm + ":training-job/pipelines-*", sm + ":processing-job/pipelines-*"]},
            {"Effect": "Allow", "Action": ["sagemaker:CreateModelPackage", "sagemaker:DescribeModelPackage",
                "sagemaker:DescribeModelPackageGroup", "sagemaker:AddTags"],
             "Resource": [sm + ":model-package/review-sentiment/*", sm + ":model-package-group/review-sentiment"]},
            {"Effect": "Allow", "Action": "iam:PassRole", "Resource": args.role_arn,
             "Condition": {"StringEquals": {"iam:PassedToService": "sagemaker.amazonaws.com"}}},
            {"Effect": "Allow", "Action": "ecr:GetAuthorizationToken", "Resource": "*"},
            {"Effect": "Allow", "Action": ["ecr:BatchCheckLayerAvailability", "ecr:BatchGetImage",
                "ecr:GetDownloadUrlForLayer"],
             "Resource": f"arn:aws:ecr:{region}:{args.image_uri.split('.')[0]}:repository/sagemaker-scikit-learn"},
            {"Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"],
             "Resource": f"arn:aws:logs:{region}:{account}:log-group:/aws/sagemaker/*"},
        ]},
    }
    for filename, document in documents.items():
        (output / filename).write_text(json.dumps(document, indent=2) + "\n")
    print(f"Created {output}/pipeline.json and source bundle locally; nothing uploaded.")


if __name__ == "__main__":
    main()
