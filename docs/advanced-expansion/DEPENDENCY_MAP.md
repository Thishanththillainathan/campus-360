# CAMPUS 360 — Milestone Dependency Map (M11–M25)

```text
M1–M10 Baseline (Verified)
  │
  ├──▶ M11 Universal Education Architecture (Taxonomy + Onboarding + Admin CRUD)
  │       │
  │       ├──▶ M12 Career Intelligence Engine (Multi-domain Careers + Compare + Provenance)
  │       │       │
  │       │       ├──▶ M13 Universal Competency Database (14 Families + Reusable Mappings)
  │       │       │       │
  │       │       │       ├──▶ M14 Advanced Skill Assessment (Multi-mode + Rubrics + Accommodations)
  │       │       │       │       │
  │       │       │       │       ├──▶ M15 Multi-Career Gap Analysis (Up to 3 Targets + Shared Skills)
  │       │       │       │       │       │
  │       │       │       │       │       └──▶ M16 Personalized Learning Intelligence (Schedules + Revision)
  │       │       │       │       │
  │       │       │       │       └──▶ M17 Projects, Practical & Research Lab (Submissions + Portfolio)
  │       │       │       │               │
  │       │       │       │               └──▶ M18 Internship & Placement Readiness (Resume, Interview, JD Map, Tracker)
  │       │       │       │
  │       │       │       └──▶ M21 Global Education & Career Pathways (Jurisdiction Rules + Sources)
  │       │
  │       └──▶ M19 Mentor & Faculty Ecosystem (RBAC + Consent + Sessions + Audit)
  │               │
  │               ├──▶ M20 Community & Collaboration (Study Groups + Peer Review + Moderation)
  │               └──▶ M23 Institution & Administration Platform (Tenants + Cohorts + Isolation)
  │                       │
  │                       └──▶ M24 Advanced Analytics & Quality Intelligence (Aggregates + Staleness)
  │
  ├──▶ M22 Accessibility & Multilingual Learning (EN / TA / HI + Text Sizing + WCAG)
  │
  └──▶ M25 Production-Grade Ecosystem Release (8 Cross-Disciplinary E2E Journeys + Full Audit)
```

## Critical Path Rules
1. **M11–M13** establish the normalized taxonomy, career provenance, and reusable competency catalog before multi-mode assessments (M14) and multi-career gap analysis (M15).
2. **M19** establishes RBAC (`student`, `mentor`, `faculty`, `dept_admin`, `institution_admin`, `super_admin`) and audit trails used by M17 faculty reviews, M20 moderation, M23 tenant admin, and M24 institutional analytics.
3. **M15** and **M16** strictly wrap the existing `backend/app/engine/` modules rather than duplicating scoring formulas.
