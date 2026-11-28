from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.care import Reminder, ReminderPreference


class ReminderRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_for_user(self, user_id: int, status: str | None = None, limit: int = 100) -> list[Reminder]:
        stmt = select(Reminder).where(Reminder.user_id == user_id)
        if status:
            stmt = stmt.where(Reminder.status == status)
        stmt = stmt.order_by(Reminder.due_at.asc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def get_for_user(self, reminder_id: int, user_id: int) -> Reminder | None:
        return self.db.scalar(
            select(Reminder).where(Reminder.id == reminder_id, Reminder.user_id == user_id)
        )

    def get_by_idempotency_key(self, key: str) -> Reminder | None:
        return self.db.scalar(select(Reminder).where(Reminder.idempotency_key == key))

    def save(self, reminder: Reminder) -> Reminder:
        self.db.add(reminder)
        self.db.commit()
        self.db.refresh(reminder)
        return reminder

    def list_preferences(self, user_id: int) -> list[ReminderPreference]:
        return list(
            self.db.scalars(
                select(ReminderPreference).where(ReminderPreference.user_id == user_id)
            ).all()
        )

    def get_preference(
        self, user_id: int, reminder_type: str, pet_id: int | None
    ) -> ReminderPreference | None:
        stmt = select(ReminderPreference).where(
            ReminderPreference.user_id == user_id,
            ReminderPreference.reminder_type == reminder_type,
        )
        if pet_id is None:
            stmt = stmt.where(ReminderPreference.pet_id.is_(None))
        else:
            stmt = stmt.where(ReminderPreference.pet_id == pet_id)
        return self.db.scalar(stmt)

    def save_preference(self, pref: ReminderPreference) -> ReminderPreference:
        self.db.add(pref)
        self.db.commit()
        self.db.refresh(pref)
        return pref
