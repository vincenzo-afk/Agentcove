# The API with its search file inside, for a small host such as Render's free plan (512 MB, a tenth of a CPU). See docs/CLOUDFLARE.md.
FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 SERVERLESS=true REDIS_URL= MALLOC_ARENA_MAX=2
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python -m app.catalogue.archive && python -m compileall -q app
RUN useradd --system --uid 10001 --no-create-home agentcove
USER 10001
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.serve:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
