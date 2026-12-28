.PHONY: lint format test db-up db-down migrate seed api ui

lint:
	uv run ruff check . && uv run ruff format --check .

format:
	uv run ruff check . --fix && uv run ruff format .

test:
	uv run pytest -q

db-up:
	docker compose up -d db

db-down:
	docker compose down

migrate:
	uv run alembic upgrade head

seed:
	uv run python -m shopping_assistant.db.seed

api:
	uv run uvicorn shopping_assistant.api.main:app --reload --port 8080

ui:
	uv run streamlit run src/shopping_assistant/ui/streamlit_app.py