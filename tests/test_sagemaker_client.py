import io
import json
from unittest.mock import Mock

import pytest

from review_analysis.sagemaker_client import predict_sentiment


@pytest.mark.parametrize(
    "sentiment", ["Positive", "Negative", "Neutral"]
)
def test_predict_sentiment(sentiment):
    client = Mock()
    client.invoke_endpoint.return_value = {
        "Body": io.BytesIO(
            json.dumps({"sentiment": sentiment}).encode()
        )
    }

    result = predict_sentiment(
        client, "test-endpoint", "Synthetic product review"
    )

    assert result == sentiment
    client.invoke_endpoint.assert_called_once()


def test_invalid_sentiment():
    client = Mock()
    client.invoke_endpoint.return_value = {
        "Body": io.BytesIO(b'{"sentiment":"Unknown"}')
    }

    with pytest.raises(ValueError):
        predict_sentiment(client, "test-endpoint", "Test review")


def test_empty_review():
    client = Mock()

    with pytest.raises(ValueError):
        predict_sentiment(client, "test-endpoint", "")

    client.invoke_endpoint.assert_not_called()
