"""Input the database cannot read: an id that is none, or a zero character in a text. That is the caller's mistake, not a failure of ours."""

from __future__ import annotations

import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import StatementError
from starlette.types import ASGIApp, Receive, Scope, Send

log = logging.getLogger(__name__)


async def unreadable(request: Request, exc: StatementError | ValueError) -> JSONResponse:
    """PostgreSQL puts everything of this kind in class 22, and Python has a sentence for an id that is none. Anything else goes on and is a real failure."""
    if not (str(getattr(getattr(exc, "orig", None), "sqlstate", None) or "").startswith("22") or str(exc) == "badly formed hexadecimal UUID string"):
        raise exc
    log.warning("unreadable input at %s: %s", request.scope.get("route") and request.scope["route"].path, type(exc).__name__)
    if request.path_params:
        return JSONResponse({"detail": "Nothing has this id."}, status_code=404)
    return JSONResponse({"detail": "This contains something we cannot read. Please check what you typed."}, status_code=422)


class NoZeroCharacters:
    """A zero character in a search is dropped: nobody can see it, and PostgreSQL has no text that holds one."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and b"%00" in scope["query_string"]:
            scope = {**scope, "query_string": scope["query_string"].replace(b"%00", b"")}
        await self.app(scope, receive, send)
