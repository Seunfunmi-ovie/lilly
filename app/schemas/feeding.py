from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


FoodType = Literal["dry", "wet", "raw", "mixed"]
AppetiteType = Literal["ate_well", "ate_less", "refused"]


class FeedingPlanUpdateRequest(BaseModel):
    meals_per_day: int = Field(ge=1, le=8)
    meal_times: list[str] = Field(min_length=1)
    food_type: FoodType = "dry"
    brand: str | None = None
    portion_size: str | None = None
    daily_treat_allowance: str | None = None
    notes: str | None = None


class FeedingPlanResponse(BaseModel):
    id: int
    pet_id: int
    meals_per_day: int
    meal_times: list[str]
    food_type: str
    brand: str | None
    portion_size: str | None
    daily_treat_allowance: str | None
    notes: str | None
    updated_at: datetime

    model_config = {"from_attributes": True}


class FeedingLogCreateRequest(BaseModel):
    fed_at: datetime | None = None
    amount: str | None = None
    is_treat: bool = False
    appetite: AppetiteType = "ate_well"
    water_notes: str | None = None
    notes: str | None = None
    client_mutation_id: str | None = None


class FeedingLogResponse(BaseModel):
    id: int
    pet_id: int
    logged_by_user_id: int | None
    logged_by_name: str
    fed_at: datetime
    amount: str | None
    is_treat: bool
    appetite: str
    water_notes: str | None
    notes: str | None
    client_mutation_id: str | None

    model_config = {"from_attributes": True}


class FeedingSummaryResponse(BaseModel):
    plan: FeedingPlanResponse
    logs: list[FeedingLogResponse]
    last_fed_at: datetime | None
    last_fed_by: str | None
    minutes_since_last_fed: int | None
    meals_logged_today: int
    treats_logged_today: int
    overdue_meal: bool
    appetite_alert: bool
    appetite_alert_message: str | None = None
