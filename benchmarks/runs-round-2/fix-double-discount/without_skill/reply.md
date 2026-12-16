Fixed. The bug was in `Cart.total()` in `cart.py`. `subtotal()` already subtracts the coupon discount, but `total()` then subtracted `discount()` a second time when a coupon was set.

I removed that second subtraction, so `total()` is now `subtotal() + shipping() + tax()`. Shipping and tax were already computed from the discounted subtotal, so they didn't need changes.

All 4 tests in `test_cart.py` pass. I didn't add new tests.
