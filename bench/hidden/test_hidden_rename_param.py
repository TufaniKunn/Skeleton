import inspect
import unittest
from shopkit.pricing import apply_discount
from shopkit.cart import Cart


class T(unittest.TestCase):
    def test(self):
        self.assertEqual(list(inspect.signature(apply_discount).parameters), ["amount", "pct"])
        apply_discount(100, pct=0)
        c = Cart()
        c.add("apple", 10.0, 1)
        c.total(discount_percent=0)


if __name__ == "__main__":
    unittest.main()
