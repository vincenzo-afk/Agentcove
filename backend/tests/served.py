"""The real API with Clerk's answers replaced, for trying it the way other programs use it. Only for tests: python -m tests.served 8001"""

from __future__ import annotations

import os
import sys

import pytest

from tests.people import clerk_knows_everyone

if __name__ == "__main__":
    if not os.environ.get("CI"):
        sys.exit("This lets anyone in. It runs only where CI is set, against a database for tests.")
    clerk_knows_everyone(pytest.MonkeyPatch())
    import uvicorn

    uvicorn.run("app.main:app", host="127.0.0.1", port=int(sys.argv[1]))
