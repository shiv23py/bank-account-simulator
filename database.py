
import sqlite3
from datetime import datetime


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

    def get_account(self, account_id):

        conn = self.connect()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                account_id,
                holder_name,
                balance
            FROM accounts
            WHERE account_id = ?
        """, (account_id,))

        row = cursor.fetchone()

        conn.close()

        return row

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
