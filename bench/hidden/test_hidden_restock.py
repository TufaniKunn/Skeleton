import unittest
from shopkit import inventory


class T(unittest.TestCase):
    def test_ok(self):
        before = inventory.restock("plum", 2) - 2
        self.assertEqual(inventory.restock("plum", 3), before + 5)

    def test_bad(self):
        for bad in [0, -1, 2.5, "3", None]:
            with self.assertRaises((ValueError, TypeError), msg=repr(bad)):
                inventory.restock("apple", bad)


if __name__ == "__main__":
    unittest.main()
