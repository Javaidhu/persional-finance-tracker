import questionary
from rich.console import Console
from rich.panel import Panel

from features.transactions import transactions
from features.budgets import budgets
from features.analytics import analytics
from features.data_management import data_management # Import the new data_management module

def main():
    """Main function to run the Personal Finance Tracker CLI."""
    console = Console()
    console.print(Panel("Welcome to the Personal Finance Tracker!", title="[bold green]PFT[/bold green]"))

    while True:
        choice = questionary.select(
            "What would you like to do?",
            choices=[
                "Manage transactions",
                "Manage budgets",
                "View analytics",
                "Manage data & export", # New option
                "Exit"
            ]
        ).ask()

        if choice == "Manage transactions":
            transactions.manage_transactions()
        elif choice == "Manage budgets":
            budgets.manage_budgets()
        elif choice == "View analytics":
            analytics.manage_analytics()
        elif choice == "Manage data & export": # New call
            data_management.manage_data_management()
        elif choice == "Exit" or choice is None:
            console.print("Goodbye!", style="bold red")
            break

if __name__ == "__main__":
    main()