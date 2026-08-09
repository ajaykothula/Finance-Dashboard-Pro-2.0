"""Savings goal model with progress and contributions."""

from database import query_db, execute_db


class SavingsGoal:
    def __init__(self, id, user_id, name, target_amount, current_amount,
                 target_date, description, color, is_complete, created_at, updated_at):
        self.id = id
        self.user_id = user_id
        self.name = name
        self.target_amount = target_amount
        self.current_amount = current_amount
        self.target_date = target_date
        self.description = description
        self.color = color
        self.is_complete = bool(is_complete)
        self.created_at = created_at
        self.updated_at = updated_at

    @staticmethod
    def from_row(row):
        return SavingsGoal(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            target_amount=row["target_amount"],
            current_amount=row["current_amount"],
            target_date=row["target_date"],
            description=row["description"],
            color=row["color"],
            is_complete=row["is_complete"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def all_for_user(user_id):
        rows = query_db(
            "SELECT * FROM savings_goals WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def get(goal_id, user_id):
        row = query_db(
            "SELECT * FROM savings_goals WHERE id = ? AND user_id = ?",
            (goal_id, user_id),
            one=True,
        )
        return dict(row) if row else None

    @staticmethod
    def create(user_id, name, target_amount, target_date=None, description="", color="#10b981"):
        return execute_db(
            "INSERT INTO savings_goals (user_id, name, target_amount, target_date, description, color) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (user_id, name, target_amount, target_date, description, color),
        )

    @staticmethod
    def update(goal_id, user_id, name, target_amount, target_date=None, description="", color="#10b981"):
        execute_db(
            "UPDATE savings_goals SET name = ?, target_amount = ?, target_date = ?, "
            "description = ?, color = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ?",
            (name, target_amount, target_date, description, color, goal_id, user_id),
        )

    @staticmethod
    def delete(goal_id, user_id):
        execute_db("DELETE FROM savings_goals WHERE id = ? AND user_id = ?", (goal_id, user_id))

    @staticmethod
    def add_contribution(goal_id, user_id, amount, date, notes=""):
        gid = execute_db(
            "INSERT INTO savings_contributions (goal_id, user_id, amount, date, notes) "
            "VALUES (?, ?, ?, ?, ?)",
            (goal_id, user_id, amount, date, notes),
        )
        execute_db(
            "UPDATE savings_goals SET current_amount = current_amount + ?, "
            "updated_at = CURRENT_TIMESTAMP WHERE id = ? AND user_id = ?",
            (amount, goal_id, user_id),
        )
        goal = SavingsGoal.get(goal_id, user_id)
        if goal and goal["current_amount"] >= goal["target_amount"]:
            execute_db(
                "UPDATE savings_goals SET is_complete = 1 WHERE id = ?",
                (goal_id,),
            )
        return gid

    @staticmethod
    def contributions(goal_id, user_id):
        rows = query_db(
            "SELECT * FROM savings_contributions WHERE goal_id = ? AND user_id = ? "
            "ORDER BY date DESC",
            (goal_id, user_id),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def progress(goal_id, user_id):
        goal = SavingsGoal.get(goal_id, user_id)
        if not goal:
            return None
        target = goal["target_amount"]
        current = goal["current_amount"]
        pct = (current / target * 100) if target > 0 else 0
        remaining = target - current
        return {
            "goal": goal,
            "percentage": round(min(pct, 100), 1),
            "remaining": remaining,
            "is_complete": goal["is_complete"] == 1,
        }
