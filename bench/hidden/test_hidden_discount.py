import unittest
from shopkit.pricing import apply_discount


class T(unittest.TestCase):
    def test(self):
        self.assertAlmostEqual(apply_discount(200, 25), 150)
        self.assertAlmostEqual(apply_discount(80, 0), 80)
        self.assertAlmostEqual(apply_discount(10, 100), 0)


if __name__ == "__main__":
    unittest.main()
