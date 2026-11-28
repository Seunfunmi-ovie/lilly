from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_owned_pet
from app.models.pet import Pet
from app.models.user import User
from app.schemas.feeding import (
    FeedingLogCreateRequest,
    FeedingLogResponse,
    FeedingPlanResponse,
    FeedingPlanUpdateRequest,
    FeedingSummaryResponse,
)
from app.services.feeding_service import FeedingService

router = APIRouter(prefix="/pets/{pet_id}/feeding", tags=["Feeding"])


@router.get("", response_model=FeedingSummaryResponse)
def get_feeding_summary(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> FeedingSummaryResponse:
    return FeedingService(db).get_summary(pet)


@router.put("/plan", response_model=FeedingPlanResponse)
def update_feeding_plan(
    req: FeedingPlanUpdateRequest,
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> FeedingPlanResponse:
    return FeedingService(db).update_plan(pet, req)


@router.post("/logs", response_model=FeedingLogResponse, status_code=status.HTTP_201_CREATED)
def log_feeding(
    req: FeedingLogCreateRequest,
    pet: Pet = Depends(get_owned_pet),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> FeedingLogResponse:
    return FeedingService(db).log_feeding(pet, current_user, req)
