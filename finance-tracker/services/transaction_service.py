import csv
from datetime import datetime, timedelta
import os

TRANSACTIONS_FILE = "database/transactions.txt"

EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]
INCOME_CATEGORIES = ["Salary", "Freelance", "Business", "Investment", "Gift", "Other"]

def _get_all_transactions():
    """Reads all transactions from the file and returns them as a list of dicts."""
    transactions_list = []
    if not os.path.exists(TRANSACTIONS_FILE):
        return []

    try:
        with open(TRANSACTIONS_FILE, "r", newline="") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 6:
                    try:
                        transactions_list.append({
                            "id": int(row[0]),
                            "date": datetime.strptime(row[1], "%Y-%m-%d %H:%M:%S"),
                            "type": row[2],
                            "category": row[3],
                            "amount_paisa": int(row[4]),
                            "description": row[5]
                        })
                    except (ValueError, IndexError) as e:
                        print(f"Skipping malformed row in transactions.txt: {row} - Error: {e}")
    except IOError:
        return []
    return transactions_list

def get_next_transaction_id():
    """Gets the next transaction ID."""
    transactions = _get_all_transactions()
    if transactions:
        return max(t["id"] for t in transactions) + 1
    return 1

def add_transaction(transaction_type, category, amount, description, date_str=None):
    """Adds a new transaction to the file.
    Amount should be in base units (e.g., Rs. 100.00 should be passed as 100.00).
    """
    amount_paisa = int(float(amount) * 100)
    
    if date_str:
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    else:
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    transaction_id = get_next_transaction_id()

    try:
        with open(TRANSACTIONS_FILE, "a", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([transaction_id, date, transaction_type, category, amount_paisa, description])
        return True
    except IOError:
        return False

def get_transactions(filter_choice="None"):
    """Returns a list of transactions with optional filters, sorted by date (newest first)."""
    transactions_list = _get_all_transactions()
    
    if not transactions_list:
        return []

    transactions_list.sort(key=lambda x: x["date"], reverse=True)

    filtered_transactions = []
    today = datetime.now().date()

    for t in transactions_list:
        include = True
        if filter_choice == "last_7_days":
            if not (today - timedelta(days=7)) <= t["date"].date() <= today:
                include = False
        elif filter_choice == "expenses_only":
            if t["type"] != "Expense":
                include = False
        elif filter_choice == "income_only":
            if t["type"] != "Income":
                include = False
        
        if include:
            filtered_transactions.append(t)
    
    # Format amount for display
    for t in filtered_transactions:
        t["amount_display"] = f"{t['amount_paisa'] / 100:.2f}"
        t["date_display"] = t["date"].strftime("%Y-%m-%d %H:%M:%S")

    return filtered_transactions

def get_monthly_balance(year=None, month=None):
    """Calculates and returns the total income, total expenses, and current balance for a given month."""
    transactions = _get_all_transactions()
    
    if year is None:
        year = datetime.now().year
    if month is None:
        month = datetime.now().month

    total_income = 0
    total_expenses = 0

    for t in transactions:
        if t["date"].month == month and t["date"].year == year:
            amount = t["amount_paisa"]
            if t["type"] == "Income":
                total_income += amount
            else:
                total_expenses += amount
    
    balance = total_income - total_expenses
    
    return {
        "total_income": total_income / 100,
        "total_expenses": total_expenses / 100,
        "balance": balance / 100,
        "month": datetime(year, month, 1).strftime("%B %Y")
    }
