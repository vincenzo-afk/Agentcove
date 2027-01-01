"""Where faults of the site are reported and read."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import crashes
from app.core.dependencies import require_scope
from app.core.database import get_db
from app.models.crash import Crash

router = APIRouter(prefix="/crashes", tags=["crashes"])
DB = Annotated[AsyncSession, Depends(get_db)]
Operator = Annotated[dict, Depends(require_scope("catalogue:moderate"))]


class CrashIn(BaseModel):
    kind: Literal["browser", "page"] = "browser"
    message: Annotated[str, Field(max_length=2000)]
    place: Annotated[str, Field(max_length=2000)] = ""
    path: Annotated[str, Field(max_length=2000)] = "/"
    version: Annotated[str, Field(max_length=100)] = ""


@router.post("", status_code=status.HTTP_204_NO_CONTENT)
async def report(body: CrashIn) -> None:
    await crashes.keep(crashes.describe(body.kind, body.message, body.place, body.path, body.version))


@router.get("")
async def read(db: DB, _: Operator) -> dict[str, Any]:
    return {"items": await crashes.latest(db)}


@router.delete("/{key}", status_code=status.HTTP_204_NO_CONTENT)
async def mended(key: str, db: DB, _: Operator) -> None:
    await db.execute(delete(Crash).where(Crash.key == key))
    await db.commit()
