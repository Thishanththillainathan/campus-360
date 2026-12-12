# M19 — Mentor & Faculty Ecosystem

## Goal
Introduce RBAC (`student`, `mentor`, `faculty`, `dept_admin`, `institution_admin`, `super_admin`), mentor directory, consent-gated mentorship requests, session scheduling, feedback/learning reviews, and immutable audit logs.

## Schema Extensions (`0011_mentor_faculty_rbac`)
- Add `users.role` (default `'student'`) and `users.institution_id` (nullable).
- `mentor_profiles` (`id`, `user_id` unique, `headline`, `expertise_domains_json`, `disciplines_json`, `bio`, `availability_note`, `is_accepting_requests`)
- `mentor_relationships` (`id`, `student_id`, `mentor_id`, `status` [`pending | active | declined | revoked`], `consent_granted`, `consent_granted_at`, `notes`, `created_at`)
- `mentorship_sessions` (`id`, `relationship_id`, `scheduled_for`, `topic`, `feedback_notes`, `status`)
- `audit_logs` (`id`, `actor_user_id`, `action`, `resource_type`, `resource_id`, `institution_id`, `details_json`, `created_at`)

## Acceptance Criteria
- Mentors cannot view a student's skills/progress unless `status == 'active'` and `consent_granted == True`.
- Consent revocation immediately blocks mentor access and writes an audit log.
