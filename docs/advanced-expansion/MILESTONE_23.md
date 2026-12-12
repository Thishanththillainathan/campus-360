# M23 — Institution & Administration Platform

## Goal
Support multi-tenant institutions, campuses, departments, academic programs, student cohorts, and institution-scoped career catalogs with strict tenant isolation.

## Schema Extensions (`0015_institutions_tenants`)
- `institutions` (`id`, `slug`, `name`, `institution_type`, `country`, `is_active`, `created_at`)
- `campuses` (`id`, `institution_id`, `name`, `city`)
- `cohorts` (`id`, `institution_id`, `campus_id`, `department_name`, `program_name`, `batch_year`, `name`)
- `cohort_memberships` (`id`, `cohort_id`, `user_id`, `member_role`, UNIQUE `(cohort_id, user_id)`)
- `institution_career_configs` (`id`, `institution_id`, `career_id`, `is_featured`, `custom_notes`, UNIQUE `(institution_id, career_id)`)
- Add FK constraint `users.institution_id -> institutions.id` cleanly.

## Acceptance Criteria
- Institution A admins/faculty can manage Institution A's cohorts and view Institution A data only; accessing Institution B returns `403`/`404`.
