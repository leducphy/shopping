from botocore.exceptions import ClientError

from app.core.config import get_settings
from app.repositories.dynamodb_client import get_dynamodb_client
from app.schemas.item import CategoryCreate, ProductCreate
from app.schemas.user import UserRole
from app.services.item_service import create_category, create_product
from app.services.user_service import create_user, hash_password

DEMO_USERS = [
    {"email": "alice@example.com", "password": "password123", "role": UserRole.USER},
    {"email": "bob@example.com", "password": "password123", "role": UserRole.ADMIN},
    {
        "email": "charlie@example.com",
        "password": "password123",
        "role": UserRole.SELLER,
    },
]

DEMO_CATEGORIES = [
    {
        "name": "Electronics",
        "slug": "electronics",
        "description": "Phones, audio gear, and useful everyday tech.",
    },
    {
        "name": "Fashion",
        "slug": "fashion",
        "description": "Clothing and accessories for daily wear.",
    },
    {
        "name": "Home & Kitchen",
        "slug": "home-kitchen",
        "description": "Simple tools and essentials for home cooking.",
    },
]

DEMO_PRODUCTS = [
    {
        "name": "Wireless Noise-Canceling Headphones",
        "slug": "wireless-noise-canceling-headphones",
        "description": "Over-ear Bluetooth headphones with long battery life.",
        "price": "129.99",
        "currency": "USD",
        "stock": 35,
        "image_url": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e",
        "category_slug": "electronics",
    },
    {
        "name": "Compact USB-C Charger",
        "slug": "compact-usb-c-charger",
        "description": "Fast wall charger for phones, tablets, and small laptops.",
        "price": "24.99",
        "currency": "USD",
        "stock": 120,
        "image_url": "https://images.unsplash.com/photo-1583863788434-e58a36330cf0",
        "category_slug": "electronics",
    },
    {
        "name": "Everyday Cotton T-Shirt",
        "slug": "everyday-cotton-t-shirt",
        "description": "Soft cotton t-shirt with a relaxed fit.",
        "price": "18.50",
        "currency": "USD",
        "stock": 80,
        "image_url": "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab",
        "category_slug": "fashion",
    },
    {
        "name": "Canvas Tote Bag",
        "slug": "canvas-tote-bag",
        "description": "Durable canvas tote for errands and daily carry.",
        "price": "16.00",
        "currency": "USD",
        "stock": 60,
        "image_url": "https://images.unsplash.com/photo-1590874103328-eac38a683ce7",
        "category_slug": "fashion",
    },
    {
        "name": "Stainless Steel Chef Knife",
        "slug": "stainless-steel-chef-knife",
        "description": "Balanced 8-inch knife for everyday prep work.",
        "price": "42.00",
        "currency": "USD",
        "stock": 28,
        "image_url": "https://images.unsplash.com/photo-1593618998160-e34014e67546",
        "category_slug": "home-kitchen",
    },
    {
        "name": "Ceramic Pour-Over Dripper",
        "slug": "ceramic-pour-over-dripper",
        "description": "Reusable ceramic dripper for clean manual coffee brewing.",
        "price": "21.75",
        "currency": "USD",
        "stock": 44,
        "image_url": "https://images.unsplash.com/photo-1495474472287-4d71bcdd2085",
        "category_slug": "home-kitchen",
    },
]


def delete_table_if_exists(table_name: str) -> None:
    client = get_dynamodb_client()
    try:
        client.describe_table(TableName=table_name)
    except ClientError as exc:
        error_code = exc.response.get("Error", {}).get("Code")
        if error_code == "ResourceNotFoundException":
            return
        raise

    client.delete_table(TableName=table_name)
    client.get_waiter("table_not_exists").wait(TableName=table_name)


def create_shopping_cart_table(table_name: str) -> None:
    client = get_dynamodb_client()
    client.create_table(
        TableName=table_name,
        AttributeDefinitions=[
            {"AttributeName": "pk", "AttributeType": "S"},
            {"AttributeName": "gsi1pk", "AttributeType": "S"},
            {"AttributeName": "gsi1sk", "AttributeType": "S"},
            {"AttributeName": "gsi2pk", "AttributeType": "S"},
            {"AttributeName": "gsi2sk", "AttributeType": "S"},
        ],
        KeySchema=[
            {"AttributeName": "pk", "KeyType": "HASH"},
        ],
        GlobalSecondaryIndexes=[
            {
                "IndexName": "gsi1",
                "KeySchema": [
                    {"AttributeName": "gsi1pk", "KeyType": "HASH"},
                    {"AttributeName": "gsi1sk", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
            {
                "IndexName": "gsi2",
                "KeySchema": [
                    {"AttributeName": "gsi2pk", "KeyType": "HASH"},
                    {"AttributeName": "gsi2sk", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            },
        ],
        BillingMode="PAY_PER_REQUEST",
    )
    client.get_waiter("table_exists").wait(TableName=table_name)


def seed_demo_users() -> None:
    for user in DEMO_USERS:
        create_user(
            email=user["email"],
            password_hash=hash_password(user["password"]),
            role=user["role"],
        )


def seed_demo_catalog() -> None:
    for category in DEMO_CATEGORIES:
        create_category(CategoryCreate(**category))

    for product in DEMO_PRODUCTS:
        create_product(ProductCreate(**product))


def main() -> int:
    table_name = get_settings().dynamodb_table_name
    print(f"Resetting DynamoDB table: {table_name}")
    delete_table_if_exists(table_name)
    create_shopping_cart_table(table_name)
    seed_demo_users()
    seed_demo_catalog()
    print(f"DynamoDB table ready: {table_name}")
    print(f"Seeded demo users: {len(DEMO_USERS)}")
    print(f"Seeded demo categories: {len(DEMO_CATEGORIES)}")
    print(f"Seeded demo products: {len(DEMO_PRODUCTS)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
