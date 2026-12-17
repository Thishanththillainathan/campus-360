"""Deterministic Career Readiness Scoring Engine for Module 9."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ReadinessWeights:
    verified_skills: float = 0.35
    assessments: float = 0.20
    projects: float = 0.15
    certificates: float = 0.10
    placement: float = 0.10
    roadmap: float = 0.10

    def normalized(self) -> "ReadinessWeights":
        total = (
            self.verified_skills
            + self.assessments
            + self.projects
            + self.certificates
            + self.placement
            + self.roadmap
        )
        if total <= 0:
            return ReadinessWeights()
        return ReadinessWeights(
            verified_skills=self.verified_skills / total,
            assessments=self.assessments / total,
            projects=self.projects / total,
            certificates=self.certificates / total,
            placement=self.placement / total,
            roadmap=self.roadmap / total,
        )


@dataclass(frozen=True)
class ReadinessComponentBreakdown:
    key: str
    label: str
    raw_score: float
    weight: float
    weighted_contribution: float
    explanation: str


@dataclass(frozen=True)
class ReadinessResult:
    total_score: float
    tier: str
    formula_summary: str
    components: list[ReadinessComponentBreakdown]
    verified_skills_score: float
    assessments_score: float
    projects_score: float
    certificates_score: float
    placement_score: float
    roadmap_score: float


def compute_career_readiness_score(
    *,
    evidenced_coverage: float,
    required_skill_count: int,
    passed_assessments_count: int,
    avg_best_quiz_score: float,
    approved_project_skills_count: int,
    pending_project_count: int,
    verified_certificates_count: int,
    pending_certificates_count: int,
    best_placement_score: float,
    completed_prep_tasks: int,
    total_prep_tasks: int,
    completed_roadmap_items: int,
    total_roadmap_items: int,
    weights: ReadinessWeights | None = None,
) -> ReadinessResult:
    """Compute a transparent, deterministic Career Readiness Score (0..100).

    Explicitly separates verified evidence from pending or self-declared records.
    """
    w = (weights or ReadinessWeights()).normalized()
    req_count = max(1, required_skill_count)

    # 1. Verified Skills (from deterministic competency engine evidenced coverage)
    verified_skills_score = round(max(0.0, min(100.0, evidenced_coverage)), 2)

    # 2. Assessments (50% passed skill coverage + 50% normalized quiz quality)
    passed_ratio = min(1.0, passed_assessments_count / req_count) * 100.0
    assessments_score = round(
        0.5 * passed_ratio + 0.5 * max(0.0, min(100.0, avg_best_quiz_score)),
        2,
    )

    # 3. Verified Project Evidence (ONLY reviewer-approved evidence contributes points)
    projects_score = round(min(100.0, (approved_project_skills_count / min(3, req_count)) * 100.0), 2)

    # 4. Verified Certificates (each verified credential adds 50 pts up to 100; pending/revoked = 0)
    certificates_score = round(min(100.0, verified_certificates_count * 50.0), 2)

    # 5. Placement Readiness (60% best mock score + 40% prep task completion ratio)
    prep_ratio = (completed_prep_tasks / total_prep_tasks * 100.0) if total_prep_tasks > 0 else 0.0
    placement_score = round(
        0.6 * max(0.0, min(100.0, best_placement_score)) + 0.4 * prep_ratio,
        2,
    )

    # 6. Roadmap & Milestone Completion
    roadmap_score = (
        round(min(100.0, (completed_roadmap_items / total_roadmap_items) * 100.0), 2)
        if total_roadmap_items > 0
        else 0.0
    )

    components = [
        ReadinessComponentBreakdown(
            key="verified_skills",
            label="Verified Competencies",
            raw_score=verified_skills_score,
            weight=round(w.verified_skills, 4),
            weighted_contribution=round(verified_skills_score * w.verified_skills, 2),
            explanation=f"{verified_skills_score:.1f}% evidence-backed coverage across {req_count} career skills.",
        ),
        ReadinessComponentBreakdown(
            key="assessments",
            label="Skill Assessments",
            raw_score=assessments_score,
            weight=round(w.assessments, 4),
            weighted_contribution=round(assessments_score * w.assessments, 2),
            explanation=(
                f"{passed_assessments_count}/{req_count} required skills verified by passing quizzes "
                f"(avg score {avg_best_quiz_score:.1f}%)."
            ),
        ),
        ReadinessComponentBreakdown(
            key="projects",
            label="Verified Project Evidence",
            raw_score=projects_score,
            weight=round(w.projects, 4),
            weighted_contribution=round(projects_score * w.projects, 2),
            explanation=(
                f"{approved_project_skills_count} career skill(s) backed by reviewer-approved projects"
                + (
                    f" ({pending_project_count} project evidence item(s) awaiting review; excluded until approved)."
                    if pending_project_count > 0
                    else "."
                )
            ),
        ),
        ReadinessComponentBreakdown(
            key="certificates",
            label="Verified Certificates",
            raw_score=certificates_score,
            weight=round(w.certificates, 4),
            weighted_contribution=round(certificates_score * w.certificates, 2),
            explanation=(
                f"{verified_certificates_count} verified certificate(s)"
                + (
                    f" ({pending_certificates_count} pending verification; excluded until verified)."
                    if pending_certificates_count > 0
                    else "."
                )
            ),
        ),
        ReadinessComponentBreakdown(
            key="placement",
            label="Placement Preparation",
            raw_score=placement_score,
            weight=round(w.placement, 4),
            weighted_contribution=round(placement_score * w.placement, 2),
            explanation=(
                f"Best placement mock score {best_placement_score:.1f}% and "
                f"{completed_prep_tasks}/{total_prep_tasks} prep tasks done."
            ),
        ),
        ReadinessComponentBreakdown(
            key="roadmap",
            label="Learning Roadmap",
            raw_score=roadmap_score,
            weight=round(w.roadmap, 4),
            weighted_contribution=round(roadmap_score * w.roadmap, 2),
            explanation=f"{completed_roadmap_items}/{total_roadmap_items} roadmap tasks & milestones completed.",
        ),
    ]

    total_score = round(sum(c.weighted_contribution for c in components), 2)
    total_score = max(0.0, min(100.0, total_score))

    if total_score >= 85.0:
        tier = "Career Ready"
    elif total_score >= 65.0:
        tier = "Interview Ready"
    elif total_score >= 40.0:
        tier = "Developing"
    else:
        tier = "Foundation"

    formula_summary = (
        f"{w.verified_skills*100:.0f}% Verified Skills + "
        f"{w.assessments*100:.0f}% Assessments + "
        f"{w.projects*100:.0f}% Approved Projects + "
        f"{w.certificates*100:.0f}% Verified Certificates + "
        f"{w.placement*100:.0f}% Placement Prep + "
        f"{w.roadmap*100:.0f}% Roadmap"
    )

    return ReadinessResult(
        total_score=total_score,
        tier=tier,
        formula_summary=formula_summary,
        components=components,
        verified_skills_score=verified_skills_score,
        assessments_score=assessments_score,
        projects_score=projects_score,
        certificates_score=certificates_score,
        placement_score=placement_score,
        roadmap_score=roadmap_score,
    )
