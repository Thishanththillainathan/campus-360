# CAMPUS 360 — From Classroom Learning to Career Readiness

**CAMPUS 360** is an evidence-first student career-readiness platform built for the **Rack It Up 2026** hackathon (Student Life & Learning theme).

## Problem Statement
Indian college students learn across university coursework, online courses, YouTube, certificates, projects, and GitHub, yet lack a unified system that:
- Maps real skills required by target engineering roles,
- Separates **self-reported confidence** from **verified evidence**, and
- Orders learning steps around real **prerequisite dependencies**.

## Solution & Core Differentiator
Students pick a target career, complete academic onboarding, self-rate their skills (`0–4`), take server-graded MCQ quizzes, attach project/GitHub URLs, and follow a prerequisite-aware learning roadmap.

**Core Differentiator:** A **deterministic, explainable competency engine** (`backend/app/engine/`) written in pure Python with zero database I/O and zero LLM-generated scores. Every coverage percentage, confidence score, lock reason, and priority rank has a transparent mathematical breakdown.

## Key Features (Phase 1 MVP)
- **Authentication & Onboarding:** Bcrypt password hashing, short-lived Bearer JWTs (`30 min`) in `sessionStorage`, server-side logout revocation (`revoked_tokens`), rate-limited auth/quiz endpoints, and student academic onboarding.
- **3 Curated Career Tracks:** Embedded Systems Engineer (17 competencies), Full-Stack Web Developer (15 competencies), and Data Analyst (15 competencies) with verified learning-resource URLs and seeded MCQ quizzes.
- **Deterministic Gap Analysis:** Separates `Claimed Coverage` vs `Evidenced Coverage`, flags prerequisite locks (e.g., `CAN Bus` locked until `Embedded C` and `UART/SPI/I2C` reach level 2), and ranks gaps via `priority = weight * gap * (1 + dependents)`.
- **Adaptive Roadmap & Progress History:** Groups unmet skills by topological DAG depth, blocks premature completion of locked skills (`409 Conflict`), records progress snapshots, and returns a before/after recalculation diff.
- **Student Planner:** Full CRUD planner with due dates, priorities, status filtering (`Today`, `Upcoming`, `Overdue`, `Completed`), and direct linkage to roadmap tasks.

## Architecture
```text
React 18 + Vite + Tailwind (Port 5173)
  │  Authorization: Bearer <JWT> (sessionStorage)
  ▼
FastAPI REST API (/api/v1, Port 8002) + SlowAPI Rate Limiter
  ├── app/api/v1/*       (HTTP routers & Pydantic v2 validation)
  ├── app/services/*     (Orchestration & ownership checks)
  ├── app/engine/*       (Pure Python deterministic engine — zero I/O)
  └── app/models/*       (SQLAlchemy 2.0 ORM + Alembic migrations)
  ▼
PostgreSQL 16 (Docker host port 5435 / Neon in production)
```

## Technology Stack
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, React Router, Recharts, Lucide React, self-hosted `@fontsource` (`DM Sans`, `Source Serif 4`, `JetBrains Mono`).
- **Backend:** Python 3.12 (`uv`), FastAPI, Pydantic v2, SQLAlchemy 2.0, Psycopg 3, Alembic, PyJWT, Bcrypt, SlowAPI.
- **Database:** PostgreSQL 16 (`docker-compose.yml` locally; Neon recommended in production).
- **Testing:** Pytest (17 backend tests) & Vitest + React Testing Library (4 frontend tests).

## Local Setup (Windows PowerShell)

### 1. Environment & Database
```powershell
Copy-Item .env.example .env
Copy-Item frontend\.env.example frontend\.env
docker compose up -d --wait
```
*Note: `docker-compose.yml` maps PostgreSQL 16 to host port `5435` to avoid colliding with default `5432`.*

### 2. Backend Setup, Migrations & Seed Data
```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m app.db.seed_demo   # Optional: seeds demo persona (flagged Demo data)
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8002
```

### 3. Frontend Setup & Run
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`.

## Running Tests
```powershell
# Backend (17 tests against PostgreSQL)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend (4 Vitest tests + TypeScript production build)
cd frontend
npm test
npm run build
```

## Documentation
- [Architecture Overview](docs/ARCHITECTURE.md)
- [REST API Reference](docs/API.md)
- [Database Schema](docs/DATABASE.md)
- [Competency Engine Specification](docs/COMPETENCY_ENGINE.md)
- [Security Controls](docs/SECURITY.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Test Report](docs/TEST_REPORT.md)
- [Demo Script & 10-Slide Outline](docs/DEMO_AND_SLIDES.md)
