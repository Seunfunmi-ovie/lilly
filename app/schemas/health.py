from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field


AppointmentStatusType = Literal["scheduled", "completed", "cancelled"]
PreventiveType = Literal["heartworm", "flea_tick", "dewormer", "heartworm_test", "intestinal_exam"]


class AppointmentCreateRequest(BaseModel):
    scheduled_at: datetime
    clinic: str | None = None
    vet_name: str | None = None
    reason: str = Field(min_length=1, max_length=200)
    appointment_type: str = "wellness"
    notes: str | None = None


class AppointmentUpdateRequest(BaseModel):
    scheduled_at: datetime | None = None
    clinic: str | None = None
    vet_name: str | None = None
    reason: str | None = None
    appointment_type: str | None = None
    status: AppointmentStatusType | None = None
    notes: str | None = None
    findings: str | None = None
    weight_kg: float | None = Field(default=None, gt=0)
    treatments: str | None = None
    cost: float | None = Field(default=None, ge=0)
    follow_up_date: date | None = None


class AppointmentResponse(BaseModel):
    id: int
    pet_id: int
    scheduled_at: datetime
    clinic: str | None
    vet_name: str | None
    reason: str
    appointment_type: str
    status: str
    notes: str | None
    findings: str | None
    weight_kg: float | None
    treatments: str | None
    cost: float | None
    follow_up_date: date | None
    suggested_next_wellness_date: date | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class VaccinationCreateRequest(BaseModel):
    catalog_code: str | None = None
    vaccine_name: str = Field(min_length=1, max_length=160)
    date_given: date
    batch_number: str | None = None
    vet_name: str | None = None
    clinic: str | None = None
    next_due_date: date | None = None
    notes: str | None = None


class VaccinationResponse(BaseModel):
    id: int
    pet_id: int
    administered_by_vet_id: int | None = None
    catalog_code: str | None
    vaccine_name: str
    date_given: date
    batch_number: str | None
    vet_name: str | None
    clinic: str | None
    next_due_date: date | None
    status: str  # up_to_date | due_soon | overdue
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class VaccinationSummaryResponse(BaseModel):
    overall_status: str  # up_to_date | due_soon | overdue
    incomplete_young_series: bool
    missing_core_vaccines: list[str]
    records: list[VaccinationResponse]
    certificate_summary: dict


class PreventiveCreateRequest(BaseModel):
    treatment_type: PreventiveType
    product_name: str = Field(min_length=1, max_length=160)
    date_given: date
    interval_days: int | None = Field(default=None, ge=1, le=730)
    next_due_date: date | None = None
    notes: str | None = None


class PreventiveResponse(BaseModel):
    id: int
    pet_id: int
    treatment_type: str
    product_name: str
    date_given: date
    interval_days: int
    next_due_date: date
    status: str  # up_to_date | due_soon | overdue
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class WeightCreateRequest(BaseModel):
    recorded_date: date
    weight_kg: float = Field(gt=0, le=200)
    body_condition_score: int | None = Field(default=None, ge=1, le=9)
    notes: str | None = None


class WeightEntryResponse(BaseModel):
    id: int
    pet_id: int
    recorded_date: date
    weight_kg: float
    body_condition_score: int | None
    notes: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class WeightTrendResponse(BaseModel):
    entries: list[WeightEntryResponse]
    latest_weight_kg: float | None
    change_percent: float | None
    sudden_change_alert: bool
    alert_message: str | None = None
