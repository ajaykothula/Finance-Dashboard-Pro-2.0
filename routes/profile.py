"""
Profile routes: edit profile, upload picture, change password, theme preference, statistics.
"""

import os
from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user

from models.user import User
from models.audit import AuditLog
from models.transaction import Transaction
from models.wallet import Wallet
from database import query_db
from utils.helpers import allowed_file, generate_filename

bp = Blueprint("profile", __name__)


@bp.route("/")
@login_required
def index():
    login_history = query_db(
        "SELECT * FROM login_history WHERE user_id = ? ORDER BY created_at DESC LIMIT 10",
        (current_user.id,),
    )
    stats = {
        "total_transactions": query_db(
            "SELECT COUNT(*) as c FROM transactions WHERE user_id = ? AND split_parent_id IS NULL",
            (current_user.id,), one=True
        )["c"],
        "total_wallets": len(Wallet.all_for_user(current_user.id)),
        "total_income": query_db(
            "SELECT COALESCE(SUM(amount), 0) as t FROM transactions WHERE user_id = ? AND type = 'income'",
            (current_user.id,), one=True
        )["t"],
        "total_expense": query_db(
            "SELECT COALESCE(SUM(amount), 0) as t FROM transactions WHERE user_id = ? AND type = 'expense'",
            (current_user.id,), one=True
        )["t"],
    }
    return render_template("profile/index.html", user=current_user, stats=stats,
                           login_history=[dict(r) for r in login_history], active_page="profile")


@bp.route("/edit", methods=["GET", "POST"])
@login_required
def edit():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        theme = request.form.get("theme", "light")
        profile_picture = None
        pic = request.files.get("profile_picture")
        if pic and pic.filename:
            if allowed_file(pic.filename, {"png", "jpg", "jpeg", "gif"}):
                filename = generate_filename(pic.filename, "avatar")
                upload_dir = os.path.join(current_app.config["UPLOAD_FOLDER"], "avatars")
                os.makedirs(upload_dir, exist_ok=True)
                pic.save(os.path.join(upload_dir, filename))
                profile_picture = f"uploads/avatars/{filename}"
        current_user.update_profile(name, profile_picture, theme)
        AuditLog.create(current_user.id, "update_profile", "profile",
                        "Updated profile", request.remote_addr)
        flash("Profile updated.", "success")
        return redirect(url_for("profile.index"))
    return render_template("profile/edit.html", user=current_user, active_page="profile")
@bp.route("/remove-picture", methods=["POST"])
@login_required
def remove_picture():
    old_picture = current_user.profile_picture

    if old_picture:
        file_path = os.path.join(
            current_app.static_folder,
            old_picture
        )

        if os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                pass

    current_user.update_profile(
        current_user.name,
        None,
        current_user.theme_preference
    )

    AuditLog.create(
        current_user.id,
        "remove_profile_picture",
        "profile",
        "Removed profile picture",
        request.remote_addr,
    )

    flash("Profile picture removed.", "success")
    return redirect(url_for("profile.edit"))
