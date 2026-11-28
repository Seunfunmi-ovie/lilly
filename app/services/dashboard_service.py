from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.life_stage import compute_life_stage
from app.models.user import User
from app.repositories.care_repository import CareRepository
from app.repositories.health_repository import HealthRepository
from app.repositories.pet_repository import PetRepository
from app.repositories.reminder_repository import ReminderRepository
from app.schemas.dashboard import DashboardSummaryResponse, PetCareCard, TodayTaskItem
from app.services.feeding_service import FeedingService
from app.services.health_service import HealthService, compute_due_status, worst_status
from app.services.medication_service import MedicationService


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class DashboardService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.pets_repo = PetRepository(db)
        self.health_repo = HealthRepository(db)
        self.care_repo = CareRepository(db)
        self.reminder_repo = ReminderRepository(db)
        self.feeding_svc = FeedingService(db)
        self.med_svc = MedicationService(db)
        self.health_svc = HealthService(db)

    def get_summary(self, user: User, now: datetime | None = None) -> DashboardSummaryResponse:
        current = now or datetime.now(timezone.utc)
        today = current.date()
        pets = self.pets_repo.list_by_owner(user.id, include_archived=False)

        cards: list[PetCareCard] = []
        today_items: list[TodayTaskItem] = []

        for pet in pets:
            stage = compute_life_stage(
                pet.species, pet.birth_date, pet.size_category, pet.estimated_age_months, as_of=today
            )
            alerts: list[str] = []

            # Feeding status
            feed = self.feeding_svc.get_summary(pet, now=current)
            feeding_status = "overdue" if feed.overdue_meal else "up_to_date"
            if feed.appetite_alert and feed.appetite_alert_message:
                alerts.append(feed.appetite_alert_message)
            if feed.overdue_meal:
                today_items.append(
                    TodayTaskItem(
                        item_id=f"feed-{pet.id}",
                        pet_id=pet.id,
                        pet_name=pet.name,
                        species=pet.species,
                        category="feeding",
                        title=f"Feed {pet.name}",
                        subtitle=f"{feed.meals_logged_today}/{feed.plan.meals_per_day} meals logged today",
                        status="overdue",
                        due_at=current,
                        target_id=pet.id,
                    )
                )

            # Medications today
            doses = self.med_svc.get_today_schedule(pet, now=current)
            pending_or_missed = [d for d in doses if d.status in {"pending", "missed"}]
            if any(d.status == "missed" for d in pending_or_missed):
                med_status = "overdue"
            elif pending_or_missed:
                med_status = "due_soon"
            else:
                med_status = "up_to_date"

            next_dose = pending_or_missed[0] if pending_or_missed else None
            for d in pending_or_missed:
                today_items.append(
                    TodayTaskItem(
                        item_id=f"med-{d.medication_id}-{d.time_label}",
                        pet_id=pet.id,
                        pet_name=pet.name,
                        species=pet.species,
                        category="medication",
                        title=f"{d.medication_name} ({d.dose_text})",
                        subtitle=f"Scheduled at {d.time_label} · {d.route}",
                        status="overdue" if d.status == "missed" else "due_soon",
                        due_at=d.scheduled_for,
                        target_id=d.medication_id,
                    )
                )

            # Next appointment
            appts = [
                a for a in self.health_repo.list_appointments(pet.id) if a.status == "scheduled"
            ]
            appts.sort(key=lambda a: _as_utc(a.scheduled_at))
            next_appt = appts[0] if appts else None
            appt_status = "up_to_date"
            if next_appt:
                appt_dt = _as_utc(next_appt.scheduled_at)
                appt_status = compute_due_status(appt_dt.date(), due_soon_days=3, as_of=today)
                if appt_dt.date() <= today:
                    today_items.append(
                        TodayTaskItem(
                            item_id=f"appt-{next_appt.id}",
                            pet_id=pet.id,
                            pet_name=pet.name,
                            species=pet.species,
                            category="appointment",
                            title=f"Vet visit: {next_appt.reason}",
                            subtitle=next_appt.clinic or "Vet clinic",
                            status=appt_status,
                            due_at=appt_dt,
                            target_id=next_appt.id,
                        )
                    )

            # Vaccinations & Preventives
            vax_summary = self.health_svc.list_vaccinations_summary(pet, as_of=today)
            if vax_summary.incomplete_young_series:
                alerts.append("Incomplete puppy/kitten core vaccine series.")

            prevs = self.health_svc.list_preventives(pet, as_of=today)
            parasite_status = worst_status([p.status for p in prevs]) if prevs else "up_to_date"

            # Weight trend check
            weight_trend = self.health_svc.get_weight_trend(pet)
            if weight_trend.sudden_change_alert and weight_trend.alert_message:
                alerts.append(weight_trend.alert_message)

            # Care tasks due today or overdue
            for task in self.care_repo.list_tasks(pet.id):
                due_at = _as_utc(task.next_due_at)
                task_status = compute_due_status(due_at.date(), due_soon_days=0, as_of=today)
                if task_status in {"overdue", "due_soon"}:
                    today_items.append(
                        TodayTaskItem(
                            item_id=f"care-{task.id}",
                            pet_id=pet.id,
                            pet_name=pet.name,
                            species=pet.species,
                            category="care_task",
                            title=task.title,
                            subtitle=task.notes,
                            status=task_status,
                            due_at=due_at,
                            target_id=task.id,
                        )
                    )

            overall = worst_status(
                [
                    feeding_status,
                    med_status,
                    appt_status,
                    vax_summary.overall_status,
                    parasite_status,
                ]
            )

            cards.append(
                PetCareCard(
                    pet_id=pet.id,
                    name=pet.name,
                    species=pet.species,
                    breed=pet.breed,
                    life_stage=stage.stage,
                    life_stage_label=stage.label,
                    overall_status=overall,
                    last_fed_at=feed.last_fed_at,
                    last_fed_by=feed.last_fed_by,
                    feeding_status=feeding_status,
                    next_medication_dose=f"{next_dose.medication_name} ({next_dose.dose_text})" if next_dose else None,
                    next_medication_at=next_dose.scheduled_for if next_dose else None,
                    medication_status=med_status,
                    next_appointment_reason=next_appt.reason if next_appt else None,
                    next_appointment_at=_as_utc(next_appt.scheduled_at) if next_appt else None,
                    vaccination_status=vax_summary.overall_status,
                    parasite_status=parasite_status,
                    alerts=alerts,
                )
            )

        urgency_order = {"overdue": 0, "due_soon": 1, "up_to_date": 2}
        today_items.sort(key=lambda item: (urgency_order.get(item.status, 9), item.pet_name))

        reminders = self.reminder_repo.list_for_user(user.id)
        unread_count = sum(1 for r in reminders if r.status in {"pending", "sent"})

        return DashboardSummaryResponse(
            pets=cards,
            today_items=today_items,
            unread_reminders_count=unread_count,
        )
