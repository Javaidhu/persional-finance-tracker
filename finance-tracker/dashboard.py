import streamlit as st
import pandas as pd
import csv
from datetime import datetime, timedelta

# --- Configuration ---
TRANSACTIONS_FILE = "database/transactions.txt"
BUDGETS_FILE = "database/budgets.txt"
EXPENSE_CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Health", "Other"]
INCOME_CATEGORIES = ["Salary", "Freelance", "Business", "Investment", "Gift", "Other"]

# --- Helper Functions ---
def load_transactions():
    """Loads transactions from the CSV file."""
    transactions = []
    try:
        with open(TRANSACTIONS_FILE, "r") as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) == 6:
                    transactions.append({
                        "id": int(row[0]),
                        "date": datetime.strptime(row[1], "%Y-%m-%d %H:%M:%S"),
                        "type": row[2],
                        "category": row[3],
                        "amount_paisa": int(row[4]),
                        "description": row[5]
                    })
    except (IOError, ValueError):
        pass
    return pd.DataFrame(transactions)

def load_budgets():
    """Loads budgets from the CSV file."""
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

def get_spent_by_category(transactions_df, month, year):
    """Calculates total spent for each category for a given month and year."""
    spent_by_category = {category: 0 for category in EXPENSE_CATEGORIES}
    monthly_expenses = transactions_df[
        (transactions_df["date"].dt.month == month) &
        (transactions_df["date"].dt.year == year) &
        (transactions_df["type"] == "Expense")
    ]
    for _, row in monthly_expenses.iterrows():
        category = row["category"]
        amount = row["amount_paisa"]
        if category in spent_by_category:
            spent_by_category[category] += amount
        else:
            spent_by_category["Other"] += amount # Assign to 'Other' if category not defined
    return spent_by_category

# --- Dashboard Layout ---
st.set_page_config(layout="centered", page_title="Finance Tracker Dashboard", page_icon="💰")

st.title("💰 Finance Tracker Dashboard")

# Load data
transactions_df = load_transactions()
budgets = load_budgets()

# --- Debugging ---


# Check if 'date' column exists
if 'date' not in transactions_df.columns:
    st.error("The 'date' column is missing from the transactions data. Please check the transactions file.")
    st.stop()

current_month = datetime.now().month
current_year = datetime.now().year

# --- Balance Section ---
st.header("Current Balance")

total_income = transactions_df[
    (transactions_df["date"].dt.month == current_month) &
    (transactions_df["date"].dt.year == current_year) &
    (transactions_df["type"] == "Income")
]["amount_paisa"].sum()

total_expenses = transactions_df[
    (transactions_df["date"].dt.month == current_month) &
    (transactions_df["date"].dt.year == current_year) &
    (transactions_df["type"] == "Expense")
]["amount_paisa"].sum()

current_balance = total_income - total_expenses

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown(f"<div style='background-color:#e6ffe6; padding: 10px; border-radius: 5px; text-align: center;'>"\
                f"<h3 style='color:green;'>Income</h3>"\
                f"<p style='font-size:20px; color:green;'>Rs {total_income / 100:.2f}</p></div>", unsafe_allow_html=True)
with col2:
    st.markdown(f"<div style='background-color:#ffe6e6; padding: 10px; border-radius: 5px; text-align: center;'>"\
                f"<h3 style='color:red;'>Expenses</h3>"\
                f"<p style='font-size:20px; color:red;'>Rs {total_expenses / 100:.2f}</p></div>", unsafe_allow_html=True)
with col3:
    balance_color = "green" if current_balance >= 0 else "red"
    st.markdown(f"<div style='background-color:#f0f2f6; padding: 10px; border-radius: 5px; text-align: center;'>"\
                f"<h3 style='color:black;'>Balance</h3>"\
                f"<p style='font-size:20px; color:{balance_color};'>Rs {current_balance / 100:.2f}</p></div>", unsafe_allow_html=True)

st.markdown("---")

# --- Budget Status Section ---
st.header("Budget Status")

if budgets:
    spent_by_category = get_spent_by_category(transactions_df, current_month, current_year)
    for category, budget_amount in budgets.items():
        spent = spent_by_category.get(category, 0)
        
        if budget_amount > 0:
            utilization_percent = (spent / budget_amount) * 100
        else:
            utilization_percent = 0

        if utilization_percent < 70:
            progress_color = "green"
        elif utilization_percent <= 100:
            progress_color = "orange"
        else:
            progress_color = "red"
        
        st.subheader(f"{category} Budget")
        st.metric(label="Budget / Spent", value=f"Rs {budget_amount / 100:.2f}", delta=f"- Rs {spent / 100:.2f} spent", delta_color="off")
        st.progress(min(utilization_percent / 100, 1.0), text=f"{utilization_percent:.2f}% Used")
        st.markdown(f"<p style='color:{progress_color};'>Remaining: Rs {(budget_amount - spent) / 100:.2f}</p>", unsafe_allow_html=True)

else:
    st.info("No budgets set yet. Set budgets in the CLI application to see them here.")

st.markdown("---")

# --- Recent Transactions Table ---
st.header("Recent Transactions")

if not transactions_df.empty:
    recent_transactions = transactions_df.sort_values(by="date", ascending=False).head(10).copy()
    
    # Format amount for display and color-coding
    recent_transactions["Amount"] = recent_transactions.apply(
        lambda row: f"<span style='color:red;'>- Rs {row['amount_paisa'] / 100:.2f}</span>" 
                    if row['type'] == 'Expense' 
                    else f"<span style='color:green;'>+ Rs {row['amount_paisa'] / 100:.2f}</span>",
        axis=1
    )
    recent_transactions["Date"] = recent_transactions["date"].dt.strftime("%Y-%m-%d %H:%M:%S")
    
    display_cols = ["Date", "type", "category", "description", "Amount"]
    st.write(recent_transactions[display_cols].to_html(escape=False, index=False), unsafe_allow_html=True)
else:
    st.info("No transactions recorded yet. Add transactions in the CLI application to see them here.")

# --- Custom CSS for Card-like design and centering ---
st.markdown(
    """
    <style>
    .reportview-container {
        flex-direction: column;
    }
    .main .block-container {
        max-width: 1200px;
        padding-top: 2rem;
        padding-right: 2rem;
        padding-left: 2rem;
        padding-bottom: 2rem;
    }
    .stApp {
        background: linear-gradient(to right, #f0f2f6, #e9ecef); /* Subtle gradient */
    }
    h1, h2, h3, h4, h5, h6 {
        color: #333333;
        font-family: Arial, sans-serif;
    }
    p {
        font-family: Arial, sans-serif;
        color: #555555;
    }
    .stMetric {
        background-color: darkblue;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 4px 8px 0 rgba(0,0,0,0.1);
        margin-bottom: 15px;
    }
    .stAlert {
        border-radius: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True
)
