import csv
from datetime import datetime
import os

BUDGETS_FILE = "database/budgets.txt"
TRANSACTIONS_FILE = "database/transactions.txt"

EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]

def _get_all_budgets():
    """Reads all budgets from the file and returns them as a dictionary."""
    budgets = {}
    if not os.path.exists(BUDGETS_FILE):
        return budgets
    try:
        with open(BUDGETS_FILE, "r", newline="") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    try:
                        budgets[row[0]] = int(row[1])
                    except ValueError:
                        print(f"Skipping malformed row in budgets.txt: {row}")
    except IOError:
        pass
    return budgets

def set_budget(category, amount):
    """Sets a new budget or updates an existing one."""
    budgets = _get_all_budgets()
    budgets[category] = int(float(amount) * 100) # Store in paisa

    try:
        with open(BUDGETS_FILE, "w", newline="") as file:
            writer = csv.writer(file)
            for cat, amt in budgets.items():
                writer.writerow([cat, amt])
        return True
    except IOError:
        return False

def get_spent_by_category(month, year):
    """Calculates total spent for each category for a given month and year."""
    spent_by_category = {category: 0 for category in EXPENSE_CATEGORIES}
    if not os.path.exists(TRANSACTIONS_FILE):
        return spent_by_category
    try:
        with open(TRANSACTIONS_FILE, "r", newline="") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 6 and row[2] == "Expense": # Only consider expenses
                    try:
                        transaction_date = datetime.strptime(row[1], "%Y-%m-%d %H:%M:%S")
                        if transaction_date.month == month and transaction_date.year == year:
                            category = row[3]
                            amount = int(row[4])
                            if category in spent_by_category:
                                spent_by_category[category] += amount
                            else:
                                # If category not explicitly in EXPENSE_CATEGORIES, assign to 'Other'
                                spent_by_category["Other"] += amount 
                    except (ValueError, IndexError):
                        print(f"Skipping malformed transaction row: {row}")
    except IOError:
        pass
    return spent_by_category

def get_budgets_with_spent(month=None, year=None):
    """Returns a list of budgets with calculated spent, remaining, utilization, and status."""
    if month is None:
        month = datetime.now().month
    if year is None:
        year = datetime.now().year

    budgets_data = []
    budgets = _get_all_budgets()
    spent_by_category = get_spent_by_category(month, year)

    for category, budget_amount_paisa in budgets.items():
        spent_paisa = spent_by_category.get(category, 0)
        remaining_paisa = budget_amount_paisa - spent_paisa
        
        utilization_percent = 0
        if budget_amount_paisa > 0:
            utilization_percent = (spent_paisa / budget_amount_paisa) * 100
        
        status = "OK"
        if utilization_percent >= 100:
            status = "Over"
        elif utilization_percent >= 70:
            status = "Warning"
        
        budgets_data.append({
            "category": category,
            "budget_amount": budget_amount_paisa / 100,
            "spent": spent_paisa / 100,
            "remaining": remaining_paisa / 100,
            "utilization": utilization_percent,
            "status": status
        })
    return budgets_data

def get_budget_summary(month=None, year=None):
    """Returns a summary of all budgets, total spent, and overall utilization."""
    if month is None:
        month = datetime.now().month
    if year is None:
        year = datetime.now().year

    budgets = _get_all_budgets()
    spent_by_category = get_spent_by_category(month, year)

    total_budget_amount_paisa = 0
    total_spent_amount_paisa = 0
    categories_over_budget = []

    for category, budget_amount_paisa in budgets.items():
        spent_paisa = spent_by_category.get(category, 0)
        total_budget_amount_paisa += budget_amount_paisa
        total_spent_amount_paisa += spent_paisa
        if spent_paisa > budget_amount_paisa:
            categories_over_budget.append({
                "category": category,
                "over_by": (spent_paisa - budget_amount_paisa) / 100
            })

    overall_remaining_paisa = total_budget_amount_paisa - total_spent_amount_paisa
    
    overall_utilization_percent = 0
    if total_budget_amount_paisa > 0:
        overall_utilization_percent = (total_spent_amount_paisa / total_budget_amount_paisa) * 100

    return {
        "total_monthly_budget": total_budget_amount_paisa / 100,
        "total_spent": total_spent_amount_paisa / 100,
        "total_remaining": overall_remaining_paisa / 100,
        "overall_utilization": overall_utilization_percent,
        "categories_over_budget": categories_over_budget,
        "month": datetime(year, month, 1).strftime("%B %Y")
    }
