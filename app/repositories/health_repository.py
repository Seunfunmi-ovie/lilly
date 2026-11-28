from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.health import Appointment, PreventiveTreatment, VaccinationRecord, WeightEntry


class HealthRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # Appointments
    def list_appointments(self, pet_id: int) -> list[Appointment]:
        stmt = select(Appointment).where(Appointment.pet_id == pet_id).order_by(Appointment.scheduled_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_appointment(self, appointment_id: int, pet_id: int) -> Appointment | None:
        return self.db.scalar(
            select(Appointment).where(Appointment.id == appointment_id, Appointment.pet_id == pet_id)
        )

    def save_appointment(self, appt: Appointment) -> Appointment:
        self.db.add(appt)
        self.db.commit()
        self.db.refresh(appt)
        return appt

    def delete_appointment(self, appt: Appointment) -> None:
        self.db.delete(appt)
        self.db.commit()

    # Vaccinations
    def list_vaccinations(self, pet_id: int) -> list[VaccinationRecord]:
        stmt = (
            select(VaccinationRecord)
            .where(VaccinationRecord.pet_id == pet_id)
            .order_by(VaccinationRecord.date_given.desc())
        )
        return list(self.db.scalars(stmt).all())

    def create_vaccination(self, record: VaccinationRecord) -> VaccinationRecord:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    # Preventives
    def list_preventives(self, pet_id: int) -> list[PreventiveTreatment]:
        stmt = (
            select(PreventiveTreatment)
            .where(PreventiveTreatment.pet_id == pet_id)
            .order_by(PreventiveTreatment.next_due_date.asc())
        )
        return list(self.db.scalars(stmt).all())

    def create_preventive(self, record: PreventiveTreatment) -> PreventiveTreatment:
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    # Weight
    def list_weights(self, pet_id: int) -> list[WeightEntry]:
        stmt = (
            select(WeightEntry)
            .where(WeightEntry.pet_id == pet_id)
            .order_by(WeightEntry.recorded_date.asc(), WeightEntry.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def create_weight(self, entry: WeightEntry) -> WeightEntry:
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry
