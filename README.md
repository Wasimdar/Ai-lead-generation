# AI Lead

AI-powered lead discovery, qualification, and outreach platform (React + FastAPI + PostgreSQL).

**Full documentation:** [docs/PROJECT_DOCUMENTATION.md](docs/PROJECT_DOCUMENTATION.md) — architecture, APIs, database, deployment, security, and roadmap.

- **Environment:** Copy [.env.example](.env.example) to `.env` in the project root and fill in values. Used by Docker Compose and (when copied to `backend/.env`) by local backend runs. Frontend uses `VITE_API_URL` for the API base URL.
- **Backend:** `backend/README.md` — Python/FastAPI setup, Ollama, Serper.
- **Docker:** `docker-compose.yml` — Postgres, API, frontend. Copy `.env.example` to `.env` and set `SERPER_API_KEY`. If port 5432 is already in use, set `DB_HOST_PORT=5433` in `.env` to avoid conflicts.
