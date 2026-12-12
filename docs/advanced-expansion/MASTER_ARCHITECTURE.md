# CAMPUS 360 — Master Expansion Architecture (M11–M25)

## 1. Architectural Strategy: Additive, Backward-Compatible Extension
CAMPUS 360 extends the M1–M10 foundation (`users`, `student_profiles`, `career_paths`, `skills`, `career_requirements`, `skill_prerequisites`, `student_skills`, `skill_evidence`, `quiz_questions`, `quiz_attempts`, `learning_tasks`, `roadmap_stages`, `roadmap_tasks`, `student_tasks`, `progress_history`) through **additive Alembic migrations** (`0003+`) and **modular routers/services**.

### Backward-Compatibility Guarantees
1. **Existing API contracts preserved**: `/api/v1/auth/*`, `/api/v1/profile`, `/api/v1/careers`, `/api/v1/skills`, `/api/v1/quiz/*`, `/api/v1/analysis`, `/api/v1/roadmap/*`, `/api/v1/progress`, `/api/v1/planner` continue to operate identically for existing engineering accounts (`aarav.demo@campus360.in` and any registered student).
2. **Existing database rows preserved**: New foreign keys added to `student_profiles`, `career_paths`, `skills`, and `users` are nullable or safely defaulted during migration, with automatic mapping of existing engineering records to the `Engineering and Technology` domain.
3. **Single Deterministic Competency Engine**: `backend/app/engine/` remains the sole source of truth for claimed vs. evidenced coverage, effective levels, confidence tiers (`0.3 / 0.6 / 0.8 / 1.0`), DAG cycle checks, prerequisite locking, and priority ranking (`weight * gap * (1 + dependents)`).

## 2. Universal Hierarchy
```text
Education System / Pathway (Academic | Polytechnic/Vocational | Professional Certification)
  └── Education Domain (Engineering, Arts & Humanities, Science, Commerce, Management, Healthcare, Law, Agriculture, Architecture & Design, Polytechnic)
        └── Discipline (e.g., ECE, Accounting, Nursing, Corporate Law, UX/UI Design)
              └── Degree / Qualification (e.g., B.Tech, B.Com, B.Sc Nursing, LLB, Diploma)
                    └── Department / School
                          └── Specialization (optional)
                                └── Target Career(s) (1..3 via M15 multi-career goals)
                                      └── Reusable Competency Mapping (14 competency families)
                                            ├── Configurable Assessments (MCQ, written, case study, practical, portfolio, instructor review)
                                            ├── Projects & Research Lab
                                            ├── Gap Analysis & Personalized Roadmap
                                            └── Career Readiness, Mentorship & Placement Prep
```

## 3. Role & Tenant Architecture (M19 & M23)
- Roles (`users.role`): `student` (default), `mentor`, `faculty`, `dept_admin`, `institution_admin`, `super_admin`.
- Multi-tenancy (`users.institution_id`, `institutions`, `campuses`, `cohorts`): Every institutional endpoint verifies `institution_id` scoping; `super_admin` alone spans institutions; students retain control over consent-gated mentor sharing (`mentor_relationships.consent_granted`).

## 4. Content Governance Layer
Every career, competency, and global pathway record carries structured provenance metadata (`source_title`, `source_url`, `source_type`, `jurisdiction`, `verification_status`, `reviewer`, `last_reviewed_at`, `next_review_at`, `content_version`) so unverified guidance is transparently distinguished from verified standards.
