def test_register_login_and_me(client):
    register_resp = client.post(
        "/api/auth/register",
        json={
            "name": "Aarav Mehta",
            "email": "aarav@hyundai-test.com",
            "password": "Password123!",
        },
    )
    assert register_resp.status_code == 201
    reg_data = register_resp.json()
    assert reg_data["token_type"] == "bearer"
    assert reg_data["access_token"]
    assert reg_data["user"]["email"] == "aarav@hyundai-test.com"
    assert "hashed_password" not in reg_data["user"]

    login_resp = client.post(
        "/api/auth/login",
        json={"email": "aarav@hyundai-test.com", "password": "Password123!"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    me_resp = client.get(
        "/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_resp.status_code == 200
    assert me_resp.json()["name"] == "Aarav Mehta"


def test_duplicate_email_rejected(client):
    payload = {
        "name": "User One",
        "email": "dup@example.com",
        "password": "Password123!",
    }
    first = client.post("/api/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post("/api/auth/register", json=payload)
    assert second.status_code == 409


def test_invalid_login_and_unauthorized_access(client):
    client.post(
        "/api/auth/register",
        json={
            "name": "Valid User",
            "email": "valid@example.com",
            "password": "Password123!",
        },
    )

    bad_login = client.post(
        "/api/auth/login",
        json={"email": "valid@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    no_token = client.get("/api/auth/me")
    assert no_token.status_code == 401

    bad_token = client.get(
        "/api/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert bad_token.status_code == 401


def test_update_profile_and_password(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "name": "Original Name",
            "email": "profile@example.com",
            "password": "OldPassword123",
        },
    )
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    patch_resp = client.patch(
        "/api/auth/me",
        headers=headers,
        json={
            "name": "Updated Name",
            "current_password": "OldPassword123",
            "new_password": "NewPassword456",
        },
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["name"] == "Updated Name"

    new_login = client.post(
        "/api/auth/login",
        json={"email": "profile@example.com", "password": "NewPassword456"},
    )
    assert new_login.status_code == 200
