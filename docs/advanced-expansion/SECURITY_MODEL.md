# CAMPUS 360 — Security & Tenant Isolation Model (M11–M25)

## 1. Authentication & Role-Based Access Control (RBAC)
- Preserves M2 Bcrypt + 30-min Bearer JWT + `revoked_tokens` server-side revocation.
- Adds `users.role` (`student`, `mentor`, `faculty`, `dept_admin`, `institution_admin`, `super_admin`) and `users.institution_id` (nullable UUID FK -> `institutions.id`).
- Role enforcement dependencies (`require_roles(...)`) always verify both role membership and active user status server-side.

## 2. Consent & Privacy Controls
- **Mentors & Faculty (M19)**: A mentor/faculty member can view a student's skills, assessments, projects, or roadmap **only** when an active, accepted, and consented `MentorRelationship` (`consent_granted = True`, `status = 'active'`) exists (or for faculty within an explicitly assigned cohort/institution).
- **Community Spaces (M20)**: Public/group discussions expose display names and shared project artifacts only — never private emails, raw grades, assessment attempts, or planner notes.
- **Portfolios & Passports**: Private by default until explicitly published/shared by the student.

## 3. Multi-Tenant Institution Isolation (M23)
- Every institution-scoped query filters by `institution_id == current_user.institution_id` (unless `current_user.role == "super_admin"`).
- Cohort analytics (M24) return aggregated metrics with minimum cohort privacy thresholds (`k >= 3` where applicable for breakdown views, or explicit aggregate-only responses) and never expose Institution A's student rows to Institution B.

## 4. Audit Logging
Sensitive administrative, role-change, mentor-consent, faculty-verification, moderation, and taxonomy-edit actions write immutable `AuditLog` entries (`actor_user_id`, `action`, `resource_type`, `resource_id`, `institution_id`, `details_json`, `created_at`).
