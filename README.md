# Battron Service Platform — Backend

FastAPI backend for the Battron battery-repair job-card system. Implements the
frontend API contract under **`/api/v1`**.

## Stack

- Python 3.11+ · FastAPI · Uvicorn
- SQLAlchemy 2.0 (typed, declarative)
- MySQL 8 / MariaDB via PyMySQL
- Pydantic v2 + pydantic-settings
- JWT bearer auth (python-jose) · passlib[bcrypt]

> **Migrations:** Alembic is **not** used. Create the database and tables manually
> from `battron_ddl.sql`.

## Project layout

```
app/
  main.py                 # FastAPI app, CORS, /health, /api/v1 router
  core/                   # config, db, security, exceptions
  models/                 # SQLAlchemy models (normalized tables per DDL)
  schemas/api/            # Frontend contract (JobCard, ScoreResult, Lead, …)
  routers/                # auth, meta, jobs, leads
  services/               # scoring, job_calc, job_service, score_presenter
  seed/                   # chip_options + admin bootstrap
tests/
battron_ddl.sql           # authoritative schema — run manually
```

## 1. Install

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows
python -m pip install -r requirements.txt
```

## 2. Configure

```bash
copy .env.example .env
```

Edit `.env`: `DATABASE_URL`, `JWT_SECRET`, `BOOTSTRAP_ADMIN_*`.

## 3. Create the database

```sql
CREATE DATABASE battron CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

```bash
mysql -u root -p battron < battron_ddl.sql
```

The ORM models map **exactly** to `battron_ddl.sql` — normalized tables only
(`users`, `jobs`, `chip_options`, `job_chips`, `job_parts`, `job_cell_readings`,
`job_score_history`). No extra JSON payload or draft tables.

## 4. Seed

```bash
python -m app.seed
```

## 5. Run

```bash
uvicorn app.main:app --reload
```

- Health: `GET http://127.0.0.1:8000/health`
- Docs: `http://127.0.0.1:8000/docs`
- Base URL: `http://127.0.0.1:8000/api/v1`

### Auth

```bash
# Register (new technician)
curl -X POST http://127.0.0.1:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"name\":\"Amit Kumar\",\"email\":\"amit@example.com\",\"password\":\"secret12345\"}"

curl -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"admin@battron.local\",\"password\":\"admin12345\"}"
```

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/auth/register` | JSON `{name, email, password}` → new technician + token |
| POST | `/api/v1/auth/login` | JSON `{email, password}` → token + user |
| POST | `/api/v1/auth/logout` | 204 (client drops token) |
| GET | `/api/v1/auth/me` | Current user + `logged_in_at` |

### Jobs & leads

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/v1/jobs` | New job card → current draft |
| GET/PUT/DELETE | `/api/v1/jobs/current` | Autosave draft |
| GET | `/api/v1/jobs` | Paginated leads list + stats |
| GET/PUT/DELETE | `/api/v1/jobs/{jcno}` | Load / save / delete |
| GET | `/api/v1/jobs/{jcno}/score` | Battron score |
| POST | `/api/v1/jobs/score/preview` | Live score preview |
| GET | `/api/v1/jobs/{jcno}/share/job` | WhatsApp share text |
| GET | `/api/v1/jobs/{jcno}/share/score` | Score share text |
| GET | `/api/v1/leads` | Dashboard list + stats |
| GET | `/api/v1/meta/options` | Dropdown vocab + chips |

All job/leads routes require `Authorization: Bearer <token>`.

## 6. Tests

```bash
python -m pytest
```

Scoring + JobCard recalc tests run without a live database.

## Scoring

`app/services/scoring.py` — pure `derive_and_score()`. On every job save the
backend recalculates readonly `JobFields` strings and persists derived columns +
appends `job_score_history`.
