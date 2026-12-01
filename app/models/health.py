from datetime import date, datetime, timezone
from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Appointment(Base):
    """Veterinary appointment and post-visit outcome record."""

    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    clinic: Mapped[str | None] = mapped_column(String(160), nullable=True)
    vet_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reason: Mapped[str] = mapped_column(String(200), nullable=False)
    appointment_type: Mapped[str] = mapped_column(String(32), default="wellness", nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="scheduled", nullable=False)  # scheduled|completed|cancelled
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    findings: Mapped[str | None] = mapped_column(Text, nullable=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    treatments: Mapped[str | None] = mapped_column(Text, nullable=True)
    cost: Mapped[float | None] = mapped_column(Float, nullable=True)
    follow_up_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    pet = relationship("Pet", back_populates="appointments")


class VaccinationRecord(Base):
    """Administered vaccination record linked to species vaccine catalog."""

    __tablename__ = "vaccination_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    administered_by_vet_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("vet_doctors.id", ondelete="SET NULL"), index=True, nullable=True
    )
    catalog_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    vaccine_name: Mapped[str] = mapped_column(String(160), nullable=False)
    date_given: Mapped[date] = mapped_column(Date, nullable=False)
    batch_number: Mapped[str | None] = mapped_column(String(80), nullable=True)
    vet_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    clinic: Mapped[str | None] = mapped_column(String(160), nullable=True)
    next_due_date: Mapped[date | None] = mapped_column(Date, index=True, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    pet = relationship("Pet", back_populates="vaccinations")


class PreventiveTreatment(Base):
    """Year-round parasite prevention and screening record."""

    __tablename__ = "preventive_treatments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    treatment_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # heartworm | flea_tick | dewormer | heartworm_test | intestinal_exam
    product_name: Mapped[str] = mapped_column(String(160), nullable=False)
    date_given: Mapped[date] = mapped_column(Date, nullable=False)
    interval_days: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    next_due_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    pet = relationship("Pet", back_populates="preventives")


class WeightEntry(Base):
    """Weight & body condition score tracking entry."""

    __tablename__ = "weight_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    recorded_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    body_condition_score: Mapped[int | None] = mapped_column(Integer, nullable=True)  # 1-9 scale
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    pet = relationship("Pet", back_populates="weights")
