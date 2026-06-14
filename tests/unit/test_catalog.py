from decimal import Decimal

from fastapi.testclient import TestClient

import app.api.v1.endpoints.items as item_endpoints
import app.services.auth_dependencies as auth_dependencies
from app.repositories.item_repository import (
    CatalogAlreadyExistsError,
    CatalogNotFoundError,
    CategoryHasProductsError,
)
from app.main import app
from app.services.user_service import create_access_token


def category_item(slug: str = "electronics", active: bool = True) -> dict:
    return {
        "pk": f"CATEGORY#{slug}",
        "name": "Electronics",
        "slug": slug,
        "description": "Phones and audio gear.",
        "active": active,
        "created_at": "2026-06-11T00:00:00+00:00",
        "updated_at": "2026-06-11T00:00:00+00:00",
    }


def product_item(
    slug: str = "wireless-headphones",
    category_slug: str = "electronics",
    active: bool = True,
) -> dict:
    return {
        "pk": f"PRODUCT#{slug}",
        "name": "Wireless Headphones",
        "slug": slug,
        "description": "Bluetooth headphones.",
        "price": Decimal("129.99"),
        "currency": "USD",
        "stock": 12,
        "image_url": "https://example.com/headphones.jpg",
        "category_slug": category_slug,
        "active": active,
        "created_at": "2026-06-11T00:00:00+00:00",
        "updated_at": "2026-06-11T00:00:00+00:00",
    }


def auth_headers(role: str = "ADMIN") -> dict[str, str]:
    token, _ = create_access_token(
        user_id=f"{role.lower()}-123", email="user@example.com"
    )
    return {"Authorization": f"Bearer {token}"}


def patch_current_user(monkeypatch, role: str = "ADMIN") -> None:
    monkeypatch.setattr(
        auth_dependencies,
        "get_user_by_token_subject",
        lambda user_id, email: {
            "user_id": user_id,
            "email": email,
            "role": role,
            "created_at": "2026-06-11T00:00:00+00:00",
            "updated_at": "2026-06-11T00:00:00+00:00",
        },
    )


def test_list_categories_is_public(monkeypatch) -> None:
    client = TestClient(app)
    monkeypatch.setattr(
        item_endpoints,
        "list_categories",
        lambda limit, cursor=None: {"items": [category_item()], "next_cursor": "next"},
    )

    response = client.get("/categories")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "name": "Electronics",
                "slug": "electronics",
                "description": "Phones and audio gear.",
                "active": True,
                "created_at": "2026-06-11T00:00:00+00:00",
                "updated_at": "2026-06-11T00:00:00+00:00",
                "deleted_at": None,
            }
        ],
        "next_cursor": "next",
    }


def test_list_products_by_category_is_public(monkeypatch) -> None:
    client = TestClient(app)
    monkeypatch.setattr(
        item_endpoints,
        "get_category_by_slug",
        lambda slug: category_item(slug),
    )
    monkeypatch.setattr(
        item_endpoints,
        "list_products_by_category",
        lambda category_slug, limit, cursor=None: {
            "items": [product_item(category_slug=category_slug)],
            "next_cursor": None,
        },
    )

    response = client.get("/categories/electronics/products?limit=5")

    assert response.status_code == 200
    body = response.json()
    assert body["next_cursor"] is None
    assert body["items"][0]["slug"] == "wireless-headphones"
    assert body["items"][0]["price"] == "129.99"


def test_get_product_returns_404_for_inactive_product(monkeypatch) -> None:
    client = TestClient(app)
    monkeypatch.setattr(
        item_endpoints,
        "get_product_by_slug",
        lambda slug: product_item(active=False),
    )

    response = client.get("/products/wireless-headphones")

    assert response.status_code == 404
    assert response.json() == {"detail": "Product not found"}


def test_create_category_requires_auth() -> None:
    client = TestClient(app)

    response = client.post(
        "/categories",
        json={"name": "Electronics", "slug": "electronics", "description": ""},
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Missing bearer token"}


def test_user_role_cannot_create_category(monkeypatch) -> None:
    client = TestClient(app)
    patch_current_user(monkeypatch, role="USER")

    response = client.post(
        "/categories",
        headers=auth_headers("USER"),
        json={"name": "Electronics", "slug": "electronics", "description": ""},
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Catalog write permission required"}


def test_seller_can_create_category(monkeypatch) -> None:
    client = TestClient(app)
    patch_current_user(monkeypatch, role="SELLER")
    monkeypatch.setattr(
        item_endpoints,
        "create_category",
        lambda payload: category_item(payload.slug),
    )

    response = client.post(
        "/categories",
        headers=auth_headers("SELLER"),
        json={"name": "Electronics", "slug": "electronics", "description": ""},
    )

    assert response.status_code == 201
    assert response.json()["slug"] == "electronics"


def test_create_category_duplicate_returns_409(monkeypatch) -> None:
    client = TestClient(app)
    patch_current_user(monkeypatch, role="ADMIN")

    def fake_create_category(payload):
        raise CatalogAlreadyExistsError

    monkeypatch.setattr(item_endpoints, "create_category", fake_create_category)

    response = client.post(
        "/categories",
        headers=auth_headers("ADMIN"),
        json={"name": "Electronics", "slug": "electronics", "description": ""},
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Category already exists"}


def test_deactivate_category_with_active_products_returns_409(monkeypatch) -> None:
    client = TestClient(app)
    patch_current_user(monkeypatch, role="ADMIN")

    def fake_update_category(slug, payload):
        raise CategoryHasProductsError

    monkeypatch.setattr(item_endpoints, "update_category", fake_update_category)

    response = client.patch(
        "/categories/electronics",
        headers=auth_headers("ADMIN"),
        json={"active": False},
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "Category has active products"}


def test_admin_can_create_product(monkeypatch) -> None:
    client = TestClient(app)
    patch_current_user(monkeypatch, role="ADMIN")
    monkeypatch.setattr(
        item_endpoints,
        "create_product",
        lambda payload: product_item(payload.slug, payload.category_slug),
    )

    response = client.post(
        "/products",
        headers=auth_headers("ADMIN"),
        json={
            "name": "Wireless Headphones",
            "slug": "wireless-headphones",
            "description": "Bluetooth headphones.",
            "price": "129.99",
            "currency": "usd",
            "stock": 12,
            "image_url": "https://example.com/headphones.jpg",
            "category_slug": "electronics",
        },
    )

    assert response.status_code == 201
    assert response.json()["currency"] == "USD"


def test_create_product_for_missing_category_returns_404(monkeypatch) -> None:
    client = TestClient(app)
    patch_current_user(monkeypatch, role="ADMIN")

    def fake_create_product(payload):
        raise CatalogNotFoundError

    monkeypatch.setattr(item_endpoints, "create_product", fake_create_product)

    response = client.post(
        "/products",
        headers=auth_headers("ADMIN"),
        json={
            "name": "Wireless Headphones",
            "slug": "wireless-headphones",
            "description": "Bluetooth headphones.",
            "price": "129.99",
            "currency": "USD",
            "stock": 12,
            "image_url": "https://example.com/headphones.jpg",
            "category_slug": "missing",
        },
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Category not found"}


def test_delete_category_with_active_products_returns_409(monkeypatch) -> None:
    client = TestClient(app)
    patch_current_user(monkeypatch, role="ADMIN")

    def fake_delete_category(slug):
        raise CategoryHasProductsError

    monkeypatch.setattr(item_endpoints, "delete_category", fake_delete_category)

    response = client.delete("/categories/electronics", headers=auth_headers("ADMIN"))

    assert response.status_code == 409
    assert response.json() == {"detail": "Category has active products"}
