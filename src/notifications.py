from payments import process_payment


def send_receipt(email: str, card_number: str, amount_cents: int) -> str:
    payment = process_payment(card_number, amount_cents)
    if payment["status"] != "approved":
        return f"Receipt not sent to {email}: {payment['reason']}"

    return f"Receipt sent to {email} for {payment['amount_cents']} cents"
