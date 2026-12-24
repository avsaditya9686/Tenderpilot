FROM node:24-bookworm-slim AS web
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm test && npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY ops/api.lock /tmp/api.lock
RUN pip install --no-cache-dir -r /tmp/api.lock
COPY backend/main.py backend/models.py backend/schemas.py backend/database.py backend/init_db.py backend/
COPY ops/serve.py serve.py
COPY --from=web /ui/dist/ ui/
USER 10001:10001
EXPOSE 8000
CMD ["sh","-ec","python -m backend.init_db && exec uvicorn serve:app --host 0.0.0.0 --port 8000"]
