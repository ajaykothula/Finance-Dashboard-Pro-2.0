"""Category model for income and expense classification."""

from database import query_db, execute_db


class Category:
    def __init__(self, id, user_id, name, type, color, icon, created_at):
        self.id = id
        self.user_id = user_id
        self.name = name
        self.type = type
        self.color = color
        self.icon = icon
        self.created_at = created_at

    @staticmethod
    def from_row(row):
        return Category(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            type=row["type"],
            color=row["color"],
            icon=row["icon"],
            created_at=row["created_at"],
        )

    @staticmethod
    def all_for_user(user_id):
        rows = query_db(
            "SELECT * FROM categories WHERE user_id = ? ORDER BY name", (user_id,)
        )
        return [Category.from_row(r) for r in rows]

    @staticmethod
    def by_type(user_id, type_):
        rows = query_db(
            "SELECT * FROM categories WHERE user_id = ? AND type = ? ORDER BY name",
            (user_id, type_),
        )
        return [Category.from_row(r) for r in rows]

    @staticmethod
    def get(category_id):
        row = query_db("SELECT * FROM categories WHERE id = ?", (category_id,), one=True)
        return Category.from_row(row) if row else None

    @staticmethod
    def create(user_id, name, type_, color="#6366f1", icon="circle"):
        return execute_db(
            "INSERT INTO categories (user_id, name, type, color, icon) VALUES (?, ?, ?, ?, ?)",
            (user_id, name, type_, color, icon),
        )

    @staticmethod
    def update(category_id, name, color, icon):
        execute_db(
            "UPDATE categories SET name = ?, color = ?, icon = ? WHERE id = ?",
            (name, color, icon, category_id),
        )

    @staticmethod
    def delete(category_id):
        execute_db("DELETE FROM categories WHERE id = ?", (category_id,))

    @staticmethod
    def ensure_defaults(user_id):
        """Create default categories for a new user if none exist."""
        existing = query_db("SELECT COUNT(*) as c FROM categories WHERE user_id = ?", (user_id,), one=True)
        if existing["c"] > 0:
            return
        defaults = [
            ("Salary", "income", "#10b981", "briefcase"),
            ("Freelance", "income", "#22c55e", "laptop"),
            ("Investments", "income", "#14b8a6", "trending-up"),
            ("Other Income", "income", "#84cc16", "plus-circle"),
            ("Food", "expense", "#ef4444", "utensils"),
            ("Transport", "expense", "#f97316", "car"),
            ("Shopping", "expense", "#ec4899", "shopping-bag"),
            ("Bills", "expense", "#f59e0b", "receipt"),
            ("Entertainment", "expense", "#8b5cf6", "film"),
            ("Health", "expense", "#06b6d4", "heart"),
            ("Education", "expense", "#3b82f6", "book-open"),
            ("Rent", "expense", "#6b7280", "home"),
            ("Other", "expense", "#9ca3af", "more-horizontal"),
        ]
        for name, type_, color, icon in defaults:
            execute_db(
                "INSERT INTO categories (user_id, name, type, color, icon) VALUES (?, ?, ?, ?, ?)",
                (user_id, name, type_, color, icon),
            )
