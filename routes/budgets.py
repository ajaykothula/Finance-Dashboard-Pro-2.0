"""
Budget routes: CRUD with progress and warnings.
"""

from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from models.budget import Budget
from models.category import Category
from models.audit import AuditLog

bp = Blueprint("budgets", __name__)


@bp.route("/")
@login_required
def index():
    budgets_progress = Budget.all_progress(current_user.id)
    categories = Category.all_for_user(current_user.id)
    return render_template("budget/index.html", budgets=budgets_progress,
                           categories=categories, active_page="budget")


@bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    categories = Category.all_for_user(current_user.id)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        period = request.form.get("period")
        limit = request.form.get("limit_amount", type=float)
        start_date = request.form.get("start_date", datetime.now().strftime("%Y-%m-%d"))
        end_date = request.form.get("end_date") or None
        category_id = request.form.get("category_id", type=int)
        if not name or not period or not limit:
            flash("Name, period, and limit are required.", "error")
            return render_template("budget/add.html", categories=categories, active_page="budget")
        Budget.create(current_user.id, name, period, limit, start_date, category_id, end_date)
        AuditLog.create(current_user.id, "create", "budgets",
                        f"Created budget: {name}", request.remote_addr)
        flash("Budget created.", "success")
        return redirect(url_for("budgets.index"))
    return render_template("budget/add.html", categories=categories, active_page="budget")


@bp.route("/<int:budget_id>/edit", methods=["GET", "POST"])
@login_required
def edit(budget_id):
    budget = Budget.get(budget_id, current_user.id)
    if not budget:
        flash("Budget not found.", "error")
        return redirect(url_for("budgets.index"))
    categories = Category.all_for_user(current_user.id)
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        period = request.form.get("period")
        limit = request.form.get("limit_amount", type=float)
        start_date = request.form.get("start_date")
        end_date = request.form.get("end_date") or None
        category_id = request.form.get("category_id", type=int)
        Budget.update(budget_id, current_user.id, name, period, limit, start_date, category_id, end_date)
        AuditLog.create(current_user.id, "update", "budgets",
                        f"Updated budget: {name}", request.remote_addr)
        flash("Budget updated.", "success")
        return redirect(url_for("budgets.index"))
    return render_template("budget/edit.html", budget=budget, categories=categories, active_page="budget")


@bp.route("/<int:budget_id>/delete", methods=["POST"])
@login_required
def delete(budget_id):
    Budget.delete(budget_id, current_user.id)
    AuditLog.create(current_user.id, "delete", "budgets",
                    f"Deleted budget #{budget_id}", request.remote_addr)
    flash("Budget deleted.", "information")
    return redirect(url_for("budgets.index"))
