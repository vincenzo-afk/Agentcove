# The website and the API with its search file, for one small free host (512 MB, a tenth of a CPU). See docs/CLOUDFLARE.md.
FROM node:22-slim AS node
FROM python:3.12-slim AS api
RUN apt-get update && apt-get install -y --no-install-recommends nginx-light gettext-base && rm -rf /var/lib/apt/lists/*
WORKDIR /srv/api
ENV PYTHONUNBUFFERED=1 SERVERLESS=true REDIS_URL= MALLOC_ARENA_MAX=2 OWN_ADDRESS=127.0.0.1
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
RUN python -m app.catalogue.archive && python -m compileall -q app

FROM api
COPY --from=node /usr/local/bin/node /usr/local/bin/node
# Made by .github/workflows/cloudflare.yml, because building the website needs more memory than small hosts have.
ARG SITE=https://github.com/vincenzo-afk/Fyndagent/releases/download/site/site.tar.gz
RUN mkdir /srv/site && python -c "import sys,urllib.request,tarfile; tarfile.open(fileobj=urllib.request.urlopen(sys.argv[1]),mode='r|gz').extractall('/srv/site',filter='data')" "$SITE"
COPY infra/render/nginx.conf infra/render/start.sh infra/render/wake.sh /srv/
RUN useradd --system --uid 10001 --no-create-home fyndagent && chown -R fyndagent /srv/site/.next && chmod +x /srv/start.sh /srv/wake.sh
USER 10001
EXPOSE 8000
CMD ["/srv/start.sh"]
