# M12 — Career Intelligence Engine

## Goal
Extend `career_paths` into a multi-discipline career catalog with governance provenance, discipline/qualification mappings, career exploration, and up-to-3 career comparison.

## Schema Extensions (`0004_career_intelligence`)
- Add columns to `career_paths`: `domain_id` (FK -> `education_domains`), `related_disciplines_json`, `relevant_qualifications_json`, `entry_requirements`, `tools_technologies_json`, `practical_expectations`, `typical_responsibilities_json`, `industry_sectors_json`, `further_education_json`, `alternative_careers_json`, `official_references_json`, `source_title`, `source_url`, `source_type`, `jurisdiction`, `verification_status`, `reviewer`, `last_reviewed_at`, `next_review_at`, `regulated_disclaimer`.
- Add `is_optional` boolean on `career_requirements` to distinguish required vs optional competencies.

## APIs
- `GET /api/v1/careers` (filterable by `domain_slug`, `discipline_slug`, `q`, `verification_status`)
- `GET /api/v1/careers/compare?slugs=c1,c2,c3` (compares up to 3 careers: common competencies, career-specific skills, qualification & practical differences)

## Acceptance Criteria
- Cross-disciplinary careers seeded across Engineering, Commerce/Finance, Arts/Humanities, Healthcare, Law, Design, Management, Science, Agriculture, and Polytechnic.
- Comparison endpoint returns accurate shared vs unique skills for up to 3 careers with zero employment guarantees.
