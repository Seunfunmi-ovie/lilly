from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.life_stage import compute_life_stage
from app.core.security import hash_password
from app.core.species_data import BREED_CATALOG, DEFAULT_CARE_TASKS, VACCINE_CATALOG
from app.models.care import CareTask
from app.models.feeding import FeedingPlan
from app.models.pet import BreedReference, Pet, VaccineCatalog
from app.models.user import User, VetDoctor
from app.repositories.care_repository import CareRepository
from app.repositories.feeding_repository import FeedingRepository
from app.repositories.pet_repository import PetRepository
from app.repositories.user_repository import UserRepository
from app.schemas.pet import (
    LifeStageInfo,
    PetCreateRequest,
    PetResponse,
    PetUpdateRequest,
)


def seed_reference_data(db: Session) -> None:
    """Idempotently seed breeds and species vaccine catalog into the database."""
    repo = PetRepository(db)
    if not repo.list_breeds():
        for entry in BREED_CATALOG:
            db.add(BreedReference(**entry))
        db.commit()

    existing_codes = {v.code for v in repo.list_vaccines()}
    added = False
    for vaccine in VACCINE_CATALOG:
        if vaccine["code"] not in existing_codes:
            db.add(VaccineCatalog(**vaccine))
            added = True
    if added:
        db.commit()

    # Seed the default Vet Doctor ("Dr. Lilly") if not already present
    # Also migrate legacy .local email if present so pydantic EmailStr validation passes
    user_repo = UserRepository(db)
    legacy_vet = user_repo.get_by_email("lilly.vet@lillypettracker.local")
    if legacy_vet is not None and user_repo.get_by_email("lilly.vet@lillypettracker.com") is None:
        legacy_vet.email = "lilly.vet@lillypettracker.com"
        user_repo.update(legacy_vet)

    if user_repo.get_by_email("lilly.vet@lillypettracker.com") is None:
        vet_user = User(
            name="Lilly",
            email="lilly.vet@lillypettracker.com",
            password_hash=hash_password("LillyVet123!"),
            role="vet_doctor",
            is_verified=True,
        )
        vet_user = user_repo.create(vet_user)
        user_repo.create_vet_doctor(
            VetDoctor(
                user_id=vet_user.id,
                license_number="LILLY-VET-001",
                clinic_name="Lilly Veterinary Clinic",
                specialization="Small Animal Medicine (Dogs & Cats)",
            )
        )


def _default_meal_times(meals_per_day: int) -> list[str]:
    presets = {
        1: ["08:00"],
        2: ["08:00", "18:00"],
        3: ["07:30", "13:00", "18:30"],
        4: ["07:00", "11:30", "16:00", "20:00"],
    }
    return presets.get(meals_per_day, ["08:00", "18:00"])


class PetService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PetRepository(db)
        self.feeding_repo = FeedingRepository(db)
        self.care_repo = CareRepository(db)

    def _build_pet_response(self, pet: Pet, persist_stage: bool = True) -> PetResponse:
        stage_res = compute_life_stage(
            species=pet.species,
            birth_date=pet.birth_date,
            size_category=pet.size_category,
            estimated_age_months=pet.estimated_age_months,
        )
        stage_changed = bool(pet.last_known_stage and pet.last_known_stage != stage_res.stage)
        stage_prompt = None
        if stage_changed:
            stage_prompt = (
                f"{pet.name} has moved into the {stage_res.label} life stage. "
                "Review their feeding plan and book a wellness check-up with your vet."
            )
        if persist_stage and pet.last_known_stage != stage_res.stage:
            pet.last_known_stage = stage_res.stage
            self.db.add(pet)
            self.db.commit()
            self.db.refresh(pet)

        info = LifeStageInfo(
            stage=stage_res.stage,
            label=stage_res.label,
            age_months=stage_res.age_months,
            is_senior=stage_res.is_senior,
            default_meals_per_day=stage_res.default_meals_per_day,
            recommended_wellness_months=stage_res.recommended_wellness_months,
            daily_exercise_target_minutes=stage_res.daily_exercise_target_minutes,
            guidance_note=stage_res.guidance_note,
            stage_changed=stage_changed,
            stage_change_prompt=stage_prompt,
        )
        data = {
            "id": pet.id,
            "owner_id": pet.owner_id,
            "name": pet.name,
            "species": pet.species,
            "breed": pet.breed,
            "size_category": pet.size_category,
            "sex": pet.sex,
            "neutered_spayed": pet.neutered_spayed,
            "birth_date": pet.birth_date,
            "estimated_age_months": pet.estimated_age_months,
            "indoor_outdoor": pet.indoor_outdoor,
            "photo_url": pet.photo_url,
            "microchip_number": pet.microchip_number,
            "colour": pet.colour,
            "allergies": pet.allergies,
            "chronic_conditions": pet.chronic_conditions,
            "regular_vet_name": pet.regular_vet_name,
            "regular_vet_clinic": pet.regular_vet_clinic,
            "regular_vet_phone": pet.regular_vet_phone,
            "emergency_contact": pet.emergency_contact,
            "notes": pet.notes,
            "is_archived": pet.is_archived,
            "life_stage": info,
            "created_at": pet.created_at,
            "updated_at": pet.updated_at,
        }
        return PetResponse(**data)

    def list_pets(self, owner_id: int, include_archived: bool = False) -> list[PetResponse]:
        pets = self.repo.list_by_owner(owner_id, include_archived=include_archived)
        return [self._build_pet_response(pet) for pet in pets]

    def get_pet(self, pet: Pet) -> PetResponse:
        return self._build_pet_response(pet)

    def create_pet(self, owner_id: int, req: PetCreateRequest) -> PetResponse:
        size_cat = req.size_category
        if not size_cat and req.breed:
            matched = self.repo.find_breed(req.species, req.breed)
            if matched:
                size_cat = matched.size_category
        if not size_cat:
            size_cat = "medium" if req.species == "dog" else "standard"

        stage_res = compute_life_stage(
            species=req.species,
            birth_date=req.birth_date,
            size_category=size_cat,
            estimated_age_months=req.estimated_age_months,
        )

        pet = Pet(
            owner_id=owner_id,
            name=req.name.strip(),
            species=req.species,
            breed=req.breed,
            size_category=size_cat,
            sex=req.sex,
            neutered_spayed=req.neutered_spayed,
            birth_date=req.birth_date,
            estimated_age_months=req.estimated_age_months,
            indoor_outdoor=req.indoor_outdoor or ("indoor" if req.species == "cat" else None),
            photo_url=req.photo_url,
            microchip_number=req.microchip_number,
            colour=req.colour,
            allergies=req.allergies,
            chronic_conditions=req.chronic_conditions,
            regular_vet_name=req.regular_vet_name,
            regular_vet_clinic=req.regular_vet_clinic,
            regular_vet_phone=req.regular_vet_phone,
            emergency_contact=req.emergency_contact,
            notes=req.notes,
            last_known_stage=stage_res.stage,
        )
        pet = self.repo.create(pet)

        # Seed default feeding plan based on species & life stage
        meals = stage_res.default_meals_per_day
        self.feeding_repo.save_plan(
            FeedingPlan(
                pet_id=pet.id,
                meals_per_day=meals,
                meal_times=_default_meal_times(meals),
                food_type="dry",
                notes="Seeded from species and life stage defaults. Adjustable by you or your vet.",
            )
        )

        # Seed species-specific care tasks
        now = datetime.now(timezone.utc)
        for task_tmpl in DEFAULT_CARE_TASKS.get(req.species, []):
            self.care_repo.save_task(
                CareTask(
                    pet_id=pet.id,
                    task_type=task_tmpl["task_type"],
                    title=task_tmpl["title"],
                    recurrence_days=task_tmpl["recurrence_days"],
                    next_due_at=now + timedelta(days=task_tmpl["recurrence_days"]),
                    notes=task_tmpl["notes"],
                )
            )

        return self._build_pet_response(pet, persist_stage=False)

    def update_pet(self, pet: Pet, req: PetUpdateRequest) -> PetResponse:
        updates = req.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(pet, field, value)

        if "breed" in updates and "size_category" not in updates and pet.breed:
            matched = self.repo.find_breed(pet.species, pet.breed)
            if matched:
                pet.size_category = matched.size_category

        pet = self.repo.update(pet)
        # Recompute life stage; if stage_changed is True, return the prompt before overwriting last_known_stage
        resp = self._build_pet_response(pet, persist_stage=False)
        if resp.life_stage.stage_changed:
            pet.last_known_stage = resp.life_stage.stage
            self.repo.update(pet)
        return resp

    def delete_pet(self, pet: Pet) -> None:
        self.repo.delete(pet)
