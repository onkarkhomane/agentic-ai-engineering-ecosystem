from shopkart.cart import cart_total

def checkout(items):
    """Return the cart total used by the checkout flow."""
    return cart_total(items)
