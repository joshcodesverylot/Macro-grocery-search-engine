"""Tests for models.py: the API rejects bad input before any work is done."""
import pytest
from pydantic import ValidationError

from models import DraftItem, MealDraft, MealRequest


def valid_request(**overrides):
    body = {"meal_type": "dinner", "min_protein_g": 40, "max_kcal": 700, "max_budget_aud": 10}
    body.update(overrides)
    return MealRequest(**body)


def test_valid_request_gets_defaults():
    request = valid_request()
    assert request.mode == "cook"
    assert request.dairy_free is False
    assert request.exclude_ids == []


def test_min_kcal_must_be_below_max_kcal():
    with pytest.raises(ValidationError):
        valid_request(min_kcal=800, max_kcal=700)


def test_protein_target_must_be_positive():
    with pytest.raises(ValidationError):
        valid_request(min_protein_g=0)


def test_unknown_meal_type_is_rejected():
    with pytest.raises(ValidationError):
        valid_request(meal_type="brunch")


def test_gemini_draft_needs_at_least_three_items():
    two_items = [DraftItem(product_id="a", suggested_grams=100), DraftItem(product_id="b", suggested_grams=100)]
    with pytest.raises(ValidationError):
        MealDraft(title="Too small", items=two_items, steps=["Eat"])
