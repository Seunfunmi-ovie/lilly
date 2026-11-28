from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.core.life_stage import compute_life_stage
from app.models.feeding import FeedingLog, FeedingPlan
from app.models.pet import Pet
from app.models.user import User
from app.repositories.feeding_repository import FeedingRepository
from app.schemas.feeding import (
    FeedingLogCreateRequest,
    FeedingLogResponse,
    FeedingPlanResponse,
    FeedingPlanUpdateRequest,
    FeedingSummaryResponse,
)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class FeedingService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = FeedingRepository(db)

    def _ensure_plan(self, pet: Pet) -> FeedingPlan:
        plan = self.repo.get_plan(pet.id)
        if plan is not None:
            return plan
        stage = compute_life_stage(pet.species, pet.birth_date, pet.size_category, pet.estimated_age_months)
        plan = FeedingPlan(
            pet_id=pet.id,
            meals_per_day=stage.default_meals_per_day,
            meal_times=["08:00", "18:00"][: stage.default_meals_per_day] or ["08:00"],
            food_type="dry",
        )
        return self.repo.save_plan(plan)

    def get_summary(self, pet: Pet, now: datetime | None = None) -> FeedingSummaryResponse:
        current = now or datetime.now(timezone.utc)
        plan = self._ensure_plan(pet)
        logs = self.repo.list_logs(pet.id, limit=50)

        meal_logs = [log for log in logs if not log.is_treat]
        last_meal = meal_logs[0] if meal_logs else None
        last_fed_at = _as_utc(last_meal.fed_at) if last_meal else None
        minutes_since = (
            max(0, int((current - last_fed_at).total_seconds() // 60))
            if last_fed_at
            else None
        )

        today_date = current.date()
        meals_today = sum(1 for log in meal_logs if _as_utc(log.fed_at).date() == today_date)
        treats_today = sum(1 for log in logs if log.is_treat and _as_utc(log.fed_at).date() == today_date)

        # Check if scheduled meal times earlier today have passed without enough logs
        passed_slots = 0
        for hhmm in plan.meal_times:
            try:
                hour, minute = map(int, hhmm.split(":"))
                slot_dt = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
                if slot_dt <= current:
                    passed_slots += 1
            except ValueError:
                continue
        overdue_meal = passed_slots > meals_today

        # Flag appetite drop if 2+ consecutive recent meals had reduced/refused appetite
        appetite_alert = False
        appetite_msg = None
        if len(meal_logs) >= 2 and all(
            m.appetite in {"ate_less", "refused"} for m in meal_logs[:2]
        ):
            appetite_alert = True
            appetite_msg = (
                f"{pet.name} has had reduced or refused appetite for the last 2+ meals. "
                "Monitor closely and contact your vet if this continues."
            )

        return FeedingSummaryResponse(
            plan=FeedingPlanResponse.model_validate(plan),
            logs=[FeedingLogResponse.model_validate(l) for l in logs],
            last_fed_at=last_fed_at,
            last_fed_by=last_meal.logged_by_name if last_meal else None,
            minutes_since_last_fed=minutes_since,
            meals_logged_today=meals_today,
            treats_logged_today=treats_today,
            overdue_meal=overdue_meal,
            appetite_alert=appetite_alert,
            appetite_alert_message=appetite_msg,
        )

    def update_plan(self, pet: Pet, req: FeedingPlanUpdateRequest) -> FeedingPlanResponse:
        plan = self._ensure_plan(pet)
        plan.meals_per_day = req.meals_per_day
        plan.meal_times = sorted(req.meal_times)
        plan.food_type = req.food_type
        plan.brand = req.brand
        plan.portion_size = req.portion_size
        plan.daily_treat_allowance = req.daily_treat_allowance
        plan.notes = req.notes
        plan = self.repo.save_plan(plan)
        return FeedingPlanResponse.model_validate(plan)

    def log_feeding(self, pet: Pet, user: User, req: FeedingLogCreateRequest) -> FeedingLogResponse:
        if req.client_mutation_id:
            existing = self.repo.get_by_client_mutation_id(req.client_mutation_id)
            if existing and existing.pet_id == pet.id:
                return FeedingLogResponse.model_validate(existing)

        log = FeedingLog(
            pet_id=pet.id,
            logged_by_user_id=user.id,
            logged_by_name=user.name,
            fed_at=_as_utc(req.fed_at) if req.fed_at else datetime.now(timezone.utc),
            amount=req.amount,
            is_treat=req.is_treat,
            appetite=req.appetite,
            water_notes=req.water_notes,
            notes=req.notes,
            client_mutation_id=req.client_mutation_id,
        )
        log = self.repo.create_log(log)
        return FeedingLogResponse.model_validate(log)
