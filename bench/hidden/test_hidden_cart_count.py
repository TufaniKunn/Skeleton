import unittest
from shopkit.cart import Cart


class T(unittest.TestCase):
    def test(self):
        c = Cart()
        self.assertEqual(c.count(), 0)
        c.add("apple", 2.0, 3)
        c.add("pear", 1.0)
        self.assertEqual(c.count(), 4)


if __name__ == "__main__":
    unittest.main()
