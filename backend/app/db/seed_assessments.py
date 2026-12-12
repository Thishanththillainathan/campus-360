"""Idempotent seeder for M14 discipline-configurable assessment templates."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.advanced_learning import AssessmentTemplate
from app.models.career import Skill

ASSESSMENT_TEMPLATES_SEED = [
    {
        "skill_slug": "embedded-c",
        "assessment_type": "practical",
        "title": "Bare-Metal GPIO & MMIO Register Practical",
        "instructions": "Submit a link or summary demonstrating bit-masked MMIO register setup without vendor HAL.",
        "rubric": [
            {"criterion": "Correct volatile MMIO pointer usage", "max_points": 40},
            {"criterion": "Non-destructive bit masking (&=, |=)", "max_points": 40},
            {"criterion": "Header modularity & documentation", "max_points": 20},
        ],
    },
    {
        "skill_slug": "financial-accounting",
        "assessment_type": "case_study",
        "title": "Three-Statement Reconciliation & Ratio Case Study",
        "instructions": "Analyze a company's annual report and explain cash-flow vs net-income divergence.",
        "rubric": [
            {"criterion": "Accurate liquidity & solvency ratios", "max_points": 40},
            {"criterion": "Working capital reconciliation", "max_points": 40},
            {"criterion": "Clear executive notes & assumptions", "max_points": 20},
        ],
    },
    {
        "skill_slug": "statutory-legal-research",
        "assessment_type": "written",
        "title": "IRAC Statutory Interpretation Memo",
        "instructions": "Draft a structured IRAC memo citing primary statutory provisions and open compliance risks.",
        "rubric": [
            {"criterion": "Clear Issue & governing Rule citations", "max_points": 40},
            {"criterion": "Structured Application to facts", "max_points": 40},
            {"criterion": "Balanced Conclusion & scope caveats", "max_points": 20},
        ],
    },
    {
        "skill_slug": "clinical-patient-safety",
        "assessment_type": "case_study",
        "title": "SBAR Clinical Handoff & Safety Verification Exercise",
        "instructions": "Document a structured SBAR escalation brief and two-identifier safety verification checklist.",
        "rubric": [
            {"criterion": "Complete SBAR sections", "max_points": 50},
            {"criterion": "Patient safety & escalation accuracy", "max_points": 50},
        ],
    },
    {
        "skill_slug": "behavioral-case-formulation",
        "assessment_type": "case_study",
        "title": "Anonymized Biopsychosocial Case Formulation",
        "instructions": "Prepare an objective intake summary distinguishing observations from specialist referral triggers.",
        "rubric": [
            {"criterion": "Objective behavioral documentation", "max_points": 50},
            {"criterion": "Ethical & referral boundary clarity", "max_points": 50},
        ],
    },
    {
        "skill_slug": "user-research-usability",
        "assessment_type": "portfolio",
        "title": "Usability Test Synthesis & Heuristic Review Portfolio",
        "instructions": "Attach a portfolio link summarizing 3 usability sessions, task success rates, and severity-ranked fixes.",
        "rubric": [
            {"criterion": "Non-leading task protocol", "max_points": 35},
            {"criterion": "Evidence-backed usability findings", "max_points": 35},
            {"criterion": "Prioritized accessible redesign recommendations", "max_points": 30},
        ],
    },
    {
        "skill_slug": "cad-cam-gdt",
        "assessment_type": "project_eval",
        "title": "GD&T Manufacturing Drawing Evaluation",
        "instructions": "Provide a 3-2-1 datum scheme and tolerance stack-up justification for a mechanical bracket.",
        "rubric": [
            {"criterion": "Valid 3-2-1 datum scheme", "max_points": 50},
            {"criterion": "Manufacturable tolerance callouts", "max_points": 50},
        ],
    },
    {
        "skill_slug": "technical-communication",
        "assessment_type": "written",
        "title": "Executive BLUF Decision Brief",
        "instructions": "Write a <=400-word BLUF memo comparing two technical or business options with explicit caveats.",
        "rubric": [
            {"criterion": "Clear opening conclusion (BLUF)", "max_points": 40},
            {"criterion": "Evidence & limitation transparency", "max_points": 60},
        ],
    },
]


def seed_assessment_templates(db: Session) -> int:
    skills_by_slug = {s.slug: s for s in db.scalars(select(Skill)).all()}
    count = 0
    for item in ASSESSMENT_TEMPLATES_SEED:
        skill = skills_by_slug.get(item["skill_slug"])
        if skill is None:
            continue
        existing = db.scalar(
            select(AssessmentTemplate).where(
                AssessmentTemplate.skill_id == skill.id,
                AssessmentTemplate.title == item["title"],
            )
        )
        if existing is None:
            db.add(
                AssessmentTemplate(
                    skill_id=skill.id,
                    assessment_type=item["assessment_type"],
                    title=item["title"],
                    instructions=item["instructions"],
                    rubric_json=item["rubric"],
                    max_score=100,
                    passing_score=70.0,
                    version="v1.0",
                    accommodations_json={
                        "extra_time_allowed": True,
                        "screen_reader_alt": True,
                        "flexible_format": True,
                    },
                    is_active=True,
                )
            )
            count += 1
    db.commit()
    return count
