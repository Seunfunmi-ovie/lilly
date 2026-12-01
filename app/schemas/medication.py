from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field


RouteType = Literal["oral", "topical", "injection", "drops", "other"]
DoseStatusType = Literal["given", "skipped", "missed"]


class MedicationCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    dose_text: str = Field(min_length=1, max_length=120)
    route: RouteType = "oral"
    frequency_per_day: int = Field(default=1, ge=1, le=8)
    schedule_times: list[str] = Field(default_factory=lambda: ["09:00"], min_length=1)
    duration_days: int | None = Field(default=None, ge=1, le=3650)
    start_date: date
    end_date: date | None = None
    is_ongoing: bool = False
    prescribing_vet: str | None = None
    instructions: str | None = None
    allergy_interaction_notes: str | None = None


class MedicationUpdateRequest(BaseModel):
    name: str | None = None
    dose_text: str | None = None
    route: RouteType | None = None
    frequency_per_day: int | None = Field(default=None, ge=1, le=8)
    schedule_times: list[str] | None = None
    duration_days: int | None = Field(default=None, ge=1, le=3650)
    start_date: date | None = None
    end_date: date | None = None
    is_ongoing: bool | None = None
    prescribing_vet: str | None = None
    instructions: str | None = None
    allergy_interaction_notes: str | None = None
    is_active: bool | None = None


class MedicationResponse(BaseModel):
    id: int
    pet_id: int
    prescribed_by_vet_id: int | None = None
    name: str
    dose_text: str
    route: str
    frequency_per_day: int
    schedule_times: list[str]
    duration_days: int | None = None
    start_date: date
    end_date: date | None
    is_ongoing: bool
    prescribing_vet: str | None
    instructions: str | None
    allergy_interaction_notes: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class DoseLogCreateRequest(BaseModel):
    scheduled_for: datetime | None = None
    status: DoseStatusType = "given"
    acted_at: datetime | None = None
    notes: str | None = None
    client_mutation_id: str | None = None


class DoseLogResponse(BaseModel):
    id: int
    medication_id: int
    pet_id: int
    logged_by_user_id: int | None
    logged_by_name: str
    scheduled_for: datetime
    status: str
    acted_at: datetime
    notes: str | None
    client_mutation_id: str | None

    model_config = {"from_attributes": True}


class ScheduledDoseToday(BaseModel):
    medication_id: int
    medication_name: str
    dose_text: str
    route: str
    scheduled_for: datetime
    time_label: str
    status: str  # pending | given | skipped | missed
    instructions: str | None = None
    logged_by_name: str | None = None
    acted_at: datetime | None = None
