"""Transfer model for wallet-to-wallet transfers."""

from database import query_db, execute_db
from models.wallet import Wallet


class Transfer:
    def __init__(self, id, user_id, from_wallet_id, to_wallet_id, amount, fee,
                 date, notes, created_at):
        self.id = id
        self.user_id = user_id
        self.from_wallet_id = from_wallet_id
        self.to_wallet_id = to_wallet_id
        self.amount = amount
        self.fee = fee
        self.date = date
        self.notes = notes
        self.created_at = created_at

    @staticmethod
    def from_row(row):
        return Transfer(
            id=row["id"],
            user_id=row["user_id"],
            from_wallet_id=row["from_wallet_id"],
            to_wallet_id=row["to_wallet_id"],
            amount=row["amount"],
            fee=row["fee"],
            date=row["date"],
            notes=row["notes"],
            created_at=row["created_at"],
        )

    @staticmethod
    def all_for_user(user_id, limit=50):
        rows = query_db(
            "SELECT tr.*, wf.name as from_name, wt.name as to_name "
            "FROM transfers tr "
            "LEFT JOIN wallets wf ON tr.from_wallet_id = wf.id "
            "LEFT JOIN wallets wt ON tr.to_wallet_id = wt.id "
            "WHERE tr.user_id = ? ORDER BY tr.date DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def create(user_id, from_wallet_id, to_wallet_id, amount, date, fee=0, notes=""):
        tid = execute_db(
            "INSERT INTO transfers (user_id, from_wallet_id, to_wallet_id, amount, fee, date, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, from_wallet_id, to_wallet_id, amount, fee, date, notes),
        )
        Wallet.adjust_balance(from_wallet_id, user_id, -(amount + fee), f"Transfer #{tid}")
        Wallet.adjust_balance(to_wallet_id, user_id, amount, f"Transfer #{tid}")
        return tid

    @staticmethod
    def delete(transfer_id, user_id):
        row = query_db(
            "SELECT * FROM transfers WHERE id = ? AND user_id = ?",
            (transfer_id, user_id),
            one=True,
        )
        if not row:
            return False
        Wallet.adjust_balance(row["from_wallet_id"], user_id,
                              row["amount"] + row["fee"], f"Delete transfer #{transfer_id}")
        Wallet.adjust_balance(row["to_wallet_id"], user_id, -row["amount"],
                              f"Delete transfer #{transfer_id}")
        execute_db("DELETE FROM transfers WHERE id = ? AND user_id = ?", (transfer_id, user_id))
        return True
