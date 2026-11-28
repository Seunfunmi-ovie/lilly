from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.feeding import FeedingLog, FeedingPlan


class FeedingRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_plan(self, pet_id: int) -> FeedingPlan | None:
        return self.db.scalar(select(FeedingPlan).where(FeedingPlan.pet_id == pet_id))

    def save_plan(self, plan: FeedingPlan) -> FeedingPlan:
        self.db.add(plan)
        self.db.commit()
        self.db.refresh(plan)
        return plan

    def list_logs(self, pet_id: int, limit: int = 50) -> list[FeedingLog]:
        stmt = (
            select(FeedingLog)
            .where(FeedingLog.pet_id == pet_id)
            .order_by(FeedingLog.fed_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    def get_by_client_mutation_id(self, client_mutation_id: str) -> FeedingLog | None:
        return self.db.scalar(
            select(FeedingLog).where(FeedingLog.client_mutation_id == client_mutation_id)
        )

    def create_log(self, log: FeedingLog) -> FeedingLog:
        self.db.add(log)
        self.db.commit()
        self.db.refresh(log)
        return log
