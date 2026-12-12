from datetime import timedelta

from app.core.limiter import limiter
from app.core.security import create_access_token
from tests.conftest import unique_email


def test_register_and_duplicate_rejection(client, cleanup_users):
    email = unique_email("aarav")
    cleanup_users.append(email)

    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Aarav Sharma",
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["email"] == email
    assert body["user"]["full_name"] == "Aarav Sharma"
    assert body["user"]["onboarding_completed"] is False

    dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Aarav Duplicate",
            "email": email.upper(),
            "password": "StrongPassword123!",
        },
    )
    assert dup.status_code == 409


def test_login_success_and_wrong_password_generic_error(client, cleanup_users):
    email = unique_email("login")
    cleanup_users.append(email)

    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Priya Nair",
            "email": email,
            "password": "ValidPassword99!",
        },
    )

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPassword!"},
    )
    assert bad.status_code == 401
    assert bad.json()["detail"] == "Invalid email or password."

    missing = client.post(
        "/api/v1/auth/login",
        json={"email": unique_email("nobody"), "password": "WrongPassword!"},
    )
    assert missing.status_code == 401
    assert missing.json()["detail"] == "Invalid email or password."

    good = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "ValidPassword99!"},
    )
    assert good.status_code == 200
    assert good.json()["access_token"]


def test_protected_routes_invalid_and_expired_tokens(client, cleanup_users):
    unauth = client.get("/api/v1/auth/me")
    assert unauth.status_code == 401

    invalid = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not.a.valid.jwt"},
    )
    assert invalid.status_code == 401

    email = unique_email("expired")
    cleanup_users.append(email)
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Kiran Rao",
            "email": email,
            "password": "StrongPassword123!",
        },
    )
    user_id = reg.json()["user"]["id"]
    expired_token, _, _ = create_access_token(
        subject=user_id,
        expires_delta=timedelta(seconds=-10),
    )

    exp_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert exp_res.status_code == 401
    assert "expired" in exp_res.json()["detail"].lower()


def test_logout_revokes_token_and_profile_onboarding_isolated(client, cleanup_users):
    email_a = unique_email("usera")
    email_b = unique_email("userb")
    cleanup_users.extend([email_a, email_b])

    reg_a = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Aarav E",
            "email": email_a,
            "password": "StrongPassword123!",
        },
    )
    token_a = reg_a.json()["access_token"]
    headers_a = {"Authorization": f"Bearer {token_a}"}

    reg_b = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Meera K",
            "email": email_b,
            "password": "StrongPassword123!",
        },
    )
    token_b = reg_b.json()["access_token"]
    headers_b = {"Authorization": f"Bearer {token_b}"}

    # Update A's profile & onboarding
    put_a = client.put(
        "/api/v1/profile",
        headers=headers_a,
        json={
            "college": "NIT Trichy",
            "degree": "B.Tech",
            "department": "ECE",
            "academic_year": 3,
            "semester": 5,
            "target_career_slug": "embedded-systems-engineer",
            "weekly_hours": 14,
            "career_goals": "Build firmware for automotive ECUs",
            "onboarding_completed": True,
        },
    )
    assert put_a.status_code == 200
    assert put_a.json()["college"] == "NIT Trichy"
    assert put_a.json()["onboarding_completed"] is True

    # Ensure B's profile was untouched
    get_b = client.get("/api/v1/profile", headers=headers_b)
    assert get_b.status_code == 200
    assert get_b.json()["college"] is None
    assert get_b.json()["onboarding_completed"] is False

    # Verify /auth/me reflects onboarding_completed for A
    me_a = client.get("/api/v1/auth/me", headers=headers_a)
    assert me_a.status_code == 200
    assert me_a.json()["onboarding_completed"] is True

    # Logout A and confirm token A is rejected afterwards
    out_a = client.post("/api/v1/auth/logout", headers=headers_a)
    assert out_a.status_code == 200

    after_logout = client.get("/api/v1/auth/me", headers=headers_a)
    assert after_logout.status_code == 401


def test_login_rate_limiting_enforced(client, cleanup_users):
    email = unique_email("ratelimit")
    cleanup_users.append(email)
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Rate Test",
            "email": email,
            "password": "StrongPassword123!",
        },
    )

    limiter.reset()
    limiter.enabled = True
    try:
        statuses = []
        for _ in range(16):
            r = client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": "WrongPassword!"},
            )
            statuses.append(r.status_code)
        assert 429 in statuses
    finally:
        limiter.enabled = False
        limiter.reset()
