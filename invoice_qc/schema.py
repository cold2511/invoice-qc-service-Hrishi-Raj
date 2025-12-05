# invoice_qc/schema.py

from datetime import date
from typing import List, Optional, Dict
from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str = Field(..., description="Item description")
    quantity: float = Field(..., description="Quantity of the item")
    unit_price: float = Field(..., description="Price per unit")
    line_total: float = Field(..., description="Total amount for this line item")
    hsn_sac: Optional[str] = Field(
        None, description="HSN/SAC code for tax purposes (optional)"
    )


class Invoice(BaseModel):
    invoice_number: str
    invoice_date: date
    due_date: Optional[date] = None

    seller_name: str
    seller_tax_id: Optional[str] = None

    buyer_name: str
    buyer_tax_id: Optional[str] = None

    currency: str

    net_total: float
    tax_amount: float
    gross_total: float

    payment_terms: Optional[str] = None
    external_reference: Optional[str] = None  # e.g. PO number

    line_items: List[LineItem] = Field(
        default_factory=list,
        description="List of line items on the invoice",
    )


class InvoiceValidationResult(BaseModel):
    invoice_id: str
    is_valid: bool
    errors: List[str]


class ValidationSummary(BaseModel):
    total_invoices: int
    valid_invoices: int
    invalid_invoices: int
    error_counts: Dict[str, int]


class ValidationResponse(BaseModel):
    summary: ValidationSummary
    results: List[InvoiceValidationResult]


