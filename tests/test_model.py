"""Essential checks: saved pipeline, training-only vocabulary and release gate."""

import json
import os
from pathlib import Path
import subprocess
import sys

import joblib
import pytest

from review_analysis.data import write_reviews
from review_analysis.evaluate import evaluate, registration_eligible
from review_analysis.train import train


@pytest.fixture
def training_csv(tmp_path):
    rows = [
        {"review_id": str(index), "product_category": "electronics",
         "review_text": text, "sentiment": label}
        for index, (text, label) in enumerate([
            ("Comfortable headphones with clear sound.", "Positive"),
            ("Broken headphones with irritating noise.", "Negative"),
            ("These headphones include a cable.", "Neutral"),
        ])
    ]
    path = tmp_path / "train.csv"
    write_reviews(path, rows)
    return path, rows


@pytest.mark.parametrize("metrics, expected", [
    ({"accuracy": 0.80, "macro_f1": 0.80}, True),
    ({"accuracy": 0.79999, "macro_f1": 0.90}, False),
    ({"accuracy": 0.90, "macro_f1": 0.79999}, False),
    ({"accuracy": float("nan"), "macro_f1": 0.90}, False),
    ({"accuracy": 0.90}, False),
])
def test_gate_requires_both_valid_metrics(metrics, expected):
    assert registration_eligible(metrics) is expected


def test_saved_pipeline_and_evaluation_do_not_fit_holdout_text(training_csv, tmp_path):
    csv_path, rows = training_csv
    model_path = tmp_path / "model.joblib"
    model = train(csv_path, model_path)
    texts = [row["review_text"] for row in rows]
    assert joblib.load(model_path).predict(texts).tolist() == model.predict(texts).tolist()
    holdout = tmp_path / "holdout.csv"
    write_reviews(holdout, [dict(row, review_text=row["review_text"] + " unseenholdoutword") for row in rows])
    before = model_path.read_bytes()
    report = evaluate(model_path, holdout, tmp_path / "test.json", split="test")
    assert report["registration_eligible"] is None  # Test results cannot authorize registration.
    assert model_path.read_bytes() == before
    assert "unseenholdoutword" not in joblib.load(model_path).named_steps["tfidf"].vocabulary_
    assert json.loads((tmp_path / "test.json").read_text()) == report


def test_poor_baseline_blocks_registration_command(training_csv, tmp_path):
    csv_path, _ = training_csv
    model_path = tmp_path / "baseline.joblib"
    train(csv_path, model_path, baseline=True)
    output_path = tmp_path / "baseline.json"
    result = subprocess.run([
        sys.executable, "-m", "review_analysis.evaluate", "--model", str(model_path),
        "--data", str(csv_path), "--output", str(output_path), "--require-eligible",
    ], env=dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src")),
        capture_output=True, text=True, check=False)
    assert result.returncode == 1
    assert "Registration blocked" in result.stderr
    report = json.loads(output_path.read_text())
    assert report["metrics"]["accuracy"] == pytest.approx(1 / 3)
    assert report["metrics"]["macro_f1"] == pytest.approx(1 / 6)
    assert report["registration_eligible"] is False
