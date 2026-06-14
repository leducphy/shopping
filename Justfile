set dotenv-load := true

app-port := env_var_or_default("APP_PORT", "8002")
docker-context := env_var_or_default("DOCKER_CONTEXT", "orbstack")

default:
    @just --list

sync:
    uv sync

dev: docker-up
    uv run uvicorn app.main:app --reload --port {{app-port}}

run:
    uv run uvicorn app.main:app --reload --port {{app-port}}

app: run

test:
    uv run pytest

format:
    uv run ruff format .

check-db:
    uv run python -m scripts.check_connection

seed:
    uv run python -m scripts.create_tables

up: docker-up

docker-up:
    env DOCKER_HOST= docker --context {{docker-context}} compose up -d

down: docker-down

docker-down:
    env DOCKER_HOST= docker --context {{docker-context}} compose down

logs: docker-logs

docker-logs:
    env DOCKER_HOST= docker --context {{docker-context}} compose logs -f

ps: docker-ps

docker-ps:
    env DOCKER_HOST= docker --context {{docker-context}} compose ps
