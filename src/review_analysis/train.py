"""Train a text pipeline using only the training CSV."""

import argparse
from pathlib import Path

import joblib
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from review_analysis.data import LABELS, preprocess, read_reviews


def load_dataset(path):
    rows = read_reviews(path)
    cleaned, _ = preprocess(rows)
    if not rows or cleaned != rows:
        raise ValueError("Expected a nonempty, already preprocessed dataset")
    if {row["sentiment"] for row in rows} != set(LABELS):
        raise ValueError("Dataset must contain all three sentiment classes")
    return [row["review_text"] for row in rows], [row["sentiment"] for row in rows]


def build_pipeline(baseline=False):
    classifier = (DummyClassifier(strategy="most_frequent") if baseline else
                  LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000, random_state=42))
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2))),
        ("classifier", classifier),
    ])


def train(train_path, model_path, baseline=False):
    texts, labels = load_dataset(train_path)
    model = build_pipeline(baseline)
    model.fit(texts, labels)
    model_path = Path(model_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", default="data/processed/train.csv")
    parser.add_argument("--model", help="Output Joblib path")
    parser.add_argument("--baseline", action="store_true", help="Train a constant-class failure baseline")
    args = parser.parse_args()
    model_path = args.model or ("artifacts/baseline.joblib" if args.baseline else "artifacts/model.joblib")
    train(args.train, model_path, args.baseline)
    print(f"Saved trained pipeline to {model_path}")


if __name__ == "__main__":
    main()
