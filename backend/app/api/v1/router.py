from fastapi import APIRouter

from app.api.v1 import (
    analysis,
    analytics,
    assessments,
    auth,
    careers,
    community,
    competencies,
    email_ops,
    global_pathways,
    goals,
    institutions,
    learning,
    mentors,
    placement,
    planner,
    preferences,
    profile,
    progress,
    projects,
    quiz,
    roadmap,
    skills,
    taxonomy,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(profile.router)
api_router.include_router(taxonomy.router)
api_router.include_router(careers.router)
api_router.include_router(competencies.router)
api_router.include_router(goals.router)
api_router.include_router(skills.router)
api_router.include_router(quiz.router)
api_router.include_router(assessments.router)
api_router.include_router(analysis.router)
api_router.include_router(roadmap.router)
api_router.include_router(learning.router)
api_router.include_router(projects.router)
api_router.include_router(placement.router)
api_router.include_router(mentors.router)
api_router.include_router(community.router)
api_router.include_router(global_pathways.router)
api_router.include_router(preferences.router)
api_router.include_router(institutions.router)
api_router.include_router(analytics.router)
api_router.include_router(email_ops.router)
api_router.include_router(progress.router)
api_router.include_router(planner.router)
