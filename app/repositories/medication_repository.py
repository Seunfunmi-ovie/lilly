from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.medication import Medication, MedicationDoseLog


class MedicationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_pet(self, pet_id: int, active_only: bool = False) -> list[Medication]:
        stmt = select(Medication).where(Medication.pet_id == pet_id)
        if active_only:
            stmt = stmt.where(Medication.is_active.is_(True))
        stmt = stmt.order_by(Medication.is_active.desc(), Medication.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_for_pet(self, medication_id: int, pet_id: int) -> Medication | None:
        return self.db.scalar(
            select(Medication).where(Medication.id == medication_id, Medication.pet_id == pet_id)
        )

    def save_medication(self, med: Medication) -> Medication:
        self.db.add(med)
        self.db.commit()
        self.db.refresh(med)
        return med

    def list_dose_logs(self, pet_id: int, medication_id: int | None = None, limit: int = 100) -> list[MedicationDoseLog]:
        stmt = select(MedicationDoseLog).where(MedicationDoseLog.pet_id == pet_id)
        if medication_id is not None:
            stmt = stmt.where(MedicationDoseLog.medication_id == medication_id)
        stmt = stmt.order_by(MedicationDoseLog.scheduled_for.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def get_dose_by_client_mutation_id(self, client_mutation_id: str) -> MedicationDoseLog | None:
        return self.db.scalar(
            select(MedicationDoseLog).where(MedicationDoseLog.client_mutation_id == client_mutation_id)
        )

    def create_dose_log(self, dose_log: MedicationDoseLog) -> MedicationDoseLog:
        self.db.add(dose_log)
        self.db.commit()
        self.db.refresh(dose_log)
        return dose_log
