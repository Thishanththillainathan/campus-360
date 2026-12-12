# M18 — Internship & Placement Readiness

## Goal
Provide discipline-tailored career readiness tools: dynamic Resume Builder, Portfolio export, Interview/Aptitude/Case Practice prompts, deterministic JD-to-Competency keyword matcher, Application Tracker, and Career Readiness Report.

## Schema Extensions (`0010_placement_readiness`)
- `resume_profiles` (`id`, `user_id` unique, `headline`, `summary`, `education_json`, `experience_json`, `achievements_json`, `updated_at`)
- `job_applications` (`id`, `user_id`, `company_name`, `role_title`, `career_slug`, `source_url`, `status`, `applied_date`, `notes`, `created_at`, `updated_at`)
- `interview_prompts` & `interview_practice_logs` (`id`, `discipline_slug`, `prompt_type`, `prompt`, `guidance`, `rubric_points_json`).

## Acceptance Criteria
- JD matcher deterministically matches pasted job descriptions against catalog competencies without LLM fabrication.
- Never promises placement or fabricates employer partnerships.
