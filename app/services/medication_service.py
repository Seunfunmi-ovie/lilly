from datetime import date, datetime, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.medication import Medication, MedicationDoseLog
from app.models.pet import Pet
from app.models.user import User
from app.repositories.medication_repository import MedicationRepository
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


class MedicationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = MedicationRepository(db)

    def list_medications(self, pet: Pet, active_only: bool = False) -> list[MedicationResponse]:
        meds = self.repo.list_for_pet(pet.id, active_only=active_only)
        return [MedicationResponse.model_validate(m) for m in meds]

    def create_medication(self, pet: Pet, req: MedicationCreateRequest) -> MedicationResponse:
        med = Medication(
            pet_id=pet.id,
            name=req.name.strip(),
            dose_text=req.dose_text.strip(),
            route=req.route,
            frequency_per_day=req.frequency_per_day,
            schedule_times=sorted(req.schedule_times),
            start_date=req.start_date,
            end_date=req.end_date,
            is_ongoing=req.is_ongoing,
            prescribing_vet=req.prescribing_vet,
            instructions=req.instructions,
            allergy_interaction_notes=req.allergy_interaction_notes,
            is_active=True,
        )
        med = self.repo.save_medication(med)
        return MedicationResponse.model_validate(med)

    def update_medication(self, pet: Pet, medication_id: int, req: MedicationUpdateRequest) -> MedicationResponse:
        med = self.repo.get_for_pet(medication_id, pet.id)
        if med is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Medication not found")
        for field, val in req.model_dump(exclude_unset=True).items():
            setattr(med, field, sorted(val) if field == "schedule_times" and val else val)
        med = self.repo.save_medication(med)
        return MedicationResponse.model_validate(med)

    def get_today_schedule(self, pet: Pet, now: datetime | None = None) -> list[ScheduledDoseToday]:
        current = now or datetime.now(timezone.utc)
        today: date = current.date()
        meds = self.repo.list_for_pet(pet.id, active_only=True)
        logs = self.repo.list_dose_logs(pet.id, limit=200)

        # Map (medication_id, scheduled_hhmm_date) -> latest dose log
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
