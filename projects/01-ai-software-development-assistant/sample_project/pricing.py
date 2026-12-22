def line_total(item):
    """Return the total for one line item before tax."""
    return item["unit_price"] * item["quantity"]
