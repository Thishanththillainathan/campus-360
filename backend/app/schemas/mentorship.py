from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class PeerMentorProfileUpsertRequest(BaseModel):
    headline: str = Field(..., min_length=3, max_length=200)
    bio: str = Field(default="", max_length=2000)
    experience: str | None = Field(default=None, max_length=200)
    interests: str | None = Field(default=None, max_length=300)
    availability_note: str = Field(default="", max_length=200)
    is_accepting_requests: bool = True
    status: Literal["active", "paused"] = "active"
    skill_slugs: list[str] = Field(default_factory=list, max_length=20)


class PeerMentorSkillItem(BaseModel):
    skill_id: UUID
    skill_slug: str
    skill_name: str


class PeerMentorProfileResponse(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    role: str
    headline: str
    bio: str
    experience: str | None
    interests: str | None
    availability_note: str
    is_accepting_requests: bool
    is_peer_mentor: bool
    status: str
    skills: list[PeerMentorSkillItem]
    average_rating: float | None = None
    completed_sessions: int = 0


class PeerMentorshipRequestCreate(BaseModel):
    mentor_user_id: UUID
    learning_objectives: str = Field(..., min_length=5, max_length=1500)
    message: str | None = Field(default=None, max_length=1000)
    consent_granted: bool = True


class PeerMentorshipRequestDecision(BaseModel):
    status: Literal["active", "declined"]


class PeerMentorshipRequestResponse(BaseModel):
    id: UUID
    student_id: UUID
    student_name: str
    mentor_id: UUID
    mentor_name: str
    status: str
    consent_granted: bool
    learning_objectives: str | None
    notes: str | None
    created_at: datetime


class PeerMentorshipSessionCreate(BaseModel):
    request_id: UUID
    scheduled_at: datetime
    topic: str = Field(..., min_length=3, max_length=200)
    duration_minutes: int = Field(default=45, ge=15, le=180)
    meeting_notes: str | None = Field(default=None, max_length=2000)


class PeerMentorshipSessionUpdate(BaseModel):
    status: Literal["scheduled", "completed", "cancelled"]
    meeting_notes: str | None = Field(default=None, max_length=2000)


class PeerMentorshipFeedbackCreate(BaseModel):
    session_id: UUID
    rating: int = Field(..., ge=1, le=5)
    comments: str = Field(..., min_length=2, max_length=2000)


class PeerMentorshipFeedbackItem(BaseModel):
    id: UUID
    session_id: UUID
    author_id: UUID
    author_name: str
    rating: int
    comments: str
    created_at: datetime


class PeerMentorshipSessionResponse(BaseModel):
    id: UUID
    request_id: UUID
    student_id: UUID
    student_name: str
    mentor_id: UUID
    mentor_name: str
    scheduled_at: datetime
    topic: str
    duration_minutes: int
    status: str
    meeting_notes: str | None
    feedback: list[PeerMentorshipFeedbackItem] = Field(default_factory=list)
    created_at: datetime
