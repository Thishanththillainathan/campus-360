# CAMPUS 360 — Security Controls

- **Password Hashing:** Bcrypt (`rounds=12`) via `bcrypt`; plaintext passwords are never stored or logged.
- **JWT Lifecycle:** Short-lived HS256 JWTs (`30 min`) signed with `JWT_SECRET_KEY` (production startup validator rejects placeholders or secrets `< 32` characters). Stored in frontend `sessionStorage` and attached via `Authorization: Bearer`.
- **Server-Side Logout:** `POST /api/v1/auth/logout` records the token `jti` in `revoked_tokens`, causing immediate `401` rejection on subsequent reuse.
- **Ownership & IDOR Prevention:** Every user-owned query (`student_profiles`, `student_skills`, `skill_evidence`, `quiz_attempts`, `roadmap_tasks`, `student_tasks`, `progress_history`) filters server-side by `current_user.id`. Automated tests verify User B receives `404` or empty isolated state when targeting User A's records.
- **Rate Limiting:** `slowapi` limits `/auth/register` (`10/min`), `/auth/login` (`15/min`), and `/quiz/{slug}/submit` (`20/min`).
- **Input & URL Safety:** Pydantic v2 validates all payloads; project evidence URLs use `HttpUrl` (`http://`/`https://` only, blocking `javascript:`/`data:`). Zero `dangerouslySetInnerHTML` usage in frontend.
- **HTTP Hardening:** Strict CORS allow-list, SQLAlchemy parameterized queries only, generic login error messages, `docs_url=None` in production, and security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`).
