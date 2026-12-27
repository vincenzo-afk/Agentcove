import uuid
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI
from sqlalchemy.exc import DBAPIError, StatementError

from app.api.bad_input import NoZeroCharacters, unreadable
from app.api.shared import page_up_to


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


async def test_what_people_change_in_the_address_is_no_error():
    app = FastAPI()
    app.add_middleware(NoZeroCharacters)

    @app.get("/")
    async def echo(q: str = "", page: page_up_to(200) = 1):
        return [q, page]

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
        assert [(await c.get(u)).json() for u in ("/?q=a%00b&page=7", "/?page=99999", "/?page=-3", "/?page=x", "/")] == [["ab", 7], ["", 200], ["", 1], ["", 1], ["", 1]]


@pytest.mark.parametrize(("text", "status"), [("agents", 404), ("", 500)])
async def test_an_id_python_refuses(text, status):
    app = FastAPI()
    app.add_exception_handler(ValueError, unreadable)

    @app.get("/{id}")
    async def one(id: str):
        return uuid.UUID(text) if text else int("another mistake")

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://t") as c:
        assert (await c.get("/x")).status_code == status
