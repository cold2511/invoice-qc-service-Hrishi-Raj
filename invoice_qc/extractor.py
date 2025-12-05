# invoice_qc/extractor.py

import json
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

import pdfplumber

from .schema import Invoice, LineItem


DATE_PATTERNS = [
    r"\b(\d{2}[/-]\d{2}[/-]\d{4})\b",  # 10/01/2024 or 10-01-2024
    r"\b(\d{4}[/-]\d{2}[/-]\d{2})\b",  # 2024-01-10
]

CURRENCY_CODES = ["INR", "EUR", "USD"]
CURRENCY_SYMBOLS = {"₹": "INR", "Rs": "INR", "€": "EUR", "$": "USD"}


def extract_text_from_pdf(path: Path) -> str:
    """Extract all text from a PDF file using pdfplumber."""
    with pdfplumber.open(str(path)) as pdf:
        texts = []
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            texts.append(page_text)
        return "\n".join(texts)


def find_first_date(text: str) -> Optional[str]:
    for pattern in DATE_PATTERNS:
        match = re.search(pattern, text)
        if match:
            return match.group(1)
    return None


def parse_date(value: Optional[str]) -> Optional[str]:
    """Return ISO date string (YYYY-MM-DD) or None."""
    if not value:
        return None

    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%d.%m.%Y"):
        try:
            dt = datetime.strptime(value, fmt)
            return dt.date().isoformat()
        except ValueError:
            continue
    return None


def extract_invoice_number(text: str) -> Optional[str]:
    patterns = [
        r"Invoice\s*(No\.?|Number|#)\s*[:\-]?\s*([A-Za-z0-9\-\/]+)",
        r"Inv\s*#\s*[:\-]?\s*([A-Za-z0-9\-\/]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            # last capturing group is likely the value
            return match.group(match.lastindex)
    return None


def extract_labeled_value(
    text: str, label_keywords: List[str], max_chars: int = 60
) -> Optional[str]:
    """
    Find a value following one of the labels in the text.

    Example: label_keywords=["Invoice Date"] will match "Invoice Date: 10/01/2024".
    """
    for label in label_keywords:
        pattern = rf"{re.escape(label)}\s*[:\-]?\s*(.+)"
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            value = match.group(1).strip()
            # Cut at newline
            value = value.splitlines()[0]
            if len(value) > max_chars:
                value = value[:max_chars]
            return value.strip()
    return None


def extract_currency(text: str) -> Optional[str]:
    # Check for explicit currency codes first
    for code in CURRENCY_CODES:
        if re.search(rf"\b{code}\b", text):
            return code

    # Then check for currency symbols
    for symbol, code in CURRENCY_SYMBOLS.items():
        if symbol in text:
            return code

    return None


def extract_totals(text: str) -> Dict[str, Optional[float]]:
    """
    Very simple heuristic for totals:
    Look for lines containing keywords near numbers.
    """
    net_total = None
    tax_amount = None
    gross_total = None

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    amount_pattern = r"([0-9]{1,3}(?:[,0-9]*)(?:\.\d{1,2})?)"

    for line in lines:
        # Gross / Grand total
        if re.search(r"(Grand\s+Total|Total\s+Amount|Invoice\s+Total)", line, re.I):
            m = re.search(amount_pattern, line.replace(",", ""))
            if m:
                gross_total = float(m.group(1))
        # Subtotal / Net
        elif re.search(r"(Subtotal|Net\s+Amount|Net\s+Total)", line, re.I):
            m = re.search(amount_pattern, line.replace(",", ""))
            if m:
                net_total = float(m.group(1))
        # Tax / GST
        elif re.search(r"(GST|Tax)", line, re.I):
            m = re.search(amount_pattern, line.replace(",", ""))
            if m:
                tax_amount = float(m.group(1))

    return {
        "net_total": net_total,
        "tax_amount": tax_amount,
        "gross_total": gross_total,
    }


def extract_parties(text: str) -> Dict[str, Optional[str]]:
    """
    Very heuristic: try to locate 'Seller', 'Supplier', 'Bill To', 'Buyer', 'Ship To'.
    """
    seller_name = None
    buyer_name = None
    seller_tax_id = None
    buyer_tax_id = None

    lines = text.splitlines()
    joined = "\n".join(lines)

    # Seller
    seller_block_match = re.search(
        r"(Seller|Supplier|From)\s*:\s*(.+)", joined, re.IGNORECASE
    )
    if seller_block_match:
        seller_name = seller_block_match.group(2).splitlines()[0].strip()

    # Buyer
    buyer_block_match = re.search(
        r"(Buyer|Bill\s*To|Ship\s*To|To)\s*:\s*(.+)", joined, re.IGNORECASE
    )
    if buyer_block_match:
        buyer_name = buyer_block_match.group(2).splitlines()[0].strip()

    # Simple GST/TAX ID heuristics
    taxid_pattern = r"\b(GSTIN|VAT\s*ID|Tax\s*ID)\s*[:\-]?\s*([A-Z0-9]+)"
    for line in lines:
        m = re.search(taxid_pattern, line, re.IGNORECASE)
        if m:
            value = m.group(2)
            if not seller_tax_id:
                seller_tax_id = value
            elif not buyer_tax_id:
                buyer_tax_id = value

    return {
        "seller_name": seller_name,
        "seller_tax_id": seller_tax_id,
        "buyer_name": buyer_name,
        "buyer_tax_id": buyer_tax_id,
    }


def extract_line_items(text: str) -> List[Dict[str, Any]]:
    """
    Very simple line item extraction.
    This will probably need adjustment for the actual sample PDFs.
    Strategy:
        - Find a header line containing 'Description' and 'Qty' and 'Rate'/'Price'.
        - Read following lines until a line that contains 'Subtotal'/'Total'.
    """
    lines = [line for line in text.splitlines()]
    items: List[Dict[str, Any]] = []

    header_index = None
    for i, line in enumerate(lines):
        if (
            re.search(r"Description", line, re.I)
            and re.search(r"(Qty|Quantity)", line, re.I)
            and re.search(r"(Rate|Price|Unit)", line, re.I)
        ):
            header_index = i
            break

    if header_index is None:
        return items

    for line in lines[header_index + 1 :]:
        if re.search(r"(Subtotal|Net\s+Amount|Grand\s+Total|Total\s+Amount)", line, re.I):
            break
        if not line.strip():
            continue

        # Very naive split: description ... qty ... rate ... total
        parts = re.split(r"\s{2,}", line.strip())
        if len(parts) < 4:
            continue  # not a valid row

        description = parts[0]
        try:
            quantity = float(parts[1].replace(",", ""))
            unit_price = float(parts[2].replace(",", ""))
            line_total = float(parts[3].replace(",", ""))
        except ValueError:
            # Skip rows that don't parse cleanly
            continue

        items.append(
            {
                "description": description,
                "quantity": quantity,
                "unit_price": unit_price,
                "line_total": line_total,
                "hsn_sac": None,
            }
        )

    return items


def parse_invoice_text(text: str, filename: str) -> Dict[str, Any]:
    """Parse free-form invoice text into an Invoice-like dict."""
    inv_number = extract_invoice_number(text) or filename

    raw_invoice_date = extract_labeled_value(
        text,
        ["Invoice Date", "Date"],
    ) or find_first_date(text)
    raw_due_date = extract_labeled_value(text, ["Due Date", "Payment Due Date"])

    invoice_date = parse_date(raw_invoice_date) or "2000-01-01"
    due_date = parse_date(raw_due_date)

    parties = extract_parties(text)
    totals = extract_totals(text)
    currency = extract_currency(text) or "INR"

    line_items_raw = extract_line_items(text)

    # Build Invoice model to leverage type validation, then return as dict
    invoice = Invoice(
        invoice_number=inv_number or filename,
        invoice_date=datetime.fromisoformat(invoice_date).date(),
        due_date=datetime.fromisoformat(due_date).date() if due_date else None,
        seller_name=parties.get("seller_name") or "UNKNOWN_SELLER",
        seller_tax_id=parties.get("seller_tax_id"),
        buyer_name=parties.get("buyer_name") or "UNKNOWN_BUYER",
        buyer_tax_id=parties.get("buyer_tax_id"),
        currency=currency,
        net_total=totals.get("net_total") or 0.0,
        tax_amount=totals.get("tax_amount") or 0.0,
        gross_total=totals.get("gross_total") or 0.0,
        payment_terms=extract_labeled_value(text, ["Payment Terms"]),
        external_reference=extract_labeled_value(
            text, ["PO Number", "Purchase Order", "Reference"]
        ),
        line_items=[LineItem(**li) for li in line_items_raw],
    )

    return invoice.dict()


def extract_pdfs(pdf_dir: str) -> List[Dict[str, Any]]:
    """Extract all PDFs from a directory into a list of invoice dicts."""
    pdf_path = Path(pdf_dir)
    if not pdf_path.is_dir():
        raise ValueError(f"{pdf_dir} is not a directory")

    result: List[Dict[str, Any]] = []
    for pdf_file in sorted(pdf_path.glob("*.pdf")):
        text = extract_text_from_pdf(pdf_file)
        invoice_dict = parse_invoice_text(text, filename=pdf_file.stem)
        result.append(invoice_dict)

    return result


def save_invoices_to_json(invoices: List[Dict[str, Any]], output_path: str) -> None:
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(invoices, f, indent=2, default=str)
