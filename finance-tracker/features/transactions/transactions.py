import questionary
from rich.console import Console
import csv
from datetime import datetime, timedelta
from rich.table import Table

# Define transaction categories
EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]
INCOME_CATEGORIES = ["Salary", "Freelance", "Business", "Investment", "Gift", "Other"]
TRANSACTIONS_FILE = "database/transactions.txt"

def get_next_transaction_id():
    """Gets the next transaction ID."""
    try:
        with open(TRANSACTIONS_FILE, "r") as file:
            last_line = ""
            for line in file:
                if line.strip(): # Check if line is not empty
                    last_line = line
            if last_line:
                last_id = int(last_line.split(",")[0])
                return last_id + 1
            else:
                return 1
    except (IOError, IndexError, ValueError):
        return 1

def add_transaction():
    """Adds a new transaction."""
    console = Console()
    transaction_type = questionary.select(
        "Select transaction type:",
        choices=["Expense", "Income"]
    ).ask()

    if transaction_type == "Expense":
        category = questionary.select("Select expense category:", choices=EXPENSE_CATEGORIES).ask()
    else:
        category = questionary.select("Select income category:", choices=INCOME_CATEGORIES).ask()

    amount_str = questionary.text("Enter the amount:").ask()
    try:
        amount_paisa = int(float(amount_str) * 100)
    except ValueError:
        console.print("Invalid amount. Please enter a number.", style="bold red")
        return

    description = questionary.text("Enter a description:").ask()
    
    date_str = questionary.text("Enter date (YYYY-MM-DD HH:MM:SS, leave blank for now):", default=datetime.now().strftime("%Y-%m-%d %H:%M:%S")).ask()
    try:
        date = datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        console.print("Invalid date format. Using current date and time.", style="bold yellow")
        date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    transaction_id = get_next_transaction_id()

    try:
        with open(TRANSACTIONS_FILE, "a", newline="") as file:
            writer = csv.writer(file)
            writer.writerow([transaction_id, date, transaction_type, category, amount_paisa, description])
        console.print("Transaction added successfully!", style="bold green")
    except IOError as e:
        console.print(f"Error saving transaction: {e}", style="bold red")


def list_transactions():
    """Lists all transactions with optional filters."""
    console = Console()
    transactions_list = []
    try:
        with open(TRANSACTIONS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 6:
                    transactions_list.append({
                        "id": int(row[0]),
                        "date": datetime.strptime(row[1], "%Y-%m-%d %H:%M:%S"),
                        "type": row[2],
                        "category": row[3],
                        "amount_paisa": int(row[4]),
                        "description": row[5]
                    })
    except (IOError, ValueError):
        console.print("No transactions recorded yet.", style="bold yellow")
        return

    if not transactions_list:
        console.print("No transactions recorded yet.", style="bold yellow")
        return

    # Sort by date, newest first
    transactions_list.sort(key=lambda x: x["date"], reverse=True)

    filter_choice = questionary.select(
        "Apply a filter?",
        choices=["None", "Last 7 days", "Only expenses", "Only income"]
    ).ask()

    filtered_transactions = []
    today = datetime.now().date()

    for t in transactions_list:
        include = True
        if filter_choice == "Last 7 days":
            if not (today - timedelta(days=7)) <= t["date"].date() <= today:
                include = False
        elif filter_choice == "Only expenses":
            if t["type"] != "Expense":
                include = False
        elif filter_choice == "Only income":
            if t["type"] != "Income":
                include = False
        
        if include:
            filtered_transactions.append(t)

    if not filtered_transactions:
        console.print("No transactions found matching the filter criteria.", style="bold yellow")
        return

    table = Table(title="[bold blue]All Transactions[/bold blue]")
    table.add_column("Date", justify="left", style="cyan")
    table.add_column("Type", justify="left", style="magenta")
    table.add_column("Category", justify="left", style="green")
    table.add_column("Description", justify="left", style="white")
    table.add_column("Amount", justify="right", style="blue")

    for t in filtered_transactions:
        amount_display = f"Rs {t['amount_paisa'] / 100:.2f}"
        if t["type"] == "Expense":
            amount_style = "bold red"
        else:
            amount_style = "bold green"
        
        table.add_row(
            t["date"].strftime("%Y-%m-%d %H:%M:%S"),
            t["type"],
            t["category"],
            t["description"],
            Text(amount_display, style=amount_style)
        )
    
    console.print(table)


def calculate_balance():
    """Calculates and displays the total income, total expenses, and current balance for the current month."""
    console = Console()
    transactions = []
    current_month = datetime.now().month
    current_year = datetime.now().year

    total_income = 0
    total_expenses = 0

    try:
        with open(TRANSACTIONS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 6:
                    transaction_date = datetime.strptime(row[1], "%Y-%m-%d %H:%M:%S")
                    if transaction_date.month == current_month and transaction_date.year == current_year:
                        amount = int(row[4])
                        if row[2] == "Income":
                            total_income += amount
                        else:
                            total_expenses += amount
    except (IOError, ValueError) as e:
        console.print(f"Error reading transactions: {e}", style="bold red")
        return

    balance = total_income - total_expenses

    console.print(f"\n[bold blue]--- Financial Summary for {datetime.now().strftime('%B %Y')} ---[/bold blue]")
    console.print(f"Total Income: [green]Rs {total_income / 100:.2f}[/green]")
    console.print(f"Total Expenses: [red]Rs {total_expenses / 100:.2f}[/red]")
    balance_style = "green" if balance >= 0 else "red"
    console.print(f"Current Balance: [{balance_style}]Rs {balance / 100:.2f}[/{balance_style}]")
    console.print("[bold blue]---------------------------------------[/bold blue]\n")


def manage_transactions():
    """Manages transaction-related actions."""
    console = Console()
    while True:
        choice = questionary.select(
            "What would you like to do with transactions?",
            choices=[
                "Add a new transaction",
                "List transactions",
                "View current month's balance",
                "Back to main menu"
            ]
        ).ask()

        if choice == "Add a new transaction":
            add_transaction()
        elif choice == "List transactions":
            list_transactions()
        elif choice == "View current month's balance":
            calculate_balance()
        elif choice == "Back to main menu" or choice is None:
            break