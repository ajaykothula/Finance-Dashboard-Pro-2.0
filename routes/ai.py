"""
AI Finance Assistant routes.
"""

from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user

from services.ai_finance import run_all_checks
from models.notification import Notification

bp = Blueprint("ai", __name__)


@bp.route("/")
@login_required
def index():
    alerts = run_all_checks(current_user.id)
    notifications = Notification.all_for_user(current_user.id, 50)
    return render_template("ai/index.html", alerts=alerts, notifications=notifications,
                           active_page="ai")


@bp.route("/refresh")
@login_required
def refresh():
    alerts = run_all_checks(current_user.id)
    return jsonify({"count": len(alerts), "alerts": alerts})


@bp.route("/notifications")
@login_required
def notifications():
    notifs = Notification.all_for_user(current_user.id, 50)
    return jsonify({"notifications": notifs, "unread": Notification.unread_count(current_user.id)})


@bp.route("/notifications/<int:nid>/read", methods=["POST"])
@login_required
def mark_read(nid):
    Notification.mark_read(nid)
    return jsonify({"success": True})


@bp.route("/notifications/read-all", methods=["POST"])
@login_required
def mark_all_read():
    Notification.mark_all_read(current_user.id)
    return jsonify({"success": True})
