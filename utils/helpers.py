"""Currency formatting and common helpers."""

from datetime import datetime


def format_currency(amount, currency="USD"):
    """Format a number as a currency string."""
    if amount is None:
        amount = 0
    symbols = {"USD": "$", "EUR": "€", "GBP": "£", "INR": "₹", "JPY": "¥"}
    symbol = symbols.get(currency, "$")
    return f"{symbol}{amount:,.2f}"


def format_date(date_str, fmt="%b %d, %Y"):
    """Format an ISO date string for display."""
    if not date_str:
        return ""
    try:
        dt = datetime.strptime(str(date_str)[:10], "%Y-%m-%d")
        return dt.strftime(fmt)
    except (ValueError, TypeError):
        return str(date_str)


def format_datetime(dt_str, fmt="%b %d, %Y %I:%M %p"):
    """Format a datetime string for display."""
    if not dt_str:
        return ""
    try:
        dt = datetime.strptime(str(dt_str)[:19], "%Y-%m-%d %H:%M:%S")
        return dt.strftime(fmt)
    except (ValueError, TypeError):
        return str(dt_str)


def percentage(part, whole):
    """Calculate percentage safely."""
    if whole == 0:
        return 0
    return round((part / whole) * 100, 1)


def truncate(text, length=50):
    """Truncate text with ellipsis."""
    if not text:
        return ""
    return text[:length] + "..." if len(text) > length else text


def allowed_file(filename, allowed_extensions):
    """Check if a filename has an allowed extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def generate_filename(original_name, prefix="file"):
    """Generate a unique filename preserving the extension."""
    import uuid
    ext = original_name.rsplit(".", 1)[1].lower() if "." in original_name else ""
    unique = uuid.uuid4().hex[:12]
    return f"{prefix}_{unique}.{ext}" if ext else f"{prefix}_{unique}"
