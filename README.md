# 🧾 Credit Card Statement Parser

### 🚀 Objective
This project parses **credit card statements (PDFs)** from 5 major banks, extracting key details like cardholder name, last 4 digits, billing cycle, payment due date, and total amount due — even from **image-based or scanned PDFs**.

---

## 📂 Features

✅ Supports **5 major banks**: HDFC, ICICI, SBI, Axis, American Express  
✅ Extracts **5 key data points**:
- Cardholder Name  
- Last 4 Digits of Card  
- Billing Cycle  
- Payment Due Date  
- Total Amount Due  

✅ Handles **text-based and scanned (image) PDFs**  
✅ Includes **OCR fallback** using Tesseract  
✅ Uses **multi-threading** for parallel processing of multiple PDFs  
✅ Outputs results in a clean, normalized **JSON file**  
✅ Shows **Extraction Confidence** for each file (✅ or ⚠️)

---

## 🧠 How It Works

1. **Extract Text**:
   - Uses `pdfplumber` to read text-based PDFs.
   - Falls back to `pytesseract` (OCR) if no text is detected (for image-based PDFs).

2. **Regex-Based Extraction**:
   - Predefined regular expressions identify the 5 target fields.

3. **Normalization**:
   - Dates are standardized (`YYYY-MM-DD`)
   - Amounts are converted to `float`
   - Whitespace is cleaned

4. **Parallel Execution**:
   - Uses `ThreadPoolExecutor` to process multiple PDFs at once.

5. **Results**:
   - Saves all parsed data to `parsed_results_normalized.json` in the project root.

---

## ⚙️ Installation

### 1️⃣ Clone or Download the Repository
```bash
git clone https://github.com/NiteshVyas1/credit-card-parser.git
cd credit-card-parser
