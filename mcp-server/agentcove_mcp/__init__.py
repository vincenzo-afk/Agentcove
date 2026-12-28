"""Agentcove MCP server."""

import os

__version__ = "0.2.0"

# Settings made before the project was renamed keep working, the latest name first.
for _name in sorted(n for n in os.environ if n.startswith(("IAP_", "OAN_"))):
    os.environ.setdefault("AGENTCOVE_" + _name[4:], os.environ[_name])
