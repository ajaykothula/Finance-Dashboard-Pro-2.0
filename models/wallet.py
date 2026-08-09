"""Wallet model with balance management and history tracking."""

from database import query_db, execute_db


class Wallet:
    def __init__(self, id, user_id, name, type, opening_balance, current_balance,
                 currency, description, color, created_at, updated_at):
        self.id = id
        self.user_id = user_id
        self.name = name
        self.type = type
        self.opening_balance = opening_balance
        self.current_balance = current_balance
        self.currency = currency
        self.description = description
        self.color = color
        self.created_at = created_at
        self.updated_at = updated_at

    @staticmethod
    def from_row(row):
        return Wallet(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            type=row["type"],
            opening_balance=row["opening_balance"],
            current_balance=row["current_balance"],
            currency=row["currency"],
            description=row["description"],
            color=row["color"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def all_for_user(user_id):
        rows = query_db("SELECT * FROM wallets WHERE user_id = ? ORDER BY name", (user_id,))
        return [Wallet.from_row(r) for r in rows]

    @staticmethod
    def get(wallet_id):
        row = query_db("SELECT * FROM wallets WHERE id = ?", (wallet_id,), one=True)
        return Wallet.from_row(row) if row else None

    @staticmethod
    def create(user_id, name, type_, opening_balance=0, currency="USD",
               description="", color="#6366f1"):
        wid = execute_db(
            "INSERT INTO wallets (user_id, name, type, opening_balance, current_balance, "
            "currency, description, color) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, name, type_, opening_balance, opening_balance, currency, description, color),
        )
        Wallet._log_history(wid, user_id, "created", None, opening_balance, "Opening balance")
        return wid

    @staticmethod
    def update(wallet_id, name, type_, opening_balance, currency, description, color):
        execute_db(
            "UPDATE wallets SET name = ?, type = ?, opening_balance = ?, currency = ?, "
            "description = ?, color = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (name, type_, opening_balance, currency, description, color, wallet_id),
        )

    @staticmethod
    def delete(wallet_id):
        execute_db("DELETE FROM wallets WHERE id = ?", (wallet_id,))

    @staticmethod
    def adjust_balance(wallet_id, user_id, delta, reference="transaction"):
        """Apply a signed delta to current_balance and log history."""
        wallet = Wallet.get(wallet_id)
        if not wallet:
            return None
        old_balance = wallet.current_balance
        new_balance = old_balance + delta
        execute_db(
            "UPDATE wallets SET current_balance = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_balance, wallet_id),
        )
        Wallet._log_history(wallet_id, user_id, "adjust", old_balance, new_balance, reference)
        return new_balance

    @staticmethod
    def recalculate_balance(wallet_id, user_id):
        """Recompute current_balance from opening + all transactions."""
        wallet = Wallet.get(wallet_id)
        if not wallet:
            return None
        income = query_db(
            "SELECT COALESCE(SUM(amount), 0) as total FROM transactions "
            "WHERE wallet_id = ? AND type = 'income'",
            (wallet_id,),
            one=True,
        )["total"]
        expense = query_db(
            "SELECT COALESCE(SUM(amount), 0) as total FROM transactions "
            "WHERE wallet_id = ? AND type = 'expense'",
            (wallet_id,),
            one=True,
        )["total"]
        new_balance = wallet.opening_balance + income - expense
        execute_db(
            "UPDATE wallets SET current_balance = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (new_balance, wallet_id),
        )
        Wallet._log_history(wallet_id, user_id, "recalculate", wallet.current_balance,
                            new_balance, "Recalculation")
        return new_balance

    @staticmethod
    def total_balance(user_id):
        row = query_db(
            "SELECT COALESCE(SUM(current_balance), 0) as total FROM wallets WHERE user_id = ?",
            (user_id,),
            one=True,
        )
        return row["total"]

    @staticmethod
    def history(wallet_id, user_id, limit=50):
        rows = query_db(
            "SELECT * FROM wallet_history WHERE wallet_id = ? AND user_id = ? "
            "ORDER BY created_at DESC LIMIT ?",
            (wallet_id, user_id, limit),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def _log_history(wallet_id, user_id, action, old_balance, new_balance, reference=""):
        execute_db(
            "INSERT INTO wallet_history (wallet_id, user_id, action, old_balance, "
            "new_balance, reference) VALUES (?, ?, ?, ?, ?, ?)",
            (wallet_id, user_id, action, old_balance, new_balance, reference),
        )
