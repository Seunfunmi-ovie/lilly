from datetime import date, datetime, timezone
from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class BreedReference(Base):
    """Species-specific breed reference table."""

    __tablename__ = "breed_references"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    species: Mapped[str] = mapped_column(String(16), index=True, nullable=False)  # dog | cat
    breed_name: Mapped[str] = mapped_column(String(120), nullable=False)
    size_category: Mapped[str] = mapped_column(String(16), nullable=False)  # toy|small|medium|large|giant|standard
    typical_min_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    typical_max_weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)


class VaccineCatalog(Base):
    """Species-specific vaccine guidelines catalogue."""

    __tablename__ = "vaccine_catalog"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    species: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_core: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    series_start_weeks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    series_end_weeks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    booster_interval_months: Mapped[int] = mapped_column(Integer, default=12, nullable=False)
    region_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str | None] = mapped_column(String(200), nullable=True)


class Pet(Base):
    """Core pet profile owned by a user."""

    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    owner_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    species: Mapped[str] = mapped_column(String(16), index=True, nullable=False)  # dog | cat
    breed: Mapped[str | None] = mapped_column(String(120), nullable=True)
    size_category: Mapped[str | None] = mapped_column(String(16), nullable=True)
    sex: Mapped[str | None] = mapped_column(String(24), nullable=True)  # male | female | unknown
    neutered_spayed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    estimated_age_months: Mapped[int | None] = mapped_column(Integer, nullable=True)
    indoor_outdoor: Mapped[str | None] = mapped_column(String(24), nullable=True)  # indoor | outdoor | both (cats)
    photo_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    microchip_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    colour: Mapped[str | None] = mapped_column(String(64), nullable=True)
    allergies: Mapped[str | None] = mapped_column(Text, nullable=True)
    chronic_conditions: Mapped[str | None] = mapped_column(Text, nullable=True)
    regular_vet_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    regular_vet_clinic: Mapped[str | None] = mapped_column(String(160), nullable=True)
    regular_vet_phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    emergency_contact: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_known_stage: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_archived: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    owner = relationship("User", back_populates="pets")
    feeding_plan = relationship("FeedingPlan", back_populates="pet", uselist=False, cascade="all, delete-orphan")
    feeding_logs = relationship("FeedingLog", back_populates="pet", cascade="all, delete-orphan")
    medications = relationship("Medication", back_populates="pet", cascade="all, delete-orphan")
    appointments = relationship("Appointment", back_populates="pet", cascade="all, delete-orphan")
    vaccinations = relationship("VaccinationRecord", back_populates="pet", cascade="all, delete-orphan")
    preventives = relationship("PreventiveTreatment", back_populates="pet", cascade="all, delete-orphan")
    weights = relationship("WeightEntry", back_populates="pet", cascade="all, delete-orphan")
    care_tasks = relationship("CareTask", back_populates="pet", cascade="all, delete-orphan")
