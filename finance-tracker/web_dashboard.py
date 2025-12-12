from flask import Flask, render_template, request, redirect, url_for, flash, send_file
from services import transaction_service
from services import budget_service
from services import analytics_service
from services.data_management_service import data_management_service # Import the instantiated service
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.urandom(24) # Used for flashing messages, sessions, etc.

@app.template_filter('datetime_local')
def datetime_local_filter(value):
    if value == 'now':
        return datetime.now().strftime("%Y-%m-%dT%H:%M")
    return value

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/transactions')
def list_transactions():
    filter_by = request.args.get('filter', 'None')
    transactions = transaction_service.get_transactions(filter_by)
    balance = transaction_service.get_monthly_balance()
    return render_template('transactions.html', 
                           transactions=transactions, 
                           balance=balance,
                           expense_categories=transaction_service.EXPENSE_CATEGORIES,
                           income_categories=transaction_service.INCOME_CATEGORIES,
                           current_filter=filter_by)

@app.route('/transactions/add', methods=['POST'])
def add_transaction():
    transaction_type = request.form['type']
    category = request.form['category']
    amount = request.form['amount']
    description = request.form['description']
    date_str = request.form['date']
    
    # Simple validation
    if not all([transaction_type, category, amount, description]):
        flash('All fields are required!', 'error')
        return redirect(url_for('list_transactions'))

    try:
        float(amount) # Ensure amount is a number
    except ValueError:
        flash('Invalid amount. Please enter a number.', 'error')
        return redirect(url_for('list_transactions'))

    if transaction_service.add_transaction(transaction_type, category, amount, description, date_str):
        flash('Transaction added successfully!', 'success')
    else:
        flash('Error adding transaction.', 'error')
    return redirect(url_for('list_transactions'))

@app.route('/budgets')
def list_budgets():
    budgets_data = budget_service.get_budgets_with_spent()
    budget_summary = budget_service.get_budget_summary()
    return render_template('budgets.html', 
                           budgets=budgets_data, 
                           budget_summary=budget_summary,
                           expense_categories=budget_service.EXPENSE_CATEGORIES)

@app.route('/budgets/set', methods=['POST'])
def set_budget():
    category = request.form['category']
    amount = request.form['amount']

    if not all([category, amount]):
        flash('Both category and amount are required!', 'error')
        return redirect(url_for('list_budgets'))
    
    try:
        float(amount)
    except ValueError:
        flash('Invalid amount. Please enter a number.', 'error')
        return redirect(url_for('list_budgets'))

    if budget_service.set_budget(category, amount):
        flash(f'Budget for {category} set to {float(amount):.2f} successfully!', 'success')
    else:
        flash('Error setting budget.', 'error')
    return redirect(url_for('list_budgets'))

@app.route('/analytics')
def view_analytics():
    # Get month and year from query parameters, default to current month/year
    month = request.args.get('month', type=int, default=datetime.now().month)
    year = request.args.get('year', type=int, default=datetime.now().year)

    spending_analysis_data = analytics_service.get_spending_analysis(month, year)
    income_analysis_data = analytics_service.get_income_analysis(month, year)
    savings_analysis_data = analytics_service.get_savings_analysis(month, year)
    financial_health_score_data = analytics_service.get_financial_health_score(month, year)
    comprehensive_report_data = analytics_service.get_comprehensive_report(month, year)

    # Prepare month/year for selection dropdowns
    current_date = datetime.now()
    months = [{'value': i, 'name': datetime(2000, i, 1).strftime('%B')} for i in range(1, 13)]
    years = list(range(current_date.year - 5, current_date.year + 2)) # e.g., last 5 years, current, next 1

    return render_template('analytics.html',
                           spending=spending_analysis_data,
                           income=income_analysis_data,
                           savings=savings_analysis_data,
                           health_score=financial_health_score_data,
                           report=comprehensive_report_data,
                           selected_month=month,
                           selected_year=year,
                           months=months,
                           years=years)

@app.route('/data_management')
def data_management_dashboard():
    backups = data_management_service.list_backups()
    return render_template('data_management.html', backups=backups)

@app.route('/export/transactions/<file_format>')
def export_transactions(file_format):
    if file_format == 'csv':
        file_path, message = data_management_service.export_transactions_csv()
        mimetype = 'text/csv'
    elif file_format == 'json':
        file_path, message = data_management_service.export_transactions_json()
        mimetype = 'application/json'
    else:
        flash('Invalid export format.', 'error')
        return redirect(url_for('data_management_dashboard'))

    if file_path:
        flash(message, 'success')
        return send_file(file_path, mimetype=mimetype, as_attachment=True, download_name=os.path.basename(file_path))
    else:
        flash(message, 'error')
        return redirect(url_for('data_management_dashboard'))

@app.route('/export/report/json')
def export_monthly_report():
    month = request.args.get('month', type=int, default=datetime.now().month)
    year = request.args.get('year', type=int, default=datetime.now().year)
    file_path, message = data_management_service.export_monthly_report_json(month, year)
    if file_path:
        flash(message, 'success')
        return send_file(file_path, mimetype='application/json', as_attachment=True, download_name=os.path.basename(file_path))
    else:
        flash(message, 'error')
        return redirect(url_for('data_management_dashboard'))

@app.route('/import/transactions/csv', methods=['POST'])
def import_transactions():
    if 'file' not in request.files:
        flash('No file part', 'error')
        return redirect(url_for('data_management_dashboard'))
    
    file = request.files['file']
    if file.filename == '':
        flash('No selected file', 'error')
        return redirect(url_for('data_management_dashboard'))

    success, message, errors = data_management_service.import_transactions_csv(file)
    if success:
        flash(message, 'success')
    else:
        flash(message, 'error')
        if errors:
            for error in errors[:5]: # Show first 5 errors
                flash(f"Import Error: {error}", 'error')

    return redirect(url_for('data_management_dashboard'))

@app.route('/backup/create')
def create_backup():
    success, message = data_management_service.create_backup()
    if success:
        flash(message, 'success')
    else:
        flash(message, 'error')
    return redirect(url_for('data_management_dashboard'))

@app.route('/data/validate')
def validate_data():
    results = data_management_service.data_validation()
    if results['status'] == 'success':
        flash(results['messages'][0], 'success')
    elif results['status'] == 'warning':
        flash(f"Data Validation Warning: {results['messages'][0]}", 'warning')
    else:
        flash(f"Data Validation Error: {results['messages'][0]}", 'error')
        for msg in results['messages'][1:]: # Show other error messages
            flash(msg, 'error')
    return redirect(url_for('data_management_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)