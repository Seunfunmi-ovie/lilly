from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user, get_owned_pet
from app.models.pet import Pet
from app.models.user import User
from app.schemas.pet import PetCreateRequest, PetResponse, PetUpdateRequest
from app.services.pet_service import PetService

router = APIRouter(prefix="/pets", tags=["Pets"])


@router.get("", response_model=list[PetResponse])
def list_pets(
    include_archived: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PetResponse]:
    return PetService(db).list_pets(current_user.id, include_archived=include_archived)


@router.post("", response_model=PetResponse, status_code=status.HTTP_201_CREATED)
def create_pet(
    req: PetCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PetResponse:
    return PetService(db).create_pet(current_user.id, req)


@router.get("/{pet_id}", response_model=PetResponse)
def get_pet(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> PetResponse:
    return PetService(db).get_pet(pet)


@router.patch("/{pet_id}", response_model=PetResponse)
def update_pet(
    req: PetUpdateRequest,
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> PetResponse:
    return PetService(db).update_pet(pet, req)


@router.delete("/{pet_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pet(
    pet: Pet = Depends(get_owned_pet),
    db: Session = Depends(get_db),
) -> Response:
    PetService(db).delete_pet(pet)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
