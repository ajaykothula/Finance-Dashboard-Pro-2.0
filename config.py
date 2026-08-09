"""
Configuration module for Finance Dashboard Pro v2.0.
Centralizes all application configuration using environment variables
with sensible defaults for local development.
"""

import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration shared by all environments."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "finance-dashboard-pro-secret-key-change-in-production-2024")

    # Database
    DATABASE = os.path.join(BASE_DIR, "database", "finance.db")
    SQLITE_URI = "sqlite:///" + os.path.join(BASE_DIR, "database", "finance.db")

    # Session
    SESSION_COOKIE_NAME = "finance_session"
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # Uploads
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads")
    RECEIPT_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "receipts")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "pdf", "xlsx", "xls", "csv"}

    # Mail (defaults are placeholders; override via environment for real delivery)
    MAIL_SERVER = os.environ.get("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.environ.get("MAIL_PORT", 587))
    MAIL_USE_TLS = os.environ.get("MAIL_USE_TLS", "true").lower() == "true"
    MAIL_USE_SSL = os.environ.get("MAIL_USE_SSL", "false").lower() == "true"
    MAIL_USERNAME = os.environ.get("MAIL_USERNAME", "noreply@financedashboard.com")
    MAIL_PASSWORD = os.environ.get("MAIL_PASSWORD", "password")
    MAIL_DEFAULT_SENDER = os.environ.get("MAIL_DEFAULT_SENDER", "noreply@financedashboard.com")

    # Application
    APP_NAME = "Finance Dashboard Pro"
    APP_VERSION = "2.0"
    ITEMS_PER_PAGE = 10

    # Backup
    BACKUP_FOLDER = os.path.join(BASE_DIR, "database", "backups")

    # Security token expiry
    TOKEN_EXPIRY_HOURS = 1


class DevelopmentConfig(Config):
    DEBUG = True
    TEMPLATES_AUTO_RELOAD = True


class ProductionConfig(Config):
    DEBUG = False


class TestingConfig(Config):
    TESTING = True
    DATABASE = os.path.join(BASE_DIR, "database", "test_finance.db")
    SQLITE_URI = "sqlite:///" + os.path.join(BASE_DIR, "database", "test_finance.db")
    WTF_CSRF_ENABLED = False


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}


def get_config(name=None):
    """Return the config class for the given name, falling back to default."""
    env = name or os.environ.get("FLASK_ENV", "development")
    return config_map.get(env, DevelopmentConfig)
