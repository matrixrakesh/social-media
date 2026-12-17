# PulseCircle Installation & Setup Guide

Step-by-step instructions to set up and run the **PulseCircle** social media platform locally.

## 1. Prerequisites

Install the following before starting:
- **Python 3.12+** and `python3-venv`
- **Node.js 20 LTS+** and **npm**
- **PostgreSQL 16** (local service or via Docker Compose)
- **Redis 7+** (optional; local/test defaults fall back to `InMemoryChannelLayer` when `REDIS_URL` is blank)
- **Git**

---

## 2. Clone the Repository

```bash
git clone <your-repository-url>
cd social-media
```

---

## 3. Configure Environment Variables

Copy the example templates at the root and in `frontend/`:

```bash
cp .env.example .env
cp frontend/.env.example frontend/.env.local
```

Key root `.env` variables:
- `DJANGO_SETTINGS_MODULE=config.settings.local`
- `DJANGO_SECRET_KEY=<change-for-non-dev>`
- `DJANGO_DEBUG=True`
- `DB_NAME=social_media_db`
- `DB_USER=social_user`
- `DB_PASSWORD=social_dev_password`
- `DB_HOST=127.0.0.1`
- `DB_PORT=5432`
- `CORS_ALLOWED_ORIGINS=http://localhost:5174,http://127.0.0.1:5174,http://localhost:5173,http://127.0.0.1:5173`

> **Important (`frontend/.env.local`):** Keep `VITE_API_BASE_URL=/api/v1`. Vite proxies `/api`, `/media`, and `/ws` to `http://127.0.0.1:8000` so `SameSite=Lax` HTTP-only refresh cookies work on `http://localhost:5174/` without cross-origin cookie rejection.

---

## 4. Database Setup (PostgreSQL 16)

### Option A — Local PostgreSQL

Create the database role and schema matching `.env`:

```bash
sudo -u postgres psql -c "CREATE USER social_user WITH PASSWORD 'social_dev_password';"
sudo -u postgres psql -c "CREATE DATABASE social_media_db OWNER social_user;"
sudo -u postgres psql -c "ALTER USER social_user CREATEDB;"
```

(`CREATEDB` allows `pytest` to create and tear down the test database.)

### Option B — Docker Compose (PostgreSQL + Redis)

```bash
docker compose up -d db redis
```

---

## 5. Backend Setup (Django + Channels / Daphne)

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\activate

python -m pip install --upgrade pip
pip install -r backend/requirements.txt

python backend/manage.py migrate
```

### Seed Sample Data (Recommended)

Populate demo users (including dummy avatars & cover images), friendships, posts, media, comments, reactions, chats, and notifications:

```bash
python backend/manage.py seed_demo
```

Seeded accounts:
- **Standard demo users** (password `DemoPass123!`): `alice@pulsecircle.local`, `bob@pulsecircle.local`, `david@pulsecircle.local`, `emma@pulsecircle.local`, `frank@pulsecircle.local`
- **Admin / superuser** (password `ModPass123!`): `claire@pulsecircle.local`

To create an additional admin manually:

```bash
python backend/manage.py createsuperuser
```

### Start the Backend ASGI Server

Run Daphne from `backend/` so both REST endpoints and WebSocket `/ws/` routes work:

```bash
cd backend
../.venv/bin/daphne -b 127.0.0.1 -p 8000 config.asgi:application
```

---

## 6. Frontend Setup (React 18 + Vite)

Open a second terminal:

```bash
cd frontend
npm install
npm run dev -- --host --port 5174
```

---

## 7. Application URLs

- **Frontend App:** `http://localhost:5174/`
- **Backend API Root:** `http://127.0.0.1:8000/api/v1/`
- **OpenAPI Swagger UI:** `http://127.0.0.1:8000/api/docs/`
- **Health Check:** `http://127.0.0.1:8000/api/v1/health/`
- **Django Admin:** `http://127.0.0.1:8000/admin/`

---

## 8. Running Tests & Checks

### Backend Checks & Coverage

```bash
.venv/bin/python backend/manage.py check
cd backend
../.venv/bin/coverage run -m pytest
../.venv/bin/coverage report --fail-under=80
```

### Frontend Lint, Tests & Production Build

```bash
cd frontend
npm run lint
npm test
npm run build
```

---

## 9. Troubleshooting

- **Logged out immediately after refresh:** Verify you are visiting `http://localhost:5174/` and `frontend/.env.local` has `VITE_API_BASE_URL=/api/v1` (not `http://127.0.0.1:8000/api/v1`), then restart Vite.
- **Database connection refused:** Ensure PostgreSQL is running on port `5432` and `DB_USER` / `DB_PASSWORD` / `DB_NAME` match `.env`.
- **Port already in use (`8000` or `5174`):** Stop existing `daphne` or `vite` processes before restarting.
- **WebSockets fail to connect:** Make sure the backend is started with `daphne` (`config.asgi:application`) rather than WSGI-only `gunicorn`.
