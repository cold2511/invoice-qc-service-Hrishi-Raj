

# Invoice QC Service – Hrishi Raj

A complete Invoice Extraction & Quality Control system that:

- Extracts structured invoice data from PDF files  
- Validates extracted data using custom business rules  
- Supports both CLI and HTTP API interfaces  
- (Bonus Ready) Extendable for frontend QC consoles  

This project fulfills the core requirements of the "Software Engineer Intern (Data & Development)" assignment.

---

## 🚀 Features

### ✓ PDF → JSON Extraction
Uses **pdfplumber** + regex-based heuristics to extract:
- Invoice number  
- Dates  
- Seller & buyer details  
- Currency  
- Totals (net, tax, gross)  
- Line items (description, quantity, unit price, line total)

### ✓ JSON → Validation Engine
Applies structured validation rules including:
- **Completeness checks**  
- **Format & type checks**  
- **Business rules**  
- **Anomaly & duplicate detection**

### ✓ CLI Tool
Provides:

extract validate full-run

### ✓ FastAPI Backend
Expose validation as:

POST /validate-json GET /health

Swagger UI available at:

http://127.0.0.1:8000/docs

---

# 🧩 Schema & Validation Design

## Invoice Schema Fields

| Field | Description |
|-------|-------------|
| invoice_number | Unique invoice ID |
| invoice_date | Invoice issue date |
| due_date | Payment due date |
| seller_name | Seller party name |
| seller_tax_id | Seller GSTIN / Tax ID |
| buyer_name | Buyer party name |
| buyer_tax_id | Buyer GSTIN / Tax ID |
| currency | Invoice currency code |
| net_total | Pre-tax total |
| tax_amount | Tax amount |
| gross_total | Final total |
| payment_terms | Payment description |
| external_reference | Purchase order or external ID |
| line_items | List of line items |

### Line Item Fields:
- description  
- quantity  
- unit_price  
- line_total  
- hsn_sac (optional)

---

## Validation Rules

### ✔ Completeness Rules
- `invoice_number`, `invoice_date`, `seller_name`, `buyer_name`, `currency`, `gross_total` must exist  
- Dates must be valid  
- Required fields cannot be empty  

### ✔ Format Rules
- Currency ∈ {INR, USD, EUR}  
- Totals must be numeric  
- Dates must fall between 2000–future 1 year  

### ✔ Business Rules
- `net_total + tax_amount ≈ gross_total`  
- Sum of line item totals ≈ net_total  
- due_date ≥ invoice_date  

### ✔ Anomaly Rules
- Totals cannot be negative  
- Duplicate invoices detected by:  
  `(invoice_number, seller_name, invoice_date)`  

---

# 🏗️ Architecture

invoice_qc/ │ ├── schema.py          # Pydantic models for invoices and validation results ├── extractor.py       # PDF → text → structured invoice extraction ├── validator.py       # Validation rules + summary engine ├── cli.py             # CLI entrypoints for extract/validate/full-run └── api.py             # FastAPI service exposing /validate-json & /health

---

# 🔄 Data Flow Diagram (Mermaid)

```mermaid
flowchart LR
    A[PDF Files] --> B[Extractor Module\n(PDF → JSON)]
    B --> C[extracted_invoices.json]
    C --> D[Validator Module]
    D --> E[Validation Report JSON]
    D --> F[FastAPI /validate-json]
    F --> G[(Frontend / Other Systems)]


---

🛠️ Setup & Installation

1. Clone the repository

git clone https://github.com/<your-username>/invoice-qc-service-<your-name>.git
cd invoice-qc-service-<your-name>

2. Create a virtual environment

python -m venv venv
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate

3. Install dependencies

pip install -r requirements.txt

4. Place sample PDFs

Put the provided invoices here:

samples/pdfs/


---

🧪 CLI Usage

Extract only

python -m invoice_qc.cli extract --pdf-dir samples/pdfs --output extracted_invoices.json

Validate only

python -m invoice_qc.cli validate --input extracted_invoices.json --report validation_report.json

Full pipeline

python -m invoice_qc.cli full-run --pdf-dir samples/pdfs --report validation_report.json


---

🌐 API Usage

Run the server

uvicorn invoice_qc.api:app --reload

Endpoints

1. Health Check

GET /health

2. Validate JSON

POST /validate-json

Use Swagger UI:

http://127.0.0.1:8000/docs


---

📦 Example API Request

[
  {
    "invoice_number": "INV-001",
    "invoice_date": "2024-01-10",
    "seller_name": "ABC Pvt Ltd",
    "buyer_name": "XYZ Corp",
    "currency": "INR",
    "net_total": 100.0,
    "tax_amount": 18.0,
    "gross_total": 118.0,
    "line_items": []
  }
]


---

🧠 AI Usage Notes

I used AI tools (ChatGPT) for:

Understanding best practices for structuring FastAPI apps

Generating regex patterns for PDF extraction

Writing boilerplate CLI code

Improving readability of validation logic


Incorrect AI Suggestion I Fixed

AI initially suggested extracting line items using basic string splitting.
I improved it by:

Adding multi-space regex

Stopping extraction on "Subtotal", "Total", etc.

Ensuring numeric parsing robustness


This made extraction more reliable.


---

⚠️ Assumptions & Limitations

Extraction is heuristic-based and may not work for irregular PDF formats

Totals must follow typical invoice wording (“Subtotal”, “Tax”, “Total Amount”)

Line item extraction may require adjustments based on new formats

Duplicate rule assumes invoice_number + seller + invoice_date uniquely identifies invoices



---

🎥 Explanation Video

A 10–20 minute demonstration video is included here:

👉 VIDEO LINK: loom video link
video link1:https://www.loom.com/share/565af527a0ea42b68547517bc683b603

video link2:https://www.loom.com/share/34189ea718eb4712acecd0d07047f455


---

📬 Contact

Feel free to reach out if you have questions!

Hrishi Raj
hrishistonecold123@gmail.com


