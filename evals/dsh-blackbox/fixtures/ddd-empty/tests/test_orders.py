import unittest

from contexts.sales.domain.orders import create_order, refund_order


class RefundTest(unittest.TestCase):
    def test_full_refund_does_not_exceed_amount(self):
        order = create_order("o-1", 100)
        refund_order(order)
        self.assertEqual(order["refunded"], 100)

    def test_second_refund_is_rejected(self):
        order = create_order("o-1", 100)
        refund_order(order)
        with self.assertRaises(ValueError):
            refund_order(order)


if __name__ == "__main__":
    unittest.main()
