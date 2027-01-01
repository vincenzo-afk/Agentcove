"""Faults of the site, collected without anything about the person who met them.

A browser reports what broke in a page, the website's server what broke while drawing one, and the API what it did not
expect. The same fault is one row with a count. Addresses lose what was typed into them, and texts their e-mail
addresses, keys and numbers, before anything is kept.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
import re
import traceback
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert

from app.models.crash import Crash

log = logging.getLogger(__name__)
MOST = 500  # different faults that are kept
DAYS = 30
# Not ours: what extensions put into pages, and a connection that ended.
FOREIGN = re.compile(r"extension://|^Script error\.?$|ResizeObserver loop|^(AbortError|TypeError: (Failed to fetch|Load failed|NetworkError))", re.I)
_PRIVATE = ((re.compile(r"[^\s@/]+@[^\s@/]+\.\w+"), "(mail)"), (re.compile(r"(https?://[^\s?#\"')]+)[?#][^\s\"')]*"), r"\1"),
            (re.compile(r"\b(?=\w*\d)[\w-]{20,}\b|\beyJ[\w.-]+"), "(key)"), (re.compile(r"\d{4,}"), "(number)"))


def clean(text: object, most: int) -> str:
    said = str(text or "").replace("\x00", "")[:4000]
    for what, instead in _PRIVATE:
        said = what.sub(instead, said)
    return " ".join(said.split())[:most]


def where(path: object) -> str:
    """The page, without what was searched and without whose it is."""
    bare = re.split(r"[?#]", str(path or "/"))[0]
    return clean(re.sub(r"^/(u|pair|account|p)/.+", r"/\1/…", bare), 200) or "/"


def describe(kind: str, message: object, place: object, path: object, version: object = "") -> dict[str, Any] | None:
    if not str(message or "").strip() or FOREIGN.search(str(message)) or FOREIGN.search(str(place or "")):
        return None
    row = {"kind": kind, "message": clean(message, 300), "place": clean(place, 300), "path": where(path), "version": clean(version, 40)}
    return {"key": hashlib.sha256("\n".join((kind, row["message"], row["place"])).encode()).hexdigest(), **row}


async def keep(row: dict[str, Any] | None) -> None:
    if row is None:
        return
    from app.core.database import get_session_factory

    now = datetime.now(UTC)
    async with get_session_factory()() as db:
        known = (await db.execute(select(Crash.key).where(Crash.key == row["key"]))).first()
        if not known and (await db.execute(select(func.count()).select_from(Crash))).scalar_one() >= MOST:
            return  # somebody is making them up, or everything is broken: either way these are enough to read
        new = insert(Crash).values(**row, count=1, first_at=now, last_at=now)
        await db.execute(new.on_conflict_do_update(index_elements=[Crash.key], set_={"count": Crash.count + 1, "last_at": now, "path": row["path"], "version": row["version"]}))
        await db.commit()


async def note(kind: str, exc: BaseException, path: str) -> None:
    """A fault of the server itself. Writing it down never makes things worse."""
    frames = traceback.extract_tb(exc.__traceback__)
    ours = [f for f in frames if "site-packages" not in f.filename] or frames
    place = f"{re.split(r'[\\/]app[\\/]', ours[-1].filename)[-1]}:{ours[-1].lineno} {ours[-1].name}" if ours else ""
    try:
        # Only the kind of the fault for the database's own, whose text holds the values of the question.
        said = type(exc).__name__ if type(exc).__module__.startswith(("sqlalchemy", "asyncpg")) else f"{type(exc).__name__}: {exc}"
        await asyncio.wait_for(keep(describe(kind, said, place, path)), 5)
    except Exception as failed:
        log.warning("A fault could not be written down: %s", type(failed).__name__)


async def latest(db: Any, limit: int = 100) -> list[dict[str, Any]]:
    rows = (await db.execute(select(Crash).order_by(Crash.last_at.desc()).limit(limit))).scalars().all()
    return [{**{k: getattr(r, k) for k in ("key", "kind", "message", "place", "path", "version", "count")},
             "first_at": r.first_at.isoformat(), "last_at": r.last_at.isoformat()} for r in rows]


async def forget(db: Any) -> None:
    await db.execute(delete(Crash).where(Crash.last_at < datetime.now(UTC) - timedelta(days=DAYS)))
