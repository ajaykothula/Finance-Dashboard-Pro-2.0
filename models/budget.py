"""Budget model with progress tracking and warnings."""

from database import query_db, execute_db
from datetime import datetime


class Budget:
    def __init__(self, id, user_id, category_id, name, period, limit_amount,
                 start_date, end_date, is_active, created_at):
        self.id = id
        self.user_id = user_id
        self.category_id = category_id
        self.name = name
        self.period = period
        self.limit_amount = limit_amount
        self.start_date = start_date
        self.end_date = end_date
        self.is_active = bool(is_active)
        self.created_at = created_at

    @staticmethod
    def from_row(row):
        return Budget(
            id=row["id"],
            user_id=row["user_id"],
            category_id=row["category_id"],
            name=row["name"],
            period=row["period"],
            limit_amount=row["limit_amount"],
            start_date=row["start_date"],
            end_date=row["end_date"],
            is_active=row["is_active"],
            created_at=row["created_at"],
        )

    @staticmethod
    def all_for_user(user_id):
        rows = query_db(
            "SELECT b.*, c.name as category_name "
            "FROM budgets b LEFT JOIN categories c ON b.category_id = c.id "
            "WHERE b.user_id = ? ORDER BY b.start_date DESC",
            (user_id,),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def get(budget_id, user_id):
        row = query_db(
            "SELECT b.*, c.name as category_name "
            "FROM budgets b LEFT JOIN categories c ON b.category_id = c.id "
            "WHERE b.id = ? AND b.user_id = ?",
            (budget_id, user_id),
            one=True,
        )
        return dict(row) if row else None

    @staticmethod
    def create(user_id, name, period, limit_amount, start_date, category_id=None, end_date=None):
        return execute_db(
            "INSERT INTO budgets (user_id, category_id, name, period, limit_amount, start_date, end_date) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, category_id, name, period, limit_amount, start_date, end_date),
        )

    @staticmethod
    def update(budget_id, user_id, name, period, limit_amount, start_date, category_id=None, end_date=None):
        execute_db(
            "UPDATE budgets SET category_id = ?, name = ?, period = ?, limit_amount = ?, "
            "start_date = ?, end_date = ? WHERE id = ? AND user_id = ?",
            (category_id, name, period, limit_amount, start_date, end_date, budget_id, user_id),
        )

    @staticmethod
    def delete(budget_id, user_id):
        execute_db("DELETE FROM budgets WHERE id = ? AND user_id = ?", (budget_id, user_id))

    @staticmethod
    def spent_amount(budget_id, user_id):
        budget = Budget.get(budget_id, user_id)
        if not budget:
            return 0
        sql = (
            "SELECT COALESCE(SUM(amount), 0) as total FROM transactions "
            "WHERE user_id = ? AND type = 'expense' AND date >= ?"
        )
        params = [user_id, budget["start_date"]]
        if budget["end_date"]:
            sql += " AND date <= ?"
            params.append(budget["end_date"])
        if budget["category_id"]:
            sql += " AND category_id = ?"
            params.append(budget["category_id"])
        return query_db(sql, params, one=True)["total"]

    @staticmethod
    def progress(budget_id, user_id):
        budget = Budget.get(budget_id, user_id)
        if not budget:
            return None
        spent = Budget.spent_amount(budget_id, user_id)
        limit = budget["limit_amount"]
        pct = (spent / limit * 100) if limit > 0 else 0
        remaining = limit - spent
        status = "on-track"
        if pct >= 100:
            status = "exceeded"
        elif pct >= 80:
            status = "warning"
        return {
            "budget": budget,
            "spent": spent,
            "remaining": remaining,
            "percentage": round(pct, 1),
            "status": status,
        }

    @staticmethod
    def all_progress(user_id):
        budgets = Budget.all_for_user(user_id)
        result = []
        for b in budgets:
            spent = 0
            sql = (
                "SELECT COALESCE(SUM(amount), 0) as total FROM transactions "
                "WHERE user_id = ? AND type = 'expense' AND date >= ?"
            )
            params = [user_id, b["start_date"]]
            if b["end_date"]:
                sql += " AND date <= ?"
                params.append(b["end_date"])
            if b["category_id"]:
                sql += " AND category_id = ?"
                params.append(b["category_id"])
            spent = query_db(sql, params, one=True)["total"]
            limit = b["limit_amount"]
            pct = (spent / limit * 100) if limit > 0 else 0
            status = "on-track"
            if pct >= 100:
                status = "exceeded"
            elif pct >= 80:
                status = "warning"
            result.append({
                "budget": b,
                "spent": spent,
                "remaining": limit - spent,
                "percentage": round(pct, 1),
                "status": status,
            })
        return result
