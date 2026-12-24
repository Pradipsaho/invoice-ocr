import json
import sqlite3
from pathlib import Path

from parser import parse_invoice, vendor_key

SCHEMA = Path(__file__).with_name("schema.sql")
COMPARE = ("invoice_date", "currency", "subtotal_paise", "tax_paise", "total_paise")


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA.read_text())
    return conn


def store_invoice(conn, filename, record):
    """Insert the invoice if new. Return (invoice_id, status, reasons)."""
    key = vendor_key(record["vendor"])
    conn.execute(
        """INSERT INTO invoices (vendor_key, invoice_number, vendor, invoice_date,
               currency, subtotal_paise, tax_paise, total_paise, first_source)
           VALUES (:vendor_key, :invoice_number, :vendor, :invoice_date,
               :currency, :subtotal_paise, :tax_paise, :total_paise, :first_source)
           ON CONFLICT (vendor_key, invoice_number) DO NOTHING""",
        {**record, "vendor_key": key, "first_source": filename},
    )
    row = conn.execute(
        "SELECT * FROM invoices WHERE vendor_key = ? AND invoice_number = ?",
        (key, record["invoice_number"]),
    ).fetchone()
    different = [f for f in COMPARE if row[f] != record[f]]
    if different:
        reason = f"conflicts with stored invoice on: {', '.join(different)}"
        return row["id"], "needs_review", [reason]
    status = "stored" if row["first_source"] == filename else "duplicate"
    return row["id"], status, []


def import_text(conn, filename, sha256, text, warnings=()):
    """Parse one scan and save it with its source, in a single transaction."""
    record, reasons = parse_invoice(text)
    reasons += warnings
    with conn:  # commits on success, rolls back on error
        invoice_id, status = None, "needs_review"
        if not reasons:
            invoice_id, status, reasons = store_invoice(conn, filename, record)
        save_source(conn, filename, sha256, text, status, reasons, invoice_id)
    return {"source": filename, "status": status, "reasons": reasons,
            "record": record, "raw_text": text}


def save_source(conn, filename, sha256, text, status, reasons, invoice_id=None):
    conn.execute(
        "INSERT OR REPLACE INTO sources VALUES (?, ?, ?, ?, ?, ?)",
        (filename, sha256, text, status, json.dumps(reasons), invoice_id),
    )
