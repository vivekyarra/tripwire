def validate_card(card_number: str) -> dict:
    normalized = card_number.replace(" ", "").replace("-", "")
    is_valid = normalized.isdigit() and len(normalized) == 16
    return {
        "valid": is_valid,
        "network": "visa" if normalized.startswith("4") else "unknown",
    }
