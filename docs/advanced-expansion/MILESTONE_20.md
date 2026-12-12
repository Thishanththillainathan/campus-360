# M20 — Community & Collaboration

## Goal
Provide study groups, project teams, discussion spaces, peer reviews, and abuse moderation controls without exposing private student records.

## Schema Extensions (`0012_community_spaces`)
- `community_groups` (`id`, `slug`, `name`, `group_type` [`study_group | project_team | peer_circle`], `domain_slug`, `description`, `created_by`, `is_active`, `created_at`)
- `group_memberships` (`id`, `group_id`, `user_id`, `member_role`, `joined_at`, UNIQUE `(group_id, user_id)`)
- `discussion_posts` (`id`, `group_id`, `author_id`, `title`, `body`, `is_hidden`, `created_at`)
- `peer_reviews` (`id`, `group_id`, `author_id`, `target_submission_id`, `feedback_text`, `rubric_score`, `created_at`)
- `moderation_reports` (`id`, `reporter_id`, `target_type`, `target_id`, `reason`, `status`, `reviewed_by`, `created_at`)

## Acceptance Criteria
- Community endpoints expose only public display name + group posts/reviews — never email, quiz grades, or planner tasks.
- Moderation workflow allows hiding flagged posts and resolving reports with audit logs.
