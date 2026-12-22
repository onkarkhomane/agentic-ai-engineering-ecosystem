from decimal import Decimal

from sample_app.shopkart.pricing import line_total


def test_quantity_boundary_applies_bulk_discount():
    """A quantity at the threshold receives the documented five-percent discount."""
    assert line_total(10, Decimal("100")) == Decimal("950")
