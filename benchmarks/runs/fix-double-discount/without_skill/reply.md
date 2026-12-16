Fixed. The double discount was in `Cart.total()` in `cart.py`. `subtotal()` already subtracts the coupon, but `total()` then subtracted `discount()` a second time. I removed that extra subtraction, so `total()` is now `subtotal() + shipping() + tax()`.

`test_cart.py` passes, including the percent and fixed-amount coupon cases. For example, WELCOME10 on a 100.00 cart now totals 109.50.

The discount shown on the receipt, the shipping threshold and the tax were already correct, because they use `subtotal()`. Only the final total was wrong. Any orders already placed with a coupon were undercharged by the discount amount, so you may want to check those.
