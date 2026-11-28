from conftest import register_and_auth


def test_auth_lifecycle_isolation_and_rate_limit(client):
    # Register user 1
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "Alice", "email": "alice@example.com", "password": "password123"},
    )
    assert reg.status_code == 201
    token_data = reg.json()
    verify_token = token_data["dev_verification_token"]
    headers1 = {"Authorization": f"Bearer {token_data['access_token']}"}

    # Verify email
    v_resp = client.post("/api/v1/auth/verify-email", json={"token": verify_token})
    assert v_resp.status_code == 200
    assert v_resp.json()["is_verified"] is True

    # Refresh token
    ref = client.post("/api/v1/auth/refresh", json={"refresh_token": token_data["refresh_token"]})
    assert ref.status_code == 200

    # User 1 creates a pet
    pet_resp = client.post(
        "/api/v1/pets",
        headers=headers1,
        json={"name": "Lilly", "species": "dog", "breed": "Golden Retriever"},
    )
    assert pet_resp.status_code == 201
    pet_id = pet_resp.json()["id"]

    # User 2 cannot read User 1's pet
    headers2, _ = register_and_auth(client, email="bob@example.com", name="Bob")
    forbidden = client.get(f"/api/v1/pets/{pet_id}", headers=headers2)
    assert forbidden.status_code == 404

    # Export and delete account
    exp = client.get("/api/v1/auth/export", headers=headers1)
    assert exp.status_code == 200
    assert len(exp.json()["pets"]) == 1

    # Rate limit on repeated failed logins
    for _ in range(10):
        fail = client.post(
            "/api/v1/auth/login",
            json={"email": "alice@example.com", "password": "wrong-password"},
        )
        assert fail.status_code == 401
    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "wrong-password"},
    )
    assert blocked.status_code == 429

    # Delete user 1
    del_resp = client.delete("/api/v1/auth/me", headers=headers1)
    assert del_resp.status_code == 204
