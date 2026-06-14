from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from botocore.exceptions import ClientError

from app.core.config import get_settings
from app.repositories.dynamodb_client import get_dynamodb_resource
from app.schemas.user import UserRole, normalize_email


class UserAlreadyExistsError(Exception):
    pass


def get_users_table() -> Any:
    return get_dynamodb_resource().Table(get_settings().dynamodb_table_name)


def user_key(email: str) -> dict[str, str]:
    return {"pk": f"USER#{normalize_email(email)}"}


def get_user_by_email(email: str) -> dict[str, Any] | None:
    response = get_users_table().get_item(Key=user_key(email))
    return response.get("Item")


def get_user_by_token_subject(user_id: str, email: str) -> dict[str, Any] | None:
    user = get_user_by_email(email)
    if not user or user.get("user_id") != user_id:
        return None
    return user


def create_user(
    email: str,
    password_hash: str,
    role: UserRole = UserRole.USER,
) -> dict[str, Any]:
    now = datetime.now(UTC).isoformat()
    item = {
        **user_key(email),
        "user_id": str(uuid4()),
        "email": normalize_email(email),
        "password_hash": password_hash,
        "role": role.value,
        "created_at": now,
        "updated_at": now,
    }

    try:
        get_users_table().put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(pk)",
        )
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code == "ConditionalCheckFailedException":
            raise UserAlreadyExistsError from exc
        raise

    return item
