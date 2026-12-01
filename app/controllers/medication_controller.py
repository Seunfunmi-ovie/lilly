from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import (
    get_current_user,
    get_owned_pet,
    get_pet_for_vet,
    get_vet_doctor,
)
from app.models.pet import Pet
from app.models.user import User, VetDoctor
from app.schemas.medication import (
    DoseLogCreateRequest,
    DoseLogResponse,
    MedicationCreateRequest,
    MedicationResponse,
    MedicationUpdateRequest,
    ScheduledDoseToday,
)
from app.services.medication_service import MedicationService

router = APIRouter(prefix="/pets/{pet_id}/medications", tags=["Medications"])


@router.get("", response_model=list[MedicationResponse])
def list_medications(
    active_only: bool = Query(default=False),
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> list[MedicationResponse]:
    return MedicationService(db).list_medications(pet, active_only=active_only)


@router.post("", response_model=MedicationResponse, status_code=status.HTTP_201_CREATED)
def create_medication(
    req: MedicationCreateRequest,
    pet: Pet = Depends(get_pet_for_vet),
    vet_ctx: tuple[User, VetDoctor] = Depends(get_vet_doctor),
    db: Session = Depends(get_db),
) -> MedicationResponse:
    vet_user, vet_profile = vet_ctx
    return MedicationService(db).create_medication(
        pet, req, vet_user=vet_user, vet_profile=vet_profile
    )


@router.patch("/{medication_id}", response_model=MedicationResponse)
def update_medication(
    medication_id: int,
    req: MedicationUpdateRequest,
    pet: Pet = Depends(get_pet_for_vet),
    _vet_ctx: tuple[User, VetDoctor] = Depends(get_vet_doctor),
    db: Session = Depends(get_db),
) -> MedicationResponse:
    return MedicationService(db).update_medication(pet, medication_id, req)


@router.get("/today", response_model=list[ScheduledDoseToday])
def get_today_doses(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> list[ScheduledDoseToday]:
    return MedicationService(db).get_today_schedule(pet)


@router.post("/{medication_id}/doses", response_model=DoseLogResponse, status_code=status.HTTP_201_CREATED)
def log_dose(
    medication_id: int,
    req: DoseLogCreateRequest,
    pet: Pet = Depends(get_owned_pet),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DoseLogResponse:
    return MedicationService(db).log_dose(pet, medication_id, current_user, req)


@router.get("/history", response_model=list[DoseLogResponse])
def list_medication_history(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> list[DoseLogResponse]:
    return MedicationService(db).list_history(pet)
