#!/bin/sh
# Starts the API, the website and the door in front of them. If one of them ends, so does the container, and the host starts it again.
set -eu
export SITE_SECRET="${OAN_SITE_SECRET:?}" PORT="${PORT:-8000}"
SITE_HOST=$(echo "${SITE_URL:?}" | sed -E 's#^https?://([^/]+).*#\1#')
export SITE_HOST
envsubst '$PORT $SITE_SECRET $SITE_HOST' < /srv/nginx.conf > /tmp/nginx.conf
(cd /srv/api && exec uvicorn app.serve:app --host 127.0.0.1 --port 8001 --no-access-log --timeout-keep-alive 75) & api=$!
# The website's server gets only what it needs, and may not grow over the memory there is.
(cd /srv/site && exec env -i PATH="$PATH" HOME=/tmp NODE_ENV=production NODE_OPTIONS=--max-old-space-size=144 HOSTNAME=127.0.0.1 PORT=3000 node server.js) & site=$!
nginx -c /tmp/nginx.conf -g 'daemon off;' & door=$!
/srv/wake.sh & wake=$!
while kill -0 $api 2>/dev/null && kill -0 $site 2>/dev/null && kill -0 $door 2>/dev/null; do sleep 5; done
echo "a part has ended; stopping" >&2
kill $api $site $door $wake 2>/dev/null || true
exit 1
