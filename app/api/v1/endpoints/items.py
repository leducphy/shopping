from decimal import Decimal
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.schemas.item import (
    CategoryCreate,
    CategoryListResponse,
    CategoryPublic,
    CategoryUpdate,
    ProductCreate,
    ProductListResponse,
    ProductPublic,
    ProductUpdate,
    normalize_slug,
)
from app.schemas.user import UserRole
from app.services.auth_dependencies import get_current_user
from app.services.item_service import (
    CatalogAlreadyExistsError,
    CatalogNotFoundError,
    CategoryHasProductsError,
    create_category,
    create_product,
    delete_category,
    delete_product,
    get_category_by_slug,
    get_product_by_slug,
    list_categories,
    list_products,
    list_products_by_category,
    update_category,
    update_product,
)

router = APIRouter(tags=["catalog"])


def require_catalog_writer(
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict:
    if current_user.get("role") not in {UserRole.ADMIN.value, UserRole.SELLER.value}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Catalog write permission required",
        )
    return current_user


def to_category_public(item: dict[str, Any]) -> CategoryPublic:
    return CategoryPublic(
        name=item["name"],
        slug=item["slug"],
        description=item["description"],
        active=item["active"],
        created_at=item["created_at"],
        updated_at=item["updated_at"],
        deleted_at=item.get("deleted_at"),
    )


def to_product_public(item: dict[str, Any]) -> ProductPublic:
    return ProductPublic(
        name=item["name"],
        slug=item["slug"],
        description=item["description"],
        price=Decimal(str(item["price"])),
        currency=item["currency"],
        stock=item["stock"],
        image_url=item["image_url"],
        category_slug=item["category_slug"],
        active=item["active"],
        created_at=item["created_at"],
        updated_at=item["updated_at"],
        deleted_at=item.get("deleted_at"),
    )


def path_slug(value: str) -> str:
    try:
        return normalize_slug(value)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid slug") from exc


@router.get("/categories", response_model=CategoryListResponse)
def get_categories(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: str | None = None,
) -> CategoryListResponse:
    try:
        result = list_categories(limit=limit, cursor=cursor)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid cursor") from exc
    return CategoryListResponse(
        items=[to_category_public(item) for item in result["items"]],
        next_cursor=result["next_cursor"],
    )


@router.get("/categories/{category_slug}", response_model=CategoryPublic)
def get_category(category_slug: str) -> CategoryPublic:
    item = get_category_by_slug(path_slug(category_slug))
    if item is None or not item.get("active"):
        raise HTTPException(status_code=404, detail="Category not found")
    return to_category_public(item)


@router.post(
    "/categories",
    response_model=CategoryPublic,
    status_code=status.HTTP_201_CREATED,
)
def post_category(
    payload: CategoryCreate,
    _: Annotated[dict, Depends(require_catalog_writer)],
) -> CategoryPublic:
    try:
        return to_category_public(create_category(payload))
    except CatalogAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail="Category already exists") from exc


@router.patch("/categories/{category_slug}", response_model=CategoryPublic)
def patch_category(
    category_slug: str,
    payload: CategoryUpdate,
    _: Annotated[dict, Depends(require_catalog_writer)],
) -> CategoryPublic:
    try:
        return to_category_public(update_category(path_slug(category_slug), payload))
    except CatalogNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Category not found") from exc
    except CategoryHasProductsError as exc:
        raise HTTPException(
            status_code=409,
            detail="Category has active products",
        ) from exc


@router.delete("/categories/{category_slug}", response_model=CategoryPublic)
def remove_category(
    category_slug: str,
    _: Annotated[dict, Depends(require_catalog_writer)],
) -> CategoryPublic:
    try:
        return to_category_public(delete_category(path_slug(category_slug)))
    except CatalogNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Category not found") from exc
    except CategoryHasProductsError as exc:
        raise HTTPException(
            status_code=409,
            detail="Category has active products",
        ) from exc


@router.get("/products", response_model=ProductListResponse)
def get_products(
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: str | None = None,
) -> ProductListResponse:
    try:
        result = list_products(limit=limit, cursor=cursor)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid cursor") from exc
    return ProductListResponse(
        items=[to_product_public(item) for item in result["items"]],
        next_cursor=result["next_cursor"],
    )


@router.get("/categories/{category_slug}/products", response_model=ProductListResponse)
def get_category_products(
    category_slug: str,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    cursor: str | None = None,
) -> ProductListResponse:
    slug = path_slug(category_slug)
    category = get_category_by_slug(slug)
    if category is None or not category.get("active"):
        raise HTTPException(status_code=404, detail="Category not found")
    try:
        result = list_products_by_category(
            category_slug=slug, limit=limit, cursor=cursor
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid cursor") from exc
    return ProductListResponse(
        items=[to_product_public(item) for item in result["items"]],
        next_cursor=result["next_cursor"],
    )


@router.get("/products/{product_slug}", response_model=ProductPublic)
def get_product(product_slug: str) -> ProductPublic:
    item = get_product_by_slug(path_slug(product_slug))
    if item is None or not item.get("active"):
        raise HTTPException(status_code=404, detail="Product not found")
    return to_product_public(item)


@router.post(
    "/products",
    response_model=ProductPublic,
    status_code=status.HTTP_201_CREATED,
)
def post_product(
    payload: ProductCreate,
    _: Annotated[dict, Depends(require_catalog_writer)],
) -> ProductPublic:
    try:
        return to_product_public(create_product(payload))
    except CatalogAlreadyExistsError as exc:
        raise HTTPException(status_code=409, detail="Product already exists") from exc
    except CatalogNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Category not found") from exc


@router.patch("/products/{product_slug}", response_model=ProductPublic)
def patch_product(
    product_slug: str,
    payload: ProductUpdate,
    _: Annotated[dict, Depends(require_catalog_writer)],
) -> ProductPublic:
    try:
        return to_product_public(update_product(path_slug(product_slug), payload))
    except CatalogNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Product not found") from exc


@router.delete("/products/{product_slug}", response_model=ProductPublic)
def remove_product(
    product_slug: str,
    _: Annotated[dict, Depends(require_catalog_writer)],
) -> ProductPublic:
    try:
        return to_product_public(delete_product(path_slug(product_slug)))
    except CatalogNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Product not found") from exc
