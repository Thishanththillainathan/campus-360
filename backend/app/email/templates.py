from dataclasses import dataclass
from html import escape

from app.core.config import settings
from app.email.provider import sanitize_header_text


@dataclass(frozen=True)
class RenderedEmail:
    subject: str
    html_body: str
    text_body: str


def _safe_app_url(path: str) -> str:
    base = settings.FRONTEND_URL.rstrip("/")
    clean_path = path if path.startswith("/") else f"/{path}"
    return f"{base}{clean_path}"


def _render_base_html(
    *,
    badge: str,
    heading: str,
    greeting: str,
    paragraphs: list[str],
    detail_rows: list[tuple[str, str]] | None = None,
    cta_label: str | None = None,
    cta_url: str | None = None,
    footer_note: str = "CAMPUS 360 · Deterministic Competency & Career Readiness Platform",
) -> str:
    safe_badge = escape(badge)
    safe_heading = escape(heading)
    safe_greeting = escape(greeting)
    para_html = "".join(
        f'<p style="margin:0 0 14px 0;font-size:15px;line-height:1.6;color:#14211b;">{escape(p)}</p>'
        for p in paragraphs
    )

    details_html = ""
    if detail_rows:
        rows_html = "".join(
            f"""
            <tr>
              <td style="padding:8px 12px;border-bottom:1px solid #e4e9e6;font-size:13px;font-weight:600;color:#55655d;width:38%;">{escape(k)}</td>
              <td style="padding:8px 12px;border-bottom:1px solid #e4e9e6;font-size:13px;color:#14211b;">{escape(v)}</td>
            </tr>
            """
            for k, v in detail_rows
        )
        details_html = f"""
        <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:16px 0;background-color:#f8faf9;border:1px solid #e4e9e6;border-radius:8px;border-collapse:collapse;">
          {rows_html}
        </table>
        """

    cta_html = ""
    if cta_label and cta_url:
        safe_url = escape(cta_url, quote=True)
        safe_label = escape(cta_label)
        cta_html = f"""
        <div style="margin:24px 0 18px 0;">
          <a href="{safe_url}" style="display:inline-block;background-color:#047857;color:#ffffff;text-decoration:none;font-size:14px;font-weight:600;padding:12px 22px;border-radius:8px;">
            {safe_label}
          </a>
        </div>
        <p style="margin:0 0 14px 0;font-size:12px;line-height:1.5;color:#55655d;word-break:break-all;">
          If the button does not work, open this link: <a href="{safe_url}" style="color:#047857;">{safe_url}</a>
        </p>
        """

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width,initial-scale=1" />
    <title>{safe_heading}</title>
  </head>
  <body style="margin:0;padding:0;background-color:#f8faf9;font-family:'DM Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;color:#14211b;">
    <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background-color:#f8faf9;padding:24px 12px;">
      <tr>
        <td align="center">
          <table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:600px;background-color:#ffffff;border:1px solid #e4e9e6;border-radius:12px;overflow:hidden;">
            <tr>
              <td style="background-color:#047857;padding:18px 24px;">
                <span style="font-size:16px;font-weight:700;letter-spacing:0.4px;color:#ffffff;">CAMPUS 360</span>
              </td>
            </tr>
            <tr>
              <td style="padding:26px 24px;">
                <span style="display:inline-block;background-color:#ecfdf5;color:#065f46;border:1px solid #6ee7b7;border-radius:999px;padding:4px 10px;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.6px;margin-bottom:12px;">
                  {safe_badge}
                </span>
                <h1 style="margin:0 0 14px 0;font-size:22px;line-height:1.3;color:#14211b;">{safe_heading}</h1>
                <p style="margin:0 0 14px 0;font-size:15px;line-height:1.6;color:#14211b;">{safe_greeting}</p>
                {para_html}
                {details_html}
                {cta_html}
              </td>
            </tr>
            <tr>
              <td style="background-color:#f8faf9;border-top:1px solid #e4e9e6;padding:14px 24px;font-size:12px;color:#55655d;">
                {escape(footer_note)}
              </td>
            </tr>
          </table>
        </td>
      </tr>
    </table>
  </body>
</html>"""


def _render_text(
    *,
    heading: str,
    greeting: str,
    paragraphs: list[str],
    detail_rows: list[tuple[str, str]] | None = None,
    cta_label: str | None = None,
    cta_url: str | None = None,
) -> str:
    lines = [f"CAMPUS 360 — {heading}", "=" * 48, "", greeting, ""]
    for p in paragraphs:
        lines.append(p)
        lines.append("")
    if detail_rows:
        for k, v in detail_rows:
            lines.append(f"- {k}: {v}")
        lines.append("")
    if cta_label and cta_url:
        lines.append(f"{cta_label}: {cta_url}")
        lines.append("")
    lines.append("CAMPUS 360 · Evidence-First Career Readiness")
    return "\n".join(lines)


# 1. Email Verification
def render_verification_email(full_name: str, verify_url: str, expires_minutes: int) -> RenderedEmail:
    subject = sanitize_header_text("Verify your CAMPUS 360 email address")
    greeting = f"Hello {full_name},"
    paragraphs = [
        "Thank you for creating your CAMPUS 360 account. Please verify your email address to confirm account ownership.",
        f"This single-use verification link expires in {expires_minutes // 60 if expires_minutes >= 60 else expires_minutes} {'hours' if expires_minutes >= 60 else 'minutes'}.",
        "If you did not register for CAMPUS 360, you can safely ignore this email.",
    ]
    return RenderedEmail(
        subject=subject,
        html_body=_render_base_html(
            badge="Account Verification",
            heading="Confirm your email address",
            greeting=greeting,
            paragraphs=paragraphs,
            cta_label="Verify Email Address",
            cta_url=verify_url,
        ),
        text_body=_render_text(
            heading="Verify your email address",
            greeting=greeting,
            paragraphs=paragraphs,
            cta_label="Verify Email Address",
            cta_url=verify_url,
        ),
    )


# 2. Password Reset
def render_password_reset_email(full_name: str, reset_url: str, expires_minutes: int) -> RenderedEmail:
    subject = sanitize_header_text("Reset your CAMPUS 360 password")
    greeting = f"Hello {full_name},"
    paragraphs = [
        "We received a request to reset the password for your CAMPUS 360 account.",
        f"Use the button below to choose a new password. This single-use link expires in {expires_minutes} minutes.",
        "If you did not request a password reset, no action is needed and your current password remains unchanged.",
    ]
    return RenderedEmail(
        subject=subject,
        html_body=_render_base_html(
            badge="Security",
            heading="Reset your password",
            greeting=greeting,
            paragraphs=paragraphs,
            cta_label="Set New Password",
            cta_url=reset_url,
        ),
        text_body=_render_text(
            heading="Reset your password",
            greeting=greeting,
            paragraphs=paragraphs,
            cta_label="Set New Password",
            cta_url=reset_url,
        ),
    )


# 3. Assessment Submission Received
def render_assessment_submitted_email(
    full_name: str, title: str, assessment_type: str, skill_name: str
) -> RenderedEmail:
    url = _safe_app_url("/assess")
    subject = sanitize_header_text(f"Assessment submitted: {title}")
    greeting = f"Hello {full_name},"
    paragraphs = [
        "Your assessment submission has been recorded in CAMPUS 360.",
        "Next step: Your submission is queued for instructor review. In the meantime, you can review your skill gap analysis or complete unlocked roadmap milestones.",
    ]
    details = [
        ("Assessment", title),
        ("Skill", skill_name),
        ("Format", assessment_type),
        ("Current Status", "Submitted (Pending Instructor Review)"),
    ]
    return RenderedEmail(
        subject=subject,
        html_body=_render_base_html(
            badge="Assessment Received",
            heading="Assessment submission recorded",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="View Skill Assessments",
            cta_url=url,
        ),
        text_body=_render_text(
            heading="Assessment submission recorded",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="View Skill Assessments",
            cta_url=url,
        ),
    )


# 4. Assessment Status Update
def render_assessment_status_email(
    full_name: str,
    title: str,
    status: str,
    score_percent: float,
    feedback: str | None,
) -> RenderedEmail:
    url = _safe_app_url("/assess")
    passed = status == "verified"
    status_label = "Verified" if passed else "Reviewed (Needs Revision / Below Passing Threshold)"
    next_action = (
        "Open your Gap Analysis to view updated evidenced coverage and newly unlocked competencies."
        if passed
        else "Review your instructor's feedback and submit an improved response or take the verification quiz."
    )
    subject = sanitize_header_text(f"Assessment {status_label}: {title}")
    greeting = f"Hello {full_name},"
    paragraphs = [
        f"Your assessment submission for '{title}' has been reviewed by an authorized instructor.",
        f"Next action: {next_action}",
    ]
    details = [
        ("Assessment", title),
        ("Status", status_label),
        ("Score", f"{score_percent:.1f}%"),
        ("Reviewer Feedback", feedback or "No additional remarks provided."),
    ]
    return RenderedEmail(
        subject=subject,
        html_body=_render_base_html(
            badge="Assessment Update",
            heading=f"Assessment {status_label}",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="Open Assessments",
            cta_url=url,
        ),
        text_body=_render_text(
            heading=f"Assessment {status_label}",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="Open Assessments",
            cta_url=url,
        ),
    )


# 5. Project Submission Received
def render_project_submitted_email(full_name: str, project_title: str, discipline: str) -> RenderedEmail:
    url = _safe_app_url("/projects")
    subject = sanitize_header_text(f"Project submitted: {project_title}")
    greeting = f"Hello {full_name},"
    paragraphs = [
        "Your practical/research lab project artifact has been submitted successfully.",
        "Next action: Wait for mentor or faculty verification to elevate this project into your verified portfolio.",
    ]
    details = [
        ("Project", project_title),
        ("Discipline", discipline),
        ("Current Status", "Submitted (Pending Review)"),
    ]
    return RenderedEmail(
        subject=subject,
        html_body=_render_base_html(
            badge="Projects Lab",
            heading="Project submission received",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="Open Projects Lab",
            cta_url=url,
        ),
        text_body=_render_text(
            heading="Project submission received",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="Open Projects Lab",
            cta_url=url,
        ),
    )


# 6. Project Status Update
def render_project_status_email(
    full_name: str,
    project_title: str,
    status: str,
    score_percent: float | None,
    feedback: str | None,
) -> RenderedEmail:
    url = _safe_app_url("/projects")
    approved = status == "verified"
    status_label = "Approved & Verified" if approved else "Reviewed (Revision Requested)"
    next_action = (
        "Your project is now featured in your verified portfolio and evidence-backed resume."
        if approved
        else "Review the feedback below, refine your deliverable, and submit an updated artifact."
    )
    subject = sanitize_header_text(f"Project {status_label}: {project_title}")
    greeting = f"Hello {full_name},"
    paragraphs = [
        f"A faculty/mentor reviewer has completed reviewing your submission for '{project_title}'.",
        f"Next action: {next_action}",
    ]
    details = [
        ("Project", project_title),
        ("Status", status_label),
        ("Score", f"{score_percent:.1f}%" if score_percent is not None else "N/A"),
        ("Reviewer Feedback", feedback or "No feedback notes provided."),
    ]
    return RenderedEmail(
        subject=subject,
        html_body=_render_base_html(
            badge="Project Review",
            heading=f"Project {status_label}",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="View Project Portfolio",
            cta_url=url,
        ),
        text_body=_render_text(
            heading=f"Project {status_label}",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="View Project Portfolio",
            cta_url=url,
        ),
    )


# 7. Deadline Reminder
def render_deadline_reminder_email(
    full_name: str,
    item_title: str,
    item_kind: str,
    due_date_str: str,
    days_remaining: int,
    app_path: str,
) -> RenderedEmail:
    url = _safe_app_url(app_path)
    day_phrase = "1 day" if days_remaining == 1 else f"{days_remaining} days"
    subject = sanitize_header_text(f"Reminder ({day_phrase} left): {item_title}")
    greeting = f"Hello {full_name},"
    paragraphs = [
        f"You have an upcoming {item_kind} deadline in {day_phrase}.",
        "Next action: Open CAMPUS 360 to complete this milestone before the due date.",
    ]
    details = [
        ("Item", item_title),
        ("Category", item_kind),
        ("Due Date", due_date_str),
        ("Time Remaining", day_phrase),
    ]
    return RenderedEmail(
        subject=subject,
        html_body=_render_base_html(
            badge="Deadline Reminder",
            heading=f"Upcoming deadline in {day_phrase}",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="Open CAMPUS 360",
            cta_url=url,
        ),
        text_body=_render_text(
            heading=f"Upcoming deadline in {day_phrase}",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=details,
            cta_label="Open CAMPUS 360",
            cta_url=url,
        ),
    )


# 8. Admin Notification
def render_admin_notification_email(
    admin_name: str,
    scope_label: str,
    event_title: str,
    detail_rows: list[tuple[str, str]],
    app_path: str = "/governance",
) -> RenderedEmail:
    url = _safe_app_url(app_path)
    subject = sanitize_header_text(f"[{scope_label}] {event_title}")
    greeting = f"Hello {admin_name},"
    paragraphs = [
        f"An administrative event was recorded within your authorized scope ({scope_label}).",
        "Only aggregate or scope-authorized metadata is included below.",
    ]
    return RenderedEmail(
        subject=subject,
        html_body=_render_base_html(
            badge="Admin Notification",
            heading=event_title,
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=detail_rows,
            cta_label="Open Governance Console",
            cta_url=url,
        ),
        text_body=_render_text(
            heading=event_title,
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=detail_rows,
            cta_label="Open Governance Console",
            cta_url=url,
        ),
    )


# 9. Admin Periodic Report
def render_admin_report_email(
    admin_name: str,
    scope_label: str,
    period_label: str,
    metrics: list[tuple[str, str]],
) -> RenderedEmail:
    url = _safe_app_url("/governance")
    subject = sanitize_header_text(f"CAMPUS 360 Activity Report · {scope_label} ({period_label})")
    greeting = f"Hello {admin_name},"
    paragraphs = [
        f"Here is your periodic aggregated activity summary for {scope_label} ({period_label}).",
        "Individual student records are excluded from bulk reports to preserve learner privacy.",
    ]
    return RenderedEmail(
        subject=subject,
        html_body=_render_base_html(
            badge="Periodic Activity Report",
            heading=f"Activity Summary · {scope_label}",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=metrics,
            cta_label="View Analytics",
            cta_url=url,
        ),
        text_body=_render_text(
            heading=f"Activity Summary · {scope_label}",
            greeting=greeting,
            paragraphs=paragraphs,
            detail_rows=metrics,
            cta_label="View Analytics",
            cta_url=url,
        ),
    )
