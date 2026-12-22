from decimal import Decimal

def line_total(quantity: int, unit_price: Decimal) -> Decimal:
    """Reject invalid quantities and apply the sample bulk discount."""
    if quantity <= 0:
        raise ValueError("quantity must be positive")
    discount = Decimal("0.05") if quantity >= 10 else Decimal("0")
    return unit_price * quantity * (Decimal("1") - discount)
