# M17 — Projects, Practical & Research Lab

## Goal
Provide a cross-disciplinary project & lab catalog (software, hardware, finance, law, healthcare, design, agriculture, research) with student submissions, rubric-based faculty/mentor reviews, and a verified portfolio.

## Schema Extensions (`0009_projects_lab`)
- `lab_projects` (`id`, `slug`, `domain_id`, `discipline_id`, `title`, `project_type`, `difficulty`, `objectives_json`, `instructions`, `deliverables_json`, `rubric_json`, `required_skills_json`, `estimated_hours`, `is_active`)
- `project_submissions` (`id`, `user_id`, `project_id`, `artifact_url`, `summary_text`, `status` [`draft | submitted | reviewed | verified`], `reviewer_id`, `review_feedback`, `score_percent`, `submitted_at`, `reviewed_at`)

## Acceptance Criteria
- Unverified/draft submissions are clearly separated from `verified` portfolio items.
- Faculty/mentors can review only authorized student submissions.
