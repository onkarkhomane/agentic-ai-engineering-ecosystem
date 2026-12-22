from shopkart.pricing import line_total

def cart_total(items):
    """Add the discounted line totals for all items in a cart."""
    return sum((line_total(item.quantity, item.unit_price) for item in items), 0)
