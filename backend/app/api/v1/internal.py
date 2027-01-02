"""What a host's own scheduler calls. Not part of the public API."""

from __future__ import annotations

import asyncio
import hmac

from fastapi import APIRouter, HTTPException, Request

from app.core.config import get_settings
from app.core.workers import run_due, run_workflows

router = APIRouter(prefix="/internal", include_in_schema=False)


_running: asyncio.Task[dict[str, str]] | None = None
ANSWER_SECONDS = 240  # the door in front of the server waits for 300


@router.get("/run-due")
async def due(request: Request) -> dict[str, str]:
    secret = get_settings().cron_secret
    if not secret or not hmac.compare_digest(request.headers.get("Authorization", "").encode(), f"Bearer {secret}".encode()):
        raise HTTPException(404, "Not Found")
    global _running
    if _running is None or _running.done():  # two timers at once would only slow each other down
        _running = asyncio.create_task(run_due())
    done, _ = await asyncio.wait({_running}, timeout=ANSWER_SECONDS)
    return _running.result() if done else {"state": "goes on"}


class RunWorkflowsAfterwards:
    """Without loops a new workflow would wait for the next scheduled run, so it starts once the answer is out."""

    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        await self.app(scope, receive, send)
        if scope["type"] == "http" and scope["method"] == "POST" and scope["path"].startswith("/v1/workflows") and get_settings().serverless:
            from app.core.database import get_session_factory

            await run_workflows(get_session_factory())
