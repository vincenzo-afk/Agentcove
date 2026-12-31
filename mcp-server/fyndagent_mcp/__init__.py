"""Fyndagent MCP server."""

import os

__version__ = "0.2.0"

# Settings made before the project was renamed keep working, the latest name first.
for _before in ("AGENTCOVE_", "IAP_", "OAN_"):
    for _name in [n for n in os.environ if n.startswith(_before)]:
        os.environ.setdefault("FYNDAGENT_" + _name[len(_before):], os.environ[_name])
