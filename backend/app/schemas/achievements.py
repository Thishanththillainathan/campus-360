from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel


class AchievementDefinitionItem(BaseModel):
    id: UUID
    slug: str
    name: str
    description: str
    category: str
    criteria_type: str
    criteria_threshold: int
    points: int
    badge_icon: str
    earned: bool = False
    earned_at: datetime | None = None


class PointTransactionItem(BaseModel):
    id: UUID
    points: int
    reason: str
    reference_type: str | None
    reference_id: str | None
    created_at: datetime


class StreakResponse(BaseModel):
    current_streak: int
    longest_streak: int
    last_activity_date: date | None
    recent_active_dates: list[date]


class MyAchievementsResponse(BaseModel):
    total_points: int
    leaderboard_opt_in: bool
    current_streak: int
    longest_streak: int
    last_activity_date: date | None
    earned_achievements: list[AchievementDefinitionItem]
    available_achievements: list[AchievementDefinitionItem]
    point_history: list[PointTransactionItem]


class LeaderboardPrivacyUpdateRequest(BaseModel):
    leaderboard_opt_in: bool


class LeaderboardEntry(BaseModel):
    rank: int
    user_id: UUID
    full_name: str
    college: str | None = None
    total_points: int
    badges_count: int
    current_streak: int
    is_current_user: bool = False


class LeaderboardResponse(BaseModel):
    scope: str
    entries: list[LeaderboardEntry]
    my_rank: int | None = None
    my_points: int = 0
    leaderboard_opt_in: bool = True
