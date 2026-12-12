# CAMPUS 360 — Test & Verification Report

## Backend Suite (`pytest -v`)
- **Database:** Live PostgreSQL 16 (`campus360_db`, port `5435`), migrated through `0015_institutions_tenants`.
- **Total Passing Tests:** `34 passed` across 14 backend test modules:
  - `tests/test_health.py` — `/health` live DB connectivity.
  - `tests/test_auth_profile.py` — Registration, duplicate email `409`, generic `401` on invalid credentials, expired/invalid JWT rejection, server-side logout revocation, profile onboarding isolation, and `429` rate limiting.
  - `tests/test_seed_and_careers.py` — Idempotent seeding, `GET /careers`, and loud `CycleDetectedError` on prerequisite cycles.
  - `tests/test_engine.py` — Confidence tiers (`0.3`, `0.6`, `0.8`, `1.0`), quiz caps (`<50%`, `50-69%`, `70-89%`, `>=90%`), coverage math, DAG locking, priority formula + effort tie-break, and deterministic recalculation diffs.
  - `tests/test_assessment_gap_flow.py` — Skill claims, hidden quiz answers before submit, server-side quiz grading, `HttpUrl` validation, gap analysis, and cross-user isolation.
  - `tests/test_roadmap_progress.py` — Topological stage generation, `409` lock enforcement, task completion recalculation diff, progress history, and cross-user isolation.
  - `tests/test_planner.py` — Planner CRUD, due dates/statuses, roadmap linkage, and cross-user ownership checks.
  - `tests/test_e2e_journey.py` — Full M1–M10 Register -> Onboarding -> Assess -> Quiz -> Evidence -> Roadmap -> Task Complete -> Progress -> Planner -> Logout flow + security headers check.
  - `tests/test_m11_taxonomy.py` — Universal 5-tier taxonomy tree (10 domains), filtering, RBAC enforcement, and parent-child integrity validation.
  - `tests/test_m12_m13_careers_competencies.py` — Multi-discipline career exploration, up-to-3 comparison, and reusable competency catalog.
  - `tests/test_m14_m16_advanced_learning.py` — Configurable rubric assessments, instructor verification, multi-career goals, and personalized study schedule.
  - `tests/test_m17_m18_lab_placement.py` — Practical/research lab project submissions, faculty review, interview practice, JD matcher, and placement tracker.
  - `tests/test_m19_m21_ecosystem.py` — Consent-gated mentor access, community privacy/moderation, and global qualification pathways.
  - `tests/test_m22_m24_governance.py` — Accessibility/locale persistence (`en`/`ta`/`hi`), strict multi-tenant institution isolation, and anonymized aggregate/quality analytics.
  - `tests/test_m25_eight_personas.py` — 8 end-to-end parameterized cross-disciplinary student journeys (EEE, CSE, B.Com Finance, Psychology, Mechanical, Nursing, Law, UX/UI Design).

## Frontend Suite (`vitest run` + `tsc -b && vite build`)
- **Total Passing Tests:** `4 test files, 6 tests passed`:
  - `src/tests/auth.test.tsx` — `sessionStorage` token storage/cleanup & `ProtectedRoute` redirect to `/login`.
  - `src/tests/gapAnalysis.test.tsx` — Claimed vs evidenced coverage display, lock reason, and explainability formula toggle.
  - `src/tests/planner.test.tsx` — Planner task rendering and roadmap task link display.
  - `src/tests/ecosystem.test.tsx` — Multilingual switching (`en` -> `ta` -> `hi`) in `GovernancePage` and `Global Pathways` rendering in `EcosystemPage`.
- `npm run build` (`tsc -b && vite build`) — Strict TypeScript check + bundled `@fontsource` assets + production dist artifacts verified cleanly.
