"""Recurring transaction model."""

from database import query_db, execute_db
from datetime import datetime, timedelta


class RecurringTransaction:
    def __init__(self, id, user_id, wallet_id, category_id, type, amount,
                 description, frequency, next_date, end_date, is_active, created_at):
        self.id = id
        self.user_id = user_id
        self.wallet_id = wallet_id
        self.category_id = category_id
        self.type = type
        self.amount = amount
        self.description = description
        self.frequency = frequency
        self.next_date = next_date
        self.end_date = end_date
        self.is_active = bool(is_active)
        self.created_at = created_at

    @staticmethod
    def from_row(row):
        return RecurringTransaction(
            id=row["id"],
            user_id=row["user_id"],
            wallet_id=row["wallet_id"],
            category_id=row["category_id"],
            type=row["type"],
            amount=row["amount"],
            description=row["description"],
            frequency=row["frequency"],
            next_date=row["next_date"],
            end_date=row["end_date"],
            is_active=row["is_active"],
            created_at=row["created_at"],
        )

    @staticmethod
    def all_for_user(user_id):
        rows = query_db(
            "SELECT r.*, w.name as wallet_name, c.name as category_name "
            "FROM recurring_transactions r "
            "LEFT JOIN wallets w ON r.wallet_id = w.id "
            "LEFT JOIN categories c ON r.category_id = c.id "
            "WHERE r.user_id = ? ORDER BY r.next_date ASC",
            (user_id,),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def get(recurring_id, user_id):
        row = query_db(
            "SELECT * FROM recurring_transactions WHERE id = ? AND user_id = ?",
            (recurring_id, user_id),
            one=True,
        )
        return dict(row) if row else None

    @staticmethod
    def create(user_id, wallet_id, type_, amount, description, frequency, next_date,
               category_id=None, end_date=None):
        return execute_db(
            "INSERT INTO recurring_transactions (user_id, wallet_id, category_id, type, amount, "
            "description, frequency, next_date, end_date) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, wallet_id, category_id, type_, amount, description, frequency, next_date, end_date),
        )

    @staticmethod
    def update(recurring_id, user_id, wallet_id, type_, amount, description, frequency,
               next_date, category_id=None, end_date=None):
        execute_db(
            "UPDATE recurring_transactions SET wallet_id = ?, category_id = ?, type = ?, amount = ?, "
            "description = ?, frequency = ?, next_date = ?, end_date = ? WHERE id = ? AND user_id = ?",
            (wallet_id, category_id, type_, amount, description, frequency, next_date, end_date,
             recurring_id, user_id),
        )

    @staticmethod
    def delete(recurring_id, user_id):
        execute_db("DELETE FROM recurring_transactions WHERE id = ? AND user_id = ?",
                  (recurring_id, user_id))

    @staticmethod
    def toggle(recurring_id, user_id, active):
        execute_db(
            "UPDATE recurring_transactions SET is_active = ? WHERE id = ? AND user_id = ?",
            (int(active), recurring_id, user_id),
        )

    @staticmethod
    def due_today():
        """Return recurring transactions due on or before today."""
        rows = query_db(
            "SELECT * FROM recurring_transactions WHERE is_active = 1 "
            "AND next_date <= date('now') "
            "AND (end_date IS NULL OR end_date >= date('now'))"
        )
        return [RecurringTransaction.from_row(r) for r in rows]

    @staticmethod
    def advance_next_date(recurring_id, frequency):
        """Advance the next_date based on frequency."""
        row = query_db("SELECT next_date FROM recurring_transactions WHERE id = ?",
                       (recurring_id,), one=True)
        if not row:
            return
        current = datetime.strptime(row["next_date"], "%Y-%m-%d")
        if frequency == "daily":
            new_date = current + timedelta(days=1)
        elif frequency == "weekly":
            new_date = current + timedelta(weeks=1)
        elif frequency == "monthly":
            new_date = current + timedelta(days=30)
        elif frequency == "yearly":
            new_date = current + timedelta(days=365)
        else:
            new_date = current + timedelta(days=30)
        execute_db(
            "UPDATE recurring_transactions SET next_date = ? WHERE id = ?",
            (new_date.strftime("%Y-%m-%d"), recurring_id),
        )
