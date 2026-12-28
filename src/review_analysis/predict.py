"""Run local inference using a trusted saved pipeline."""

import argparse
import json

import joblib


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="artifacts/model.joblib")
    parser.add_argument("--review", action="append", required=True)
    args = parser.parse_args()
    if any(not review.strip() for review in args.review):
        parser.error("Reviews must not be blank")
    model = joblib.load(args.model)
    predictions = model.predict(args.review)
    print(json.dumps([
        {"review_text": review, "prediction": str(prediction)}
        for review, prediction in zip(args.review, predictions)
    ], indent=2))


if __name__ == "__main__":
    main()
