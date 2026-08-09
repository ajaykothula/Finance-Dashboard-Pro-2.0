"""
AI Finance Assistant service.
Proactively monitors finances and generates alerts without modifying data.
"""

from database import query_db
from models.notification import Notification
from models.budget import Budget
from models.wallet import Wallet
from models.savings_goal import SavingsGoal
from models.transaction import Transaction
from models.recurring import RecurringTransaction
from datetime import datetime


def run_all_checks(user_id):
    """Run all AI checks and create notifications for any alerts found.
    Returns a list of alert dicts.
    """
    alerts = []
    alerts.extend(_check_budget_exceeded(user_id))
    alerts.extend(_check_low_wallet_balance(user_id))
    alerts.extend(_check_duplicate_transactions(user_id))
    alerts.extend(_check_unusual_expenses(user_id))
    alerts.extend(_check_negative_cash_flow(user_id))
    alerts.extend(_check_goal_behind_schedule(user_id))
    alerts.extend(_check_emi_due(user_id))
    alerts.extend(_check_high_spending(user_id))
    alerts.extend(_check_large_cash_withdrawals(user_id))
    alerts.extend(_check_missing_categories(user_id))
    return alerts


def _make_alert(user_id, title, message, priority, category):
    Notification.create(user_id, title, message, priority, category)
    return {
        "title": title,
        "message": message,
        "priority": priority,
        "category": category,
    }


def _check_budget_exceeded(user_id):
    alerts = []
    for bp in Budget.all_progress(user_id):
        if bp["status"] == "exceeded":
            alerts.append(_make_alert(
                user_id,
                "Budget Exceeded",
                f"Your budget '{bp['budget']['name']}' has exceeded its limit. "
                f"Spent {bp['spent']:.2f} of {bp['budget']['limit_amount']:.2f}. "
                f"Consider reducing expenses in this category.",
                "critical", "budget",
            ))
        elif bp["status"] == "warning":
            alerts.append(_make_alert(
                user_id,
                "Budget Warning",
                f"Your budget '{bp['budget']['name']}' is at {bp['percentage']}% of its limit. "
                f"Spent {bp['spent']:.2f} of {bp['budget']['limit_amount']:.2f}. "
                f"Monitor your spending closely.",
                "warning", "budget",
            ))
    return alerts


def _check_low_wallet_balance(user_id):
    alerts = []
    wallets = Wallet.all_for_user(user_id)
    for w in wallets:
        if w.current_balance < 0:
            alerts.append(_make_alert(
                user_id,
                "Negative Wallet Balance",
                f"Wallet '{w.name}' has a negative balance of {w.current_balance:.2f}. "
                f"This may indicate overspending or an error. Review recent transactions.",
                "critical", "wallet",
            ))
        elif w.current_balance < 50 and w.type in ("cash", "bank", "upi"):
            alerts.append(_make_alert(
                user_id,
                "Low Wallet Balance",
                f"Wallet '{w.name}' has a low balance of {w.current_balance:.2f}. "
                f"Consider transferring funds to avoid insufficient funds.",
                "warning", "wallet",
            ))
    return alerts


def _check_duplicate_transactions(user_id):
    alerts = []
    rows = query_db(
        "SELECT description, amount, date, COUNT(*) as c "
        "FROM transactions WHERE user_id = ? AND split_parent_id IS NULL "
        "GROUP BY description, amount, date HAVING c > 1 LIMIT 5",
        (user_id,),
    )
    for r in rows:
        alerts.append(_make_alert(
            user_id,
            "Duplicate Transactions Detected",
            f"Found {r['c']} transactions with the same description '{r['description']}', "
            f"amount {r['amount']:.2f}, and date {r['date']}. "
            f"This may be a duplicate entry. Review and delete if needed.",
            "warning", "duplicate",
        ))
    return alerts


def _check_unusual_expenses(user_id):
    alerts = []
    rows = query_db(
        "SELECT description, amount, date FROM transactions "
        "WHERE user_id = ? AND type = 'expense' AND amount > "
        "(SELECT COALESCE(AVG(amount), 0) * 3 FROM transactions WHERE user_id = ? AND type = 'expense') "
        "ORDER BY amount DESC LIMIT 5",
        (user_id, user_id),
    )
    for r in rows:
        alerts.append(_make_alert(
            user_id,
            "Unusual Expense Detected",
            f"A large expense of {r['amount']:.2f} for '{r['description']}' on {r['date']} "
            f"is significantly higher than your average. Verify this transaction is correct.",
            "warning", "unusual",
        ))
    return alerts


def _check_negative_cash_flow(user_id):
    alerts = []
    income, expense = Transaction.income_expense_summary(user_id)
    if expense > income and income > 0:
        alerts.append(_make_alert(
            user_id,
            "Negative Cash Flow",
            f"Your expenses ({expense:.2f}) exceed your income ({income:.2f}) this period. "
            f"This is unsustainable. Review your spending and find areas to cut back.",
            "critical", "cashflow",
        ))
    return alerts


def _check_goal_behind_schedule(user_id):
    alerts = []
    goals = SavingsGoal.all_for_user(user_id)
    today = datetime.now().strftime("%Y-%m-%d")
    for g in goals:
        if g["is_complete"]:
            continue
        if g["target_date"] and g["target_date"] < today:
            alerts.append(_make_alert(
                user_id,
                "Savings Goal Behind Schedule",
                f"Your goal '{g['name']}' has passed its target date {g['target_date']}. "
                f"Current: {g['current_amount']:.2f} of {g['target_amount']:.2f}. "
                f"Consider increasing contributions or adjusting the target date.",
                "warning", "goal",
            ))
    return alerts


def _check_emi_due(user_id):
    alerts = []
    rows = query_db(
        "SELECT * FROM recurring_transactions WHERE user_id = ? AND is_active = 1 "
        "AND next_date <= date('now', '+3 days') AND type = 'expense'",
        (user_id,),
    )
    for r in rows:
        alerts.append(_make_alert(
            user_id,
            "EMI / Payment Due Soon",
            f"Recurring payment '{r['description']}' of {r['amount']:.2f} is due on {r['next_date']}. "
            f"Ensure sufficient balance in your wallet.",
            "warning", "emi",
        ))
    return alerts


def _check_high_spending(user_id):
    alerts = []
    rows = query_db(
        "SELECT strftime('%Y-%m', date) as month, SUM(amount) as total "
        "FROM transactions WHERE user_id = ? AND type = 'expense' "
        "AND date >= date('now', '-3 months') "
        "GROUP BY month ORDER BY month DESC LIMIT 2",
        (user_id,),
    )
    months = [dict(r) for r in rows]
    if len(months) == 2:
        if months[0]["total"] > months[1]["total"] * 1.3:
            alerts.append(_make_alert(
                user_id,
                "High Spending Alert",
                f"Your spending this month ({months[0]['total']:.2f}) is "
                f"{((months[0]['total'] / months[1]['total'] - 1) * 100):.0f}% higher than last month "
                f"({months[1]['total']:.2f}). Consider reviewing your expenses.",
                "warning", "spending",
            ))
    return alerts


def _check_large_cash_withdrawals(user_id):
    alerts = []
    rows = query_db(
        "SELECT t.* FROM transactions t "
        "LEFT JOIN wallets w ON t.wallet_id = w.id "
        "WHERE t.user_id = ? AND t.type = 'expense' AND w.type = 'cash' "
        "AND t.amount > 500 ORDER BY t.amount DESC LIMIT 3",
        (user_id,),
    )
    for r in rows:
        alerts.append(_make_alert(
            user_id,
            "Large Cash Withdrawal",
            f"A large cash withdrawal of {r['amount']:.2f} for '{r['description']}' on {r['date']}. "
            f"Large cash transactions are harder to track. Ensure this was intentional.",
            "information", "cash",
        ))
    return alerts


def _check_missing_categories(user_id):
    alerts = []
    count = query_db(
        "SELECT COUNT(*) as c FROM transactions WHERE user_id = ? AND category_id IS NULL "
        "AND split_parent_id IS NULL",
        (user_id,),
        one=True,
    )["c"]
    if count > 0:
        alerts.append(_make_alert(
            user_id,
            "Missing Categories",
            f"{count} transactions have no category assigned. "
            f"Categorizing transactions helps with better analytics and budgeting.",
            "information", "category",
        ))
    return alerts
