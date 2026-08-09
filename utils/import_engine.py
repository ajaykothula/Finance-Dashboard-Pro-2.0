"""
Universal Import Engine.
Supports Excel and CSV with automatic column detection and synonym mapping.
"""

import io
import csv
from datetime import datetime

from openpyxl import load_workbook


# Synonym groups: each list maps to a canonical field name
COLUMN_SYNONYMS = {
    "date": [
        "date", "posting date", "transaction date", "invoice date",
        "entry date", "txn date", "value date", "dt",
    ],
    "amount": [
        "amount", "debit", "credit", "value", "net amount", "transaction amount",
        "amt", "sum", "total",
    ],
    "description": [
        "description", "narration", "memo", "remarks", "details", "particulars",
        "notes", "payee", "payer", "narrative",
    ],
    "reference": [
        "reference", "invoice id", "transaction id", "reference no", "voucher no",
        "ref no", "ref", "cheque no", "cheque number", "doc no",
    ],
    "type": [
        "type", "transaction type", "txn type", "dr/cr", "dc",
    ],
    "category": [
        "category", "group", "head", "ledger", "account",
    ],
    "wallet": [
        "wallet", "account", "bank", "bank account", "card",
    ],
}


def normalize_header(header):
    """Normalize a header string for matching."""
    if header is None:
        return ""
    return str(header).strip().lower()


def detect_columns(headers):
    """Try to match headers to canonical fields.
    Returns dict of canonical_field -> source_header, and a list of unmatched headers.
    """
    mapping = {}
    matched = set()
    for header in headers:
        norm = normalize_header(header)
        for canonical, synonyms in COLUMN_SYNONYMS.items():
            if canonical in mapping:
                continue
            if norm in synonyms or norm == canonical:
                mapping[canonical] = header
                matched.add(header)
                break
    unmatched = [h for h in headers if h not in matched]
    return mapping, unmatched


def read_excel(file_path_or_bytes):
    """Read an Excel file and return (headers, rows)."""
    if isinstance(file_path_or_bytes, bytes):
        wb = load_workbook(io.BytesIO(file_path_or_bytes), read_only=True, data_only=True)
    else:
        wb = load_workbook(file_path_or_bytes, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return [], []
    headers = [str(h) if h is not None else f"Column_{i}" for i, h in enumerate(rows[0])]
    data = []
    for row in rows[1:]:
        if all(v is None for v in row):
            continue
        row_dict = {}
        for i, header in enumerate(headers):
            value = row[i] if i < len(row) else None
            if isinstance(value, datetime):
                value = value.strftime("%Y-%m-%d")
            row_dict[header] = value
        data.append(row_dict)
    wb.close()
    return headers, data


def read_csv(file_path_or_bytes):
    """Read a CSV file and return (headers, rows)."""
    if isinstance(file_path_or_bytes, bytes):
        text = file_path_or_bytes.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
    else:
        with open(file_path_or_bytes, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
    headers = list(reader.fieldnames or [])
    data = []
    for row in reader:
        clean = {}
        for k, v in row.items():
            if k is None:
                continue
            clean[k] = v
        data.append(clean)
    return headers, data


def read_file(file_path_or_bytes, filename=""):
    """Auto-detect file type and read it."""
    ext = filename.rsplit(".", 1)[1].lower() if "." in filename else ""
    if ext in ("xlsx", "xls"):
        return read_excel(file_path_or_bytes)
    else:
        return read_csv(file_path_or_bytes)


def parse_amount(value):
    """Parse a value into a float amount, handling debit/credit."""
    if value is None or value == "":
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace(",", "").replace("$", "")
    try:
        return float(s)
    except ValueError:
        return 0.0


def parse_date(value):
    """Parse a date value to YYYY-MM-DD string."""
    if value is None or value == "":
        return datetime.now().strftime("%Y-%m-%d")
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d")
    s = str(value).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%m-%d-%Y",
                "%Y/%m/%d", "%d.%m.%Y", "%b %d, %Y"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return datetime.now().strftime("%Y-%m-%d")


def detect_duplicates(rows, user_id, db):
    """Check which rows are potential duplicates of existing transactions."""
    duplicates = []
    for row in rows:
        date = row.get("date", "")
        amount = row.get("amount", 0)
        desc = row.get("description", "")
        existing = db.execute(
            "SELECT id FROM transactions WHERE user_id = ? AND date = ? "
            "AND amount = ? AND description = ?",
            (user_id, date, amount, desc),
        ).fetchone()
        duplicates.append(1 if existing else 0)
    return duplicates


def apply_mapping(headers, rows, mapping):
    """Apply column mapping to rows, returning canonical dicts."""
    result = []
    for row in rows:
        item = {}
        for canonical, source in mapping.items():
            item[canonical] = row.get(source)
        result.append(item)
    return result
