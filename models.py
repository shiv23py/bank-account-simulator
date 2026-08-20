
from datetime import datetime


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


class Account:

    def __init__(self, account_id, holder_name):

        self.account_id = account_id
        self.holder_name = holder_name
        self._balance = 0.0
        self.transactions = []

    def get_balance(self):

        return self._balance

    def deposit(self, amount):

        if amount <= 0:
            raise ValueError(
                "Deposit amount must be greater than zero."
            )

        self._balance += amount

    def withdraw(self, amount):

        if amount <= 0:
            raise ValueError(
                "Withdrawal amount must be greater than zero."
            )

        if amount > self._balance:
            raise ValueError(
                "Insufficient balance."
            )

        self._balance -= amount
