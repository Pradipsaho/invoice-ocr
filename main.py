import argparse
import hashlib
import json
import sys
from pathlib import Path

import pytesseract

from database import connect, import_text, save_source
from ocr import read_image

IMAGE_TYPES = {".png", ".jpg", ".jpeg"}


def run(folder, db_path, report_path):
    images = sorted(
        (p for p in folder.iterdir() if p.suffix.lower() in IMAGE_TYPES),
        key=lambda p: p.stem.lower(),  # invoice-101 before invoice-101-copy
    )
    conn = connect(db_path)
    results = []
    for path in images:
        sha256 = ""
        try:
            sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
            text, warnings = read_image(path)
            results.append(import_text(conn, path.name, sha256, text, warnings))
        except Exception as error:  # one bad file must not stop the others
            reasons = [f"processing failed: {type(error).__name__}: {error}"]
            with conn:
                save_source(conn, path.name, sha256, "", "failed", reasons)
            results.append({"source": path.name, "status": "failed",
                            "reasons": reasons, "record": None, "raw_text": ""})
    conn.close()
    report_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return results


def main():
    args = argparse.ArgumentParser(description="Import invoice images into SQLite")
    args.add_argument("folder", type=Path)
    args.add_argument("--db", default="invoices.db")
    args.add_argument("--report", type=Path, default=Path("report.json"))
    options = args.parse_args()

    if not options.folder.is_dir():
        sys.exit(f"Folder not found: {options.folder}")
    try:
        pytesseract.get_tesseract_version()
    except pytesseract.TesseractNotFoundError:
        sys.exit("Tesseract is not installed or not on PATH. See README.")

    for result in run(options.folder, options.db, options.report):
        print(f"{result['source']:28} {result['status']:13} {'; '.join(result['reasons'])}")


if __name__ == "__main__":
    main()
