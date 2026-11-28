from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class FeedingPlan(Base):
    """Per-pet configurable feeding plan seeded from species/life stage defaults."""

    __tablename__ = "feeding_plans"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    meals_per_day: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    meal_times: Mapped[list[str]] = mapped_column(JSON, default=lambda: ["08:00", "18:00"], nullable=False)
    food_type: Mapped[str] = mapped_column(String(24), default="dry", nullable=False)  # dry|wet|raw|mixed
    brand: Mapped[str | None] = mapped_column(String(120), nullable=True)
    portion_size: Mapped[str | None] = mapped_column(String(80), nullable=True)
    daily_treat_allowance: Mapped[str | None] = mapped_column(String(80), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    pet = relationship("Pet", back_populates="feeding_plan")


class FeedingLog(Base):
    """Timestamped feeding / treat / appetite entry."""

    __tablename__ = "feeding_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    pet_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pets.id", ondelete="CASCADE"), index=True, nullable=False
    )
    logged_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    logged_by_name: Mapped[str] = mapped_column(String(120), nullable=False)
    fed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True, nullable=False)
    amount: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_treat: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    appetite: Mapped[str] = mapped_column(String(24), default="ate_well", nullable=False)  # ate_well|ate_less|refused
    water_notes: Mapped[str | None] = mapped_column(String(200), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    client_mutation_id: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)

    pet = relationship("Pet", back_populates="feeding_logs")
