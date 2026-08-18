"""
Authentication routes: login, register, logout, forgot/reset password, verify email.
"""

from datetime import datetime, timedelta
import os
import secrets

from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_user, logout_user, login_required, current_user

from database import query_db, execute_db
from models.user import User
from models.audit import AuditLog
from utils.helpers import allowed_file, generate_filename

bp = Blueprint("auth", __name__)


def _client_ip():
    return request.remote_addr or "127.0.0.1"


def _log_login(user_id, success):
    execute_db(
        "INSERT INTO login_history (user_id, ip_address, user_agent, success) VALUES (?, ?, ?, ?)",
        (user_id, _client_ip(), request.user_agent.string[:255] if request.user_agent else "", int(success)),
    )


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        user = User.get_by_email(email)
        if user and user.check_password(password) and user.is_active:
            login_user(user, remember=False)
            user.update_last_login()
            _log_login(user.id, True)
            AuditLog.create(user.id, "login", "auth", "User logged in", _client_ip())
            flash("Welcome back!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.index"))
        if user:
            _log_login(user.id, False)
        flash("Invalid email or password.", "error")
    return render_template("auth/login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if not name or not email or not password:
            flash("All fields are required.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        elif User.get_by_email(email):
            flash("Email already registered.", "error")
        else:
            uid = User.create(name, email, password)
            from models.category import Category
            Category.ensure_defaults(uid)
            AuditLog.create(uid, "register", "auth", "Account created", _client_ip())
            flash("Account created. Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/register.html")


@bp.route("/logout")
@login_required
def logout():
    AuditLog.create(current_user.id, "logout", "auth", "User logged out", _client_ip())
    logout_user()
    flash("You have been logged out.", "information")
    return redirect(url_for("auth.login"))


@bp.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        user = User.get_by_email(email)

        if user:
            token = secrets.token_urlsafe(32)

            expires = (
                datetime.now() + timedelta(hours=1)
            ).strftime("%Y-%m-%d %H:%M:%S")

            execute_db(
                "INSERT INTO password_resets "
                "(user_id, token, expires_at) VALUES (?, ?, ?)",
                (user.id, token, expires),
            )

            reset_url = url_for(
                "auth.reset_password",
                token=token,
                _external=True,
            )

            try:
                import smtplib
                from email.message import EmailMessage

                mail_settings = query_db(
                    "SELECT * FROM mail_settings WHERE id = 1",
                    one=True,
                )

                if not mail_settings:
                    raise RuntimeError(
                        "Mail settings have not been configured."
                    )

                smtp_server = mail_settings["smtp_server"]
                smtp_port = int(mail_settings["smtp_port"])
                smtp_username = mail_settings["smtp_username"]
                smtp_password = mail_settings["smtp_password"]
                from_email = mail_settings["from_email"]

                msg = EmailMessage()
                msg["Subject"] = (
                    "Password Reset - Finance Dashboard Pro"
                )
                msg["From"] = from_email
                msg["To"] = email

                msg.set_content(
                    f"""Hello,

A password reset was requested for your Finance Dashboard Pro account.

Click the link below to reset your password:

{reset_url}

This link expires in 1 hour.

If you did not request this, you can safely ignore this email.

Finance Dashboard Pro
"""
                )

                with smtplib.SMTP(
                    smtp_server,
                    smtp_port,
                    timeout=20,
                ) as server:

                    if mail_settings["use_tls"]:
                        server.starttls()

                    server.login(
                        smtp_username,
                        smtp_password,
                    )

                    server.send_message(msg)

            except Exception as e:
                current_app.logger.exception(
                    "Password reset email failed: %s",
                    e,
                )
                flash(
                    "Unable to send the reset email. "
                    "Please check the mail settings.",
                    "error",
                )
            else:
                flash(
                    "Password reset link sent to your email "
                    "(if the account exists).",
                    "information",
                )

        else:
            flash(
                "Password reset link sent to your email "
                "(if the account exists).",
                "information",
            )

        return redirect(url_for("auth.login"))

    return render_template("auth/forgot_password.html")

@bp.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):
    row = query_db(
        "SELECT * FROM password_resets WHERE token = ? AND used = 0 AND expires_at > ?",
        (token, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        one=True,
    )
    if not row:
        flash("Invalid or expired reset link.", "error")
        return redirect(url_for("auth.forgot_password"))
    if request.method == "POST":
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        if password != confirm:
            flash("Passwords do not match.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
        else:
            user = User.get(row["user_id"])
            user.set_password(password)
            execute_db("UPDATE password_resets SET used = 1 WHERE id = ?", (row["id"],))
            AuditLog.create(user.id, "password_reset", "auth", "Password reset via email", _client_ip())
            flash("Password updated. Please log in.", "success")
            return redirect(url_for("auth.login"))
    return render_template("auth/reset_password.html", token=token)


@bp.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        current = request.form.get("current_password", "")
        new = request.form.get("new_password", "")
        confirm = request.form.get("confirm_password", "")
        if not current_user.check_password(current):
            flash("Current password is incorrect.", "error")
        elif new != confirm:
            flash("New passwords do not match.", "error")
        elif len(new) < 6:
            flash("Password must be at least 6 characters.", "error")
        else:
            current_user.set_password(new)
            AuditLog.create(current_user.id, "password_change", "auth",
                            "Password changed", _client_ip())
            flash("Password changed successfully.", "success")
            return redirect(url_for("profile.index"))
    return render_template("auth/change_password.html")
