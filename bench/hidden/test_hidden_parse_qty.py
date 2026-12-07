import unittest
from shopkit.pricing import parse_qty


class T(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(parse_qty("3"), 3)
        self.assertEqual(parse_qty("  12 "), 12)

    def test_bad(self):
        for bad in ["0", "-2", "abc", "", "2.5", None]:
            with self.assertRaises((ValueError, TypeError), msg=repr(bad)):
                parse_qty(bad)


if __name__ == "__main__":
    unittest.main()
