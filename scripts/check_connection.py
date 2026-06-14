from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import get_settings
from app.repositories.dynamodb_client import get_dynamodb_client


def main() -> int:
    settings = get_settings()
    endpoint = settings.dynamodb_endpoint_url or "AWS DynamoDB"

    try:
        response = get_dynamodb_client().list_tables(Limit=1)
    except (BotoCoreError, ClientError) as exc:
        print(f"DynamoDB connection failed: {exc}")
        print(f"Endpoint: {endpoint}")
        print(f"Region: {settings.aws_region}")
        return 1

    table_count = len(response.get("TableNames", []))
    print("DynamoDB connection ok")
    print(f"Endpoint: {endpoint}")
    print(f"Region: {settings.aws_region}")
    print(f"Visible tables in sample: {table_count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
