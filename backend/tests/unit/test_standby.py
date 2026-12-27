"""The site while its database is away."""

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app import standby


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setitem(standby._away, "until", 0.0)
    asked = []
    real, other = FastAPI(), FastAPI()
    real.add_exception_handler(OperationalError, standby.database_away)

    @real.api_route("/{rest:path}", methods=["GET", "POST"])
    async def ask(rest: str):
        asked.append(rest)
        if site.up:
            return {"from": "database"}
        raise OperationalError("SELECT 1", {}, Exception("Your account or project has exceeded the quota."))

    @other.get("/v1/catalogue/resources")
    async def found():
        return {"from": "file"}

    monkeypatch.setattr(standby, "_look_only", lambda: other)
    site = SimpleNamespace(up=True, asked=asked, client=TestClient(standby.Standby(real)))
    return site


def test_a_full_database_counts_as_away():
    from asyncpg.exceptions import TooManyConnectionsError
    from sqlalchemy.exc import TimeoutError as NoneFree

    from app.main import app

    assert all(app.exception_handlers.get(e) is standby.database_away for e in (NoneFree, TooManyConnectionsError))


def test_listings_come_from_the_file(site):
    assert site.client.get("/v1/catalogue/resources").json() == {"from": "database"}
    site.up = False
    assert site.client.get("/v1/catalogue/resources?q=a").json() == {"from": "file"}
    n = len(site.asked)
    assert site.client.get("/v1/catalogue/resources").json() == {"from": "file"} and len(site.asked) == n  # not asked again at once
    standby._away["until"] = 0.0
    site.up = True
    assert site.client.get("/v1/catalogue/resources").json() == {"from": "database"}


@pytest.mark.parametrize("path", ["intel/hosts/zhipuai/glm-5.3", "intel/free/api", "intel/conferences", "intel/papers/live", "catalogue/categories/voice"])
def test_what_needs_no_database(path):
    assert standby.WITHOUT.match(f"/v1/{path}") and not standby.WITHOUT.match(f"/v1/profiles/{path}")


@pytest.mark.parametrize(("method", "path"), [("GET", "/v1/profiles/me"), ("GET", "/v1/intel/news"), ("POST", "/v1/catalogue/resources"), ("GET", "/v1/catalogue/resources/only-in-the-database")])
def test_the_rest_says_that_it_is_away(site, method, path):
    site.up = False
    answer = site.client.request(method, path)
    assert answer.status_code == 503 and "look around" in answer.json()["detail"]
    assert "quota" not in answer.text and answer.headers["cache-control"] == "no-store"
