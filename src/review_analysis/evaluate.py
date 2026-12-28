"""Evaluate a saved pipeline; only validation metrics determine eligibility."""

import argparse
import json
import math

import joblib
import sklearn
from sklearn.metrics import accuracy_score, f1_score

from review_analysis.data import LABELS
from review_analysis.dataset import file_hash, write_json
from review_analysis.train import load_dataset


THRESHOLDS = {"accuracy": 0.80, "macro_f1": 0.80}


def registration_eligible(metrics):
    """Both unrounded metrics must meet the threshold; invalid values fail closed."""
    return all(
        isinstance(metrics.get(name), (int, float))
        and not isinstance(metrics[name], bool)
        and math.isfinite(metrics[name])
        and minimum <= metrics[name] <= 1.0
        for name, minimum in THRESHOLDS.items()
    )


def evaluate(model_path, data_path, output_path, split="validation"):
    if split not in ("validation", "test"):
        raise ValueError("Split must be validation or test")
    # Load only locally produced/trusted Joblib files: loading can execute code.
    model = joblib.load(model_path)
    texts, labels = load_dataset(data_path)
    predictions = model.predict(texts)
    metrics = {
        "accuracy": float(accuracy_score(labels, predictions)),
        "macro_f1": float(f1_score(labels, predictions, labels=list(LABELS),
                                   average="macro", zero_division=0)),
    }
    report = {
        "split": split, "rows": len(texts), "metrics": metrics,
        "registration_eligible": registration_eligible(metrics) if split == "validation" else None,
        "thresholds": THRESHOLDS, "gate_dataset": "validation",
        "model_sha256": file_hash(model_path), "data_sha256": file_hash(data_path),
        "sklearn_version": sklearn.__version__,
    }
    write_json(output_path, report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="artifacts/model.joblib")
    parser.add_argument("--data", default="data/processed/validation.csv")
    parser.add_argument("--output", default="artifacts/validation.json")
    parser.add_argument("--split", choices=("validation", "test"), default="validation")
    parser.add_argument("--require-eligible", action="store_true",
                        help="Exit 1 when validation fails, blocking a subsequent registration step")
    args = parser.parse_args()
    if args.require_eligible and args.split != "validation":
        parser.error("Registration eligibility must use validation, not test results")
    report = evaluate(args.model, args.data, args.output, args.split)
    print(json.dumps(report, indent=2, sort_keys=True))
    if args.require_eligible and not report["registration_eligible"]:
        parser.exit(1, "Registration blocked: both validation metrics must be at least 0.80.\n")


if __name__ == "__main__":
    main()
