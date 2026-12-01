from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_pet_for_vet, get_vet_doctor
from app.models.pet import Pet
from app.models.user import User, VetDoctor
from app.schemas.health import VaccinationCreateRequest, VaccinationResponse
from app.schemas.medication import (
    MedicationCreateRequest,
    MedicationResponse,
    MedicationUpdateRequest,
)
from app.schemas.vet import VetPatientDetailResponse, VetPatientPetSummary
from app.services.health_service import HealthService
from app.services.medication_service import MedicationService
from app.services.vet_service import VetService

router = APIRouter(prefix="/vet", tags=["Vet Doctor Portal"])


@router.get("/patients", response_model=list[VetPatientPetSummary])
def list_all_patients(
    q: str | None = Query(default=None, description="Search by pet name, breed, or owner name/email"),
    species: str | None = Query(default=None),
    _vet_ctx: tuple[User, VetDoctor] = Depends(get_vet_doctor),
    db: Session = Depends(get_db),
) -> list[VetPatientPetSummary]:
    return VetService(db).list_patients(query=q, species=species)


@router.get("/patients/{pet_id}", response_model=VetPatientDetailResponse)
def get_patient_detail(
    pet: Pet = Depends(get_pet_for_vet),
    db: Session = Depends(get_db),
) -> VetPatientDetailResponse:
    return VetService(db).get_patient_detail(pet)


@router.post(
    "/patients/{pet_id}/medications",
    response_model=MedicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def vet_prescribe_medication(
    req: MedicationCreateRequest,
    pet: Pet = Depends(get_pet_for_vet),
    vet_ctx: tuple[User, VetDoctor] = Depends(get_vet_doctor),
    db: Session = Depends(get_db),
) -> MedicationResponse:
    vet_user, vet_profile = vet_ctx
    return MedicationService(db).create_medication(
        pet, req, vet_user=vet_user, vet_profile=vet_profile
    )


@router.patch(
    "/patients/{pet_id}/medications/{medication_id}",
    response_model=MedicationResponse,
)
def vet_update_medication(
    medication_id: int,
    req: MedicationUpdateRequest,
    pet: Pet = Depends(get_pet_for_vet),
    db: Session = Depends(get_db),
) -> MedicationResponse:
    return MedicationService(db).update_medication(pet, medication_id, req)


@router.post(
    "/patients/{pet_id}/vaccinations",
    response_model=VaccinationResponse,
    status_code=status.HTTP_201_CREATED,
)
def vet_record_vaccination(
    req: VaccinationCreateRequest,
    pet: Pet = Depends(get_pet_for_vet),
    vet_ctx: tuple[User, VetDoctor] = Depends(get_vet_doctor),
    db: Session = Depends(get_db),
) -> VaccinationResponse:
    vet_user, vet_profile = vet_ctx
    return HealthService(db).create_vaccination(
        pet, req, vet_user=vet_user, vet_profile=vet_profile
    )
