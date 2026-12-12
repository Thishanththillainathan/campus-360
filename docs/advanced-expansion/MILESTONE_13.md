# M13 — Universal Competency Database

## Goal
Expand `skills` into a universal, non-duplicated competency catalog spanning 14 competency families (domain, technical, practical, analytical, communication, critical thinking, research, creativity, leadership, professional, digital literacy, entrepreneurship, tools, emerging).

## Schema Extensions (`0005_universal_competencies`)
- Add to `skills`: `competency_family`, `learning_outcomes_json`, `assessment_methods_json`, `evidence_types_json`, `recommended_resources_json`, `verification_rules_json`, `content_version`, `source_title`, `source_url`, `source_type`, `verification_status`, `last_reviewed_at`.

## Acceptance Criteria
- Reusable competencies shared across multiple disciplines (e.g., Quantitative Analysis, Technical Writing, Research Ethics, UI Prototyping, Clinical Communication) without duplicate skill rows.
- API exposes family filtering and provenance metadata.
