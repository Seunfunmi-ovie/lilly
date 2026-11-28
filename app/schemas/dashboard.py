from datetime import datetime
from pydantic import BaseModel


class TodayTaskItem(BaseModel):
    item_id: str
    pet_id: int
    pet_name: str
    species: str
    category: str  # feeding | medication | appointment | vaccination | preventive | care_task
    title: str
    subtitle: str | None = None
    status: str  # up_to_date | due_soon | overdue
    due_at: datetime | None = None
    target_id: int | None = None


class PetCareCard(BaseModel):
    pet_id: int
    name: str
    species: str
    breed: str | None
    life_stage: str
    life_stage_label: str
    overall_status: str  # up_to_date | due_soon | overdue
    last_fed_at: datetime | None
    last_fed_by: str | None
    feeding_status: str
    next_medication_dose: str | None
    next_medication_at: datetime | None
    medication_status: str
    next_appointment_reason: str | None
    next_appointment_at: datetime | None
    vaccination_status: str
    parasite_status: str
    alerts: list[str] = []


class DashboardSummaryResponse(BaseModel):
    pets: list[PetCareCard]
    today_items: list[TodayTaskItem]
    unread_reminders_count: int
