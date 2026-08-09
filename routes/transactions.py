"""
Transaction routes: CRUD, search, filter, pagination, split, bulk delete, receipt upload.
"""

import os
from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify, current_app, send_file
from flask_login import login_required, current_user

from database import query_db, execute_db
from models.transaction import Transaction
from models.wallet import Wallet
from models.category import Category
from models.audit import AuditLog
from utils.helpers import allowed_file, generate_filename

bp = Blueprint("transactions", __name__)


@bp.route("/")
@login_required
def index():
    page = request.args.get("page", 1, type=int)
    query = request.args.get("q", "")
    type_filter = request.args.get("type", "")
    wallet_id = request.args.get("wallet", "", type=str)
    category_id = request.args.get("category", "", type=str)
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")

    wallets = Wallet.all_for_user(current_user.id)
    categories = Category.all_for_user(current_user.id)

    items, total, total_pages = Transaction.search(
        current_user.id, query, type_filter or None,
        int(wallet_id) if wallet_id else None,
        int(category_id) if category_id else None,
        date_from or None, date_to or None, page, 10
    )

    return render_template(
        "transactions/index.html",
        items=items, total=total, total_pages=total_pages, page=page,
        query=query, type_filter=type_filter, wallet_filter=wallet_id,
        category_filter=category_id, date_from=date_from, date_to=date_to,
        wallets=wallets, categories=categories, active_page="transactions",
    )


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
        date = request.form.get("date", datetime.now().strftime("%Y-%m-%d"))
        category_id = request.form.get("category_id", type=int)
        reference = request.form.get("reference", "").strip()
        tags = request.form.get("tags", "").strip()
        notes = request.form.get("notes", "").strip()

        if not wallet_id or not type_ or not amount or not description:
            flash("Wallet, type, amount, and description are required.", "error")
            return render_template("transactions/add.html", wallets=wallets, categories=categories, active_page="transactions")

        receipt_path = None
        receipt = request.files.get("receipt")
        if receipt and receipt.filename:
            if allowed_file(receipt.filename, current_app.config["ALLOWED_EXTENSIONS"]):
                filename = generate_filename(receipt.filename, "receipt")
                receipt_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "receipts")
                os.makedirs(receipt_dir, exist_ok=True)
                receipt.save(os.path.join(receipt_dir, filename))
                receipt_path = f"uploads/receipts/{filename}"

        tid = Transaction.create(
            current_user.id, wallet_id, type_, amount, description, date,
            category_id=category_id, reference=reference, tags=tags, notes=notes,
            receipt_path=receipt_path,
        )

        splits = request.form.getlist("split_category[]")
        split_amounts = request.form.getlist("split_amount[]")
        for i in range(min(len(splits), len(split_amounts))):
            if splits[i] and split_amounts[i]:
                try:
                    Transaction.add_split(tid, int(splits[i]), float(split_amounts[i]))
                except (ValueError, TypeError):
                    pass

        AuditLog.create(current_user.id, "create", "transactions",
                        f"Added transaction: {description} ({amount:.2f})", request.remote_addr)
        flash("Transaction added successfully.", "success")
        return redirect(url_for("transactions.index"))

    return render_template("transactions/add.html", wallets=wallets, categories=categories, active_page="transactions")


@bp.route("/<int:txn_id>/edit", methods=["GET", "POST"])
@login_required
def edit(txn_id):
    txn = Transaction.get(txn_id, current_user.id)
    if not txn:
        flash("Transaction not found.", "error")
        return redirect(url_for("transactions.index"))
    wallets = Wallet.all_for_user(current_user.id)
    categories = Category.all_for_user(current_user.id)
    if request.method == "POST":
        wallet_id = request.form.get("wallet_id", type=int)
        type_ = request.form.get("type")
        amount = request.form.get("amount", type=float)
        description = request.form.get("description", "").strip()
        date = request.form.get("date")
        category_id = request.form.get("category_id", type=int)
        reference = request.form.get("reference", "").strip()
        tags = request.form.get("tags", "").strip()
        notes = request.form.get("notes", "").strip()

        if not wallet_id or not type_ or not amount or not description:
            flash("Wallet, type, amount, and description are required.", "error")
            return render_template("transactions/edit.html", txn=txn, wallets=wallets, categories=categories, active_page="transactions")

        Transaction.update(txn_id, current_user.id, wallet_id, type_, amount, description, date,
                           category_id=category_id, reference=reference, tags=tags, notes=notes)
        AuditLog.create(current_user.id, "update", "transactions",
                        f"Edited transaction #{txn_id}", request.remote_addr)
        flash("Transaction updated.", "success")
        return redirect(url_for("transactions.index"))

    return render_template("transactions/edit.html", txn=txn, wallets=wallets, categories=categories, active_page="transactions")


@bp.route("/<int:txn_id>/delete", methods=["POST"])
@login_required
def delete(txn_id):
    Transaction.delete(txn_id, current_user.id)
    AuditLog.create(current_user.id, "delete", "transactions",
                    f"Deleted transaction #{txn_id}", request.remote_addr)
    flash("Transaction deleted.", "information")
    return redirect(url_for("transactions.index"))


@bp.route("/bulk-delete", methods=["POST"])
@login_required
def bulk_delete():
    ids = request.form.getlist("selected_ids", type=int)
    if ids:
        Transaction.bulk_delete(ids, current_user.id)
        AuditLog.create(current_user.id, "bulk_delete", "transactions",
                        f"Deleted {len(ids)} transactions", request.remote_addr)
        flash(f"{len(ids)} transactions deleted.", "information")
    return redirect(url_for("transactions.index"))
