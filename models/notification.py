"""Notification model."""

from database import query_db, execute_db


class Notification:
    def __init__(self, id, user_id, title, message, priority, category, is_read, created_at):
        self.id = id
        self.user_id = user_id
        self.title = title
        self.message = message
        self.priority = priority
        self.category = category
        self.is_read = bool(is_read)
        self.created_at = created_at

    @staticmethod
    def all_for_user(user_id, limit=50):
        rows = query_db(
            "SELECT * FROM notifications WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def unread_count(user_id):
        row = query_db(
            "SELECT COUNT(*) as c FROM notifications WHERE user_id = ? AND is_read = 0",
            (user_id,),
            one=True,
        )
        return row["c"]

    @staticmethod
    def create(user_id, title, message, priority="information", category="general"):
        return execute_db(
            "INSERT INTO notifications (user_id, title, message, priority, category) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, title, message, priority, category),
        )

    @staticmethod
    def mark_read(notification_id):
        execute_db("UPDATE notifications SET is_read = 1 WHERE id = ?", (notification_id,))

    @staticmethod
    def mark_all_read(user_id):
        execute_db("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (user_id,))

    @staticmethod
    def delete(notification_id, user_id):
        execute_db("DELETE FROM notifications WHERE id = ? AND user_id = ?",
                  (notification_id, user_id))
