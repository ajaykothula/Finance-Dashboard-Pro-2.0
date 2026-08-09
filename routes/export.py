"""
Export routes: Export transactions, wallets, budgets to Excel/CSV.
"""

from flask import Blueprint, send_file, redirect, url_for, flash, make_response
from flask_login import login_required, current_user
from datetime import datetime

from database import query_db
from models.transaction import Transaction
from models.wallet import Wallet
from models.budget import Budget
from models.savings_goal import SavingsGoal
from utils.exporters import export_to_excel, export_to_csv

bp = Blueprint("export", __name__)


@bp.route("/")
def index():
    return redirect(url_for("export.transactions", fmt="excel"))


@bp.route("/transactions/<fmt>")
@login_required
def transactions(fmt):
    rows = query_db(
        "SELECT t.date, t.type, t.amount, t.description, t.reference, "
        "c.name as category, w.name as wallet, t.tags, t.notes "
        "FROM transactions t "
        "LEFT JOIN categories c ON t.category_id = c.id "
        "LEFT JOIN wallets w ON t.wallet_id = w.id "
        "WHERE t.user_id = ? AND t.split_parent_id IS NULL "
        "ORDER BY t.date DESC",
        (current_user.id,),
    )
    data = [dict(r) for r in rows]
    headers = ["date", "type", "amount", "description", "reference", "category", "wallet", "tags", "notes"]
    if fmt == "excel":
        content = export_to_excel(data, headers, "Transactions")
        resp = make_response(content)
        resp.headers["Content-Type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        resp.headers["Content-Disposition"] = f"attachment; filename=transactions_{datetime.now().strftime('%Y%m%d')}.xlsx"
    elif fmt == "csv":
        content = export_to_csv(data, headers)
        resp = make_response(content)
        resp.headers["Content-Type"] = "text/csv"
        resp.headers["Content-Disposition"] = f"attachment; filename=transactions_{datetime.now().strftime('%Y%m%d')}.csv"
    else:
        flash("Unsupported format.", "error")
        return redirect(url_for("dashboard.index"))
    return resp


@bp.route("/wallets/<fmt>")
@login_required
def wallets(fmt):
    ws = Wallet.all_for_user(current_user.id)
    data = [{"name": w.name, "type": w.type, "opening_balance": w.opening_balance,
             "current_balance": w.current_balance, "currency": w.currency} for w in ws]
    headers = ["name", "type", "opening_balance", "current_balance", "currency"]
    if fmt == "excel":
        content = export_to_excel(data, headers, "Wallets")
        resp = make_response(content)
        resp.headers["Content-Type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        resp.headers["Content-Disposition"] = f"attachment; filename=wallets_{datetime.now().strftime('%Y%m%d')}.xlsx"
    elif fmt == "csv":
        content = export_to_csv(data, headers)
        resp = make_response(content)
        resp.headers["Content-Type"] = "text/csv"
        resp.headers["Content-Disposition"] = f"attachment; filename=wallets_{datetime.now().strftime('%Y%m%d')}.csv"
    else:
        flash("Unsupported format.", "error")
        return redirect(url_for("dashboard.index"))
    return resp


@bp.route("/budgets/<fmt>")
@login_required
def budgets(fmt):
    bps = Budget.all_progress(current_user.id)
    data = [{"name": bp["budget"]["name"], "period": bp["budget"]["period"],
             "limit": bp["budget"]["limit_amount"], "spent": bp["spent"],
             "remaining": bp["remaining"], "percentage": bp["percentage"],
             "status": bp["status"]} for bp in bps]
    headers = ["name", "period", "limit", "spent", "remaining", "percentage", "status"]
    if fmt == "excel":
        content = export_to_excel(data, headers, "Budgets")
        resp = make_response(content)
        resp.headers["Content-Type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        resp.headers["Content-Disposition"] = f"attachment; filename=budgets_{datetime.now().strftime('%Y%m%d')}.xlsx"
    elif fmt == "csv":
        content = export_to_csv(data, headers)
        resp = make_response(content)
        resp.headers["Content-Type"] = "text/csv"
        resp.headers["Content-Disposition"] = f"attachment; filename=budgets_{datetime.now().strftime('%Y%m%d')}.csv"
    else:
        flash("Unsupported format.", "error")
        return redirect(url_for("dashboard.index"))
    return resp
