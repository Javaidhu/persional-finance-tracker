import questionary
from rich.console import Console
import csv
import json
from datetime import datetime, timedelta
import os # For creating directories
from collections import defaultdict

# Import helper functions from analytics and budgets modules
from features.analytics.analytics import (
    _get_transactions_for_month, 
    _get_expense_transactions_for_month, 
    _get_income_transactions_for_month,
    _get_previous_month_year,
    _load_budgets_for_analytics, # This is actually in analytics.py, not budgets.py
    _get_spent_by_category_for_month # This is actually in analytics.py, not budgets.py
)
from features.budgets import budgets as budgets_module # Use an alias to avoid name collision
from features.transactions.transactions import EXPENSE_CATEGORIES, INCOME_CATEGORIES # Import categories

TRANSACTIONS_FILE = "database/transactions.txt"
BUDGETS_FILE = "database/budgets.txt"
EXPORT_DIR = "exports" # Directory to store exported files

def _get_max_transaction_id():
    """Gets the next available transaction ID by finding the maximum existing ID."""
    max_id = 0
    try:
        with open(TRANSACTIONS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) > 0 and row[0].isdigit(): # Ensure row exists and first element is a digit
                    max_id = max(max_id, int(row[0]))
    except (IOError, ValueError):
        pass # File not found or empty, max_id remains 0
    return max_id

def _load_all_transactions():
    """Loads all transactions from the transactions file."""
    transactions = []
    try:
        with open(TRANSACTIONS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 6:
                    transactions.append({
                        "id": int(row[0]),
                        "date": row[1],
                        "type": row[2],
                        "category": row[3],
                        "amount_paisa": int(row[4]),
                        "description": row[5]
                    })
    except (IOError, ValueError):
        pass
    return transactions

def export_transactions_csv():
    """Exports all transactions to a CSV file."""
    console = Console()
    transactions = _load_all_transactions()

    if not transactions:
        console.print("No transactions to export.", style="bold yellow")
        return

    # Ensure export directory exists
    os.makedirs(EXPORT_DIR, exist_ok=True)

    default_filename = f"transactions_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    filename = questionary.text("Enter filename for CSV export:", default=default_filename).ask()

    file_path = os.path.join(EXPORT_DIR, filename)

    try:
        with open(file_path, "w", newline="") as file:
            fieldnames = ["id", "date", "type", "category", "amount_paisa", "description"]
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(transactions)
        console.print(f"Transactions exported successfully to [bold green]{file_path}[/bold green]", style="bold green")
    except IOError as e:
        console.print(f"Error exporting transactions to CSV: {e}", style="bold red")

def export_transactions_json():
    """Exports all transactions to a JSON file."""
    console = Console()
    transactions = _load_all_transactions()

    if not transactions:
        console.print("No transactions to export.", style="bold yellow")
        return

    # Ensure export directory exists
    os.makedirs(EXPORT_DIR, exist_ok=True)

    default_filename = f"transactions_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filename = questionary.text("Enter filename for JSON export:", default=default_filename).ask()

    file_path = os.path.join(EXPORT_DIR, filename)

    try:
        with open(file_path, "w") as file:
            json.dump(transactions, file, indent=4)
        console.print(f"Transactions exported successfully to [bold green]{file_path}[/bold green]", style="bold green")
    except IOError as e:
        console.print(f"Error exporting transactions to JSON: {e}", style="bold red")

def export_monthly_report_json():
    """Exports a comprehensive monthly report to a JSON file."""
    console = Console()
    current_month = datetime.now().month
    current_year = datetime.now().year
    month_year_str = datetime.now().strftime('%B %Y')

    report_data = {
        "report_period": month_year_str,
        "month_overview": {},
        "income_summary": {},
        "expense_summary": {},
        "budget_performance": {},
        "savings_achieved": {},
        "top_transactions": {"income": [], "expenses": []},
        "trends": {},
        "next_month_projections": {}
    }

    # --- Month Overview ---
    report_data["month_overview"] = {
        "month": current_month,
        "year": current_year
    }

    # --- Income Summary ---
    income_transactions = _get_income_transactions_for_month(current_month, current_year)
    total_income = sum(t["amount_paisa"] for t in income_transactions)
    income_by_source = defaultdict(int)
    for t in income_transactions:
        income_by_source[t["category"]] += t["amount_paisa"]
    report_data["income_summary"] = {
        "total_income": total_income,
        "income_by_source": dict(income_by_source)
    }

    # --- Expense Summary ---
    expense_transactions = _get_expense_transactions_for_month(current_month, current_year)
    total_expenses = sum(t["amount_paisa"] for t in expense_transactions)
    spending_by_category = defaultdict(int)
    for t in expense_transactions:
        spending_by_category[t["category"]] += t["amount_paisa"]
    report_data["expense_summary"] = {
        "total_expenses": total_expenses,
        "spending_by_category": dict(spending_by_category)
    }

    # --- Budget Performance ---
    budgets_data = _load_budgets_for_analytics()
    spent_by_category = _get_spent_by_category_for_month(current_month, current_year)
    
    budget_performance_data = {}
    for category, budget_amount in budgets_data.items():
        spent = spent_by_category.get(category, 0)
        remaining = budget_amount - spent
        budget_performance_data[category] = {
            "budget_amount": budget_amount,
            "spent": spent,
            "remaining": remaining,
            "status": "OK" if remaining >= 0 else "OVER"
        }
    report_data["budget_performance"] = budget_performance_data

    # --- Savings Achieved ---
    monthly_savings = total_income - total_expenses
    savings_rate = (monthly_savings / total_income) * 100 if total_income > 0 else 0
    report_data["savings_achieved"] = {
        "monthly_savings": monthly_savings,
        "savings_rate": savings_rate
    }

    # --- Top Transactions ---
    all_transactions = _get_transactions_for_month(current_month, current_year)
    if all_transactions:
        sorted_transactions = sorted(all_transactions, key=lambda x: abs(x["amount_paisa"]), reverse=True)[:3]
        report_data["top_transactions"]["income"] = [t for t in sorted_transactions if t["type"] == "Income"]
        report_data["top_transactions"]["expenses"] = [t for t in sorted_transactions if t["type"] == "Expense"]
    
    # --- Trends ---
    prev_month, prev_year = _get_previous_month_year(current_month, current_year)
    prev_month_income_transactions = _get_income_transactions_for_month(prev_month, prev_year)
    prev_month_expense_transactions = _get_expense_transactions_for_month(prev_month, prev_year)
    total_prev_month_income = sum(t["amount_paisa"] for t in prev_month_income_transactions)
    total_prev_month_expenses = sum(t["amount_paisa"] for t in prev_month_expense_transactions)

    income_trend_status = "Stable"
    if total_income > total_prev_month_income:
        income_trend_status = f"Up by {(total_income - total_prev_month_income) / 100:.2f}"
    elif total_income < total_prev_month_income:
        income_trend_status = f"Down by {(total_prev_month_income - total_income) / 100:.2f}"
    
    expense_trend_status = "Stable"
    if total_expenses > total_prev_month_expenses:
        expense_trend_status = f"Up by {(total_expenses - total_prev_month_expenses) / 100:.2f}"
    elif total_expenses < total_prev_month_expenses:
        expense_trend_status = f"Down by {(total_prev_month_expenses - total_expenses) / 100:.2f}"

    report_data["trends"] = {
        "income_trend": income_trend_status,
        "expense_trend": expense_trend_status
    }

    # --- Next Month Projections ---
    if total_income > total_expenses:
        projection = "Projected to have a surplus next month."
    elif total_expenses > total_income:
        projection = "Projected to have a deficit next month."
    else:
        projection = "Projected to be balanced next month."
    report_data["next_month_projections"] = {
        "projection_summary": projection,
        "note": "Projections are simplistic and based on current month's data."
    }

    # Ensure export directory exists
    os.makedirs(EXPORT_DIR, exist_ok=True)

    default_filename = f"monthly_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    filename = questionary.text("Enter filename for JSON report:", default=default_filename).ask()

    file_path = os.path.join(EXPORT_DIR, filename)

    try:
        with open(file_path, "w") as file:
            json.dump(report_data, file, indent=4)
        console.print(f"Monthly report exported successfully to [bold green]{file_path}[/bold green]", style="bold green")
    except IOError as e:
        console.print(f"Error exporting monthly report to JSON: {e}", style="bold red")

def manage_data_management():
    """Manages data export, import, and backup features."""
    console = Console()
    while True:
        choice = questionary.select(
            "Data Management Menu",
            choices=[
                "Export Transactions", # Modified for sub-menu
                "Export Monthly Report (JSON)",
                "Import Transactions (CSV)",
                "Backup System",
                "Data Validation",
                "Back to Main Menu"
            ]
        ).ask()

        if choice == "Export Transactions":
            export_choice = questionary.select(
                "Export Transactions as:",
                choices=["CSV", "JSON", "Back"]
            ).ask()
            if export_choice == "CSV":
                export_transactions_csv()
            elif export_choice == "JSON":
                export_transactions_json()
            # If "Back", do nothing and return to Data Management Menu
        elif choice == "Export Monthly Report (JSON)":
            export_monthly_report_json()
        elif choice == "Import Transactions (CSV)":
            console.print("Import Transactions functionality coming soon!", style="yellow")
            pass
        elif choice == "Backup System":
            console.print("Backup System functionality coming soon!", style="yellow")
            pass
        elif choice == "Data Validation":
            console.print("Data Validation functionality coming soon!", style="yellow")
            pass
        elif choice == "Back to Main Menu" or choice is None:
            break
