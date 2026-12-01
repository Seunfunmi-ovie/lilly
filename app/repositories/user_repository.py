from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User, VetDoctor


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email.lower().strip())
        return self.db.scalar(stmt)

    def list_all(self) -> list[User]:
        return list(self.db.scalars(select(User)).all())

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def delete(self, user: User) -> None:
        self.db.delete(user)
        self.db.commit()

    def get_vet_by_user_id(self, user_id: int) -> VetDoctor | None:
        return self.db.scalar(select(VetDoctor).where(VetDoctor.user_id == user_id))

    def create_vet_doctor(self, vet: VetDoctor) -> VetDoctor:
        self.db.add(vet)
        self.db.commit()
        self.db.refresh(vet)
        return vet
