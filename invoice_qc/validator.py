# invoice_qc/validator.py

from collections import Counter
from datetime import date, datetime
from typing import List, Dict, Any, Tuple, Optional

from .schema import (
    InvoiceValidationResult,
    ValidationSummary,
    ValidationResponse,
)


TOLERANCE = 0.01
ALLOWED_CURRENCIES = {"INR", "EUR", "USD"}


def _parse_date(value: Any) -> Optional[date]:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value).date()
        except ValueError:
            return None
    return None


# ----------------- Per-invoice rules -----------------


def rule_required_fields(inv: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    required_fields = [
        "invoice_number",
        "invoice_date",
        "seller_name",
        "buyer_name",
        "currency",
        "gross_total",
    ]
    for field in required_fields:
        if inv.get(field) in (None, "", []):
            errors.append(f"missing_field: {field}")
    return errors


def rule_date_valid(inv: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    invoice_date = _parse_date(inv.get("invoice_date"))
    due_date = _parse_date(inv.get("due_date"))

    if invoice_date is None:
        errors.append("format_error: invoice_date")
    else:
        # Reasonable date range
        if invoice_date < date(2000, 1, 1) or invoice_date > date.today().replace(
            year=date.today().year + 1
        ):
            errors.append("range_error: invoice_date")

    if due_date is not None and invoice_date is not None:
        if due_date < invoice_date:
            errors.append("business_rule_failed: due_date_before_invoice_date")

    return errors


def rule_currency_valid(inv: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    currency = inv.get("currency")
    if not currency or currency not in ALLOWED_CURRENCIES:
        errors.append("format_error: currency")
    return errors


def rule_totals_consistency(inv: Dict[str, Any]) -> List[str]:
    errors: List[str] = []

    net_total = inv.get("net_total")
    tax_amount = inv.get("tax_amount")
    gross_total = inv.get("gross_total")

    try:
        net = float(net_total)
        tax = float(tax_amount)
        gross = float(gross_total)
    except (TypeError, ValueError):
        errors.append("format_error: totals_not_numeric")
        return errors

    # Non-negative check
    if net < 0 or tax < 0 or gross < 0:
        errors.append("anomaly: negative_totals")

    # net + tax ≈ gross
    if abs((net + tax) - gross) > TOLERANCE:
        errors.append("business_rule_failed: totals_mismatch")

    # Line items check
    line_items = inv.get("line_items") or []
    if line_items:
        try:
            sum_lines = sum(float(li.get("line_total", 0)) for li in line_items)
            if abs(sum_lines - net) > TOLERANCE:
                errors.append("business_rule_failed: line_items_sum_mismatch")
        except (TypeError, ValueError):
            errors.append("format_error: line_items_not_numeric")

    return errors


def validate_single_invoice(inv: Dict[str, Any]) -> InvoiceValidationResult:
    """Apply all per-invoice rules and return a validation result."""
    errors: List[str] = []
    errors.extend(rule_required_fields(inv))
    errors.extend(rule_date_valid(inv))
    errors.extend(rule_currency_valid(inv))
    errors.extend(rule_totals_consistency(inv))

    invoice_id = str(inv.get("invoice_number") or inv.get("external_reference") or "UNKNOWN")

    is_valid = len(errors) == 0

    return InvoiceValidationResult(
        invoice_id=invoice_id,
        is_valid=is_valid,
        errors=errors,
    )


# ----------------- Batch rules -----------------


def apply_duplicate_rule(
    invoices: List[Dict[str, Any]], results: List[InvoiceValidationResult]
) -> None:
    """
    Adds `anomaly: duplicate_invoice` to results where duplicates are found.
    Duplicate key: (invoice_number, seller_name, invoice_date)
    """
    key_to_indices: Dict[Tuple[Any, Any, Any], List[int]] = {}

    for idx, inv in enumerate(invoices):
        key = (
            inv.get("invoice_number"),
            inv.get("seller_name"),
            str(inv.get("invoice_date")),
        )
        key_to_indices.setdefault(key, []).append(idx)

    for key, indices in key_to_indices.items():
        if len(indices) > 1:
            for i in indices:
                results[i].errors.append("anomaly: duplicate_invoice")
                results[i].is_valid = False


# ----------------- Public API -----------------


def validate_invoices(
    invoices: List[Dict[str, Any]],
) -> ValidationResponse:
    """Validate a batch of invoices and return per-invoice and summary."""
    results: List[InvoiceValidationResult] = [
        validate_single_invoice(inv) for inv in invoices
    ]

    # Apply batch-level duplicate rule
    apply_duplicate_rule(invoices, results)

    # Summary
    total = len(results)
    valid = sum(1 for r in results if r.is_valid)
    invalid = total - valid

    error_counter: Counter = Counter()
    for r in results:
        error_counter.update(r.errors)

    summary = ValidationSummary(
        total_invoices=total,
        valid_invoices=valid,
        invalid_invoices=invalid,
        error_counts=dict(error_counter),
    )

    return ValidationResponse(summary=summary, results=results)
