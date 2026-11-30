"""Automated tests for python_project.py  (run:  python test_project.py)

Team Members:
  Kavya Bhardwaj (S26CSEU3237)
  Shubham Kumar (S26CSEU3234)
  Garvit Malik (S26CSEU3235)
"""
import os
import tempfile
import unittest
from unittest.mock import patch

import python_project as p

C1, C2 = p.CATEGORIES[0], p.CATEGORIES[3]


def sample_ledger():
    return [
        {"Type": "Income", "Category": "General", "Amount": 5000.0, "Date": "2026-10-01"},
        {"Type": "Expense", "Category": C1, "Amount": 1000.0, "Date": "2026-10-05"},
        {"Type": "Expense", "Category": C2, "Amount": 500.0, "Date": "2026-10-09"},
        {"Type": "Expense", "Category": C1, "Amount": 200.0, "Date": "2026-11-02"},
    ]


class TestCalculations(unittest.TestCase):
    def test_category_total(self):
        self.assertEqual(p.calculate_category_total(C1, sample_ledger()), 1200.0)

    def test_category_total_by_month(self):
        self.assertEqual(p.calculate_category_total(C1, sample_ledger(), "2026-10"), 1000.0)

    def test_totals(self):
        self.assertEqual(p.get_totals(sample_ledger()), (5000.0, 1700.0, 3300.0))

    def test_empty_ledger(self):
        self.assertEqual(p.get_totals([]), (0, 0, 0))

    def test_ranking_order(self):
        r = p.rank_categories(sample_ledger())
        self.assertEqual(r[0], (C1, 1200.0))
        self.assertEqual(r[1], (C2, 500.0))

    def test_months_unique_sorted(self):
        self.assertEqual(p.get_months(sample_ledger()), ["2026-10", "2026-11"])

    def test_monthly_summary(self):
        s = p.monthly_summary("2026-10", sample_ledger())
        self.assertEqual((s["income"], s["expense"], s["balance"]), (5000.0, 1500.0, 3500.0))
        self.assertEqual(s["top"][0], C1)

    def test_monthly_summary_no_expense(self):
        self.assertIsNone(p.monthly_summary("2025-01", sample_ledger())["top"])


class TestStatusRules(unittest.TestCase):
    def test_safe(self):
        self.assertEqual(p.get_status(500, 1000), "SAFE")

    def test_warning_boundary(self):
        self.assertEqual(p.get_status(800, 1000), "WARNING")

    def test_critical_boundary(self):
        self.assertEqual(p.get_status(1000, 1000), "CRITICAL")

    def test_unconfigured(self):
        self.assertEqual(p.get_status(100, 0), "Unconfigured")


class TestSuggestions(unittest.TestCase):
    def test_no_expenses(self):
        self.assertIn("No expenses", p.generate_suggestions([], {})[0])

    def test_over_budget_detected(self):
        budgets = {c: 0.0 for c in p.CATEGORIES}
        budgets[C1] = 1000.0
        tips = " ".join(p.generate_suggestions(sample_ledger(), budgets))
        self.assertIn("over budget", tips)

    def test_negative_balance(self):
        led = [{"Type": "Income", "Category": "General", "Amount": 100.0, "Date": "2026-10-01"},
               {"Type": "Expense", "Category": C1, "Amount": 500.0, "Date": "2026-10-02"}]
        budgets = {c: 10000.0 for c in p.CATEGORIES}
        tips = " ".join(p.generate_suggestions(led, budgets))
        self.assertIn("higher than income", tips)


class TestValidation(unittest.TestCase):
    def test_dates(self):
        self.assertTrue(p.is_valid_date("2026-11-30"))
        self.assertFalse(p.is_valid_date("2026-02-30"))
        self.assertFalse(p.is_valid_date("hello"))

    def test_months(self):
        self.assertTrue(p.is_valid_month("2026-11"))
        self.assertFalse(p.is_valid_month("2026-13"))

    def test_amount_retries_until_valid(self):
        with patch("builtins.input", side_effect=["abc", "-5", "0", "250"]):
            self.assertEqual(p.read_positive_amount("x"), 250.0)

    def test_category_menu_retries(self):
        with patch("builtins.input", side_effect=["9", "x", "2"]):
            self.assertEqual(p.choose_category(), p.CATEGORIES[1])


class TestFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.old = (p.DATABASE_FILE, p.BUDGET_FILE)
        p.DATABASE_FILE = os.path.join(self.tmp, "e.csv")
        p.BUDGET_FILE = os.path.join(self.tmp, "b.csv")

    def tearDown(self):
        p.DATABASE_FILE, p.BUDGET_FILE = self.old

    def test_creates_file_when_missing(self):
        p.load_data()
        self.assertTrue(os.path.exists(p.DATABASE_FILE))
        self.assertEqual(p.transaction_ledger, [])

    def test_save_and_reload(self):
        p.load_data()
        p.save_transaction_to_disk("Expense", C1, 99.5, "2026-11-01")
        p.load_data()
        self.assertEqual(p.transaction_ledger[0]["Amount"], 99.5)

    def test_corrupt_row_skipped(self):
        with open(p.DATABASE_FILE, "w") as f:
            f.write("Type,Category,Amount,Date\nExpense,%s,abc,2026-11-01\nExpense,%s,10,2026-11-01\n" % (C1, C1))
        p.load_data()
        self.assertEqual(len(p.transaction_ledger), 1)

    def test_legacy_file_without_date(self):
        with open(p.DATABASE_FILE, "w") as f:
            f.write("Type,Category,Amount\nExpense,CSET101 (Python),700.0\n")
        p.load_data()
        self.assertEqual(p.transaction_ledger[0]["Category"], C1)
        self.assertEqual(p.transaction_ledger[0]["Date"], "")

    def test_budget_roundtrip(self):
        p.budget_profile[C1] = 1234.0
        p.save_budget()
        p.budget_profile[C1] = 0.0
        self.assertTrue(p.load_budget())
        self.assertEqual(p.budget_profile[C1], 1234.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
