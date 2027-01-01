"""What the site does while its database cannot be reached, be it down or past what its plan allows.

The listings are in a file beside the server, so looking around goes on without a database. Everything else says that it
is away with 503: the website then keeps showing what it had, instead of replacing it with an empty page.
"""

from __future__ import annotations

import logging
import re
import time
from importlib import import_module

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from starlette.types import ASGIApp, Message, Receive, Scope, Send

log = logging.getLogger(__name__)
AWAY = {"detail": "Accounts, profiles and messages are away for the moment. You can still look around; please try again later."}
MARK = b"x-database-away"
AGAIN = 60.0  # seconds before the database is tried again
# Answered from the file and from lists read on the web. The rest of the look-only server would be empty here.
WITHOUT = re.compile(r"/v1/(catalogue/(categories|resources|live)(/[^/]+)?|intel/(hosts(/.+)?|rent|conferences|free(/.*)?|(papers|news)/live))/?$")
_away = {"until": 0.0}


FULL = {"detail": "Many people are here right now. Try again in a moment."}


async def database_full(request: Request, exc: Exception) -> JSONResponse:
    """All connections were in use for too long. That says nothing about the next request, so the database still counts as there."""
    log.warning("no free connection to the database for %s", request.url.path)
    return JSONResponse(FULL, 503, headers={MARK.decode(): "1", "X-Full": "1", "Retry-After": "30", "Cache-Control": "no-store"})


async def database_away(request: Request, exc: Exception) -> JSONResponse:
    if time.monotonic() >= _away["until"]:
        log.error("the database is away: %s", str(getattr(exc, "orig", None) or exc)[:200])
    _away["until"] = time.monotonic() + AGAIN
    return JSONResponse(AWAY, 503, headers={MARK.decode(): "1", "Retry-After": "600", "Cache-Control": "no-store"})


def _look_only() -> ASGIApp:
    from app.catalogue import archive

    app = import_module("app.local.hosted").app
    archive.with_own()  # there is no store with our own entries here
    return app


class Standby:
    """In front of the real server. Asks the look-only one when the real one says that its database is away."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.other: ASGIApp | None = None

    async def _without(self, scope: Scope, receive: Receive, send: Send) -> None:
        if self.other is None:
            self.other = await run_in_threadpool(_look_only)
        missing = False

        async def pass_on(message: Message) -> None:
            nonlocal missing
            if message["type"] == "http.response.start" and message["status"] in (404, 500):
                missing = True  # it may well be in the database
                await JSONResponse(AWAY, 503, headers={"Retry-After": "600", "Cache-Control": "no-store"})(scope, receive, send)
            if not missing:
                await send(message)

        await self.other(scope, receive, pass_on)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] not in ("GET", "HEAD") or not WITHOUT.match(scope["path"]):
            await self.app(scope, receive, send)
            return
        away = time.monotonic() < _away["until"]

        async def watch(message: Message) -> None:
            nonlocal away
            if message["type"] == "http.response.start" and any(k.lower() == MARK for k, _ in message["headers"]):
                away = True
            if not away:
                await send(message)

        if not away:
            await self.app(scope, receive, watch)
        if away:
            await self._without(scope, receive, send)
