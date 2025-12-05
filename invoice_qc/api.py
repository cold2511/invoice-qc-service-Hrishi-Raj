# invoice_qc/api.py

from typing import List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .schema import Invoice, ValidationResponse
from .validator import validate_invoices

app = FastAPI(
    title="Invoice QC Service",
    description="Invoice Extraction & Quality Control HTTP API",
    version="0.1.0",
)

# Allow local dev from frontend if you build one
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # tighten later if needed
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/validate-json", response_model=ValidationResponse)
def validate_json(invoices: List[Invoice]):
    """
    Validate a list of invoice JSON objects.
    """
    # Convert pydantic models to dicts
    invoice_dicts = [inv.dict() for inv in invoices]
    return validate_invoices(invoice_dicts)


# (Optional Bonus) Example stub for extract-and-validate endpoint
# You can implement this later if you have time:
#
# from fastapi import UploadFile, File
# from .extractor import extract_text_from_pdf, parse_invoice_text
#
# @app.post("/extract-and-validate-pdfs", response_model=ValidationResponse)
# async def extract_and_validate_pdfs(files: List[UploadFile] = File(...)):
#     invoices = []
#     for f in files:
#         # You'd have to save file to temp or use pdfplumber from file-like
#         content = await f.read()
#         # Write to temp file or adjust extractor to work from bytes.
#         # For simplicity, this is left as a TODO for the assignment.
#     ...
