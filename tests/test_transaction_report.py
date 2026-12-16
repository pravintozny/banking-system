import unittest
from decimal import Decimal

from bank.transaction_report import ReportTransaction, build_transaction_report


class TransactionReportTests(unittest.TestCase):
    def setUp(self):
        self.txns = [
            ReportTransaction("T2", "WITHDRAWAL", Decimal("-40.00"), "A1", "2026-02-01"),
            ReportTransaction("T1", "DEPOSIT", Decimal("100.00"), "A1", "2026-01-01"),
            ReportTransaction("T3", "DEPOSIT", Decimal("25.50"), "B2", "2026-03-01"),
        ]

    def test_sorted_and_totals(self):
        r = build_transaction_report("C1", "Ann", self.txns)
        self.assertEqual([t.reference for t in r.transactions], ["T1", "T2", "T3"])
        self.assertEqual(r.total_credits, Decimal("125.50"))
        self.assertEqual(r.total_debits, Decimal("40.00"))
        self.assertEqual(r.net, Decimal("85.50"))

    def test_filters(self):
        r = build_transaction_report("C1", "Ann", self.txns, account_id="A1")
        self.assertEqual(len(r.transactions), 2)
        r = build_transaction_report("C1", "Ann", self.txns, start="2026-02-01", end="2026-02-28")
        self.assertEqual([t.reference for t in r.transactions], ["T2"])

    def test_render(self):
        out = build_transaction_report("C1", "Ann", self.txns).render()
        self.assertIn("Transaction Report: C1 (Ann)", out)
        self.assertIn("Net: 85.50", out)

    def test_empty(self):
        r = build_transaction_report("C1", "Ann", [])
        self.assertEqual(r.net, Decimal("0"))

    def test_validation(self):
        with self.assertRaises(ValueError):
            build_transaction_report("", "Ann", [])
        with self.assertRaises(ValueError):
            build_transaction_report("C1", "Ann", [], start="2026-02-01", end="2026-01-01")


if __name__ == "__main__":
    unittest.main()
