from datetime import datetime, timezone
from fastapi import HTTPException, status
import jwt
from sqlalchemy.orm import Session

from app.core.email_service import email_service
from app.core.security import (
    create_access_token,
    create_email_verification_token,
    create_password_reset_token,
    create_refresh_token,
    decode_token,
    hash_password,
    login_rate_limiter,
    verify_password,
)
from app.models.user import User, VetDoctor
from app.repositories.pet_repository import PetRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
    UserUpdateRequest,
)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)

    def register(self, req: UserRegisterRequest) -> TokenResponse:
        normalized_email = req.email.lower().strip()
        if self.users.get_by_email(normalized_email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists",
            )

        if req.role == "vet_doctor" and not (req.license_number and req.license_number.strip()):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="A veterinary license number is required to register as a vet doctor.",
            )

        user = User(
            name=req.name.strip(),
            email=normalized_email,
            password_hash=hash_password(req.password),
            role=req.role,
            time_zone=req.time_zone,
            region=req.region,
            is_verified=False,
        )
        user = self.users.create(user)

        if req.role == "vet_doctor":
            self.users.create_vet_doctor(
                VetDoctor(
                    user_id=user.id,
                    license_number=req.license_number.strip(),  # type: ignore[union-attr]
                    clinic_name=req.clinic_name,
                    specialization=req.specialization,
                    phone=req.phone,
                )
            )
            self.db.refresh(user)

        verify_token = create_email_verification_token(user.id, user.email)
        email_service.send_email(
            to_email=user.email,
            subject="Verify your Lilly Pet Tracker email",
            body=f"Welcome to Lilly Pet Tracker, {user.name}!\n\nUse this verification token: {verify_token}",
        )

        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            user=UserResponse.model_validate(user),
            dev_verification_token=verify_token,
        )

    def login(self, req: UserLoginRequest, client_ip: str = "unknown") -> TokenResponse:
        normalized_email = req.email.lower().strip()
        rate_key = f"{client_ip}:{normalized_email}"
        if not login_rate_limiter.check_and_record(rate_key):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Please wait a few minutes and try again.",
            )

        user = self.users.get_by_email(normalized_email)
        if user is None or not verify_password(req.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        login_rate_limiter.reset(rate_key)
        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            user=UserResponse.model_validate(user),
        )

    def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token, expected_type="refresh")
            user_id = int(payload["sub"])
        except (jwt.PyJWTError, KeyError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            ) from exc

        user = self.users.get_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

        return TokenResponse(
            access_token=create_access_token(user.id),
            refresh_token=create_refresh_token(user.id),
            user=UserResponse.model_validate(user),
        )

    def verify_email(self, token: str) -> UserResponse:
        try:
            payload = decode_token(token, expected_type="email_verify")
            user_id = int(payload["sub"])
        except (jwt.PyJWTError, KeyError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired verification token",
            ) from exc

        user = self.users.get_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        user.is_verified = True
        user = self.users.update(user)
        return UserResponse.model_validate(user)

    def request_password_reset(self, email: str) -> dict:
        user = self.users.get_by_email(email.lower().strip())
        dev_token = None
        if user is not None:
            dev_token = create_password_reset_token(user.id, user.email)
            email_service.send_email(
                to_email=user.email,
                subject="Reset your Lilly Pet Tracker password",
                body=f"Use this password reset token: {dev_token}",
            )
        return {
            "message": "If an account exists for that email, reset instructions have been sent.",
            "dev_reset_token": dev_token,
        }

    def reset_password(self, token: str, new_password: str) -> dict:
        try:
            payload = decode_token(token, expected_type="password_reset")
            user_id = int(payload["sub"])
        except (jwt.PyJWTError, KeyError, ValueError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired password reset token",
            ) from exc

        user = self.users.get_by_id(user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

        user.password_hash = hash_password(new_password)
        self.users.update(user)
        return {"message": "Password updated successfully"}

    def update_profile(self, user: User, req: UserUpdateRequest) -> UserResponse:
        if req.name is not None:
            user.name = req.name.strip()
        if req.time_zone is not None:
            user.time_zone = req.time_zone
        if req.region is not None:
            user.region = req.region
        if req.quiet_hours_start is not None:
            user.quiet_hours_start = req.quiet_hours_start or None
        if req.quiet_hours_end is not None:
            user.quiet_hours_end = req.quiet_hours_end or None
        if req.notification_preferences is not None:
            user.notification_preferences = {
                **user.notification_preferences,
                **req.notification_preferences,
            }
        user = self.users.update(user)
        return UserResponse.model_validate(user)

    def export_user_data(self, user: User) -> dict:
        pets = PetRepository(self.db).list_by_owner(user.id, include_archived=True)
        return {
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "user": UserResponse.model_validate(user).model_dump(mode="json"),
            "pets": [
                {
                    "id": p.id,
                    "name": p.name,
                    "species": p.species,
                    "breed": p.breed,
                    "birth_date": p.birth_date.isoformat() if p.birth_date else None,
                    "microchip_number": p.microchip_number,
                    "allergies": p.allergies,
                    "chronic_conditions": p.chronic_conditions,
                    "feeding_logs_count": len(p.feeding_logs),
                    "medications_count": len(p.medications),
                    "appointments_count": len(p.appointments),
                    "vaccinations_count": len(p.vaccinations),
                    "preventives_count": len(p.preventives),
                    "weights_count": len(p.weights),
                }
                for p in pets
            ],
        }

    def delete_account(self, user: User) -> None:
        self.users.delete(user)
