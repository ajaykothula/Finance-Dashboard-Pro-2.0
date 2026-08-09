"""
Settings routes.
"""

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from database import query_db, execute_db
from models.audit import AuditLog

bp = Blueprint("settings", __name__)


@bp.route("/")
@login_required
def index():
    settings = {}
    rows = query_db("SELECT key, value FROM settings WHERE user_id = ?", (current_user.id,))
    for r in rows:
        settings[r["key"]] = r["value"]
    return render_template("settings/index.html", settings=settings, active_page="settings")


@bp.route("/update", methods=["POST"])
@login_required
def update():
    for key in request.form:
        if key.startswith("setting_"):
            val = request.form.get(key)
            setting_key = key.replace("setting_", "")
            existing = query_db("SELECT id FROM settings WHERE user_id = ? AND key = ?",
                                (current_user.id, setting_key), one=True)
            if existing:
                execute_db("UPDATE settings SET value = ? WHERE id = ?", (val, existing["id"]))
            else:
                execute_db("INSERT INTO settings (user_id, key, value) VALUES (?, ?, ?)",
                           (current_user.id, setting_key, val))
    AuditLog.create(current_user.id, "update_settings", "settings",
                    "Updated settings", request.remote_addr)
    flash("Settings saved.", "success")
    return redirect(url_for("settings.index"))
