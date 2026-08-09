"""Transaction model with CRUD, search, filter, and split support."""

from database import query_db, execute_db
from models.wallet import Wallet


class Transaction:
    def __init__(self, id, user_id, wallet_id, category_id, type, amount,
                 description, reference, date, tags, notes, receipt_path,
                 is_recurring, recurring_id, split_parent_id, created_at, updated_at):
        self.id = id
        self.user_id = user_id
        self.wallet_id = wallet_id
        self.category_id = category_id
        self.type = type
        self.amount = amount
        self.description = description
        self.reference = reference
        self.date = date
        self.tags = tags
        self.notes = notes
        self.receipt_path = receipt_path
        self.is_recurring = bool(is_recurring)
        self.recurring_id = recurring_id
        self.split_parent_id = split_parent_id
        self.created_at = created_at
        self.updated_at = updated_at

    @staticmethod
    def from_row(row):
        return Transaction(
            id=row["id"],
            user_id=row["user_id"],
            wallet_id=row["wallet_id"],
            category_id=row["category_id"],
            type=row["type"],
            amount=row["amount"],
            description=row["description"],
            reference=row["reference"],
            date=row["date"],
            tags=row["tags"],
            notes=row["notes"],
            receipt_path=row["receipt_path"],
            is_recurring=row["is_recurring"],
            recurring_id=row["recurring_id"],
            split_parent_id=row["split_parent_id"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def get(transaction_id, user_id):
        row = query_db(
            "SELECT * FROM transactions WHERE id = ? AND user_id = ?",
            (transaction_id, user_id),
            one=True,
        )
        return Transaction.from_row(row) if row else None

    @staticmethod
    def create(user_id, wallet_id, type_, amount, description, date,
               category_id=None, reference="", tags="", notes="", receipt_path=None,
               is_recurring=0, recurring_id=None, split_parent_id=None):
        tid = execute_db(
            "INSERT INTO transactions (user_id, wallet_id, category_id, type, amount, "
            "description, reference, date, tags, notes, receipt_path, is_recurring, "
            "recurring_id, split_parent_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (user_id, wallet_id, category_id, type_, amount, description, reference,
             date, tags, notes, receipt_path, is_recurring, recurring_id, split_parent_id),
        )
        if type_ == "income":
            Wallet.adjust_balance(wallet_id, user_id, amount, f"Transaction #{tid}")
        elif type_ == "expense":
            Wallet.adjust_balance(wallet_id, user_id, -amount, f"Transaction #{tid}")
        return tid

    @staticmethod
    def update(transaction_id, user_id, wallet_id, type_, amount, description, date,
                category_id=None, reference="", tags="", notes=""):
        txn = Transaction.get(transaction_id, user_id)
        if not txn:
            return False
        if txn.type == "income":
            Wallet.adjust_balance(txn.wallet_id, user_id, -txn.amount, f"Edit #{transaction_id}")
        elif txn.type == "expense":
            Wallet.adjust_balance(txn.wallet_id, user_id, txn.amount, f"Edit #{transaction_id}")
        execute_db(
            "UPDATE transactions SET wallet_id = ?, category_id = ?, type = ?, amount = ?, "
            "description = ?, reference = ?, date = ?, tags = ?, notes = ?, "
            "updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ?",
            (wallet_id, category_id, type_, amount, description, reference, date,
             tags, notes, transaction_id, user_id),
        )
        if type_ == "income":
            Wallet.adjust_balance(wallet_id, user_id, amount, f"Edit #{transaction_id}")
        elif type_ == "expense":
            Wallet.adjust_balance(wallet_id, user_id, -amount, f"Edit #{transaction_id}")
        return True

    @staticmethod
    def delete(transaction_id, user_id):
        txn = Transaction.get(transaction_id, user_id)
        if not txn:
            return False
        if txn.type == "income":
            Wallet.adjust_balance(txn.wallet_id, user_id, -txn.amount, f"Delete #{transaction_id}")
        elif txn.type == "expense":
            Wallet.adjust_balance(txn.wallet_id, user_id, txn.amount, f"Delete #{transaction_id}")
        execute_db("DELETE FROM transactions WHERE id = ? AND user_id = ?",
                  (transaction_id, user_id))
        return True

    @staticmethod
    def bulk_delete(transaction_ids, user_id):
        for tid in transaction_ids:
            Transaction.delete(tid, user_id)

    @staticmethod
    def search(user_id, query="", type_filter=None, wallet_id=None,
               category_id=None, date_from=None, date_to=None, page=1, per_page=10):
        sql = (
            "SELECT t.*, c.name as category_name, w.name as wallet_name "
            "FROM transactions t "
            "LEFT JOIN categories c ON t.category_id = c.id "
            "LEFT JOIN wallets w ON t.wallet_id = w.id "
            "WHERE t.user_id = ? AND t.split_parent_id IS NULL"
        )
        params = [user_id]
        if query:
            sql += " AND (t.description LIKE ? OR t.reference LIKE ? OR t.tags LIKE ?)"
            like = f"%{query}%"
            params.extend([like, like, like])
        if type_filter:
            sql += " AND t.type = ?"
            params.append(type_filter)
        if wallet_id:
            sql += " AND t.wallet_id = ?"
            params.append(wallet_id)
        if category_id:
            sql += " AND t.category_id = ?"
            params.append(category_id)
        if date_from:
            sql += " AND t.date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND t.date <= ?"
            params.append(date_to)
        count_sql = f"SELECT COUNT(*) as c FROM ({sql})"
        total = query_db(count_sql, params, one=True)["c"]
        offset = (page - 1) * per_page
        sql += " ORDER BY t.date DESC, t.created_at DESC LIMIT ? OFFSET ?"
        params.extend([per_page, offset])
        rows = query_db(sql, params)
        items = [dict(r) for r in rows]
        total_pages = (total + per_page - 1) // per_page
        return items, total, total_pages

    @staticmethod
    def recent(user_id, limit=5):
        rows = query_db(
            "SELECT t.*, c.name as category_name, w.name as wallet_name "
            "FROM transactions t "
            "LEFT JOIN categories c ON t.category_id = c.id "
            "LEFT JOIN wallets w ON t.wallet_id = w.id "
            "WHERE t.user_id = ? AND t.split_parent_id IS NULL "
            "ORDER BY t.date DESC, t.created_at DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def splits(parent_id):
        rows = query_db(
            "SELECT ts.*, c.name as category_name "
            "FROM transaction_splits ts "
            "LEFT JOIN categories c ON ts.category_id = c.id "
            "WHERE ts.parent_id = ?",
            (parent_id,),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def add_split(parent_id, category_id, amount, description=""):
        return execute_db(
            "INSERT INTO transaction_splits (parent_id, category_id, amount, description) "
            "VALUES (?, ?, ?, ?)",
            (parent_id, category_id, amount, description),
        )

    @staticmethod
    def income_expense_summary(user_id, date_from=None, date_to=None):
        sql = (
            "SELECT type, COALESCE(SUM(amount), 0) as total FROM transactions "
            "WHERE user_id = ? AND split_parent_id IS NULL"
        )
        params = [user_id]
        if date_from:
            sql += " AND date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND date <= ?"
            params.append(date_to)
        sql += " GROUP BY type"
        rows = query_db(sql, params)
        income = 0
        expense = 0
        for r in rows:
            if r["type"] == "income":
                income = r["total"]
            elif r["type"] == "expense":
                expense = r["total"]
        return income, expense

    @staticmethod
    def monthly_trend(user_id, months=6):
        rows = query_db(
            "SELECT strftime('%Y-%m', date) as month, "
            "SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income, "
            "SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expense "
            "FROM transactions WHERE user_id = ? AND split_parent_id IS NULL "
            "AND date >= date('now', ?) "
            "GROUP BY month ORDER BY month",
            (user_id, f"-{months} months"),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def category_breakdown(user_id, type_="expense", date_from=None, date_to=None):
        sql = (
            "SELECT c.name, c.color, COALESCE(SUM(t.amount), 0) as total "
            "FROM transactions t "
            "LEFT JOIN categories c ON t.category_id = c.id "
            "WHERE t.user_id = ? AND t.type = ? AND t.split_parent_id IS NULL"
        )
        params = [user_id, type_]
        if date_from:
            sql += " AND t.date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND t.date <= ?"
            params.append(date_to)
        sql += " GROUP BY c.id, c.name, c.color ORDER BY total DESC"
        rows = query_db(sql, params)
        return [dict(r) for r in rows]
