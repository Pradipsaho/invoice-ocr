from database import connect, import_text
from parser import parse_invoice

VALID = """Invoice: TNM-101
Vendor: Acme Office Supplies
Date: 2026-10-01
Currency: INR
Subtotal: 1200.50
Tax: 216.09
Total: 1416.59
"""


def test_valid_fields():
    record, reasons = parse_invoice(VALID)
    assert reasons == []
    assert record["total_paise"] == 141659
    assert record["invoice_date"] == "2026-10-01"


def test_repeated_and_duplicate_import(tmp_path):
    conn = connect(tmp_path / "test.db")
    copy = VALID.replace("Acme Office Supplies", "ACME OFFICE SUPPLIES")
    copy = copy.replace("2026-10-01", "01/10/2026").replace("1416.59", "1,416.59")
    for _ in range(2):
        assert import_text(conn, "a.png", "h1", VALID)["status"] == "stored"
        assert import_text(conn, "b.png", "h2", copy)["status"] == "duplicate"
    assert conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0] == 2


def test_incomplete_and_ambiguous_input(tmp_path):
    conn = connect(tmp_path / "test.db")
    bad = VALID.replace("2026-10-01", "[not supplied]").replace("1416.59", "14?6.59")
    result = import_text(conn, "c.png", "h3", bad)
    assert result["status"] == "needs_review"
    assert len(result["reasons"]) == 2
    assert result["record"]["total_paise"] is None  # never guessed
    assert conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0] == 0


def test_same_number_with_different_amount_needs_review(tmp_path):
    conn = connect(tmp_path / "test.db")
    import_text(conn, "a.png", "h1", VALID)
    changed = VALID.replace("216.09", "200.00").replace("1416.59", "1400.50")
    assert import_text(conn, "d.png", "h4", changed)["status"] == "needs_review"


def test_ocr_warning_blocks_storage(tmp_path):
    conn = connect(tmp_path / "test.db")
    result = import_text(conn, "e.png", "h5", VALID, ["low OCR confidence on '1416.59'"])
    assert result["status"] == "needs_review"
    assert conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0] == 0
