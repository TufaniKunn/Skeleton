import unittest

from shopkit.cart import Cart


class CartTest(unittest.TestCase):
    def test_subtotal(self):
        c = Cart()
        c.add("apple", 2.0, 3)
        self.assertEqual(c.subtotal(), 6.0)

    def test_discount(self):
        c = Cart()
        c.add("apple", 50.0, 3)
        self.assertEqual(c.total(discount_percent=10), 135.0)


if __name__ == "__main__":
    unittest.main()
