"""
Dashboard routes: main overview with financial health score, summaries, charts.
"""

from flask import Blueprint, render_template, jsonify, request
from flask_login import login_required, current_user

from database import query_db
from models.wallet import Wallet
from models.transaction import Transaction
from models.budget import Budget
from models.savings_goal import SavingsGoal
from models.notification import Notification
from services.ai_finance import run_all_checks
from utils.helpers import format_currency, percentage

bp = Blueprint("dashboard", __name__)


def _financial_health_score(user_id):
    """Calculate a 0-100 financial health score."""
    income, expense = Transaction.income_expense_summary(user_id)
    total_balance = Wallet.total_balance(user_id)
    score = 50
    if income > 0:
        savings_rate = (income - expense) / income
        score += savings_rate * 25
    if total_balance > 0:
        score += min(total_balance / max(income, 1) * 10, 15)
    budgets = Budget.all_progress(user_id)
    on_track = sum(1 for b in budgets if b["status"] == "on-track")
    if budgets:
        score += (on_track / len(budgets)) * 10
    return max(0, min(100, round(score)))


@bp.route("/")
@login_required
def index():
    income, expense = Transaction.income_expense_summary(current_user.id)
    net_worth = Wallet.total_balance(current_user.id)
    cash_flow = income - expense
    wallets = Wallet.all_for_user(current_user.id)
    recent_txns = Transaction.recent(current_user.id, 5)
    budget_progress = Budget.all_progress(current_user.id)
    goals = SavingsGoal.all_for_user(current_user.id)
    goal_progress = [SavingsGoal.progress(g["id"], current_user.id) for g in goals]
    monthly_trend = Transaction.monthly_trend(current_user.id, 6)
    health_score = _financial_health_score(current_user.id)
    alerts = run_all_checks(current_user.id)
    unread_notifs = Notification.unread_count(current_user.id)

    return render_template(
        "dashboard/index.html",
        income=income,
        expense=expense,
        net_worth=net_worth,
        cash_flow=cash_flow,
        wallets=wallets,
        recent_txns=recent_txns,
        budget_progress=budget_progress,
        goal_progress=goal_progress,
        monthly_trend=monthly_trend,
        health_score=health_score,
        alerts=alerts,
        unread_notifs=unread_notifs,
        active_page="dashboard",
    )


@bp.route("/api/chart-data")
@login_required
def chart_data():
    chart_type = request.args.get("type", "monthly")
    if chart_type == "monthly":
        data = Transaction.monthly_trend(current_user.id, 6)
        return jsonify({
            "labels": [d["month"] for d in data],
            "income": [d["income"] for d in data],
            "expense": [d["expense"] for d in data],
        })
    elif chart_type == "category":
        data = Transaction.category_breakdown(current_user.id, "expense")
        return jsonify({
            "labels": [d["name"] or "Uncategorized" for d in data],
            "amounts": [d["total"] for d in data],
            "colors": [d["color"] or "#6366f1" for d in data],
        })
    elif chart_type == "wallet":
        wallets = Wallet.all_for_user(current_user.id)
        return jsonify({
            "labels": [w.name for w in wallets],
            "amounts": [w.current_balance for w in wallets],
            "colors": [w.color for w in wallets],
        })
    return jsonify({})
