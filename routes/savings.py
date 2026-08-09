"""
Savings goals routes: CRUD with progress and contributions.
"""

from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from models.savings_goal import SavingsGoal
from models.audit import AuditLog

bp = Blueprint("savings", __name__)


@bp.route("/")
@login_required
def index():
    goals = SavingsGoal.all_for_user(current_user.id)
    progress_list = [SavingsGoal.progress(g["id"], current_user.id) for g in goals]
    return render_template("savings/index.html", goals=goals, progress_list=progress_list,
                           active_page="savings")


@bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        target = request.form.get("target_amount", type=float)
        target_date = request.form.get("target_date") or None
        description = request.form.get("description", "").strip()
        color = request.form.get("color", "#10b981")
        if not name or not target:
            flash("Name and target amount are required.", "error")
            return render_template("savings/add.html", active_page="savings")
        SavingsGoal.create(current_user.id, name, target, target_date, description, color)
        AuditLog.create(current_user.id, "create", "savings",
                        f"Created goal: {name}", request.remote_addr)
        flash("Savings goal created.", "success")
        return redirect(url_for("savings.index"))
    return render_template("savings/add.html", active_page="savings")


@bp.route("/<int:goal_id>/edit", methods=["GET", "POST"])
@login_required
def edit(goal_id):
    goal = SavingsGoal.get(goal_id, current_user.id)
    if not goal:
        flash("Goal not found.", "error")
        return redirect(url_for("savings.index"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        target = request.form.get("target_amount", type=float)
        target_date = request.form.get("target_date") or None
        description = request.form.get("description", "").strip()
        color = request.form.get("color", "#10b981")
        SavingsGoal.update(goal_id, current_user.id, name, target, target_date, description, color)
        AuditLog.create(current_user.id, "update", "savings",
                        f"Updated goal: {name}", request.remote_addr)
        flash("Goal updated.", "success")
        return redirect(url_for("savings.index"))
    return render_template("savings/edit.html", goal=goal, active_page="savings")


@bp.route("/<int:goal_id>/delete", methods=["POST"])
@login_required
def delete(goal_id):
    SavingsGoal.delete(goal_id, current_user.id)
    AuditLog.create(current_user.id, "delete", "savings",
                    f"Deleted goal #{goal_id}", request.remote_addr)
    flash("Goal deleted.", "information")
    return redirect(url_for("savings.index"))


@bp.route("/<int:goal_id>/contribute", methods=["POST"])
@login_required
def contribute(goal_id):
    amount = request.form.get("amount", type=float)
    date = request.form.get("date", datetime.now().strftime("%Y-%m-%d"))
    notes = request.form.get("notes", "").strip()
    if not amount or amount <= 0:
        flash("Valid amount is required.", "error")
        return redirect(url_for("savings.index"))
    SavingsGoal.add_contribution(goal_id, current_user.id, amount, date, notes)
    AuditLog.create(current_user.id, "contribute", "savings",
                    f"Contributed {amount:.2f} to goal #{goal_id}", request.remote_addr)
    flash("Contribution added.", "success")
    return redirect(url_for("savings.index"))
