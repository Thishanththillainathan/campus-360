"""Optional idempotent demo account seeder (explicitly flagged as Demo data)."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.seed import seed_database
from app.db.session import SessionLocal
from app.models.assessment import QuizAttempt, SkillEvidence, StudentSkill
from app.models.career import Skill
from app.models.user import StudentProfile, User
from app.services.analysis_service import record_recalculation_snapshot, run_gap_analysis_for_user
from app.services.roadmap_service import generate_roadmap

DEMO_EMAIL = "aarav.demo@campus360.in"
DEMO_PASSWORD = "DemoUser#2026"


def seed_demo_persona(db: Session) -> str:
    seed_database(db)

    user = db.scalar(select(User).where(User.email == DEMO_EMAIL))
    if user is None:
        user = User(
            email=DEMO_EMAIL,
            full_name="Aarav Sharma (Demo)",
            hashed_password=hash_password(DEMO_PASSWORD),
            is_active=True,
        )
        db.add(user)
        db.flush()

        profile = StudentProfile(
            user_id=user.id,
            college="NIT Trichy",
            degree="B.Tech",
            department="Electronics & Communication (ECE)",
            academic_year=3,
            semester=5,
            target_career_slug="embedded-systems-engineer",
            weekly_hours=12,
            career_goals="Build deterministic firmware and automotive CAN stacks.",
            interests="C, Python, Embedded Linux, RTOS",
            onboarding_completed=True,
        )
        db.add(profile)
        db.commit()
        db.refresh(user)

    claimed = {
        "c-programming": 4,
        "python-programming": 3,
        "digital-electronics": 3,
        "git-version-control": 3,
        "embedded-c": 3,
        "uart-spi-i2c": 2,
    }
    skills_by_slug = {
        s.slug: s
        for s in db.scalars(select(Skill).where(Skill.slug.in_(list(claimed.keys())))).all()
    }
    for slug, lvl in claimed.items():
        skill = skills_by_slug[slug]
        existing = db.scalar(
            select(StudentSkill).where(
                StudentSkill.user_id == user.id,
                StudentSkill.skill_id == skill.id,
            )
        )
        if existing is None:
            db.add(StudentSkill(user_id=user.id, skill_id=skill.id, claimed_level=lvl))

    # Add 1 passing quiz + 1 project evidence on C Programming (flagged is_demo=True)
    c_skill = skills_by_slug["c-programming"]
    existing_attempt = db.scalar(
        select(QuizAttempt).where(
            QuizAttempt.user_id == user.id,
            QuizAttempt.skill_id == c_skill.id,
        )
    )
    if existing_attempt is None:
        db.add(
            QuizAttempt(
                user_id=user.id,
                skill_id=c_skill.id,
                score_percent=100.0,
                correct_count=3,
                total_questions=3,
                passed=True,
                answers_json=[1, 1, 1],
            )
        )

    existing_ev = db.scalar(
        select(SkillEvidence).where(
            SkillEvidence.user_id == user.id,
            SkillEvidence.skill_id == c_skill.id,
            SkillEvidence.evidence_type == "project_url",
        )
    )
    if existing_ev is None:
        db.add(
            SkillEvidence(
                user_id=user.id,
                skill_id=c_skill.id,
                evidence_type="project_url",
                title="Demo data: Static Ring Buffer in C",
                url="https://github.com/example/c-ring-buffer-demo",
                notes="Demo data seeded for Aarav persona verification.",
                is_demo=True,
            )
        )

    db.commit()
    _, before, _ = run_gap_analysis_for_user(db, user)
    generate_roadmap(db, user, record_history=False)
    record_recalculation_snapshot(
        db,
        user,
        before=before,
        event_type="demo_seeded",
        event_summary="Demo data initialized for Embedded Systems Engineer",
    )
    return DEMO_EMAIL


if __name__ == "__main__":
    session = SessionLocal()
    try:
        email = seed_demo_persona(session)
        print(f"Seeded demo account: {email}")
    finally:
        session.close()
