# Synthetic dataset: generation and splitting

## Purpose and provenance

This is a locally authored English retail-review corpus for the Applied AI
Deployment prototype. No customer data, external reviews, real identities or
foundation model API calls were used. The scenario text and code were prepared
with Codex assistance and are available for the student's inspection.

The source is [review_scenarios.psv](../configs/review_scenarios.psv), a
pipe-separated table of 100 product-use scenarios. There are 20 scenarios in each
of five categories, covering ten product types per category and two aspects per
product type. Each scenario has three separately authored statements and one
sentiment-independent context sentence. The generator renders each statement
alone and with its context, sometimes putting the context first. This produces
600 distinct reviews from 300 authored sentiment statements, not 600 independent
customer observations. The 100 scenario families are the units of splitting.

The vocabulary includes concrete observations about comfort, construction,
reliability, usability and product features. Reviews vary from 8 to 27 words,
with one or two sentences. No generic rating prefixes or sentiment labels are
inserted into the text. The context sentence is shared across sentiments so it
cannot itself identify the class. Related short/expanded versions deliberately
share a statement; grouping prevents this controlled repetition from inflating
holdout performance through direct overlap.

## Schema and label policy

The [raw CSV](../data/raw/reviews.csv) contains exactly these ordered columns:

| Column | Meaning |
| --- | --- |
| `review_id` | Unique opaque identifier, assigned after shuffling without encoding the label |
| `product_category` | electronics, clothing, furniture, household appliances, sports accessories |
| `review_text` | Synthetic English product review |
| `sentiment` | Positive, Negative or Neutral |

- **Positive:** expresses satisfaction or a beneficial product experience.
- **Negative:** describes dissatisfaction, a defect or an adverse product experience.
- **Neutral:** factual features or usage details without an expressed positive or
  negative evaluation. A feature being present is not by itself praise.

The label is assigned to the authored statement; adding the factual usage context
does not change it. For example, a kettle boiling quickly and switching off
reliably is Positive, switching off before boiling is Negative, and its capacity
and water gauge are Neutral. Automated tests check data structure and consistency,
not human semantic judgement. The student should inspect the source statements
before assessment; there has been no independent human annotation study.

## Preprocessing policy

`preprocess` in [data.py](../src/review_analysis/data.py) performs the following:

1. Reject malformed schemas and non-string field values with a clear error.
2. Drop rows with any missing/blank required field, including missing IDs and labels.
   Do not invent review text or infer missing labels.
3. Apply Unicode NFKC normalisation, trim text and collapse whitespace. Keep case,
   punctuation and negation in the review text for future modelling.
4. Canonicalise known sentiment labels and category names; drop unknown values.
5. Remove exact or case/punctuation/whitespace-equivalent review duplicates.
   Reject conflicting labels on duplicate text and conflicting records sharing an ID.
6. Report input/output counts and every reason for removal. Preserve near duplicates
   for grouping instead of silently discarding them.

The generated corpus is already clean: all 600 rows survive unchanged. Tests inject
missing values, invalid labels, repeated records and other defects to verify these
paths. On an edited dataset, cleaning may change balance or make the requested
split impossible; the splitter then stops rather than concealing the change.

## Splitting and leakage prevention

The [family manifest](../data/raw/review_families.json) maps review IDs to scenario
IDs and records the generation seed and source/CSV SHA-256 hashes. The preparation
command checks that the CSV matches the manifest before writing outputs. Regenerate
both together if the source scenarios change. This hash detects accidental changes;
it is not a signature or an authenticity guarantee.

Before splitting, connected groups combine:

- All six reviews from the same scenario, including different sentiment versions.
- Any detected similar reviews, even when their authored family IDs differ.

Similarity is evaluated on case-folded word tokens with punctuation removed. A
pair is considered near-identical when token-set Jaccard similarity is at least
0.75, or containment of the shorter token set is at least 0.90 with at least six
distinct tokens. Small spelling changes can also match a character sequence ratio
of at least 0.90; that comparison requires token containment >= 0.50 and normalised
text length ratio >= 0.75. Connected components capture transitive relationships.
This is a conservative lexical rule, not a semantic paraphrase detector. The
authored-family rule supplies additional protection for related scenario text.

Groups are stratified by their category/label count profile and shuffled with a
local `random.Random(42)` instance. For this corpus, each category has 20 families:
14 go to training, three to validation and three to testing. Within each partition,
rows are shuffled again. The same seed and inputs produce byte-identical CSVs;
input row order does not affect split membership. No global random state is changed.

| Split | Families | Reviews | Positive | Negative | Neutral | Each category |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Training (70%) | 70 | 420 | 140 | 140 | 140 | 84 |
| Validation (15%) | 15 | 90 | 30 | 30 | 30 | 18 |
| Testing (15%) | 15 | 90 | 30 | 30 | 30 | 18 |
| Total | 100 | 600 | 200 | 200 | 200 | 120 |

The simple exact splitter requires group-profile strata to have counts divisible
by 20. It intentionally fails on incompatible input rather than breaking related
groups or approximating ratios. A different dataset may need a more general group
allocation algorithm. This implementation uses only the Python standard library;
Scikit-learn is not required until the modelling phase.

## Outputs and reproduction

From the repository root after installing requirements:

```sh
PYTHONPATH=src .venv/bin/python -m review_analysis.dataset generate --seed 42
PYTHONPATH=src .venv/bin/python -m review_analysis.dataset prepare --seed 42
.venv/bin/python -m pytest -q
.venv/bin/python -m pip check
```

Generation writes `data/raw/reviews.csv` and `data/raw/review_families.json`, both
intended for version control. Preparation writes `cleaned_reviews.csv`,
`train.csv`, `validation.csv`, `test.csv` and `dataset_report.json` under the ignored
`data/processed/` directory. Generated outputs can be recreated with the commands
above. These commands overwrite their output files; edit the source scenario bank,
not the generated CSV. Use `--help` for custom input/output paths.

The report records preprocessing counts, distributions, lengths, source/output
hashes and similarity checks. The committed
[Phase 2 report snapshot](evidence/phase2-dataset-report.json) records the observed
run. It found 300 within-split near-duplicate pairs and zero across splits.

## Limits and Phase 3 handoff

This controlled corpus lacks the ambiguity, spelling errors, sarcasm, mixed
sentiment and distribution shifts found in customer reviews. Category balance and
scenario isolation help the deployment exercise, but future model scores will not
demonstrate production performance. Other aspects of the same product type may
appear in different splits; this is a scenario holdout, not an unseen-product study.

In Phase 3, use **only review_text as the input feature**, with sentiment as the
target. Exclude IDs, categories and family metadata from features. Fit TF-IDF only
on the training split, tune using validation and reserve testing for the final
evaluation. Do not move reviews between partitions or change the corpus after
looking at test performance. No vectorizer or ML model has been fitted in Phase 2.
