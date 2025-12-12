import streamlit as st
import pandas as pd
from datetime import datetime

# Import services
from services import transaction_service
from services import budget_service
from services import analytics_service
from services.data_management_service import data_management_service

st.set_page_config(layout="wide")

st.title("💰 Personal Finance Tracker")

# Navigation
st.sidebar.title("Navigation")
page = st.sidebar.radio("Go to", ["Dashboard", "Transactions", "Budgets", "Analytics", "Data Management"])

if page == "Dashboard":
    st.header("Dashboard Overview")
    st.write("Welcome to your personal finance tracker!")

    # Display some key metrics from transactions and budgets
    col1, col2, col3 = st.columns(3)
    
    # Monthly Balance
    balance_data = transaction_service.get_monthly_balance()
    with col1:
        st.metric(label=f"Total Income ({balance_data['month']})", value=f"Rs {balance_data['total_income']:.2f}")
    with col2:
        st.metric(label=f"Total Expenses ({balance_data['month']})", value=f"Rs {balance_data['total_expenses']:.2f}")
    with col3:
        st.metric(label=f"Current Balance ({balance_data['month']})", value=f"Rs {balance_data['balance']:.2f}", 
                  delta=f"{(balance_data['total_income'] - balance_data['total_expenses']):.2f}")

    st.subheader("Quick Insights")
    # Quick view of financial health score
    health_score_data = analytics_service.get_financial_health_score()
    st.info(f"Your Financial Health Score: **{health_score_data['total_score']}/100** ({health_score_data['interpretation']})")

elif page == "Transactions":
    st.header("Transactions")

    # Add Transaction Form
    st.subheader("Add New Transaction")
    with st.form("add_transaction_form"):
        transaction_type = st.selectbox("Type", ["Expense", "Income"])
        
        if transaction_type == "Expense":
            category = st.selectbox("Category", transaction_service.EXPENSE_CATEGORIES)
        else:
            category = st.selectbox("Category", transaction_service.INCOME_CATEGORIES)
        
        amount = st.number_input("Amount (Rs)", min_value=0.01, format="%.2f")
        description = st.text_input("Description")
        
        # Combine date and time inputs for a single datetime object
        col_date, col_time = st.columns(2)
        with col_date:
            date_input = st.date_input("Date", datetime.now().date())
        with col_time:
            time_input = st.time_input("Time", datetime.now().time())
        
        submitted = st.form_submit_button("Add Transaction")

        if submitted:
            date_str = datetime.combine(date_input, time_input).strftime("%Y-%m-%d %H:%M:%S")
            if transaction_service.add_transaction(transaction_type, category, amount, description, date_str):
                st.success("Transaction added successfully!")
                st.experimental_rerun()
            else:
                st.error("Error adding transaction.")

    # List Transactions
    st.subheader("Transaction History")
    filter_options = ["None", "Last 7 days", "Only expenses", "Only income"]
    selected_filter = st.selectbox("Filter Transactions", filter_options)

    # Map Streamlit filter to service filter
    service_filter = "None"
    if selected_filter == "Last 7 days":
        service_filter = "last_7_days"
    elif selected_filter == "Only expenses":
        service_filter = "expenses_only"
    elif selected_filter == "Only income":
        service_filter = "income_only"
    
    transactions = transaction_service.get_transactions(service_filter)
    
    if transactions:
        # Convert to DataFrame for better display
        df = pd.DataFrame(transactions)
        # Format amount for display
        df['Amount (Rs)'] = df['amount_paisa'] / 100
        df['Date'] = pd.to_datetime(df['date_display']) # Ensure date is datetime object
        df = df[['Date', 'type', 'category', 'description', 'Amount (Rs)']]
        df.rename(columns={'type': 'Type', 'category': 'Category', 'description': 'Description'}, inplace=True)
        st.dataframe(df, use_container_width=True)
    else:
        st.info("No transactions recorded yet or matching filter criteria.")

elif page == "Budgets":
    st.header("Budgets")

    # Set/Update Budget Form
    st.subheader("Set/Update Budget")
    with st.form("set_budget_form"):
        category = st.selectbox("Category", budget_service.EXPENSE_CATEGORIES)
        amount = st.number_input("Monthly Budget Amount (Rs)", min_value=0.01, format="%.2f")
        submitted = st.form_submit_button("Set Budget")

        if submitted:
            if budget_service.set_budget(category, amount):
                st.success(f"Budget for {category} set to Rs {amount:.2f} successfully!")
                st.experimental_rerun()
            else:
                st.error("Error setting budget.")

    # View Budgets
    st.subheader("Detailed Budgets")
    budgets_data = budget_service.get_budgets_with_spent()
    budget_summary = budget_service.get_budget_summary()

    if budgets_data:
        # Display Budget Summary
        st.write(f"**Monthly Budget Summary ({budget_summary['month']})**")
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Budget", f"Rs {budget_summary['total_monthly_budget']:.2f}")
        with col2:
            st.metric("Total Spent", f"Rs {budget_summary['total_spent']:.2f}")
        with col3:
            st.metric("Total Remaining", f"Rs {budget_summary['total_remaining']:.2f}")
        with col4:
            st.metric("Overall Utilization", f"{budget_summary['overall_utilization']:.2f}%")
        
        if budget_summary['categories_over_budget']:
            st.warning("Categories Over Budget: " + ", ".join([f"{item['category']} (Over by Rs {item['over_by']:.2f})" for item in budget_summary['categories_over_budget']]))
        else:
            st.success("No categories are over budget. Good job!")

        # Display Detailed Budgets
        df_budgets = pd.DataFrame(budgets_data)
        st.dataframe(df_budgets, use_container_width=True)
    else:
        st.info("No budgets set yet.")

elif page == "Analytics":
    st.header("Analytics")

    # Month and Year selection
    current_date = datetime.now()
    month_options = {datetime(2000, i, 1).strftime('%B'): i for i in range(1, 13)}
    year_options = list(range(current_date.year - 5, current_date.year + 2))
    
    col_month, col_year = st.columns(2)
    with col_month:
        selected_month_name = st.selectbox("Select Month", list(month_options.keys()), index=current_date.month - 1)
        selected_month = month_options[selected_month_name]
    with col_year:
        selected_year = st.selectbox("Select Year", year_options, index=year_options.index(current_date.year))

    st.subheader(f"Financial Insights for {selected_month_name} {selected_year}")

    # Spending Analysis
    spending_data = analytics_service.get_spending_analysis(selected_month, selected_year)
    st.markdown("---")
    st.markdown("#### Spending Analysis")
    if spending_data.get("status"):
        st.info(spending_data["status"])
    else:
        st.write(f"Total Spending: **Rs {spending_data['total_spending']:.2f}**")
        st.write(f"Average Daily Expense: **Rs {spending_data['average_daily_expense']:.2f}**")
        
        st.write("Spending by Category:")
        df_spending_cat = pd.DataFrame(list(spending_data['spending_by_category'].items()), columns=['Category', 'Amount'])
        st.dataframe(df_spending_cat, use_container_width=True)
        st.write("Top 3 Spending Categories:")
        for item in spending_data['top_categories']:
            st.write(f"- {item['category']}: Rs {item['amount']:.2f}")

    # Income Analysis
    income_data = analytics_service.get_income_analysis(selected_month, selected_year)
    st.markdown("---")
    st.markdown("#### Income Analysis")
    if income_data.get("status"):
        st.info(income_data["status"])
    else:
        st.write(f"Total Income: **Rs {income_data['total_income']:.2f}**")
        st.write("Income by Source:")
        df_income_source = pd.DataFrame(list(income_data['income_by_source'].items()), columns=['Source', 'Amount'])
        st.dataframe(df_income_source, use_container_width=True)
        st.write(f"Income Stability: **{income_data['income_stability']}**")

    # Savings Analysis
    savings_data = analytics_service.get_savings_analysis(selected_month, selected_year)
    st.markdown("---")
    st.markdown("#### Savings Analysis")
    st.write(f"Monthly Savings: **Rs {savings_data['monthly_savings']:.2f}**")
    st.write(f"Savings Rate: **{savings_data['savings_rate']:.2f}%**")
    st.write("Savings Trend (Last 3 Months):")
    df_savings_trend = pd.DataFrame(savings_data['savings_trend_last_3_months'])
    st.dataframe(df_savings_trend, use_container_width=True)

    # Financial Health Score
    health_score_data = analytics_service.get_financial_health_score(selected_month, selected_year)
    st.markdown("---")
    st.markdown("#### Financial Health Score")
    st.write(f"Overall Financial Health Score: **{health_score_data['total_score']}/100**")
    st.write(f"Interpretation: **{health_score_data['interpretation']}**")
    st.write("Score Breakdown:")
    for key, value in health_score_data['score_breakdown'].items():
        st.write(f"- {key}: {value['score']}/{{{'30' if key=='Savings Rate' else '25' if key=='Budget Adherence' or key=='Income vs Expenses' else '20'}}}")
        if key == 'Savings Rate':
            st.write(f"  ({value['percentage']:.2f}%)")
        elif key == 'Budget Adherence' and value['over_budget_categories']:
            st.write(f"  (Over budget in: {', '.join(value['over_budget_categories'])})")
        elif key == 'Income vs Expenses':
            st.write(f"  ({value['status']})")
        elif key == 'Debt Management':
            st.write(f"  ({value['status']})")
    
    if health_score_data['recommendations']:
        st.write("Recommendations:")
        for rec in health_score_data['recommendations']:
            st.write(f"- {rec}")

    # Comprehensive Report (Can be displayed or generated for download)
    st.markdown("---")
    st.markdown("#### Comprehensive Report")
    report_data = analytics_service.get_comprehensive_report(selected_month, selected_year)
    st.json(report_data) # Display as JSON for now

elif page == "Data Management":
    st.header("Data Management")

    st.subheader("Export Data")
    col_exp1, col_exp2, col_exp3 = st.columns(3)
    with col_exp1:
        if st.button("Export Transactions (CSV)"):
            file_path, message = data_management_service.export_transactions_csv()
            if file_path:
                with open(file_path, "rb") as file:
                    st.download_button(label="Download CSV", data=file, file_name=os.path.basename(file_path), mime="text/csv")
                st.success(message)
            else:
                st.error(message)
    with col_exp2:
        if st.button("Export Transactions (JSON)"):
            file_path, message = data_management_service.export_transactions_json()
            if file_path:
                with open(file_path, "rb") as file:
                    st.download_button(label="Download JSON", data=file, file_name=os.path.basename(file_path), mime="application/json")
                st.success(message)
            else:
                st.error(message)
    with col_exp3:
        if st.button("Export Monthly Report (JSON)"):
            file_path, message = data_management_service.export_monthly_report_json(datetime.now().month, datetime.now().year)
            if file_path:
                with open(file_path, "rb") as file:
                    st.download_button(label="Download Report JSON", data=file, file_name=os.path.basename(file_path), mime="application/json")
                st.success(message)
            else:
                st.error(message)

    st.subheader("Import Transactions (CSV)")
    uploaded_file = st.file_uploader("Choose a CSV file", type="csv")
    if uploaded_file is not None:
        if st.button("Import Data"):
            success, message, errors = data_management_service.import_transactions_csv(uploaded_file)
            if success:
                st.success(message)
            else:
                st.error(message)
                for error in errors:
                    st.warning(error) # Display individual errors

    st.subheader("Backup System")
    col_backup1, col_backup2 = st.columns(2)
    with col_backup1:
        if st.button("Create Backup"):
            success, message = data_management_service.create_backup()
            if success:
                st.success(message)
                st.experimental_rerun()
            else:
                st.error(message)
    with col_backup2:
        st.write("Recent Backups:")
        backups = data_management_service.list_backups()
        if backups:
            df_backups = pd.DataFrame(backups)
            st.dataframe(df_backups, use_container_width=True)
        else:
            st.info("No backups found.")

    st.subheader("Data Validation")
    if st.button("Run Data Validation"):
        results = data_management_service.data_validation()
        if results['status'] == 'success':
            st.success(results['messages'][0])
        elif results['status'] == 'warning':
            st.warning(results['messages'][0])
        else:
            st.error(results['messages'][0])
        for msg in results['messages'][1:]:
            st.write(msg)
