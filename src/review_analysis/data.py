"""Small, standard-library data utilities. No model fitting or AWS calls."""

from collections import Counter, defaultdict
import csv
from difflib import SequenceMatcher
import random
import re
import unicodedata
from pathlib import Path


COLUMNS = ("review_id", "product_category", "review_text", "sentiment")
LABELS = ("Positive", "Negative", "Neutral")
CATEGORIES = (
    "electronics", "clothing", "furniture", "household appliances",
    "sports accessories",
)
SPLIT_PARTS = {"train": 14, "validation": 3, "test": 3}  # Twentieths.


def clean_text(value: str) -> str:
    """Standardise Unicode and whitespace without removing negation/punctuation."""
    return " ".join(unicodedata.normalize("NFKC", value).split())


def text_key(text: str) -> str:
    """Case/punctuation-insensitive key used only for duplicate checks."""
    return " ".join(re.findall(r"[^\W_]+", clean_text(text).casefold()))


def read_reviews(path: str | Path) -> list[dict[str, str]]:
    with Path(path).open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != list(COLUMNS):
            raise ValueError(f"CSV columns must be exactly {list(COLUMNS)}")
        rows = list(reader)
    if any(set(row) != set(COLUMNS) for row in rows):
        raise ValueError("CSV row has extra columns")
    return rows


def write_reviews(path: str | Path, rows: list[dict[str, str]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def preprocess(rows: list[dict[str, str]]) -> tuple[list[dict[str, str]], dict]:
    """Drop incomplete/invalid rows and exact duplicates, reporting every removal.

    Conflicting IDs or labels are errors: picking a winner would hide a data
    problem. Near duplicates are retained and grouped at splitting time.
    """
    report = dict.fromkeys(
        ("input_rows", "output_rows", "missing_values", "invalid_sentiment",
         "invalid_category", "duplicate_reviews", "normalised_rows"), 0
    )
    report["input_rows"] = len(rows)
    result, seen_ids, seen_text = [], {}, {}
    label_lookup = {label.casefold(): label for label in LABELS}
    for row in rows:
        if set(row) != set(COLUMNS):
            raise ValueError(f"Each row must have exactly these fields: {COLUMNS}")
        if any(value is not None and not isinstance(value, str) for value in row.values()):
            raise ValueError("CSV field values must be strings or missing (None)")
        if any(value is None or not clean_text(value) for value in row.values()):
            report["missing_values"] += 1
            continue
        cleaned = {key: clean_text(value) for key, value in row.items()}
        label = label_lookup.get(cleaned["sentiment"].casefold())
        if label is None:
            report["invalid_sentiment"] += 1
            continue
        cleaned["sentiment"] = label
        cleaned["product_category"] = cleaned["product_category"].casefold()
        if cleaned["product_category"] not in CATEGORIES:
            report["invalid_category"] += 1
            continue
        key = text_key(cleaned["review_text"])
        if not key:
            report["missing_values"] += 1
            continue
        identifier = cleaned["review_id"]
        if identifier in seen_ids and seen_ids[identifier] != cleaned:
            raise ValueError(f"Conflicting records for review_id {identifier}")
        seen_ids[identifier] = cleaned
        if key in seen_text:
            if seen_text[key] != label:
                raise ValueError(f"Conflicting sentiment labels for review {identifier}")
            report["duplicate_reviews"] += 1
            continue
        seen_text[key] = label
        report["normalised_rows"] += cleaned != row
        result.append(cleaned)
    report["output_rows"] = len(result)
    return result, report


def _similar_keys(left: str, right: str, a: set, b: set) -> bool:
    """Conservative lexical similarity, including a longer review quoting a short one."""
    if left == right:
        return True
    overlap = len(a & b)
    if not a or not b:
        return False
    jaccard = overlap / len(a | b)
    containment = overlap / min(len(a), len(b))
    if jaccard >= 0.75 or (min(len(a), len(b)) >= 6 and containment >= 0.90):
        return True
    # Character comparison catches small spelling edits; avoid expensive comparisons
    # for pairs that have little vocabulary or length in common.
    if containment >= 0.50 and min(len(left), len(right)) / max(len(left), len(right)) >= 0.75:
        return SequenceMatcher(None, left, right, autojunk=False).ratio() >= 0.90
    return False


def near_duplicate_pairs(rows: list[dict[str, str]]) -> list[tuple[int, int]]:
    keys = [text_key(row["review_text"]) for row in rows]
    tokens = [set(key.split()) for key in keys]
    return [
        (i, j) for i in range(len(rows)) for j in range(i + 1, len(rows))
        if _similar_keys(keys[i], keys[j], tokens[i], tokens[j])
    ]


def group_reviews(rows: list[dict[str, str]], families: dict[str, str] | None = None):
    """Join authored families and similar pairs into indivisible connected groups."""
    parents = list(range(len(rows)))

    def find(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    def union(left, right):
        parents[find(right)] = find(left)

    if families is not None:
        first_member = {}
        for index, row in enumerate(rows):
            identifier = row["review_id"]
            if identifier not in families or not families[identifier]:
                raise ValueError(f"Missing scenario family for {identifier}")
            family = families[identifier]
            if family in first_member:
                union(first_member[family], index)
            else:
                first_member[family] = index
    pairs = near_duplicate_pairs(rows)
    for left, right in pairs:
        union(left, right)
    groups = defaultdict(list)
    for index, row in enumerate(rows):
        groups[find(index)].append(row)
    return list(groups.values()), pairs


def split_reviews(rows, families=None, seed=42):
    """Split whole groups, stratified by category and group sentiment counts.

    The authored corpus has 20 equal-sized families per category. Assigning
    14/3/3 families yields exact 70/15/15 ratios and identical label proportions.
    Reject inputs that cannot meet those exact quotas using this simple method;
    never break a group or silently approximate the requested ratios.
    """
    if not rows:
        raise ValueError("Cannot split an empty dataset")
    cleaned, report = preprocess(rows)
    if cleaned != rows or report["output_rows"] != len(rows):
        raise ValueError("Preprocess and validate rows before splitting")
    if len({row["review_id"] for row in rows}) != len(rows):
        raise ValueError("Review IDs must be unique")
    groups, pairs = group_reviews(rows, families)
    strata = defaultdict(list)
    for group in groups:
        profile = Counter((row["product_category"], row["sentiment"]) for row in group)
        strata[tuple(sorted(profile.items()))].append(group)
    rng = random.Random(seed)
    splits = {name: [] for name in SPLIT_PARTS}
    for profile in sorted(strata):
        bucket = sorted(strata[profile], key=lambda group: min(row["review_id"] for row in group))
        if any(len(bucket) * part % 20 for part in SPLIT_PARTS.values()):
            raise ValueError(
                "Exact 70/15/15 group stratification is not feasible with this "
                f"dataset: a group-profile stratum has {len(bucket)} groups. "
                "Review the data/group sizes; do not split related reviews apart."
            )
        rng.shuffle(bucket)
        start = 0
        for name, part in SPLIT_PARTS.items():
            count = len(bucket) * part // 20
            for group in bucket[start:start + count]:
                splits[name].extend(sorted(group, key=lambda row: row["review_id"]))
            start += count
    for split in splits.values():
        rng.shuffle(split)
    membership = {row["review_id"]: name for name, split in splits.items() for row in split}
    cross_pairs = [
        (i, j) for i, j in pairs
        if membership[rows[i]["review_id"]] != membership[rows[j]["review_id"]]
    ]
    if cross_pairs:
        raise ValueError("Near-duplicate leakage detected")
    return splits, {"groups": len(groups), "near_duplicate_pairs": len(pairs),
                    "cross_split_near_duplicate_pairs": len(cross_pairs)}


def statistics(rows):
    lengths = [len(row["review_text"].split()) for row in rows]
    return {
        "rows": len(rows),
        "sentiment": dict(sorted(Counter(row["sentiment"] for row in rows).items())),
        "category": dict(sorted(Counter(row["product_category"] for row in rows).items())),
        "word_count": {"min": min(lengths), "max": max(lengths),
                       "mean": round(sum(lengths) / len(lengths), 2)} if lengths else {},
    }
