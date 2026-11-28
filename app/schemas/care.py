from datetime import datetime
from pydantic import BaseModel, Field


class CareTaskCreateRequest(BaseModel):
    task_type: str = Field(min_length=1, max_length=48)
    title: str = Field(min_length=1, max_length=160)
    recurrence_days: int = Field(default=7, ge=1, le=365)
    notes: str | None = None


class CareTaskCompleteRequest(BaseModel):
    completed_at: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=1, le=600)
    habit_status: str | None = None
    notes: str | None = None


class CareTaskLogResponse(BaseModel):
    id: int
    care_task_id: int
    pet_id: int
    logged_by_name: str
    completed_at: datetime
    duration_minutes: int | None
    habit_status: str | None
    notes: str | None

    model_config = {"from_attributes": True}


class CareTaskResponse(BaseModel):
    id: int
    pet_id: int
    task_type: str
    title: str
    recurrence_days: int
    last_done_at: datetime | None
    next_due_at: datetime
    status: str  # up_to_date | due_soon | overdue
    notes: str | None
    is_active: bool
    recent_logs: list[CareTaskLogResponse] = []

    model_config = {"from_attributes": True}
