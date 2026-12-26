"""Answers that are the same for everyone, which the caches near the visitors may keep for a few minutes."""

from typing import Annotated, Any

from fastapi import Depends, Query, Response
from pydantic import BeforeValidator


async def shared(response: Response) -> None:
    """Kept for five minutes, and shown for up to a day while the next one is fetched. Errors are never kept:
    they are answers of their own, without these headers."""
    response.headers["Cache-Control"] = "public, max-age=0, s-maxage=300, stale-while-revalidate=86400"
    response.headers["Vary"] = "Origin"


SHARED = [Depends(shared)]


def page_up_to(most: int) -> Any:
    """The number of a page. People change it in the address by hand, so a number too high or no number at all is no error."""

    def near(value: Any) -> int:
        try:
            return min(max(int(value), 1), most)
        except (TypeError, ValueError):
            return 1

    return Annotated[int, BeforeValidator(near), Query(ge=1, le=most)]
