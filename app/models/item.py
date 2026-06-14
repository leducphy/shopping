from decimal import Decimal
from typing import TypedDict


class CategoryItem(TypedDict, total=False):
    pk: str
    name: str
    slug: str
    description: str
    active: bool
    created_at: str
    updated_at: str
    deleted_at: str


class ProductItem(TypedDict, total=False):
    pk: str
    name: str
    slug: str
    description: str
    price: Decimal
    currency: str
    stock: int
    image_url: str
    category_slug: str
    active: bool
    created_at: str
    updated_at: str
    deleted_at: str
