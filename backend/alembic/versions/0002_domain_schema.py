"""Create domain tables for careers, skills, assessments, roadmaps, planner, and progress history.

Revision ID: 0002_domain_schema
Revises: 0001_auth_and_profile
Create Date: 2026-12-11
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_domain_schema"
down_revision: Union[str, Sequence[str], None] = "0001_auth_and_profile"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "career_paths",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=140), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("target_role_summary", sa.Text(), nullable=False),
        sa.Column("framework_version", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_career_paths_slug"), "career_paths", ["slug"], unique=True)

    op.create_table(
        "skills",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("name", sa.String(length=140), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_skills_slug"), "skills", ["slug"], unique=True)
    op.create_index(op.f("ix_skills_category"), "skills", ["category"], unique=False)

    op.create_table(
        "career_requirements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("career_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("required_level", sa.Integer(), nullable=False),
        sa.Column("importance_weight", sa.Integer(), nullable=False),
        sa.CheckConstraint("required_level >= 1 AND required_level <= 4", name="ck_req_level"),
        sa.CheckConstraint("importance_weight >= 1 AND importance_weight <= 3", name="ck_req_weight"),
        sa.ForeignKeyConstraint(["career_id"], ["career_paths.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("career_id", "skill_id", name="uq_career_requirement_career_skill"),
    )
    op.create_index(op.f("ix_career_requirements_career_id"), "career_requirements", ["career_id"], unique=False)
    op.create_index(op.f("ix_career_requirements_skill_id"), "career_requirements", ["skill_id"], unique=False)

    op.create_table(
        "skill_prerequisites",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("prerequisite_skill_id", sa.Uuid(), nullable=False),
        sa.Column("min_level", sa.Integer(), nullable=False),
        sa.CheckConstraint("skill_id != prerequisite_skill_id", name="ck_skill_prereq_no_self"),
        sa.CheckConstraint("min_level >= 1 AND min_level <= 4", name="ck_skill_prereq_min_level"),
        sa.ForeignKeyConstraint(["prerequisite_skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("skill_id", "prerequisite_skill_id", name="uq_skill_prereq_pair"),
    )
    op.create_index(op.f("ix_skill_prerequisites_skill_id"), "skill_prerequisites", ["skill_id"], unique=False)
    op.create_index(
        op.f("ix_skill_prerequisites_prerequisite_skill_id"),
        "skill_prerequisites",
        ["prerequisite_skill_id"],
        unique=False,
    )

    op.create_table(
        "student_skills",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("claimed_level", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("claimed_level >= 0 AND claimed_level <= 4", name="ck_student_claimed_level"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "skill_id", name="uq_student_skills_user_skill"),
    )
    op.create_index(op.f("ix_student_skills_user_id"), "student_skills", ["user_id"], unique=False)
    op.create_index(op.f("ix_student_skills_skill_id"), "student_skills", ["skill_id"], unique=False)

    op.create_table(
        "skill_evidence",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_type", sa.String(length=32), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=True),
        sa.Column("url", sa.String(length=500), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_demo", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_skill_evidence_user_id"), "skill_evidence", ["user_id"], unique=False)
    op.create_index(op.f("ix_skill_evidence_skill_id"), "skill_evidence", ["skill_id"], unique=False)

    op.create_table(
        "quiz_questions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("options_json", sa.JSON(), nullable=False),
        sa.Column("correct_index", sa.Integer(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.CheckConstraint("correct_index >= 0 AND correct_index <= 3", name="ck_quiz_correct_index"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("skill_id", "order_index", name="uq_quiz_question_skill_order"),
    )
    op.create_index(op.f("ix_quiz_questions_skill_id"), "quiz_questions", ["skill_id"], unique=False)

    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("score_percent", sa.Float(), nullable=False),
        sa.Column("correct_count", sa.Integer(), nullable=False),
        sa.Column("total_questions", sa.Integer(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column("answers_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("score_percent >= 0 AND score_percent <= 100", name="ck_quiz_score_percent"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_quiz_attempts_user_id"), "quiz_attempts", ["user_id"], unique=False)
    op.create_index(op.f("ix_quiz_attempts_skill_id"), "quiz_attempts", ["skill_id"], unique=False)

    op.create_table(
        "learning_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("task_type", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("resource_url", sa.String(length=500), nullable=False),
        sa.Column("estimated_hours", sa.Integer(), nullable=False),
        sa.Column("order_index", sa.Integer(), nullable=False),
        sa.CheckConstraint("estimated_hours >= 1 AND estimated_hours <= 40", name="ck_learning_task_hours"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("skill_id", "order_index", name="uq_learning_task_skill_order"),
    )
    op.create_index(op.f("ix_learning_tasks_skill_id"), "learning_tasks", ["skill_id"], unique=False)

    op.create_table(
        "roadmap_stages",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("career_id", sa.Uuid(), nullable=False),
        sa.Column("stage_number", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("depth", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["career_id"], ["career_paths.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "career_id", "stage_number", name="uq_roadmap_stage_num"),
    )
    op.create_index(op.f("ix_roadmap_stages_user_id"), "roadmap_stages", ["user_id"], unique=False)
    op.create_index(op.f("ix_roadmap_stages_career_id"), "roadmap_stages", ["career_id"], unique=False)

    op.create_table(
        "roadmap_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("stage_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("learning_task_id", sa.Uuid(), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("priority_score", sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(["learning_task_id"], ["learning_tasks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["skill_id"], ["skills.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["stage_id"], ["roadmap_stages.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("stage_id", "learning_task_id", name="uq_roadmap_task_stage_learning_task"),
    )
    op.create_index(op.f("ix_roadmap_tasks_stage_id"), "roadmap_tasks", ["stage_id"], unique=False)
    op.create_index(op.f("ix_roadmap_tasks_user_id"), "roadmap_tasks", ["user_id"], unique=False)
    op.create_index(op.f("ix_roadmap_tasks_skill_id"), "roadmap_tasks", ["skill_id"], unique=False)
    op.create_index(op.f("ix_roadmap_tasks_learning_task_id"), "roadmap_tasks", ["learning_task_id"], unique=False)

    op.create_table(
        "student_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("roadmap_task_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("priority", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["roadmap_task_id"], ["roadmap_tasks.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_student_tasks_user_id"), "student_tasks", ["user_id"], unique=False)
    op.create_index(op.f("ix_student_tasks_roadmap_task_id"), "student_tasks", ["roadmap_task_id"], unique=False)
    op.create_index(op.f("ix_student_tasks_due_date"), "student_tasks", ["due_date"], unique=False)

    op.create_table(
        "progress_history",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("career_id", sa.Uuid(), nullable=False),
        sa.Column("claimed_coverage", sa.Float(), nullable=False),
        sa.Column("evidenced_coverage", sa.Float(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("event_summary", sa.String(length=300), nullable=False),
        sa.Column("diff_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["career_id"], ["career_paths.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_progress_history_user_id"), "progress_history", ["user_id"], unique=False)
    op.create_index(op.f("ix_progress_history_career_id"), "progress_history", ["career_id"], unique=False)
    op.create_index(op.f("ix_progress_history_created_at"), "progress_history", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_progress_history_created_at"), table_name="progress_history")
    op.drop_index(op.f("ix_progress_history_career_id"), table_name="progress_history")
    op.drop_index(op.f("ix_progress_history_user_id"), table_name="progress_history")
    op.drop_table("progress_history")

    op.drop_index(op.f("ix_student_tasks_due_date"), table_name="student_tasks")
    op.drop_index(op.f("ix_student_tasks_roadmap_task_id"), table_name="student_tasks")
    op.drop_index(op.f("ix_student_tasks_user_id"), table_name="student_tasks")
    op.drop_table("student_tasks")

    op.drop_index(op.f("ix_roadmap_tasks_learning_task_id"), table_name="roadmap_tasks")
    op.drop_index(op.f("ix_roadmap_tasks_skill_id"), table_name="roadmap_tasks")
    op.drop_index(op.f("ix_roadmap_tasks_user_id"), table_name="roadmap_tasks")
    op.drop_index(op.f("ix_roadmap_tasks_stage_id"), table_name="roadmap_tasks")
    op.drop_table("roadmap_tasks")

    op.drop_index(op.f("ix_roadmap_stages_career_id"), table_name="roadmap_stages")
    op.drop_index(op.f("ix_roadmap_stages_user_id"), table_name="roadmap_stages")
    op.drop_table("roadmap_stages")

    op.drop_index(op.f("ix_learning_tasks_skill_id"), table_name="learning_tasks")
    op.drop_table("learning_tasks")

    op.drop_index(op.f("ix_quiz_attempts_skill_id"), table_name="quiz_attempts")
    op.drop_index(op.f("ix_quiz_attempts_user_id"), table_name="quiz_attempts")
    op.drop_table("quiz_attempts")

    op.drop_index(op.f("ix_quiz_questions_skill_id"), table_name="quiz_questions")
    op.drop_table("quiz_questions")

    op.drop_index(op.f("ix_skill_evidence_skill_id"), table_name="skill_evidence")
    op.drop_index(op.f("ix_skill_evidence_user_id"), table_name="skill_evidence")
    op.drop_table("skill_evidence")

    op.drop_index(op.f("ix_student_skills_skill_id"), table_name="student_skills")
    op.drop_index(op.f("ix_student_skills_user_id"), table_name="student_skills")
    op.drop_table("student_skills")

    op.drop_index(op.f("ix_skill_prerequisites_prerequisite_skill_id"), table_name="skill_prerequisites")
    op.drop_index(op.f("ix_skill_prerequisites_skill_id"), table_name="skill_prerequisites")
    op.drop_table("skill_prerequisites")

    op.drop_index(op.f("ix_career_requirements_skill_id"), table_name="career_requirements")
    op.drop_index(op.f("ix_career_requirements_career_id"), table_name="career_requirements")
    op.drop_table("career_requirements")

    op.drop_index(op.f("ix_skills_category"), table_name="skills")
    op.drop_index(op.f("ix_skills_slug"), table_name="skills")
    op.drop_table("skills")

    op.drop_index(op.f("ix_career_paths_slug"), table_name="career_paths")
    op.drop_table("career_paths")
