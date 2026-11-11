"""Auth stack integration tests (converted from tmp_smoke_auth.py).

Covers registration, login, rate limiting, refresh-token rotation with reuse
detection, logout, password reset and the CSRF origin check.
"""

from __future__ import annotations

import httpx

PATIENT_PAYLOAD = {
    "fullName": "Eleanor Vance",
    "email": "eleanor@example.com",
    "password": "S3curePass!",
    "phone": "+1-555-0142",
    "age": 34,
    "gender": "Female",
    "emergencyContact": "James Vance (Spouse) +1-555-0193",
    "medicalHistoryNotes": "Prior ACL reconstruction (2022)",
    "disclaimerAccepted": True,
}

DOCTOR_PAYLOAD = {
    "fullName": "Dr. Marcus Vance, PT, OCS",
    "email": "marcus.vance@example.com",
    "password": "S3curePass!",
    "qualification": "Master of Physical Therapy, OCS",
    "registrationNumber": "PT-NY-771203",
    "specialization": "Orthopedic Rehabilitation",
    "experienceYears": 9,
    "clinicName": "Brooklyn Sports Physiotherapy",
    "disclaimerAccepted": True,
}


async def test_health_endpoints(client: httpx.AsyncClient):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "healthy", "service": "backend"}

    r = await client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "healthy"
    assert r.json()["data"]["database"] == "connected"


async def test_patient_registration_and_me(client: httpx.AsyncClient):
    r = await client.post("/api/v1/auth/register/patient", json=PATIENT_PAYLOAD)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["data"]["user"]["role"] == "patient"
    assert body["data"]["user"]["id"]
    # Registration issues a session immediately.
    assert "pn_access" in r.cookies
    assert "pn_refresh" in r.cookies

    # The clinical disclaimer is mandatory.
    bad = {**PATIENT_PAYLOAD, "disclaimerAccepted": False, "email": "x@example.com"}
    r = await client.post("/api/v1/auth/register/patient", json=bad)
    assert r.status_code == 422, r.status_code

    # Duplicate e-mail must not leak or overwrite the existing account.
    r = await client.post("/api/v1/auth/register/patient", json=PATIENT_PAYLOAD)
    assert r.status_code == 409, r.status_code

    # The session cookie resolves to the registered user.
    r = await client.get("/api/v1/auth/me")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["user"]["email"] == "eleanor@example.com"


async def test_login_success_failure_and_rate_limit(client: httpx.AsyncClient):
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "eleanor@example.com", "password": "S3curePass!"},
    )
    assert r.status_code == 200, r.text
    data = r.json()["data"]
    assert data["expiresIn"] == 900  # matches ACCESS_TOKEN_EXPIRE_MINUTES=15
    assert data["user"]["email"] == "eleanor@example.com"

    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "eleanor@example.com", "password": "wrong-pass-1"},
    )
    assert r.status_code == 401, r.status_code
    # A bad password is not a session-expiry condition.
    assert r.headers.get("www-authenticate") != "refresh_expired"

    # RATE_LIMIT_LOGIN_ATTEMPTS = 5 per window -> the 6th attempt is throttled.
    for _ in range(4):
        await client.post(
            "/api/v1/auth/login",
            json={"email": "eleanor@example.com", "password": "wrong-pass-1"},
        )
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "eleanor@example.com", "password": "wrong-pass-1"},
    )
    assert r.status_code == 429, r.status_code


async def test_doctor_registration_requires_verification(client: httpx.AsyncClient):
    r = await client.post("/api/v1/auth/register/doctor", json=DOCTOR_PAYLOAD)
    assert r.status_code == 201, r.text
    # Doctors are not active until an admin verifies the licence.
    assert r.json()["data"]["user"] is None

    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "marcus.vance@example.com", "password": "S3curePass!"},
    )
    assert r.status_code == 403, r.text


async def test_refresh_rotation_and_reuse_detection(
    make_client, seeded_db
):
    """Refresh tokens rotate on use; replaying an old one revokes the family."""
    c3 = await make_client()

    payload = {**PATIENT_PAYLOAD, "email": "rotate@example.com"}
    r = await c3.post("/api/v1/auth/register/patient", json=payload)
    assert r.status_code == 201, r.text

    original_refresh = c3.cookies.get("pn_refresh")
    assert original_refresh, "registration must set a refresh cookie"

    r = await c3.post("/api/v1/auth/refresh")
    assert r.status_code == 200, r.text
    assert r.json()["data"]["user"]["id"]

    rotated_refresh = c3.cookies.get("pn_refresh")
    assert rotated_refresh and rotated_refresh != original_refresh

    # Replaying the consumed token must fail.
    replay = await make_client()
    r = await replay.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"pn_refresh={original_refresh}"},
    )
    assert r.status_code == 401, f"got {r.status_code} {r.text}"

    # Reuse detection revokes the whole token family: the rotated token dies too.
    successor = await make_client()
    r = await successor.post(
        "/api/v1/auth/refresh",
        headers={"Cookie": f"pn_refresh={rotated_refresh}"},
    )
    assert r.status_code == 401, f"got {r.status_code} {r.text}"


async def test_logout_and_unauthenticated_me(client, make_client):
    r = await client.post("/api/v1/auth/logout")
    assert r.status_code == 200, r.text

    anon = await make_client()
    r = await anon.get("/api/v1/auth/me")
    assert r.status_code == 401, r.status_code


async def test_password_reset_does_not_enumerate_accounts(client):
    r = await client.post(
        "/api/v1/auth/forgot-password", json={"email": "eleanor@example.com"}
    )
    assert r.status_code == 200
    assert "message" in r.json()

    # Unknown addresses must produce an indistinguishable response.
    r = await client.post(
        "/api/v1/auth/forgot-password", json={"email": "nobody@example.com"}
    )
    assert r.status_code == 200, r.status_code

    r = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": "x" * 32, "newPassword": "NewPass123!"},
    )
    assert r.status_code == 404, r.status_code


async def test_csrf_origin_check(client: httpx.AsyncClient):
    """Unsafe cross-origin browser requests are rejected (Origin present and
    not allow-listed). Tools that send no Origin are unaffected."""
    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "a@b.co", "password": "whatever1"},
        headers={"origin": "https://evil.example"},
    )
    assert r.status_code == 403, r.status_code

    r = await client.post(
        "/api/v1/auth/login",
        json={"email": "a@b.co", "password": "whatever1"},
        headers={"origin": "http://localhost:3000"},
    )
    assert r.status_code != 403, "allow-listed origin must not be blocked"
