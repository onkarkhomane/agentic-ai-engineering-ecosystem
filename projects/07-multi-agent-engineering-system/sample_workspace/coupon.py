from datetime import date

class Coupon:
    """Coupon value object with a code and expiry date."""

    def __init__(self, code: str, expires_on: date):
        """Create a coupon, rejecting an empty code."""
        if not code:
            raise ValueError("coupon code must be present")
        self.code = code
        self.expires_on = expires_on

    def is_valid(self, today: date) -> bool:
        """Treat the expiry date itself as a valid day."""
        return today <= self.expires_on
