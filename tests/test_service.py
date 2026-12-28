from unittest.mock import Mock, patch

import pytest
from botocore.exceptions import EndpointConnectionError

from review_analysis.service import analyze_review


def run_analysis():
    return analyze_review(
        "The battery is faulty.",
        Mock(),
        Mock(),
        "test-endpoint",
        {
            "guardrailIdentifier": "test-guardrail",
            "guardrailVersion": "1"
        }
    )


@patch("review_analysis.service.generate_insights")
@patch("review_analysis.service.predict_sentiment")
def test_success(predict, generate):
    predict.return_value = "Negative"
    generate.return_value = {
        "summary": "Battery failure.",
        "recommendations": ["Improve battery quality."]
    }

    result = run_analysis()

    assert result["status"] == "success"
    assert result["sentiment"] == "Negative"
    assert result["insights"] is not None


@patch("review_analysis.service.generate_insights")
@patch("review_analysis.service.predict_sentiment")
def test_sagemaker_unavailable(predict, generate):
    predict.side_effect = EndpointConnectionError(
        endpoint_url="https://example.com"
    )

    result = run_analysis()

    assert result["status"] == "error"
    assert result["sentiment"] is None
    assert result["insights"] is None
    generate.assert_not_called()


@pytest.mark.parametrize("failure", [
    EndpointConnectionError(endpoint_url="https://example.com"),
    ValueError("Guardrail blocked response"),
    ValueError("Invalid generated JSON")
])
@patch("review_analysis.service.generate_insights")
@patch("review_analysis.service.predict_sentiment")
def test_bedrock_failure(predict, generate, failure):
    predict.return_value = "Negative"
    generate.side_effect = failure

    result = run_analysis()

    assert result["status"] == "partial"
    assert result["sentiment"] == "Negative"
    assert result["insights"] is None
    assert str(failure) not in result["message"]
