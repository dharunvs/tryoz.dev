"""Shared support for PostgreSQL-backed end-to-end tests."""

import os
from pathlib import Path
import subprocess
import sys

import pytest


PROJECT_ROOT = Path(__file__).resolve().parent.parent
COMPOSE_FILE = Path(__file__).with_name("docker-compose.e2e.yml")
TEST_DATABASE_URL = "postgresql+psycopg://tryoz:tryoz@localhost:55433/tryoz_e2e"

# Models resolve their vector width at import time.  Set this before pytest
# imports application modules so migrations and ORM mappings agree.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["EMBEDDING_DIMENSIONS"] = "3"
# Tests inject deterministic providers; never load local models or rerankers
# just because a developer's .env enables them.
os.environ["EMBEDDING_PROVIDER"] = "openai"
os.environ["RERANKER_ENABLED"] = "false"
os.environ["READ_ONLY"] = "false"


@pytest.fixture(scope="session")
def pgvector_database() -> str:
    """Start an isolated pgvector database and apply the real Alembic chain."""
    # A distinct project name prevents this disposable database from touching a
    # developer's normal `docker compose up postgres` container.
    compose = ["docker", "compose", "--project-name", "tryoz-e2e", "-f", str(COMPOSE_FILE)]
    try:
        subprocess.run(
            [*compose, "up", "--detach", "--wait"],
            cwd=PROJECT_ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        pytest.fail(f"Could not start the pgvector test database: {error}")

    try:
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=PROJECT_ROOT,
            env=os.environ.copy(),
            check=True,
            capture_output=True,
            text=True,
        )
        yield TEST_DATABASE_URL
    finally:
        subprocess.run(
            [*compose, "down", "--volumes"],
            cwd=PROJECT_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
