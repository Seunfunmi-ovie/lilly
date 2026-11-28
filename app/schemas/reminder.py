from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class ReminderResponse(BaseModel):
    id: int
    user_id: int
    pet_id: int | None
    reminder_type: str
    target_id: int
    title: str
    message: str
    channel: str
    due_at: datetime
    status: str
    snoozed_until: datetime | None
    sent_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ReminderActionRequest(BaseModel):
    action: Literal["done", "snooze", "remind_tomorrow", "dismiss"]
    snooze_minutes: int = Field(default=60, ge=5, le=1440)


class ReminderPreferenceUpdateRequest(BaseModel):
    pet_id: int | None = None
    reminder_type: str
    is_muted: bool


class ReminderPreferenceResponse(BaseModel):
    id: int
    user_id: int
    pet_id: int | None
    reminder_type: str
    is_muted: bool

    model_config = {"from_attributes": True}
