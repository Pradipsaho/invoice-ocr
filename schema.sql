CREATE TABLE IF NOT EXISTS invoices (
    id             INTEGER PRIMARY KEY,
    vendor_key     TEXT    NOT NULL,
    invoice_number TEXT    NOT NULL,
    vendor         TEXT    NOT NULL,
    invoice_date   TEXT    NOT NULL,
    currency       TEXT    NOT NULL,
    subtotal_paise INTEGER NOT NULL,
    tax_paise      INTEGER NOT NULL,
    total_paise    INTEGER NOT NULL CHECK (subtotal_paise + tax_paise = total_paise),
    first_source   TEXT    NOT NULL,
    UNIQUE (vendor_key, invoice_number)
);

CREATE TABLE IF NOT EXISTS sources (
    filename   TEXT NOT NULL,
    sha256     TEXT NOT NULL,
    raw_text   TEXT NOT NULL,
    status     TEXT NOT NULL,
    reasons    TEXT NOT NULL,
    invoice_id INTEGER REFERENCES invoices(id),
    PRIMARY KEY (filename, sha256)
);
