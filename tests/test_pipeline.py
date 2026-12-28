"""Check the cloud gate wiring and run the small adapter locally."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile


ROOT = Path(__file__).resolve().parents[1]


def test_pipeline_registers_only_in_passing_branch():
    spec = importlib.util.spec_from_file_location("build", ROOT / "pipelines/build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pipeline = module.definition("example-bucket", "example-role",
                                 "683313688378.dkr.ecr.us-east-1.amazonaws.com/sagemaker-scikit-learn:1.4-2-cpu-py3")
    steps = pipeline["Steps"]
    assert [step["Type"] for step in steps] == ["Processing", "Processing", "Processing", "Condition"]
    gate = steps[-1]["Arguments"]
    assert [c["LeftValue"]["Std:JsonGet"]["Path"] for c in gate["Conditions"]] == [
        "metrics.accuracy", "metrics.macro_f1"]
    assert all(c["Type"] == "GreaterThanOrEqualTo" and c["RightValue"] == 0.8 for c in gate["Conditions"])
    assert gate["IfSteps"][0]["Arguments"]["ModelApprovalStatus"] == "PendingManualApproval"
    assert gate["ElseSteps"][0]["Type"] == "Fail"
    assert "test.csv" not in json.dumps(steps[2])


def test_cloud_adapter_locally(tmp_path):
    environment = dict(os.environ, PYTHONPATH=str(ROOT / "src"),
                       SM_CHANNEL_TRAIN=str(tmp_path / "output"), SM_MODEL_DIR=str(tmp_path / "model"))
    (tmp_path / "input").mkdir()
    for filename in ("reviews.csv", "review_families.json"):
        shutil.copyfile(ROOT / "data/raw" / filename, tmp_path / "input" / filename)

    def run(mode):
        subprocess.run([sys.executable, str(ROOT / "pipelines/cloud_step.py"), "--step", mode,
                        "--processing-dir", str(tmp_path)], env=environment, check=True)

    run("preprocess")
    (tmp_path / "train").mkdir()
    shutil.copyfile(tmp_path / "output/train.csv", tmp_path / "train/train.csv")
    run("train")
    assert (tmp_path / "model/model.tar.gz").is_file()
    (tmp_path / "validation").mkdir()
    shutil.copyfile(tmp_path / "output/validation.csv", tmp_path / "validation/validation.csv")
    run("evaluate")
    report = json.loads((tmp_path / "evaluation/validation.json").read_text())
    assert report["rows"] == 90 and report["split"] == "validation"
    assert set(report["metrics"]) == {"accuracy", "macro_f1"}
