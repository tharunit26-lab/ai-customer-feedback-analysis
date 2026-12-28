import json
import os
import joblib


def model_fn(model_dir):
    return joblib.load(
        os.path.join(model_dir, "model.joblib")
    )


def input_fn(request_body, content_type):
    if content_type != "application/json":
        raise ValueError("Unsupported content type")

    data = json.loads(request_body)
    review = data.get("review")

    if not isinstance(review, str) or not review.strip():
        raise ValueError("Review must be a nonempty string")

    return [review]


def predict_fn(input_data, model):
    prediction = model.predict(input_data)[0]
    return {"sentiment": str(prediction)}


def output_fn(prediction, accept):
    if accept != "application/json":
        raise ValueError("Unsupported response type")

    return json.dumps(prediction), accept
