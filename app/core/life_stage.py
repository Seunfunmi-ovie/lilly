from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class LifeStageResult:
    stage: str
    label: str
    age_months: float
    is_senior: bool
    default_meals_per_day: int
    recommended_wellness_months: int
    daily_exercise_target_minutes: int | None
    guidance_note: str


_DOG_CUTOFFS_MONTHS: dict[str, tuple[int, int, int, int]] = {
    # (puppy_end, young_adult_end, senior_start, geriatric_start)
    "toy": (10, 48, 120, 156),
    "small": (12, 48, 120, 156),
    "medium": (12, 36, 108, 144),
    "large": (15, 36, 96, 132),
    "giant": (18, 36, 78, 108),
}


def compute_age_months(birth_date: date, as_of: date | None = None) -> float:
    """Compute approximate age in months from birth_date to as_of (default today)."""
    ref = as_of or date.today()
    if birth_date > ref:
        return 0.0
    days = (ref - birth_date).days
    return round(days / 30.4375, 2)


def compute_life_stage(
    species: str,
    birth_date: date | None,
    size_category: str | None = None,
    estimated_age_months: int | None = None,
    as_of: date | None = None,
) -> LifeStageResult:
    """Compute species- and size-adjusted life stage based on AAHA / AAFP guidelines."""
    if birth_date is not None:
        age_months = compute_age_months(birth_date, as_of=as_of)
    elif estimated_age_months is not None:
        age_months = float(max(0, estimated_age_months))
    else:
        age_months = 24.0  # Safe adult default when age is unknown

    normalized_species = species.lower().strip()
    if normalized_species == "dog":
        return _compute_dog_stage(age_months, (size_category or "medium").lower().strip())
    return _compute_cat_stage(age_months)


def _compute_dog_stage(age_months: float, size: str) -> LifeStageResult:
    puppy_end, young_end, senior_start, geriatric_start = _DOG_CUTOFFS_MONTHS.get(
        size, _DOG_CUTOFFS_MONTHS["medium"]
    )
    large_or_giant = size in {"large", "giant"}

    if age_months < puppy_end:
        meals = 4 if (age_months < 6 and large_or_giant) else (3 if age_months < 6 else 2)
        exercise = 15 if age_months < 4 else 30
        return LifeStageResult(
            stage="puppy",
            label="Puppy",
            age_months=age_months,
            is_senior=False,
            default_meals_per_day=meals,
            recommended_wellness_months=6,
            daily_exercise_target_minutes=exercise,
            guidance_note="Rapid growth stage: track puppy vaccine series, intestinal exams, and socialisation.",
        )

    if age_months < young_end:
        exercise = 60 if size in {"medium", "large"} else 45
        return LifeStageResult(
            stage="young_adult",
            label="Young Adult",
            age_months=age_months,
            is_senior=False,
            default_meals_per_day=2,
            recommended_wellness_months=12,
            daily_exercise_target_minutes=exercise,
            guidance_note="Transition to adult feeding plan and maintain 12-month / 3-year booster schedule.",
        )

    if age_months < senior_start:
        exercise = 50 if size in {"medium", "large"} else 35
        return LifeStageResult(
            stage="mature_adult",
            label="Mature Adult",
            age_months=age_months,
            is_senior=False,
            default_meals_per_day=2,
            recommended_wellness_months=12,
            daily_exercise_target_minutes=exercise,
            guidance_note="Monitor weight, dental health, and year-round parasite prevention.",
        )

    if age_months < geriatric_start:
        return LifeStageResult(
            stage="senior",
            label="Senior",
            age_months=age_months,
            is_senior=True,
            default_meals_per_day=2,
            recommended_wellness_months=6,
            daily_exercise_target_minutes=30,
            guidance_note=f"Senior stage (size-adjusted for {size} dogs): prioritize dental care, weight trends, and semi-annual wellness checks.",
        )

    return LifeStageResult(
        stage="geriatric",
        label="Geriatric",
        age_months=age_months,
        is_senior=True,
        default_meals_per_day=2,
        recommended_wellness_months=6,
        daily_exercise_target_minutes=20,
        guidance_note="Geriatric care: gentle exercise, comfort monitoring, and closer veterinary screening.",
    )


def _compute_cat_stage(age_months: float) -> LifeStageResult:
    if age_months < 12:
        meals = 4 if age_months < 6 else 3
        return LifeStageResult(
            stage="kitten",
            label="Kitten",
            age_months=age_months,
            is_senior=False,
            default_meals_per_day=meals,
            recommended_wellness_months=6,
            daily_exercise_target_minutes=None,
            guidance_note="Kitten stage: core FVRCP series, FeLV test & vaccination, frequent small meals.",
        )

    if age_months < 36:
        return LifeStageResult(
            stage="junior",
            label="Junior",
            age_months=age_months,
            is_senior=False,
            default_meals_per_day=2,
            recommended_wellness_months=12,
            daily_exercise_target_minutes=None,
            guidance_note="Junior cat: establish adult feeding portions, play enrichment, and 12-month vaccine boosters.",
        )

    if age_months < 84:
        return LifeStageResult(
            stage="prime",
            label="Prime",
            age_months=age_months,
            is_senior=False,
            default_meals_per_day=2,
            recommended_wellness_months=12,
            daily_exercise_target_minutes=None,
            guidance_note="Prime adult: maintain dental care, litter monitoring, and year-round parasite control.",
        )

    if age_months < 120:
        return LifeStageResult(
            stage="mature",
            label="Mature",
            age_months=age_months,
            is_senior=False,
            default_meals_per_day=2,
            recommended_wellness_months=12,
            daily_exercise_target_minutes=None,
            guidance_note="Mature cat (7-9 yrs): watch subtle weight, mobility, and hydration shifts.",
        )

    if age_months < 180:
        return LifeStageResult(
            stage="senior",
            label="Senior",
            age_months=age_months,
            is_senior=True,
            default_meals_per_day=3,
            recommended_wellness_months=6,
            daily_exercise_target_minutes=None,
            guidance_note="Senior cat (10+ yrs): monitor closely for weight loss, kidney screening, and dental care.",
        )

    return LifeStageResult(
        stage="geriatric",
        label="Geriatric",
        age_months=age_months,
        is_senior=True,
        default_meals_per_day=3,
        recommended_wellness_months=6,
        daily_exercise_target_minutes=None,
        guidance_note="Geriatric cat (15+ yrs): semi-annual vet exams, low-entry litter boxes, and hydration/weight tracking.",
    )
