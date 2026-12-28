import pytest
from pydantic import ValidationError

from review_analysis.schemas import ReviewInsights


def test_valid_response():
    result = ReviewInsights.model_validate({
        "summary": "Poor battery performance.",
        "recommendations": ["Improve battery quality."]
    })

    assert result.summary == "Poor battery performance."


@pytest.mark.parametrize("data", [
    {"recommendations": ["Improve quality."]},
    {"summary": "Valid summary"},
    {"summary": "", "recommendations": ["Improve quality."]},
    {"summary": "   ", "recommendations": ["Improve quality."]},
    {"summary": 123, "recommendations": ["Improve quality."]},
    {"summary": "Valid", "recommendations": []},
    {"summary": "Valid", "recommendations": "Improve quality"},
    {"summary": "Valid", "recommendations": [123]},
    {"summary": "Valid", "recommendations": [""]},
    {"summary": "Valid", "recommendations": ["A", "B", "C", "D"]},
    {"summary": "x" * 501, "recommendations": ["Improve quality."]},
    {"summary": "Valid", "recommendations": ["x" * 251]},
    {"summary": "Valid", "recommendations": ["A"], "extra": "Unexpected"}
])
def test_invalid_response(data):
    with pytest.raises(ValidationError):
        ReviewInsights.model_validate(data)
