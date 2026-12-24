# Invoice OCR importer

Reads invoice images with Tesseract, validates them, stores valid ones in SQLite and writes a JSON report.

## Setup
1. Install Python 3.10+.
2. Install Tesseract OCR and put it on PATH.
   - Windows: installer from https://github.com/UB-Mannheim/tesseract/wiki
   - Ubuntu: `sudo apt install tesseract-ocr`
   - macOS: `brew install tesseract`
3. `python -m venv .venv`, activate it, then `pip install -r requirements.txt`

## Run and test
    python main.py fixtures --db invoices.db --report report.json
    python -m pytest -v

Tested with Python 3.11.9 and Tesseract 5.5.6 on macOS. Tests use fixed text and do not need OCR.

## Design
- Files: `ocr.py` (image to text), `parser.py` (extract and validate), `database.py` + `schema.sql` (storage), `main.py` (CLI).
- Money is stored as integer paise.
- Duplicate key: vendor (ignoring case and extra spaces) + invoice number. Different vendors can reuse a number. If the key matches but the date or amounts differ, the scan goes to review and the stored invoice is not changed.
- Every scan is kept in `sources` (filename + file hash), linked to its invoice.

## Handling uncertain OCR
At original size Tesseract read the unclear total `11?0.00` on invoice 103 as `1170.00`. So each image is read at 1x and 2x. A low-confidence word or a disagreement between the passes sends the scan to `needs_review`. Missing values are never calculated or guessed.

## Assumptions
- Labels are exactly Invoice, Vendor, Date, Currency, Subtotal, Tax, Total, one per line.
- Currency is INR. `01/10/2026` is read as day/month/year (1 October).

## Limitations
- Only this layout; no rotation or noise correction. No PDFs.
- The confidence threshold (60) was tuned on four clean synthetic images.
- Spelling differences in a vendor name would create a second invoice.
- If a file is replaced under the same name, the earlier invoice stays in the database.

## Human correction and retries (not built)
A review command would list `needs_review` scans beside their images, let a person enter the correct values, re-validate them and record who changed what. Retries would apply only to temporary failures such as OCR timeouts or a locked database.

## A real issue I solved
While running this project on macOS I got `ModuleNotFoundError: No module named 'pytesseract'`. The cause was that the virtual environment was not activated, so `python3` was using a different Python. I activated `.venv` and installed the requirements inside it. I solved it with help from Claude (AI). This was a solo task, so no team was involved.

## Time spent and AI use
Time spent: about 4-5 hours, including Git, Tesseract and environment setup on macOS.

The code and this README were drafted with Claude (AI). I installed the dependencies on macOS, ran the importer on the four sample images and checked the output (2 stored, 1 duplicate, 1 needs_review), and ran the tests (5 passed). I have not changed the program logic.
