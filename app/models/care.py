from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CareTask(Base):
    """Recurring grooming, dental, exercise, or litter box care task."""

    __tablename__ = "care_tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    task_type: Mapped[str] = mapped_column(String(48), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    recurrence_days: Mapped[int] = mapped_column(Integer, default=7, nullable=False)
    last_done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    pet = relationship("Pet", back_populates="care_tasks")
    logs = relationship("CareTaskLog", back_populates="care_task", cascade="all, delete-orphan")


class CareTaskLog(Base):
    """Log of a completed care task (including walk duration or litter/hydration notes)."""

    __tablename__ = "care_task_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    care_task_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("care_tasks.id", ondelete="CASCADE"), index=True, nullable=False
    )
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    logged_by_name: Mapped[str] = mapped_column(String(120), nullable=False)
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    habit_status: Mapped[str | None] = mapped_column(String(64), nullable=True)  # normal|changed|urgent
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    care_task = relationship("CareTask", back_populates="logs")


class Reminder(Base):
    """Scheduled or dispatched reminder with idempotency key for at-most-once delivery."""

    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    pet_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=True
    )
    reminder_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # feeding|medication|appointment|vaccination|preventive|care_task
    target_id: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    channel: Mapped[str] = mapped_column(String(16), default="in_app", nullable=False)  # in_app|email
    due_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), default="pending", nullable=False
    )  # pending|sent|done|snoozed|dismissed
    snoozed_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(180), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ReminderPreference(Base):
    """Per-pet and per-reminder-type mute preferences."""

    __tablename__ = "reminder_preferences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    pet_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=True
    )
    reminder_type: Mapped[str] = mapped_column(String(32), nullable=False)
    is_muted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    user = relationship("User", back_populates="reminder_preferences")
