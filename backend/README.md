# Qualtrion Backend

FastAPI + PostgreSQL backend for the Qualtrion manufacturing quality
dashboard. Mirrors the domains used by the frontend mock data
(`frontend/pixel-perfect-magic-785/src/lib/qualtrion-data.ts`): plants,
lines, shifts, machines, cameras, products, batches, inspections,
dimensions, defects, quality gates, CAPA, tools/gauges, suppliers, AI
models, alerts and an audit trail — with role-based auth for
`admin` / `manager` / `inspector` / `operator`.

## 1. Prerequisites

- Python 3.11+
- PostgreSQL running locally, with a user whose password is `1234`
  (matches the default `DATABASE_URL` below).

Create the database:

```sh
psql -U postgres -c "CREATE DATABASE qualtrion;"
```

If your `postgres` role doesn't already use password `1234`:

```sh
psql -U postgres -c "ALTER USER postgres WITH PASSWORD '1234';"
```

## 2. Setup

```sh
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux

pip install -r requirements.txt
copy .env.example .env        # Windows: copy, macOS/Linux: cp
```

`.env` defaults to:

```
DATABASE_URL=postgresql+psycopg2://postgres:1234@localhost:5432/qualtrion
SECRET_KEY=qualtrion-super-secret-key-change-me
ACCESS_TOKEN_EXPIRE_MINUTES=480
CORS_ORIGINS=http://localhost:8080,http://localhost:3000
```

Adjust `DATABASE_URL` if your Postgres user/host/port differ.

## 3. Run

```sh
uvicorn app.main:app --reload --port 8000
```

Tables are created automatically on startup (`Base.metadata.create_all`).
Interactive API docs: http://localhost:8000/docs

## 4. Seed demo data

Populates plants/lines, demo users for every role, products, machines,
cameras, quality gates, tools, suppliers, a week of inspections/defects,
CAPA records, AI model versions and alerts.

```sh
python -m app.seed
```

Demo logins (password `qualtrion-demo` for all):

| Role       | Email                        |
|------------|-------------------------------|
| admin      | admin@qualtrion.io            |
| manager    | ramesh.kumar@qualtrion.io     |
| inspector  | sujatha@qualtrion.io          |
| operator   | mahesh.babu@qualtrion.io      |

## 5. Auth

`POST /api/auth/login` accepts `application/x-www-form-urlencoded`
(`username`, `password` — standard OAuth2 password flow, works directly
from the Swagger UI "Authorize" button). `POST /api/auth/login-json`
accepts the same credentials as JSON (`{"email": "...", "password":
"..."}`) if that's easier to call from the frontend.

Both return `{ access_token, token_type, user }`. Send
`Authorization: Bearer <access_token>` on subsequent requests.
`GET /api/auth/me` returns the current user.

## 6. Project layout

```
app/
  main.py        FastAPI app, CORS, router registration
  config.py      Settings (reads .env)
  database.py    SQLAlchemy engine/session
  models.py      ORM models for every domain
  schemas.py     Pydantic request/response models
  security.py    Password hashing, JWT, role-based dependencies
  audit.py       Audit log helper used by write endpoints
  seed.py        Demo data matching the frontend mocks
  routers/
    auth.py, users.py, plants.py, production.py, inspections.py,
    defects.py, quality_gates.py, capa.py, tools.py, suppliers.py,
    ai_models.py, alerts.py, audit.py, dashboard.py
```

`routers/dashboard.py` holds the aggregate endpoints the frontend
dashboards need (inspection trend, plant performance, user activity,
recent logins, summary counters) computed live from the relational
data instead of being hardcoded.
