# CAMPUS 360 — Demo Guide & 10-Slide Deck Outline

## 1. Safe Demo Account Setup
Run locally (or once against production DB) to create an explicit demo account whose evidence is flagged `is_demo=True`:
```powershell
cd backend
.\.venv\Scripts\python.exe -m app.db.seed_demo
```
- **Demo Email:** `aarav.demo@campus360.in`
- **Demo Password:** `DemoUser#2026`
- **Persona:** Aarav Sharma (3rd-year ECE, NIT Trichy), targeting **Embedded Systems Engineer**.

---

## 2. Polished Three-Minute Live Presentation Script (`<= 3:00`)
1. **[0:00–0:25] Landing & Hook (`/`):**
   > *"Every semester, millions of students collect course certificates, YouTube tutorials, and class credits—yet still don't know if they are genuinely ready for a job. Self-reported confidence hides real skill gaps. This is **CAMPUS 360**, an evidence-first career readiness platform built on a pure deterministic competency engine—zero black-box AI guesses."*
2. **[0:25–0:50] Demo Login & Dashboard (`/login`, `/dashboard`):**
   > *"Let's sign in as Aarav, a 3rd-year ECE student targeting Embedded Systems Engineer. Immediately on his dashboard, notice the gap: his **Claimed Readiness** is much higher than his **Evidenced Readiness**, because self-reported skills only earn `0.30` confidence until backed by server-graded quizzes, tasks, or project links."*
3. **[0:50–1:30] Explainable Gap Analysis (`/gaps`):**
   > *"Opening Gap Analysis shows why every number exists. If we expand **'Why this score?'**, you see the exact formula: `priority = weight × gap × (1 + downstream dependents)`. And notice **CAN Bus** is automatically **Locked**—Aarav can't mark it done until Embedded C and UART/SPI/I2C reach verified level 2."*
4. **[1:30–2:10] Live Verification & Recalculation (`/assess`):**
   > *"In Skill Assessment, Aarav takes a server-graded MCQ quiz—answers are never sent to the browser before submission—and attaches a GitHub project URL. Instantly, our deterministic engine recalculates his profile, displays a live before/after diff banner, upgrades confidence up to `1.00`, and unlocks downstream skills."*
5. **[2:10–2:40] Prerequisite-Aware Roadmap & Planner (`/roadmap`, `/planner`):**
   > *"His Adaptive Roadmap groups remaining gaps by topological DAG depth alongside a modality-aware weekly study schedule built from his 12-hour budget. Locked tasks return `409 Conflict` if forced prematurely; completing unlocked milestones recalculates his progress chart and syncs directly with his Study Planner."*
6. **[2:40–3:00] Universal Scale & Close (`/careers`, `/placement`, `/governance`):**
   > *"CAMPUS 360 isn't limited to software or ECE—it spans **10 academic and vocational domains, 34 career tracks, and 84 competencies**, complete with a deterministic JD matcher, consent-gated mentorship, `k≥3` privacy-protected institutional analytics, and English/Tamil/Hindi accessibility support. Honest evidence, transparent math, ready from classroom to career."*

---

## 3. 10-Slide Deck Outline
1. **Title:** CAMPUS 360 — *From Classroom Learning to Career Readiness* (Student Life & Learning, Rack It Up 2026).
2. **The Problem:** Indian engineering students juggle courses, YouTube, and labs with no honest way to measure job-ready evidence.
3. **Why Existing Trackers Fail:** Static checklists and opaque AI scores inflate confidence without verifying foundations or prerequisites.
4. **Meet Aarav (User Persona):** 3rd-year ECE student targeting Embedded Systems Engineer — thinks he knows C & UART, needs proof.
5. **The Solution:** Assessment -> Verification (Quizzes + Projects) -> Explainable Gap Engine -> Prerequisite-Aware Roadmap -> Planner.
6. **Core Differentiator (Deterministic Engine):** Pure Python math (`0.3 / 0.6 / 0.8 / 1.0` confidence tiers, quiz caps, DAG locks, priority `w × gap × (1 + deps)`).
7. **Live Architecture & Security:** React + Vite + Tailwind | FastAPI + Alembic (`0016`) + PostgreSQL 16 | Bcrypt, short-lived JWT, server-side revocation, consent-gated mentorship, cross-tenant RBAC, and `k>=3` cohort privacy.
8. **Demo Walkthrough Highlights:** Claimed vs Evidenced gap, CAN Bus lock reason, live recalculation diff on quiz/task completion, and 10-domain career explorer.
9. **Verification & Quality:** `48` backend Pytest tests (unit + 10-domain/8-persona E2E + security/tenant isolation regressions), `8` Vitest frontend tests across `4` files, production `vite build`, accessible AA theme (`EN/TA/HI`).
10. **Roadmap Beyond Hackathon:** Automated GitHub repository verification, dedicated institution/mentor admin UI over existing RBAC APIs, full UI localization, and spaced-repetition mastery decay.

---

## 4. Technical Differentiators, Limitations & Future Improvements
- **Differentiators:** Zero-LLM deterministic scoring, full formula explainability per skill, DAG cycle validation + automatic lock enforcement (`409` on locked task completion).
- **Known Limitations (Phase 1):** Project URLs are currently validated syntactically (`http://`/`https://`) without automated GitHub code inspection; seeded quiz bank has 2–3 questions per skill.
- **Future Improvements (Phase 2+ — Not yet built):** Academic attendance/marks tracker, curated verified opportunities feed, spaced-repetition quiz decay, read-only GitHub repo verification, and mentor sign-off tier.
