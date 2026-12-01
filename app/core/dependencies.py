from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_token
from app.models.pet import Pet
from app.models.user import User, VetDoctor
from app.repositories.pet_repository import PetRepository
from app.repositories.user_repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_token(credentials.credentials, expected_type="access")
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    return user


def get_vet_doctor(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> tuple[User, VetDoctor]:
    """Ensure the authenticated caller is an active licensed Vet Doctor."""
    if current_user.role != "vet_doctor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a licensed vet doctor account can input or edit medications and vaccinations.",
        )
    vet = UserRepository(db).get_vet_by_user_id(current_user.id)
    if vet is None or not vet.is_active_license:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Active vet doctor license profile required.",
        )
    return current_user, vet


def get_owned_pet(
    pet_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Pet:
    """Resolve a pet owned by the current user (or accessible if caller is a vet doctor)."""
    if current_user.role == "vet_doctor":
        pet = PetRepository(db).get_by_id(pet_id)
    else:
        pet = PetRepository(db).get_owned(pet_id, current_user.id)
    if pet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found")
    return pet


def get_pet_for_vet(
    pet_id: int,
    vet_ctx: tuple[User, VetDoctor] = Depends(get_vet_doctor),
    db: Session = Depends(get_db),
) -> Pet:
    """Resolve any owner's pet for an authorized Vet Doctor."""
    _ = vet_ctx
    pet = PetRepository(db).get_by_id(pet_id)
    if pet is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Pet not found")
    return pet
