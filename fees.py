def calculate_fee(amount_cents: int) -> int:
    """Return 3% in cents, rounded half up, with a USD 2 minimum."""
    percentage_fee = (amount_cents * 3 + 50) // 100
    return max(200, percentage_fee)
