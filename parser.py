import pdfplumber
import re
import os
import json
from concurrent.futures import ThreadPoolExecutor
from typing import Generator, List, Dict, Any
from pdf2image import convert_from_path
import pytesseract
from datetime import datetime

# --- Logging ---
def log(message: str):
    print(f"[INFO] {message}")

# --- Helper Functions ---
def clean(value: str) -> str:
    """Cleans up excessive whitespace and newlines."""
    return re.sub(r'\s+', ' ', value).strip() if value else None

def normalize_amount(amount_str: str) -> float:
    """Convert amount string like '₹1,23,456.78' to float 123456.78"""
    if not amount_str:
        return None
    clean_str = re.sub(r'[^\d.]', '', amount_str.replace(',', ''))
    try:
        return float(clean_str)
    except ValueError:
        return None

def normalize_date(date_str: str) -> str:
    """Normalize date to YYYY-MM-DD format"""
    if not date_str:
        return None
    for fmt in ('%d/%m/%Y', '%d-%m-%Y', '%d %b %Y', '%b %d, %Y', '%d %B %Y'):
        try:
            return datetime.strptime(date_str.strip(), fmt).strftime('%Y-%m-%d')
        except ValueError:
            continue
    return date_str  # fallback: return original if parsing fails

def extract_text(file_path: str) -> Generator[str, None, None]:
    """
    Extracts text from a PDF file page by page.
    Falls back to OCR if no text is detected (scanned PDF).
    """
    text_found = False
    text_pages = []

    try:
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text and text.strip():
                    text_found = True
                    text_pages.append(text)
    except Exception as e:
        log(f"Error reading PDF with pdfplumber: {e}")

    # OCR fallback
    if not text_found:
        log(f"⚠️ No text found, applying OCR: {os.path.basename(file_path)}")
        try:
            pages = convert_from_path(file_path, dpi=300)
            for page in pages:
                ocr_text = pytesseract.image_to_string(page, lang='eng')
                text_pages.append(ocr_text)
        except Exception as e:
            log(f"❌ OCR failed for {file_path}: {e}")

    return text_pages

def identify_bank(text: str) -> str:
    """Identifies the bank using regex search."""
    BANK_REGEX = re.compile(r'HDFC|ICICI|SBI|Axis|American Express|Amex', re.IGNORECASE)
    match = BANK_REGEX.search(text)
    if match:
        name = match.group(0).lower()
        return {
            "hdfc": "HDFC Bank",
            "icici": "ICICI Bank",
            "sbi": "SBI Bank",
            "axis": "Axis Bank",
            "american express": "American Express",
            "amex": "American Express"
        }[name]
    return "Unknown Bank"

# --- Precompiled Regex Patterns ---
CARDHOLDER_NAME_REGEX = re.compile(
    r"Cardholder Name\s*[:\-]?\s*([A-Z ]+)|"
    r"Name\s*[:\-]?\s*([A-Z ]+)|"
    r"Statement for\s*[:\-]?\s*([A-Z ]+)",
    re.IGNORECASE | re.DOTALL
)

CARD_LAST_4_REGEX = re.compile(
    r"(?:Card|Credit Card|Card No\.?)\s+.*?(?:\*\*|X{4,}|No\.?)[^\d]*(\d{4})|"
    r"\(\s*[Xx\*]{4,}[^\d]*(\d{4})|"
    r"X{4,}[^\d]*(\d{4})|\*\*(\d{4})",
    re.IGNORECASE | re.DOTALL
)

BILLING_CYCLE_REGEX = re.compile(
    r"(?:Statement Period|Billing Cycle|Period)[:\-]?\s*([0-9A-Za-z/ -]+(?:to|–|-)[0-9A-Za-z/ -]+)",
    re.IGNORECASE | re.DOTALL
)

PAYMENT_DUE_REGEX = re.compile(
    r"(?:Payment Due Date|Due Date|Pay By|Payment Date)[:\-]?\s*([0-9A-Za-z ,/-]+)",
    re.IGNORECASE | re.DOTALL
)

TOTAL_AMOUNT_REGEX = re.compile(
    r"(?:Total Amount Due|Amount Due|Outstanding Balance|Amount Payable|New Balance).*?(?:INR|₹|Rs\.?)?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?)|"
    r"(?:INR|₹|Rs\.?)\s+(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?)\s*(?:Total|Amount|Due|Balance)|"
    r"Total Due\s*[:\-]?\s*(?:INR|₹|Rs\.?)?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{1,2})?)",
    re.IGNORECASE | re.DOTALL
)

def search(pattern: re.Pattern, text: str) -> str:
    """Search using compiled regex."""
    match = pattern.search(text)
    if match:
        return next((g for g in match.groups() if g), None)
    return None

# --- Core Parsing ---
def parse_statement(file_path: str) -> Dict[str, Any]:
    """Extracts text and parses the 5 core fields from a single statement."""
    text = "\n".join(extract_text(file_path))
    bank = identify_bank(text)

    # Extract raw fields
    cardholder_name = clean(search(CARDHOLDER_NAME_REGEX, text))
    card_last_4 = search(CARD_LAST_4_REGEX, text)
    billing_cycle = clean(search(BILLING_CYCLE_REGEX, text))
    payment_due = clean(search(PAYMENT_DUE_REGEX, text))
    total_amount = search(TOTAL_AMOUNT_REGEX, text)

    # Normalize fields
    payment_due_norm = normalize_date(payment_due)
    billing_cycle_norm = billing_cycle  # optional: could parse start/end dates
    total_amount_norm = normalize_amount(total_amount)

    data = {
        "Bank": bank,
        "Cardholder Name": cardholder_name,
        "Card Last 4 Digits": card_last_4,
        "Billing Cycle": billing_cycle_norm,
        "Payment Due Date": payment_due_norm,
        "Total Amount Due": total_amount_norm
    }

    # Compute extraction confidence
    core_fields = ["Cardholder Name", "Card Last 4 Digits", "Billing Cycle", "Payment Due Date", "Total Amount Due"]
    filled = sum(1 for field in core_fields if data.get(field))
    data["Extraction Confidence"] = "✅" if filled == 5 else f"⚠️ {filled}/5 fields extracted"
    data["Filename"] = os.path.basename(file_path)
    return data

# --- Main Execution ---
def main(folder: str = "statements"):
    if not os.path.exists(folder):
        log(f"❌ ERROR: Folder '{folder}' not found. Place your PDFs in a folder named 'statements'.")
        return

    file_paths = [os.path.join(folder, f) for f in os.listdir(folder) if f.lower().endswith(".pdf")]
    results: List[Dict[str, Any]] = []

    log(f"📄 Found {len(file_paths)} PDF(s) to process.")

    # Process PDFs concurrently
    with ThreadPoolExecutor(max_workers=4) as executor:
        for result in executor.map(parse_statement, file_paths):
            results.append(result)
            log(f"✅ Processed: {result['Filename']} (Confidence: {result['Extraction Confidence']})")

    # Save results
    output_filename = "parsed_results_normalized.json"
    with open(output_filename, "w") as f:
        json.dump(results, f, indent=4)

    log(f"\n✅ Parsing completed. Results saved to '{output_filename}'.")

if __name__ == "__main__":
    main()
