from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_owned_pet
from app.models.pet import Pet
from app.models.user import User
from app.schemas.care import CareTaskCompleteRequest, CareTaskCreateRequest, CareTaskResponse
from app.services.care_service import CareService

router = APIRouter(prefix="/pets/{pet_id}/care-tasks", tags=["Dental, Grooming & Species Care Tasks"])


@router.get("", response_model=list[CareTaskResponse])
def list_care_tasks(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> list[CareTaskResponse]:
    return CareService(db).list_tasks(pet)


@router.post("", response_model=CareTaskResponse, status_code=status.HTTP_201_CREATED)
def create_care_task(
    req: CareTaskCreateRequest,
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> CareTaskResponse:
    return CareService(db).create_task(pet, req)


@router.post("/{task_id}/complete", response_model=CareTaskResponse)
def complete_care_task(
    task_id: int,
    req: CareTaskCompleteRequest,
    pet: Pet = Depends(get_owned_pet),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CareTaskResponse:
    return CareService(db).complete_task(pet, task_id, current_user, req)
