from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.reminder import (
    ReminderActionRequest,
    ReminderPreferenceResponse,
    ReminderPreferenceUpdateRequest,
    ReminderResponse,
)
from app.services.reminder_service import ReminderService

router = APIRouter(prefix="/reminders", tags=["Reminders & Notifications"])


@router.get("", response_model=list[ReminderResponse])
def list_reminders(
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReminderResponse]:
    return ReminderService(db).list_reminders(current_user, status_filter=status_filter)


@router.post("/evaluate")
def evaluate_reminders_now(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    dispatched = ReminderService(db).evaluate_due_reminders_for_user(current_user)
    return {"dispatched": dispatched}


@router.post("/{reminder_id}/action", response_model=ReminderResponse)
def act_on_reminder(
    reminder_id: int,
    req: ReminderActionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReminderResponse:
    return ReminderService(db).act_on_reminder(current_user, reminder_id, req)


@router.get("/preferences", response_model=list[ReminderPreferenceResponse])
def list_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReminderPreferenceResponse]:
    return ReminderService(db).list_preferences(current_user)


@router.put("/preferences", response_model=ReminderPreferenceResponse)
def update_preference(
    req: ReminderPreferenceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReminderPreferenceResponse:
    return ReminderService(db).set_preference(current_user, req)
