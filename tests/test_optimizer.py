"""Tests for optimizer.py. Pure maths: no internet, no database, no Gemini."""
from optimizer import optimise_grams

# Same four products as the demo at the bottom of optimizer.py
PRODUCTS = [
    {"product_name": "Extra Lean Beef Mince", "price_per_100g": 1.8, "kcal": 129.3, "protein_g": 22.9},
    {"product_name": "Brushed Potatoes", "price_per_100g": 0.275, "kcal": 57.8, "protein_g": 2.3},
    {"product_name": "Broccoli", "price_per_100g": 0.25, "kcal": 32.0, "protein_g": 4.0},
    {"product_name": "Carrots", "price_per_100g": 0.133, "kcal": 34.7, "protein_g": 0.6},
]
SUGGESTED = [150, 200, 100, 80]


def totals(grams, key):
    return sum(p[key] * g / 100 for p, g in zip(PRODUCTS, grams))


def test_reachable_targets_return_grams_that_meet_them():
    result = optimise_grams(PRODUCTS, SUGGESTED, min_protein_g=50, max_kcal=600, max_budget_aud=6)

    assert result.grams is not None
    assert len(result.grams) == len(PRODUCTS)
    # Grams are rounded to whole numbers, so allow a tiny tolerance
    assert totals(result.grams, "protein_g") >= 50 - 1
    assert totals(result.grams, "kcal") <= 600 + 1
    assert totals(result.grams, "price_per_100g") <= 6 + 0.05


def test_portions_stay_within_50_to_150_percent_of_suggestion():
    result = optimise_grams(PRODUCTS, SUGGESTED, min_protein_g=50, max_kcal=600, max_budget_aud=6)

    for grams, suggested in zip(result.grams, SUGGESTED):
        assert suggested * 0.5 - 1 <= grams <= suggested * 1.5 + 1


def test_targets_that_only_fail_together_report_a_conflict():
    # Each target is reachable alone, but 50 g protein needs more beef than $2 buys
    result = optimise_grams(PRODUCTS, SUGGESTED, min_protein_g=50, max_kcal=600, max_budget_aud=2)

    assert result.grams is None
    # Check only the stable start of the message, not its exact wording
    assert any(reason.startswith("targets conflict") for reason in result.unmet_targets)


def test_unreachable_protein_is_named_as_the_reason():
    # Even every portion at 150% only reaches about 65 g protein
    result = optimise_grams(PRODUCTS, SUGGESTED, min_protein_g=80, max_kcal=600, max_budget_aud=6)

    assert result.grams is None
    assert any(reason.startswith("protein") for reason in result.unmet_targets)
