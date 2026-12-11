# AI Placement Intelligence — Never Miss a Placement Deadline

A full-stack, AI-powered placement assistant built around a **Forward-and-Forget** workflow. Students forward placement notifications via Telegram, connect Gmail via OAuth, or submit LinkedIn/WhatsApp/public job URLs on the website. The system extracts structured job requirements using Anthropic Claude, merges duplicate posts while flagging conflicting deadlines, evaluates eligibility deterministically in Python, tracks applications, and dispatches 48-hour, 6-hour, and custom deadline reminders via Celery & Redis.

## Architecture & Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS v4, React Router, Lucide Icons
- **Backend:** Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic
- **AI Extraction:** Anthropic Claude API (`anthropic` SDK) with strict JSON schema & clearly labeled fallback parser when API credentials are absent
- **Database:** PostgreSQL (production/Docker) with SQLAlchemy ORM & Alembic migrations (`0001_initial_schema.py`)
- **Background Jobs:** Celery + Redis (worker + beat scheduler for deadline reminders & periodic Gmail sync)
- **Integrations:** Telegram Bot API (`/api/integrations/telegram/webhook` & account linking) + Gmail OAuth2 (`gmail.readonly` with Fernet-encrypted token storage)
- **Deployment:** Docker & Docker Compose

## Database Tables

1. `users`
2. `student_profiles`
3. `opportunities`
4. `opportunity_sources`
5. `eligibility_results`
6. `applications`
7. `saved_opportunities`
8. `reminders`
9. `notifications`
10. `integrations`

## Quick Start (Docker Compose)

1. Copy `.env.example` to `.env` and fill in your secrets (`SECRET_KEY`, `ENCRYPTION_KEY`, `ANTHROPIC_API_KEY`, `TELEGRAM_BOT_TOKEN`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`):
   ```bash
   cp .env.example .env
   ```
2. Launch all 6 services (`postgres`, `redis`, `backend`, `celery-worker`, `celery-beat`, `frontend`):
   ```bash
   docker compose up --build
   ```
3. Open the web app at `http://localhost:3000` and API docs at `http://localhost:8000/docs`.

## Global Deployment (Render + Vercel)

### Backend + PostgreSQL on Render
This repo includes [`render.yaml`](render.yaml) (Render Blueprint) which provisions:
- `placement-db` (Managed PostgreSQL)
- `ai-placement-intelligence-api` (FastAPI + Alembic migrations + in-app reminder scheduler)
- `ai-placement-intelligence-web` (optional Render Static Site)

1. In Render Dashboard, click **New + -> Blueprint** and connect `vigneshreddy16/ai-placement-intelligence`.
2. Copy the deployed backend URL (e.g., `https://ai-placement-intelligence-api.onrender.com`).

### Frontend on Vercel
This repo includes [`frontend/vercel.json`](frontend/vercel.json) for SPA client-side routing:
1. Import `vigneshreddy16/ai-placement-intelligence` in Vercel with **Root Directory** set to `frontend`.
2. Set environment variable `VITE_API_BASE_URL=https://ai-placement-intelligence-api.onrender.com/api`.
3. Update `CORS_ORIGINS` and `FRONTEND_URL` on Render to your `https://<your-app>.vercel.app` URL.

## Local Development (Without Docker)

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Optional local Telegram long-polling runner (when not using an HTTPS webhook):
```bash
cd backend
python -m app.workers.telegram_polling
```

Run backend tests:
```bash
cd backend
pytest -v
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

Build & run frontend tests:
```bash
cd frontend
npm run build
npm test
```

## Seeded Demo Accounts

When `DEMO_SEED_ON_STARTUP=true` and the database is empty, clearly labeled demo records (`is_demo=true`) and two demo accounts are seeded:
- **Student:** `student@placementdemo.com` / `StudentDemo@123`
- **Admin:** `admin@placementdemo.com` / `AdminDemo@123`

## Security Highlights

- Bcrypt password hashing & JWT bearer authentication
- Fernet symmetric encryption for stored Gmail OAuth access & refresh tokens
- SSRF validation blocking localhost/private/reserved IPs when fetching public URLs
- Rate limiting middleware on global & authentication routes
- Private student message isolation on `opportunity_sources` (`is_private=true`)
- Manual WhatsApp forwarding to Telegram & public URL/text submission (no unauthorized private scraping)
