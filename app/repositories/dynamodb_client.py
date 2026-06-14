from typing import Any, Protocol, cast

import boto3
from botocore.client import BaseClient

from app.core.config import get_settings


class DynamoDBResource(Protocol):
    def Table(self, name: str) -> Any: ...


def get_dynamodb_resource() -> DynamoDBResource:
    settings = get_settings()
    kwargs = {
        "region_name": settings.aws_region,
        "aws_access_key_id": settings.aws_access_key_id,
        "aws_secret_access_key": settings.aws_secret_access_key,
    }

    if settings.dynamodb_endpoint_url:
        kwargs["endpoint_url"] = settings.dynamodb_endpoint_url

    return cast(DynamoDBResource, boto3.resource("dynamodb", **kwargs))


def get_dynamodb_client() -> BaseClient:
    settings = get_settings()
    kwargs = {
        "region_name": settings.aws_region,
        "aws_access_key_id": settings.aws_access_key_id,
        "aws_secret_access_key": settings.aws_secret_access_key,
    }

    if settings.dynamodb_endpoint_url:
        kwargs["endpoint_url"] = settings.dynamodb_endpoint_url

    return boto3.client("dynamodb", **kwargs)
