from validation import validate_card


def process_payment(card_number: str, amount_cents: int) -> dict:
    if not validate_card(card_number):
        return {"status": "declined", "reason": "invalid_card"}

    return {"status": "approved", "amount_cents": amount_cents}
