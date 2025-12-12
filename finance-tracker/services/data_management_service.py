import csv
import json
from datetime import datetime, timedelta
import os
import shutil # For zipping/unzipping backups

# Import necessary components from other services
from services.transaction_service import TRANSACTIONS_FILE, EXPENSE_CATEGORIES, INCOME_CATEGORIES
from services.budget_service import BUDGETS_FILE, EXPENSE_CATEGORIES as BUDGET_EXPENSE_CATEGORIES
from services.analytics_service import (
    _get_transactions_for_month, _get_expense_transactions_for_month, 
    _get_income_transactions_for_month, _get_previous_month_year,
    _load_budgets, _get_spent_by_category_for_month, _get_all_transactions
)

EXPORT_DIR = "exports"
BACKUPS_DIR = "backups"

class DataManagementService:
    def __init__(self):
        os.makedirs("database", exist_ok=True)
        os.makedirs(EXPORT_DIR, exist_ok=True)
        os.makedirs(BACKUPS_DIR, exist_ok=True)

    def _get_max_transaction_id(self):
        """Gets the next available transaction ID by finding the maximum existing ID."""
        max_id = 0
        if not os.path.exists(TRANSACTIONS_FILE):
            return 0
        try:
            with open(TRANSACTIONS_FILE, "r", newline="") as file:
                reader = csv.reader(file)
                for row in reader:
                    if len(row) > 0 and row[0].isdigit():
                        max_id = max(max_id, int(row[0]))
        except (IOError, ValueError):
            pass
        return max_id

    def export_transactions_csv(self):
        """Exports all transactions to a CSV file and returns the file path."""
        transactions = _get_all_transactions() # Using helper from analytics_service
        if not transactions:
            return None, "No transactions to export."

        filename = f"transactions_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        file_path = os.path.join(EXPORT_DIR, filename)

        try:
            with open(file_path, "w", newline="") as file:
                fieldnames = ["id", "date", "type", "category", "amount_paisa", "description"]
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                # Format date objects back to string for export
                formatted_transactions = []
                for t in transactions:
                    t_copy = t.copy()
                    t_copy["date"] = t_copy["date"].strftime("%Y-%m-%d %H:%M:%S")
                    formatted_transactions.append(t_copy)
                writer.writerows(formatted_transactions)
            return file_path, "Transactions exported successfully to CSV."
        except IOError as e:
            return None, f"Error exporting transactions to CSV: {e}"

    def export_transactions_json(self):
        """Exports all transactions to a JSON file and returns the file path."""
        transactions = _get_all_transactions()
        if not transactions:
            return None, "No transactions to export."

        filename = f"transactions_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        file_path = os.path.join(EXPORT_DIR, filename)

        try:
            # Format date objects back to string for export
            formatted_transactions = []
            for t in transactions:
                t_copy = t.copy()
                t_copy["date"] = t_copy["date"].strftime("%Y-%m-%d %H:%M:%S")
                formatted_transactions.append(t_copy)
            
            with open(file_path, "w") as file:
                json.dump(formatted_transactions, file, indent=4)
            return file_path, "Transactions exported successfully to JSON."
        except IOError as e:
            return None, f"Error exporting transactions to JSON: {e}"

    def export_monthly_report_json(self, month=None, year=None):
        """Exports a comprehensive monthly report to a JSON file and returns the file path."""
        if month is None: month = datetime.now().month
        if year is None: year = datetime.now().year

        month_year_str = datetime(year, month, 1).strftime('%B %Y')
        all_transactions = _get_all_transactions()
        
        report_data = {
            "report_period": month_year_str,
            "month_overview": {"month": month, "year": year},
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
        report_data["income_summary"] = {
            "total_income": total_income_paisa / 100,
            "income_by_source": {k: v / 100 for k, v in income_by_source.items()}
        }

        # --- Expense Summary ---
        expense_transactions = _get_expense_transactions_for_month(month, year, all_transactions)
        total_expenses_paisa = sum(t["amount_paisa"] for t in expense_transactions)
        spending_by_category = defaultdict(int)
        for t in expense_transactions:
            spending_by_category[t["category"]] += t["amount_paisa"]
        report_data["expense_summary"] = {
            "total_expenses": total_expenses_paisa / 100,
            "spending_by_category": {k: v / 100 for k, v in spending_by_category.items()}
        }

        # --- Budget Performance ---
        budgets_data = _load_budgets()
        spent_by_category_paisa = _get_spent_by_category_for_month(month, year, all_transactions)
        
        if budgets_data:
            report_data["budget_performance"]["budgets_set"] = True
            for category, budget_amount_paisa in budgets_data.items():
                spent_paisa = spent_by_category_paisa.get(category, 0)
                remaining_paisa = budget_amount_paisa - spent_paisa
                status = "OK" if remaining_paisa >= 0 else "OVER"
                report_data["budget_performance"]["data"].append({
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
        report_data["savings_achieved"] = {
            "monthly_savings": monthly_savings_paisa / 100,
            "savings_rate": savings_rate
        }

        # --- Top Transactions ---
        all_current_month_transactions = _get_transactions_for_month(month, year, all_transactions)
        if all_current_month_transactions:
            sorted_transactions = sorted(all_current_month_transactions, key=lambda x: abs(x["amount_paisa"]), reverse=True)[:3]
            report_data["top_transactions"] = [{
                "date": t['date'].strftime('%Y-%m-%d %H:%M:%S'), # Format date for JSON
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

        income_trend_status = "Stable"
        if total_income_paisa > total_prev_month_income_paisa: income_trend_status = f"Up by {(total_income_paisa - total_prev_month_income_paisa) / 100:.2f}"
        elif total_income_paisa < total_prev_month_income_paisa: income_trend_status = f"Down by {(total_prev_month_income_paisa - total_income_paisa) / 100:.2f}"
        
        expense_trend_status = "Stable"
        if total_expenses_paisa > total_prev_month_expenses_paisa: expense_trend_status = f"Up by {(total_expenses_paisa - total_prev_month_expenses_paisa) / 100:.2f}"
        elif total_expenses_paisa < total_prev_month_expenses_paisa: expense_trend_status = f"Down by {(total_prev_month_expenses_paisa - total_expenses_paisa) / 100:.2f}"
        
        report_data["trends"] = {
            "income_trend": income_trend_status,
            "expense_trend": expense_trend_status
        }

        # --- Next Month Projections ---
        projection = ""
        if total_income_paisa > total_expenses_paisa:
            projection = "Projected to have a surplus next month."
        elif total_expenses_paisa > total_income_paisa:
            projection = "Projected to have a deficit next month. Consider reviewing your spending."
        else:
            projection = "Projected to be balanced next month."
        report_data["next_month_projections"] = projection
        
        filename = f"monthly_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        file_path = os.path.join(EXPORT_DIR, filename)

        try:
            with open(file_path, "w") as file:
                json.dump(report_data, file, indent=4)
            return file_path, "Monthly report exported successfully to JSON."
        except IOError as e:
            return None, f"Error exporting monthly report to JSON: {e}"

    def import_transactions_csv(self, file_storage_object):
        """
        Imports transactions from an uploaded CSV file.
        file_storage_object is a Werkzeug FileStorage object from Flask request.
        """
        if not file_storage_object or not file_storage_object.filename:
            return None, "No file uploaded."

        if not file_storage_object.filename.endswith('.csv'):
            return None, "Invalid file type. Please upload a CSV file."

        stream = file_storage_object.stream
        reader = csv.reader(stream.read().decode('utf-8').splitlines())
        header = next(reader) # Skip header row

        transactions_to_import = []
        errors = []
        success_count = 0
        duplicate_count = 0

        existing_transactions = _get_all_transactions()
        # Create a set of existing transaction identifiers for quick lookup
        existing_identifiers = set()
        for t in existing_transactions:
            # Using a tuple of (date, type, category, amount, description) as a unique identifier
            # Adjust date for comparison if necessary (e.g., truncate time)
            existing_identifiers.add((t['date'].strftime("%Y-%m-%d %H:%M:%S"), t['type'], t['category'], t['amount_paisa'], t['description']))


        for i, row in enumerate(reader):
            if len(row) != 6:
                errors.append(f"Row {i+2}: Incorrect number of columns. Expected 6, got {len(row)} - {row}")
                continue
            
            try:
                # Assuming CSV format: id, date, type, category, amount_paisa, description
                # We will generate a new ID, so we only need to parse the rest
                # id = int(row[0]) # Ignore existing ID, generate new one
                date_str = row[1]
                trans_type = row[2]
                category = row[3]
                amount_paisa = int(float(row[4]) * 100) # Convert amount from float (Rs) to int (paisa)
                description = row[5]

                # Validation
                datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S") # Check date format
                if trans_type not in ["Expense", "Income"]:
                    errors.append(f"Row {i+2}: Invalid transaction type '{trans_type}'.")
                    continue
                if trans_type == "Expense" and category not in EXPENSE_CATEGORIES:
                    errors.append(f"Row {i+2}: Invalid expense category '{category}'.")
                    continue
                if trans_type == "Income" and category not in INCOME_CATEGORIES:
                    errors.append(f"Row {i+2}: Invalid income category '{category}'.")
                    continue
                if amount_paisa <= 0:
                    errors.append(f"Row {i+2}: Amount must be positive.")
                    continue

                # Check for duplicates before adding to the import list
                current_identifier = (date_str, trans_type, category, amount_paisa, description)
                if current_identifier in existing_identifiers:
                    duplicate_count += 1
                    continue # Skip duplicate
                
                transactions_to_import.append({
                    "date": date_str,
                    "type": trans_type,
                    "category": category,
                    "amount_paisa": amount_paisa,
                    "description": description
                })

            except ValueError as e:
                errors.append(f"Row {i+2}: Data conversion error - {e} - {row}")
            except IndexError as e:
                errors.append(f"Row {i+2}: Data format error - {e} - {row}")
        
        if errors:
            return None, f"Import failed with errors. First error: {errors[0]}", errors
        
        # If no errors, proceed with actual import
        max_id = self._get_max_transaction_id()
        try:
            with open(TRANSACTIONS_FILE, "a", newline="") as file:
                writer = csv.writer(file)
                for t in transactions_to_import:
                    max_id += 1
                    writer.writerow([
                        max_id, t["date"], t["type"], t["category"], t["amount_paisa"], t["description"]
                    ])
                    success_count += 1
            return True, f"Import successful: {success_count} new transactions added, {duplicate_count} duplicates skipped.", errors
        except IOError as e:
            return None, f"Error saving imported transactions: {e}", errors

    def create_backup(self):
        """Creates a timestamped backup of the database folder."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"finance_tracker_backup_{timestamp}"
        backup_path = os.path.join(BACKUPS_DIR, backup_name)

        try:
            shutil.make_archive(backup_path, 'zip', "database")
            # Cleanup old backups (keep last 10)
            self._cleanup_old_backups()
            return True, f"Backup created successfully: {backup_path}.zip"
        except Exception as e:
            return False, f"Error creating backup: {e}"

    def _cleanup_old_backups(self, keep_last=10):
        """Cleans up old backups, keeping only the most recent N."""
        backups = []
        for f in os.listdir(BACKUPS_DIR):
            if f.startswith("finance_tracker_backup_") and f.endswith(".zip"):
                file_path = os.path.join(BACKUPS_DIR, f)
                backups.append((os.path.getmtime(file_path), file_path))
        
        backups.sort(key=lambda x: x[0], reverse=True) # Sort by modification time, newest first

        for i, (mtime, file_path) in enumerate(backups):
            if i >= keep_last:
                os.remove(file_path)
                # print(f"Cleaned up old backup: {file_path}") # For logging
        return True

    def list_backups(self):
        """Lists available backups."""
        backup_files = []
        if not os.path.exists(BACKUPS_DIR):
            return []
        for f in os.listdir(BACKUPS_DIR):
            if f.startswith("finance_tracker_backup_") and f.endswith(".zip"):
                file_path = os.path.join(BACKUPS_DIR, f)
                backup_files.append({
                    "filename": f,
                    "size": os.path.getsize(file_path),
                    "created_at": datetime.fromtimestamp(os.path.getmtime(file_path)).strftime("%Y-%m-%d %H:%M:%S")
                })
        backup_files.sort(key=lambda x: x["created_at"], reverse=True)
        return backup_files

    def data_validation(self):
        """Performs data integrity checks and returns a report."""
        validation_results = {
            "status": "success",
            "messages": [],
            "issues_found": 0
        }

        transactions = _get_all_transactions()
        budgets = _load_budgets()

        # Check for missing data in transactions
        if not transactions:
            validation_results["status"] = "warning"
            validation_results["messages"].append("No transactions recorded.")
        
        # Check for invalid amounts (e.g., non-numeric, zero/negative if not allowed)
        for t in transactions:
            if t["amount_paisa"] <= 0:
                validation_results["status"] = "warning"
                validation_results["issues_found"] += 1
                validation_results["messages"].append(f"Transaction ID {t['id']}: Amount is zero or negative (Rs {t['amount_paisa'] / 100:.2f}).")
            
            # Check for valid categories
            if t["type"] == "Expense" and t["category"] not in EXPENSE_CATEGORIES:
                validation_results["status"] = "warning"
                validation_results["issues_found"] += 1
                validation_results["messages"].append(f"Transaction ID {t['id']}: Unknown expense category '{t['category']}'.")
            elif t["type"] == "Income" and t["category"] not in INCOME_CATEGORIES:
                validation_results["status"] = "warning"
                validation_results["issues_found"] += 1
                validation_results["messages"].append(f"Transaction ID {t['id']}: Unknown income category '{t['category']}'.")

        # Check for missing data in budgets
        if not budgets:
            validation_results["status"] = "warning"
            validation_results["messages"].append("No budgets set.")
        
        # Check for invalid budget amounts
        for category, amount_paisa in budgets.items():
            if amount_paisa <= 0:
                validation_results["status"] = "warning"
                validation_results["issues_found"] += 1
                validation_results["messages"].append(f"Budget for '{category}': Amount is zero or negative (Rs {amount_paisa / 100:.2f}).")

        if validation_results["issues_found"] > 0:
            validation_results["status"] = "error"
            validation_results["messages"].insert(0, f"Found {validation_results['issues_found']} data integrity issues.")
        elif not validation_results["messages"]: # If no issues and no warnings
             validation_results["messages"].append("No major data integrity issues found.")

        return validation_results

data_management_service = DataManagementService() # Instantiate the service
