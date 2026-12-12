# M15 — Multi-Career Gap Analysis

## Goal
Allow students to select 1 to 3 active target careers, evaluate each via the single deterministic `backend/app/engine/`, and surface shared competencies and the highest-leverage cross-career learning path.

## Schema Extensions (`0007_multi_career_goals`)
- `student_career_goals` (`id`, `user_id`, `career_id`, `priority_rank` 1..3, `is_primary`, `created_at`, UNIQUE `(user_id, career_id)`).

## APIs
- `GET /api/v1/goals`, `PUT /api/v1/goals` (1–3 careers)
- `GET /api/v1/analysis/multi-career` (runs `evaluate_career_readiness` per goal, computes shared competencies and combined leverage ranking)

## Acceptance Criteria
- Uses `backend/app/engine/` exclusively (no duplicate scoring engine).
- Backward-compatible with `GET /api/v1/analysis` and `student_profiles.target_career_slug`.
