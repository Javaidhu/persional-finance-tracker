import csv
from datetime import datetime, timedelta
from collections import defaultdict
import os

# Assuming these are available from other services or defined globally if needed
from services.transaction_service import TRANSACTIONS_FILE, EXPENSE_CATEGORIES, INCOME_CATEGORIES
from services.budget_service import BUDGETS_FILE, EXPENSE_CATEGORIES as BUDGET_EXPENSE_CATEGORIES

# Helper functions for data retrieval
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

def _get_transactions_for_month(month, year, all_transactions):
    """Fetches all transactions for a given month and year from a pre-loaded list."""
    return [t for t in all_transactions if t["date"].month == month and t["date"].year == year]

def _get_expense_transactions_for_month(month, year, all_transactions):
    """Fetches all expense transactions for a given month and year."""
    return [t for t in _get_transactions_for_month(month, year, all_transactions) if t["type"] == "Expense"]

def _get_income_transactions_for_month(month, year, all_transactions):
    """Fetches all income transactions for a given month and year."""
    return [t for t in _get_transactions_for_month(month, year, all_transactions) if t["type"] == "Income"]

def _get_previous_month_year(month, year):
    """Returns the month and year for the previous month."""
    if month == 1:
        return 12, year - 1
    return month - 1, year

def _load_budgets():
    """Loads budgets from the CSV file."""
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

def _get_spent_by_category_for_month(month, year, all_transactions):
    """Calculates total spent for each category for a given month and year."""
    spent_by_category = defaultdict(int)
    expense_transactions = _get_expense_transactions_for_month(month, year, all_transactions)
    for t in expense_transactions:
        spent_by_category[t["category"]] += t["amount_paisa"]
    return spent_by_category

# Analytics functions
def get_spending_analysis(month=None, year=None):
    """Analyzes spending patterns for a given month/year."""
    if month is None: month = datetime.now().month
    if year is None: year = datetime.now().year

    all_transactions = _get_all_transactions()
    expenses = _get_expense_transactions_for_month(month, year, all_transactions)
    
    if not expenses:
        return {
            "month_year": datetime(year, month, 1).strftime('%B %Y'),
            "spending_by_category": {},
            "total_spending": 0,
            "top_categories": [],
            "average_daily_expense": 0,
            "comparison_with_last_month": {},
            "status": "No expenses recorded for the current month."
        }

    spending_by_category_paisa = defaultdict(int)
    total_spending_paisa = 0
    for expense in expenses:
        spending_by_category_paisa[expense["category"]] += expense["amount_paisa"]
        total_spending_paisa += expense["amount_paisa"]
    
    spending_by_category = {k: v / 100 for k, v in spending_by_category_paisa.items()}
    total_spending = total_spending_paisa / 100

    # Top 3 spending categories
    sorted_categories = sorted(spending_by_category_paisa.items(), key=lambda item: item[1], reverse=True)
    top_categories = [{
        "category": cat,
        "amount": amount / 100
    } for cat, amount in sorted_categories[:3]]

    # Average daily expense
    days_in_month = (datetime(year, month % 12 + 1, 1) - datetime(year, month, 1)).days if month < 12 else (datetime(year + 1, 1, 1) - datetime(year, month, 1)).days
    average_daily_expense = (total_spending_paisa / days_in_month) / 100 if days_in_month > 0 else 0

    # Comparison with last month
    prev_month, prev_year = _get_previous_month_year(month, year)
    prev_month_expenses = _get_expense_transactions_for_month(prev_month, prev_year, all_transactions)
    total_prev_month_spending_paisa = sum(expense["amount_paisa"] for expense in prev_month_expenses)
    total_prev_month_spending = total_prev_month_spending_paisa / 100

    spending_trend = "same"
    diff = 0
    if total_spending_paisa > total_prev_month_spending_paisa:
        spending_trend = "up"
        diff = (total_spending_paisa - total_prev_month_spending_paisa) / 100
    elif total_spending_paisa < total_prev_month_spending_paisa:
        spending_trend = "down"
        diff = (total_prev_month_spending_paisa - total_spending_paisa) / 100

    return {
        "month_year": datetime(year, month, 1).strftime('%B %Y'),
        "spending_by_category": spending_by_category,
        "total_spending": total_spending,
        "top_categories": top_categories,
        "average_daily_expense": average_daily_expense,
        "comparison_with_last_month": {
            "previous_month_year": datetime(prev_year, prev_month, 1).strftime('%B %Y'),
            "current_month_total_spending": total_spending,
            "last_month_total_spending": total_prev_month_spending,
            "trend": spending_trend,
            "difference": diff
        }
    }

def get_income_analysis(month=None, year=None):
    """Analyzes income patterns for a given month/year."""
    if month is None: month = datetime.now().month
    if year is None: year = datetime.now().year

    all_transactions = _get_all_transactions()
    income_transactions = _get_income_transactions_for_month(month, year, all_transactions)
    
    if not income_transactions:
        return {
            "month_year": datetime(year, month, 1).strftime('%B %Y'),
            "income_by_source": {},
            "total_income": 0,
            "comparison_with_last_month": {},
            "income_stability": "No income sources detected",
            "status": "No income recorded for the current month."
        }

    income_by_source_paisa = defaultdict(int)
    total_income_paisa = 0
    for income in income_transactions:
        income_by_source_paisa[income["category"]] += income["amount_paisa"]
        total_income_paisa += income["amount_paisa"]
    
    income_by_source = {k: v / 100 for k, v in income_by_source_paisa.items()}
    total_income = total_income_paisa / 100

    # Comparison with last month
    prev_month, prev_year = _get_previous_month_year(month, year)
    prev_month_income_transactions = _get_income_transactions_for_month(prev_month, prev_year, all_transactions)
    total_prev_month_income_paisa = sum(income["amount_paisa"] for income in prev_month_income_transactions)
    total_prev_month_income = total_prev_month_income_paisa / 100

    income_trend = "same"
    diff = 0
    if total_income_paisa > total_prev_month_income_paisa:
        income_trend = "up"
        diff = (total_income_paisa - total_prev_month_income_paisa) / 100
    elif total_income_paisa < total_prev_month_income_paisa:
        income_trend = "down"
        diff = (total_prev_month_income_paisa - total_income_paisa) / 100

    # Income stability
    income_stability = "No income sources detected"
    if len(income_by_source) > 1:
        income_stability = "Diversified (multiple sources detected)"
    elif len(income_by_source) == 1:
        income_stability = "Stable (single primary source detected)"
    
    return {
        "month_year": datetime(year, month, 1).strftime('%B %Y'),
        "income_by_source": income_by_source,
        "total_income": total_income,
        "comparison_with_last_month": {
            "previous_month_year": datetime(prev_year, prev_month, 1).strftime('%B %Y'),
            "current_month_total_income": total_income,
            "last_month_total_income": total_prev_month_income,
            "trend": income_trend,
            "difference": diff
        },
        "income_stability": income_stability
    }

def get_savings_analysis(month=None, year=None):
    """Analyzes savings patterns for a given month/year."""
    if month is None: month = datetime.now().month
    if year is None: year = datetime.now().year

    all_transactions = _get_all_transactions()
    income_transactions = _get_income_transactions_for_month(month, year, all_transactions)
    expense_transactions = _get_expense_transactions_for_month(month, year, all_transactions)

    total_income_paisa = sum(t["amount_paisa"] for t in income_transactions)
    total_expenses_paisa = sum(t["amount_paisa"] for t in expense_transactions)
    monthly_savings_paisa = total_income_paisa - total_expenses_paisa

    monthly_savings = monthly_savings_paisa / 100
    savings_rate = 0
    if total_income_paisa > 0:
        savings_rate = (monthly_savings_paisa / total_income_paisa) * 100
    
    # Savings trend (last 3 months)
    savings_trend_data = []
    current_date = datetime(year, month, 1)
    for i in range(3):
        target_month = current_date - timedelta(days=30*i) # Approximate 30 days for prev month
        inc_m = sum(t["amount_paisa"] for t in _get_income_transactions_for_month(target_month.month, target_month.year, all_transactions))
        exp_m = sum(t["amount_paisa"] for t in _get_expense_transactions_for_month(target_month.month, target_month.year, all_transactions))
        sav_m = inc_m - exp_m
        savings_trend_data.append({
            "month_year": target_month.strftime('%b %Y'),
            "savings_amount": sav_m / 100
        })
    savings_trend_data.reverse() # Show oldest to newest
    
    return {
        "month_year": datetime(year, month, 1).strftime('%B %Y'),
        "monthly_savings": monthly_savings,
        "savings_rate": savings_rate,
        "savings_trend_last_3_months": savings_trend_data
    }

def get_financial_health_score(month=None, year=None):
    """Calculates and returns the financial health score for a given month/year."""
    if month is None: month = datetime.now().month
    if year is None: year = datetime.now().year

    all_transactions = _get_all_transactions()
    score_breakdown = {}
    recommendations = []

    # --- 1. Savings Rate (30 points) ---
    income_transactions = _get_income_transactions_for_month(month, year, all_transactions)
    expense_transactions = _get_expense_transactions_for_month(month, year, all_transactions)

    total_income_paisa = sum(t["amount_paisa"] for t in income_transactions)
    total_expenses_paisa = sum(t["amount_paisa"] for t in expense_transactions)
    monthly_savings_paisa = total_income_paisa - total_expenses_paisa

    savings_rate_score = 0
    savings_rate_percentage = 0
    if total_income_paisa > 0:
        savings_rate_percentage = (monthly_savings_paisa / total_income_paisa) * 100
        if savings_rate_percentage >= 30:
            savings_rate_score = 30
        elif savings_rate_percentage >= 15:
            savings_rate_score = 20
        elif savings_rate_percentage >= 5:
            savings_rate_score = 10
        else:
            savings_rate_score = 0
    else:
        recommendations.append("Increase your income or record all income sources to calculate a meaningful savings rate.")
    score_breakdown["Savings Rate"] = {"score": savings_rate_score, "percentage": savings_rate_percentage}
    if savings_rate_score < 30 and total_income_paisa > 0:
        recommendations.append("Aim to increase your savings rate to at least 15-20% of your income.")

    # --- 2. Budget Adherence (25 points) ---
    budgets = _load_budgets()
    spent_by_category = _get_spent_by_category_for_month(month, year, all_transactions)
    
    budget_adherence_score = 25 # Start with full points
    over_budget_categories = []
    if budgets:
        for category, budget_amount_paisa in budgets.items():
            spent_paisa = spent_by_category.get(category, 0)
            if budget_amount_paisa > 0 and spent_paisa > budget_amount_paisa:
                budget_adherence_score -= 5 # Penalize for each category over budget
                over_budget_categories.append(category)
        if budget_adherence_score < 0:
            budget_adherence_score = 0 # Score cannot be negative
    else:
        recommendations.append("Set up budgets for your expense categories to track your spending effectively.")
    score_breakdown["Budget Adherence"] = {"score": budget_adherence_score, "over_budget_categories": over_budget_categories}
    if over_budget_categories:
        recommendations.append(f"Review spending in: {', '.join(over_budget_categories)} to stay within budget.")

    # --- 3. Income vs Expenses (25 points) ---
    income_vs_expenses_score = 0
    income_vs_expenses_status = ""
    if total_income_paisa > total_expenses_paisa:
        income_vs_expenses_score = 25
        income_vs_expenses_status = "Income exceeds expenses."
    elif total_income_paisa == total_expenses_paisa:
        income_vs_expenses_score = 15
        income_vs_expenses_status = "Income equals expenses."
    else:
        income_vs_expenses_score = 0
        income_vs_expenses_status = "Expenses exceed income."
        recommendations.append("Your expenses are higher than your income. Look for areas to cut costs or increase income.")
    score_breakdown["Income vs Expenses"] = {"score": income_vs_expenses_score, "status": income_vs_expenses_status}

    # --- 4. Debt Management (20 points) ---
    # Assuming no debt tracking in current system, so full points for now.
    debt_management_score = 20
    score_breakdown["Debt Management"] = {"score": debt_management_score, "status": "Not tracked directly. Assuming no problematic debt."}
    # recommendations.append("Consider adding debt tracking features to get a more accurate debt management score.") # Removed as it's not a direct improvement action for the user

    # --- Total Score ---
    total_score = sum(item["score"] for item in score_breakdown.values())

    # --- Interpretation ---
    interpretation = ""
    if total_score >= 80:
        interpretation = "Excellent! Your financial habits are strong. Keep up the great work!"
    elif total_score >= 60:
        interpretation = "Good. You have a solid foundation, but there's room for improvement."
    elif total_score >= 40:
        interpretation = "Fair. You might need to focus on a few key areas to improve your financial health."
    else:
        interpretation = "Needs Attention. It's time to reassess your financial situation and make significant changes."
    
    return {
        "month_year": datetime(year, month, 1).strftime('%B %Y'),
        "total_score": total_score,
        "score_breakdown": score_breakdown,
        "interpretation": interpretation,
        "recommendations": recommendations
    }

def get_comprehensive_report(month=None, year=None):
    """Generates and returns data for a comprehensive financial report for a given month/year."""
    if month is None: month = datetime.now().month
    if year is None: year = datetime.now().year

    month_year_str = datetime(year, month, 1).strftime('%B %Y')
    all_transactions = _get_all_transactions()
    
    report = {
        "month_year": month_year_str,
        "month_overview": {"period": month_year_str},
        "income_summary": {},
        "expense_summary": {},
        "budget_performance": {"budgets_set": False, "data": []},
        "savings_achieved": {},
        "top_transactions": [],
        "trends": {},
        "next_month_projections": ""
    }

    # --- Income Summary ---
    income_transactions = _get_income_transactions_for_month(month, year, all_transactions)
    total_income_paisa = sum(t["amount_paisa"] for t in income_transactions)
    income_by_source = defaultdict(int)
    for t in income_transactions:
        income_by_source[t["category"]] += t["amount_paisa"]
    report["income_summary"] = {
        "total_income": total_income_paisa / 100,
        "income_by_source": {k: v / 100 for k, v in income_by_source.items()}
    }

    # --- Expense Summary ---
    expense_transactions = _get_expense_transactions_for_month(month, year, all_transactions)
    total_expenses_paisa = sum(t["amount_paisa"] for t in expense_transactions)
    spending_by_category = defaultdict(int)
    for t in expense_transactions:
        spending_by_category[t["category"]] += t["amount_paisa"]
    report["expense_summary"] = {
        "total_expenses": total_expenses_paisa / 100,
        "spending_by_category": {k: v / 100 for k, v in spending_by_category.items()}
    }

    # --- Budget Performance ---
    budgets_data = _load_budgets()
    spent_by_category_paisa = _get_spent_by_category_for_month(month, year, all_transactions)
    
    if budgets_data:
        report["budget_performance"]["budgets_set"] = True
        for category, budget_amount_paisa in budgets_data.items():
            spent_paisa = spent_by_category_paisa.get(category, 0)
            remaining_paisa = budget_amount_paisa - spent_paisa
            status = "OK" if remaining_paisa >= 0 else "OVER"
            report["budget_performance"]["data"].append({
                "category": category,
                "budget_amount": budget_amount_paisa / 100,
                "spent": spent_paisa / 100,
                "remaining": remaining_paisa / 100,
                "status": status
            })

    # --- Savings Achieved ---
    monthly_savings_paisa = total_income_paisa - total_expenses_paisa
    savings_rate = 0
    if total_income_paisa > 0:
        savings_rate = (monthly_savings_paisa / total_income_paisa) * 100
    report["savings_achieved"] = {
        "monthly_savings": monthly_savings_paisa / 100,
        "savings_rate": savings_rate
    }

    # --- Top Transactions ---
    all_current_month_transactions = _get_transactions_for_month(month, year, all_transactions)
    if all_current_month_transactions:
        sorted_transactions = sorted(all_current_month_transactions, key=lambda x: abs(x["amount_paisa"]), reverse=True)[:3]
        report["top_transactions"] = [{
            "date": t['date'].strftime('%Y-%m-%d'),
            "type": t['type'],
            "category": t['category'],
            "description": t['description'],
            "amount": t['amount_paisa'] / 100
        } for t in sorted_transactions]

    # --- Trends ---
    prev_month, prev_year = _get_previous_month_year(month, year)
    prev_month_income_transactions = _get_income_transactions_for_month(prev_month, prev_year, all_transactions)
    prev_month_expense_transactions = _get_expense_transactions_for_month(prev_month, prev_year, all_transactions)
    total_prev_month_income_paisa = sum(t["amount_paisa"] for t in prev_month_income_transactions)
    total_prev_month_expenses_paisa = sum(t["amount_paisa"] for t in prev_month_expense_transactions)

    income_trend = "Stable"
    if total_income_paisa > total_prev_month_income_paisa: income_trend = f"Up by {(total_income_paisa - total_prev_month_income_paisa) / 100:.2f}"
    elif total_income_paisa < total_prev_month_income_paisa: income_trend = f"Down by {(total_prev_month_income_paisa - total_income_paisa) / 100:.2f}"
    
    expense_trend = "Stable"
    if total_expenses_paisa > total_prev_month_expenses_paisa: expense_trend = f"Up by {(total_expenses_paisa - total_prev_month_expenses_paisa) / 100:.2f}"
    elif total_expenses_paisa < total_prev_month_expenses_paisa: expense_trend = f"Down by {(total_prev_month_expenses_paisa - total_expenses_paisa) / 100:.2f}"
    
    report["trends"] = {
        "income_trend": income_trend,
        "expense_trend": expense_trend
    }

    # --- Next Month Projections ---
    projection = ""
    if total_income_paisa > total_expenses_paisa:
        projection = "Based on current trends, you are projected to have a surplus next month. Keep up the good work!"
    elif total_expenses_paisa > total_income_paisa:
        projection = "Based on current trends, you are projected to have a deficit next month. Consider reviewing your spending."
    else:
        projection = "Based on current trends, your income and expenses are balanced."
    report["next_month_projections"] = projection
    
    return report