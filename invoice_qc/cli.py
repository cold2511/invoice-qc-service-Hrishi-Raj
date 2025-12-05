# invoice_qc/cli.py

import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any

from .extractor import extract_pdfs, save_invoices_to_json
from .validator import validate_invoices


def cmd_extract(args: argparse.Namespace) -> int:
    invoices = extract_pdfs(args.pdf_dir)
    save_invoices_to_json(invoices, args.output)
    print(f"Extracted {len(invoices)} invoices to {args.output}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    input_path = Path(args.input)
    if not input_path.is_file():
        print(f"Input file not found: {input_path}", file=sys.stderr)
        return 1

    with open(input_path, "r", encoding="utf-8") as f:
        invoices: List[Dict[str, Any]] = json.load(f)

    resp = validate_invoices(invoices)

    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            json.dump(resp.dict(), f, indent=2, default=str)
        print(f"Validation report written to {args.report}")

    # Human-readable summary
    s = resp.summary
    print("\nValidation Summary")
    print("------------------")
    print(f"Total invoices : {s.total_invoices}")
    print(f"Valid invoices : {s.valid_invoices}")
    print(f"Invalid invoices: {s.invalid_invoices}")
    print("\nTop errors:")
    for err, count in sorted(s.error_counts.items(), key=lambda x: -x[1])[:5]:
        print(f"  {err}: {count}")

    # Exit non-zero if invalid invoices
    return 0 if s.invalid_invoices == 0 else 1


def cmd_full_run(args: argparse.Namespace) -> int:
    # Extract
    invoices = extract_pdfs(args.pdf_dir)
    if args.intermediate_output:
        save_invoices_to_json(invoices, args.intermediate_output)
        print(f"Extracted invoices to {args.intermediate_output}")

    # Validate
    resp = validate_invoices(invoices)

    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            json.dump(resp.dict(), f, indent=2, default=str)
        print(f"Validation report written to {args.report}")

    s = resp.summary
    print("\nFull Run Summary")
    print("----------------")
    print(f"Total invoices : {s.total_invoices}")
    print(f"Valid invoices : {s.valid_invoices}")
    print(f"Invalid invoices: {s.invalid_invoices}")

    return 0 if s.invalid_invoices == 0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="invoice-qc",
        description="Invoice Extraction & Quality Control Service CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # extract
    p_extract = subparsers.add_parser("extract", help="Extract invoices from PDFs")
    p_extract.add_argument("--pdf-dir", required=True, help="Directory with PDF files")
    p_extract.add_argument(
        "--output",
        required=True,
        help="Path to write extracted_invoices.json",
    )
    p_extract.set_defaults(func=cmd_extract)

    # validate
    p_validate = subparsers.add_parser("validate", help="Validate extracted invoices")
    p_validate.add_argument(
        "--input",
        required=True,
        help="Path to extracted_invoices.json",
    )
    p_validate.add_argument(
        "--report",
        required=False,
        help="Path to write validation_report.json",
    )
    p_validate.set_defaults(func=cmd_validate)

    # full-run
    p_full = subparsers.add_parser(
        "full-run", help="Extract and validate in one command"
    )
    p_full.add_argument("--pdf-dir", required=True, help="Directory with PDF files")
    p_full.add_argument(
        "--report",
        required=False,
        help="Path to write validation_report.json",
    )
    p_full.add_argument(
        "--intermediate-output",
        required=False,
        help="Optional path to save extracted_invoices.json",
    )
    p_full.set_defaults(func=cmd_full_run)

    return parser


def main(argv: List[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
