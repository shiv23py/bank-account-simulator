
import streamlit as st
import sqlite3
from datetime import datetime
import os


# ==================================================
# TRANSACTION
# ==================================================

class Transaction:

    def __init__(
        self,
        transaction_id,
        transaction_type,
        amount,
        balance,
        from_account=None,
        to_account=None,
        description=""
    ):

        self.transaction_id = transaction_id
        self.transaction_type = transaction_type
        self.amount = amount
        self.balance = balance
        self.from_account = from_account
        self.to_account = to_account
        self.description = description
        self.timestamp = datetime.now()


# ==================================================
# ACCOUNT
# ==================================================

class Account:

    def __init__(self, account_id, holder_name):

        self.account_id = account_id
        self.holder_name = holder_name
        self._balance = 0.0
        self.transactions = []

    def get_balance(self):

        return self._balance


# ==================================================
# DATABASE
# ==================================================

class Database:

    def __init__(self, db_name="bank.db"):

        self.db_name = db_name
        self.create_tables()

    def connect(self):

        return sqlite3.connect(self.db_name)

    def create_tables(self):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS accounts (

                account_id TEXT PRIMARY KEY,

                holder_name TEXT NOT NULL,

                balance REAL NOT NULL DEFAULT 0,

                created_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS transactions (

                transaction_id TEXT PRIMARY KEY,

                account_id TEXT NOT NULL,

                transaction_type TEXT NOT NULL,

                amount REAL NOT NULL,

                balance_after REAL NOT NULL,

                from_account TEXT,

                to_account TEXT,

                description TEXT,

                timestamp TEXT NOT NULL
            )
        """)

        conn.commit()
        conn.close()

    # ----------------------------------------------
    # SAVE ACCOUNT
    # ----------------------------------------------

    def save_account(self, account):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO accounts
            (
                account_id,
                holder_name,
                balance,
                created_at
            )
            VALUES (?, ?, ?, ?)
        """, (

            account.account_id,
            account.holder_name,
            account.get_balance(),
            datetime.now().isoformat()

        ))

        conn.commit()
        conn.close()

    # ----------------------------------------------
    # UPDATE BALANCE
    # ----------------------------------------------

    def update_balance(self, account):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE accounts

            SET balance = ?

            WHERE account_id = ?
        """, (

            account.get_balance(),
            account.account_id

        ))

        conn.commit()
        conn.close()

    # ----------------------------------------------
    # SAVE TRANSACTION
    # ----------------------------------------------

    def save_transaction(
        self,
        transaction,
        account_id
    ):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO transactions
            (
                transaction_id,
                account_id,
                transaction_type,
                amount,
                balance_after,
                from_account,
                to_account,
                description,
                timestamp
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (

            transaction.transaction_id,
            account_id,
            transaction.transaction_type,
            transaction.amount,
            transaction.balance,
            transaction.from_account,
            transaction.to_account,
            transaction.description,
            transaction.timestamp.isoformat()

        ))

        conn.commit()
        conn.close()

    # ----------------------------------------------
    # GET ACCOUNTS
    # ----------------------------------------------

    def get_accounts(self):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                account_id,
                holder_name,
                balance
            FROM accounts
            ORDER BY account_id
        """)

        rows = cursor.fetchall()

        conn.close()

        return rows

    # ----------------------------------------------
    # GET TRANSACTIONS
    # ----------------------------------------------

    def get_transactions(self, account_id):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT

                transaction_id,

                transaction_type,

                amount,

                balance_after,

                from_account,

                to_account,

                description,

                timestamp

            FROM transactions

            WHERE account_id = ?

            ORDER BY timestamp DESC
        """, (account_id,))

        rows = cursor.fetchall()

        conn.close()

        return rows

    # ----------------------------------------------
    # NEXT TRANSACTION ID
    # ----------------------------------------------

    def next_transaction_id(self):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT transaction_id

            FROM transactions

            ORDER BY rowid DESC

            LIMIT 1
        """)

        row = cursor.fetchone()

        conn.close()

        if row is None:

            return "TXN00001"

        number = int(
            row[0].replace("TXN", "")
        )

        return f"TXN{number + 1:05d}"


# ==================================================
# BANK SERVICE
# ==================================================

class BankService:

    def __init__(self):

        self.db = Database()

    # ----------------------------------------------
    # CREATE ACCOUNT
    # ----------------------------------------------

    def create_account(
        self,
        account_id,
        holder_name
    ):

        account_id = account_id.strip()
        holder_name = holder_name.strip()

        if not account_id:

            raise ValueError(
                "Account ID cannot be empty."
            )

        if not holder_name:

            raise ValueError(
                "Holder name cannot be empty."
            )

        accounts = self.db.get_accounts()

        existing_ids = [
            row[0]
            for row in accounts
        ]

        if account_id in existing_ids:

            raise ValueError(
                f"Account {account_id} already exists."
            )

        account = Account(
            account_id,
            holder_name
        )

        self.db.save_account(account)

    # ----------------------------------------------
    # GET ACCOUNT
    # ----------------------------------------------

    def get_account(self, account_id):

        accounts = self.db.get_accounts()

        for row in accounts:

            if row[0] == account_id:

                return row

        raise ValueError(
            f"Account {account_id} does not exist."
        )

    # ----------------------------------------------
    # DEPOSIT
    # ----------------------------------------------

    def deposit(
        self,
        account_id,
        amount
    ):

        account = self.get_account(
            account_id
        )

        if amount <= 0:

            raise ValueError(
                "Amount must be greater than zero."
            )

        new_balance = account[2] + amount

        transaction_id = (
            self.db.next_transaction_id()
        )

        transaction = Transaction(

            transaction_id,

            "DEPOSIT",

            amount,

            new_balance,

            to_account=account_id,

            description=f"Deposit to {account_id}"
        )

        # Update database
        conn = self.db.connect()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE accounts

            SET balance = ?

            WHERE account_id = ?
        """, (
            new_balance,
            account_id
        ))

        cursor.execute("""
            INSERT INTO transactions
            (
                transaction_id,
                account_id,
                transaction_type,
                amount,
                balance_after,
                from_account,
                to_account,
                description,
                timestamp
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (

            transaction_id,

            account_id,

            "DEPOSIT",

            amount,

            new_balance,

            None,

            account_id,

            transaction.description,

            transaction.timestamp.isoformat()
        ))

        conn.commit()
        conn.close()

        return new_balance

    # ----------------------------------------------
    # WITHDRAW
    # ----------------------------------------------

    def withdraw(
        self,
        account_id,
        amount
    ):

        account = self.get_account(
            account_id
        )

        if amount <= 0:

            raise ValueError(
                "Amount must be greater than zero."
            )

        current_balance = account[2]

        if amount > current_balance:

            raise ValueError(
                "Insufficient balance."
            )

        new_balance = (
            current_balance - amount
        )

        transaction_id = (
            self.db.next_transaction_id()
        )

        conn = self.db.connect()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE accounts

            SET balance = ?

            WHERE account_id = ?
        """, (
            new_balance,
            account_id
        ))

        cursor.execute("""
            INSERT INTO transactions
            (
                transaction_id,
                account_id,
                transaction_type,
                amount,
                balance_after,
                from_account,
                to_account,
                description,
                timestamp
            )

            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (

            transaction_id,

            account_id,

            "WITHDRAW",

            amount,

            new_balance,

            account_id,

            None,

            f"Withdrawal from {account_id}",

            datetime.now().isoformat()
        ))

        conn.commit()
        conn.close()

        return new_balance

    # ----------------------------------------------
    # TRANSFER
    # ----------------------------------------------

    def transfer(
        self,
        from_id,
        to_id,
        amount
    ):

        if from_id == to_id:

            raise ValueError(
                "Cannot transfer to the same account."
            )

        sender = self.get_account(from_id)

        receiver = self.get_account(to_id)

        if amount <= 0:

            raise ValueError(
                "Amount must be greater than zero."
            )

        sender_balance = sender[2]
        receiver_balance = receiver[2]

        if amount > sender_balance:

            raise ValueError(
                "Insufficient balance."
            )

        sender_new_balance = (
            sender_balance - amount
        )

        receiver_new_balance = (
            receiver_balance + amount
        )

        sender_txn = (
            self.db.next_transaction_id()
        )

        receiver_txn = (
            f"TXN{int(sender_txn[3:]) + 1:05d}"
        )

        conn = self.db.connect()

        try:

            cursor = conn.cursor()

            cursor.execute("BEGIN")

            # Sender
            cursor.execute("""
                UPDATE accounts

                SET balance = ?

                WHERE account_id = ?
            """, (
                sender_new_balance,
                from_id
            ))

            # Receiver
            cursor.execute("""
                UPDATE accounts

                SET balance = ?

                WHERE account_id = ?
            """, (
                receiver_new_balance,
                to_id
            ))

            # Sender ledger
            cursor.execute("""
                INSERT INTO transactions
                (
                    transaction_id,
                    account_id,
                    transaction_type,
                    amount,
                    balance_after,
                    from_account,
                    to_account,
                    description,
                    timestamp
                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (

                sender_txn,

                from_id,

                "TRANSFER_OUT",

                amount,

                sender_new_balance,

                from_id,

                to_id,

                f"Transfer to {to_id}",

                datetime.now().isoformat()
            ))

            # Receiver ledger
            cursor.execute("""
                INSERT INTO transactions
                (
                    transaction_id,
                    account_id,
                    transaction_type,
                    amount,
                    balance_after,
                    from_account,
                    to_account,
                    description,
                    timestamp
                )

                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (

                receiver_txn,

                to_id,

                "TRANSFER_IN",

                amount,

                receiver_new_balance,

                from_id,

                to_id,

                f"Transfer from {from_id}",

                datetime.now().isoformat()
            ))

            conn.commit()

        except Exception:

            conn.rollback()

            raise

        finally:

            conn.close()

    # ----------------------------------------------
    # DASHBOARD
    # ----------------------------------------------

    def dashboard(self):

        accounts = self.db.get_accounts()

        total_accounts = len(accounts)

        total_balance = sum(
            row[2]
            for row in accounts
        )

        conn = self.db.connect()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*)
            FROM transactions
        """)

        total_transactions = (
            cursor.fetchone()[0]
        )

        conn.close()

        return (
            total_accounts,
            total_balance,
            total_transactions
        )


# ==================================================
# STREAMLIT CONFIG
# ==================================================

st.set_page_config(
    page_title="Bank Account Simulator",
    page_icon="🏦",
    layout="wide"
)


# ==================================================
# APP
# ==================================================

bank = BankService()


st.title("🏦 Bank Account Simulator")

st.caption(
    "OOP + SQLite Multi-Account Banking System"
)


# ==================================================
# DASHBOARD
# ==================================================

total_accounts, total_balance, total_transactions = (
    bank.dashboard()
)

col1, col2, col3 = st.columns(3)

with col1:

    st.metric(
        "Total Accounts",
        total_accounts
    )

with col2:

    st.metric(
        "Total Balance",
        f"₹{total_balance:,.2f}"
    )

with col3:

    st.metric(
        "Transactions",
        total_transactions
    )


st.divider()


# ==================================================
# SIDEBAR
# ==================================================

st.sidebar.title("Bank Operations")

operation = st.sidebar.radio(

    "Select Operation",

    [
        "Create Account",
        "Deposit",
        "Withdraw",
        "Transfer",
        "Account Details",
        "Transaction History",
        "All Accounts"
    ]
)


# ==================================================
# CREATE ACCOUNT
# ==================================================

if operation == "Create Account":

    st.header("➕ Create Account")

    account_id = st.text_input(
        "Account ID",
        placeholder="Example: A01"
    )

    holder_name = st.text_input(
        "Account Holder Name",
        placeholder="Example: Shivam"
    )

    if st.button(
        "Create Account",
        type="primary"
    ):

        try:

            bank.create_account(
                account_id,
                holder_name
            )

            st.success(
                f"Account {account_id} created successfully!"
            )

        except ValueError as e:

            st.error(str(e))


# ==================================================
# DEPOSIT
# ==================================================

elif operation == "Deposit":

    st.header("💰 Deposit Money")

    accounts = bank.db.get_accounts()

    if not accounts:

        st.warning(
            "No accounts available."
        )

    else:

        account_ids = [
            row[0]
            for row in accounts
        ]

        account_id = st.selectbox(
            "Select Account",
            account_ids
        )

        amount = st.number_input(
            "Deposit Amount",
            min_value=0.0,
            step=100.0
        )

        if st.button(
            "Deposit",
            type="primary"
        ):

            try:

                balance = bank.deposit(
                    account_id,
                    amount
                )

                st.success(
                    f"₹{amount:,.2f} deposited successfully!"
                )

                st.info(
                    f"New Balance: ₹{balance:,.2f}"
                )

            except ValueError as e:

                st.error(str(e))


# ==================================================
# WITHDRAW
# ==================================================

elif operation == "Withdraw":

    st.header("💸 Withdraw Money")

    accounts = bank.db.get_accounts()

    if not accounts:

        st.warning(
            "No accounts available."
        )

    else:

        account_ids = [
            row[0]
            for row in accounts
        ]

        account_id = st.selectbox(
            "Select Account",
            account_ids
        )

        amount = st.number_input(
            "Withdrawal Amount",
            min_value=0.0,
            step=100.0
        )

        if st.button(
            "Withdraw",
            type="primary"
        ):

            try:

                balance = bank.withdraw(
                    account_id,
                    amount
                )

                st.success(
                    f"₹{amount:,.2f} withdrawn successfully!"
                )

                st.info(
                    f"New Balance: ₹{balance:,.2f}"
                )

            except ValueError as e:

                st.error(str(e))


# ==================================================
# TRANSFER
# ==================================================

elif operation == "Transfer":

    st.header("🔄 Transfer Money")

    accounts = bank.db.get_accounts()

    if len(accounts) < 2:

        st.warning(
            "At least two accounts are required."
        )

    else:

        account_ids = [
            row[0]
            for row in accounts
        ]

        col1, col2 = st.columns(2)

        with col1:

            from_id = st.selectbox(
                "From Account",
                account_ids
            )

        with col2:

            to_id = st.selectbox(
                "To Account",
                account_ids
            )

        amount = st.number_input(
            "Transfer Amount",
            min_value=0.0,
            step=100.0
        )

        if st.button(
            "Transfer",
            type="primary"
        ):

            try:

                bank.transfer(
                    from_id,
                    to_id,
                    amount
                )

                st.success(
                    f"₹{amount:,.2f} transferred "
                    f"from {from_id} to {to_id}."
                )

            except ValueError as e:

                st.error(str(e))


# ==================================================
# ACCOUNT DETAILS
# ==================================================

elif operation == "Account Details":

    st.header("👤 Account Details")

    accounts = bank.db.get_accounts()

    if accounts:

        account_ids = [
            row[0]
            for row in accounts
        ]

        account_id = st.selectbox(
            "Select Account",
            account_ids
        )

        account = bank.get_account(
            account_id
        )

        col1, col2, col3 = st.columns(3)

        with col1:

            st.metric(
                "Account ID",
                account[0]
            )

        with col2:

            st.metric(
                "Holder",
                account[1]
            )

        with col3:

            st.metric(
                "Balance",
                f"₹{account[2]:,.2f}"
            )

    else:

        st.info(
            "No accounts available."
        )


# ==================================================
# TRANSACTION HISTORY
# ==================================================

elif operation == "Transaction History":

    st.header("📜 Transaction History")

    accounts = bank.db.get_accounts()

    if accounts:

        account_ids = [
            row[0]
            for row in accounts
        ]

        account_id = st.selectbox(
            "Select Account",
            account_ids
        )

        transactions = (
            bank.db.get_transactions(
                account_id
            )
        )

        if transactions:

            for transaction in transactions:

                (
                    txn_id,
                    txn_type,
                    amount,
                    balance,
                    from_account,
                    to_account,
                    description,
                    timestamp
                ) = transaction

                with st.container(
                    border=True
                ):

                    col1, col2, col3 = st.columns(3)

                    with col1:

                        st.write(
                            f"**{txn_type}**"
                        )

                        st.caption(
                            txn_id
                        )

                    with col2:

                        st.write(
                            f"Amount: ₹{amount:,.2f}"
                        )

                        st.caption(
                            timestamp[:19]
                        )

                    with col3:

                        st.write(
                            f"Balance: ₹{balance:,.2f}"
                        )

                    st.caption(
                        description
                    )

        else:

            st.info(
                "No transactions found."
            )

    else:

        st.info(
            "No accounts available."
        )


# ==================================================
# ALL ACCOUNTS
# ==================================================

elif operation == "All Accounts":

    st.header("🏦 All Accounts")

    accounts = bank.db.get_accounts()

    if accounts:

        for account in accounts:

            account_id, holder, balance = account

            with st.container(
                border=True
            ):

                col1, col2, col3 = st.columns(3)

                with col1:

                    st.write(
                        f"**{account_id}**"
                    )

                with col2:

                    st.write(
                        holder
                    )

                with col3:

                    st.write(
                        f"₹{balance:,.2f}"
                    )

    else:

        st.info(
            "No accounts available."
        )
