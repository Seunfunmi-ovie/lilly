from datetime import date, timedelta

from app.core.life_stage import compute_life_stage


def test_dog_life_stages_size_adjusted():
    today = date(2026, 11, 25)

    # Giant breed enters senior earlier (~6.5 years = 78 months)
    giant_7yr = compute_life_stage("dog", today - timedelta(days=int(7 * 365.25)), size_category="giant", as_of=today)
    toy_7yr = compute_life_stage("dog", today - timedelta(days=int(7 * 365.25)), size_category="toy", as_of=today)
    assert giant_7yr.stage == "senior"
    assert giant_7yr.is_senior is True
    assert toy_7yr.stage == "mature_adult"
    assert toy_7yr.is_senior is False

    # Puppy stage has 3-4 default meals
    puppy = compute_life_stage("dog", today - timedelta(days=90), size_category="large", as_of=today)
    assert puppy.stage == "puppy"
    assert puppy.default_meals_per_day == 4

    # Young adult & geriatric exist (5 stages total)
    young = compute_life_stage("dog", today - timedelta(days=int(2 * 365.25)), size_category="medium", as_of=today)
    geriatric = compute_life_stage("dog", today - timedelta(days=int(13 * 365.25)), size_category="medium", as_of=today)
    assert young.stage == "young_adult"
    assert geriatric.stage == "geriatric"


def test_cat_six_life_stages_and_senior_at_ten():
    today = date(2026, 11, 25)

    stages = []
    for years in (0.4, 2, 5, 8, 11, 16):
        dob = today - timedelta(days=int(years * 365.25))
        stages.append(compute_life_stage("cat", dob, as_of=today).stage)

    assert stages == ["kitten", "junior", "prime", "mature", "senior", "geriatric"]
