import secrets
from datetime import date
from fastapi import HTTPException
from pydantic import BaseModel

TEST_CARDS = {
    "4242424242424242": ("Visa", "approved"),
    "5555555555554444": ("Mastercard", "approved"),
    "4000000000000002": ("Visa", "declined"),
    "4000000000009995": ("Visa", "insufficient_funds"),
}

DECLINE_MESSAGES = {
    "declined": "Your card was declined. Try another card.",
    "insufficient_funds": "Your card has insufficient funds. Try another card.",
}


class CardDetails(BaseModel):
    name_on_card: str
    number: str
    expiry: str
    cvc: str


def passes_luhn(number):
    total = 0
    for position, digit in enumerate(reversed(number)):
        value = int(digit)
        if position % 2 == 1:
            value = value * 2
            if value > 9:
                value = value - 9
        total = total + value
    return total % 10 == 0


def check_expiry(expiry, today=None):
    today = today or date.today()
    parts = expiry.strip().split("/")
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        raise HTTPException(status_code=422, detail="Expiry date must look like MM/YY")

    month = int(parts[0])
    year = 2000 + int(parts[1]) if len(parts[1]) == 2 else int(parts[1])
    if month < 1 or month > 12:
        raise HTTPException(status_code=422, detail="Expiry month must be between 01 and 12")
    if (year, month) < (today.year, today.month):
        raise HTTPException(status_code=422, detail="This card has expired")


def charge_test_card(card):
    if not card.name_on_card.strip():
        raise HTTPException(status_code=422, detail="Please enter the name on the card")

    number = card.number.replace(" ", "").replace("-", "")
    if not number.isdigit() or len(number) < 13 or len(number) > 19 or not passes_luhn(number):
        raise HTTPException(status_code=422, detail="Card number is not valid")

    check_expiry(card.expiry)

    if not card.cvc.isdigit() or len(card.cvc) not in (3, 4):
        raise HTTPException(status_code=422, detail="CVC must be 3 or 4 digits")

    if number not in TEST_CARDS:
        raise HTTPException(status_code=422, detail="This is a test checkout. Please use one of the test card numbers shown.")

    brand, result = TEST_CARDS[number]
    if result != "approved":
        raise HTTPException(status_code=402, detail=DECLINE_MESSAGES[result])

    return {
        "card_brand": brand,
        "card_last4": number[-4:],
        "reference": "PAY-" + secrets.token_hex(4).upper(),
    }
