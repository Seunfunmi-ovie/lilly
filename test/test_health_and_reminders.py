from datetime import date, datetime, timedelta, timezone
from conftest import register_and_auth, register_vet_and_auth


def test_vaccines_preventives_weight_reminders_and_dashboard(client):
    headers, _ = register_and_auth(client)
    vet_headers, _ = register_vet_and_auth(client)

    # Senior cat (>= 10 yrs) -> 5% weight sensitivity
    cat = client.post(
        "/api/v1/pets",
        headers=headers,
        json={
            "name": "Cleo",
            "species": "cat",
            "birth_date": (date.today() - timedelta(days=365 * 12)).isoformat(),
        },
    ).json()

    # Log weight drop > 5%
    client.post(
        f"/api/v1/pets/{cat['id']}/weights",
        headers=headers,
        json={"recorded_date": (date.today() - timedelta(days=30)).isoformat(), "weight_kg": 4.5},
    )
    client.post(
        f"/api/v1/pets/{cat['id']}/weights",
        headers=headers,
        json={"recorded_date": date.today().isoformat(), "weight_kg": 4.1},
    )
    trend = client.get(f"/api/v1/pets/{cat['id']}/weights", headers=headers).json()
    assert trend["sudden_change_alert"] is True

    # Log overdue preventive
    client.post(
        f"/api/v1/pets/{cat['id']}/preventives",
        headers=headers,
        json={
            "treatment_type": "flea_tick",
            "product_name": "Revolution Plus",
            "date_given": (date.today() - timedelta(days=40)).isoformat(),
            "interval_days": 30,
        },
    )

    # Owner cannot log vaccinations themselves
    owner_vax = client.post(
        f"/api/v1/pets/{cat['id']}/vaccinations",
        headers=headers,
        json={"catalog_code": "cat_fvrcp", "vaccine_name": "FVRCP", "date_given": date.today().isoformat()},
    )
    assert owner_vax.status_code == 403

    # Vet Doctor logs vaccination with catalog code (auto calculates next_due_date)
    vax = client.post(
        f"/api/v1/vet/patients/{cat['id']}/vaccinations",
        headers=vet_headers,
        json={
            "catalog_code": "cat_fvrcp",
            "vaccine_name": "FVRCP",
            "date_given": date.today().isoformat(),
        },
    )
    assert vax.status_code == 201
    assert vax.json()["next_due_date"] is not None
    assert vax.json()["vet_name"] == "Dr. Lilly"

    # Appointment tomorrow triggers reminder (1 day before)
    appt_dt = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    appt = client.post(
        f"/api/v1/pets/{cat['id']}/appointments",
        headers=headers,
        json={"scheduled_at": appt_dt, "reason": "Senior wellness check"},
    )
    assert appt.status_code == 201

    # Evaluate reminders twice -> dispatched once (at-most-once idempotency)
    eval1 = client.post("/api/v1/reminders/evaluate", headers=headers).json()
    eval2 = client.post("/api/v1/reminders/evaluate", headers=headers).json()
    assert eval1["dispatched"] >= 2
    assert eval2["dispatched"] == 0

    reminders = client.get("/api/v1/reminders", headers=headers).json()
    assert len(reminders) == eval1["dispatched"]

    # Snooze a reminder
    snooze = client.post(
        f"/api/v1/reminders/{reminders[0]['id']}/action",
        headers=headers,
        json={"action": "snooze", "snooze_minutes": 120},
    )
    assert snooze.status_code == 200
    assert snooze.json()["status"] == "snoozed"

    # Dashboard reflects overdue parasite status and alerts
    dash = client.get("/api/v1/dashboard", headers=headers).json()
    assert len(dash["pets"]) == 1
    assert dash["pets"][0]["overall_status"] == "overdue"
    assert len(dash["pets"][0]["alerts"]) >= 1
