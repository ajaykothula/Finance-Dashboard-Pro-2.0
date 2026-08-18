"""
Admin panel routes: user management, roles, permissions, audit logs, backup, mail settings, system logs.
"""

import os
from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user

from models.user import User
from models.audit import AuditLog
from database import query_db, execute_db
from services.backup import backup_database, list_backups, restore_database, delete_backup
from utils.helpers import format_datetime

bp = Blueprint("admin", __name__)


def admin_required(func):
    """Decorator to restrict access to admin users."""
    from functools import wraps

    @wraps(func)
    @login_required
    def wrapper(*args, **kwargs):
        if not current_user.is_admin():
            flash("Admin access required.", "error")
            return redirect(url_for("dashboard.index"))
        return func(*args, **kwargs)
    return wrapper


@bp.route("/")
@admin_required
def index():
    users = User.all()
    total_users = len(users)
    total_txns = query_db("SELECT COUNT(*) as c FROM transactions", one=True)["c"]
    total_wallets = query_db("SELECT COUNT(*) as c FROM wallets", one=True)["c"]
    return render_template("admin/index.html", users=users, total_users=total_users,
                           total_txns=total_txns, total_wallets=total_wallets,
                           active_page="admin")


@bp.route("/users")
@admin_required
def users():
    all_users = User.all()
    return render_template("admin/users.html", users=all_users, active_page="admin")


@bp.route("/users/<int:user_id>/role", methods=["POST"])
@admin_required
def set_role(user_id):
    role = request.form.get("role", "user")
    user = User.get(user_id)
    if user:
        user.set_role(role)
        AuditLog.create(current_user.id, "set_role", "admin",
                        f"Set role for {user.email} to {role}", request.remote_addr)
        flash(f"Role updated for {user.email}.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/users/<int:user_id>/toggle-active", methods=["POST"])
@admin_required
def toggle_active(user_id):
    user = User.get(user_id)
    if user:
        new_state = not user.is_active
        user.set_active(new_state)
        AuditLog.create(current_user.id, "toggle_active", "admin",
                        f"{'Activated' if new_state else 'Deactivated'} {user.email}",
                        request.remote_addr)
        flash(f"User {'activated' if new_state else 'deactivated'}.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/audit-logs")
@admin_required
def audit_logs():
    logs = AuditLog.all(200)
    return render_template("admin/audit_logs.html", logs=logs, active_page="admin")


@bp.route("/backup")
@admin_required
def backup():
    backups = list_backups()
    return render_template("admin/backup.html", backups=backups, active_page="admin")


@bp.route("/backup/create", methods=["POST"])
@admin_required
def create_backup():
    path = backup_database()
    if path:
        AuditLog.create(current_user.id, "backup", "admin",
                        f"Created backup: {os.path.basename(path)}", request.remote_addr)
        flash("Backup created.", "success")
    else:
        flash("Backup failed.", "error")
    return redirect(url_for("admin.backup"))


@bp.route("/backup/<path:backup_name>/restore", methods=["POST"])
@admin_required
def restore(backup_name):
    backup_dir = current_app.config["BACKUP_FOLDER"]
    path = os.path.join(backup_dir, backup_name)
    if restore_database(path):
        AuditLog.create(current_user.id, "restore", "admin",
                        f"Restored from {backup_name}", request.remote_addr)
        flash("Database restored.", "success")
    else:
        flash("Restore failed.", "error")
    return redirect(url_for("admin.backup"))


@bp.route("/backup/<path:backup_name>/delete", methods=["POST"])
@admin_required
def delete_backup_route(backup_name):
    backup_dir = current_app.config["BACKUP_FOLDER"]
    path = os.path.join(backup_dir, backup_name)
    if delete_backup(path):
        flash("Backup deleted.", "information")
    return redirect(url_for("admin.backup"))


@bp.route("/mail-settings", methods=["GET", "POST"])
@admin_required
def mail_settings():
    if request.method == "POST":
        AuditLog.create(current_user.id, "update_mail", "admin",
                        "Updated mail settings", request.remote_addr)
        flash("Mail settings saved (restart required).", "success")
        return redirect(url_for("admin.mail_settings"))
    return render_template("admin/mail_settings.html", active_page="admin")

@bp.route("/system-logs")
@admin_required
def system_logs():
    logs = AuditLog.all(500)
    return render_template("admin/system_logs.html", logs=logs, active_page="admin")
