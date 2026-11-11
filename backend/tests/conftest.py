"""Shared fixtures for the PHYSIO_NOVA backend test suite.

The suite is fully self-contained: it always runs against a throwaway SQLite
file and never touches PostgreSQL, regardless of what DATABASE_URL is set to in
the shell. Each test module gets a fresh schema + seed data, matching the
isolation the original per-script SQLite databases provided.
"""

from __future__ import annotations

import os
import pathlib

# ---------------------------------------------------------------------------
# Environment must be configured BEFORE app.core.config is imported: settings
# is an lru_cache'd singleton created at import time. conftest.py is imported
# before any test module, so this is the right place.
#
# DATABASE_URL is overwritten unconditionally on purpose — a test run must
# never be able to reach a real database.
# ---------------------------------------------------------------------------
_BACKEND_ROOT = pathlib.Path(__file__).resolve().parent.parent
_TEST_DB = _BACKEND_ROOT / "pytest_test.db"
_TEST_STORAGE = _BACKEND_ROOT / "pytest_storage"

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB}"
os.environ["STORAGE_LOCAL_ROOT"] = str(_TEST_STORAGE)

import httpx  # noqa: E402
import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.core.rate_limit import reset_rate_limits  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.connection import dispose_engine, get_engine, session_scope  # noqa: E402
from app.main import app as web_app  # noqa: E402
from app.seed import seed_all  # noqa: E402
import app.models  # noqa: E401,F401  — register every table on Base.metadata


def _remove_test_db() -> None:
    if _TEST_DB.exists():
        _TEST_DB.unlink()


@pytest_asyncio.fixture(scope="module")
async def seeded_db():
    """Create a fresh schema, seed reference data, then tear it down."""
    _remove_test_db()
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with session_scope() as db:
        seed_result = await seed_all(db)
    reset_rate_limits()
    yield seed_result
    await dispose_engine()
    _remove_test_db()


@pytest_asyncio.fixture(autouse=True)
async def _reset_rate_limits_per_test():
    """Rate limits are process-global; reset them around every test so a suite
    that deliberately exhausts a limit never leaks into the next test."""
    reset_rate_limits()
    yield
    reset_rate_limits()


@pytest_asyncio.fixture(scope="module")
async def client(seeded_db):
    """Shared client for a module.

    Scoped to the module (not the function) so cookies accumulate across the
    ordered tests inside a module, exactly as they did in the original
    single-session smoke scripts (e.g. login in one test, logout in a later one).
    """
    async with AsyncClient(
        transport=ASGITransport(app=web_app),
        base_url="http://testserver",
        timeout=30,
    ) as c:
        yield c


@pytest_asyncio.fixture(scope="module")
async def make_client(seeded_db):
    """Factory for additional short-lived clients (second user, replay, …)."""
    created: list[AsyncClient] = []

    async def _make() -> AsyncClient:
        c = AsyncClient(
            transport=ASGITransport(app=web_app),
            base_url="http://testserver",
            timeout=30,
        )
        await c.__aenter__()
        created.append(c)
        return c

    yield _make

    for c in created:
        await c.__aexit__(None, None, None)


def engine_reachable() -> bool:
    """True when the ai-engine service answers GET /health.

    The AI-related tests are split by this probe so the suite stays green
    either way: offline-contract tests skip when an engine is running,
    live-contract tests (tests/test_ai_engine_integration.py) skip when it is
    not. Import ``app.core.config`` first — the URL comes from settings.
    """
    from app.core.config import settings

    if not settings.AI_ENGINE_URL or settings.AI_ENGINE_URL == "disabled":
        return False
    try:
        resp = httpx.get(f"{settings.AI_ENGINE_URL.rstrip('/')}/health", timeout=2.0)
    except (httpx.HTTPError, OSError):
        return False
    return resp.status_code == 200


async def login(client: AsyncClient, email: str, password: str) -> httpx.Response:
    """Log in and return the response (cookies are stored on the client).

    Resets rate limits first, matching the original smoke scripts: bulk setup
    that performs several logins in one test must not trip the login limiter.
    (Tests that specifically assert on the limiter log in directly via
    ``client.post`` instead of this helper.)
    """
    reset_rate_limits()
    return await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
