import csv
import os
from subscription_plan import StandardPlan
from trial_plan import TrialPlan
from enterprise_plan import EnterprisePlan
from customer import Customer

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PLANS_FILE = os.path.join(DATA_DIR, "plans.csv")
CUSTOMERS_FILE = os.path.join(DATA_DIR, "customers.csv")


def save_data(plans, customers):
    # ---- save plans ----
    with open(PLANS_FILE, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["type", "plan_name", "monthly_price", "max_mem", "trial_days", "account_manager"])

        for plan in plans.values():
            if isinstance(plan, TrialPlan):
                writer.writerow(["trial", plan.plan_name, plan.monthly_price, plan.max_mem, plan.trial_days, ""])
            elif isinstance(plan, EnterprisePlan):
                writer.writerow(["enterprise", plan.plan_name, plan.monthly_price, plan.max_mem, "", plan.account_manager])
            elif isinstance(plan, StandardPlan):
                writer.writerow(["standard", plan.plan_name, plan.monthly_price, plan.max_mem, "", ""])

    # ---- save customers ----
    with open(CUSTOMERS_FILE, mode="w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["name", "email", "balance", "subscribed_plan_name", "current_members"])

        for customer in customers.values():
            plan_name = customer._subscribed_plan.plan_name if customer._subscribed_plan else ""
            writer.writerow([customer.name, customer._email, customer.balance, plan_name, customer._current_members])

    print("Data saved successfully.")


def load_data():
    plans = {}
    customers = {}

    # ---- load plans ----
    if os.path.exists(PLANS_FILE):
        with open(PLANS_FILE, mode="r", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                plan_type = row["type"]
                plan_name = row["plan_name"]
                monthly_price = int(row["monthly_price"])
                max_mem = int(row["max_mem"])

                if plan_type == "trial":
                    trial_days = int(row["trial_days"])
                    plan = TrialPlan(plan_name, monthly_price, max_mem, trial_days)
                elif plan_type == "enterprise":
                    account_manager = row["account_manager"]
                    plan = EnterprisePlan(plan_name, monthly_price, max_mem, account_manager)
                elif plan_type == "standard":
                    plan = StandardPlan(plan_name, monthly_price, max_mem)
                else:
                    continue

                plans[plan_name] = plan

    # ---- load customers ----
    if os.path.exists(CUSTOMERS_FILE):
        with open(CUSTOMERS_FILE, mode="r", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                name = row["name"]
                email = row["email"]
                balance = int(row["balance"])

                customer = Customer(name, email, balance)

                subscribed_plan_name = row["subscribed_plan_name"]
                if subscribed_plan_name and subscribed_plan_name in plans:
                    customer._subscribed_plan = plans[subscribed_plan_name]

                customer._current_members = int(row["current_members"]) if row["current_members"] else 0

                customers[name] = customer

    print("Data loaded successfully.")
    return plans, customers


# was: plans = {}, customers = {}
# now: load whatever was saved last time, instead of starting empty
plans, customers = load_data()


def create_plan():
    print("\n1) Standard Plan")
    print("2) Trial Plan")
    print("3) Enterprise Plan")
    choice = input("Choose plan type (1/2/3): ")

    plan_name = input("Enter plan name: ")
    monthly_price = int(input("Enter monthly price: "))
    max_mem = int(input("Enter max members: "))

    if choice == "1":
        new_plan = StandardPlan(plan_name, monthly_price, max_mem)
    elif choice == "2":
        trial_days = int(input("Enter trial days: "))
        new_plan = TrialPlan(plan_name, monthly_price, max_mem, trial_days)
    elif choice == "3":
        account_manager = input("Enter account manager name: ")
        new_plan = EnterprisePlan(plan_name, monthly_price, max_mem, account_manager)
    else:
        print("Invalid choice — plan not created.")
        return

    plans[plan_name] = new_plan
    print(f"Plan '{plan_name}' created successfully.")


def create_customer():
    name = input("Enter customer name: ")
    email = input("Enter customer email: ")
    customer = Customer(name, email, 0)
    customers[name] = customer
    print(f"Customer '{name}' created successfully.")


def subscribe_customer():
    if not customers:
        print("No customers exist yet — create one first.")
        return
    if not plans:
        print("No plans exist yet — create one first.")
        return

    cust_name = input(f"Enter customer name {list(customers.keys())}: ")
    plan_name = input(f"Enter plan name {list(plans.keys())}: ")

    customer = customers.get(cust_name)
    plan = plans.get(plan_name)

    if customer is None:
        print("Customer not found.")
        return
    if plan is None:
        print("Plan not found.")
        return

    customer.subscribe(plan)


def add_team_members():
    if not customers:
        print("No customers exist yet.")
        return

    cust_name = input(f"Enter customer name {list(customers.keys())}: ")
    customer = customers.get(cust_name)
    if customer is None:
        print("Customer not found.")
        return

    count = int(input("Enter number of team members to add: "))
    customer.add_team_members(count)


def bill_customer():
    if not customers:
        print("No customers exist yet.")
        return

    cust_name = input(f"Enter customer name {list(customers.keys())}: ")
    customer = customers.get(cust_name)
    if customer is None:
        print("Customer not found.")
        return

    customer.monthly_bill()
    print(f"Current balance: {customer.balance}")


def make_payment():
    if not customers:
        print("No customers exist yet.")
        return

    cust_name = input(f"Enter customer name {list(customers.keys())}: ")
    customer = customers.get(cust_name)
    if customer is None:
        print("Customer not found.")
        return

    amount = int(input("Enter payment amount: "))
    customer.record_payment(amount)
    print(f"Current balance: {customer.balance}")


def show_billing_report():
    if not plans:
        print("No plans exist yet.")
        return

    print("\n--- Billing Summary Report ---")
    for plan in plans.values():
        print(plan.billing_summary())


def show_customers():
    if not customers:
        print("No customers exist yet.")
        return

    print("\n--- Customer Report ---")
    for customer in customers.values():
        plan_name = customer._subscribed_plan.plan_name if customer._subscribed_plan else "No plan"
        print(f"{customer.name} | Email: {customer._email} | Plan: {plan_name} | Balance: {customer.balance}")


def main_menu():
    while True:
        print("\n===== SUBSCRIPTION BILLING SYSTEM =====")
        print("1) Create a Plan")
        print("2) Create a Customer")
        print("3) Subscribe Customer to a Plan")
        print("4) Add Team Members to Customer")
        print("5) Bill Customer (Monthly Charge)")
        print("6) Record a Payment")
        print("7) Show Billing Report (all plans)")
        print("8) Show Customer Report (all customers)")
        print("9) Save Data")
        print("10) Exit")

        choice = input("Choose an option: ")

        if choice == "1":
            create_plan()
        elif choice == "2":
            create_customer()
        elif choice == "3":
            subscribe_customer()
        elif choice == "4":
            add_team_members()
        elif choice == "5":
            bill_customer()
        elif choice == "6":
            make_payment()
        elif choice == "7":
            show_billing_report()
        elif choice == "8":
            show_customers()
        elif choice == "9":
            save_data(plans, customers)
        elif choice == "10":
            print("Exiting. Goodbye!")
            break
        else:
            print("Invalid option, try again.")


if __name__ == "__main__":
    main_menu()