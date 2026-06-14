import base64
import json
from datetime import UTC, datetime
from typing import Any

from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from app.core.config import get_settings
from app.repositories.dynamodb_client import get_dynamodb_resource
from app.schemas.item import (
    CategoryCreate,
    CategoryUpdate,
    ProductCreate,
    ProductUpdate,
)

CATALOG_LIST_INDEX = "gsi1"
PRODUCT_CATEGORY_INDEX = "gsi2"


class CatalogAlreadyExistsError(Exception):
    pass


class CatalogNotFoundError(Exception):
    pass


class CategoryHasProductsError(Exception):
    pass


def get_catalog_table() -> Any:
    return get_dynamodb_resource().Table(get_settings().dynamodb_table_name)


def category_key(slug: str) -> dict[str, str]:
    return {"pk": f"CATEGORY#{slug}"}


def product_key(slug: str) -> dict[str, str]:
    return {"pk": f"PRODUCT#{slug}"}


def category_list_keys(active: bool, slug: str) -> dict[str, str]:
    return {
        "gsi1pk": f"CATEGORY#ACTIVE#{str(active).lower()}",
        "gsi1sk": slug,
    }


def product_list_keys(active: bool, slug: str) -> dict[str, str]:
    return {
        "gsi1pk": f"PRODUCT#ACTIVE#{str(active).lower()}",
        "gsi1sk": slug,
    }


def product_category_keys(
    active: bool, category_slug: str, slug: str
) -> dict[str, str]:
    return {
        "gsi2pk": f"CATEGORY#{category_slug}#PRODUCT#ACTIVE#{str(active).lower()}",
        "gsi2sk": slug,
    }


def encode_cursor(key: dict[str, Any] | None) -> str | None:
    if not key:
        return None
    raw = json.dumps(key, separators=(",", ":"), default=str).encode()
    return base64.urlsafe_b64encode(raw).decode()


def decode_cursor(cursor: str | None) -> dict[str, Any] | None:
    if not cursor:
        return None
    try:
        raw = base64.urlsafe_b64decode(cursor.encode())
        decoded = json.loads(raw.decode())
    except (ValueError, json.JSONDecodeError) as exc:
        raise ValueError("Invalid cursor") from exc
    if not isinstance(decoded, dict):
        raise ValueError("Invalid cursor")
    return decoded


def now_iso() -> str:
    return datetime.now(UTC).isoformat()


def list_categories(limit: int, cursor: str | None = None) -> dict[str, Any]:
    query = {
        "IndexName": CATALOG_LIST_INDEX,
        "KeyConditionExpression": Key("gsi1pk").eq("CATEGORY#ACTIVE#true"),
        "Limit": limit,
    }
    start_key = decode_cursor(cursor)
    if start_key:
        query["ExclusiveStartKey"] = start_key
    response = get_catalog_table().query(**query)
    return {
        "items": response.get("Items", []),
        "next_cursor": encode_cursor(response.get("LastEvaluatedKey")),
    }


def get_category_by_slug(slug: str) -> dict[str, Any] | None:
    response = get_catalog_table().get_item(Key=category_key(slug))
    return response.get("Item")


def create_category(payload: CategoryCreate) -> dict[str, Any]:
    now = now_iso()
    item = {
        **category_key(payload.slug),
        **category_list_keys(payload.active, payload.slug),
        "name": payload.name,
        "slug": payload.slug,
        "description": payload.description,
        "active": payload.active,
        "created_at": now,
        "updated_at": now,
    }

    try:
        get_catalog_table().put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(pk)",
        )
    except ClientError as exc:
        if (
            exc.response.get("Error", {}).get("Code")
            == "ConditionalCheckFailedException"
        ):
            raise CatalogAlreadyExistsError from exc
        raise
    return item


def update_category(slug: str, payload: CategoryUpdate) -> dict[str, Any]:
    category = get_category_by_slug(slug)
    if category is None:
        raise CatalogNotFoundError

    updates = payload.model_dump(exclude_unset=True)
    if (
        updates.get("active") is False
        and list_products_by_category(slug, limit=1)["items"]
    ):
        raise CategoryHasProductsError
    if not updates:
        return category

    updated = {**category, **updates, "updated_at": now_iso()}
    active = bool(updated["active"])
    updated.update(category_list_keys(active, slug))
    if active:
        updated.pop("deleted_at", None)

    get_catalog_table().put_item(Item=updated)
    return updated


def delete_category(slug: str) -> dict[str, Any]:
    category = get_category_by_slug(slug)
    if category is None:
        raise CatalogNotFoundError
    if list_products_by_category(slug, limit=1)["items"]:
        raise CategoryHasProductsError

    deleted_at = now_iso()
    item = {
        **category,
        **category_list_keys(False, slug),
        "active": False,
        "updated_at": deleted_at,
        "deleted_at": deleted_at,
    }
    get_catalog_table().put_item(Item=item)
    return item


def list_products(limit: int, cursor: str | None = None) -> dict[str, Any]:
    query = {
        "IndexName": CATALOG_LIST_INDEX,
        "KeyConditionExpression": Key("gsi1pk").eq("PRODUCT#ACTIVE#true"),
        "Limit": limit,
    }
    start_key = decode_cursor(cursor)
    if start_key:
        query["ExclusiveStartKey"] = start_key
    response = get_catalog_table().query(**query)
    return {
        "items": response.get("Items", []),
        "next_cursor": encode_cursor(response.get("LastEvaluatedKey")),
    }


def list_products_by_category(
    category_slug: str,
    limit: int,
    cursor: str | None = None,
) -> dict[str, Any]:
    query = {
        "IndexName": PRODUCT_CATEGORY_INDEX,
        "KeyConditionExpression": Key("gsi2pk").eq(
            f"CATEGORY#{category_slug}#PRODUCT#ACTIVE#true"
        ),
        "Limit": limit,
    }
    start_key = decode_cursor(cursor)
    if start_key:
        query["ExclusiveStartKey"] = start_key
    response = get_catalog_table().query(**query)
    return {
        "items": response.get("Items", []),
        "next_cursor": encode_cursor(response.get("LastEvaluatedKey")),
    }


def get_product_by_slug(slug: str) -> dict[str, Any] | None:
    response = get_catalog_table().get_item(Key=product_key(slug))
    return response.get("Item")


def ensure_active_category(slug: str) -> None:
    category = get_category_by_slug(slug)
    if category is None or not category.get("active"):
        raise CatalogNotFoundError


def create_product(payload: ProductCreate) -> dict[str, Any]:
    ensure_active_category(payload.category_slug)
    now = now_iso()
    item = {
        **product_key(payload.slug),
        **product_list_keys(payload.active, payload.slug),
        **product_category_keys(payload.active, payload.category_slug, payload.slug),
        "name": payload.name,
        "slug": payload.slug,
        "description": payload.description,
        "price": payload.price,
        "currency": payload.currency,
        "stock": payload.stock,
        "image_url": payload.image_url,
        "category_slug": payload.category_slug,
        "active": payload.active,
        "created_at": now,
        "updated_at": now,
    }

    try:
        get_catalog_table().put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(pk)",
        )
    except ClientError as exc:
        if (
            exc.response.get("Error", {}).get("Code")
            == "ConditionalCheckFailedException"
        ):
            raise CatalogAlreadyExistsError from exc
        raise
    return item


def update_product(slug: str, payload: ProductUpdate) -> dict[str, Any]:
    product = get_product_by_slug(slug)
    if product is None:
        raise CatalogNotFoundError

    updates = payload.model_dump(exclude_unset=True)
    if "category_slug" in updates:
        ensure_active_category(updates["category_slug"])
    if not updates:
        return product

    updated = {**product, **updates, "updated_at": now_iso()}
    active = bool(updated["active"])
    category_slug = updated["category_slug"]
    updated.update(product_list_keys(active, slug))
    updated.update(product_category_keys(active, category_slug, slug))
    if active:
        updated.pop("deleted_at", None)

    get_catalog_table().put_item(Item=updated)
    return updated


def delete_product(slug: str) -> dict[str, Any]:
    product = get_product_by_slug(slug)
    if product is None:
        raise CatalogNotFoundError

    deleted_at = now_iso()
    item = {
        **product,
        **product_list_keys(False, slug),
        **product_category_keys(False, product["category_slug"], slug),
        "active": False,
        "updated_at": deleted_at,
        "deleted_at": deleted_at,
    }
    get_catalog_table().put_item(Item=item)
    return item
