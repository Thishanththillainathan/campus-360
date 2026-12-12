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

## Key Features
- **Authentication & Onboarding:** Bcrypt password hashing, short-lived Bearer JWTs (`30 min`) in `sessionStorage`, server-side logout revocation (`revoked_tokens`), email verification & single-use password reset via Resend, rate-limited auth/quiz endpoints, RBAC (`student`, `mentor`, `faculty`, `dept_admin`, `institution_admin`, `super_admin`), and 5-tier universal academic/vocational onboarding (`Domain → Field → Discipline → Qualification/Department → Specialization`).
- **Universal 10-Domain Catalogue:** 10 education domains (`88` disciplines, `34` careers, `84` skills, `102` structured roles, `15+` certifications) including Embedded Systems Engineer (17 competencies), Full-Stack Web Developer (15 competencies), Data Analyst (15 competencies), Financial Analyst, Clinical Nurse, Corporate Legal Research Associate, UX/UI Designer, and more — with verified learning-resource URLs and seeded MCQ quizzes.
- **Deterministic Gap Analysis & Multi-Career Goals:** Separates `Claimed Coverage` vs `Evidenced Coverage`, flags prerequisite locks (e.g., `CAN Bus` locked until `Embedded C` and `UART/SPI/I2C` reach level 2), ranks gaps via `priority = weight * gap * (1 + dependents)`, and optimizes shared competencies across `1–3` target careers.
- **Adaptive Roadmap, Study Schedule & Planner:** Groups unmet skills by topological DAG depth, blocks premature completion of locked skills (`409 Conflict`), records progress snapshots with before/after diffs, builds modality-aware weekly study schedules, and links directly to the Student Planner.
- **Labs, Placement, Ecosystem & Governance:** Cross-disciplinary Practical/Research Lab projects, evidence-backed resume builder, deterministic JD keyword matcher, application tracker, consent-gated faculty mentorship, privacy-safe community spaces, global qualification pathways, `en`/`ta`/`hi` accessibility preferences, `k>=3` privacy-protected multi-tenant institutional analytics, and Resend-powered transactional email automation (verification/reset, submission status updates, deadline reminders, and tenant-scoped admin reports).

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
- **Testing:** Pytest (54 backend tests) & Vitest + React Testing Library (5 files, 11 frontend tests).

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
# Backend (54 tests against PostgreSQL; email runs in safe mock mode)
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend (5 test files, 11 Vitest tests + TypeScript production build)
cd frontend
npm test
npm run build
```

## Documentation
- [Email Automation & Resend Guide](docs/EMAIL_AUTOMATION.md)
- [Final Hackathon Submission Overview](docs/HACKATHON_SUBMISSION.md)
- [Architecture Overview](docs/ARCHITECTURE.md)
- [REST API Reference](docs/API.md)
- [Database Schema](docs/DATABASE.md)
- [Competency Engine Specification](docs/COMPETENCY_ENGINE.md)
- [Security Controls](docs/SECURITY.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Test Report](docs/TEST_REPORT.md)
- [Demo Script & 10-Slide Outline](docs/DEMO_AND_SLIDES.md)
