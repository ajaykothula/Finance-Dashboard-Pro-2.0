"""
Recurring transactions routes.
"""

from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from models.recurring import RecurringTransaction
from models.wallet import Wallet
from models.category import Category
from models.transaction import Transaction
from models.audit import AuditLog

bp = Blueprint("recurring", __name__)


@bp.route("/")
@login_required
def index():
    items = RecurringTransaction.all_for_user(current_user.id)
    return render_template("recurring/index.html", items=items, active_page="recurring")


@bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    wallets = Wallet.all_for_user(current_user.id)
    categories = Category.all_for_user(current_user.id)
    if request.method == "POST":
        wallet_id = request.form.get("wallet_id", type=int)
        type_ = request.form.get("type")
        amount = request.form.get("amount", type=float)
        description = request.form.get("description", "").strip()
        frequency = request.form.get("frequency")
        next_date = request.form.get("next_date")
        category_id = request.form.get("category_id", type=int)
        end_date = request.form.get("end_date") or None
        if not wallet_id or not type_ or not amount or not description or not frequency or not next_date:
            flash("All fields are required.", "error")
            return render_template("recurring/add.html", wallets=wallets, categories=categories, active_page="recurring")
        RecurringTransaction.create(current_user.id, wallet_id, type_, amount, description,
                                     frequency, next_date, category_id, end_date)
        AuditLog.create(current_user.id, "create", "recurring",
                        f"Created recurring: {description}", request.remote_addr)
        flash("Recurring transaction created.", "success")
        return redirect(url_for("recurring.index"))
    return render_template("recurring/add.html", wallets=wallets, categories=categories, active_page="recurring")


@bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit(item_id):
    item = RecurringTransaction.get(item_id, current_user.id)
    if not item:
        flash("Recurring transaction not found.", "error")
        return redirect(url_for("recurring.index"))
    wallets = Wallet.all_for_user(current_user.id)
    categories = Category.all_for_user(current_user.id)
    if request.method == "POST":
        wallet_id = request.form.get("wallet_id", type=int)
        type_ = request.form.get("type")
        amount = request.form.get("amount", type=float)
        description = request.form.get("description", "").strip()
        frequency = request.form.get("frequency")
        next_date = request.form.get("next_date")
        category_id = request.form.get("category_id", type=int)
        end_date = request.form.get("end_date") or None
        RecurringTransaction.update(item_id, current_user.id, wallet_id, type_, amount,
                                     description, frequency, next_date, category_id, end_date)
        AuditLog.create(current_user.id, "update", "recurring",
                        f"Updated recurring #{item_id}", request.remote_addr)
        flash("Recurring transaction updated.", "success")
        return redirect(url_for("recurring.index"))
    return render_template("recurring/edit.html", item=item, wallets=wallets, categories=categories, active_page="recurring")


@bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete(item_id):
    RecurringTransaction.delete(item_id, current_user.id)
    AuditLog.create(current_user.id, "delete", "recurring",
                    f"Deleted recurring #{item_id}", request.remote_addr)
    flash("Recurring transaction deleted.", "information")
    return redirect(url_for("recurring.index"))


@bp.route("/<int:item_id>/toggle", methods=["POST"])
@login_required
def toggle(item_id):
    item = RecurringTransaction.get(item_id, current_user.id)
    if not item:
        flash("Recurring transaction not found.", "error")
        return redirect(url_for("recurring.index"))
    new_state = not item["is_active"]
    RecurringTransaction.toggle(item_id, current_user.id, new_state)
    flash("Recurring transaction " + ("activated" if new_state else "paused") + ".", "information")
    return redirect(url_for("recurring.index"))


@bp.route("/process-due")
@login_required
def process_due():
    """Process all recurring transactions that are due today."""
    due = RecurringTransaction.due_today()
    count = 0
    for r in due:
        if r.user_id != current_user.id:
            continue
        Transaction.create(
            r.user_id, r.wallet_id, r.type, r.amount, r.description,
            r.next_date, category_id=r.category_id, is_recurring=1, recurring_id=r.id,
        )
        RecurringTransaction.advance_next_date(r.id, r.frequency)
        count += 1
    AuditLog.create(current_user.id, "process_recurring", "recurring",
                    f"Processed {count} due recurring transactions", request.remote_addr)
    flash(f"{count} recurring transactions processed.", "success")
    return redirect(url_for("recurring.index"))
