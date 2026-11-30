"""
Personal Expense and Budget Analyzer - Semester 1 Edition (FINAL - Milestone 2)
Course : Computational Thinking and Programming (2026CSAE100)

Modules
  1. Profile & Budget Configurator  (saved permanently in budget.csv)
  2. Transaction Tracking Ledger    (expenses.csv, with dates)
  3. Persistent CSV File I/O Engine
  4. Rule-Based Allocation Monitor  (budget alerts)
  5. Analytics Engine               (monthly summary, ranking, suggestions)
  6. Text-based visualisation and automatic report generation

Team Members:
  Kavya Bhardwaj (S26CSEU3237)
  Shubham Kumar (S26CSEU3234)
  Garvit Malik (S26CSEU3235)
"""
import csv
import os
from datetime import datetime, date

# ----------------------------------------------------------------------------
# Configuration constants
# ----------------------------------------------------------------------------
DATABASE_FILE = "expenses.csv"
BUDGET_FILE = "budget.csv"
REPORT_FILE = "budget_report.txt"
LEDGER_HEADER = ["Type", "Category", "Amount", "Date"]

CATEGORIES = [
    "2026CSAE100 (Python)",      # Labs, manuals, programming booklets
    "2026MATHS102 (Calculus)",   # Scientific calculators, textbook reference sheets
    "2026PHYS157 (Physics)",     # Lab files, components, protection gear
    "Hostel & Mess Pool",        # Tuck shop, cafeteria, late-night delivery
    "Transport & Laundry",       # Shuttle charges, laundry coupons
]

# Old Milestone-1 data used a different label; map it to the current one.
LEGACY_ALIASES = {"CSET101 (Python)": "2026CSAE100 (Python)"}

WARNING_RATIO = 0.80      # 80 % of the budget -> warning
CRITICAL_RATIO = 1.00     # 100 % of the budget -> critical
DOMINANT_SHARE = 0.40     # one category taking > 40 % of spending -> suggestion
LOW_BALANCE_RATIO = 0.20  # balance below 20 % of income -> suggestion

# ----------------------------------------------------------------------------
# Global data structures
# ----------------------------------------------------------------------------
budget_profile = {cat: 0.0 for cat in CATEGORIES}   # dictionary: category -> limit
transaction_ledger = []                              # list of dictionaries


# ============================================================================
# MODULE 3 : FILE I/O
# ============================================================================
def normalise_category(name):
    """Return the current category name for an (possibly old) label."""
    return LEGACY_ALIASES.get(name, name)


def load_data():
    """Load the ledger from expenses.csv. Creates the file if missing.

    Old rows that have no Date column are kept with an empty date.
    Rows with a bad amount are skipped instead of crashing the program.
    """
    global transaction_ledger
    transaction_ledger = []

    if not os.path.exists(DATABASE_FILE):
        try:
            with open(DATABASE_FILE, "w", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow(LEDGER_HEADER)
        except IOError:
            print("[ERROR] Could not create the expense database file.")
        return

    try:
        with open(DATABASE_FILE, "r", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    transaction_ledger.append({
                        "Type": row["Type"].strip(),
                        "Category": normalise_category(row["Category"].strip()),
                        "Amount": float(row["Amount"]),
                        "Date": (row.get("Date") or "").strip(),
                    })
                except (ValueError, TypeError, KeyError, AttributeError):
                    continue          # skip corrupted row
    except IOError:
        print("[ERROR] Expense database is locked or unreadable.")


def rewrite_ledger_file():
    """Rewrite the whole ledger (used once after loading old-format data)."""
    try:
        with open(DATABASE_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(LEDGER_HEADER)
            for t in transaction_ledger:
                writer.writerow([t["Type"], t["Category"], t["Amount"], t["Date"]])
    except IOError:
        print("[ERROR] Could not update the expense database.")


def save_transaction_to_disk(type_tag, category_tag, amount, date_tag):
    """Append one transaction to expenses.csv."""
    try:
        with open(DATABASE_FILE, "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([type_tag, category_tag, amount, date_tag])
    except IOError:
        print("[ERROR] Failed to write the record to storage.")


def load_budget():
    """Load saved budget limits from budget.csv. Returns True if loaded."""
    if not os.path.exists(BUDGET_FILE):
        return False
    try:
        with open(BUDGET_FILE, "r", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cat = normalise_category(row["Category"].strip())
                if cat in budget_profile:
                    try:
                        budget_profile[cat] = float(row["Limit"])
                    except ValueError:
                        pass
        return True
    except (IOError, KeyError):
        return False


def save_budget():
    """Save the budget limits to budget.csv."""
    try:
        with open(BUDGET_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Category", "Limit"])
            for cat in CATEGORIES:
                writer.writerow([cat, budget_profile[cat]])
    except IOError:
        print("[ERROR] Could not save the budget file.")


# ============================================================================
# INPUT HELPERS (validation)
# ============================================================================
def read_positive_amount(prompt, allow_zero=False):
    """Keep asking until the user types a valid number."""
    while True:
        try:
            value = float(input(prompt).strip())
        except ValueError:
            print(" [Invalid] Please enter a valid number.")
            continue
        if value < 0 or (value == 0 and not allow_zero):
            print(" [Invalid] Value must be positive.")
            continue
        return value


def is_valid_date(text):
    """True if text is a real date in YYYY-MM-DD format."""
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def read_date(prompt):
    """Ask for a date; pressing Enter uses today's date."""
    while True:
        text = input(prompt).strip()
        if text == "":
            return date.today().isoformat()
        if is_valid_date(text):
            return text
        print(" [Invalid] Use the format YYYY-MM-DD (example: 2026-11-05).")


def is_valid_month(text):
    """True if text is a real month in YYYY-MM format."""
    try:
        datetime.strptime(text, "%Y-%m")
        return True
    except ValueError:
        return False


# ============================================================================
# MODULE 4 : COMPUTATION (pure functions - easy to test)
# ============================================================================
def calculate_category_total(category_tag, ledger=None, month=None):
    """Total expense of one category (optionally only for one YYYY-MM month)."""
    ledger = transaction_ledger if ledger is None else ledger
    total = 0.0
    for txn in ledger:
        if txn["Type"] == "Expense" and txn["Category"] == category_tag:
            if month is None or txn["Date"][:7] == month:
                total += txn["Amount"]
    return total


def get_status(spent, limit):
    """Rule-based status of a category: returns a short text label."""
    if limit <= 0:
        return "Unconfigured"
    ratio = spent / limit
    if ratio >= CRITICAL_RATIO:
        return "CRITICAL"
    if ratio >= WARNING_RATIO:
        return "WARNING"
    return "SAFE"


def check_budget_alerts(category_tag, current_total):
    """Print an alert after an expense if a safety threshold is crossed."""
    limit = budget_profile.get(category_tag, 0.0)
    status = get_status(current_total, limit)
    if status == "CRITICAL":
        print("\n[!! CRITICAL] Budget limit exceeded!")
    elif status == "WARNING":
        print("\n[! WARNING] You have used 80% or more of this budget!")
    else:
        return
    print(f"   -> Category: {category_tag} | Limit: {limit:.2f}")
    print(f"   -> Spent: {current_total:.2f} ({current_total / limit * 100:.1f}%)")


def get_totals(ledger=None):
    """Return (total_income, total_expenses, balance) as a tuple."""
    ledger = transaction_ledger if ledger is None else ledger
    income = sum(t["Amount"] for t in ledger if t["Type"] == "Income")
    expense = sum(t["Amount"] for t in ledger if t["Type"] == "Expense")
    return income, expense, income - expense


def rank_categories(ledger=None, month=None):
    """Return a list of (category, spent) tuples sorted highest -> lowest.

    Uses a simple selection-style sort written by hand (no sorted()).
    """
    ranking = [(cat, calculate_category_total(cat, ledger, month)) for cat in CATEGORIES]
    n = len(ranking)
    for i in range(n):
        biggest = i
        for j in range(i + 1, n):
            if ranking[j][1] > ranking[biggest][1]:
                biggest = j
        ranking[i], ranking[biggest] = ranking[biggest], ranking[i]
    return ranking


def get_months(ledger=None):
    """Return a sorted list of months (YYYY-MM) that have dated transactions."""
    ledger = transaction_ledger if ledger is None else ledger
    months = set()                                   # set removes duplicates
    for t in ledger:
        if len(t["Date"]) >= 7:
            months.add(t["Date"][:7])
    return sorted(months)


def monthly_summary(month, ledger=None):
    """Return a dictionary with income, expense, balance and top category."""
    ledger = transaction_ledger if ledger is None else ledger
    income = sum(t["Amount"] for t in ledger
                 if t["Type"] == "Income" and t["Date"][:7] == month)
    expense = sum(t["Amount"] for t in ledger
                  if t["Type"] == "Expense" and t["Date"][:7] == month)
    ranking = rank_categories(ledger, month)
    top = ranking[0] if ranking[0][1] > 0 else None
    return {"month": month, "income": income, "expense": expense,
            "balance": income - expense, "top": top}


def generate_suggestions(ledger=None, budgets=None):
    """Rule-based recommendation engine. Returns a list of advice strings."""
    ledger = transaction_ledger if ledger is None else ledger
    budgets = budget_profile if budgets is None else budgets
    advice = []
    income, expense, balance = get_totals(ledger)

    if not any(t["Type"] == "Expense" for t in ledger):
        return ["No expenses recorded yet. Start logging to get suggestions."]

    # Rule 1: categories over budget / close to budget
    for cat in CATEGORIES:
        spent = calculate_category_total(cat, ledger)
        status = get_status(spent, budgets.get(cat, 0.0))
        if status == "CRITICAL":
            over = spent - budgets[cat]
            advice.append(f"'{cat}' is over budget by INR {over:.2f}. "
                          f"Stop spending here or move money from a safe category.")
        elif status == "WARNING":
            left = budgets[cat] - spent
            advice.append(f"'{cat}' is close to its limit - only INR {left:.2f} left.")

    # Rule 2: one category dominates total spending
    top_cat, top_spent = rank_categories(ledger)[0]
    if expense > 0 and top_spent / expense > DOMINANT_SHARE:
        advice.append(f"'{top_cat}' takes {top_spent / expense * 100:.0f}% of all "
                      f"spending. Try to reduce it.")

    # Rule 3: low or negative balance
    if balance < 0:
        advice.append("Expenses are higher than income. Ask for extra allowance "
                      "or cut non-essential spending.")
    elif income > 0 and balance < LOW_BALANCE_RATIO * income:
        advice.append("Your remaining balance is below 20% of income. "
                      "Spend carefully for the rest of the month.")

    # Rule 4: categories with no budget set but money spent
    for cat in CATEGORIES:
        if budgets.get(cat, 0.0) <= 0 and calculate_category_total(cat, ledger) > 0:
            advice.append(f"No budget is set for '{cat}'. Set one using menu option 3.")

    if not advice:
        advice.append("Great job! All categories are within safe limits.")
    return advice


# ============================================================================
# MODULE 1 : BUDGET CONFIGURATOR
# ============================================================================
def profile_budget_configurator():
    """Ask the user for a limit for every category and save it to disk."""
    print("\n" + "=" * 60)
    print("   BENNETT UNIVERSITY SEM-1 BUDGET CONFIGURATOR")
    print("=" * 60)
    print("Set the maximum limit for each channel (press Enter to keep current):")
    for cat in CATEGORIES:
        while True:
            raw = input(f" -> Limit for [{cat}] (current {budget_profile[cat]:.2f}) INR: ").strip()
            if raw == "":
                break
            try:
                val = float(raw)
            except ValueError:
                print(" [Invalid] Enter a valid number.")
                continue
            if val < 0:
                print(" [Invalid] Limit cannot be negative.")
                continue
            budget_profile[cat] = val
            break
    save_budget()
    print(" [OK] Budget saved.")


# ============================================================================
# MODULE 2 : TRANSACTIONS
# ============================================================================
def add_allowance():
    """Log an income / allowance entry."""
    print("\n--- LOG ALLOWANCE / INCOME ---")
    amount = read_positive_amount(" -> Amount received (INR): ")
    when = read_date(" -> Date (YYYY-MM-DD, Enter = today): ")
    transaction_ledger.append(
        {"Type": "Income", "Category": "General", "Amount": amount, "Date": when})
    save_transaction_to_disk("Income", "General", amount, when)
    print(" [OK] Allowance recorded.")


def choose_category():
    """Show the category menu and return the chosen category name."""
    for idx, cat in enumerate(CATEGORIES, 1):
        print(f" {idx}. {cat}")
    while True:
        try:
            idx = int(input(f" -> Select channel (1-{len(CATEGORIES)}): ").strip()) - 1
        except ValueError:
            print(" [Invalid] Please enter a number.")
            continue
        if 0 <= idx < len(CATEGORIES):
            return CATEGORIES[idx]
        print(f" [Invalid] Choose between 1 and {len(CATEGORIES)}.")


def add_expense():
    """Log an expense, then run the budget alert check."""
    print("\n--- LOG ACADEMIC / HOSTEL EXPENSE ---")
    category = choose_category()
    amount = read_positive_amount(f" -> Amount spent on [{category}] (INR): ")
    when = read_date(" -> Date (YYYY-MM-DD, Enter = today): ")
    transaction_ledger.append(
        {"Type": "Expense", "Category": category, "Amount": amount, "Date": when})
    save_transaction_to_disk("Expense", category, amount, when)
    print(f" [OK] Expense added under {category}.")
    check_budget_alerts(category, calculate_category_total(category))


# ============================================================================
# MODULE 5 / 6 : DISPLAY AND REPORTS
# ============================================================================
def make_bar(value, maximum, width=30):
    """Return a text bar such as '#########' scaled to the maximum."""
    if maximum <= 0:
        return ""
    return "#" * int(round(value / maximum * width))


def build_summary_text():
    """Overall summary table as a string (used on screen and in the report)."""
    income, expense, balance = get_totals()
    lines = ["=" * 82,
             "          BUDGET SUMMARY & SEMESTER ANALYSIS",
             "=" * 82,
             f" Total Allowance Received : INR {income:.2f}",
             f" Total Expenses           : INR {expense:.2f}",
             f" Current Balance          : INR {balance:.2f}",
             "-" * 82,
             f"{'Category':<26}| {'Budget':>10} | {'Spent':>10} | {'Used %':>7} | Status",
             "-" * 82]
    for cat in CATEGORIES:
        limit = budget_profile[cat]
        spent = calculate_category_total(cat)
        pct = f"{spent / limit * 100:.1f}" if limit > 0 else "-"
        lines.append(f"{cat:<26}| {limit:>10.2f} | {spent:>10.2f} | {pct:>7} | "
                     f"{get_status(spent, limit)}")
    lines.append("=" * 82)
    return "\n".join(lines)


def build_chart_text():
    """Category ranking with a text bar chart."""
    ranking = rank_categories()
    maximum = ranking[0][1]
    total = sum(spent for _, spent in ranking)
    lines = ["", "SPENDING RANKING (highest to lowest)", "-" * 82]
    for pos, (cat, spent) in enumerate(ranking, 1):
        share = spent / total * 100 if total > 0 else 0
        lines.append(f"{pos}. {cat:<24} {spent:>9.2f} ({share:4.1f}%) {make_bar(spent, maximum)}")
    return "\n".join(lines)


def show_summary_sheet():
    print("\n" + build_summary_text())
    print(build_chart_text())


def build_monthly_text(month):
    s = monthly_summary(month)
    lines = ["", f"MONTHLY SUMMARY - {month}", "-" * 40,
             f" Income        : INR {s['income']:.2f}",
             f" Expenses      : INR {s['expense']:.2f}",
             f" Net Savings   : INR {s['balance']:.2f}"]
    if s["top"]:
        lines.append(f" Top Category  : {s['top'][0]} (INR {s['top'][1]:.2f})")
    else:
        lines.append(" Top Category  : none (no expenses this month)")
    return "\n".join(lines)


def show_monthly_summary():
    months = get_months()
    if not months:
        print("\n No dated transactions found yet.")
        return
    print("\nMonths with data:", ", ".join(months))
    while True:
        month = input(" -> Enter month (YYYY-MM, Enter = latest): ").strip()
        if month == "":
            month = months[-1]
            break
        if is_valid_month(month):
            break
        print(" [Invalid] Use the format YYYY-MM (example: 2026-11).")
    print(build_monthly_text(month))


def build_suggestions_text():
    lines = ["", "SMART BUDGET SUGGESTIONS", "-" * 82]
    for i, tip in enumerate(generate_suggestions(), 1):
        lines.append(f" {i}. {tip}")
    return "\n".join(lines)


def show_suggestions():
    print(build_suggestions_text())


def generate_report_file():
    """Write a complete text report to budget_report.txt."""
    parts = [f"Report generated on {date.today().isoformat()}", "",
             build_summary_text(), build_chart_text()]
    for month in get_months():
        parts.append(build_monthly_text(month))
    parts.append(build_suggestions_text())
    try:
        with open(REPORT_FILE, "w", encoding="utf-8") as f:
            f.write("\n".join(parts) + "\n")
        print(f"\n [OK] Report saved as '{REPORT_FILE}'.")
    except IOError:
        print("[ERROR] Could not write the report file.")


# ============================================================================
# MAIN MENU
# ============================================================================
def main_dashboard():
    load_data()
    print("=" * 60)
    print("  PERSONAL EXPENSE AND BUDGET ANALYZER - SEMESTER 1 EDITION")
    print("  Course Code: 2026CSAE100 - Computational Thinking Project")
    print("=" * 60)

    if load_budget():
        print(" [OK] Saved budget limits loaded.")
    else:
        print(" First run: please set your budget limits.")
        profile_budget_configurator()

    while True:
        print("\n::: MAIN MENU :::")
        print(" 1. Add Allowance / Income")
        print(" 2. Add Expense")
        print(" 3. Set / Update Budget Limits")
        print(" 4. View Summary & Spending Ranking")
        print(" 5. View Monthly Summary")
        print(" 6. Smart Budget Suggestions")
        print(" 7. Generate Report File")
        print(" 8. Exit")

        choice = input(" -> Select option (1-8): ").strip()
        if choice == "1":
            add_allowance()
        elif choice == "2":
            add_expense()
        elif choice == "3":
            profile_budget_configurator()
        elif choice == "4":
            show_summary_sheet()
        elif choice == "5":
            show_monthly_summary()
        elif choice == "6":
            show_suggestions()
        elif choice == "7":
            generate_report_file()
        elif choice == "8":
            print("\n[OK] All data is saved. Good luck with your examinations!")
            break
        else:
            print(" [Invalid Choice] Please select between 1 and 8.")


if __name__ == "__main__":
    main_dashboard()
