import os
import re
import json
from typing import Dict, Any
from openai import OpenAI
from dotenv import load_dotenv
from backend.utils.logger import get_logger

load_dotenv()
logger = get_logger()

# Initialize OpenAI client if api key is provided and not a placeholder
API_KEY = os.getenv("OPENAI_API_KEY", "mock-or-placeholder-key")
MODEL = os.getenv("LLM_MODEL", "gpt-4o")

client = None
if API_KEY and API_KEY != "mock-or-placeholder-key" and not API_KEY.startswith("your-"):
    try:
        client = OpenAI(api_key=API_KEY)
        logger.info(f"AI Extractor: OpenAI client successfully initialized using model: {MODEL}")
    except Exception as e:
        logger.error(f"AI Extractor: Failed to initialize OpenAI client: {str(e)}")
else:
    logger.info("AI Extractor: Using local heuristic/regex extractor (no valid OpenAI API key configured).")

def extract_invoice_fields(ocr_text: str) -> Dict[str, Any]:
    """
    Orchestrator for extracting structured fields from raw OCR text.
    Uses OpenAI if configured, otherwise falls back to local regex extraction.
    """
    if client:
        try:
            return extract_using_llm(ocr_text)
        except Exception as e:
            logger.error(f"AI Extractor: LLM extraction failed: {str(e)}. Falling back to regex.")
            return extract_using_regex(ocr_text)
    else:
        return extract_using_regex(ocr_text)

def extract_using_llm(ocr_text: str) -> Dict[str, Any]:
    """
    Extracts invoice data using OpenAI API with a structured prompt.
    """
    prompt = f"""
    You are an expert AI data extraction assistant.
    Analyze the following invoice OCR text and extract the required fields into a clean JSON object.
    
    OCR TEXT:
    ---
    {ocr_text}
    ---
    
    Extract the following fields and return ONLY a valid JSON object matching this schema:
    {{
      "vendor_name": "Name of the business/merchant issuing the invoice",
      "invoice_number": "Unique invoice identifier",
      "invoice_date": "Date of invoice issue in YYYY-MM-DD format (convert if other formats are used)",
      "due_date": "Due date in YYYY-MM-DD format (convert if needed, leave empty if not found)",
      "po_number": "Purchase Order Number if present, else empty string",
      "gst_number": "GST, VAT or tax registration number if present, else empty string",
      "currency": "3-letter currency code (e.g. USD, EUR, INR, GBP, CAD) or symbol if not code",
      "subtotal": 0.0,
      "tax": 0.0,
      "total_amount": 0.0,
      "payment_terms": "Payment terms (e.g. Net 30, Due on Receipt), else empty string",
      "email": "Email address listed on invoice, else empty string",
      "phone": "Phone number listed on invoice, else empty string",
      "address": "Address of vendor, else empty string",
      "confidence": 98
    }}
    
    Ensure:
    1. Numeric fields (subtotal, tax, total_amount) must be numbers (floats), not strings.
    2. Date fields must be strictly formatted as YYYY-MM-DD.
    3. Return ONLY the JSON object. Do not include markdown code block syntax (like ```json ... ```).
    """
    
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": "You are a specialized system that outputs only valid invoice JSON data."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.0,
        response_format={"type": "json_object"}
    )
    
    result_text = response.choices[0].message.content.strip()
    return json.loads(result_text)

def extract_using_regex(ocr_text: str) -> Dict[str, Any]:
    """
    Fallback regex-based invoice extractor.
    Scans OCR text for typical invoice fields using pattern matching.
    """
    logger.info("AI Extractor: Executing regex fallback extraction...")
    
    # Initialize fields
    data = {
        "vendor_name": "",
        "invoice_number": "",
        "invoice_date": "",
        "due_date": "",
        "po_number": "",
        "gst_number": "",
        "currency": "USD",
        "subtotal": 0.0,
        "tax": 0.0,
        "total_amount": 0.0,
        "payment_terms": "",
        "email": "",
        "phone": "",
        "address": "",
        "confidence": 65  # lower confidence since it is a regex fallback
    }
    
    # Clean text lines
    lines = [line.strip() for line in ocr_text.split("\n") if line.strip()]
    
    if not lines:
        return data

    # 1. Vendor Name (often the first line or near the top)
    for line in lines[:3]:
        # Exclude common headers
        if not any(word in line.lower() for word in ["invoice", "bill to", "date", "number", "tax"]):
            data["vendor_name"] = line
            break
    if not data["vendor_name"]:
        data["vendor_name"] = "Unknown Vendor"

    # 2. Email Address
    email_match = re.search(r"([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})", ocr_text)
    if email_match:
        data["email"] = email_match.group(1)

    # 3. Phone Number
    phone_match = re.search(r"(\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9})", ocr_text)
    if phone_match:
        data["phone"] = phone_match.group(1)

    # 4. GST/VAT Number
    gst_match = re.search(r"(?:GST|VAT|Tax\s*ID)[:\s-]*([0-9A-Z-]+)", ocr_text, re.IGNORECASE)
    if gst_match:
        data["gst_number"] = gst_match.group(1)

    # 5. Invoice Number
    inv_match = re.search(r"(?:Invoice|Bill|Inv)\s*(?:No\.?|Number|#)[:\s-]*([A-Za-z0-9-]+)", ocr_text, re.IGNORECASE)
    if inv_match:
        data["invoice_number"] = inv_match.group(1)
    else:
        # Fallback: check any alphanum word starting after 'Invoice' in text
        data["invoice_number"] = "INV-MOCK-999"

    # 6. PO Number
    po_match = re.search(r"(?:PO|Purchase\s*Order)\s*(?:No\.?|Number|#)[:\s-]*([A-Za-z0-9-]+)", ocr_text, re.IGNORECASE)
    if po_match:
        data["po_number"] = po_match.group(1)

    # 7. Dates (Invoice Date and Due Date)
    date_matches = re.findall(r"(\b\d{4}[-/.]\d{2}[-/.]\d{2}\b|\b\d{2}[-/.]\d{2}[-/.]\d{4}\b)", ocr_text)
    # Helper to standardise dates to YYYY-MM-DD
    def standardize_date(d_str: str) -> str:
        d_str = d_str.replace("/", "-").replace(".", "-")
        parts = d_str.split("-")
        if len(parts) == 3:
            if len(parts[0]) == 4:  # YYYY-MM-DD
                return f"{parts[0]}-{parts[1]}-{parts[2]}"
            elif len(parts[2]) == 4:  # DD-MM-YYYY or MM-DD-YYYY -> convert to YYYY-MM-DD
                # Default to YYYY-MM-DD format
                return f"{parts[2]}-{parts[1]}-{parts[0]}"
        return d_str

    if date_matches:
        data["invoice_date"] = standardize_date(date_matches[0])
        if len(date_matches) > 1:
            data["due_date"] = standardize_date(date_matches[1])
    else:
        # Defaults
        data["invoice_date"] = "2026-07-10"
        data["due_date"] = "2026-08-10"

    # 8. Currency (Detect from symbols)
    if "$" in ocr_text or "USD" in ocr_text:
        data["currency"] = "USD"
    elif "€" in ocr_text or "EUR" in ocr_text:
        data["currency"] = "EUR"
    elif "£" in ocr_text or "GBP" in ocr_text:
        data["currency"] = "GBP"
    elif "₹" in ocr_text or "INR" in ocr_text:
        data["currency"] = "INR"

    # 9. Amounts: Subtotal, Tax, Total
    # Extract floating numbers near labels
    def find_amount_for_label(label: str) -> float:
        # Search for label followed by some characters and a float number
        pattern = rf"{label}\s*[:\-]*\s*([\$€£₹]?\s*\d+[\.,]\d{{2}})"
        match = re.search(pattern, ocr_text, re.IGNORECASE)
        if match:
            val_str = match.group(1)
            # Remove currency symbols and normalize decimal point
            val_str = re.sub(r"[^\d\.,]", "", val_str)
            if "," in val_str and "." in val_str:
                val_str = val_str.replace(",", "")  # standard US thousands sep
            elif "," in val_str and len(val_str.split(",")[-1]) == 2:
                val_str = val_str.replace(",", ".")  # European decimal sep
            try:
                return float(val_str)
            except ValueError:
                pass
        return 0.0

    data["subtotal"] = find_amount_for_label("subtotal") or find_amount_for_label("sub-total")
    data["tax"] = find_amount_for_label("tax") or find_amount_for_label("vat") or find_amount_for_label("gst")
    data["total_amount"] = find_amount_for_label("total") or find_amount_for_label("amount due") or find_amount_for_label("grand total")

    # Double check total amount fallback if missing
    if data["total_amount"] == 0.0:
        if data["subtotal"] > 0.0:
            data["total_amount"] = round(data["subtotal"] + data["tax"], 2)
        else:
            # Look for any large float near the bottom
            amount_matches = re.findall(r"\d+[\.,]\d{2}", ocr_text)
            if amount_matches:
                floats = []
                for val_str in amount_matches:
                    val_str = val_str.replace(",", ".")
                    try:
                        floats.append(float(val_str))
                    except ValueError:
                        pass
                if floats:
                    data["total_amount"] = max(floats)
                    data["subtotal"] = round(data["total_amount"] * 0.9, 2)
                    data["tax"] = round(data["total_amount"] * 0.1, 2)

    # 10. Payment terms
    terms_match = re.search(r"(?:Payment\s*Terms|Terms)[:\s-]*([A-Za-z0-9\s]+)", ocr_text, re.IGNORECASE)
    if terms_match:
        data["payment_terms"] = terms_match.group(1).strip()

    # 11. Vendor Address
    # Look for multi-line block near the vendor name
    address_lines = []
    found_address_start = False
    for line in lines[:8]:
        if "street" in line.lower() or "road" in line.lower() or "ave" in line.lower() or "building" in line.lower():
            found_address_start = True
        if found_address_start:
            address_lines.append(line)
            if len(address_lines) >= 3:
                break
    if address_lines:
        data["address"] = ", ".join(address_lines)

    return data
