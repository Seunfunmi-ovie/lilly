from datetime import datetime
from typing import Literal
from pydantic import BaseModel, EmailStr, Field


RoleType = Literal["owner", "vet_doctor"]


class VetDoctorProfileResponse(BaseModel):
    id: int
    license_number: str
    clinic_name: str | None = None
    specialization: str | None = None
    phone: str | None = None
    is_active_license: bool

    model_config = {"from_attributes": True}


class UserRegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: RoleType = "owner"
    license_number: str | None = Field(default=None, max_length=80)
    clinic_name: str | None = Field(default=None, max_length=160)
    specialization: str | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=40)
    time_zone: str = "UTC"
    region: str = "US"


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class VerifyEmailRequest(BaseModel):
    token: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)


class UserUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    time_zone: str | None = None
    region: str | None = None
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None
    notification_preferences: dict | None = None


class UserResponse(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: str
    time_zone: str
    region: str
    is_verified: bool
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None
    notification_preferences: dict
    vet_profile: VetDoctorProfileResponse | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse
    dev_verification_token: str | None = None
