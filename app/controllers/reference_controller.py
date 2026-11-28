from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.species_data import CARE_LIBRARY
from app.repositories.pet_repository import PetRepository
from app.schemas.pet import BreedReferenceResponse, VaccineCatalogResponse

router = APIRouter(prefix="/reference", tags=["Species Reference & Care Library"])


@router.get("/breeds", response_model=list[BreedReferenceResponse])
def list_breeds(
    species: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[BreedReferenceResponse]:
    breeds = PetRepository(db).list_breeds(species=species)
    return [BreedReferenceResponse.model_validate(b) for b in breeds]


@router.get("/vaccines", response_model=list[VaccineCatalogResponse])
def list_vaccine_catalog(
    species: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[VaccineCatalogResponse]:
    vaccines = PetRepository(db).list_vaccines(species=species)
    return [VaccineCatalogResponse.model_validate(v) for v in vaccines]


@router.get("/care-library")
def get_care_library(species: str | None = Query(default=None)) -> list[dict]:
    if species:
        norm = species.lower().strip()
        return [item for item in CARE_LIBRARY if item["species"] == norm]
    return CARE_LIBRARY
