def validate_card(card_number: str) -> bool:
    normalized = card_number.replace(" ", "").replace("-", "")
    return normalized.isdigit() and len(normalized) in {15, 16}
