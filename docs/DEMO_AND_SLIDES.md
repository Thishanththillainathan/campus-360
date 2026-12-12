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

## 2. Three-Minute Live Demo Script (`<= 3:00`)
1. **[0:00–0:25] Landing & Problem:** Show the CAMPUS 360 landing screen. Explain the Indian student reality: students list skills from lectures and tutorials, but self-reported confidence hides real readiness gaps.
2. **[0:25–0:55] Register / Sign In & Onboarding:** Sign in (or register a fresh account) and show Onboarding selecting *Embedded Systems Engineer* + weekly hours.
3. **[0:55–1:35] Assessment vs. Gap Analysis:** Open `/assess` -> rate C Programming (4), Embedded C (3), UART/SPI/I2C (3). Switch to `/gaps` -> point out Claimed Coverage is high while Evidenced Coverage is low (`confidence 0.30`), and expand **"Why this score?"** to show exact `w × gap × (1 + dependents)` math and **CAN Bus locked** (`Needs Embedded C level 2, UART/SPI/I2C level 2`).
4. **[1:35–2:20] Evidence & Recalculation:** Return to `/assess`, pass the C Programming MCQ quiz (server-graded) and attach a GitHub repo URL -> live `DiffBanner` shows evidenced coverage jumping (`0.30 -> 1.00` confidence) and **Embedded C unlocking**.
5. **[2:20–3:00] Adaptive Roadmap, Dashboard & Planner:** Open `/roadmap` -> complete an unlocked task -> watch readiness recalculate and progress chart update on `/dashboard`, then schedule the next milestone in `/planner`.

---

## 3. 10-Slide Deck Outline
1. **Title:** CAMPUS 360 — *From Classroom Learning to Career Readiness* (Student Life & Learning, Rack It Up 2026).
2. **The Problem:** Indian engineering students juggle courses, YouTube, and labs with no honest way to measure job-ready evidence.
3. **Why Existing Trackers Fail:** Static checklists and opaque AI scores inflate confidence without verifying foundations or prerequisites.
4. **Meet Aarav (User Persona):** 3rd-year ECE student targeting Embedded Systems Engineer — thinks he knows C & UART, needs proof.
5. **The Solution:** Assessment -> Verification (Quizzes + Projects) -> Explainable Gap Engine -> Prerequisite-Aware Roadmap -> Planner.
6. **Core Differentiator (Deterministic Engine):** Pure Python math (`0.3 / 0.6 / 0.8 / 1.0` confidence tiers, quiz caps, DAG locks, priority `w × gap × (1 + deps)`).
7. **Live Architecture & Security:** React + Vite + Tailwind | FastAPI + Alembic + PostgreSQL 16 | Bcrypt, short-lived JWT, server-side revocation, strict user isolation.
8. **Demo Walkthrough Highlights:** Claimed vs Evidenced gap, CAN Bus lock reason, live recalculation diff on quiz/task completion.
9. **Verification & Quality:** 17 backend Pytest tests (unit + E2E + cross-user isolation), 4 Vitest frontend tests, accessible AA theme.
10. **Roadmap Beyond MVP (Clearly Scoped):** Phase 2 Academic Tracker & Verified Opportunities; Phase 4–5 Institutional Cohort & Mentor Verification Layer.

---

## 4. Technical Differentiators, Limitations & Future Improvements
- **Differentiators:** Zero-LLM deterministic scoring, full formula explainability per skill, DAG cycle validation + automatic lock enforcement (`409` on locked task completion).
- **Known Limitations (Phase 1):** Project URLs are currently validated syntactically (`http://`/`https://`) without automated GitHub code inspection; seeded quiz bank has 2–3 questions per skill.
- **Future Improvements (Phase 2+ — Not yet built):** Academic attendance/marks tracker, curated verified opportunities feed, spaced-repetition quiz decay, read-only GitHub repo verification, and mentor sign-off tier.
