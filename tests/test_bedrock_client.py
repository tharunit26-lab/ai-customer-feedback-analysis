import json
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

from review_analysis.bedrock_client import generate_insights


GUARDRAIL = {
    "guardrailIdentifier": "test-guardrail",
    "guardrailVersion": "1"
}


def mock_response(text, stop_reason="end_turn"):
    return {
        "stopReason": stop_reason,
        "output": {
            "message": {
                "content": [{"text": text}]
            }
        }
    }


def test_generate_insights():
    client = Mock()

    expected = {
        "summary": "Poor battery life.",
        "recommendations": ["Improve battery reliability."]
    }

    client.converse.return_value = mock_response(
        json.dumps(expected)
    )

    result = generate_insights(
        client, "The battery failed.", GUARDRAIL
    )

    assert result == expected
    client.converse.assert_called_once()

    request = client.converse.call_args.kwargs
    assert request["guardrailConfig"]["guardrailVersion"] == "1"


def test_invalid_json():
    client = Mock()
    client.converse.return_value = mock_response("Invalid JSON")

    with pytest.raises(json.JSONDecodeError):
        generate_insights(client, "Test review", GUARDRAIL)


def test_invalid_schema():
    client = Mock()
    client.converse.return_value = mock_response('{"summary": 123}')

    with pytest.raises(ValidationError):
        generate_insights(client, "Test review", GUARDRAIL)


@pytest.mark.parametrize("reason", [
    "guardrail_intervened",
    "content_filtered",
    "max_tokens"
])
def test_blocked_response(reason):
    client = Mock()
    client.converse.return_value = mock_response("Blocked", reason)

    with pytest.raises(ValueError):
        generate_insights(client, "Test review", GUARDRAIL)


def test_empty_review():
    client = Mock()

    with pytest.raises(ValueError):
        generate_insights(client, "", GUARDRAIL)

    client.converse.assert_not_called()


@pytest.mark.parametrize("guardrail", [
    None,
    {},
    {
        "guardrailIdentifier": "test-guardrail",
        "guardrailVersion": "DRAFT"
    }
])
def test_invalid_guardrail(guardrail):
    client = Mock()

    with pytest.raises(ValueError):
        generate_insights(client, "Test review", guardrail)

    client.converse.assert_not_called()


def test_pii_removed_before_invocation():
    client = Mock()

    client.converse.return_value = mock_response(json.dumps({
        "summary": "Battery failure.",
        "recommendations": ["Improve battery quality."]
    }))

    generate_insights(
        client,
        "Battery failed. Email customer@example.com or call 0771234567.",
        GUARDRAIL
    )

    request = json.dumps(client.converse.call_args.kwargs)

    assert "customer@example.com" not in request
    assert "0771234567" not in request
    assert "[EMAIL]" in request
    assert "[PHONE]" in request
