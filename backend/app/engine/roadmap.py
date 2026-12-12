"""Pure Python prerequisite-aware roadmap staging and recalculation diff logic."""

from collections import defaultdict

from app.engine.graph import validate_acyclic_and_depths
from app.engine.types import (
    GapAnalysisResult,
    PrerequisiteEdge,
    RecalculationDiff,
    RoadmapStagePlan,
)

STAGE_TITLES = {
    0: "Stage 1 · Core Foundations",
    1: "Stage 2 · Applied Systems",
    2: "Stage 3 · Integration & Protocols",
    3: "Stage 4 · Specialization & Mastery",
}


def build_roadmap_stages(
    analysis: GapAnalysisResult,
    edges: list[PrerequisiteEdge],
) -> list[RoadmapStagePlan]:
    """
    Group unmet competencies (`gap > 0`) into ordered learning stages by topological depth,
    sorting skills inside each stage by descending priority and lower estimated effort.
    """
    all_slugs = {s.skill_slug for s in analysis.skills}
    if not all_slugs:
        return []

    scoped_edges = [
        e for e in edges if e.skill_slug in all_slugs and e.prerequisite_slug in all_slugs
    ]
    depths = validate_acyclic_and_depths(all_slugs, scoped_edges)

    unmet_by_depth: dict[int, list] = defaultdict(list)
    for skill in analysis.prioritized_gaps:
        depth = depths.get(skill.skill_slug, 0)
        unmet_by_depth[depth].append(skill)

    stages: list[RoadmapStagePlan] = []
    for stage_idx, depth in enumerate(sorted(unmet_by_depth.keys()), start=1):
        ordered_skills = sorted(
            unmet_by_depth[depth],
            key=lambda s: (-s.priority_score, s.estimated_effort_hours, s.skill_name),
        )
        title = STAGE_TITLES.get(depth, f"Stage {stage_idx} · Advanced Track (Depth {depth})")
        stages.append(
            RoadmapStagePlan(
                stage_number=stage_idx,
                depth=depth,
                title=title,
                skill_slugs=[s.skill_slug for s in ordered_skills],
            )
        )

    return stages


def compute_recalculation_diff(
    before: GapAnalysisResult,
    after: GapAnalysisResult,
) -> RecalculationDiff:
    """Compute human-readable before/after diff when new evidence triggers recalculation."""
    before_locked = {s.skill_slug for s in before.skills if s.is_locked}
    after_unlocked = {s.skill_slug for s in after.skills if not s.is_locked}
    newly_unlocked = sorted(before_locked & after_unlocked)

    top_after = [s.skill_name for s in after.prioritized_gaps[:3]]
    delta = round(after.evidenced_coverage - before.evidenced_coverage, 2)

    parts = [
        f"Evidenced coverage {before.evidenced_coverage:.1f}% -> {after.evidenced_coverage:.1f}% ({delta:+.1f}%)"
    ]
    if newly_unlocked:
        name_map = {s.skill_slug: s.skill_name for s in after.skills}
        unlocked_names = [name_map[slug] for slug in newly_unlocked]
        parts.append(f"Unlocked: {', '.join(unlocked_names)}")

    return RecalculationDiff(
        claimed_before=before.claimed_coverage,
        claimed_after=after.claimed_coverage,
        evidenced_before=before.evidenced_coverage,
        evidenced_after=after.evidenced_coverage,
        evidenced_delta=delta,
        newly_unlocked_skills=newly_unlocked,
        reordered_top_priorities=top_after,
        summary="; ".join(parts),
    )
