# M14 — Advanced Skill Assessment

## Goal
Support configurable discipline-appropriate assessments (MCQ, written response, practical task, case study, portfolio review, project evaluation, domain exercise, research assignment, oral/interview, instructor verification) with rubrics, versioned assessments, attempt provenance, and accessibility accommodations.

## Schema Extensions (`0006_advanced_assessments`)
- `assessment_templates` (`id`, `skill_id`, `assessment_type`, `title`, `instructions`, `rubric_json`, `max_score`, `passing_score`, `version`, `accommodations_json`, `is_active`)
- `assessment_submissions` (`id`, `user_id`, `template_id`, `skill_id`, `response_text`, `attachment_url`, `self_check_json`, `score_percent`, `passed`, `assessment_source`, `reviewer_user_id`, `reviewer_feedback`, `accommodations_applied_json`, `status`, `created_at`, `reviewed_at`)

## Acceptance Criteria
- Students can submit discipline-specific assessments with optional accommodation flags (extra time, screen-reader format).
- Verified rubric/instructor evaluations record provenance (`assessment_source`) and update skill evidence cleanly.
