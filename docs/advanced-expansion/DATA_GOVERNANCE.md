# CAMPUS 360 — Content Quality & Data Governance

## 1. Provenance Schema
All career paths, universal competencies, assessment frameworks, and global pathways store:
- `source_title`: Official body, framework, or documentation title.
- `source_url`: Canonical `https://` reference URL.
- `source_type`: `official_framework | government_database | licensing_body | professional_association | official_docs | educational_institution | unverified_guidance`.
- `jurisdiction`: e.g., `India`, `Global`, `UK`, `USA`, `Germany`, `Singapore`.
- `verification_status`: `verified | pending_review | unverified_guidance | stale`.
- `reviewer`: Reviewer identifier / role.
- `last_reviewed_at` & `next_review_at`: Review lifecycle timestamps powering M24 stale-content alerts.
- `content_version`: Semantic version string (`v1.0`, `v2.0`).

## 2. Accuracy & Regulatory Guardrails
- **No fabricated requirements**: Never invent licensing criteria, degree equivalencies, job placement guarantees, or employer partnerships.
- **Regulated professions disclaimer**: Medicine, Nursing, Pharmacy, Law, Accounting/Auditing, and Architecture records display explicit notices stating that CAMPUS 360 provides **educational guidance only** and does not substitute for statutory council licensing or legal/medical advice.
- **Evidence vs. Self-Assessment**: Unverified self-ratings remain capped at `0.3` confidence; instructor-verified or rubric-graded submissions explicitly record their provenance (`assessment_source`).
