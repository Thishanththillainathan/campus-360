# CAMPUS 360 — Transactional Email Automation Guide

CAMPUS 360 implements four production-structured transactional email automation modules powered by **Resend** (`POST https://api.resend.com/emails`) with a database-backed transactional outbox, bounded retries, multi-instance distributed leases, and a safe mock delivery mode for local development and automated testing.

---

## 1. Architecture Overview

- **Provider Layer (`backend/app/email/provider.py`):**
  - `ResendEmailProvider`: Calls the official Resend REST API over `httpx` with `Authorization: Bearer $RESEND_API_KEY`, 10-second timeout, and CR/LF header sanitization.
  - `MockEmailProvider`: Records deliveries in memory (`MOCK_SENT_EMAILS`) and logs non-sensitive metadata (`id`, `subject`) when `EMAIL_MODE=mock` or `RESEND_API_KEY` is unset (`EMAIL_MODE=auto`).
- **Template System (`backend/app/email/templates.py`):**
  - 9 responsive, mobile-friendly HTML + plain-text templates matching the CAMPUS 360 emerald (`#047857`) & white (`#ffffff`) theme with `html.escape` XSS protection and trusted `FRONTEND_URL` links:
    1. `email_verification`
    2. `password_reset`
    3. `assessment_submitted`
    4. `assessment_status`
    5. `project_submitted`
    6. `project_status`
    7. `deadline_reminder`
    8. `admin_notification`
    9. `admin_report`
- **Outbox & Retry Layer (`backend/app/email/service.py`):**
  - Persists every outbound message to `email_outbox` with a unique `idempotency_key` (`UNIQUE` constraint) after the primary business transaction commits.
  - Dispatches live Resend HTTP calls via FastAPI `BackgroundTasks` so critical user requests do not block on external network latency.
  - Tracks `attempt_count`, `max_attempts`, and exponential backoff `next_retry_at` (`60s * 2^(attempt-1)`), processed by `process_pending_retries()`.
- **Scheduler & Multi-Instance Locking (`backend/app/email/scheduler.py`):**
  - Lightweight `asyncio` background loop started inside FastAPI `lifespan` (`backend/app/main.py`) when `EMAIL_SCHEDULER_ENABLED=true`.
  - Uses PostgreSQL `scheduler_leases` (`try_acquire_lease`) so multiple instances/replicas (e.g., Fly.io / Render) never run concurrent reminder or report sweeps, backed by `email_outbox.idempotency_key`.

---

## 2. Four Implemented Email Modules

1. **Module 1 — Account Verification & Password Reset:**
   - **Registration Verification:** `POST /api/v1/auth/register` generates a 32-byte URL-safe token (`secrets.token_urlsafe(32)`), stores only its SHA-256 hash in `email_action_tokens`, and sends a 24-hour single-use link to `${FRONTEND_URL}/verify-email?token=...`.
   - **Verification & Resend:** `POST /api/v1/auth/verify-email` validates unused/unexpired token and updates `users.email_verified = True`; `POST /api/v1/auth/resend-verification` is rate-limited (`3/min`) with generic non-enumerating responses.
   - **Password Reset:** `POST /api/v1/auth/forgot-password` (`5/min`) returns a generic `200` message (preventing account enumeration) and sends a 30-minute single-use link (`${FRONTEND_URL}/reset-password?token=...`). `POST /api/v1/auth/reset-password` (`5/min`) hashes the new password with `bcrypt` (`rounds=12`), invalidates the token, and never emails passwords.
2. **Module 2 — Assessment & Project Status Emails:**
   - Triggered strictly after DB commit in `assessments.py` and `projects.py` (`assessment_submitted`, `assessment_status` verified/reviewed, `project_submitted`, `project_status` approved/revision requested).
   - Enforces `assert_reviewer_tenant_access` so cross-institution reviewers are blocked (`403`) and zero cross-tenant emails are emitted.
3. **Module 3 — Student Deadline Reminders:**
   - `backend/app/email/reminders.py` scans active `StudentTask.due_date` and `RevisionReview.next_review_due` in `REMINDER_TIMEZONE` against `DEADLINE_REMINDER_INTERVALS_DAYS` (default `7,3,1` days before due date).
   - Excludes completed/cancelled items and expired deadlines (`due_date < today`), and deduplicates per `(student, item, due_date, interval)` via `idempotency_key`.
4. **Module 4 — Admin Notifications & Periodic Reports:**
   - `backend/app/email/notifications.py` routes event alerts (new student registrations, pending assessment/project submissions, security reset events) and periodic aggregated summaries (`New Registrations`, `Assessment Submissions`, `Project Submissions`, `Verified Activities`, `Pending Review Count`) strictly to authorized active administrators (`institution_admin`/`dept_admin` scoped to `institution_id`, or platform `super_admin`/`admin`).
   - Bulk reports exclude individual student PII and prevent duplicate sends per interval bucket (`ADMIN_REPORT_INTERVAL_HOURS`).

---

## 3. Environment Variables & Configuration

| Variable | Default | Description |
|---|---|---|
| `RESEND_API_KEY` | `""` | Resend secret API key (keep empty locally for safe mock mode; set via host secrets in prod). |
| `EMAIL_FROM` | `Campus 360 <onboarding@resend.dev>` | Verified Resend sender address (CR/LF stripped). |
| `EMAIL_MODE` | `auto` | `auto` (Resend if key set, else mock), `mock` (always mock), or `resend`. |
| `FRONTEND_URL` | `http://localhost:5173` | Trusted frontend origin (`http://` or `https://`) used for email action links. |
| `BACKEND_URL` | `http://localhost:8002` | Trusted backend origin (`http://` or `https://`). |
| `EMAIL_VERIFICATION_EXPIRE_MINUTES` | `1440` | Verification link TTL in minutes (24 hours). |
| `PASSWORD_RESET_EXPIRE_MINUTES` | `30` | Password reset link TTL in minutes. |
| `DEADLINE_REMINDER_INTERVALS_DAYS` | `7,3,1` | Comma-separated days before deadline to send reminders. |
| `REMINDER_TIMEZONE` | `UTC` | IANA timezone (e.g., `UTC`, `Asia/Kolkata`) for deadline date evaluation. |
| `ADMIN_REPORT_INTERVAL_HOURS` | `24` | Aggregation window & period deduplication interval for admin reports. |
| `EMAIL_SCHEDULER_ENABLED` | `true` | Enables/disables the in-process `asyncio` scheduler loop. |
| `EMAIL_SCHEDULER_POLL_SECONDS` | `60` | Scheduler polling cadence in seconds (minimum 10s). |
| `EMAIL_MAX_RETRIES` | `3` | Maximum retry attempts for failed `email_outbox` deliveries. |

---

## 4. Local Development vs. Production Deployment

### Local Development (Safe Mock Mode)
Leave `RESEND_API_KEY` empty (or set `EMAIL_MODE=mock`) in `.env`. Emails are stored in `email_outbox` with `status='mocked'` and zero external emails are dispatched.

### Production Setup (Render / Fly.io + Vercel)
1. **Verify Sender Domain in Resend:** Configure DNS SPF/DKIM records for your domain in Resend (or use `onboarding@resend.dev` only for Resend-verified sandbox recipients).
2. **Set Secrets on Backend Host (never commit `.env`):**
   - **Fly.io (`backend/fly.toml`):**
     ```powershell
     fly secrets set RESEND_API_KEY="re_..." EMAIL_FROM="Campus 360 <noreply@yourdomain.com>" EMAIL_MODE="resend" FRONTEND_URL="https://<your-vercel-app>.vercel.app" BACKEND_URL="https://<your-fly-app>.fly.dev"
     ```
   - **Render (`render.yaml`):** Add `RESEND_API_KEY` (secret), `EMAIL_FROM`, `EMAIL_MODE=resend`, `FRONTEND_URL`, and `BACKEND_URL` in the Render service environment settings.
   - *(Optional External Cron for Free Tier Sleep):* If running Render free tier where web instances sleep, trigger `POST /api/v1/email/admin/run-reminders` and `POST /api/v1/email/admin/run-reports` from an authenticated `super_admin` cron job.

---

## 5. Security Controls & Known Limitations

- **Security:** SHA-256 hashed single-use tokens (`email_action_tokens`), rate limits (`3/min` resend, `5/min` forgot/reset, `10/min` verify/register), generic responses on `/forgot-password` and `/resend-verification` to block account enumeration, CR/LF header injection stripping, HTML escaping, strict tenant isolation on reviewer notifications and institutional reports, and zero raw tokens or API keys in logs.
- **Known Limitations:**
  - Real Resend delivery has **not** been executed in automated tests (tests run with `EMAIL_MODE=mock` and mocked `httpx.Client.post`).
  - `onboarding@resend.dev` in Resend sandbox mode can only deliver to the Resend account owner's verified email until a custom domain is verified in Resend.
  - On Render free tier, an external cron ping is required if the instance spins down between scheduler ticks.

---

## 6. Testing

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests/test_email_account_security.py tests/test_email_status_and_reminders.py tests/test_email_admin_reports.py -v
```
All automated tests force `EMAIL_MODE=mock` in `tests/conftest.py` and never send real emails.
