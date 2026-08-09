"""
Reports routes: Generate financial reports (Balance Sheet, P&L, Cash Flow, etc.)
and export to PDF/Excel/CSV.
"""

from datetime import datetime

from flask import Blueprint, render_template, redirect, url_for, request, flash, make_response
from flask_login import login_required, current_user

from database import query_db
from models.transaction import Transaction
from models.wallet import Wallet
from models.budget import Budget
from models.savings_goal import SavingsGoal
from utils.exporters import export_to_excel, export_to_csv
from utils.pdf import generate_pdf_report

bp = Blueprint("reports", __name__)


@bp.route("/")
@login_required
def index():
    return render_template("reports/index.html", active_page="reports")


@bp.route("/generate/<report_type>")
@login_required
def generate(report_type):
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")

    if report_type == "balance_sheet":
        return _balance_sheet(date_from, date_to)
    elif report_type == "profit_loss":
        return _profit_loss(date_from, date_to)
    elif report_type == "cash_flow":
        return _cash_flow(date_from, date_to)
    elif report_type == "general_ledger":
        return _general_ledger(date_from, date_to)
    elif report_type == "journal_entries":
        return _journal_entries(date_from, date_to)
    elif report_type == "trial_balance":
        return _trial_balance(date_from, date_to)
    elif report_type == "budget_report":
        return _budget_report(date_from, date_to)
    elif report_type == "savings_report":
        return _savings_report(date_from, date_to)
    elif report_type == "wallet_report":
        return _wallet_report(date_from, date_to)
    elif report_type == "financial_ratios":
        return _financial_ratios(date_from, date_to)
    elif report_type == "monthly_report":
        return _monthly_report(date_from, date_to)
    elif report_type == "yearly_report":
        return _yearly_report(date_from, date_to)
    flash("Unknown report type.", "error")
    return redirect(url_for("reports.index"))


def _get_filters(date_from, date_to):
    conditions = ["user_id = ?"]
    params = [current_user.id]
    if date_from:
        conditions.append("date >= ?")
        params.append(date_from)
    if date_to:
        conditions.append("date <= ?")
        params.append(date_to)
    return " AND ".join(conditions), params


def _balance_sheet(date_from, date_to):
    wallets = Wallet.all_for_user(current_user.id)
    assets = sum(w.current_balance for w in wallets if w.current_balance > 0)
    liabilities = sum(abs(w.current_balance) for w in wallets if w.current_balance < 0)
    equity = assets - liabilities
    fmt = request.args.get("format", "html")
    data = {
        "title": "Balance Sheet",
        "subtitle": f"As of {datetime.now().strftime('%b %d, %Y')}",
        "sections": [
            {"heading": "Assets", "table": {"headers": ["Item", "Amount"],
             "rows": [[w.name, f"{w.current_balance:.2f}"] for w in wallets if w.current_balance > 0] + [["Total Assets", f"{assets:.2f}"]]}},
            {"heading": "Liabilities", "table": {"headers": ["Item", "Amount"],
             "rows": [[w.name, f"{abs(w.current_balance):.2f}"] for w in wallets if w.current_balance < 0] + [["Total Liabilities", f"{liabilities:.2f}"]]}},
            {"heading": "Equity", "table": {"headers": ["Item", "Amount"],
             "rows": [["Net Equity", f"{equity:.2f}"]]}},
        ]
    }
    return _render_report(data, fmt)


def _profit_loss(date_from, date_to):
    cond, params = _get_filters(date_from, date_to)
    income_rows = query_db(
        f"SELECT c.name, SUM(t.amount) as total FROM transactions t "
        f"LEFT JOIN categories c ON t.category_id = c.id "
        f"WHERE t.{cond} AND t.type = 'income' GROUP BY c.name ORDER BY total DESC",
        params,
    )
    expense_rows = query_db(
        f"SELECT c.name, SUM(t.amount) as total FROM transactions t "
        f"LEFT JOIN categories c ON t.category_id = c.id "
        f"WHERE t.{cond} AND t.type = 'expense' GROUP BY c.name ORDER BY total DESC",
        params,
    )
    total_income = sum(r["total"] for r in income_rows)
    total_expense = sum(r["total"] for r in expense_rows)
    net = total_income - total_expense
    fmt = request.args.get("format", "html")
    data = {
        "title": "Profit & Loss Statement",
        "subtitle": f"Period: {date_from or 'All'} to {date_to or 'Now'}",
        "sections": [
            {"heading": "Income", "table": {"headers": ["Category", "Amount"],
             "rows": [[r["name"] or "Uncategorized", f"{r['total']:.2f}"] for r in income_rows] + [["Total Income", f"{total_income:.2f}"]]}},
            {"heading": "Expenses", "table": {"headers": ["Category", "Amount"],
             "rows": [[r["name"] or "Uncategorized", f"{r['total']:.2f}"] for r in expense_rows] + [["Total Expenses", f"{total_expense:.2f}"]]}},
            {"heading": "Net Result", "table": {"headers": ["Item", "Amount"],
             "rows": [["Net Profit / Loss", f"{net:.2f}"]]}},
        ]
    }
    return _render_report(data, fmt)


def _cash_flow(date_from, date_to):
    cond, params = _get_filters(date_from, date_to)
    rows = query_db(
        f"SELECT strftime('%Y-%m', date) as month, "
        f"SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as inflow, "
        f"SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as outflow "
        f"FROM transactions WHERE {cond} GROUP BY month ORDER BY month",
        params,
    )
    data_rows = [dict(r) for r in rows]
    fmt = request.args.get("format", "html")
    data = {
        "title": "Cash Flow Statement",
        "subtitle": f"Period: {date_from or 'All'} to {date_to or 'Now'}",
        "sections": [
            {"heading": "Monthly Cash Flow", "table": {"headers": ["Month", "Inflow", "Outflow", "Net"],
             "rows": [[r["month"], f"{r['inflow']:.2f}", f"{r['outflow']:.2f}", f"{r['inflow'] - r['outflow']:.2f}"] for r in data_rows]}},
        ]
    }
    return _render_report(data, fmt)


def _general_ledger(date_from, date_to):
    cond, params = _get_filters(date_from, date_to)
    rows = query_db(
        f"SELECT t.date, c.name as category, t.type, t.amount, t.description, w.name as wallet "
        f"FROM transactions t LEFT JOIN categories c ON t.category_id = c.id "
        f"LEFT JOIN wallets w ON t.wallet_id = w.id "
        f"WHERE t.{cond} ORDER BY t.date DESC",
        params,
    )
    data_rows = [dict(r) for r in rows]
    fmt = request.args.get("format", "html")
    data = {
        "title": "General Ledger",
        "subtitle": f"Period: {date_from or 'All'} to {date_to or 'Now'}",
        "sections": [
            {"heading": "All Entries", "table": {"headers": ["Date", "Category", "Type", "Amount", "Description", "Wallet"],
             "rows": [[r["date"], r["category"] or "-", r["type"], f"{r['amount']:.2f}", r["description"], r["wallet"]] for r in data_rows]}},
        ]
    }
    return _render_report(data, fmt)


def _journal_entries(date_from, date_to):
    cond, params = _get_filters(date_from, date_to)
    rows = query_db(
        f"SELECT t.date, t.description, t.type, t.amount, w.name as wallet "
        f"FROM transactions t LEFT JOIN wallets w ON t.wallet_id = w.id "
        f"WHERE t.{cond} ORDER BY t.date DESC",
        params,
    )
    data_rows = [dict(r) for r in rows]
    fmt = request.args.get("format", "html")
    data = {
        "title": "Journal Entries",
        "subtitle": f"Period: {date_from or 'All'} to {date_to or 'Now'}",
        "sections": [
            {"heading": "Journal", "table": {"headers": ["Date", "Description", "Debit", "Credit"],
             "rows": [[r["date"], r["description"], f"{r['amount']:.2f}" if r["type"] == "expense" else "", f"{r['amount']:.2f}" if r["type"] == "income" else ""] for r in data_rows]}},
        ]
    }
    return _render_report(data, fmt)


def _trial_balance(date_from, date_to):
    cond, params = _get_filters(date_from, date_to)
    rows = query_db(
        f"SELECT c.name, c.type, SUM(t.amount) as total "
        f"FROM transactions t LEFT JOIN categories c ON t.category_id = c.id "
        f"WHERE t.{cond} GROUP BY c.id, c.name, c.type ORDER BY c.name",
        params,
    )
    data_rows = [dict(r) for r in rows]
    total_debit = sum(r["total"] for r in data_rows if r["type"] == "expense")
    total_credit = sum(r["total"] for r in data_rows if r["type"] == "income")
    fmt = request.args.get("format", "html")
    data = {
        "title": "Trial Balance",
        "subtitle": f"Period: {date_from or 'All'} to {date_to or 'Now'}",
        "sections": [
            {"heading": "Account Balances", "table": {"headers": ["Account", "Debit", "Credit"],
             "rows": [[r["name"] or "Uncategorized", f"{r['total']:.2f}" if r["type"] == "expense" else "", f"{r['total']:.2f}" if r["type"] == "income" else ""] for r in data_rows] + [["Total", f"{total_debit:.2f}", f"{total_credit:.2f}"]]}},
        ]
    }
    return _render_report(data, fmt)


def _budget_report(date_from, date_to):
    bps = Budget.all_progress(current_user.id)
    fmt = request.args.get("format", "html")
    data = {
        "title": "Budget Report",
        "subtitle": f"As of {datetime.now().strftime('%b %d, %Y')}",
        "sections": [
            {"heading": "Budget Status", "table": {"headers": ["Name", "Period", "Limit", "Spent", "Remaining", "Status"],
             "rows": [[bp["budget"]["name"], bp["budget"]["period"], f"{bp['budget']['limit_amount']:.2f}",
                       f"{bp['spent']:.2f}", f"{bp['remaining']:.2f}", bp["status"]] for bp in bps]}},
        ]
    }
    return _render_report(data, fmt)


def _savings_report(date_from, date_to):
    goals = SavingsGoal.all_for_user(current_user.id)
    progress_list = [SavingsGoal.progress(g["id"], current_user.id) for g in goals]
    fmt = request.args.get("format", "html")
    data = {
        "title": "Savings Report",
        "subtitle": f"As of {datetime.now().strftime('%b %d, %Y')}",
        "sections": [
            {"heading": "Goals Progress", "table": {"headers": ["Goal", "Target", "Current", "Remaining", "Progress"],
             "rows": [[p["goal"]["name"], f"{p['goal']['target_amount']:.2f}", f"{p['goal']['current_amount']:.2f}",
                       f"{p['remaining']:.2f}", f"{p['percentage']}%"] for p in progress_list]}},
        ]
    }
    return _render_report(data, fmt)


def _wallet_report(date_from, date_to):
    wallets = Wallet.all_for_user(current_user.id)
    fmt = request.args.get("format", "html")
    data = {
        "title": "Wallet Report",
        "subtitle": f"As of {datetime.now().strftime('%b %d, %Y')}",
        "sections": [
            {"heading": "Wallet Summary", "table": {"headers": ["Name", "Type", "Opening", "Current", "Currency"],
             "rows": [[w.name, w.type, f"{w.opening_balance:.2f}", f"{w.current_balance:.2f}", w.currency] for w in wallets]}},
        ]
    }
    return _render_report(data, fmt)


def _financial_ratios(date_from, date_to):
    income, expense = Transaction.income_expense_summary(current_user.id, date_from, date_to)
    savings_rate = ((income - expense) / income * 100) if income > 0 else 0
    expense_ratio = (expense / income * 100) if income > 0 else 0
    net_worth = Wallet.total_balance(current_user.id)
    fmt = request.args.get("format", "html")
    data = {
        "title": "Financial Ratios",
        "subtitle": f"Period: {date_from or 'All'} to {date_to or 'Now'}",
        "sections": [
            {"heading": "Key Ratios", "table": {"headers": ["Ratio", "Value"],
             "rows": [["Savings Rate", f"{savings_rate:.1f}%"], ["Expense Ratio", f"{expense_ratio:.1f}%"],
                      ["Net Worth", f"{net_worth:.2f}"], ["Total Income", f"{income:.2f}"],
                      ["Total Expense", f"{expense:.2f}"], ["Cash Flow", f"{income - expense:.2f}"]]}},
        ]
    }
    return _render_report(data, fmt)


def _monthly_report(date_from, date_to):
    trend = Transaction.monthly_trend(current_user.id, 6)
    fmt = request.args.get("format", "html")
    data = {
        "title": "Monthly Report",
        "subtitle": f"Last 6 months as of {datetime.now().strftime('%b %d, %Y')}",
        "sections": [
            {"heading": "Monthly Summary", "table": {"headers": ["Month", "Income", "Expense", "Net"],
             "rows": [[t["month"], f"{t['income']:.2f}", f"{t['expense']:.2f}", f"{t['income'] - t['expense']:.2f}"] for t in trend]}},
        ]
    }
    return _render_report(data, fmt)


def _yearly_report(date_from, date_to):
    rows = query_db(
        "SELECT strftime('%Y', date) as year, "
        "SUM(CASE WHEN type='income' THEN amount ELSE 0 END) as income, "
        "SUM(CASE WHEN type='expense' THEN amount ELSE 0 END) as expense "
        "FROM transactions WHERE user_id = ? GROUP BY year ORDER BY year DESC",
        (current_user.id,),
    )
    data_rows = [dict(r) for r in rows]
    fmt = request.args.get("format", "html")
    data = {
        "title": "Yearly Report",
        "subtitle": f"As of {datetime.now().strftime('%b %d, %Y')}",
        "sections": [
            {"heading": "Yearly Summary", "table": {"headers": ["Year", "Income", "Expense", "Net"],
             "rows": [[r["year"], f"{r['income']:.2f}", f"{r['expense']:.2f}", f"{r['income'] - r['expense']:.2f}"] for r in data_rows]}},
        ]
    }
    return _render_report(data, fmt)


def _render_report(data, fmt):
    if fmt == "pdf":
        pdf_bytes = generate_pdf_report(data["title"], data["subtitle"], data["sections"])
        resp = make_response(pdf_bytes)
        resp.headers["Content-Type"] = "application/pdf"
        resp.headers["Content-Disposition"] = f"attachment; filename={data['title'].replace(' ', '_').lower()}.pdf"
        return resp
    elif fmt == "excel":
        all_rows = []
        for section in data["sections"]:
            for row in section["table"]["rows"]:
                all_rows.append(dict(zip(section["table"]["headers"], row)))
        headers = data["sections"][0]["table"]["headers"]
        content = export_to_excel(all_rows, headers, data["title"])
        resp = make_response(content)
        resp.headers["Content-Type"] = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        resp.headers["Content-Disposition"] = f"attachment; filename={data['title'].replace(' ', '_').lower()}.xlsx"
        return resp
    elif fmt == "csv":
        all_rows = []
        for section in data["sections"]:
            for row in section["table"]["rows"]:
                all_rows.append(dict(zip(section["table"]["headers"], row)))
        headers = data["sections"][0]["table"]["headers"]
        content = export_to_csv(all_rows, headers)
        resp = make_response(content)
        resp.headers["Content-Type"] = "text/csv"
        resp.headers["Content-Disposition"] = f"attachment; filename={data['title'].replace(' ', '_').lower()}.csv"
        return resp
    return render_template("reports/view.html", report=data, active_page="reports")
