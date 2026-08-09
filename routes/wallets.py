"""
Wallet routes: CRUD, transfer, history, summary.
"""

from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user

from models.wallet import Wallet
from models.transfer import Transfer
from models.audit import AuditLog

bp = Blueprint("wallets", __name__)

WALLET_TYPES = [
    ("cash", "Cash"),
    ("bank", "Bank"),
    ("upi", "UPI"),
    ("credit_card", "Credit Card"),
    ("debit_card", "Debit Card"),
    ("investment", "Investment"),
    ("crypto", "Crypto"),
    ("loan", "Loan"),
]


@bp.route("/")
@login_required
def index():
    wallets = Wallet.all_for_user(current_user.id)
    total = Wallet.total_balance(current_user.id)
    return render_template("wallets/index.html", wallets=wallets, total=total,
                           wallet_types=WALLET_TYPES, active_page="wallets")


@bp.route("/add", methods=["GET", "POST"])
@login_required
def add():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        type_ = request.form.get("type")
        opening = request.form.get("opening_balance", 0, type=float)
        currency = request.form.get("currency", "USD")
        description = request.form.get("description", "").strip()
        color = request.form.get("color", "#6366f1")
        if not name or not type_:
            flash("Name and type are required.", "error")
            return render_template("wallets/add.html", wallet_types=WALLET_TYPES, active_page="wallets")
        Wallet.create(current_user.id, name, type_, opening, currency, description, color)
        AuditLog.create(current_user.id, "create", "wallets",
                        f"Created wallet: {name}", request.remote_addr)
        flash("Wallet created.", "success")
        return redirect(url_for("wallets.index"))
    return render_template("wallets/add.html", wallet_types=WALLET_TYPES, active_page="wallets")


@bp.route("/<int:wallet_id>/edit", methods=["GET", "POST"])
@login_required
def edit(wallet_id):
    wallet = Wallet.get(wallet_id)
    if not wallet or wallet.user_id != current_user.id:
        flash("Wallet not found.", "error")
        return redirect(url_for("wallets.index"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        type_ = request.form.get("type")
        opening = request.form.get("opening_balance", 0, type=float)
        currency = request.form.get("currency", "USD")
        description = request.form.get("description", "").strip()
        color = request.form.get("color", "#6366f1")
        Wallet.update(wallet_id, name, type_, opening, currency, description, color)
        AuditLog.create(current_user.id, "update", "wallets",
                        f"Updated wallet: {name}", request.remote_addr)
        flash("Wallet updated.", "success")
        return redirect(url_for("wallets.index"))
    return render_template("wallets/edit.html", wallet=wallet, wallet_types=WALLET_TYPES, active_page="wallets")


@bp.route("/<int:wallet_id>/delete", methods=["POST"])
@login_required
def delete(wallet_id):
    wallet = Wallet.get(wallet_id)
    if not wallet or wallet.user_id != current_user.id:
        flash("Wallet not found.", "error")
        return redirect(url_for("wallets.index"))
    Wallet.delete(wallet_id)
    AuditLog.create(current_user.id, "delete", "wallets",
                    f"Deleted wallet: {wallet.name}", request.remote_addr)
    flash("Wallet deleted.", "information")
    return redirect(url_for("wallets.index"))


@bp.route("/<int:wallet_id>/history")
@login_required
def history(wallet_id):
    wallet = Wallet.get(wallet_id)
    if not wallet or wallet.user_id != current_user.id:
        flash("Wallet not found.", "error")
        return redirect(url_for("wallets.index"))
    history = Wallet.history(wallet_id, current_user.id, 50)
    return render_template("wallets/history.html", wallet=wallet, history=history, active_page="wallets")


@bp.route("/transfer", methods=["GET", "POST"])
@login_required
def transfer():
    wallets = Wallet.all_for_user(current_user.id)
    if request.method == "POST":
        from_id = request.form.get("from_wallet_id", type=int)
        to_id = request.form.get("to_wallet_id", type=int)
        amount = request.form.get("amount", type=float)
        fee = request.form.get("fee", 0, type=float)
        date = request.form.get("date")
        notes = request.form.get("notes", "").strip()
        if not from_id or not to_id or not amount:
            flash("From wallet, to wallet, and amount are required.", "error")
            return render_template("wallets/transfer.html", wallets=wallets, active_page="transfer")
        if from_id == to_id:
            flash("Cannot transfer to the same wallet.", "error")
            return render_template("wallets/transfer.html", wallets=wallets, active_page="transfer")
        Transfer.create(current_user.id, from_id, to_id, amount, date, fee, notes)
        AuditLog.create(current_user.id, "transfer", "wallets",
                        f"Transferred {amount:.2f}", request.remote_addr)
        flash("Transfer completed.", "success")
        return redirect(url_for("wallets.index"))
    transfers = Transfer.all_for_user(current_user.id, 20)
    return render_template("wallets/transfer.html", wallets=wallets, transfers=transfers, active_page="transfer")
