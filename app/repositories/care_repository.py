from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.care import CareTask, CareTaskLog


class CareRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_tasks(self, pet_id: int) -> list[CareTask]:
        stmt = (
            select(CareTask)
            .where(CareTask.pet_id == pet_id, CareTask.is_active.is_(True))
            .order_by(CareTask.next_due_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def get_task(self, task_id: int, pet_id: int) -> CareTask | None:
        return self.db.scalar(select(CareTask).where(CareTask.id == task_id, CareTask.pet_id == pet_id))

    def save_task(self, task: CareTask) -> CareTask:
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task

    def list_task_logs(self, care_task_id: int, limit: int = 10) -> list[CareTaskLog]:
        stmt = (
            select(CareTaskLog)
            .where(CareTaskLog.care_task_id == care_task_id)
            .order_by(CareTaskLog.completed_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def create_task_log(self, log: CareTaskLog) -> CareTaskLog:
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log
