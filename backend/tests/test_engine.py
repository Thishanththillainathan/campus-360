import pytest

from app.engine.competency import (
    compute_effective_level,
    compute_evidence_confidence,
    compute_quiz_cap,
    evaluate_career_readiness,
)
from app.engine.graph import CycleDetectedError, count_all_downstream_dependents
from app.engine.roadmap import build_roadmap_stages, compute_recalculation_diff
from app.engine.types import PrerequisiteEdge, SkillRequirementInput


def test_evidence_confidence_tiers_and_project_edge_case():
    assert compute_evidence_confidence(False, False, None) == (0.3, "self_reported_only")
    assert compute_evidence_confidence(True, False, None) == (0.6, "task_completed")
    # Project URL without a passed quiz stays at task-completed tier (0.6)
    assert compute_evidence_confidence(False, True, None) == (0.6, "project_url_only")
    assert compute_evidence_confidence(False, True, 65.0) == (0.6, "project_url_only")
    assert compute_evidence_confidence(False, False, 70.0) == (0.8, "quiz_passed")
    assert compute_evidence_confidence(False, True, 70.0) == (1.0, "quiz_passed_and_project")


def test_quiz_caps_and_effective_level_never_exceeds_claimed():
    assert compute_quiz_cap(None) is None
    assert compute_quiz_cap(49.9) == 1
    assert compute_quiz_cap(50.0) == 2
    assert compute_quiz_cap(69.9) == 2
    assert compute_quiz_cap(70.0) == 3
    assert compute_quiz_cap(89.9) == 3
    assert compute_quiz_cap(90.0) == 4

    # Without evidence: min(claimed, 1)
    assert compute_effective_level(4, False, False, None) == (1, None)
    assert compute_effective_level(0, False, False, None) == (0, None)
    # Task/project without quiz: min(claimed, 2)
    assert compute_effective_level(4, True, False, None) == (2, None)
    assert compute_effective_level(1, False, True, None) == (1, None)
    # Quiz caps effective level AND effective never exceeds claimed
    assert compute_effective_level(4, False, False, 40.0) == (1, 1)
    assert compute_effective_level(1, False, False, 95.0) == (1, 4)
    assert compute_effective_level(3, False, True, 92.0) == (3, 4)
    assert compute_effective_level(4, False, True, 92.0) == (4, 4)


def test_coverage_math_known_inputs():
    inputs = [
        SkillRequirementInput(
            skill_slug="c-prog",
            skill_name="C Programming",
            category="Programming",
            required_level=4,
            importance_weight=3,
            claimed_level=4,
            has_project_url=True,
            best_quiz_score=90.0,  # eff=4, conf=1.0 -> 3 * 1.0 * 1.0 = 3.0
        ),
        SkillRequirementInput(
            skill_slug="uart",
            skill_name="UART",
            category="Protocols",
            required_level=4,
            importance_weight=1,
            claimed_level=4,  # claimed ratio 1.0 -> 1 * 1.0 = 1.0
            has_completed_task=False,
            has_project_url=False,
            best_quiz_score=None,  # eff=1, conf=0.3 -> 1 * (1/4) * 0.3 = 0.075
        ),
    ]
    res = evaluate_career_readiness("embedded", inputs, [])
    # total weight = 4; claimed = (3*1 + 1*1)/4 = 100%
    assert res.claimed_coverage == 100.0
    # evidenced = (3.0 + 0.075) / 4 = 3.075 / 4 = 76.875% -> 76.88
    assert res.evidenced_coverage == 76.88
    assert res.coverage_gap == 23.12


def test_locking_dependents_priority_and_tiebreak():
    inputs = [
        SkillRequirementInput(
            skill_slug="c",
            skill_name="C",
            category="Core",
            required_level=4,
            importance_weight=2,
            claimed_level=1,  # eff=1 -> gap 3, deps 2 -> priority 2*3*(1+2)=18
            estimated_effort_hours=6,
        ),
        SkillRequirementInput(
            skill_slug="uart",
            skill_name="UART",
            category="Bus",
            required_level=3,
            importance_weight=2,
            claimed_level=1,  # eff=1 -> gap 2, deps 1 -> priority 2*2*(1+1)=8
            estimated_effort_hours=4,
        ),
        SkillRequirementInput(
            skill_slug="can",
            skill_name="CAN Bus",
            category="Bus",
            required_level=3,
            importance_weight=2,
            claimed_level=0,  # eff=0 -> gap 3, deps 0 -> priority 2*3*(1+0)=6
            estimated_effort_hours=5,
        ),
        SkillRequirementInput(
            skill_slug="git",
            skill_name="Git",
            category="Tooling",
            required_level=3,
            importance_weight=2,
            claimed_level=0,  # eff=0 -> gap 3, deps 0 -> priority 6 (ties CAN, lower effort 2<5!)
            estimated_effort_hours=2,
        ),
    ]
    edges = [
        PrerequisiteEdge("uart", "c", min_level=2),
        PrerequisiteEdge("can", "c", min_level=2),
        PrerequisiteEdge("can", "uart", min_level=2),
    ]
    res = evaluate_career_readiness("embedded", inputs, edges)
    by_slug = {s.skill_slug: s for s in res.skills}

    assert by_slug["c"].is_locked is False
    assert by_slug["uart"].is_locked is True
    assert by_slug["uart"].unmet_prerequisites == ["c"]
    assert by_slug["can"].is_locked is True
    assert by_slug["can"].unmet_prerequisites == ["c", "uart"]

    # Priority ordering + tie-break on lower estimated effort (git 2h before can 5h)
    assert [s.skill_slug for s in res.prioritized_gaps] == ["c", "uart", "git", "can"]
    assert by_slug["c"].priority_score == 18.0
    assert by_slug["uart"].priority_score == 8.0
    assert by_slug["git"].priority_score == 6.0


def test_cycle_detection_and_deterministic_roadmap_recalculation():
    with pytest.raises(CycleDetectedError):
        count_all_downstream_dependents(
            {"x", "y"},
            [PrerequisiteEdge("x", "y"), PrerequisiteEdge("y", "x")],
        )

    edges = [
        PrerequisiteEdge("embedded-c", "c-prog", min_level=2),
        PrerequisiteEdge("can-bus", "embedded-c", min_level=2),
    ]
    before_inputs = [
        SkillRequirementInput("c-prog", "C", "Core", 3, 3, claimed_level=3),
        SkillRequirementInput("embedded-c", "Embedded C", "FW", 3, 3, claimed_level=2),
        SkillRequirementInput("can-bus", "CAN Bus", "Bus", 3, 2, claimed_level=0),
    ]
    before = evaluate_career_readiness("embedded", before_inputs, edges)
    stages = build_roadmap_stages(before, edges)
    assert [st.depth for st in stages] == [0, 1, 2]
    assert stages[0].skill_slugs == ["c-prog"]
    assert stages[2].skill_slugs == ["can-bus"]

    # Student proves C with quiz >= 70% + project URL -> unlocks Embedded C!
    after_inputs = [
        SkillRequirementInput(
            "c-prog",
            "C",
            "Core",
            3,
            3,
            claimed_level=3,
            has_project_url=True,
            best_quiz_score=85.0,
        ),
        SkillRequirementInput("embedded-c", "Embedded C", "FW", 3, 3, claimed_level=2),
        SkillRequirementInput("can-bus", "CAN Bus", "Bus", 3, 2, claimed_level=0),
    ]
    after = evaluate_career_readiness("embedded", after_inputs, edges)
    diff = compute_recalculation_diff(before, after)
    assert diff.evidenced_after > diff.evidenced_before
    assert diff.newly_unlocked_skills == ["embedded-c"]

    # Determinism check: identical inputs produce identical outputs
    after_repeat = evaluate_career_readiness("embedded", after_inputs, edges)
    assert after == after_repeat
