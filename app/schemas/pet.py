from datetime import date, datetime
from typing import Literal
from pydantic import BaseModel, Field


SpeciesType = Literal["dog", "cat"]
SizeCategoryType = Literal["toy", "small", "medium", "large", "giant", "standard"]
SexType = Literal["male", "female", "unknown"]
IndoorOutdoorType = Literal["indoor", "outdoor", "both"]


class LifeStageInfo(BaseModel):
    stage: str
    label: str
    age_months: float
    is_senior: bool
    default_meals_per_day: int
    recommended_wellness_months: int
    daily_exercise_target_minutes: int | None = None
    guidance_note: str
    stage_changed: bool = False
    stage_change_prompt: str | None = None


class PetCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    species: SpeciesType
    breed: str | None = None
    size_category: SizeCategoryType | None = None
    sex: SexType | None = "unknown"
    neutered_spayed: bool = False
    birth_date: date | None = None
    estimated_age_months: int | None = Field(default=None, ge=0, le=400)
    indoor_outdoor: IndoorOutdoorType | None = None
    photo_url: str | None = None
    microchip_number: str | None = None
    colour: str | None = None
    allergies: str | None = None
    chronic_conditions: str | None = None
    regular_vet_name: str | None = None
    regular_vet_clinic: str | None = None
    regular_vet_phone: str | None = None
    emergency_contact: str | None = None
    notes: str | None = None


class PetUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    breed: str | None = None
    size_category: SizeCategoryType | None = None
    sex: SexType | None = None
    neutered_spayed: bool | None = None
    birth_date: date | None = None
    estimated_age_months: int | None = Field(default=None, ge=0, le=400)
    indoor_outdoor: IndoorOutdoorType | None = None
    photo_url: str | None = None
    microchip_number: str | None = None
    colour: str | None = None
    allergies: str | None = None
    chronic_conditions: str | None = None
    regular_vet_name: str | None = None
    regular_vet_clinic: str | None = None
    regular_vet_phone: str | None = None
    emergency_contact: str | None = None
    notes: str | None = None
    is_archived: bool | None = None


class PetResponse(BaseModel):
    id: int
    owner_id: int
    name: str
    species: str
    breed: str | None
    size_category: str | None
    sex: str | None
    neutered_spayed: bool
    birth_date: date | None
    estimated_age_months: int | None
    indoor_outdoor: str | None
    photo_url: str | None
    microchip_number: str | None
    colour: str | None
    allergies: str | None
    chronic_conditions: str | None
    regular_vet_name: str | None
    regular_vet_clinic: str | None
    regular_vet_phone: str | None
    emergency_contact: str | None
    notes: str | None
    is_archived: bool
    life_stage: LifeStageInfo
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class BreedReferenceResponse(BaseModel):
    id: int
    species: str
    breed_name: str
    size_category: str
    typical_min_weight_kg: float | None
    typical_max_weight_kg: float | None

    model_config = {"from_attributes": True}


class VaccineCatalogResponse(BaseModel):
    id: int
    species: str
    code: str
    name: str
    is_core: bool
    series_start_weeks: int | None
    series_end_weeks: int | None
    booster_interval_months: int
    region_notes: str | None
    source: str | None

    model_config = {"from_attributes": True}
