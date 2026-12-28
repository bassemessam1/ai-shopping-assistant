import os
from pathlib import Path

from sqlalchemy.engine import make_url

# --- Environment must be set BEFORE anything from shopping_assistant is imported,
# --- because the settings and the DB engine are cached on first use.
os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://shop:shop@localhost:5432/shop_test"
)
os.environ["OPENAI_API_KEY"] = (
    "sk-test-not-real"  # assignment, not setdefault: a real key must never leak in
)
os.environ["LANGSMITH_TRACING"] = "false"

if not make_url(os.environ["DATABASE_URL"]).database.endswith("_test"):
    raise RuntimeError("Refusing to run tests against a database whose name doesn't end in _test")

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session", autouse=True)
def _migrated_database():
    """Create the schema once per test run, by running the real migrations."""
    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "migrations"))
    command.upgrade(cfg, "head")
    yield
    from shopping_assistant.db.session import get_engine

    get_engine().dispose()


@pytest.fixture(autouse=True)
def _fresh_data():
    """Before every test: truncate and reload the seed, so tests can't affect each other."""
    from shopping_assistant.db.seed import seed

    seed()
