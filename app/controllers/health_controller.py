from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_owned_pet, get_pet_for_vet, get_vet_doctor
from app.models.pet import Pet
from app.models.user import User, VetDoctor
from app.schemas.health import (
    AppointmentCreateRequest,
    AppointmentResponse,
    AppointmentUpdateRequest,
    PreventiveCreateRequest,
    PreventiveResponse,
    VaccinationCreateRequest,
    VaccinationResponse,
    VaccinationSummaryResponse,
    WeightCreateRequest,
    WeightEntryResponse,
    WeightTrendResponse,
)
from app.services.health_service import HealthService

router = APIRouter(prefix="/pets/{pet_id}", tags=["Health, Vet, Vaccines, Preventives & Weight"])


# ---- Appointments ----
@router.get("/appointments", response_model=list[AppointmentResponse])
def list_appointments(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> list[AppointmentResponse]:
    return HealthService(db).list_appointments(pet)


@router.post("/appointments", response_model=AppointmentResponse, status_code=status.HTTP_201_CREATED)
def create_appointment(
    req: AppointmentCreateRequest,
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    return HealthService(db).create_appointment(pet, req)


@router.patch("/appointments/{appointment_id}", response_model=AppointmentResponse)
def update_appointment(
    appointment_id: int,
    req: AppointmentUpdateRequest,
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> AppointmentResponse:
    return HealthService(db).update_appointment(pet, appointment_id, req)


@router.delete("/appointments/{appointment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_appointment(
    appointment_id: int,
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> Response:
    HealthService(db).delete_appointment(pet, appointment_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---- Vaccinations ----
@router.get("/vaccinations", response_model=VaccinationSummaryResponse)
def list_vaccinations(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> VaccinationSummaryResponse:
    return HealthService(db).list_vaccinations_summary(pet)


@router.post("/vaccinations", response_model=VaccinationResponse, status_code=status.HTTP_201_CREATED)
def create_vaccination(
    req: VaccinationCreateRequest,
    pet: Pet = Depends(get_pet_for_vet),
    vet_ctx: tuple[User, VetDoctor] = Depends(get_vet_doctor),
    db: Session = Depends(get_db),
) -> VaccinationResponse:
    vet_user, vet_profile = vet_ctx
    return HealthService(db).create_vaccination(
        pet, req, vet_user=vet_user, vet_profile=vet_profile
    )


# ---- Preventives ----
@router.get("/preventives", response_model=list[PreventiveResponse])
def list_preventives(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> list[PreventiveResponse]:
    return HealthService(db).list_preventives(pet)


@router.post("/preventives", response_model=PreventiveResponse, status_code=status.HTTP_201_CREATED)
def create_preventive(
    req: PreventiveCreateRequest,
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> PreventiveResponse:
    return HealthService(db).create_preventive(pet, req)


# ---- Weight ----
@router.get("/weights", response_model=WeightTrendResponse)
def get_weights(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> WeightTrendResponse:
    return HealthService(db).get_weight_trend(pet)


@router.post("/weights", response_model=WeightEntryResponse, status_code=status.HTTP_201_CREATED)
def create_weight(
    req: WeightCreateRequest,
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> WeightEntryResponse:
    return HealthService(db).create_weight(pet, req)
