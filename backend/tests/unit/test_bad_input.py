from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.exc import DBAPIError, StatementError

from app.api.bad_input import unreadable


@pytest.mark.parametrize(("path", "state", "status"), [("/a/x", "22P02", 404), ("/b", "22021", 422), ("/b", "42P01", 500), ("/b", None, 500)])
async def test_only_what_the_caller_got_wrong_is_excused(path, state, status):
    app = FastAPI()
    app.add_exception_handler(StatementError, unreadable)

    async def fail():
        raise DBAPIError("SELECT 1", {}, SimpleNamespace(sqlstate=state))

    app.get("/a/{id}")(fail)
    app.get("/b")(fail)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://t") as c:
        got = await c.get(path)
    assert got.status_code == status and "SELECT" not in got.text
