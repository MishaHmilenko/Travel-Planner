# ── Docker ────────────────────────────────────────────────────────────────────

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

restart:
	docker compose restart app

logs:
	docker compose logs -f app

shell:
	docker compose exec app bash

ps:
	docker compose ps

# ── Database ──────────────────────────────────────────────────────────────────

migrate:
	docker compose exec app alembic upgrade head

## Usage: make migration name="add_user_table"
migration:
	docker compose exec app alembic revision --autogenerate -m "$(name)"

# ── Tests ─────────────────────────────────────────────────────────────────────
## Usage: make test
##        make test k=test_marks_as_visited

test:
	docker compose --profile test down
	docker compose --profile test run --rm $(if $(k),-e PYTEST_K=$(k),) test

## Usage: make test-local
##        make test-local k=test_marks_as_visited

test-local:
	pytest tests/ -v $(if $(k),-k $(k),)

# ── Local development ─────────────────────────────────────────────────────────

install:
	pip install -r requirements.txt -r requirements-test.txt

run:
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
