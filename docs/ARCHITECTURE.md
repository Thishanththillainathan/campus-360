# CAMPUS 360 — System Architecture

## Layer Separation
1. **Presentation (`frontend/src/`)**: React 18 SPA styled with Tailwind CSS mapped to `tokens.css`. Authenticates via `sessionStorage` Bearer JWT, re-validates on reload against `GET /api/v1/auth/me`, and renders only API-derived calculations.
2. **API & Validation (`backend/app/api/v1/`)**: FastAPI routers enforcing Pydantic v2 request/response contracts, `HTTPBearer` JWT extraction (`app/core/deps.py`), and `slowapi` rate limiting on auth and quiz submission routes.
3. **Application Services (`backend/app/services/`)**: Loads authenticated user records filtered strictly by `current_user.id`, executes the pure engine, persists `ProgressHistory` snapshots, and prevents completing locked roadmap skills.
4. **Deterministic Engine (`backend/app/engine/`)**: Pure Python dataclasses and functions (`competency.py`, `graph.py`, `roadmap.py`) with zero framework, database, network, or LLM dependencies.
5. **Persistence (`backend/app/models/`, `backend/alembic/`)**: SQLAlchemy 2.0 ORM over PostgreSQL 16 with explicit foreign keys, check constraints, unique constraints, and indexes.

## Request Lifecycle (Evidence Update)
`Client -> PUT /skills or POST /quiz/{slug}/submit or POST /skills/evidence or POST /roadmap/tasks/{id}/complete`
`-> Service captures before-state -> DB mutation committed -> Pure engine recomputes coverage, locks, and priorities`
`-> ProgressHistory row stored -> JSON response includes RecalculationDiff for live UI diff banner.`
