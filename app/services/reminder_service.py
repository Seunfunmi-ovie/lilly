from datetime import datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.email_service import email_service
from app.models.care import Reminder, ReminderPreference
from app.models.user import User
from app.repositories.care_repository import CareRepository
from app.repositories.health_repository import HealthRepository
from app.repositories.pet_repository import PetRepository
from app.repositories.reminder_repository import ReminderRepository
from app.repositories.user_repository import UserRepository
from app.schemas.reminder import (
    ReminderActionRequest,
    ReminderPreferenceResponse,
    ReminderPreferenceUpdateRequest,
    ReminderResponse,
)
from app.services.feeding_service import FeedingService
from app.services.medication_service import MedicationService


def _is_in_quiet_hours(user: User, now_utc: datetime) -> bool:
    if not user.quiet_hours_start or not user.quiet_hours_end:
        return False
    try:
        tz = ZoneInfo(user.time_zone or "UTC")
    except ZoneInfoNotFoundError:
        tz = timezone.utc
    local_time = now_utc.astimezone(tz).time()
    try:
        sh, sm = map(int, user.quiet_hours_start.split(":"))
        eh, em = map(int, user.quiet_hours_end.split(":"))
        start = time(sh, sm)
        end = time(eh, em)
    except ValueError:
        return False
    if start <= end:
        return start <= local_time <= end
    return local_time >= start or local_time <= end


class ReminderService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ReminderRepository(db)
        self.users = UserRepository(db)
        self.pets = PetRepository(db)
        self.health = HealthRepository(db)
        self.care = CareRepository(db)

    def list_reminders(self, user: User, status_filter: str | None = None) -> list[ReminderResponse]:
        items = self.repo.list_for_user(user.id, status=status_filter)
        return [ReminderResponse.model_validate(r) for r in items]

    def act_on_reminder(self, user: User, reminder_id: int, req: ReminderActionRequest) -> ReminderResponse:
        rem = self.repo.get_for_user(reminder_id, user.id)
        if rem is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found")

        now = datetime.now(timezone.utc)
        if req.action == "done":
            rem.status = "done"
        elif req.action == "dismiss":
            rem.status = "dismissed"
        elif req.action == "snooze":
            rem.status = "snoozed"
            rem.snoozed_until = now + timedelta(minutes=req.snooze_minutes)
        elif req.action == "remind_tomorrow":
            rem.status = "snoozed"
            rem.snoozed_until = now + timedelta(days=1)

        rem = self.repo.save(rem)
        return ReminderResponse.model_validate(rem)

    def list_preferences(self, user: User) -> list[ReminderPreferenceResponse]:
        return [ReminderPreferenceResponse.model_validate(p) for p in self.repo.list_preferences(user.id)]

    def set_preference(self, user: User, req: ReminderPreferenceUpdateRequest) -> ReminderPreferenceResponse:
        pref = self.repo.get_preference(user.id, req.reminder_type, req.pet_id)
        if pref is None:
            pref = ReminderPreference(
                user_id=user.id,
                pet_id=req.pet_id,
                reminder_type=req.reminder_type,
                is_muted=req.is_muted,
            )
        else:
            pref.is_muted = req.is_muted
        pref = self.repo.save_preference(pref)
        return ReminderPreferenceResponse.model_validate(pref)

    def _is_muted(self, user_id: int, pet_id: int, reminder_type: str) -> bool:
        pet_pref = self.repo.get_preference(user_id, reminder_type, pet_id)
        if pet_pref is not None:
            return pet_pref.is_muted
        global_pref = self.repo.get_preference(user_id, reminder_type, None)
        return bool(global_pref and global_pref.is_muted)

    def _dispatch_once(
        self,
        user: User,
        pet_id: int,
        reminder_type: str,
        target_id: int,
        title: str,
        message: str,
        due_at: datetime,
        idempotency_key: str,
        now: datetime,
    ) -> Reminder | None:
        if self._is_muted(user.id, pet_id, reminder_type):
            return None

        existing = self.repo.get_by_idempotency_key(idempotency_key)
        if existing is not None:
            return None

        email_allowed = bool(user.notification_preferences.get("email_enabled", True))
        in_quiet = _is_in_quiet_hours(user, now)
        channel = "email" if (email_allowed and not in_quiet) else "in_app"

        rem = Reminder(
            user_id=user.id,
            pet_id=pet_id,
            reminder_type=reminder_type,
            target_id=target_id,
            title=title,
            message=message,
            channel=channel,
            due_at=due_at,
            status="sent",
            sent_at=now,
            idempotency_key=idempotency_key,
        )
        rem = self.repo.save(rem)

        if channel == "email":
            email_service.send_email(
                to_email=user.email,
                subject=f"[Lilly Pet Tracker] {title}",
                body=f"{message}\n\nDue: {due_at.isoformat()}\n",
            )
        return rem

    def evaluate_due_reminders_for_user(self, user: User, now: datetime | None = None) -> int:
        """Evaluate all due care items for a user and dispatch each at most once."""
        current = now or datetime.now(timezone.utc)
        today = current.date()
        created_count = 0

        pets = self.pets.list_by_owner(user.id, include_archived=False)
        feeding_svc = FeedingService(self.db)
        med_svc = MedicationService(self.db)

        for pet in pets:
            # 1. Feeding overdue check
            feed_summary = feeding_svc.get_summary(pet, now=current)
            if feed_summary.overdue_meal:
                key = f"feeding:{user.id}:{pet.id}:{today.isoformat()}:{feed_summary.meals_logged_today}"
                if self._dispatch_once(
                    user,
                    pet.id,
                    "feeding",
                    pet.id,
                    f"Feeding due for {pet.name}",
                    f"A scheduled meal for {pet.name} has not been logged yet today.",
                    current,
                    key,
                    current,
                ):
                    created_count += 1

            # 2. Missed medication doses today
            for dose in med_svc.get_today_schedule(pet, now=current):
                if dose.status == "missed":
                    key = f"med:{user.id}:{dose.medication_id}:{dose.scheduled_for.isoformat()}"
                    if self._dispatch_once(
                        user,
                        pet.id,
                        "medication",
                        dose.medication_id,
                        f"Medication due for {pet.name}: {dose.medication_name}",
                        f"{dose.dose_text} ({dose.route}) scheduled for {dose.time_label}.",
                        dose.scheduled_for,
                        key,
                        current,
                    ):
                        created_count += 1

            # 3. Appointments (1 week before, 1 day before, morning of visit)
            for appt in self.health.list_appointments(pet.id):
                if appt.status != "scheduled":
                    continue
                sched = appt.scheduled_at
                if sched.tzinfo is None:
                    sched = sched.replace(tzinfo=timezone.utc)
                days_until = (sched.date() - today).days
                window_tag = None
                if days_until == 7:
                    window_tag = "7d"
                elif days_until == 1:
                    window_tag = "1d"
                elif days_until == 0 and sched >= current:
                    window_tag = "0d"
                if window_tag:
                    key = f"appt:{user.id}:{appt.id}:{window_tag}"
                    if self._dispatch_once(
                        user,
                        pet.id,
                        "appointment",
                        appt.id,
                        f"Upcoming vet visit for {pet.name}",
                        f"{appt.reason} at {appt.clinic or 'vet clinic'} on {sched.strftime('%Y-%m-%d %H:%M')}.",
                        sched,
                        key,
                        current,
                    ):
                        created_count += 1

            # 4. Vaccinations due within 14 days or overdue
            for vax in self.health.list_vaccinations(pet.id):
                if vax.next_due_date and (vax.next_due_date - today).days <= 14:
                    key = f"vax:{user.id}:{vax.id}:{vax.next_due_date.isoformat()}"
                    due_dt = datetime.combine(vax.next_due_date, time(9, 0), tzinfo=timezone.utc)
                    if self._dispatch_once(
                        user,
                        pet.id,
                        "vaccination",
                        vax.id,
                        f"Vaccination due for {pet.name}: {vax.vaccine_name}",
                        f"Booster due on {vax.next_due_date.isoformat()}.",
                        due_dt,
                        key,
                        current,
                    ):
                        created_count += 1

            # 5. Preventives due within 3 days or overdue
            for prev in self.health.list_preventives(pet.id):
                if (prev.next_due_date - today).days <= 3:
                    key = f"prev:{user.id}:{prev.id}:{prev.next_due_date.isoformat()}"
                    due_dt = datetime.combine(prev.next_due_date, time(9, 0), tzinfo=timezone.utc)
                    if self._dispatch_once(
                        user,
                        pet.id,
                        "preventive",
                        prev.id,
                        f"Parasite prevention due for {pet.name}",
                        f"{prev.product_name} ({prev.treatment_type}) is due on {prev.next_due_date.isoformat()}.",
                        due_dt,
                        key,
                        current,
                    ):
                        created_count += 1

            # 6. Recurring care tasks due
            for task in self.care.list_tasks(pet.id):
                due_at = task.next_due_at
                if due_at.tzinfo is None:
                    due_at = due_at.replace(tzinfo=timezone.utc)
                if due_at <= current:
                    key = f"care:{user.id}:{task.id}:{due_at.date().isoformat()}"
                    if self._dispatch_once(
                        user,
                        pet.id,
                        "care_task",
                        task.id,
                        f"Care task due for {pet.name}: {task.title}",
                        task.notes or "Scheduled recurring care item.",
                        due_at,
                        key,
                        current,
                    ):
                        created_count += 1

        return created_count

    def evaluate_all_users(self) -> int:
        total = 0
        for user in self.users.list_all():
            if user.role == "owner":
                total += self.evaluate_due_reminders_for_user(user)
        return total
