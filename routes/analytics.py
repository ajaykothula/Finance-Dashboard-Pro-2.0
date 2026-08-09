"""
Analytics routes: Charts and data visualizations using Chart.js.
"""

from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user

from database import query_db
from models.transaction import Transaction
from models.wallet import Wallet
from models.budget import Budget
from models.savings_goal import SavingsGoal

bp = Blueprint("analytics", __name__)


@bp.route("/")
@login_required
def index():
    return render_template("analytics/index.html", active_page="analytics")


@bp.route("/api/data")
@login_required
def api_data():
    chart = request.args.get("chart", "income_vs_expense")
    if chart == "income_vs_expense":
        income, expense = Transaction.income_expense_summary(current_user.id)
        return jsonify({"income": income, "expense": expense, "net": income - expense})
    elif chart == "monthly_trends":
        data = Transaction.monthly_trend(current_user.id, 12)
        return jsonify({
            "labels": [d["month"] for d in data],
            "income": [d["income"] for d in data],
            "expense": [d["expense"] for d in data],
        })
    elif chart == "category_analysis":
        data = Transaction.category_breakdown(current_user.id, "expense")
        return jsonify({
            "labels": [d["name"] or "Uncategorized" for d in data],
            "amounts": [d["total"] for d in data],
            "colors": [d["color"] or "#6366f1" for d in data],
        })
    elif chart == "wallet_distribution":
        wallets = Wallet.all_for_user(current_user.id)
        return jsonify({
            "labels": [w.name for w in wallets],
            "amounts": [w.current_balance for w in wallets],
            "colors": [w.color for w in wallets],
        })
    elif chart == "net_worth":
        trend = query_db(
            "SELECT strftime('%Y-%m', date) as month, "
            "SUM(CASE WHEN type='income' THEN amount ELSE 0 END) - "
            "SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as net "
            "FROM transactions WHERE user_id = ? GROUP BY month ORDER BY month",
            (current_user.id,),
        )
        rows = [dict(r) for r in trend]
        cumulative = 0
        labels = []
        values = []
        for r in rows:
            cumulative += r["net"]
            labels.append(r["month"])
            values.append(round(cumulative, 2))
        return jsonify({"labels": labels, "values": values})
    elif chart == "savings":
        goals = SavingsGoal.all_for_user(current_user.id)
        return jsonify({
            "labels": [g["name"] for g in goals],
            "current": [g["current_amount"] for g in goals],
            "target": [g["target_amount"] for g in goals],
        })
    elif chart == "cash_flow":
        data = Transaction.monthly_trend(current_user.id, 6)
        return jsonify({
            "labels": [d["month"] for d in data],
            "income": [d["income"] for d in data],
            "expense": [d["expense"] for d in data],
            "net": [d["income"] - d["expense"] for d in data],
        })
    elif chart == "budget_analysis":
        bps = Budget.all_progress(current_user.id)
        return jsonify({
            "labels": [bp["budget"]["name"] for bp in bps],
            "spent": [bp["spent"] for bp in bps],
            "limit": [bp["budget"]["limit_amount"] for bp in bps],
        })
    return jsonify({})
