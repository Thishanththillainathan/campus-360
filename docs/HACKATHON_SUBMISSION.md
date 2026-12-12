# CAMPUS 360 — Final Hackathon Submission Document

**Theme:** Student Life & Learning (Rack It Up 2026)  
**Tagline:** *From Classroom Learning to Career Readiness — Powered by a Deterministic, Explainable Competency Engine.*

---

## 1. Problem Statement
College and vocational students learn across university coursework, online tutorials, certificates, labs, and personal projects, yet lack a unified, trustworthy way to measure true career readiness:
- **Tutorial & Self-Rating Illusion:** Students often overestimate readiness based on passive exposure without verified proficiency.
- **Disconnected Prerequisites:** Existing checklists ignore dependency order (e.g., attempting CAN Bus or RTOS before mastering C pointers and serial peripherals).
- **Opaque Scoring:** Black-box "AI readiness scores" cannot explain why a skill is prioritized or what exact evidence changes the score.
- **Narrow Discipline Support:** Most student tools only cover software engineering, leaving Science, Commerce, Management, Healthcare, Law, Agriculture, Design, and Polytechnic learners underserved.

---

## 2. Solution Overview
**CAMPUS 360** is an evidence-first student career-readiness platform that separates **self-reported claims** from **verified competency evidence** and orders learning steps around a **directed acyclic prerequisite graph (DAG)**.

Students configure their academic or vocational background from a 5-tier universal taxonomy, target 1–3 career tracks, self-rate their skills (`0–4`), prove capabilities via server-graded MCQ quizzes, discipline rubrics, and project/lab URLs, inspect exact mathematical gap explanations, and follow a prerequisite-locked adaptive roadmap linked directly to a study planner.

---

## 3. Core Features
- **Universal 5-Tier Education Taxonomy:** `10` domains → `26+` fields → `88` disciplines → qualifications, departments, specializations, regional aliases, and international qualification equivalences with statutory notices.
- **Career Intelligence & Universal Competency Catalog:** `34` curated careers (`102` structured roles, `15+` verified certifications, `84` competencies) with up-to-3 side-by-side career comparisons and non-guarantee disclaimers.
- **Evidence-First Skill Assessment:**
  - Self-reported levels (`0–4`) capped at `0.30` confidence.
  - Server-graded MCQ quizzes (answers/explanations withheld until submission; rate-limited `20/min`).
  - Project URL evidence (`HttpUrl` validated) and discipline-specific rubric submissions.
- **Deterministic Gap Analysis & Multi-Career Optimization:** Computes `Claimed Coverage` vs. `Evidenced Coverage`, flags prerequisite locks, ranks gaps using `priority = weight × gap × (1 + dependents)`, and surfaces shared high-leverage competencies across `1–3` goals.
- **Prerequisite-Aware Adaptive Roadmap & Study Scheduler:** Stages unmet skills by topological DAG depth, blocks premature completion of locked skills (`409 Conflict`), records `ProgressHistory` snapshots with live `RecalculationDiff` banners, and allocates modality-aware weekly study sessions.
- **Student Planner:** Full CRUD task scheduler with `All`, `Today`, `Upcoming`, `Overdue`, and `Completed` views linked to roadmap tasks.
- **Projects Lab & Placement Readiness:** Cross-disciplinary project briefs and submissions, evidence-backed resume builder, deterministic JD keyword matcher, application tracker, and domain interview prompts.
- **Consent-Gated Mentorship, Community & Governance:** Explicit student consent gating for mentor progress access, privacy-safe peer study groups with moderation, global country pathways, `en`/`ta`/`hi` accessibility preferences, and `k >= 3` privacy-protected multi-tenant institutional analytics.

---

## 4. Innovation
- **Zero-LLM Deterministic Competency Engine (`backend/app/engine/`):** Written in pure Python with zero database, network, or LLM I/O. Identical student evidence always yields identical coverage percentages, confidence tiers (`0.3` / `0.6` / `0.8` / `1.0`), quiz level caps (`<50% -> 1`, `50–69% -> 2`, `70–89% -> 3`, `>=90% -> 4`), and priority rankings.
- **Full Mathematical Explainability:** Every skill card exposes its exact formula (`w × gap × (1 + deps)`), evidence tier, quiz cap, and prerequisite lock reason.
- **DAG Integrity & Hard Lock Enforcement:** Prerequisite cycles fail loudly (`CycleDetectedError`) at seed/validation time, and locked roadmap tasks are enforced server-side (`409 Conflict`).
- **Privacy & Tenant Safeguards:** Server-side JWT JTI revocation, explicit consent gating for mentors, cross-institution reviewer isolation, immutable `AuditLog` trails, and `k >= 3` suppression on institutional aggregates.

---

## 5. System Architecture
```text
React 18 + TypeScript + Vite + Tailwind CSS SPA (Port 5173)
  │  Authorization: Bearer <HS256 JWT> (sessionStorage)
  ▼
FastAPI REST API (/api/v1, Port 8002) + SlowAPI Rate Limiter
  ├── app/api/v1/*       22 HTTP router modules + Pydantic v2 validation
  ├── app/services/*     DB orchestration, ownership checks, ProgressHistory diffs
  ├── app/engine/*       Pure Python deterministic engine (zero I/O)
  └── app/models/*       39 SQLAlchemy 2.0 ORM models + 16 Alembic migrations
  ▼
PostgreSQL 16 (Docker host port 5435 locally; Neon/Fly/Render ready)
```

---

## 6. Technology Stack
- **Frontend:** React 18, TypeScript 5.6, Vite 6, Tailwind CSS 3.4, React Router 6, Recharts 3, Lucide React, self-hosted `@fontsource` (`DM Sans`, `Source Serif 4`, `JetBrains Mono`), Vitest + React Testing Library.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.0, Psycopg 3, Alembic, PyJWT, Bcrypt (`rounds=12`), SlowAPI, Pytest + HTTPX.
- **Database & Infra:** PostgreSQL 16 (`docker-compose.yml`), `backend/Dockerfile`, `backend/fly.toml`, `render.yaml`, `frontend/vercel.json`.

---

## 7. Target Users
1. **Undergraduate & Postgraduate Students** across Engineering, Science, Commerce, Management, Arts/Humanities, Medicine/Healthcare, Law, Agriculture, and Architecture/Design.
2. **Polytechnic, ITI & Vocational Learners** following hands-on and certification pathways.
3. **Faculty Mentors & Academic Advisors** reviewing consented student progress and practical artifacts.
4. **Colleges & Institutions** mapping custom curricula to industry competencies with anonymized cohort oversight.

---

## 8. Practical Impact
- Eliminates false confidence by grounding readiness in verifiable quizzes, tasks, and artifacts.
- Reduces wasted study time by blocking advanced topics until prerequisites are mastered and prioritizing high-dependency skills.
- Bridges India-specific and global academic/vocational nomenclature (`AICTE/UGC`, `NCVET`, `NMC`, `BCI`, `COA`) in one consistent platform.
- Supports inclusive access via persistent `English`, `தமிழ் (Tamil)`, and `हिन्दी (Hindi)` UI packs, font scaling (`100%` / `112%` / `125%`), high-contrast mode, and reduced motion.

---

## 9. Future Scope
- Automated read-only GitHub repository and code-artifact verification.
- Dedicated frontend portals for Institution Admins (`M23` cohort/curriculum UI), Faculty Submission Review, and Mentor Session Management over the existing REST APIs.
- Full localization of all dynamic page body copy beyond navigation, accessibility settings, and disclaimers.
- Spaced-repetition mastery decay and verified external internship/opportunity feeds.

---

## 10. Known Limitations
- **Syntactic Project Evidence Validation:** Project URLs are validated as well-formed `http://`/`https://` URLs without automated external repository scraping or code grading.
- **Keyword-Based JD Matching:** `POST /api/v1/placement/jd-match` uses deterministic keyword matching against seeded skill names/slugs rather than semantic NLP.
- **Backend-Only Staff/Admin Surfaces:** Mentor request acceptance, faculty submission verification, moderation resolution, and institution/cohort management are complete and tested on the backend API without dedicated staff UI screens.
- **Deterministic Scope (No AI/ML):** Scoring is strictly rule-based by design; no machine-learning prediction models or employment-probability estimators are used.

---

## 11. Demo Instructions

### Local Setup (Windows PowerShell)
```powershell
# 1. Start PostgreSQL 16 (port 5435)
docker compose up -d --wait

# 2. Apply migrations, seed 10-domain catalog & demo persona, start API (port 8002)
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.db.seed
.\.venv\Scripts\python.exe -m app.db.seed_demo
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8002

# 3. Start frontend dev server (port 5173)
cd frontend
npm install
npm run dev
```
- **URL:** `http://localhost:5173`
- **Demo Account:** `aarav.demo@campus360.in` / `DemoUser#2026` (flagged `is_demo=True`).
- **Automated Verification:**
  - Backend: `cd backend; .\.venv\Scripts\python.exe -m pytest -v` (`48 passed`)
  - Frontend: `cd frontend; npm test; npm run build` (`4 files, 8 tests passed`, clean Vite build)

### 3-Minute Presentation Script
See [DEMO_AND_SLIDES.md](DEMO_AND_SLIDES.md) Section 2 for the timed 3-minute live script and 10-slide deck outline.
