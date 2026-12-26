"""Answers that are the same for everyone, which the caches near the visitors may keep for a few minutes."""

from fastapi import Depends, Response


async def shared(response: Response) -> None:
    """Kept for five minutes, and shown for up to a day while the next one is fetched. Errors are never kept:
    they are answers of their own, without these headers."""
    response.headers["Cache-Control"] = "public, max-age=0, s-maxage=300, stale-while-revalidate=86400"
    response.headers["Vary"] = "Origin"


SHARED = [Depends(shared)]
