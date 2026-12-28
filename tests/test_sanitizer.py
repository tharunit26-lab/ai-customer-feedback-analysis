import pytest

from review_analysis.sanitizer import sanitize_review


@pytest.mark.parametrize("original, expected", [
    ("Email customer@example.com", "Email [EMAIL]"),
    ("Call 0771234567", "Call [PHONE]"),
    ("Call +94771234567", "Call [PHONE]"),
    ("Card 4111 1111 1111 1111", "Card [CARD_OR_NUMBER]"),
    ("NIC 123456789V", "NIC [ID]"),
    ("NIC 200012345678", "NIC [ID]"),
    ("The battery is faulty.", "The battery is faulty.")
])
def test_sanitization(original, expected):
    assert sanitize_review(original) == expected


def test_empty_review():
    with pytest.raises(ValueError):
        sanitize_review("")
