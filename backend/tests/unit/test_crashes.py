"""Faults are kept without anything about the person who met them."""

from fastapi.testclient import TestClient

from app.core import crashes
from app.main import app


def test_nothing_private_is_kept():
    row = crashes.describe("browser", "TypeError: ada@example.org could not open https://x.dev/a?token=abc with eyJhbGciOiJI.abc.def at 20270101",
                           "at f (https://s.dev/_next/static/app.js?v=1:2:3)", "/explore?q=my+secret#x")
    assert row and row["path"] == "/explore"
    for private in ("ada@", "token", "eyJ", "20270101", "secret"):
        assert private not in str({**row, "key": ""}), private
    assert crashes.where("/u/ada/things") == "/u/…" and crashes.where("/pair/ABCD") == "/pair/…" and crashes.where("") == "/"


def test_the_same_fault_is_one_and_foreign_ones_are_none():
    a = crashes.describe("browser", "Error: order 12345 failed", "app.js", "/a")
    b = crashes.describe("browser", "Error: order 67890 failed", "app.js", "/b")
    assert a["key"] == b["key"] != crashes.describe("page", "Error: order 12345 failed", "app.js", "/a")["key"]
    for text, place in (("Script error.", ""), ("TypeError: x", "chrome-extension://abc/x.js"), ("TypeError: Failed to fetch", ""), ("  ", "")):
        assert crashes.describe("browser", text, place, "/") is None


def test_a_page_reports_and_only_operators_read(monkeypatch):
    kept = []

    async def keep(row):
        kept.append(row)

    monkeypatch.setattr(crashes, "keep", keep)
    c = TestClient(app)
    assert c.post("/v1/crashes", json={"message": "TypeError: x is undefined", "path": "/models?q=1"}).status_code == 204
    assert kept[0]["path"] == "/models" and kept[0]["kind"] == "browser"
    assert c.post("/v1/crashes", json={"kind": "server", "message": "x"}).status_code == 422
    assert c.get("/v1/crashes").status_code == 401 and c.delete("/v1/crashes/x").status_code == 401


async def test_writing_it_down_never_makes_things_worse(monkeypatch):
    seen = []

    async def keep(row):
        seen.append(row)
        raise OSError("no database")

    monkeypatch.setattr(crashes, "keep", keep)
    try:
        1 / 0  # noqa: B018
    except ZeroDivisionError as exc:
        await crashes.note("server", exc, "/v1/x")
    assert seen[0]["message"] == "ZeroDivisionError: division by zero" and "test_crashes.py" in seen[0]["place"]
