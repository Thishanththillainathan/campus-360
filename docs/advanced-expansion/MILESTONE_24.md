# M24 — Advanced Analytics & Quality Intelligence

## Goal
Provide documented individual readiness analytics, anonymized institutional cohort aggregates, catalog coverage metrics, and automated stale-content governance alerts.

## APIs
- `GET /api/v1/analytics/student` (individual trends, evidence confidence breakdown, assessment & project metrics)
- `GET /api/v1/analytics/institution` (role-gated anonymized cohort aggregates separated from personal student lists)
- `GET /api/v1/analytics/quality` (catalog domain coverage, unverified guidance count, and stale/overdue review alerts based on `next_review_at`)

## Acceptance Criteria
- Every metric returns its formula/definition string.
- No misleading employability rankings or unverified outcome claims.
