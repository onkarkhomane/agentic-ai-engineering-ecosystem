from datetime import date

from coupon import Coupon


def test_coupon_is_valid_on_expiry_date():
    """The expiry boundary is inclusive."""
    coupon = Coupon("SAVE10", date(2026, 12, 21))
    assert coupon.is_valid(date(2026, 12, 21)) is True


def test_coupon_is_invalid_after_expiry():
    """A coupon stops working on the day after expiry."""
    coupon = Coupon("SAVE10", date(2026, 12, 20))
    assert coupon.is_valid(date(2026, 12, 21)) is False


def test_empty_coupon_code_is_rejected():
    """Construction rejects a coupon without a code."""
    try:
        Coupon("", date(2026, 12, 21))
    except ValueError:
        return
    assert False, "empty coupon code should be rejected"
