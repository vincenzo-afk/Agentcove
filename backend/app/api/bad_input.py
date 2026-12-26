"""Input the database cannot read: an id that is none, or a zero character in a text. That is the caller's mistake, not a failure of ours."""

from __future__ import annotations

import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import StatementError

log = logging.getLogger(__name__)


async def unreadable(request: Request, exc: StatementError) -> JSONResponse:
    """PostgreSQL puts everything of this kind in class 22. Anything else goes on and is a real failure."""
    if not str(getattr(exc.orig, "sqlstate", None) or "").startswith("22"):
        raise exc
    log.warning("unreadable input at %s: %s", request.scope.get("route") and request.scope["route"].path, type(exc).__name__)
    if request.path_params:
        return JSONResponse({"detail": "Nothing has this id."}, status_code=404)
    return JSONResponse({"detail": "This contains something we cannot read. Please check what you typed."}, status_code=422)
