"""Where a host such as Vercel starts: the real server, or the look-only preview while there is no database."""

import os
from importlib import import_module

# Goes before the addresses that a database connected to the host sets by itself, which cannot be changed there.
if chosen := os.environ.get("MAIN_DATABASE_URL"):
    os.environ.update(DATABASE_URL=chosen, DATABASE_URL_UNPOOLED="")

from app.catalogue import archive  # noqa: E402 - the settings are read when it is imported
from app.standby import Standby  # noqa: E402

# Assigned here, in the open: the host reads this file for the name before it runs it.
app = import_module("app.main" if os.environ.get("DATABASE_URL") else "app.local.hosted").app
if os.environ.get("DATABASE_URL"):
    app = Standby(app)
archive.serve()  # look for newer listings while running
