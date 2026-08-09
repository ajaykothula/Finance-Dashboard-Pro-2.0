"""
Import routes: Universal Import Engine with column detection and mapping.
"""

import os
from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app, session
from flask_login import login_required, current_user

from database import query_db, execute_db
from utils.import_engine import read_file, detect_columns, parse_amount, parse_date, apply_mapping
from utils.helpers import allowed_file, generate_filename
from models.transaction import Transaction
from models.wallet import Wallet
from models.audit import AuditLog

bp = Blueprint("import", __name__)


@bp.route("/")
@login_required
def index():
    rows = query_db(
        "SELECT * FROM import_history WHERE user_id = ? ORDER BY created_at DESC LIMIT 20",
        (current_user.id,),
    )
    history = [dict(r) for r in rows]
    wallets = Wallet.all_for_user(current_user.id)
    return render_template("import/index.html", history=history, wallets=wallets, active_page="import")


@bp.route("/upload", methods=["GET", "POST"])
@login_required
def upload():
    wallets = Wallet.all_for_user(current_user.id)
    if request.method == "POST":
        file = request.files.get("file")
        if not file or not file.filename:
            flash("Please select a file.", "error")
            return redirect(url_for("import.upload"))
        if not allowed_file(file.filename, current_app.config["ALLOWED_EXTENSIONS"]):
            flash("Unsupported file type.", "error")
            return redirect(url_for("import.upload"))
        file_bytes = file.read()
        try:
            headers, data = read_file(file_bytes, file.filename)
        except Exception as e:
            flash(f"Error reading file: {e}", "error")
            return redirect(url_for("import.upload"))
        if not headers or not data:
            flash("File is empty or could not be parsed.", "error")
            return redirect(url_for("import.upload"))
        mapping, unmatched = detect_columns(headers)
        session["import_data"] = data
        session["import_mapping"] = mapping
        session["import_headers"] = headers
        session["import_filename"] = file.filename
        return render_template("import/preview.html", headers=headers, data=data[:20],
                               mapping=mapping, unmatched=unmatched, total_rows=len(data),
                               wallets=wallets, active_page="import")
    return render_template("import/upload.html", wallets=wallets, active_page="import")


@bp.route("/confirm", methods=["POST"])
@login_required
def confirm():
    data = session.get("import_data", [])
    mapping = session.get("import_mapping", {})
    if not data or not mapping:
        flash("No import data found. Please upload a file.", "error")
        return redirect(url_for("import.upload"))
    wallet_id = request.form.get("wallet_id", type=int)
    default_type = request.form.get("default_type", "expense")
    if not wallet_id:
        flash("A wallet is required for import.", "error")
        return redirect(url_for("import.upload"))

    user_mapping = {}
    for key in ["date", "amount", "description", "reference", "type", "category"]:
        val = request.form.get(f"map_{key}")
        if val:
            user_mapping[key] = val
    if user_mapping:
        mapping.update(user_mapping)

    imported = 0
    duplicates = 0
    for row in data:
        date = parse_date(row.get(mapping.get("date")))
        amount = parse_amount(row.get(mapping.get("amount")))
        desc = str(row.get(mapping.get("description"), "") or "Imported transaction")[:500]
        ref = str(row.get(mapping.get("reference"), "") or "")[:200]
        type_ = default_type
        type_val = row.get(mapping.get("type"))
        if type_val:
            tv = str(type_val).lower().strip()
            if "credit" in tv or "income" in tv or "cr" in tv:
                type_ = "income"
            elif "debit" in tv or "expense" in tv or "dr" in tv:
                type_ = "expense"

        existing = query_db(
            "SELECT id FROM transactions WHERE user_id = ? AND date = ? AND amount = ? AND description = ?",
            (current_user.id, date, amount, desc),
            one=True,
        )
        if existing:
            duplicates += 1
            continue

        if amount > 0:
            Transaction.create(current_user.id, wallet_id, type_, amount, desc, date, reference=ref)
            imported += 1

    execute_db(
        "INSERT INTO import_history (user_id, filename, source, total_rows, imported_rows, duplicate_rows, status) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (current_user.id, session.get("import_filename", "unknown"), "import",
         len(data), imported, duplicates, "completed"),
    )
    AuditLog.create(current_user.id, "import", "import",
                    f"Imported {imported} rows ({duplicates} duplicates)", request.remote_addr)
    session.pop("import_data", None)
    session.pop("import_mapping", None)
    session.pop("import_headers", None)
    session.pop("import_filename", None)
    flash(f"Import complete: {imported} imported, {duplicates} duplicates skipped.", "success")
    return redirect(url_for("import.index"))
