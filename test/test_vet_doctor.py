from datetime import date, timedelta
from app.core.email_service import email_service
from conftest import register_and_auth, register_vet_and_auth


def test_vet_doctor_access_across_all_owners_and_email_notifications(client):
    owner1_headers, _ = register_and_auth(client, email="owner1@example.com", name="Owner One")
    owner2_headers, _ = register_and_auth(client, email="owner2@example.com", name="Owner Two")
    vet_headers, _ = register_vet_and_auth(client)

    # Registration emails sent to outbox
    assert any(m.to == "owner1@example.com" and "Verify" in m.subject for m in email_service.outbox)

    pet1 = client.post(
        "/api/v1/pets",
        headers=owner1_headers,
        json={"name": "Max", "species": "dog", "breed": "Beagle"},
    ).json()
    pet2 = client.post(
        "/api/v1/pets",
        headers=owner2_headers,
        json={"name": "Luna", "species": "cat", "breed": "Siamese"},
    ).json()

    # Non-vet owner cannot access vet portal
    assert client.get("/api/v1/vet/patients", headers=owner1_headers).status_code == 403

    # Vet Doctor sees ALL owners' pets
    patients = client.get("/api/v1/vet/patients", headers=vet_headers).json()
    pet_ids = {p["pet_id"] for p in patients}
    assert pet1["id"] in pet_ids
    assert pet2["id"] in pet_ids

    # Vet inputs 10 days of medication & vaccination for Owner 2's cat
    med_resp = client.post(
        f"/api/v1/vet/patients/{pet2['id']}/medications",
        headers=vet_headers,
        json={
            "name": "Clavamox",
            "dose_text": "62.5mg",
            "route": "oral",
            "frequency_per_day": 2,
            "schedule_times": ["08:00", "20:00"],
            "duration_days": 10,
            "start_date": date.today().isoformat(),
            "instructions": "Give with food for 10 days",
        },
    )
    assert med_resp.status_code == 201
    med_data = med_resp.json()
    assert med_data["duration_days"] == 10
    assert med_data["end_date"] == (date.today() + timedelta(days=9)).isoformat()
    assert med_data["prescribing_vet"] == "Dr. Lilly"

    vax_resp = client.post(
        f"/api/v1/vet/patients/{pet2['id']}/vaccinations",
        headers=vet_headers,
        json={
            "catalog_code": "cat_rabies",
            "vaccine_name": "Rabies",
            "date_given": date.today().isoformat(),
            "batch_number": "RB-991",
        },
    )
    assert vax_resp.status_code == 201

    # Owner 2 immediately sees the vet's medication & vaccination on their account
    owner2_meds = client.get(f"/api/v1/pets/{pet2['id']}/medications", headers=owner2_headers).json()
    owner2_vax = client.get(f"/api/v1/pets/{pet2['id']}/vaccinations", headers=owner2_headers).json()
    assert len(owner2_meds) == 1
    assert owner2_meds[0]["duration_days"] == 10
    assert len(owner2_vax["records"]) == 1
    assert owner2_vax["records"][0]["batch_number"] == "RB-991"

    # Owner 2 received email notifications for the prescription & vaccination
    assert any(m.to == "owner2@example.com" and "prescription" in m.subject.lower() for m in email_service.outbox)
    assert any(m.to == "owner2@example.com" and "vaccination" in m.subject.lower() for m in email_service.outbox)


def test_seeded_dr_lilly_can_login_and_view_patients(client):
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": "lilly.vet@lillypettracker.com", "password": "LillyVet123!"},
    )
    assert login_resp.status_code == 200, login_resp.text
    data = login_resp.json()
    assert data["user"]["role"] == "vet_doctor"
    assert data["user"]["name"] == "Lilly"

    vet_headers = {"Authorization": f"Bearer {data['access_token']}"}
    patients_resp = client.get("/api/v1/vet/patients", headers=vet_headers)
    assert patients_resp.status_code == 200
