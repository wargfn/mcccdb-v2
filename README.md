# MCCCDB v2 — Marvel Champions Custom Content Deck Builder

Modern Python/Django + React/TypeScript rewrite of `mcccdb`.

## Stack
- **Backend (`backend/`):** Python 3.12 · Django 5 · `django-ninja` (OpenAPI v1) · `django-oauth-toolkit` (OAuth2 + PKCE) · `django-allauth` · PostgreSQL 16
- **Frontend (`frontend/`):** React 19 · TypeScript · Vite · Tailwind CSS v4 · `openapi-fetch` + `openapi-typescript`
- **Deployment:** Single-VPS Docker Compose (`db` + `backend` + `nginx` with Docker volume for `/media/cards/`)

## Local Development

### 1. Backend
```bash
cd backend
uv sync
uv run python manage.py migrate
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Import official card data (`marvelsdb-json-data`):
```bash
uv run python manage.py import_marvelsdb /path/to/marvelsdb-json-data
```

Import a Custom Content pack (auto-namespaced to creator):
```bash
uv run python manage.py import_marvelsdb /path/to/custom-pack --custom --creator <username> --status published
```

Run backend tests & linter:
```bash
uv run pytest
uv run ruff check .
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

Regenerate TypeScript API types after backend schema changes:
```bash
# With Django running on :8000:
npm run api:gen
```

## Production (Docker Compose)
```bash
cp .env.example .env
# Edit .env with production secrets
cd frontend && npm ci && npm run build && cd ..
docker compose up -d --build
```
