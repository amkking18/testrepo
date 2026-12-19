import streamlit as st


class InsufficientFunds(Exception):
    pass


class Account:
    def __init__(self, number, owner, balance=0.0):
        self.number = number
        self.owner = owner
        self.balance = float(balance)
        self.history = []
        if self.balance > 0:
            self.record("open", self.balance, "Initial deposit")

    def record(self, kind, amount, note=""):
        self.history.append({"type": kind, "amount": amount, "balance": self.balance, "note": note})

    def deposit(self, amount):
        amount = float(amount)
        if amount <= 0:
            raise ValueError("Deposit amount must be positive.")
        self.balance += amount
        self.record("deposit", amount)
        return self.balance

    def withdraw(self, amount):
        amount = float(amount)
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive.")
        if amount > self.balance:
            raise InsufficientFunds("Insufficient balance.")
        self.balance -= amount
        self.record("withdraw", amount)
        return self.balance

    def __str__(self):
        return f"Account {self.number} ({self.owner}) - Balance: {self.balance:.2f}"


class SavingsAccount(Account):
    minimum = 100.0

    def withdraw(self, amount):
        amount = float(amount)
        if self.balance - amount < self.minimum:
            raise InsufficientFunds(f"Savings account must keep at least {self.minimum:.2f}.")
        return super().withdraw(amount)


class Customer:
    def __init__(self, customer_id, name):
        self.customer_id = customer_id
        self.name = name
        self.accounts = []

    def __str__(self):
        return f"Customer {self.customer_id}: {self.name}"


class Bank:
    def __init__(self):
        self.customers = {}
        self.accounts = {}
        self.next_customer = 1
        self.next_account = 1001

    def register_customer(self, name):
        if not name.strip():
            raise ValueError("Customer name cannot be empty.")
        customer = Customer(self.next_customer, name.strip())
        self.customers[customer.customer_id] = customer
        self.next_customer += 1
        return customer

    def open_account(self, customer_id, kind="current", balance=0.0):
        customer = self.customers.get(customer_id)
        if customer is None:
            raise ValueError("Customer not found.")
        cls = SavingsAccount if kind == "savings" else Account
        account = cls(self.next_account, customer.name, balance)
        self.accounts[account.number] = account
        customer.accounts.append(account.number)
        self.next_account += 1
        return account

    def get_account(self, number):
        if number not in self.accounts:
            raise ValueError(f"Account {number} not found.")
        return self.accounts[number]

    def deposit(self, number, amount):
        return self.get_account(number).deposit(amount)

    def withdraw(self, number, amount):
        return self.get_account(number).withdraw(amount)

    def transfer(self, src, dst, amount):
        if src == dst:
            raise ValueError("Cannot transfer to the same account.")
        amount = float(amount)
        if amount <= 0:
            raise ValueError("Transfer amount must be positive.")
        self.get_account(src).withdraw(amount)
        self.get_account(dst).deposit(amount)
        self.get_account(src).history[-1]["note"] = f"Transfer to {dst}"
        self.get_account(dst).history[-1]["note"] = f"Transfer from {src}"
        return self.get_account(src).balance

    def history(self, number):
        return self.get_account(number).history

    def total_balance(self):
        return sum(a.balance for a in self.accounts.values())


import streamlit as st

if "bank" not in st.session_state:
    st.session_state.bank = Bank()
bank = st.session_state.bank

st.set_page_config(page_title="Banking System", page_icon="🏦", layout="wide")
st.title("🏦 Banking System")
st.caption("Customers, accounts, transfers and transaction history")


def label(account):
    return f"{account.number} - {account.owner} ({account.balance:,.2f})"


with st.sidebar:
    st.header("Bank overview")
    st.metric("Customers", len(bank.customers))
    st.metric("Accounts", len(bank.accounts))
    st.metric("Total money", f"{bank.total_balance():,.2f}")

tab1, tab2, tab3, tab4 = st.tabs(
    ["👤 Register customer", "🏦 Open account", "💸 Operations", "📊 History"]
)

with tab1:
    st.subheader("New customer")
    with st.form("register"):
        name = st.text_input("Customer name", placeholder="e.g. Abdo Khalil")
        ok = st.form_submit_button("Register")
    if ok:
        try:
            c = bank.register_customer(name)
            st.success(f"Welcome {c.name}! Your customer ID is {c.customer_id}.")
        except ValueError as e:
            st.error(str(e))

with tab2:
    st.subheader("Open an account")
    customers = list(bank.customers.values())
    if not customers:
        st.info("Register a customer first.")
    else:
        with st.form("open"):
            c = st.selectbox("Customer", customers, format_func=lambda x: f"{x.customer_id} - {x.name}")
            kind = st.selectbox("Account type", ["current", "savings"])
            start = st.number_input("Opening balance", min_value=0.0, step=100.0)
            ok = st.form_submit_button("Open account")
        if ok:
            a = bank.open_account(c.customer_id, kind, start)
            st.success(f"Account {a.number} opened for {c.name} with {a.balance:,.2f}.")

with tab3:
    st.subheader("Deposit, withdraw or transfer")
    accounts = list(bank.accounts.values())
    if not accounts:
        st.info("Open an account first.")
    else:
        op = st.radio("Operation", ["Deposit", "Withdraw", "Transfer"], horizontal=True)
        st.divider()

        if op == "Transfer":
            left, right = st.columns(2)
            with left:
                src = st.selectbox("From account", accounts, format_func=label)
            with right:
                dst = st.selectbox("To account", accounts, format_func=label)
            amount = st.number_input("Amount", min_value=0.0, step=50.0)
            if st.button("Send transfer", type="primary"):
                try:
                    new = bank.transfer(src.number, dst.number, amount)
                    st.success(f"Sent {amount:,.2f} to {dst.owner}. Your new balance: {new:,.2f}.")
                except (ValueError, InsufficientFunds) as e:
                    st.error(str(e))
        else:
            acc = st.selectbox("Account", accounts, format_func=label)
            amount = st.number_input("Amount", min_value=0.0, step=50.0)
            if st.button(op, type="primary"):
                try:
                    if op == "Deposit":
                        new = bank.deposit(acc.number, amount)
                    else:
                        new = bank.withdraw(acc.number, amount)
                    st.success(f"{op} of {amount:,.2f} done. Balance is now {new:,.2f}.")
                except (ValueError, InsufficientFunds) as e:
                    st.error(str(e))

with tab4:
    st.subheader("Balances and history")
    accounts = list(bank.accounts.values())
    if not accounts:
        st.info("Open an account first.")
    else:
        for a in accounts:
            st.write(f"**{a.number}** · {a.owner} · {a.balance:,.2f}")

        st.divider()
        acc = st.selectbox("Show history for", accounts, format_func=label)
        col1, col2 = st.columns(2)
        col1.metric("Balance", f"{acc.balance:,.2f}")
        col2.metric("Transactions", len(bank.history(acc.number)))
        rows = bank.history(acc.number)
        if rows:
            st.dataframe(rows, use_container_width=True)
        else:
            st.info("No transactions yet.")

