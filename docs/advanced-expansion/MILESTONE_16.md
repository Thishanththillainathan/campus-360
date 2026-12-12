# M16 — Personalized Learning Intelligence

## Goal
Extend roadmap intelligence with declared learning preferences (pace, preferred modality, study days), deterministic weekly schedule generation, and spaced review/revision cycles.

## Schema Extensions (`0008_learning_preferences`)
- `learning_preferences` (`id`, `user_id` unique, `preferred_modality`, `session_length_minutes`, `study_days_json`, `revision_interval_days`, `updated_at`)
- `revision_reviews` (`id`, `user_id`, `skill_id`, `last_reviewed_at`, `next_review_due`, `review_count`, `notes`)

## APIs
- `GET/PUT /api/v1/learning/preferences`
- `GET /api/v1/learning/schedule` (deterministic weekly plan allocated strictly from `weekly_hours`, `session_length_minutes`, prioritized roadmap tasks, and due revisions)
- `POST /api/v1/learning/revisions/{skill_slug}/complete`
