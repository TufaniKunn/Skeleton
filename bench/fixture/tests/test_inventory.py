import unittest

from shopkit import inventory
from shopkit.legacy import low_stock


class InventoryTest(unittest.TestCase):
    def test_in_stock(self):
        self.assertTrue(inventory.in_stock("apple"))
        self.assertFalse(inventory.in_stock("pear"))

    def test_low_stock(self):
        self.assertFalse(low_stock("apple"))


if __name__ == "__main__":
    unittest.main()
