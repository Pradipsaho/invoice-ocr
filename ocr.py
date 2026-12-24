"""Read an image twice (original and 2x) and report anything OCR was unsure about."""
import pytesseract
from PIL import Image

from parser import parse_invoice

MIN_CONFIDENCE = 60  # tuned on the four sample images only


def read_pass(image):
    text = pytesseract.image_to_string(image, config="--psm 6", timeout=30)
    data = pytesseract.image_to_data(
        image, config="--psm 6", timeout=30, output_type=pytesseract.Output.DICT
    )
    unsure = [
        word for word, conf in zip(data["text"], data["conf"])
        if word.strip() and float(conf) < MIN_CONFIDENCE
    ]
    return text, unsure


def read_image(path):
    """Return (raw_text, warnings). Any warning sends the scan to review."""
    with Image.open(path) as source:
        small = source.convert("L")
    large = small.resize((small.width * 2, small.height * 2))
    small_text, small_unsure = read_pass(small)
    text, large_unsure = read_pass(large)

    warnings = [f"low OCR confidence on '{w}'" for w in sorted(set(small_unsure + large_unsure))]
    first, second = parse_invoice(small_text)[0], parse_invoice(text)[0]
    warnings += [f"OCR passes disagree on {field}" for field in first if first[field] != second[field]]
    return text, warnings
