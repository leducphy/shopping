from decimal import Decimal
from pydantic import BaseModel, Field, field_validator


def normalize_slug(value: str) -> str:
    slug = value.strip().lower()
    if not slug:
        raise ValueError("Slug is required")
    if not all(char.isalnum() or char == "-" for char in slug):
        raise ValueError(
            "Slug must contain only lowercase letters, numbers, and hyphens"
        )
    if slug.startswith("-") or slug.endswith("-") or "--" in slug:
        raise ValueError("Slug has invalid hyphen placement")
    return slug


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=1000)
    active: bool = True

    @field_validator("slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        return normalize_slug(value)


class CategoryUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    active: bool | None = None


class CategoryPublic(BaseModel):
    name: str
    slug: str
    description: str
    active: bool
    created_at: str
    updated_at: str
    deleted_at: str | None = None


class CategoryListResponse(BaseModel):
    items: list[CategoryPublic]
    next_cursor: str | None = None


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    slug: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=4000)
    price: Decimal = Field(ge=0, decimal_places=2)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    stock: int = Field(default=0, ge=0)
    image_url: str = Field(default="", max_length=2000)
    category_slug: str = Field(min_length=1, max_length=120)
    active: bool = True

    @field_validator("slug", "category_slug")
    @classmethod
    def validate_slug(cls, value: str) -> str:
        return normalize_slug(value)

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str) -> str:
        return value.strip().upper()


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = Field(default=None, max_length=4000)
    price: Decimal | None = Field(default=None, ge=0, decimal_places=2)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    stock: int | None = Field(default=None, ge=0)
    image_url: str | None = Field(default=None, max_length=2000)
    category_slug: str | None = Field(default=None, min_length=1, max_length=120)
    active: bool | None = None

    @field_validator("category_slug")
    @classmethod
    def validate_category_slug(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_slug(value)

    @field_validator("currency")
    @classmethod
    def validate_currency(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return value.strip().upper()


class ProductPublic(BaseModel):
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
    deleted_at: str | None = None


class ProductListResponse(BaseModel):
    items: list[ProductPublic]
    next_cursor: str | None = None
