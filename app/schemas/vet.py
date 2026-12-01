from pydantic import BaseModel

from app.schemas.health import AppointmentResponse, VaccinationSummaryResponse, WeightTrendResponse
from app.schemas.medication import MedicationResponse
from app.schemas.pet import PetResponse


class VetPatientPetSummary(BaseModel):
    pet_id: int
    name: str
    species: str
    breed: str | None
    size_category: str | None
    life_stage_label: str
    owner_id: int
    owner_name: str
    owner_email: str
    active_medications_count: int
    vaccination_status: str


class VetPatientDetailResponse(BaseModel):
    pet: PetResponse
    owner_id: int
    owner_name: str
    owner_email: str
    medications: list[MedicationResponse]
    vaccinations: VaccinationSummaryResponse
    appointments: list[AppointmentResponse]
    weights: WeightTrendResponse
