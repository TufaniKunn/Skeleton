import os
import unittest
from shopkit.orders import load_orders


class T(unittest.TestCase):
    def test(self):
        got = load_orders(os.path.join("data", "orders.json"))
        self.assertEqual(len(got), 88)
        self.assertTrue(all(o["status"] == "failed" for o in got))


if __name__ == "__main__":
    unittest.main()
