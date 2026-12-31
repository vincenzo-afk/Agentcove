#!/bin/sh
# Render puts a free service to sleep after 15 minutes without a request from outside. This one asks for its own public address
# every five minutes, so that never happens while it runs. Should it stop anyway, the Worker's timer (frontend/cloudflare) wakes it.
# To let it sleep, set KEEP_AWAKE=false on the service.
[ "${KEEP_AWAKE:-true}" = true ] && [ -n "${RENDER_EXTERNAL_URL:-}" ] || exit 0
while sleep "${WAKE_EVERY:-300}"; do
  python -c 'import sys, urllib.request; urllib.request.urlopen(sys.argv[1] + "/well", timeout=60).close()' "$RENDER_EXTERNAL_URL" 2>/dev/null || echo "wake: no answer" >&2
done
