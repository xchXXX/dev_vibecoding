import unittest

from inventory import add_stock, new_record, take_stock


class InventoryTest(unittest.TestCase):
    def test_new_record_rejects_negative_stock(self):
        with self.assertRaises(ValueError):
            new_record("sku-1", -1)

    def test_add_stock(self):
        record = add_stock(new_record("sku-1"), 5)
        self.assertEqual(record["on_hand"], 5)

    def test_take_stock(self):
        record = new_record("sku-1", 5)
        take_stock(record, 2)
        self.assertEqual(record["on_hand"], 3)

    def test_take_stock_rejects_oversell(self):
        record = new_record("sku-1", 5)
        with self.assertRaises(ValueError):
            take_stock(record, 6)


if __name__ == "__main__":
    unittest.main()
