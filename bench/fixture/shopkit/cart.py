"""Shopping cart."""
from shopkit.pricing import apply_discount


class Cart:
    def __init__(self):
        self.items = []  # list of (name, unit_price, qty)

    def add(self, name, unit_price, qty=1):
        self.items.append((name, unit_price, qty))

    def subtotal(self):
        return sum(price * qty for _, price, qty in self.items)

    def total(self, discount_percent=0):
        return round(apply_discount(self.subtotal(), discount_percent), 2)
