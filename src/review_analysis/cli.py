import argparse
import json
import sys
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from review_analysis.service import analyze_review


def main():
    parser = argparse.ArgumentParser(
        description="AI-powered product review analysis"
    )

    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--profile", default=None)
    parser.add_argument(
        "--config",
        default="configs/bedrock/runtime.json"
    )

    args = parser.parse_args()

    try:
        review = input("Enter a synthetic product review: ").strip()

        if not review or len(review) > 5000:
            print("Review must contain 1 to 5000 characters.")
            return 1

        config = json.loads(Path(args.config).read_text())

        session = boto3.Session(
            profile_name=args.profile,
            region_name=config["region"]
        )

        identity = session.client("sts").get_caller_identity()

        if identity["Account"] != "362223162420":
            print("Incorrect AWS account.")
            return 1

        sdk_config = Config(
            connect_timeout=10,
            read_timeout=120,
            retries={"total_max_attempts": 1}
        )

        result = analyze_review(
            review,
            session.client("sagemaker-runtime", config=sdk_config),
            session.client("bedrock-runtime", config=sdk_config),
            args.endpoint,
            config
        )

        print(json.dumps(result, indent=2))

        return 0 if result["status"] == "success" else 1

    except (
        BotoCoreError, ClientError, OSError,
        ValueError, KeyError, TypeError, EOFError
    ):
        print("Application could not complete the request.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
