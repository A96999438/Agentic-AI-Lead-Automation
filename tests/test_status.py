
import pytest

from services.status_service import validate_status_transition


def test_new_to_contacting():
    assert validate_status_transition(
        "New", "Contacting"
    ) is True


def test_contacting_to_follow_up():
    assert validate_status_transition(
        "Contacting", "Follow-up"
    ) is True


def test_new_to_human_review():
    assert validate_status_transition(
        "New", "Human Review"
    ) is True


def test_contacting_to_opted_out():
    assert validate_status_transition(
        "Contacting", "Opted Out"
    ) is True


def test_human_review_cannot_automatically_return_to_contacting():
    with pytest.raises(ValueError):
        validate_status_transition(
            "Human Review", "Contacting"
        )


def test_opted_out_cannot_return_to_contacting():
    with pytest.raises(ValueError):
        validate_status_transition(
            "Opted Out", "Contacting"
        )


def test_unknown_status_is_rejected():
    with pytest.raises(ValueError):
        validate_status_transition(
            "Unknown", "Contacting"
        )
