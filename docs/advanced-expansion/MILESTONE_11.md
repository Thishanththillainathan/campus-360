# M11 — Universal Education Architecture

## Goal
Build an extensible, database-driven education taxonomy supporting all 10+ educational domains, disciplines, qualifications/degrees, departments, specializations, and alternative vocational/certification pathways without hardcoding lists in React.

## Schema Extensions (`0003_education_taxonomy`)
- `education_domains` (`id`, `slug`, `name`, `description`, `pathway_type`, `taxonomy_version`, `is_active`)
- `disciplines` (`id`, `domain_id` FK, `slug`, `name`, `description`, `is_active`, UNIQUE `(domain_id, slug)`)
- `qualifications` (`id`, `discipline_id` FK, `slug`, `name`, `level_type`, `duration_years`, `pathway_type`, UNIQUE `(discipline_id, slug)`)
- `departments` (`id`, `discipline_id` FK, `slug`, `name`, `institution_variation`, UNIQUE `(discipline_id, slug)`)
- `specializations` (`id`, `department_id` FK, `slug`, `name`, UNIQUE `(department_id, slug)`)
- `student_profiles` additive nullable FKs: `domain_id`, `discipline_id`, `qualification_id`, `department_id`, `specialization_id`, `pathway_type` (`academic | vocational | certification`).

## APIs
- `GET /api/v1/taxonomy/tree` (filterable by `search`, `domain_slug`, `pathway_type`)
- `GET /api/v1/taxonomy/domains`, `/disciplines`, `/qualifications`, `/departments`, `/specializations`
- `POST /api/v1/taxonomy/admin/nodes` (creates domain/discipline/qualification/department/specialization with parent-child & duplicate validation)
- `GET /api/v1/taxonomy/admin/export` & `POST /api/v1/taxonomy/admin/import`

## Acceptance Criteria
- All 10 education domains and representative disciplines seeded idempotently.
- New taxonomy records can be added via API/Admin UI without code edits.
- Invalid parent-child links or duplicate slugs return `409`/`422`.
- Existing engineering student profiles remain valid and map cleanly to `Engineering and Technology`.
