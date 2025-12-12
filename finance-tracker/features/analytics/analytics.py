import questionary
from rich.console import Console
import csv
from datetime import datetime, timedelta
from collections import defaultdict
from rich.table import Table
from rich.text import Text
from features.budgets import budgets # Import the budgets module

TRANSACTIONS_FILE = "database/transactions.txt"
BUDGETS_FILE = "database/budgets.txt"
EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]
INCOME_CATEGORIES = ["Salary", "Freelance", "Business", "Investment", "Gift", "Other"]

def _get_transactions_for_month(month, year):
    """Fetches all transactions for a given month and year."""
    transactions = []
    try:
        with open(TRANSACTIONS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 6:
                    transaction_date = datetime.strptime(row[1], "%Y-%m-%d %H:%M:%S")
                    if transaction_date.month == month and transaction_date.year == year:
                        transactions.append({
                            "id": int(row[0]),
                            "date": transaction_date,
                            "type": row[2],
                            "category": row[3],
                            "amount_paisa": int(row[4]),
                            "description": row[5]
                        })
    except (IOError, ValueError):
        pass
    return transactions

def _get_expense_transactions_for_month(month, year):
    """Fetches all expense transactions for a given month and year."""
    return [t for t in _get_transactions_for_month(month, year) if t["type"] == "Expense"]

def _get_income_transactions_for_month(month, year):
    """Fetches all income transactions for a given month and year."""
    return [t for t in _get_transactions_for_month(month, year) if t["type"] == "Income"]


def _get_previous_month_year(month, year):
    """Returns the month and year for the previous month."""
    if month == 1:
        return 12, year - 1
    return month - 1, year

def _draw_ascii_pie_chart(data, title=""):
    """Draws a simple ASCII pie chart."""
    console = Console()
    if not data:
        console.print(f"[bold]{title}[/bold]: No data to display.", style="yellow")
        return

    total = sum(data.values())
    if total == 0:
        console.print(f"[bold]{title}[/bold]: No spending recorded.", style="yellow")
        return

    console.print(f"\n[bold]{title}:[/bold]")
    max_label_length = max(len(label) for label in data.keys()) if data else 0
    
    # Sort data for consistent chart generation and better readability
    sorted_data = sorted(data.items(), key=lambda item: item[1], reverse=True)

    for label, value in sorted_data:
        percentage = (value / total) * 100
        bar_length = int(percentage / 2)  # Scale to fit console width
        bar = "█" * bar_length
        console.print(f"{label.ljust(max_label_length)} {bar} {percentage:.1f}% (Rs {value / 100:.2f})")
    console.print("")


def spending_analysis():
    """Analyzes spending patterns."""
    console = Console()
    current_month = datetime.now().month
    current_year = datetime.now().year

    console.print(f"\n[bold blue]--- Spending Analysis for {datetime.now().strftime('%B %Y')} ---[/bold blue]")

    # Get current month's expenses
    expenses = _get_expense_transactions_for_month(current_month, current_year)
    
    if not expenses:
        console.print("No expenses recorded for the current month.", style="bold yellow")
        return

    # Breakdown by category
    spending_by_category = defaultdict(int)
    total_spending = 0
    for expense in expenses:
        spending_by_category[expense["category"]] += expense["amount_paisa"]
        total_spending += expense["amount_paisa"]
    
    _draw_ascii_pie_chart(spending_by_category, "Spending by Category")

    # Top 3 spending categories
    sorted_categories = sorted(spending_by_category.items(), key=lambda item: item[1], reverse=True)
    console.print("[bold]Top 3 Spending Categories:[/bold]")
    for i, (category, amount) in enumerate(sorted_categories[:3]):
        console.print(f"{i+1}. {category}: Rs {amount / 100:.2f}")

    # Average daily expense
    days_in_month = (datetime(current_year, current_month % 12 + 1, 1) - datetime(current_year, current_month, 1)).days
    average_daily_expense = total_spending / days_in_month if days_in_month > 0 else 0
    console.print(f"\n[bold]Average Daily Expense:[/bold] Rs {average_daily_expense / 100:.2f}")

    # Comparison with last month
    prev_month, prev_year = _get_previous_month_year(current_month, current_year)
    prev_month_expenses = _get_expense_transactions_for_month(prev_month, prev_year)
    total_prev_month_spending = sum(expense["amount_paisa"] for expense in prev_month_expenses)

    console.print(f"\n[bold]Comparison with last month ({datetime(prev_year, prev_month, 1).strftime('%B %Y')}):[/bold]")
    console.print(f"Current Month Total Spending: Rs {total_spending / 100:.2f}")
    console.print(f"Last Month Total Spending: Rs {total_prev_month_spending / 100:.2f}")

    if total_spending > total_prev_month_spending:
        diff = total_spending - total_prev_month_spending
        console.print(f"Spending is [red]up[/red] by Rs {diff / 100:.2f} compared to last month.", style="red")
    elif total_spending < total_prev_month_spending:
        diff = total_prev_month_spending - total_spending
        console.print(f"Spending is [green]down[/green] by Rs {diff / 100:.2f} compared to last month.", style="green")
    else:
        console.print("Spending is the same as last month.")
    
    console.print("[bold blue]------------------------------------------[/bold blue]\n")

def income_analysis():
    """Analyzes income patterns."""
    console = Console()
    current_month = datetime.now().month
    current_year = datetime.now().year

    console.print(f"\n[bold blue]--- Income Analysis for {datetime.now().strftime('%B %Y')} ---[/bold blue]")

    # Get current month's income
    income_transactions = _get_income_transactions_for_month(current_month, current_year)
    
    if not income_transactions:
        console.print("No income recorded for the current month.", style="bold yellow")
        return

    # Income by source
    income_by_source = defaultdict(int)
    total_income = 0
    for income in income_transactions:
        income_by_source[income["category"]] += income["amount_paisa"]
        total_income += income["amount_paisa"]
    
    _draw_ascii_pie_chart(income_by_source, "Income by Source")

    # Total income this month
    console.print(f"[bold]Total Income this Month:[/bold] Rs {total_income / 100:.2f}")

    # Comparison with last month
    prev_month, prev_year = _get_previous_month_year(current_month, current_year)
    prev_month_income_transactions = _get_income_transactions_for_month(prev_month, prev_year)
    total_prev_month_income = sum(income["amount_paisa"] for income in prev_month_income_transactions)

    console.print(f"\n[bold]Comparison with last month ({datetime(prev_year, prev_month, 1).strftime('%B %Y')}):[/bold]")
    console.print(f"Current Month Total Income: Rs {total_income / 100:.2f}")
    console.print(f"Last Month Total Income: Rs {total_prev_month_income / 100:.2f}")

    if total_income > total_prev_month_income:
        diff = total_income - total_prev_month_income
        console.print(f"Income is [green]up[/green] by Rs {diff / 100:.2f} compared to last month.", style="green")
    elif total_income < total_prev_month_income:
        diff = total_prev_month_income - total_income
        console.print(f"Income is [red]down[/red] by Rs {diff / 100:.2f} compared to last month.", style="red")
    else:
        console.print("Income is the same as last month.")

    # Income stability (basic check)
    if len(income_by_source) > 1:
        console.print("\n[bold]Income Stability:[/bold] [yellow]Diversified[/yellow] (multiple sources detected)", style="yellow")
    elif len(income_by_source) == 1:
        console.print("\n[bold]Income Stability:[/bold] [green]Stable[/green] (single primary source detected)", style="green")
    else:
        console.print("\n[bold]Income Stability:[/bold] [red]No income sources detected[/red]", style="red")

    console.print("[bold blue]------------------------------------------[/bold blue]\n")

def savings_analysis():
    """Analyzes savings patterns."""
    console = Console()
    current_month = datetime.now().month
    current_year = datetime.now().year

    console.print(f"\n[bold blue]--- Savings Analysis for {datetime.now().strftime('%B %Y')} ---[/bold blue]")

    # Monthly savings amount & Savings rate %
    income_transactions = _get_income_transactions_for_month(current_month, current_year)
    expense_transactions = _get_expense_transactions_for_month(current_month, current_year)

    total_income = sum(t["amount_paisa"] for t in income_transactions)
    total_expenses = sum(t["amount_paisa"] for t in expense_transactions)
    monthly_savings = total_income - total_expenses

    console.print(f"[bold]Monthly Savings:[/bold] Rs {monthly_savings / 100:.2f}")

    if total_income > 0:
        savings_rate = (monthly_savings / total_income) * 100
        console.print(f"[bold]Savings Rate:[/bold] {savings_rate:.2f}%")
    else:
        console.print("[bold]Savings Rate:[/bold] N/A (No income recorded for the month)")

    # Savings trend (last 3 months)
    console.print("\n[bold]Savings Trend (Last 3 Months):[/bold]")
    savings_trend_data = []
    
    for i in range(3):
        month = current_month - i
        year = current_year
        if month <= 0:
            month += 12
            year -= 1
        
        income_m = sum(t["amount_paisa"] for t in _get_income_transactions_for_month(month, year))
        expenses_m = sum(t["amount_paisa"] for t in _get_expense_transactions_for_month(month, year))
        savings_m = income_m - expenses_m
        savings_trend_data.append((datetime(year, month, 1).strftime('%b %Y'), savings_m))
    
    savings_trend_data.reverse() # Show oldest to newest
    
    for month_year, savings_amount in savings_trend_data:
        console.print(f"- {month_year}: Rs {savings_amount / 100:.2f}")

    # Savings goal progress (simple placeholder)
    # For now, let's assume a simple goal or skip if no goal setting is implemented.
    # console.print("\n[bold]Savings Goal Progress:[/bold] (Feature under development)")

    console.print("[bold blue]------------------------------------------[/bold blue]\n")


def _load_budgets_for_analytics():
    """Loads budgets from the CSV file for analytics."""
    budgets = {}
    try:
        with open(BUDGETS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 2:
                    budgets[row[0]] = int(row[1])
    except FileNotFoundError:
        pass
    return budgets

def _get_spent_by_category_for_month(month, year):
    """Calculates total spent for each category for a given month and year."""
    spent_by_category = defaultdict(int)
    try:
        with open(TRANSACTIONS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 6 and row[2] == "Expense": # Only consider expenses
                    transaction_date = datetime.strptime(row[1], "%Y-%m-%d %H:%M:%S")
                    if transaction_date.month == month and transaction_date.year == year:
                        category = row[3]
                        amount = int(row[4])
                        spent_by_category[category] += amount
    except (IOError, ValueError):
        pass
    return spent_by_category

def financial_health_score():
    """Calculates and displays the financial health score."""
    console = Console()
    current_month = datetime.now().month
    current_year = datetime.now().year

    console.print(f"\n[bold blue]--- Financial Health Score for {datetime.now().strftime('%B %Y')} ---[/bold blue]")

    score_breakdown = defaultdict(float)
    recommendations = []

    # --- 1. Savings Rate (30 points) ---
    income_transactions = _get_income_transactions_for_month(current_month, current_year)
    expense_transactions = _get_expense_transactions_for_month(current_month, current_year)

    total_income = sum(t["amount_paisa"] for t in income_transactions)
    total_expenses = sum(t["amount_paisa"] for t in expense_transactions)
    monthly_savings = total_income - total_expenses

    savings_rate_score = 0
    if total_income > 0:
        savings_rate = (monthly_savings / total_income) * 100
        if savings_rate >= 30:
            savings_rate_score = 30
        elif savings_rate >= 15:
            savings_rate_score = 20
        elif savings_rate >= 5:
            savings_rate_score = 10
        else:
            savings_rate_score = 0
        console.print(f"  - Savings Rate: {savings_rate:.2f}% (Score: {savings_rate_score}/30)", style="blue")
    else:
        console.print("  - Savings Rate: N/A (No income recorded). (Score: 0/30)", style="yellow")
        recommendations.append("Increase your income or record all income sources to calculate a meaningful savings rate.")
    score_breakdown["Savings Rate"] = savings_rate_score
    if savings_rate_score < 30:
        recommendations.append("Aim to increase your savings rate to at least 15-20% of your income.")

    # --- 2. Budget Adherence (25 points) ---
    budgets = _load_budgets_for_analytics()
    spent_by_category = _get_spent_by_category_for_month(current_month, current_year)
    
    budget_adherence_score = 25 # Start with full points
    over_budget_categories = []
    if budgets:
        for category, budget_amount in budgets.items():
            spent = spent_by_category.get(category, 0)
            if budget_amount > 0 and spent > budget_amount:
                budget_adherence_score -= 5 # Penalize for each category over budget
                over_budget_categories.append(category)
        if budget_adherence_score < 0:
            budget_adherence_score = 0 # Score cannot be negative
        console.print(f"  - Budget Adherence: {len(over_budget_categories)} categories over budget. (Score: {budget_adherence_score}/25)", style="blue")
    else:
        console.print("  - Budget Adherence: No budgets set. (Score: 0/25)", style="yellow")
        recommendations.append("Set up budgets for your expense categories to track your spending effectively.")
    score_breakdown["Budget Adherence"] = budget_adherence_score
    if over_budget_categories:
        recommendations.append(f"Review spending in: {', '.join(over_budget_categories)} to stay within budget.")

    # --- 3. Income vs Expenses (25 points) ---
    income_vs_expenses_score = 0
    if total_income > total_expenses:
        income_vs_expenses_score = 25
        console.print(f"  - Income vs Expenses: Income exceeds expenses. (Score: {income_vs_expenses_score}/25)", style="green")
    elif total_income == total_expenses:
        income_vs_expenses_score = 15
        console.print(f"  - Income vs Expenses: Income equals expenses. (Score: {income_vs_expenses_score}/25)", style="yellow")
    else:
        income_vs_expenses_score = 0
        console.print(f"  - Income vs Expenses: Expenses exceed income. (Score: {income_vs_expenses_score}/25)", style="red")
        recommendations.append("Your expenses are higher than your income. Look for areas to cut costs or increase income.")
    score_breakdown["Income vs Expenses"] = income_vs_expenses_score

    # --- 4. Debt Management (20 points) ---
    # Assuming no debt tracking in current system, so full points for now.
    debt_management_score = 20
    console.print("  - Debt Management: Not tracked directly. Assuming no problematic debt. (Score: 20/20)", style="blue")
    recommendations.append("Consider adding debt tracking features to get a more accurate debt management score.")
    score_breakdown["Debt Management"] = debt_management_score

    # --- Total Score ---
    total_score = sum(score_breakdown.values())
    console.print(f"\n[bold green]Overall Financial Health Score: {total_score}/100[/bold green]")

    # --- Interpretation ---
    if total_score >= 80:
        interpretation = "Excellent! Your financial habits are strong. Keep up the great work!"
    elif total_score >= 60:
        interpretation = "Good. You have a solid foundation, but there's room for improvement."
    elif total_score >= 40:
        interpretation = "Fair. You might need to focus on a few key areas to improve your financial health."
    else:
        interpretation = "Needs Attention. It's time to reassess your financial situation and make significant changes."
    console.print(f"[bold]Interpretation:[/bold] {interpretation}")

    # --- Recommendations ---
    if recommendations:
        console.print("\n[bold]Recommendations to Improve:[/bold]")
        for rec in recommendations:
            console.print(f"- {rec}")
    else:
        console.print("\n[bold green]No specific recommendations at this time. Keep monitoring your finances![/bold green]")

    console.print("[bold blue]------------------------------------------[/bold blue]\n")


def generate_comprehensive_report():
    """Generates and displays a comprehensive financial report for the current month."""
    console = Console()
    current_month = datetime.now().month
    current_year = datetime.now().year
    month_year_str = datetime.now().strftime('%B %Y')

    console.print(f"\n[bold blue]=== Comprehensive Financial Report for {month_year_str} ===[/bold blue]")

    # --- Month Overview ---
    console.print("\n[bold underline]1. Month Overview[/bold underline]")
    console.print(f"Report Period: {month_year_str}")

    # --- Income Summary ---
    console.print("\n[bold underline]2. Income Summary[/bold underline]")
    income_transactions = _get_income_transactions_for_month(current_month, current_year)
    total_income = sum(t["amount_paisa"] for t in income_transactions)
    if income_transactions:
        income_by_source = defaultdict(int)
        for t in income_transactions:
            income_by_source[t["category"]] += t["amount_paisa"]
        console.print(f"Total Income: [green]Rs {total_income / 100:.2f}[/green]")
        for source, amount in income_by_source.items():
            console.print(f"  - {source}: Rs {amount / 100:.2f}")
    else:
        console.print("No income recorded this month.")

    # --- Expense Summary ---
    console.print("\n[bold underline]3. Expense Summary[/bold underline]")
    expense_transactions = _get_expense_transactions_for_month(current_month, current_year)
    total_expenses = sum(t["amount_paisa"] for t in expense_transactions)
    if expense_transactions:
        spending_by_category = defaultdict(int)
        for t in expense_transactions:
            spending_by_category[t["category"]] += t["amount_paisa"]
        console.print(f"Total Expenses: [red]Rs {total_expenses / 100:.2f}[/red]")
        for category, amount in spending_by_category.items():
            console.print(f"  - {category}: Rs {amount / 100:.2f}")
    else:
        console.print("No expenses recorded this month.")

    # --- Budget Performance ---
    console.print("\n[bold underline]4. Budget Performance[/bold underline]")
    budgets_data = _load_budgets_for_analytics()
    spent_by_category = _get_spent_by_category_for_month(current_month, current_year)
    
    if budgets_data:
        budget_table = Table(title="Budget vs Actual")
        budget_table.add_column("Category")
        budget_table.add_column("Budget")
        budget_table.add_column("Spent")
        budget_table.add_column("Remaining")
        budget_table.add_column("Status")

        for category, budget_amount in budgets_data.items():
            spent = spent_by_category.get(category, 0)
            remaining = budget_amount - spent
            status_style = "green" if remaining >= 0 else "red"
            status_text = "OK" if remaining >= 0 else "OVER"
            budget_table.add_row(
                category,
                f"Rs {budget_amount / 100:.2f}",
                f"Rs {spent / 100:.2f}",
                Text(f"Rs {remaining / 100:.2f}", style=status_style),
                Text(status_text, style=status_style)
            )
        console.print(budget_table)
    else:
        console.print("No budgets set for the current month.")

    # --- Savings Achieved ---
    console.print("\n[bold underline]5. Savings Achieved[/bold underline]")
    monthly_savings = total_income - total_expenses
    console.print(f"Monthly Savings: Rs {monthly_savings / 100:.2f}")
    if total_income > 0:
        savings_rate = (monthly_savings / total_income) * 100
        console.print(f"Savings Rate: {savings_rate:.2f}%")
    else:
        console.print("Savings Rate: N/A (No income recorded).")

    # --- Top Transactions ---
    console.print("\n[bold underline]6. Top Transactions (Highest 3)[/bold underline]")
    all_transactions = _get_transactions_for_month(current_month, current_year)
    if all_transactions:
        # Sort by absolute amount for top transactions
        sorted_transactions = sorted(all_transactions, key=lambda x: abs(x["amount_paisa"]), reverse=True)[:3]
        for t in sorted_transactions:
            amount_display = f"Rs {t['amount_paisa'] / 100:.2f}"
            amount_style = "red" if t['type'] == 'Expense' else "green"
            console.print(f"- {t['date'].strftime('%Y-%m-%d')} | {t['type']} | {t['category']} | {t['description']} | [{amount_style}]{amount_display}[/{amount_style}]")
    else:
        console.print("No transactions recorded this month.")

    # --- Trends ---
    console.print("\n[bold underline]7. Trends[/bold underline]")
    prev_month, prev_year = _get_previous_month_year(current_month, current_year)
    prev_month_income_transactions = _get_income_transactions_for_month(prev_month, prev_year)
    prev_month_expense_transactions = _get_expense_transactions_for_month(prev_month, prev_year)
    total_prev_month_income = sum(t["amount_paisa"] for t in prev_month_income_transactions)
    total_prev_month_expenses = sum(t["amount_paisa"] for t in prev_month_expense_transactions)

    if total_income > total_prev_month_income:
        console.print(f"Income Trend: [green]Up[/green] compared to last month (Rs {(total_income - total_prev_month_income) / 100:.2f}).", style="green")
    elif total_income < total_prev_month_income:
        console.print(f"Income Trend: [red]Down[/red] compared to last month (Rs {(total_prev_month_income - total_income) / 100:.2f}).", style="red")
    else:
        console.print("Income Trend: Stable compared to last month.")

    if total_expenses > total_prev_month_expenses:
        console.print(f"Expense Trend: [red]Up[/red] compared to last month (Rs {(total_expenses - total_prev_month_expenses) / 100:.2f}).", style="red")
    elif total_expenses < total_prev_month_expenses:
        console.print(f"Expense Trend: [green]Down[/green] compared to last month (Rs {(total_prev_month_expenses - total_expenses) / 100:.2f}).", style="green")
    else:
        console.print("Expense Trend: Stable compared to last month.")

    # --- Next Month Projections ---
    console.print("\n[bold underline]8. Next Month Projections[/bold underline]")
    if total_income > total_expenses:
        console.print("Based on current trends, you are projected to have a surplus next month. Keep up the good work!")
    elif total_expenses > total_income:
        console.print("Based on current trends, you are projected to have a deficit next month. Consider reviewing your spending.")
    else:
        console.print("Based on current trends, your income and expenses are balanced.")
    console.print("(Note: Projections are simplistic and based on current month's data.)")

    console.print(f"\n[bold blue]=== End of Comprehensive Financial Report ===[/bold blue]")


def manage_analytics():
    """Main function to manage financial analytics."""
    console = Console()
    while True:
        choice = questionary.select(
            "Financial Analytics Menu",
            choices=[
                "Spending Analysis",
                "Income Analysis",
                "Savings Analysis",
                "Financial Health Score",
                "Generate Comprehensive Report",
                "Back to Main Menu"
            ]
        ).ask()

        if choice == "Spending Analysis":
            spending_analysis()
        elif choice == "Income Analysis":
            income_analysis()
        elif choice == "Savings Analysis":
            savings_analysis()
        elif choice == "Financial Health Score":
            financial_health_score()
        elif choice == "Generate Comprehensive Report":
            generate_comprehensive_report()
        elif choice == "Back to Main Menu" or choice is None:
            break
