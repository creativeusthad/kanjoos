Fixed. `Cart.total()` in cart.py subtracted the coupon discount a second time, because `subtotal()` already has it taken off.

```diff
     def total(self) -> Decimal:
-        amount = self.subtotal()
-        if self.coupon:
-            amount -= self.discount()
-        return money(amount + self.shipping() + self.tax())
+        return money(self.subtotal() + self.shipping() + self.tax())
```

All 4 tests in test_cart.py pass. Orders placed with a coupon were undercharged, so you may want to check recent ones.
