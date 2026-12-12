# CAMPUS 360 — Database Schema

PostgreSQL 16 schema managed via Alembic migrations (`0001_auth_and_profile`, `0002_domain_schema`).

## Tables (16 Physical Tables covering all 12+ Logical Entities)
1. `users` — Account credentials (`email` unique lowercase, `hashed_password`, `is_active`).
2. `student_profiles` — Academic background (`college`, `degree`, `department`, `academic_year`, `semester`, `target_career_slug`, `weekly_hours`, `career_goals`, `onboarding_completed`).
3. `revoked_tokens` — Server-side JWT `jti` blocklist created on `/auth/logout` so logged-out tokens cannot be replayed before expiry.
4. `career_paths` — Curated career tracks with `framework_version` for future versioning.
5. `skills` — Reusable competency catalog (`slug`, `name`, `category`, `description`).
6. `career_requirements` — Join table linking careers and skills with `required_level (1..4)` and `importance_weight (1..3)`.
7. `skill_prerequisites` — Directed prerequisite edges (`skill_id`, `prerequisite_skill_id`, `min_level`), preventing self-edges via `CHECK(skill_id != prerequisite_skill_id)`.
8. `student_skills` — Student claimed proficiency (`claimed_level` 0..4, unique `(user_id, skill_id)`).
9. `skill_evidence` — Evidence items (`project_url`, `task_completed`, `quiz_passed`) with `is_demo` flag.
10. `quiz_questions` — Seeded MCQ prompts, 4-choice JSON options, `correct_index (0..3)`, and `explanation`.
11. `quiz_attempts` — Server-graded attempts (`score_percent`, `passed`, `answers_json`).
12. `learning_tasks` — Curated tasks (`reading`, `practice`, `mini_project`) with verified `resource_url` and `estimated_hours`.
13. `roadmap_stages` — User- and career-scoped stages grouped by topological depth.
14. `roadmap_tasks` — Instantiated tasks linking `roadmap_stages`, `skills`, and `learning_tasks` while preserving `id` and `is_completed` across recalculations.
15. `student_tasks` — Student planner items with `due_date`, `priority`, `status`, and nullable `roadmap_task_id` FK.
16. `progress_history` — Audit snapshots storing `claimed_coverage`, `evidenced_coverage`, `event_type`, and `diff_json`.

*Normalization note:* `revoked_tokens` supports server-enforceable logout, `quiz_questions` + `quiz_attempts` separate immutable question banks from student submissions, and `roadmap_stages` + `roadmap_tasks` separate stage topology from task completion.

## Advanced Schema Extensions (`0003`–`0015`)
- `0003_education_taxonomy.py` — Universal taxonomy (`education_domains`, `disciplines`, `qualifications`, `departments`, `specializations`), `users.role`, and student profile taxonomy links.
- `0004_career_intelligence.py` & `0005_universal_competencies.py` — Governance metadata, source attribution, non-technical/universal competency families.
- `0006_advanced_assessments.py`, `0007_multi_career_goals.py`, `0008_learning_preferences.py` — Discipline rubrics, multi-career goals (`student_career_goals`), personalized schedules & revision reviews.
- `0009_projects_lab.py` & `0010_placement_readiness.py` — Practical/research lab projects & faculty reviews, placement applications & interview practice logs.
- `0011_mentor_faculty_rbac.py`, `0012_community_spaces.py`, `0013_global_pathways.py` — Mentorship consent relationships/sessions/audit logs, community groups/posts/moderation, global country pathways.
- `0014_user_a11y_locale.py` & `0015_institutions_tenants.py` — `user_accessibility_prefs`, multi-tenant `institutions`, `campuses`, `cohorts`, `cohort_memberships`, and `users.institution_id`.
