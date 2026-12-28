import re

PATTERNS = [
    (
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b",
        "[EMAIL]"
    ),
    (
        r"(?<!\w)(?:\d[ -]?){12,18}\d(?!\w)",
        "[CARD_OR_NUMBER]"
    ),
    (
        r"(?<!\w)(?:\+94|0094|0)[ -]?7\d(?:[ -]?\d){7}(?!\w)",
        "[PHONE]"
    ),
    (
        r"(?<!\w)\+\d(?:[ -]?\d){7,14}(?!\w)",
        "[PHONE]"
    ),
    (
        r"\b\d{9}[VvXx]\b",
        "[ID]"
    ),
    (
        r"\b\d{12}\b",
        "[ID]"
    )
]


def sanitize_review(review):
    if not isinstance(review, str) or not review.strip():
        raise ValueError("Review must not be empty")

    for pattern, replacement in PATTERNS:
        review = re.sub(pattern, replacement, review)

    return review
