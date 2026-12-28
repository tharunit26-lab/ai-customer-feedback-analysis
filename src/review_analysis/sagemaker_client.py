import json


def predict_sentiment(client, endpoint_name, review):
    if not isinstance(review, str) or not review.strip():
        raise ValueError("Review must not be empty")

    response = client.invoke_endpoint(
        EndpointName=endpoint_name,
        ContentType="application/json",
        Accept="application/json",
        Body=json.dumps({"review": review})
    )

    result = json.loads(response["Body"].read())
    sentiment = result["sentiment"]

    if sentiment not in ("Positive", "Negative", "Neutral"):
        raise ValueError("Invalid sentiment response")

    return sentiment
