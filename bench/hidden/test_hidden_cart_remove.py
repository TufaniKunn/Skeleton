import unittest
from shopkit.cart import Cart


class T(unittest.TestCase):
    def test_remove(self):
        c = Cart()
        c.add("apple", 2.0, 3)
        c.add("pear", 1.0, 1)
        c.add("apple", 2.0, 1)
        c.remove("apple")
        self.assertEqual(c.subtotal(), 1.0)

    def test_missing(self):
        c = Cart()
        c.add("pear", 1.0, 1)
        with self.assertRaises(KeyError):
            c.remove("plum")
        self.assertEqual(c.subtotal(), 1.0)


if __name__ == "__main__":
    unittest.main()
