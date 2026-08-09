"""
Audit log routes.
"""

from flask import Blueprint, render_template
from flask_login import login_required, current_user

from models.audit import AuditLog

bp = Blueprint("audit", __name__)


@bp.route("/")
@login_required
def index():
    logs = AuditLog.for_user(current_user.id, 100)
    return render_template("audit/index.html", logs=logs, active_page="audit")
