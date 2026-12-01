from sqlalchemy.orm import Session

from app.core.life_stage import compute_life_stage
from app.models.pet import Pet
from app.repositories.medication_repository import MedicationRepository
from app.repositories.pet_repository import PetRepository
from app.repositories.user_repository import UserRepository
from app.schemas.vet import VetPatientDetailResponse, VetPatientPetSummary
from app.services.health_service import HealthService
from app.services.medication_service import MedicationService
from app.services.pet_service import PetService


class VetService:
    """Clinical access service allowing licensed vet doctors to view all owners/pets."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.pets = PetRepository(db)
        self.users = UserRepository(db)
        self.meds = MedicationRepository(db)
        self.pet_svc = PetService(db)
        self.med_svc = MedicationService(db)
        self.health_svc = HealthService(db)

    def list_patients(
        self, query: str | None = None, species: str | None = None
    ) -> list[VetPatientPetSummary]:
        all_pets = self.pets.list_all_active(species=species)
        owners_cache: dict[int, tuple[str, str]] = {}
        results: list[VetPatientPetSummary] = []

        q = query.lower().strip() if query else None
        for pet in all_pets:
            if pet.owner_id not in owners_cache:
                owner = self.users.get_by_id(pet.owner_id)
                owners_cache[pet.owner_id] = (
                    (owner.name, owner.email) if owner else ("Unknown", "")
                )
            owner_name, owner_email = owners_cache[pet.owner_id]

            if q and not (
                q in pet.name.lower()
                or q in owner_name.lower()
                or q in owner_email.lower()
                or (pet.breed and q in pet.breed.lower())
            ):
                continue

            stage = compute_life_stage(
                pet.species, pet.birth_date, pet.size_category, pet.estimated_age_months
            )
            active_meds = self.meds.list_for_pet(pet.id, active_only=True)
            vax = self.health_svc.list_vaccinations_summary(pet)

            results.append(
                VetPatientPetSummary(
                    pet_id=pet.id,
                    name=pet.name,
                    species=pet.species,
                    breed=pet.breed,
                    size_category=pet.size_category,
                    life_stage_label=stage.label,
                    owner_id=pet.owner_id,
                    owner_name=owner_name,
                    owner_email=owner_email,
                    active_medications_count=len(active_meds),
                    vaccination_status=vax.overall_status,
                )
            )
        return results

    def get_patient_detail(self, pet: Pet) -> VetPatientDetailResponse:
        owner = self.users.get_by_id(pet.owner_id)
        return VetPatientDetailResponse(
            pet=self.pet_svc.get_pet(pet),
            owner_id=pet.owner_id,
            owner_name=owner.name if owner else "Unknown",
            owner_email=owner.email if owner else "",
            medications=self.med_svc.list_medications(pet),
            vaccinations=self.health_svc.list_vaccinations_summary(pet),
            appointments=self.health_svc.list_appointments(pet),
            weights=self.health_svc.get_weight_trend(pet),
        )
