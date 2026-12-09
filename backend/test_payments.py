from datetime import date
import pytest
from fastapi import HTTPException
from payments import CardDetails, charge_test_card, check_expiry, passes_luhn


def card(**changes):
    details = {"name_on_card": "Test Buyer", "number": "4242424242424242", "expiry": "12/30", "cvc": "123"}
    details.update(changes)
    return CardDetails(**details)


def error_code(details):
    with pytest.raises(HTTPException) as error:
        charge_test_card(details)
    return error.value.status_code


def test_luhn_check():
    assert passes_luhn("4242424242424242")
    assert not passes_luhn("4242424242424241")


def test_test_visa_is_approved():
    result = charge_test_card(card(number="4242 4242 4242 4242"))
    assert result["card_brand"] == "Visa"
    assert result["card_last4"] == "4242"


def test_declined_cards():
    assert error_code(card(number="4000000000000002")) == 402
    assert error_code(card(number="4000000000009995")) == 402


def test_only_test_cards_are_accepted():
    assert error_code(card(number="4111111111111111")) == 422


def test_bad_card_details():
    assert error_code(card(number="1234")) == 422
    assert error_code(card(cvc="12")) == 422
    assert error_code(card(name_on_card=" ")) == 422
    assert error_code(card(expiry="13/30")) == 422


def test_expired_card():
    with pytest.raises(HTTPException):
        check_expiry("01/26", today=date(2026, 12, 5))
    check_expiry("12/26", today=date(2026, 12, 5))
