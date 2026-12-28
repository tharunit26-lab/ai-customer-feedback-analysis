"""Behavioral checks for data quality, grouped splitting and reproducibility."""

from collections import Counter
import csv
import json
from pathlib import Path
import subprocess
import sys

import pytest

from review_analysis.data import (
    CATEGORIES, COLUMNS, LABELS, group_reviews, near_duplicate_pairs, preprocess,
    read_reviews, split_reviews, text_key, write_reviews,
)
from review_analysis.dataset import generate, generate_reviews, prepare


ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "configs/review_scenarios.psv"


@pytest.fixture(scope="session")
def corpus():
    return generate_reviews(SCENARIOS, seed=42)


@pytest.fixture(scope="session")
def prepared(corpus):
    rows, families = corpus
    return split_reviews(rows, families, seed=42)


def record(text="The lamp lights my reading corner evenly without flickering.", **changes):
    row = {"review_id": "sample-1", "product_category": "electronics",
           "review_text": text, "sentiment": "Positive"}
    return row | changes


def test_generated_schema_and_unique_identifiers(corpus):
    rows, families = corpus
    assert len(rows) == 600
    assert all(tuple(row) == COLUMNS for row in rows)
    assert all(isinstance(value, str) and value.strip() for row in rows for value in row.values())
    assert len({row["review_id"] for row in rows}) == 600
    assert set(families) == {row["review_id"] for row in rows}
    assert len({text_key(row["review_text"]) for row in rows}) == 600


def test_balanced_sentiment_and_category_distribution(corpus):
    rows, families = corpus
    assert Counter(row["sentiment"] for row in rows) == {label: 200 for label in LABELS}
    assert Counter(row["product_category"] for row in rows) == {category: 120 for category in CATEGORIES}
    for category in CATEGORIES:
        assert Counter(row["sentiment"] for row in rows if row["product_category"] == category) == {
            label: 40 for label in LABELS
        }
    assert Counter(Counter(families.values()).values()) == {6: 100}


@pytest.mark.parametrize("header", [
    "review_id,review_text,sentiment",  # Missing category.
    "review_id,product_category,review_text,sentiment,rating",  # Extra field.
    "review_id,product_category,review_text,review_text",  # Duplicate header.
])
def test_reject_bad_csv_schema(tmp_path, header):
    path = tmp_path / "bad.csv"
    path.write_text(header + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="columns"):
        read_reviews(path)


def test_reject_extra_csv_cell(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text(",".join(COLUMNS) + "\n1,electronics,Useful,Positive,unexpected\n", encoding="utf-8")
    with pytest.raises(ValueError, match="extra columns"):
        read_reviews(path)


def test_csv_round_trip_preserves_quotes_commas_and_newlines(tmp_path):
    rows = [record('The label says "wash cold",\nbut the print is tiny.')]
    path = tmp_path / "quoted.csv"
    write_reviews(path, rows)
    assert read_reviews(path) == rows


@pytest.mark.parametrize("field", COLUMNS)
@pytest.mark.parametrize("value", [None, "", " \t\n"])
def test_missing_values_are_removed_and_reported(field, value):
    clean, report = preprocess([record(**{field: value}), record(review_id="valid")])
    assert [row["review_id"] for row in clean] == ["valid"]
    assert report["missing_values"] == 1
    assert report["input_rows"] == 2 and report["output_rows"] == 1


def test_whitespace_unicode_and_label_normalisation_preserves_negation():
    original = record("  This\tshirt is\nnot comfortable.  ", sentiment=" negative ",
                      product_category=" Clothing ")
    clean, report = preprocess([original])
    assert clean[0]["review_text"] == "This shirt is not comfortable."
    assert clean[0]["sentiment"] == "Negative"
    assert clean[0]["product_category"] == "clothing"
    assert report["normalised_rows"] == 1
    assert original["review_text"].startswith("  ")  # Caller data is not mutated.
    unicode_row = record("The lamp\u00a0is steady.", review_id="unicode")
    assert preprocess([unicode_row])[0][0]["review_text"] == "The lamp is steady."


def test_invalid_labels_and_categories_are_removed_with_audit_counts():
    rows = [record(sentiment="Mixed"), record(product_category="unknown"),
            record("!!!"), record(review_id="valid")]
    clean, report = preprocess(rows)
    assert len(clean) == 1
    assert report["invalid_sentiment"] == 1
    assert report["invalid_category"] == 1
    assert report["missing_values"] == 1


def test_reject_wrong_row_schema_or_field_types():
    with pytest.raises(ValueError, match="fields"):
        preprocess([{"review_text": "Only text"}])
    with pytest.raises(ValueError, match="strings"):
        preprocess([record(review_id=123)])


def test_exact_and_normalised_duplicate_reviews_are_removed():
    first = record()
    variant = record("THE LAMP lights my reading corner evenly without flickering!", review_id="second")
    clean, report = preprocess([first, dict(first), variant])
    assert clean == [first]
    assert report["duplicate_reviews"] == 2


def test_duplicate_text_with_conflicting_labels_is_an_error():
    with pytest.raises(ValueError, match="Conflicting sentiment"):
        preprocess([record(), record(review_id="second", sentiment="Negative")])


def test_reused_identifier_with_different_content_is_an_error():
    with pytest.raises(ValueError, match="Conflicting records"):
        preprocess([record(), record("The kettle leaks when I pour.", sentiment="Negative")])


def test_cleaning_is_idempotent_and_does_not_remove_valid_rows(corpus):
    rows, _ = corpus
    clean, report = preprocess(rows)
    assert clean == rows
    assert preprocess(clean)[0] == clean
    assert report == {"input_rows": 600, "output_rows": 600, "missing_values": 0,
                      "invalid_sentiment": 0, "invalid_category": 0,
                      "duplicate_reviews": 0, "normalised_rows": 0}


@pytest.mark.parametrize("variant", [
    "THE LAMP lights my reading corner evenly without flickering!",
    "The lamp lights my reading corner evenly without flickering. I read here every evening.",
    "The lamp lights my reading corner evenly without flickering badly.",
    "The lamp lights my reading corner evenly without flikering.",
])
def test_similarity_detects_case_punctuation_expansion_and_minor_edits(variant):
    assert near_duplicate_pairs([record(), record(variant, review_id="second")]) == [(0, 1)]


def test_different_reviews_are_not_flagged_as_near_duplicates():
    assert near_duplicate_pairs([
        record(), record("The socks have striped cuffs and reinforced heels.", review_id="second")
    ]) == []


def test_family_and_similarity_connections_are_transitive():
    rows = [record("My headphones reproduce voices clearly on crowded trains.", review_id="A"),
            record(review_id="B"),
            record("The lamp lights my reading corner evenly without flickering. I read nightly.", review_id="C")]
    groups, pairs = group_reviews(rows, {"A": "family-1", "B": "family-1", "C": "family-2"})
    assert pairs == [(1, 2)]
    assert len(groups) == 1
    assert {row["review_id"] for row in groups[0]} == {"A", "B", "C"}


def test_grouping_requires_complete_family_metadata(corpus):
    rows, families = corpus
    with pytest.raises(ValueError, match="Missing scenario family"):
        group_reviews(rows, {key: value for key, value in families.items() if key != rows[0]["review_id"]})


def test_split_sizes_stratification_and_complete_coverage(corpus, prepared):
    rows, _ = corpus
    splits, _ = prepared
    assert {name: len(split) for name, split in splits.items()} == {"train": 420, "validation": 90, "test": 90}
    for name, count in (("train", 140), ("validation", 30), ("test", 30)):
        assert Counter(row["sentiment"] for row in splits[name]) == {label: count for label in LABELS}
        for category in CATEGORIES:
            assert Counter(row["sentiment"] for row in splits[name] if row["product_category"] == category) == {
                label: count // 5 for label in LABELS
            }
    all_ids = [row["review_id"] for split in splits.values() for row in split]
    assert len(all_ids) == len(set(all_ids)) == 600
    assert set(all_ids) == {row["review_id"] for row in rows}


def test_no_identical_near_identical_or_family_leakage(corpus, prepared):
    rows, families = corpus
    splits, report = prepared
    owner = {row["review_id"]: name for name, split in splits.items() for row in split}
    family_splits = {}
    for row in rows:
        family_splits.setdefault(families[row["review_id"]], set()).add(owner[row["review_id"]])
    assert all(len(names) == 1 for names in family_splits.values())
    for i, j in near_duplicate_pairs(rows):
        assert owner[rows[i]["review_id"]] == owner[rows[j]["review_id"]]
    for left, right in (("train", "validation"), ("train", "test"), ("validation", "test")):
        assert {text_key(row["review_text"]) for row in splits[left]}.isdisjoint(
            text_key(row["review_text"]) for row in splits[right]
        )
    assert report["groups"] == 100
    assert report["near_duplicate_pairs"] >= 300
    assert report["cross_split_near_duplicate_pairs"] == 0


def test_splitting_is_repeatable_and_independent_of_input_order(corpus, prepared):
    rows, families = corpus
    assert split_reviews(rows, families, seed=42) == prepared
    assert split_reviews(list(reversed(rows)), families, seed=42) == prepared
    different, _ = split_reviews(rows, families, seed=7)
    assert {row["review_id"] for row in different["train"]} != {
        row["review_id"] for row in prepared[0]["train"]
    }


def test_similarity_groups_pairs_even_without_authored_metadata(corpus):
    rows, _ = corpus
    splits, report = split_reviews(rows, seed=42)
    owner = {row["review_id"]: name for name, split in splits.items() for row in split}
    assert report["groups"] == 300
    for i, j in near_duplicate_pairs(rows):
        assert owner[rows[i]["review_id"]] == owner[rows[j]["review_id"]]


def test_accidental_similarity_between_families_is_not_ignored(corpus):
    rows, families = corpus
    changed = [dict(row) for row in rows]
    source = changed[0]
    target = next(row for row in changed if families[row["review_id"]] != families[source["review_id"]]
                  and row["sentiment"] == source["sentiment"])
    target["review_text"] = source["review_text"] + " I use it at home most evenings."
    groups, _ = group_reviews(changed, families)
    assert len(groups) < 100
    # Merged groups cannot meet the exact quotas here. Refuse the split rather
    # than letting a family identifier override the detected text overlap.
    with pytest.raises(ValueError, match="not feasible"):
        split_reviews(changed, families)


def test_splitting_refuses_to_break_groups_to_force_ratios(corpus):
    rows, families = corpus
    with pytest.raises(ValueError, match="not feasible"):
        split_reviews(rows[:-1], families)
    with pytest.raises(ValueError, match="empty"):
        split_reviews([])
    with pytest.raises(ValueError, match="Preprocess"):
        split_reviews([record(sentiment="invalid")])


def test_generation_is_repeatable_without_changing_global_random_state(corpus):
    import random

    before = random.getstate()
    assert generate_reviews(SCENARIOS, seed=42) == corpus
    assert random.getstate() == before
    assert generate_reviews(SCENARIOS, seed=7) != corpus


def test_reject_incomplete_scenario_bank(tmp_path):
    with SCENARIOS.open(newline="", encoding="utf-8") as handle:
        scenarios = list(csv.DictReader(handle, delimiter="|"))
    path = tmp_path / "incomplete.psv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(scenarios[0]), delimiter="|")
        writer.writeheader()
        writer.writerows(scenarios[:-1])
    with pytest.raises(ValueError, match="20 scenarios"):
        generate_reviews(path)


def test_checked_in_dataset_matches_generator(tmp_path, corpus):
    generated_csv, manifest = tmp_path / "reviews.csv", tmp_path / "families.json"
    generate(SCENARIOS, generated_csv, manifest)
    assert generated_csv.read_bytes() == (ROOT / "data/raw/reviews.csv").read_bytes()
    assert manifest.read_bytes() == (ROOT / "data/raw/review_families.json").read_bytes()
    assert read_reviews(generated_csv) == corpus[0]


def test_preparation_outputs_are_byte_reproducible(tmp_path):
    raw, manifest = tmp_path / "reviews.csv", tmp_path / "families.json"
    generate(SCENARIOS, raw, manifest)
    first = prepare(raw, manifest, tmp_path / "first")
    second = prepare(raw, manifest, tmp_path / "second")
    assert first == second
    for filename in ("train.csv", "validation.csv", "test.csv", "cleaned_reviews.csv", "dataset_report.json"):
        assert (tmp_path / "first" / filename).read_bytes() == (tmp_path / "second" / filename).read_bytes()
    assert json.loads((tmp_path / "first/dataset_report.json").read_text())["seed"] == 42


def test_preparation_rejects_changed_csv_without_writing_splits(tmp_path):
    raw, manifest = tmp_path / "reviews.csv", tmp_path / "families.json"
    generate(SCENARIOS, raw, manifest)
    raw.write_text(raw.read_text() + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="differs from its family manifest"):
        prepare(raw, manifest, tmp_path / "processed")
    assert not (tmp_path / "processed").exists()


def test_cli_generates_and_prepares_data(tmp_path):
    # Use an explicit module path so subprocesses work without package installation.
    import os

    environment = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    raw, manifest = tmp_path / "reviews.csv", tmp_path / "families.json"
    for arguments in (
        ["generate", "--scenarios", str(SCENARIOS), "--output", str(raw), "--manifest", str(manifest)],
        ["prepare", "--input", str(raw), "--manifest", str(manifest), "--output-dir", str(tmp_path / "processed")],
    ):
        result = subprocess.run(
            [sys.executable, "-m", "review_analysis.dataset", *arguments],
            env=environment, capture_output=True, text=True, check=False,
        )
        assert result.returncode == 0, result.stderr
        assert isinstance(json.loads(result.stdout), dict)
    assert len(read_reviews(tmp_path / "processed/train.csv")) == 420
