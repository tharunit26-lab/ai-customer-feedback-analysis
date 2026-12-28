import hashlib
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

ACCOUNT = "362223162420"
REGION = "us-east-1"
GROUP = "review-sentiment"

version = sys.argv[1]

if not re.fullmatch(r"[1-9][0-9]*", version):
    raise ValueError("Invalid model version")

arn = (
    f"arn:aws:sagemaker:{REGION}:{ACCOUNT}:"
    f"model-package/{GROUP}/{version}"
)


def aws(*args):
    return subprocess.check_output(
        ["aws", *args, "--region", REGION],
        text=True
    )


package = json.loads(aws(
    "sagemaker", "describe-model-package",
    "--model-package-name", arn
))

if package["ModelApprovalStatus"] != "Approved":
    raise RuntimeError("Deployment blocked: model not approved")

if package["ModelPackageStatus"] != "Completed":
    raise RuntimeError("Model registration is incomplete")

container = package["InferenceSpecification"]["Containers"][0]

source = container["ModelDataUrl"]
image = container["Image"]

bucket, key = source.removeprefix("s3://").split("/", 1)

work = Path("artifacts/deployment") / f"v{version}"
work.mkdir(parents=True, exist_ok=True)

original = work / "approved-model.tar.gz"

metadata = json.loads(aws(
    "s3api", "get-object",
    "--bucket", bucket,
    "--key", key,
    "--if-match", container["ModelDataETag"],
    str(original)
))

with tarfile.open(original, "r:gz") as archive:
    member = archive.getmember("model.joblib")

    if not member.isfile():
        raise RuntimeError("Invalid model artifact")

    model_bytes = archive.extractfile(member).read()

model_hash = hashlib.sha256(model_bytes).hexdigest()

model_file = work / "model.joblib"
model_file.write_bytes(model_bytes)

handler = Path("inference/inference.py")
target = work / "model.tar.gz"

with tarfile.open(target, "w:gz") as archive:
    archive.add(model_file, arcname="model.joblib")
    archive.add(handler, arcname="code/inference.py")

with tarfile.open(target, "r:gz") as archive:
    packaged = archive.extractfile("model.joblib").read()

assert hashlib.sha256(packaged).hexdigest() == model_hash

manifest = {
    "model_version": version,
    "model_package_arn": arn,
    "original_model_uri": source,
    "image": image,
    "model_sha256": model_hash,
    "deployment_package": str(target),
    "deployment_sha256": hashlib.sha256(
        target.read_bytes()
    ).hexdigest()
}

(work / "manifest.json").write_text(
    json.dumps(manifest, indent=2)
)

print(json.dumps(manifest, indent=2))
print("Deployment package prepared successfully.")
