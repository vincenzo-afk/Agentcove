"""Wrong ids and zero characters get an answer, not a failure, from a real PostgreSQL. Skipped when there is none."""

from __future__ import annotations

import os
import uuid

import httpx
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine


@pytest.fixture
async def client():
    from app.core.config import get_settings

    engine = create_async_engine(get_settings().database_url)
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1 FROM catalogue_resources LIMIT 1"))
    except Exception as exc:  # noqa: BLE001
        if os.environ.get("CI"):
            raise
        pytest.skip(f"no database: {exc.__class__.__name__}")
    finally:
        await engine.dispose()
    from app.main import app

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://test") as c:
        yield c


@pytest.mark.parametrize(("path", "status"), [
    ("/v1/intel/releases/agents", 404), ("/v1/marketplace/listings/agents", 404), (f"/v1/intel/releases/{uuid.uuid4()}", 404),
    ("/v1/intel/releases/compare?a=gpu&b=gpu", 422), ("/v1/catalogue/suggest?q=a%00b", 422), ("/v1/profiles?q=a%00b", 422),
    ("/v1/intel/prompts?q=a%00b", 422), ("/v1/public/agents?capability=a%00b", 422)])
async def test_an_answer_for_what_cannot_be_read(client, path, status):
    got = await client.get(path)
    assert got.status_code == status, got.text
