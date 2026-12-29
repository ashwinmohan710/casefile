FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ .
RUN npm run build

FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY casefile/ casefile/
COPY --from=web /web/dist web/dist
EXPOSE 8097
CMD ["sh", "-c", "python -m casefile.ingest && uvicorn casefile.server:app --host 0.0.0.0 --port 8097"]
