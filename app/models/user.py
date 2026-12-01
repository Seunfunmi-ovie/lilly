from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    #Account user (pet owner or vet doctor) with notification and regional preferences.

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(24), default="owner", index=True, nullable=False)  # owner | vet_doctor
    time_zone: Mapped[str] = mapped_column(String(64), default="UTC", nullable=False)
    region: Mapped[str] = mapped_column(String(32), default="US", nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quiet_hours_start: Mapped[str | None] = mapped_column(String(5), nullable=True)  # HH:MM
    quiet_hours_end: Mapped[str | None] = mapped_column(String(5), nullable=True)  # HH:MM
    notification_preferences: Mapped[dict] = mapped_column(
        JSON,
        default=lambda: {"email_enabled": True, "in_app_enabled": True},
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    pets = relationship("Pet", back_populates="owner", cascade="all, delete-orphan")
    reminder_preferences = relationship(
        "ReminderPreference", back_populates="user", cascade="all, delete-orphan"
    )
    vet_profile = relationship(
        "VetDoctor", back_populates="user", uselist=False, cascade="all, delete-orphan"
    )


class VetDoctor(Base):
    #Licensed veterinarian profile with authorized access to input pet medications and vaccinations.

    __tablename__ = "vet_doctors"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    license_number: Mapped[str] = mapped_column(String(80), nullable=False)
    clinic_name: Mapped[str | None] = mapped_column(String(160), nullable=True)
    specialization: Mapped[str | None] = mapped_column(String(120), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_active_license: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user = relationship("User", back_populates="vet_profile")
