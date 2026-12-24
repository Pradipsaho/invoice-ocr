"""Turn raw OCR text into a validated invoice record. No OCR or database code here."""
import re
from datetime import datetime
from decimal import Decimal

LABELS = {
    "invoice_number": "Invoice",
    "vendor": "Vendor",
    "invoice_date": "Date",
    "currency": "Currency",
    "subtotal": "Subtotal",
    "tax": "Tax",
    "total": "Total",
}
AMOUNT_FIELDS = ("subtotal", "tax", "total")
# Plain digits, or comma grouped (1,200 and 1,00,000), with optional 2 decimals.
AMOUNT_RE = re.compile(r"(\d+|\d{1,3}(,\d{2})*,\d{3})(\.\d{2})?")


def find_value(text, label):
    """Return (value, reason). Exactly one 'Label: value' line must exist."""
    matches = re.findall(rf"^[ \t]*{label}[ \t]*:(.*)$", text, re.M | re.I)
    if not matches:
        return None, "missing"
    if len(matches) > 1:
        return None, "appears more than once"
    value = matches[0].strip()
    return (value, None) if value else (None, "missing")


def parse_date(value, currency):
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        fmt = "%Y-%m-%d"
    elif re.fullmatch(r"\d{2}/\d{2}/\d{4}", value) and currency == "INR":
        fmt = "%d/%m/%Y"  # assumption: INR invoices use day/month/year
    else:
        return None
    try:
        return datetime.strptime(value, fmt).date().isoformat()
    except ValueError:
        return None


def parse_paise(value):
    if not AMOUNT_RE.fullmatch(value):
        return None
    return int(Decimal(value.replace(",", "")) * 100)


def parse_invoice(text):
    """Return (record, reasons). An empty reasons list means the record is valid."""
    record, reasons = {}, []
    for field, label in LABELS.items():
        value, problem = find_value(text, label)
        record[field] = value
        if problem:
            reasons.append(f"{field}: {problem}")

    if record["currency"] is not None:
        record["currency"] = record["currency"].upper()
        if record["currency"] != "INR":
            reasons.append(f"currency: unsupported value '{record['currency']}'")
            record["currency"] = None

    number = record["invoice_number"]
    if number is not None:
        number = number.upper()
        if re.fullmatch(r"[A-Z0-9][A-Z0-9/-]*", number):
            record["invoice_number"] = number
        else:
            reasons.append(f"invoice_number: unreadable value '{number}'")
            record["invoice_number"] = None

    raw_date = record["invoice_date"]
    if raw_date is not None:
        record["invoice_date"] = parse_date(raw_date, record["currency"])
        if record["invoice_date"] is None:
            reasons.append(f"invoice_date: invalid or ambiguous value '{raw_date}'")

    for field in AMOUNT_FIELDS:
        raw = record.pop(field)
        record[f"{field}_paise"] = None
        if raw is not None:
            record[f"{field}_paise"] = parse_paise(raw)
            if record[f"{field}_paise"] is None:
                reasons.append(f"{field}: invalid or ambiguous value '{raw}'")

    amounts = [record[f"{f}_paise"] for f in AMOUNT_FIELDS]
    if None not in amounts and amounts[0] + amounts[1] != amounts[2]:
        reasons.append("total: subtotal + tax does not equal total")

    return record, reasons


def vendor_key(vendor):
    """Ignore case and extra spaces when comparing vendors."""
    return " ".join(vendor.casefold().split())
