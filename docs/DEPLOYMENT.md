# CAMPUS 360 — Production Deployment Guide

Recommended zero-cold-start stack: **Vercel (Frontend)** + **Fly.io (FastAPI Backend)** + **Neon (PostgreSQL 16)**.

## 1. Database (Neon)
1. Create a free Neon project (`Postgres 16`).
2. Copy the connection string (with `?sslmode=require`). `backend/app/core/config.py` automatically normalizes `postgresql://` -> `postgresql+psycopg://`.

## 2. Backend (Fly.io or Render)
Configuration files included: `backend/Dockerfile`, `backend/fly.toml`, `render.yaml`.

### Fly.io Steps
```powershell
cd backend
fly auth login
fly launch --no-deploy
fly secrets set DATABASE_URL="postgresql://..." JWT_SECRET_KEY="<32+ char random secret>" CORS_ORIGINS="https://<your-vercel-domain>.vercel.app"
fly deploy
```
- `fly.toml` sets `min_machines_running = 1` and probes `GET /health` every 30s.
- Container CMD automatically runs `alembic upgrade head && python -m app.db.seed && uvicorn app.main:app --host 0.0.0.0 --port 8080 --proxy-headers --forwarded-allow-ips='*'`.

### Render Alternative
Connect your GitHub repository using `render.yaml` and set `DATABASE_URL` and `CORS_ORIGINS` in the Render dashboard. Pair with a 10-minute `/health` ping if on the free tier.

## 3. Frontend (Vercel)
Configuration file included: `frontend/vercel.json` (SPA fallback rewrite to `/index.html`).
1. Import the repo in Vercel with Root Directory = `frontend`.
2. Set environment variable `VITE_API_BASE_URL=https://<your-backend-host>`.
3. Deploy and verify `https://<your-vercel-domain>.vercel.app` across two devices/networks: register -> onboarding -> quiz -> roadmap task completion.
