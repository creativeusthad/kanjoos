from decimal import Decimal

from cart import Cart


def make_cart():
    cart = Cart()
    cart.add("TSHIRT", "Cotton T-shirt", "40.00", 2)
    cart.add("CAP", "Cap", "20.00", 1)
    return cart


def test_total_without_coupon():
    cart = make_cart()
    # gross 100, shipping 15, tax 5
    assert cart.total() == Decimal("120.00")


def test_percent_coupon_applied_once():
    cart = make_cart()
    assert cart.apply_coupon("welcome10")
    # gross 100, discount 10, subtotal 90, shipping 15, tax 4.50
    assert cart.discount() == Decimal("10.00")
    assert cart.total() == Decimal("109.50")


def test_amount_coupon_applied_once():
    cart = make_cart()
    cart.add("JACKET", "Jacket", "150.00")
    assert cart.apply_coupon("SAVE25")
    # gross 250, discount 25, subtotal 225, free shipping, tax 11.25
    assert cart.total() == Decimal("236.25")


def test_unknown_coupon_rejected():
    cart = make_cart()
    assert not cart.apply_coupon("NOPE")
    assert cart.total() == Decimal("120.00")
