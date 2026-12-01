from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.pet import BreedReference, Pet, VaccineCatalog


class PetRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_owner(self, owner_id: int, include_archived: bool = False) -> list[Pet]:
        stmt = select(Pet).where(Pet.owner_id == owner_id)
        if not include_archived:
            stmt = stmt.where(Pet.is_archived.is_(False))
        stmt = stmt.order_by(Pet.created_at.asc())
        return list(self.db.scalars(stmt).all())

    def get_owned(self, pet_id: int, owner_id: int) -> Pet | None:
        stmt = select(Pet).where(Pet.id == pet_id, Pet.owner_id == owner_id)
        return self.db.scalar(stmt)

    def get_by_id(self, pet_id: int) -> Pet | None:
        return self.db.get(Pet, pet_id)

    def list_all_active(self, species: str | None = None) -> list[Pet]:
        stmt = select(Pet).where(Pet.is_archived.is_(False))
        if species:
            stmt = stmt.where(Pet.species == species.lower().strip())
        stmt = stmt.order_by(Pet.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def create(self, pet: Pet) -> Pet:
        self.db.add(pet)
        self.db.commit()
        self.db.refresh(pet)
        return pet

    def update(self, pet: Pet) -> Pet:
        self.db.add(pet)
        self.db.commit()
        self.db.refresh(pet)
        return pet

    def delete(self, pet: Pet) -> None:
        self.db.delete(pet)
        self.db.commit()

    def list_breeds(self, species: str | None = None) -> list[BreedReference]:
        stmt = select(BreedReference)
        if species:
            stmt = stmt.where(BreedReference.species == species.lower().strip())
        stmt = stmt.order_by(BreedReference.breed_name.asc())
        return list(self.db.scalars(stmt).all())

    def find_breed(self, species: str, breed_name: str) -> BreedReference | None:
        stmt = select(BreedReference).where(
            BreedReference.species == species.lower().strip(),
            BreedReference.breed_name == breed_name,
        )
        return self.db.scalar(stmt)

    def list_vaccines(self, species: str | None = None) -> list[VaccineCatalog]:
        stmt = select(VaccineCatalog)
        if species:
            stmt = stmt.where(VaccineCatalog.species == species.lower().strip())
        stmt = stmt.order_by(VaccineCatalog.is_core.desc(), VaccineCatalog.name.asc())
        return list(self.db.scalars(stmt).all())

    def get_vaccine_by_code(self, code: str) -> VaccineCatalog | None:
        return self.db.scalar(select(VaccineCatalog).where(VaccineCatalog.code == code))
