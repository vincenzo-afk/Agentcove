# The API for Cloudflare Containers, with its search file inside. See docs/CLOUDFLARE.md.
FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONUNBUFFERED=1 SERVERLESS=true REDIS_URL= ADDRESS_HEADER=X-Agentcove-Address
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python -m app.catalogue.archive && python -m compileall -q app
RUN useradd --system --uid 10001 --no-create-home agentcove
USER 10001
EXPOSE 8000
CMD ["uvicorn", "app.serve:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
