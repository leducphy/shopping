# Agent Guide

Backend FastAPI cho shopping cart, dùng `uv`, `just`, pytest và DynamoDB Local.

## Setup

Chạy từ repo root:

```bash
uv sync
cp .env.example .env  # nếu chưa có .env
```

Yêu cầu local: Python 3.12+, uv, just, Docker.

## Commands

```bash
just run       # chạy API ở port 8002, override bằng APP_PORT
just up        # chạy DynamoDB Local + DynamoDB Admin
just down      # dừng Docker services
just dev       # chạy Docker services rồi chạy API
just test      # chạy pytest
just format    # format code bằng Ruff
just check-db  # kiểm tra kết nối DynamoDB
```

Health check:

```bash
curl http://127.0.0.1:8002/health
```

DynamoDB Admin:

```text
http://localhost:8001
```

Nếu máy không dùng Docker context `orbstack`, chạy:

```bash
DOCKER_CONTEXT=default just up
```

## Code Map

```text
app/main.py              FastAPI app factory
app/api/v1/router.py     API v1 router
app/api/v1/endpoints/    API endpoints
app/core/config.py       Settings từ .env/env vars
app/repositories/        DynamoDB client và repository helpers
app/schemas/             Pydantic request/response schemas
app/services/            Business/service layer
scripts/check_connection.py
scripts/create_tables.py
tests/                   pytest tests
```

## Conventions

- Dùng `uv run ...` cho Python commands.
- Thêm routes trong `app/api/v1/endpoints/` và include qua `app/api/v1/router.py`.
- Thêm config mới vào `Settings`, không hard-code endpoint/region/credentials.
- Dùng helper trong `app/repositories/dynamodb_client.py` khi cần DynamoDB.
- Thêm hoặc cập nhật test cho thay đổi behavior.
- Tránh refactor ngoài phạm vi request.
- Sau khi hoàn thành mỗi task có sửa code, tự chạy format bằng Ruff (`just format`).

## Verify

Sau khi sửa backend:

```bash
just format
just test
```

Nếu thay đổi liên quan DynamoDB:

```bash
just up
just check-db
```
