"""
Finance Dashboard Pro v2.0 - Application Entry Point
Run with: python app.py
"""

import os
import sys

# Ensure project root is on the path so modules import correctly
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from flask import Flask, g, render_template, request, redirect, url_for, flash
from flask_login import LoginManager, current_user

from config import get_config
from database import init_db, close_db
from models.user import User
from models.audit import AuditLog
from models.notification import Notification


def create_app(config_name=None):
    """Application factory."""
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(get_config(config_name))

    # Ensure required directories exist
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["RECEIPT_FOLDER"], exist_ok=True)
    os.makedirs(app.config["BACKUP_FOLDER"], exist_ok=True)

    # Initialize database
    init_db()

    # Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access this page."
    login_manager.login_message_category = "information"

    @login_manager.user_loader
    def load_user(user_id):
        return User.get(int(user_id))

    # Register database teardown
    app.teardown_appcontext(close_db)

    # Register blueprints
    from routes.auth import bp as auth_bp
    from routes.dashboard import bp as dashboard_bp
    from routes.transactions import bp as transactions_bp
    from routes.wallets import bp as wallets_bp
    from routes.budgets import bp as budgets_bp
    from routes.savings import bp as savings_bp
    from routes.recurring import bp as recurring_bp
    import importlib
    import_module = importlib.import_module("routes.import")
    import_bp = import_module.bp
    from routes.export import bp as export_bp
    from routes.reports import bp as reports_bp
    from routes.analytics import bp as analytics_bp
    from routes.ai import bp as ai_bp
    from routes.profile import bp as profile_bp
    from routes.settings import bp as settings_bp
    from routes.audit import bp as audit_bp
    from routes.admin import bp as admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(transactions_bp, url_prefix="/transactions")
    app.register_blueprint(wallets_bp, url_prefix="/wallets")
    app.register_blueprint(budgets_bp, url_prefix="/budgets")
    app.register_blueprint(savings_bp, url_prefix="/savings")
    app.register_blueprint(recurring_bp, url_prefix="/recurring")
    app.register_blueprint(import_bp, url_prefix="/import")
    app.register_blueprint(export_bp, url_prefix="/export")
    app.register_blueprint(reports_bp, url_prefix="/reports")
    app.register_blueprint(analytics_bp, url_prefix="/analytics")
    app.register_blueprint(ai_bp, url_prefix="/ai")
    app.register_blueprint(profile_bp, url_prefix="/profile")
    app.register_blueprint(settings_bp, url_prefix="/settings")
    app.register_blueprint(audit_bp, url_prefix="/audit")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    # Jinja filters
    from utils.helpers import format_currency, format_date, format_datetime as fmt_dt

    @app.template_filter("currency")
    def currency_filter(amount, currency="USD"):
        return format_currency(amount, currency)

    @app.template_filter("fmtdate")
    def date_filter(date_str, fmt="%b %d, %Y"):
        return format_date(date_str, fmt)

    @app.template_filter("fmtdt")
    def datetime_filter(dt_str, fmt="%b %d, %Y %I:%M %p"):
        return fmt_dt(dt_str, fmt)

    # Context processor - inject global template variables
    @app.context_processor
    def inject_globals():
        return {
            "app_name": app.config.get("APP_NAME", "Finance Dashboard Pro"),
            "app_version": app.config.get("APP_VERSION", "2.0"),
            "current_year": __import__("datetime").datetime.now().year,
            "unread_notifications": Notification.unread_count(current_user.id) if current_user.is_authenticated else 0,
        }

    # Error handlers
    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return {"error": "Not found"}, 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        return render_template("errors/500.html"), 500

    @app.errorhandler(403)
    def forbidden(e):
        return render_template("errors/403.html"), 403

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
