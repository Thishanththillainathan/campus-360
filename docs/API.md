# CAMPUS 360 — REST API Reference (`/api/v1`)

All protected endpoints require `Authorization: Bearer <access_token>`.

| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/health` | No | Verifies API and PostgreSQL connectivity (`SELECT 1`). |
| `POST` | `/api/v1/auth/register` | No | Creates user + initial profile, returns Bearer JWT (`10/min`). |
| `POST` | `/api/v1/auth/login` | No | Authenticates user, returns Bearer JWT (`15/min`). |
| `POST` | `/api/v1/auth/logout` | Yes | Revokes token `jti` server-side in `revoked_tokens`. |
| `GET` | `/api/v1/auth/me` | Yes | Returns current user summary, `email_verified`, and onboarding status. |
| `POST` | `/api/v1/auth/verify-email` | No | Validates single-use verification token (`10/min`) and sets `email_verified=true`. |
| `POST` | `/api/v1/auth/resend-verification` | Optional | Resends verification email (`3/min`, generic non-enumerating response). |
| `POST` | `/api/v1/auth/forgot-password` | No | Sends single-use 30-min reset email (`5/min`, generic non-enumerating response). |
| `POST` | `/api/v1/auth/reset-password` | No | Validates reset token (`5/min`), updates bcrypt password, invalidates token. |
| `GET` | `/api/v1/profile` | Yes | Retrieves authenticated student's profile. |
| `PUT` | `/api/v1/profile` | Yes | Updates onboarding, academic metadata, and target career. |
| `GET` | `/api/v1/careers` | No | Lists active curated career tracks and skill counts. |
| `GET` | `/api/v1/careers/{slug}` | No | Returns career skill requirements and prerequisite graph. |
| `GET` | `/api/v1/skills` | Yes | Lists target career skills with claimed, effective, confidence, and lock states. |
| `PUT` | `/api/v1/skills` | Yes | Updates claimed levels (`0–4`) and records progress diff. |
| `GET` | `/api/v1/skills/evidence` | Yes | Lists authenticated student's submitted evidence items. |
| `POST` | `/api/v1/skills/evidence` | Yes | Attaches `http://`/`https://` project URL evidence and returns diff. |
| `DELETE` | `/api/v1/skills/evidence/{id}` | Yes | Deletes student's own project URL evidence (`404` for other users). |
| `GET` | `/api/v1/quiz/{skill_slug}` | Yes | Returns MCQ questions without answers/explanations + attempt history. |
| `POST` | `/api/v1/quiz/{skill_slug}/submit` | Yes | Grades answers server-side (`20/min`), saves attempt, returns feedback + diff. |
| `GET` | `/api/v1/analysis` | Yes | Computes full deterministic gap analysis and priority ranking. |
| `POST` | `/api/v1/roadmap/generate` | Yes | Generates/recalculates topological roadmap stages. |
| `GET` | `/api/v1/roadmap` | Yes | Retrieves current roadmap stages and live lock states. |
| `POST` | `/api/v1/roadmap/tasks/{task_id}/complete` | Yes | Completes unlocked task (`409` if locked), logs evidence, returns diff. |
| `GET` | `/api/v1/progress` | Yes | Returns chronological `ProgressHistory` snapshots for target career. |
| `GET` | `/api/v1/planner` | Yes | Lists authenticated student's planner tasks. |
| `POST` | `/api/v1/planner` | Yes | Creates planner task (verifies linked `roadmap_task_id` ownership). |
| `PATCH` | `/api/v1/planner/{task_id}` | Yes | Updates planner task status, priority, due date, or roadmap link. |
| `DELETE` | `/api/v1/planner/{task_id}` | Yes | Deletes authenticated student's planner task. |

## Advanced Ecosystem Endpoints (M11–M24)

| Prefix | Milestone | Key Capabilities |
|---|---|---|
| `/api/v1/taxonomy` | M11 | Domain → Discipline → Qualification → Department → Specialization tree, import/export, RBAC CRUD. |
| `/api/v1/careers`, `/api/v1/competencies` | M12–M13 | Multi-discipline career exploration, up-to-3 career comparison, 14-family reusable competencies. |
| `/api/v1/assessments`, `/api/v1/goals`, `/api/v1/analysis/multi-career`, `/api/v1/learning` | M14–M16 | Configurable discipline rubrics & instructor verification, 1–3 multi-career targets, weekly schedule & spaced revision. |
| `/api/v1/projects`, `/api/v1/placement` | M17–M18 | Cross-disciplinary lab projects/reviews, resume builder, interview prompts, JD matcher, application tracker. |
| `/api/v1/mentors`, `/api/v1/community`, `/api/v1/global-pathways` | M19–M21 | Consent-gated mentorship & audit trail, peer study groups/moderation, country qualification pathways. |
| `/api/v1/preferences`, `/api/v1/institutions`, `/api/v1/analytics` | M22–M24 | Persistent locale (`en`/`ta`/`hi`) & accessibility settings, multi-tenant cohorts, `k>=3` privacy-protected institutional & quality analytics. |
| `/api/v1/email/admin` | Email Ops | `super_admin`/`admin` triggers for deadline reminders, periodic reports, retry sweeps, and tenant-scoped outbox delivery counts. |
