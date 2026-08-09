"""Audit log model."""

from database import query_db, execute_db


class AuditLog:
    def __init__(self, id, user_id, action, module, details, ip_address, created_at):
        self.id = id
        self.user_id = user_id
        self.action = action
        self.module = module
        self.details = details
        self.ip_address = ip_address
        self.created_at = created_at

    @staticmethod
    def all(limit=100):
        rows = query_db(
            "SELECT a.*, u.name as user_name, u.email as user_email "
            "FROM audit_logs a LEFT JOIN users u ON a.user_id = u.id "
            "ORDER BY a.created_at DESC LIMIT ?",
            (limit,),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def for_user(user_id, limit=50):
        rows = query_db(
            "SELECT * FROM audit_logs WHERE user_id = ? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit),
        )
        return [dict(r) for r in rows]

    @staticmethod
    def create(user_id, action, module, details="", ip_address=""):
        return execute_db(
            "INSERT INTO audit_logs (user_id, action, module, details, ip_address) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, action, module, details, ip_address),
        )
