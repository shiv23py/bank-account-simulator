
from models import Account, Transaction
from database import Database
from datetime import datetime


class BankService:

    def __init__(self, db_name="bank.db"):

        self.db = Database(db_name)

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

        if self.db.get_account(account_id):
            raise ValueError(
                f"Account {account_id} already exists."
            )

        account = Account(
            account_id,
            holder_name
        )

        self.db.save_account(account)

    def get_account(self, account_id):

        account = self.db.get_account(account_id)

        if account is None:
            raise ValueError(
                f"Account {account_id} does not exist."
            )

        return account

    def deposit(self, account_id, amount):

        account = self.get_account(account_id)

        if amount <= 0:
            raise ValueError(
                "Amount must be greater than zero."
            )

        new_balance = account[2] + amount

        transaction_id = (
            self.db.next_transaction_id()
        )

        conn = self.db.connect()

        try:

            cursor = conn.cursor()

            cursor.execute("BEGIN")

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
                    to_account,
                    description,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                transaction_id,
                account_id,
                "DEPOSIT",
                amount,
                new_balance,
                account_id,
                f"Deposit to {account_id}",
                datetime.now().isoformat()
            ))

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        return new_balance

    def withdraw(self, account_id, amount):

        account = self.get_account(account_id)

        if amount <= 0:
            raise ValueError(
                "Amount must be greater than zero."
            )

        if amount > account[2]:
            raise ValueError(
                "Insufficient balance."
            )

        new_balance = account[2] - amount

        transaction_id = (
            self.db.next_transaction_id()
        )

        conn = self.db.connect()

        try:

            cursor = conn.cursor()

            cursor.execute("BEGIN")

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
                    description,
                    timestamp
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                transaction_id,
                account_id,
                "WITHDRAW",
                amount,
                new_balance,
                account_id,
                f"Withdrawal from {account_id}",
                datetime.now().isoformat()
            ))

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

        return new_balance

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

        if amount > sender[2]:
            raise ValueError(
                "Insufficient balance."
            )

        sender_balance = sender[2] - amount
        receiver_balance = receiver[2] + amount

        sender_txn = self.db.next_transaction_id()

        receiver_number = (
            int(sender_txn[3:]) + 1
        )

        receiver_txn = (
            f"TXN{receiver_number:05d}"
        )

        conn = self.db.connect()

        try:

            cursor = conn.cursor()

            cursor.execute("BEGIN")

            cursor.execute("""
                UPDATE accounts
                SET balance = ?
                WHERE account_id = ?
            """, (
                sender_balance,
                from_id
            ))

            cursor.execute("""
                UPDATE accounts
                SET balance = ?
                WHERE account_id = ?
            """, (
                receiver_balance,
                to_id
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
                sender_txn,
                from_id,
                "TRANSFER_OUT",
                amount,
                sender_balance,
                from_id,
                to_id,
                f"Transfer to {to_id}",
                datetime.now().isoformat()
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
                receiver_txn,
                to_id,
                "TRANSFER_IN",
                amount,
                receiver_balance,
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

        return True
