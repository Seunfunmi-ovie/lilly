from datetime import date, datetime, timezone
from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Medication(Base):
    """Vet-prescribed medication regimen for a pet."""

    __tablename__ = "medications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    prescribed_by_vet_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("vet_doctors.id", ondelete="SET NULL"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    dose_text: Mapped[str] = mapped_column(String(120), nullable=False)
    route: Mapped[str] = mapped_column(String(32), default="oral", nullable=False)  # oral|topical|injection|drops|other
    frequency_per_day: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    schedule_times: Mapped[list[str]] = mapped_column(JSON, default=lambda: ["09:00"], nullable=False)
    duration_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_ongoing: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    prescribing_vet: Mapped[str | None] = mapped_column(String(120), nullable=True)
    instructions: Mapped[str | None] = mapped_column(Text, nullable=True)
    allergy_interaction_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    pet = relationship("Pet", back_populates="medications")
    dose_logs = relationship("MedicationDoseLog", back_populates="medication", cascade="all, delete-orphan")


class MedicationDoseLog(Base):
    """Individual dose record (given, skipped, or missed)."""

    __tablename__ = "medication_dose_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    medication_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("medications.id", ondelete="CASCADE"), index=True, nullable=False
    )
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    logged_by_user_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    logged_by_name: Mapped[str] = mapped_column(String(120), nullable=False)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)  # given | skipped | missed
    acted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    client_mutation_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)

    medication = relationship("Medication", back_populates="dose_logs")
