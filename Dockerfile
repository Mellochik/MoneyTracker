# syntax=docker/dockerfile:1

# ---- Стадия 1: сборка фронтенда ----
FROM node:22-alpine AS frontend-build
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---- Стадия 2: рантайм (бэкенд + собранный фронтенд) ----
FROM python:3.13-slim AS runtime

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV UV_LINK_MODE=copy \
    MONEY_DB_PATH=/data/money.db \
    MONEY_ATTACHMENTS_DIR=/data/attachments \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Зависимости бэкенда из lock-файла (без самого проекта)
COPY backend/pyproject.toml backend/uv.lock ./backend/
RUN cd backend && uv sync --frozen --no-dev --no-install-project

# Код приложения и сборка фронтенда (бэкенд раздаёт её из /app/frontend/dist)
COPY backend/app ./backend/app
COPY --from=frontend-build /build/dist ./frontend/dist

RUN mkdir -p /data

EXPOSE 8000
VOLUME /data

WORKDIR /app/backend
CMD ["/app/backend/.venv/bin/fastapi", "run", "app/main.py", "--host", "0.0.0.0", "--port", "8000"]
