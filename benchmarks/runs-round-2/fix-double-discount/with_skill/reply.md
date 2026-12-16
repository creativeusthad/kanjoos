Fixed. `Cart.total()` in `cart.py` subtracted the coupon discount a second time, because `subtotal()` already has it taken off. I removed that extra subtraction:

```python
def total(self) -> Decimal:
    # subtotal() already has the coupon discount applied.
    return money(self.subtotal() + self.shipping() + self.tax())
```

All 4 tests in `test_cart.py` pass. Shipping and tax already used the discounted subtotal, so they didn't need changes.
