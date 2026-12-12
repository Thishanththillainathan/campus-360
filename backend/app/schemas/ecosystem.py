from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class MentorProfileUpdateRequest(BaseModel):
    headline: str = Field(..., min_length=3, max_length=200)
    expertise_domains: list[str] = Field(default_factory=list, max_length=10)
    disciplines: list[str] = Field(default_factory=list, max_length=15)
    bio: str = Field(default="", max_length=2000)
    availability_note: str = Field(default="", max_length=200)
    is_accepting_requests: bool = True


class MentorProfileResponse(BaseModel):
    user_id: UUID
    full_name: str
    role: str
    headline: str
    expertise_domains: list[str]
    disciplines: list[str]
    bio: str
    availability_note: str
    is_accepting_requests: bool


class MentorshipRequestCreate(BaseModel):
    mentor_user_id: UUID
    consent_granted: bool = True
    notes: str | None = Field(default=None, max_length=1000)


class MentorshipRespondRequest(BaseModel):
    decision: Literal["active", "declined"]


class MentorshipConsentUpdate(BaseModel):
    consent_granted: bool


class MentorRelationshipResponse(BaseModel):
    id: UUID
    student_id: UUID
    student_name: str
    mentor_id: UUID
    mentor_name: str
    status: str
    consent_granted: bool
    notes: str | None
    created_at: datetime


class SessionCreateRequest(BaseModel):
    scheduled_for: datetime
    topic: str = Field(..., min_length=3, max_length=200)


class SessionFeedbackRequest(BaseModel):
    feedback_notes: str = Field(..., min_length=2, max_length=2000)
    status: Literal["scheduled", "completed", "cancelled"] = "completed"


class SessionResponse(BaseModel):
    id: UUID
    relationship_id: UUID
    scheduled_for: datetime
    topic: str
    feedback_notes: str | None
    status: str


class CommunityGroupResponse(BaseModel):
    id: UUID
    slug: str
    name: str
    group_type: str
    domain_slug: str | None
    description: str
    member_count: int
    is_member: bool


class DiscussionPostCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    body: str = Field(..., min_length=5, max_length=3000)


class DiscussionPostResponse(BaseModel):
    id: UUID
    group_id: UUID
    author_name: str
    title: str
    body: str
    created_at: datetime


class PeerReviewCreate(BaseModel):
    target_submission_id: UUID
    feedback_text: str = Field(..., min_length=5, max_length=2000)
    rubric_score: int = Field(default=4, ge=1, le=5)


class PeerReviewResponse(BaseModel):
    id: UUID
    group_id: UUID
    author_name: str
    target_submission_id: UUID
    feedback_text: str
    rubric_score: int
    created_at: datetime


class ModerationReportCreate(BaseModel):
    target_type: Literal["post", "peer_review"]
    target_id: UUID
    reason: str = Field(..., min_length=5, max_length=1000)


class ModerationResolveRequest(BaseModel):
    action: Literal["resolved_hidden", "dismissed"]


class GlobalPathwayResponse(BaseModel):
    slug: str
    country_code: str
    country_name: str
    career_slug: str
    pathway_title: str
    qualification_summary: str
    licensing_body: str | None
    language_requirements: str
    further_education_options: str
    document_checklist: list[str]
    is_official_rule: bool
    disclaimer: str
    source_title: str
    source_url: str
    source_type: str
    jurisdiction: str
    verification_status: str
    last_reviewed_at: datetime
