from datetime import date, datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class LearningTask(Base):
    __tablename__ = "learning_tasks"
    __table_args__ = (
        UniqueConstraint("skill_id", "order_index", name="uq_learning_task_skill_order"),
        CheckConstraint(
            "estimated_hours >= 1 AND estimated_hours <= 40", name="ck_learning_task_hours"
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    skill_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    task_type: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    resource_url: Mapped[str] = mapped_column(String(500), nullable=False)
    estimated_hours: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class RoadmapStage(Base):
    __tablename__ = "roadmap_stages"
    __table_args__ = (
        UniqueConstraint("user_id", "career_id", "stage_number", name="uq_roadmap_stage_num"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    career_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("career_paths.id", ondelete="CASCADE"), index=True, nullable=False
    )
    stage_number: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    depth: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class RoadmapTask(Base):
    __tablename__ = "roadmap_tasks"
    __table_args__ = (
        UniqueConstraint("stage_id", "learning_task_id", name="uq_roadmap_task_stage_learning_task"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    stage_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("roadmap_stages.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    skill_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("skills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    learning_task_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("learning_tasks.id", ondelete="CASCADE"), index=True, nullable=False
    )
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    priority_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)


class TaskCategory(Base):
    __tablename__ = "task_categories"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)


class StudentTask(Base):
    __tablename__ = "student_tasks"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    roadmap_task_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("roadmap_tasks.id", ondelete="SET NULL"), index=True, nullable=True
    )
    category_id: Mapped[UUID | None] = mapped_column(
        Uuid, ForeignKey("task_categories.id", ondelete="SET NULL"), index=True, nullable=True
    )
    task_kind: Mapped[str] = mapped_column(
        String(24), default="study", server_default="study", nullable=False
    )
    subject: Mapped[str | None] = mapped_column(String(120), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_date: Mapped[date | None] = mapped_column(Date, index=True, nullable=True)
    priority: Mapped[str] = mapped_column(String(16), default="medium", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="todo", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class StudentEvent(Base):
    __tablename__ = "student_events"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('academic', 'class', 'exam', 'workshop', 'personal')",
            name="ck_student_event_type",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    event_type: Mapped[str] = mapped_column(
        String(32), default="academic", server_default="academic", index=True, nullable=False
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    end_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class LearningGoal(Base):
    __tablename__ = "learning_goals"
    __table_args__ = (
        CheckConstraint(
            "goal_period IN ('weekly', 'monthly', 'milestone')",
            name="ck_learning_goal_period",
        ),
        CheckConstraint(
            "status IN ('active', 'completed', 'paused')",
            name="ck_learning_goal_status",
        ),
        CheckConstraint("progress >= 0 AND progress <= 100", name="ck_learning_goal_progress"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    goal_period: Mapped[str] = mapped_column(
        String(24), default="weekly", server_default="weekly", nullable=False
    )
    target_date: Mapped[date | None] = mapped_column(Date, index=True, nullable=True)
    status: Mapped[str] = mapped_column(
        String(24), default="active", server_default="active", index=True, nullable=False
    )
    progress: Mapped[int] = mapped_column(Integer, default=0, server_default="0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False
    )


class ProgressHistory(Base):
    __tablename__ = "progress_history"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    career_id: Mapped[UUID] = mapped_column(
        Uuid, ForeignKey("career_paths.id", ondelete="CASCADE"), index=True, nullable=False
    )
    claimed_coverage: Mapped[float] = mapped_column(Float, nullable=False)
    evidenced_coverage: Mapped[float] = mapped_column(Float, nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    event_summary: Mapped[str] = mapped_column(String(300), nullable=False)
    diff_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True, nullable=False
    )
