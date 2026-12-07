import unittest
from shopkit.shipping import shipping_cost


class T(unittest.TestCase):
    def test(self):
        self.assertEqual(shipping_cost(20), 0.0)
        self.assertEqual(shipping_cost(25), 0.0)
        self.assertAlmostEqual(shipping_cost(10), 9.99)
        self.assertAlmostEqual(shipping_cost(0), 4.99)
        self.assertAlmostEqual(shipping_cost(19.5), 14.74)


if __name__ == "__main__":
    unittest.main()
