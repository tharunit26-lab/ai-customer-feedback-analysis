"""Generate and prepare the synthetic review corpus from the command line."""

import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import random

from review_analysis.data import (
    CATEGORIES, LABELS, preprocess, read_reviews, split_reviews, statistics, write_reviews,
)


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def generate_reviews(scenarios_path, seed=42):
    """Render two lengths per authored statement, preserving their family IDs.

    Every scenario contains separately authored positive, negative and factual
    neutral statements. Context is sentiment-independent; there are no labels,
    ratings, IDs or category metadata embedded as classification shortcuts.
    """
    with Path(scenarios_path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle, delimiter="|")
        expected = ["product_category", "scenario_id", "context", *LABELS]
        if reader.fieldnames != expected:
            raise ValueError(f"Scenario columns must be {expected}")
        scenarios = list(reader)
    if any(set(row) != set(expected) or any(not value or not value.strip() for value in row.values())
           for row in scenarios):
        raise ValueError("Every scenario must contain all required text fields")
    if Counter(row["product_category"] for row in scenarios) != Counter({c: 20 for c in CATEGORIES}):
        raise ValueError("Expected 20 scenarios in each of the five categories")
    if len({row["scenario_id"] for row in scenarios}) != 100:
        raise ValueError("Expected 100 unique scenario IDs")
    rng = random.Random(seed)
    drafts = []
    for scenario in sorted(scenarios, key=lambda row: row["scenario_id"]):
        # The context order is the same across all sentiments within a scenario.
        context_first = rng.choice((True, False))
        for sentiment in LABELS:
            statement, context = scenario[sentiment], scenario["context"]
            expanded = f"{context} {statement}" if context_first else f"{statement} {context}"
            for text in (statement, expanded):
                drafts.append((scenario["scenario_id"], {
                    "product_category": scenario["product_category"],
                    "review_text": text, "sentiment": sentiment,
                }))
    rng.shuffle(drafts)
    rows, families = [], {}
    for number, (family, fields) in enumerate(drafts, start=1):
        identifier = f"R{number:04d}"
        rows.append({"review_id": identifier, **fields})
        families[identifier] = family
    cleaned, report = preprocess(rows)
    if cleaned != rows or len(cleaned) != 600:
        raise ValueError(f"Authored corpus failed validation: {report}")
    return rows, families


def generate(scenarios, output, manifest, seed=42):
    rows, families = generate_reviews(scenarios, seed)
    write_reviews(output, rows)
    write_json(manifest, {
        "generator_version": 1, "seed": seed,
        "scenario_sha256": file_hash(scenarios), "csv_sha256": file_hash(output),
        "families": families,
    })
    return statistics(rows)


def prepare(input_path, manifest_path, output_dir, seed=42):
    """Verify provenance, clean rows, split groups, then write local artifacts."""
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    if manifest.get("csv_sha256") != file_hash(input_path):
        raise ValueError("Raw CSV differs from its family manifest; regenerate them together")
    rows, cleaning = preprocess(read_reviews(input_path))
    splits, leakage = split_reviews(rows, manifest["families"], seed)
    output_dir = Path(output_dir)
    write_reviews(output_dir / "cleaned_reviews.csv", rows)
    for name, split in splits.items():
        write_reviews(output_dir / f"{name}.csv", split)
    report = {
        "seed": seed, "source_sha256": file_hash(input_path),
        "preprocessing": cleaning, "dataset": statistics(rows),
        "splits": {name: statistics(split) for name, split in splits.items()},
        "leakage": leakage,
        "output_sha256": {name: file_hash(output_dir / f"{name}.csv") for name in splits},
        "similarity_rules": {"token_jaccard": 0.75, "token_containment": 0.90,
                             "containment_min_tokens": 6, "character_ratio": 0.90},
    }
    write_json(output_dir / "dataset_report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    generator = commands.add_parser("generate", help="Render the authored synthetic scenarios")
    generator.add_argument("--scenarios", type=Path, default=Path("configs/review_scenarios.psv"))
    generator.add_argument("--output", type=Path, default=Path("data/raw/reviews.csv"))
    generator.add_argument("--manifest", type=Path, default=Path("data/raw/review_families.json"))
    generator.add_argument("--seed", type=int, default=42)
    preparation = commands.add_parser("prepare", help="Preprocess and split without fitting a model")
    preparation.add_argument("--input", type=Path, default=Path("data/raw/reviews.csv"))
    preparation.add_argument("--manifest", type=Path, default=Path("data/raw/review_families.json"))
    preparation.add_argument("--output-dir", type=Path, default=Path("data/processed"))
    preparation.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    try:
        if args.command == "generate":
            result = generate(args.scenarios, args.output, args.manifest, args.seed)
        else:
            result = prepare(args.input, args.manifest, args.output_dir, args.seed)
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"Dataset error: {error}\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
