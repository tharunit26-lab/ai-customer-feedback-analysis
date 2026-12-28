from botocore.exceptions import BotoCoreError, ClientError

from review_analysis.sagemaker_client import predict_sentiment
from review_analysis.bedrock_client import generate_insights
from review_analysis.sanitizer import sanitize_review


def analyze_review(
    review,
    sagemaker_client,
    bedrock_client,
    endpoint_name,
    guardrail
):
    sanitized_review = sanitize_review(review)

    try:
        sentiment = predict_sentiment(
            sagemaker_client,
            endpoint_name,
            sanitized_review
        )
    except (BotoCoreError, ClientError, ValueError, KeyError, TypeError):
        return {
            "status": "error",
            "sentiment": None,
            "insights": None,
            "message": "Sentiment analysis is temporarily unavailable."
        }

    try:
        insights = generate_insights(
            bedrock_client,
            sanitized_review,
            guardrail
        )
    except (BotoCoreError, ClientError, ValueError, KeyError, TypeError):
        return {
            "status": "partial",
            "sentiment": sentiment,
            "insights": None,
            "message": "AI insights are unavailable or blocked by safety policy."
        }

    return {
        "status": "success",
        "sentiment": sentiment,
        "insights": insights
    }
