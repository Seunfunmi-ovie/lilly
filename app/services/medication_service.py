from datetime import date, datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.email_service import email_service
from app.models.medication import Medication, MedicationDoseLog
from app.models.pet import Pet
from app.models.user import User, VetDoctor
from app.repositories.medication_repository import MedicationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.medication import (
    DoseLogCreateRequest,
    DoseLogResponse,
    MedicationCreateRequest,
    MedicationResponse,
    MedicationUpdateRequest,
    ScheduledDoseToday,
)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _resolve_end_date(
    start_date: date,
    duration_days: int | None,
    end_date: date | None,
    is_ongoing: bool,
) -> date | None:
    if is_ongoing:
        return None
    if end_date is not None:
        return end_date
    if duration_days is not None:
        return start_date + timedelta(days=duration_days - 1)
    return None


class MedicationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = MedicationRepository(db)
        self.user_repo = UserRepository(db)

    def list_medications(self, pet: Pet, active_only: bool = False) -> list[MedicationResponse]:
        meds = self.repo.list_for_pet(pet.id, active_only=active_only)
        return [MedicationResponse.model_validate(m) for m in meds]

    def create_medication(
        self,
        pet: Pet,
        req: MedicationCreateRequest,
        vet_user: User | None = None,
        vet_profile: VetDoctor | None = None,
    ) -> MedicationResponse:
        computed_end = _resolve_end_date(
            req.start_date, req.duration_days, req.end_date, req.is_ongoing
        )
        duration = req.duration_days
        if duration is None and computed_end is not None and computed_end >= req.start_date:
            duration = (computed_end - req.start_date).days + 1

        prescriber = req.prescribing_vet
        if not prescriber and vet_user is not None:
            prescriber = (
                vet_user.name
                if vet_user.name.lower().startswith("dr.")
                else f"Dr. {vet_user.name}"
            )

        med = Medication(
            pet_id=pet.id,
            prescribed_by_vet_id=vet_profile.id if vet_profile else None,
            name=req.name.strip(),
            dose_text=req.dose_text.strip(),
            route=req.route,
            frequency_per_day=req.frequency_per_day,
            schedule_times=sorted(req.schedule_times),
            duration_days=duration,
            start_date=req.start_date,
            end_date=computed_end,
            is_ongoing=req.is_ongoing,
            prescribing_vet=prescriber,
            instructions=req.instructions,
            allergy_interaction_notes=req.allergy_interaction_notes,
            is_active=True,
        )
        med = self.repo.save_medication(med)

        owner = self.user_repo.get_by_id(pet.owner_id)
        if owner is not None and vet_user is not None:
            days_label = f"{duration} day(s)" if duration else ("ongoing" if req.is_ongoing else "scheduled")
            email_service.send_email(
                to_email=owner.email,
                subject=f"[Lilly Pet Tracker] New prescription for {pet.name}",
                body=(
                    f"{prescriber} prescribed {med.name} ({med.dose_text}, {med.route}) "
                    f"for {pet.name} starting {med.start_date.isoformat()} ({days_label})."
                ),
            )

        return MedicationResponse.model_validate(med)

    def update_medication(
        self, pet: Pet, medication_id: int, req: MedicationUpdateRequest
    ) -> MedicationResponse:
        med = self.repo.get_for_pet(medication_id, pet.id)
        if med is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication not found")
        updates = req.model_dump(exclude_unset=True)
        for field, val in updates.items():
            setattr(med, field, sorted(val) if field == "schedule_times" and val else val)

        if "duration_days" in updates and "end_date" not in updates and med.duration_days is not None:
            med.end_date = _resolve_end_date(
                med.start_date, med.duration_days, None, med.is_ongoing
            )
        med = self.repo.save_medication(med)
        return MedicationResponse.model_validate(med)

    def get_today_schedule(self, pet: Pet, now: datetime | None = None) -> list[ScheduledDoseToday]:
        current = now or datetime.now(timezone.utc)
        today: date = current.date()
        meds = self.repo.list_for_pet(pet.id, active_only=True)
        logs = self.repo.list_dose_logs(pet.id, limit=200)

        log_map: dict[tuple[int, str], MedicationDoseLog] = {}
        for log in logs:
            sched = _as_utc(log.scheduled_for)
            if sched.date() == today:
                key = (log.medication_id, sched.strftime("%H:%M"))
                if key not in log_map:
                    log_map[key] = log

        result: list[ScheduledDoseToday] = []
        for med in meds:
            if med.start_date > today:
                continue
            if not med.is_ongoing and med.end_date and med.end_date < today:
                continue

            for hhmm in med.schedule_times:
                try:
                    hour, minute = map(int, hhmm.split(":"))
                except ValueError:
                    hour, minute = 9, 0
                slot_dt = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
                existing_log = log_map.get((med.id, f"{hour:02d}:{minute:02d}"))

                if existing_log is not None:
                    dose_status = existing_log.status
                    logged_by = existing_log.logged_by_name
                    acted_at = _as_utc(existing_log.acted_at)
                else:
                    dose_status = "missed" if slot_dt < current else "pending"
                    logged_by = None
                    acted_at = None

                result.append(
                    ScheduledDoseToday(
                        medication_id=med.id,
                        medication_name=med.name,
                        dose_text=med.dose_text,
                        route=med.route,
                        scheduled_for=slot_dt,
                        time_label=f"{hour:02d}:{minute:02d}",
                        status=dose_status,
                        instructions=med.instructions,
                        logged_by_name=logged_by,
                        acted_at=acted_at,
                    )
                )

        result.sort(key=lambda item: item.scheduled_for)
        return result

    def log_dose(
        self, pet: Pet, medication_id: int, user: User, req: DoseLogCreateRequest
    ) -> DoseLogResponse:
        med = self.repo.get_for_pet(medication_id, pet.id)
        if med is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication not found")

        if req.client_mutation_id:
            existing = self.repo.get_dose_by_client_mutation_id(req.client_mutation_id)
            if existing and existing.medication_id == med.id:
                return DoseLogResponse.model_validate(existing)

        now = datetime.now(timezone.utc)
        dose_log = MedicationDoseLog(
            medication_id=med.id,
            pet_id=pet.id,
            logged_by_user_id=user.id,
            logged_by_name=user.name,
            scheduled_for=_as_utc(req.scheduled_for) if req.scheduled_for else now,
            status=req.status,
            acted_at=_as_utc(req.acted_at) if req.acted_at else now,
            notes=req.notes,
            client_mutation_id=req.client_mutation_id,
        )
        dose_log = self.repo.create_dose_log(dose_log)
        return DoseLogResponse.model_validate(dose_log)

    def list_history(self, pet: Pet) -> list[DoseLogResponse]:
        logs = self.repo.list_dose_logs(pet.id, limit=100)
        return [DoseLogResponse.model_validate(l) for l in logs]
