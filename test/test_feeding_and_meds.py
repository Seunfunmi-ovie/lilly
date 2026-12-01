from datetime import date, datetime, timedelta, timezone
from conftest import register_and_auth, register_vet_and_auth


def test_species_separation_feeding_medications_and_idempotency(client):
    headers, _ = register_and_auth(client)
    vet_headers, _ = register_vet_and_auth(client)

    # Create a dog and a cat
    dog = client.post(
        "/api/v1/pets",
        headers=headers,
        json={
            "name": "Biscuit",
            "species": "dog",
            "breed": "Labrador Retriever",
            "birth_date": (date.today() - timedelta(days=120)).isoformat(),
        },
    ).json()
    cat = client.post(
        "/api/v1/pets",
        headers=headers,
        json={
            "name": "Mochi",
            "species": "cat",
            "breed": "Domestic Shorthair",
            "indoor_outdoor": "indoor",
            "birth_date": (date.today() - timedelta(days=365 * 11)).isoformat(),
        },
    ).json()

    assert dog["life_stage"]["stage"] == "puppy"
    assert dog["size_category"] == "large"
    assert cat["life_stage"]["stage"] == "senior"

    # Dog has walk task, Cat has litter box task
    dog_tasks = client.get(f"/api/v1/pets/{dog['id']}/care-tasks", headers=headers).json()
    cat_tasks = client.get(f"/api/v1/pets/{cat['id']}/care-tasks", headers=headers).json()
    assert any(t["task_type"] == "walk_exercise" for t in dog_tasks)
    assert any(t["task_type"] == "litter_box_clean" for t in cat_tasks)

    # Offline idempotent feeding tap & appetite alert on 2 reduced/refused meals
    m1 = client.post(
        f"/api/v1/pets/{cat['id']}/feeding/logs",
        headers=headers,
        json={"appetite": "ate_less", "client_mutation_id": "offline-feed-1"},
    )
    m1_dup = client.post(
        f"/api/v1/pets/{cat['id']}/feeding/logs",
        headers=headers,
        json={"appetite": "ate_less", "client_mutation_id": "offline-feed-1"},
    )
    assert m1.status_code == 201
    assert m1.json()["id"] == m1_dup.json()["id"]

    client.post(
        f"/api/v1/pets/{cat['id']}/feeding/logs",
        headers=headers,
        json={"appetite": "refused", "client_mutation_id": "offline-feed-2"},
    )
    summary = client.get(f"/api/v1/pets/{cat['id']}/feeding", headers=headers).json()
    assert summary["appetite_alert"] is True
    assert summary["last_fed_by"] == "Oluwaseun"

    # Owner cannot prescribe medications themselves
    owner_med_attempt = client.post(
        f"/api/v1/pets/{dog['id']}/medications",
        headers=headers,
        json={
            "name": "Amoxicillin",
            "dose_text": "250mg",
            "route": "oral",
            "frequency_per_day": 1,
            "schedule_times": ["09:00"],
            "duration_days": 7,
            "start_date": date.today().isoformat(),
        },
    )
    assert owner_med_attempt.status_code == 403

    # Vet Doctor prescribes medication with duration_days -> reflects on owner's pet page
    med = client.post(
        f"/api/v1/vet/patients/{dog['id']}/medications",
        headers=vet_headers,
        json={
            "name": "Amoxicillin",
            "dose_text": "250mg",
            "route": "oral",
            "frequency_per_day": 1,
            "schedule_times": ["09:00"],
            "duration_days": 7,
            "start_date": date.today().isoformat(),
        },
    ).json()
    assert med["duration_days"] == 7
    assert med["end_date"] == (date.today() + timedelta(days=6)).isoformat()

    today_doses = client.get(f"/api/v1/pets/{dog['id']}/medications/today", headers=headers).json()
    assert len(today_doses) == 1

    sched_dt = datetime.now(timezone.utc).replace(hour=9, minute=0, second=0, microsecond=0).isoformat()
    dose_log = client.post(
        f"/api/v1/pets/{dog['id']}/medications/{med['id']}/doses",
        headers=headers,
        json={"scheduled_for": sched_dt, "status": "given", "client_mutation_id": "dose-1"},
    )
    assert dose_log.status_code == 201
    today_after = client.get(f"/api/v1/pets/{dog['id']}/medications/today", headers=headers).json()
    assert today_after[0]["status"] == "given"
