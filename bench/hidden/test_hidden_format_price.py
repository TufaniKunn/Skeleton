import unittest
from shopkit.pricing import format_price


class T(unittest.TestCase):
    def test(self):
        self.assertEqual(format_price(1234.5), "$1,234.50")
        self.assertEqual(format_price(0), "$0.00")
        self.assertEqual(format_price(1000000), "$1,000,000.00")
        self.assertEqual(format_price(-5), "-$5.00")


if __name__ == "__main__":
    unittest.main()
