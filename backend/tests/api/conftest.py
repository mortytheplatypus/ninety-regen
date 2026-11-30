import pytest
from httpx import ASGITransport, AsyncClient

from app.db import get_conn
from app.main import app


@pytest.fixture
async def api(conn):
    """HTTP client whose requests all run on the test's rolled-back connection."""
    async def same_conn():
        yield conn

    app.dependency_overrides[get_conn] = same_conn
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
    app.dependency_overrides.clear()
