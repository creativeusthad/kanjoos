"""Shopping cart and checkout totals for the storefront."""

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, List, Optional

TAX_RATE = Decimal("0.05")
FREE_SHIPPING_OVER = Decimal("200.00")
FLAT_SHIPPING = Decimal("15.00")


def money(value) -> Decimal:
    return Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


@dataclass
class Item:
    sku: str
    name: str
    unit_price: Decimal
    qty: int = 1

    @property
    def line_total(self) -> Decimal:
        return money(self.unit_price * self.qty)


@dataclass
class Coupon:
    code: str
    percent_off: Decimal = Decimal("0")
    amount_off: Decimal = Decimal("0")
    min_spend: Decimal = Decimal("0")

    def discount_for(self, amount: Decimal) -> Decimal:
        if amount < self.min_spend:
            return Decimal("0")
        discount = amount * self.percent_off / Decimal("100") + self.amount_off
        return money(min(discount, amount))


COUPONS: Dict[str, Coupon] = {
    "WELCOME10": Coupon("WELCOME10", percent_off=Decimal("10")),
    "SAVE25": Coupon("SAVE25", amount_off=Decimal("25"), min_spend=Decimal("100")),
    "EID20": Coupon("EID20", percent_off=Decimal("20"), min_spend=Decimal("50")),
}


@dataclass
class Cart:
    items: List[Item] = field(default_factory=list)
    coupon: Optional[Coupon] = None

    def add(self, sku: str, name: str, unit_price, qty: int = 1) -> None:
        for item in self.items:
            if item.sku == sku:
                item.qty += qty
                return
        self.items.append(Item(sku, name, money(unit_price), qty))

    def remove(self, sku: str) -> None:
        self.items = [i for i in self.items if i.sku != sku]

    def apply_coupon(self, code: str) -> bool:
        coupon = COUPONS.get(code.strip().upper())
        if coupon is None:
            return False
        self.coupon = coupon
        return True

    def gross(self) -> Decimal:
        return money(sum((i.line_total for i in self.items), Decimal("0")))

    def discount(self) -> Decimal:
        if not self.coupon:
            return Decimal("0")
        return self.coupon.discount_for(self.gross())

    def subtotal(self) -> Decimal:
        """Gross minus the coupon discount."""
        return money(self.gross() - self.discount())

    def shipping(self) -> Decimal:
        if not self.items:
            return Decimal("0")
        return Decimal("0") if self.subtotal() >= FREE_SHIPPING_OVER else FLAT_SHIPPING

    def tax(self) -> Decimal:
        return money(self.subtotal() * TAX_RATE)

    def total(self) -> Decimal:
        amount = self.subtotal()
        if self.coupon:
            amount -= self.discount()
        return money(amount + self.shipping() + self.tax())

    def summary(self) -> Dict[str, str]:
        return {
            "gross": str(self.gross()),
            "discount": str(self.discount()),
            "subtotal": str(self.subtotal()),
            "shipping": str(self.shipping()),
            "tax": str(self.tax()),
            "total": str(self.total()),
        }


def receipt_lines(cart: Cart) -> List[str]:
    lines = []
    for item in cart.items:
        lines.append("{:<24} x{:<3} {:>10}".format(item.name[:24], item.qty, str(item.line_total)))
    s = cart.summary()
    lines.append("-" * 40)
    for key in ("gross", "discount", "subtotal", "shipping", "tax", "total"):
        lines.append("{:<28} {:>11}".format(key.title(), s[key]))
    return lines
