from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.care import CareTask, CareTaskLog
from app.models.pet import Pet
from app.models.user import User
from app.repositories.care_repository import CareRepository
from app.schemas.care import (
    CareTaskCompleteRequest,
    CareTaskCreateRequest,
    CareTaskLogResponse,
    CareTaskResponse,
)
from app.services.health_service import compute_due_status


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class CareService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = CareRepository(db)

    def _to_response(self, task: CareTask) -> CareTaskResponse:
        next_due = _as_utc(task.next_due_at)
        st = compute_due_status(next_due.date(), due_soon_days=1)
        logs = self.repo.list_task_logs(task.id, limit=5)
        return CareTaskResponse(
            id=task.id,
            pet_id=task.pet_id,
            task_type=task.task_type,
            title=task.title,
            recurrence_days=task.recurrence_days,
            last_done_at=_as_utc(task.last_done_at) if task.last_done_at else None,
            next_due_at=next_due,
            status=st,
            notes=task.notes,
            is_active=task.is_active,
            recent_logs=[CareTaskLogResponse.model_validate(l) for l in logs],
        )

    def list_tasks(self, pet: Pet) -> list[CareTaskResponse]:
        return [self._to_response(t) for t in self.repo.list_tasks(pet.id)]

    def create_task(self, pet: Pet, req: CareTaskCreateRequest) -> CareTaskResponse:
        now = datetime.now(timezone.utc)
        task = CareTask(
            pet_id=pet.id,
            task_type=req.task_type.strip(),
            title=req.title.strip(),
            recurrence_days=req.recurrence_days,
            next_due_at=now + timedelta(days=req.recurrence_days),
            notes=req.notes,
        )
        task = self.repo.save_task(task)
        return self._to_response(task)

    def complete_task(
        self, pet: Pet, task_id: int, user: User, req: CareTaskCompleteRequest
    ) -> CareTaskResponse:
        task = self.repo.get_task(task_id, pet.id)
        if task is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Care task not found")

        done_at = _as_utc(req.completed_at) if req.completed_at else datetime.now(timezone.utc)
        self.repo.create_task_log(
            CareTaskLog(
                care_task_id=task.id,
                pet_id=pet.id,
                logged_by_name=user.name,
                completed_at=done_at,
                duration_minutes=req.duration_minutes,
                habit_status=req.habit_status,
                notes=req.notes,
            )
        )
        task.last_done_at = done_at
        task.next_due_at = done_at + timedelta(days=task.recurrence_days)
        task = self.repo.save_task(task)
        return self._to_response(task)
