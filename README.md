# Shopping Cart Backend

Base backend for a shopping cart service using FastAPI, uv, and DynamoDB Local.

## Requirements

- Python 3.12+
- uv
- just
- Docker

## Setup

```bash
uv sync
```

This creates `.venv/` automatically and installs all dependencies from `pyproject.toml`.

Start DynamoDB Local and DynamoDB Admin:

```bash
just up
```

DynamoDB Admin is available at http://localhost:8001.

Run the API:

```bash
just run
```

Or start Docker services and the API together:

```bash
just dev
```

Health check:

```bash
curl http://127.0.0.1:8002/health
```

Check DynamoDB connection:

```bash
just check-db
```

Reset and create local DynamoDB tables:

```bash
just seed
```

## Environment

Local settings are loaded from `.env`.

```env
APP_ENV=local
AWS_REGION=ap-southeast-1
AWS_ACCESS_KEY_ID=local
AWS_SECRET_ACCESS_KEY=local
DYNAMODB_ENDPOINT_URL=http://localhost:8000
DYNAMODB_TABLE_NAME=shopping-cart
JWT_SECRET_KEY=change-me-local-jwt-secret-minimum-32-bytes
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

When deploying to AWS, leave `DYNAMODB_ENDPOINT_URL` empty or unset so boto3 uses the real AWS endpoint for the configured region.
Use a strong private `JWT_SECRET_KEY` outside local development.

`just seed` resets the `shopping-cart` table and creates these demo users:

```text
alice@example.com / password123 / USER
bob@example.com / password123 / ADMIN
charlie@example.com / password123 / SELLER
```

It also creates demo catalog data:

```text
Categories: electronics, fashion, home-kitchen
Products: 6 demo products across those categories
```

## Auth

Register:

```bash
curl -X POST http://127.0.0.1:8002/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"user@example.com","password":"password123"}'
```

Login:

```bash
curl -X POST http://127.0.0.1:8002/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"user@example.com","password":"password123"}'
```

Current user:

```bash
curl http://127.0.0.1:8002/auth/me \
  -H 'Authorization: Bearer <access_token>'
```

## Catalog

Read catalog endpoints are public:

```bash
curl http://127.0.0.1:8002/categories
curl http://127.0.0.1:8002/categories/electronics
curl http://127.0.0.1:8002/categories/electronics/products
curl http://127.0.0.1:8002/products
curl http://127.0.0.1:8002/products/wireless-noise-canceling-headphones
```

List endpoints support `limit` and `cursor` query params.

Catalog write endpoints require a Bearer token for an `ADMIN` or `SELLER` user:

```bash
curl -X POST http://127.0.0.1:8002/categories \
  -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' \
  -d '{"name":"Books","slug":"books","description":"Books and reading accessories"}'

curl -X POST http://127.0.0.1:8002/products \
  -H 'Authorization: Bearer <access_token>' \
  -H 'Content-Type: application/json' \
  -d '{"name":"Notebook","slug":"notebook","description":"A5 notebook","price":"8.50","currency":"USD","stock":25,"image_url":"","category_slug":"books"}'
```

## Tests

```bash
just test
```

## Just Commands

```bash
just sync        # uv sync
just dev         # start Docker services, then run FastAPI
just run         # run FastAPI on port 8002
just app         # alias for just run
just test        # run tests
just check-db    # check DynamoDB connection
just seed        # reset and create local DynamoDB tables
just up          # alias for just docker-up
just down        # alias for just docker-down
just logs        # alias for just docker-logs
just ps          # alias for just docker-ps
just docker-up   # start DynamoDB Local and DynamoDB Admin
just docker-down # stop Docker services
just docker-logs # follow Docker logs
just docker-ps   # show Docker services
```
