"""Small SageMaker adapter; reuse the existing data and model functions."""

import argparse
from pathlib import Path
import tarfile

from review_analysis.dataset import prepare
from review_analysis.train import train
from review_analysis.evaluate import evaluate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--step", choices=("preprocess", "train", "evaluate"), default="train")
    parser.add_argument("--processing-dir", default="/opt/ml/processing", help="Override for local checks")
    args = parser.parse_args()
    root = Path(args.processing_dir)
    if args.step == "preprocess":
        prepare(root / "input/reviews.csv", root / "input/review_families.json",
                root / "output", seed=42)
    elif args.step == "train":
        model_path = root / "model/model.joblib"
        train(root / "train/train.csv", model_path)
        with tarfile.open(root / "model/model.tar.gz", "w:gz") as archive:
            archive.add(model_path, arcname="model.joblib")
    else:
        # Extract only the one model file produced by our training step.
        model_path = root / "model/model.joblib"
        with tarfile.open(root / "model/model.tar.gz") as archive:
            member = archive.getmember("model.joblib")
            if not member.isfile():
                raise ValueError("Expected a regular model.joblib file")
            model_path.write_bytes(archive.extractfile(member).read())
        evaluate(model_path, root / "validation/validation.csv",
                 root / "evaluation/validation.json", split="validation")


if __name__ == "__main__":
    main()
