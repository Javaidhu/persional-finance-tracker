import questionary
from rich.console import Console
import csv
from datetime import datetime
from rich.table import Table
from rich.progress_bar import ProgressBar

BUDGETS_FILE = "database/budgets.txt"
TRANSACTIONS_FILE = "database/transactions.txt"
EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]

def set_budget():
    """Sets a new budget or updates an existing one."""
    console = Console()
    category = questionary.select("Select a category to budget:", choices=EXPENSE_CATEGORIES).ask()
    amount_str = questionary.text(f"Enter the monthly budget for {category}:").ask()
    try:
        amount_paisa = int(float(amount_str) * 100)
    except ValueError:
        console.print("Invalid amount. Please enter a number.", style="bold red")
        return

    budgets = []
    updated = False
    try:
        with open(BUDGETS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if row[0] == category:
                    budgets.append([category, amount_paisa])
                    updated = True
                else:
                    budgets.append(row)
    except FileNotFoundError:
        pass  # File doesn't exist yet, will be created.

    if not updated:
        budgets.append([category, amount_paisa])

    try:
        with open(BUDGETS_FILE, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerows(budgets)
        console.print(f"Budget for {category} set to {amount_str} successfully!", style="bold green")
    except IOError as e:
        console.print(f"Error saving budget: {e}", style="bold red")

def get_spent_by_category(month, year):
    """Calculates total spent for each category for a given month and year."""
    spent_by_category = {category: 0 for category in EXPENSE_CATEGORIES}
    try:
        with open(TRANSACTIONS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 6 and row[2] == "Expense": # Only consider expenses
                    transaction_date = datetime.strptime(row[1], "%Y-%m-%d %H:%M:%S")
                    if transaction_date.month == month and transaction_date.year == year:
                        category = row[3]
                        amount = int(row[4])
                        if category in spent_by_category:
                            spent_by_category[category] += amount
                        else:
                            spent_by_category["Other"] += amount # Assign to 'Other' if category not defined
    except (IOError, ValueError):
        pass # File might not exist or be empty
    return spent_by_category

def view_budgets():
    """Displays current budgets against actual spending."""
    console = Console()
    budgets = {}
    try:
        with open(BUDGETS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    budgets[row[0]] = int(row[1])
    except FileNotFoundError:
        console.print("No budgets set yet.", style="bold yellow")
        return

    if not budgets:
        console.print("No budgets set yet.", style="bold yellow")
        return

    current_month = datetime.now().month
    current_year = datetime.now().year
    spent_by_category = get_spent_by_category(current_month, current_year)

    table = Table(title=f"Monthly Budgets ({datetime.now().strftime('%B %Y')})")
    table.add_column("Category", justify="left", style="cyan")
    table.add_column("Budget", justify="right", style="magenta")
    table.add_column("Spent", justify="right", style="green")
    table.add_column("Remaining", justify="right", style="blue")
    table.add_column("Utilization", justify="left", style="yellow")
    table.add_column("Status", justify="left", style="white")

    total_budget = 0
    total_spent = 0

    for category, budget_amount in budgets.items():
        spent = spent_by_category.get(category, 0)
        remaining = budget_amount - spent
        
        # Ensure budget_amount is not zero to avoid ZeroDivisionError
        if budget_amount > 0:
            utilization_percent = (spent / budget_amount) * 100
        else:
            utilization_percent = 0 # Or handle as a special case, e.g., 'N/A'

        progress = ProgressBar(total=100, completed=min(utilization_percent, 100))
        
        if utilization_percent < 70:
            status = "[green]OK[/green]"
        elif utilization_percent <= 100:
            status = "[yellow]Warning[/yellow]"
        else:
            status = "[red]Over[/red]"

        total_budget += budget_amount
        total_spent += spent

        table.add_row(
            category,
            f"Rs {budget_amount / 100:.2f}",
            f"Rs {spent / 100:.2f}",
            f"Rs {remaining / 100:.2f}",
            f"{progress.build()} {utilization_percent:.2f}%",
            status
        )
    console.print(table)

def view_budget_summary():
    """Displays a summary of all budgets, total spent, and overall utilization."""
    console = Console()
    budgets = {}
    try:
        with open(BUDGETS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    budgets[row[0]] = int(row[1])
    except FileNotFoundError:
        console.print("No budgets set yet.", style="bold yellow")
        return

    if not budgets:
        console.print("No budgets set yet.", style="bold yellow")
        return

    current_month = datetime.now().month
    current_year = datetime.now().year
    spent_by_category = get_spent_by_category(current_month, current_year)

    total_budget_amount = 0
    total_spent_amount = 0
    categories_over_budget = []

    for category, budget_amount in budgets.items():
        spent = spent_by_category.get(category, 0)
        total_budget_amount += budget_amount
        total_spent_amount += spent
        if spent > budget_amount:
            categories_over_budget.append(f"{category} (Over by Rs {(spent - budget_amount) / 100:.2f})")

    overall_remaining = total_budget_amount - total_spent_amount
    
    if total_budget_amount > 0:
        overall_utilization_percent = (total_spent_amount / total_budget_amount) * 100
    else:
        overall_utilization_percent = 0

    console.print(f"\n[bold blue]--- Budget Summary for {datetime.now().strftime('%B %Y')} ---[/bold blue]")
    console.print(f"Total Monthly Budget: [magenta]Rs {total_budget_amount / 100:.2f}[/magenta]")
    console.print(f"Total Spent: [green]Rs {total_spent_amount / 100:.2f}[/green]")
    remaining_style = "green" if overall_remaining >= 0 else "red"
    console.print(f"Total Remaining: [{remaining_style}]Rs {overall_remaining / 100:.2f}[/{remaining_style}]")
    console.print(f"Overall Utilization: [yellow]{overall_utilization_percent:.2f}%[/yellow]")

    if categories_over_budget:
        console.print("\n[bold red]Categories Over Budget:[/bold red]")
        for category in categories_over_budget:
            console.print(f"- {category}", style="red")
    else:
        console.print("\n[bold green]No categories are over budget. Good job![/bold green]")
    console.print("[bold blue]------------------------------------------[/bold blue]\n")


def manage_budgets():
    """Main function to manage budgets."""
    console = Console()
    while True:
        choice = questionary.select(
            "Budget Management Menu",
            choices=[
                "Set/Update Budget",
                "View Budgets",
                "View Budget Summary",
                "Back to Main Menu"
            ]
        ).ask()

        if choice == "Set/Update Budget":
            set_budget()
        elif choice == "View Budgets":
            view_budgets()
        elif choice == "View Budget Summary":
            view_budget_summary()
        elif choice == "Back to Main Menu" or choice is None:
            break
