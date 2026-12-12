# CAMPUS 360 — Deterministic Competency Engine

Location: `backend/app/engine/` (`types.py`, `graph.py`, `competency.py`, `roadmap.py`).

## Core Rules
- **No LLM / No I/O:** Identical inputs always produce identical outputs.
- **Scale:** `0–4` proficiency levels.

### 1. Evidence Confidence Tiers
Highest applicable tier per skill:
- `0.3` — Self-reported only
- `0.6` — Completed learning task **or** project URL attached without a passing quiz (conservative default)
- `0.8` — Passed skill quiz (`score >= 70%`)
- `1.0` — Passed skill quiz (`score >= 70%`) **and** project URL attached

### 2. Effective Level & Quiz Caps
Effective level never exceeds `claimed_level`:
- With quiz attempt: `effective_level = min(claimed_level, quiz_cap)`
  - `< 50%` → cap `1`
  - `50–69%` → cap `2` (does not count as passing)
  - `70–89%` → cap `3` (passing)
  - `>= 90%` → cap `4` (passing)
- Without quiz, with task or project URL: `min(claimed_level, 2)`
- Without any evidence: `min(claimed_level, 1)`

### 3. Career Coverage Formulas
- `claimed_coverage = 100 * sum(w * min(C / R, 1)) / sum(w)`
- `evidenced_coverage = 100 * sum(w * min(effective / R, 1) * confidence) / sum(w)`

### 4. Prerequisite DAG & Priority Formula
- `validate_acyclic_and_depths()` raises `CycleDetectedError` on cycles and computes topological depths.
- A skill is locked if any prerequisite's `effective_level < min_level` (default `2`).
- Priority score: `priority = w * gap * (1 + dependents)`, where `gap = max(R - effective, 0)` and `dependents` is the count of unique downstream skills depending directly or transitively on the skill. Ties break by lower `estimated_effort_hours`.
