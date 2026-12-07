import unittest
from shopkit.pricing import bulk_discount


class T(unittest.TestCase):
    def test(self):
        for qty, pct in [(1, 0), (9, 0), (10, 5), (49, 5), (50, 10), (500, 10)]:
            self.assertEqual(bulk_discount(qty), pct, qty)


if __name__ == "__main__":
    unittest.main()
