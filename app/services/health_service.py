from datetime import date, datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.email_service import email_service
from app.core.life_stage import compute_life_stage
from app.models.health import Appointment, PreventiveTreatment, VaccinationRecord, WeightEntry
from app.models.pet import Pet
from app.models.user import User, VetDoctor
from app.repositories.health_repository import HealthRepository
from app.repositories.pet_repository import PetRepository
from app.repositories.user_repository import UserRepository
from app.schemas.health import (
    AppointmentCreateRequest,
    AppointmentResponse,
    AppointmentUpdateRequest,
    PreventiveCreateRequest,
    PreventiveResponse,
    VaccinationCreateRequest,
    VaccinationResponse,
    VaccinationSummaryResponse,
    WeightCreateRequest,
    WeightEntryResponse,
    WeightTrendResponse,
)


def compute_due_status(due_date: date | None, due_soon_days: int = 30, as_of: date | None = None) -> str:
    """Classify a due date into up_to_date, due_soon, or overdue."""
    if due_date is None:
        return "up_to_date"
    today = as_of or date.today()
    if due_date < today:
        return "overdue"
    if (due_date - today).days <= due_soon_days:
        return "due_soon"
    return "up_to_date"


def worst_status(statuses: list[str]) -> str:
    if "overdue" in statuses:
        return "overdue"
    if "due_soon" in statuses:
        return "due_soon"
    return "up_to_date"


def _add_months(d: date, months: int) -> date:
    total_months = (d.month - 1) + months
    year = d.year + total_months // 12
    month = (total_months % 12) + 1
    # Clamp day to valid end of month
    for day in range(d.day, 27, -1):
        try:
            return date(year, month, day)
        except ValueError:
            continue
    return date(year, month, 28)


class HealthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = HealthRepository(db)
        self.pet_repo = PetRepository(db)
        self.user_repo = UserRepository(db)

    # ---- Appointments ----
    def _to_appointment_response(self, pet: Pet, appt: Appointment) -> AppointmentResponse:
        suggested_next = None
        if appt.status == "completed" and appt.appointment_type == "wellness":
            stage = compute_life_stage(
                pet.species, pet.birth_date, pet.size_category, pet.estimated_age_months
            )
            visit_date = appt.scheduled_at.date()
            suggested_next = _add_months(visit_date, stage.recommended_wellness_months)
        data = {
            "id": appt.id,
            "pet_id": appt.pet_id,
            "scheduled_at": appt.scheduled_at,
            "clinic": appt.clinic,
            "vet_name": appt.vet_name,
            "reason": appt.reason,
            "appointment_type": appt.appointment_type,
            "status": appt.status,
            "notes": appt.notes,
            "findings": appt.findings,
            "weight_kg": appt.weight_kg,
            "treatments": appt.treatments,
            "cost": appt.cost,
            "follow_up_date": appt.follow_up_date,
            "suggested_next_wellness_date": suggested_next,
            "created_at": appt.created_at,
        }
        return AppointmentResponse(**data)

    def list_appointments(self, pet: Pet) -> list[AppointmentResponse]:
        return [self._to_appointment_response(pet, a) for a in self.repo.list_appointments(pet.id)]

    def create_appointment(self, pet: Pet, req: AppointmentCreateRequest) -> AppointmentResponse:
        sched = req.scheduled_at
        if sched.tzinfo is None:
            sched = sched.replace(tzinfo=timezone.utc)
        appt = Appointment(
            pet_id=pet.id,
            scheduled_at=sched,
            clinic=req.clinic or pet.regular_vet_clinic,
            vet_name=req.vet_name or pet.regular_vet_name,
            reason=req.reason.strip(),
            appointment_type=req.appointment_type,
            notes=req.notes,
        )
        appt = self.repo.save_appointment(appt)
        return self._to_appointment_response(pet, appt)

    def update_appointment(
        self, pet: Pet, appointment_id: int, req: AppointmentUpdateRequest
    ) -> AppointmentResponse:
        appt = self.repo.get_appointment(appointment_id, pet.id)
        if appt is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
        updates = req.model_dump(exclude_unset=True)
        if "scheduled_at" in updates and updates["scheduled_at"] is not None:
            if updates["scheduled_at"].tzinfo is None:
                updates["scheduled_at"] = updates["scheduled_at"].replace(tzinfo=timezone.utc)
        for field, val in updates.items():
            setattr(appt, field, val)
        appt = self.repo.save_appointment(appt)

        # If a weight was logged during a completed visit, also store it in the weight history
        if req.weight_kg is not None and appt.status == "completed":
            self.repo.create_weight(
                WeightEntry(
                    pet_id=pet.id,
                    recorded_date=appt.scheduled_at.date(),
                    weight_kg=req.weight_kg,
                    notes=f"Recorded at vet visit: {appt.reason}",
                )
            )
        return self._to_appointment_response(pet, appt)

    def delete_appointment(self, pet: Pet, appointment_id: int) -> None:
        appt = self.repo.get_appointment(appointment_id, pet.id)
        if appt is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Appointment not found")
        self.repo.delete_appointment(appt)

    # ---- Vaccinations ----
    def list_vaccinations_summary(self, pet: Pet, as_of: date | None = None) -> VaccinationSummaryResponse:
        records = self.repo.list_vaccinations(pet.id)
        catalog = self.pet_repo.list_vaccines(pet.species)

        responses: list[VaccinationResponse] = []
        statuses: list[str] = []
        recorded_codes: set[str] = set()
        recorded_names_lower: set[str] = set()

        for rec in records:
            st = compute_due_status(rec.next_due_date, due_soon_days=30, as_of=as_of)
            statuses.append(st)
            if rec.catalog_code:
                recorded_codes.add(rec.catalog_code)
            recorded_names_lower.add(rec.vaccine_name.lower())
            responses.append(
                VaccinationResponse(
                    id=rec.id,
                    pet_id=rec.pet_id,
                    administered_by_vet_id=rec.administered_by_vet_id,
                    catalog_code=rec.catalog_code,
                    vaccine_name=rec.vaccine_name,
                    date_given=rec.date_given,
                    batch_number=rec.batch_number,
                    vet_name=rec.vet_name,
                    clinic=rec.clinic,
                    next_due_date=rec.next_due_date,
                    status=st,
                    notes=rec.notes,
                    created_at=rec.created_at,
                )
            )

        stage = compute_life_stage(
            pet.species, pet.birth_date, pet.size_category, pet.estimated_age_months, as_of=as_of
        )
        missing_core: list[str] = []
        for cat_item in catalog:
            if not cat_item.is_core:
                continue
            # FeLV is core for kittens < 1 yr, risk-based for adults
            if cat_item.code == "cat_felv" and stage.age_months >= 12:
                continue
            has_code = cat_item.code in recorded_codes
            has_name = any(cat_item.name.split(" ")[0].lower() in nm for nm in recorded_names_lower)
            if not (has_code or has_name):
                missing_core.append(cat_item.name)

        incomplete_young_series = stage.age_months < 12 and len(missing_core) > 0
        overall = worst_status(statuses)
        if incomplete_young_series and overall == "up_to_date":
            overall = "due_soon"

        certificate = {
            "pet_name": pet.name,
            "species": pet.species,
            "breed": pet.breed,
            "microchip_number": pet.microchip_number,
            "birth_date": pet.birth_date.isoformat() if pet.birth_date else None,
            "regular_vet": pet.regular_vet_clinic or pet.regular_vet_name,
            "generated_on": (as_of or date.today()).isoformat(),
            "vaccines": [
                {
                    "vaccine_name": r.vaccine_name,
                    "date_given": r.date_given.isoformat(),
                    "batch_number": r.batch_number,
                    "vet_name": r.vet_name,
                    "next_due_date": r.next_due_date.isoformat() if r.next_due_date else None,
                    "status": r.status,
                }
                for r in responses
            ],
        }

        return VaccinationSummaryResponse(
            overall_status=overall,
            incomplete_young_series=incomplete_young_series,
            missing_core_vaccines=missing_core,
            records=responses,
            certificate_summary=certificate,
        )

    def create_vaccination(
        self,
        pet: Pet,
        req: VaccinationCreateRequest,
        vet_user: User | None = None,
        vet_profile: VetDoctor | None = None,
    ) -> VaccinationResponse:
        next_due = req.next_due_date
        if next_due is None and req.catalog_code:
            cat_item = self.pet_repo.get_vaccine_by_code(req.catalog_code)
            if cat_item:
                next_due = _add_months(req.date_given, cat_item.booster_interval_months)

        vet_display = req.vet_name
        if not vet_display and vet_user is not None:
            vet_display = (
                vet_user.name
                if vet_user.name.lower().startswith("dr.")
                else f"Dr. {vet_user.name}"
            )
        clinic_display = req.clinic or (vet_profile.clinic_name if vet_profile else None) or pet.regular_vet_clinic

        record = VaccinationRecord(
            pet_id=pet.id,
            administered_by_vet_id=vet_profile.id if vet_profile else None,
            catalog_code=req.catalog_code,
            vaccine_name=req.vaccine_name.strip(),
            date_given=req.date_given,
            batch_number=req.batch_number,
            vet_name=vet_display or pet.regular_vet_name,
            clinic=clinic_display,
            next_due_date=next_due,
            notes=req.notes,
        )
        record = self.repo.create_vaccination(record)
        st = compute_due_status(record.next_due_date, due_soon_days=30)

        owner = self.user_repo.get_by_id(pet.owner_id)
        if owner is not None and vet_user is not None:
            due_msg = f" Next booster due: {next_due.isoformat()}." if next_due else ""
            email_service.send_email(
                to_email=owner.email,
                subject=f"[Lilly Pet Tracker] Vaccination recorded for {pet.name}",
                body=f"{vet_display} logged {record.vaccine_name} for {pet.name} on {record.date_given.isoformat()}.{due_msg}",
            )

        return VaccinationResponse(
            id=record.id,
            pet_id=record.pet_id,
            administered_by_vet_id=record.administered_by_vet_id,
            catalog_code=record.catalog_code,
            vaccine_name=record.vaccine_name,
            date_given=record.date_given,
            batch_number=record.batch_number,
            vet_name=record.vet_name,
            clinic=record.clinic,
            next_due_date=record.next_due_date,
            status=st,
            notes=record.notes,
            created_at=record.created_at,
        )

    # ---- Preventives ----
    def list_preventives(self, pet: Pet, as_of: date | None = None) -> list[PreventiveResponse]:
        items = self.repo.list_preventives(pet.id)
        return [
            PreventiveResponse(
                id=p.id,
                pet_id=p.pet_id,
                treatment_type=p.treatment_type,
                product_name=p.product_name,
                date_given=p.date_given,
                interval_days=p.interval_days,
                next_due_date=p.next_due_date,
                status=compute_due_status(p.next_due_date, due_soon_days=7, as_of=as_of),
                notes=p.notes,
                created_at=p.created_at,
            )
            for p in items
        ]

    def create_preventive(self, pet: Pet, req: PreventiveCreateRequest) -> PreventiveResponse:
        default_intervals = {
            "heartworm": 30,
            "flea_tick": 30,
            "dewormer": 30,
            "heartworm_test": 365,
            "intestinal_exam": 180,
        }
        interval = req.interval_days or default_intervals.get(req.treatment_type, 30)
        next_due = req.next_due_date or (req.date_given + timedelta(days=interval))
        record = PreventiveTreatment(
            pet_id=pet.id,
            treatment_type=req.treatment_type,
            product_name=req.product_name.strip(),
            date_given=req.date_given,
            interval_days=interval,
            next_due_date=next_due,
            notes=req.notes,
        )
        record = self.repo.create_preventive(record)
        return PreventiveResponse(
            id=record.id,
            pet_id=record.pet_id,
            treatment_type=record.treatment_type,
            product_name=record.product_name,
            date_given=record.date_given,
            interval_days=record.interval_days,
            next_due_date=record.next_due_date,
            status=compute_due_status(record.next_due_date, due_soon_days=7),
            notes=record.notes,
            created_at=record.created_at,
        )

    # ---- Weight ----
    def get_weight_trend(self, pet: Pet) -> WeightTrendResponse:
        entries = self.repo.list_weights(pet.id)
        latest = entries[-1].weight_kg if entries else None
        change_pct = None
        sudden_alert = False
        alert_msg = None

        if len(entries) >= 2:
            prev = entries[-2].weight_kg
            curr = entries[-1].weight_kg
            if prev > 0:
                change_pct = round(((curr - prev) / prev) * 100.0, 2)
                stage = compute_life_stage(
                    pet.species, pet.birth_date, pet.size_category, pet.estimated_age_months
                )
                # Extra sensitivity for senior/geriatric cats (PRD Section 6.8)
                threshold = 5.0 if (pet.species == "cat" and stage.is_senior) else 8.0
                if abs(change_pct) >= threshold:
                    sudden_alert = True
                    direction = "gain" if change_pct > 0 else "loss"
                    alert_msg = (
                        f"Sudden weight {direction} of {abs(change_pct):.1f}% detected since the previous entry. "
                        "Consider consulting your veterinarian."
                    )

        return WeightTrendResponse(
            entries=[WeightEntryResponse.model_validate(e) for e in entries],
            latest_weight_kg=latest,
            change_percent=change_pct,
            sudden_change_alert=sudden_alert,
            alert_message=alert_msg,
        )

    def create_weight(self, pet: Pet, req: WeightCreateRequest) -> WeightEntryResponse:
        entry = WeightEntry(
            pet_id=pet.id,
            recorded_date=req.recorded_date,
            weight_kg=req.weight_kg,
            body_condition_score=req.body_condition_score,
            notes=req.notes,
        )
        entry = self.repo.create_weight(entry)
        return WeightEntryResponse.model_validate(entry)
