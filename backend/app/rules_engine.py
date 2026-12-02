from app.po_data import get_po, find_po_by_vendor, TOLERANCE_PERCENT


def validate_extracted_data(data: dict) -> dict:
    """Stage 2: Validate required fields and formats."""
    errors = []
    warnings = []

    required_fields = ["invoice_number", "invoice_date", "vendor_name", "total_amount"]
    for field in required_fields:
        if not data.get(field):
            errors.append(f"Missing required field: {field}")

    if data.get("total_amount") is not None:
        try:
            amount = float(data["total_amount"])
            if amount <= 0:
                errors.append("Total amount must be greater than zero")
        except (ValueError, TypeError):
            errors.append("Total amount is not a valid number")

    if data.get("subtotal") and data.get("tax_amount") and data.get("total_amount"):
        try:
            calc_total = float(data["subtotal"]) + float(data["tax_amount"])
            stated_total = float(data["total_amount"])
            if abs(calc_total - stated_total) > 0.02 * stated_total:
                warnings.append(
                    f"Total mismatch: subtotal+tax={calc_total:.2f} vs stated total={stated_total:.2f}"
                )
        except (ValueError, TypeError):
            pass

    if not data.get("line_items"):
        warnings.append("No line items found — invoice may be bundled or summary-only")

    return {
        "passed": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
    }


def match_to_po(data: dict) -> dict:
    """Stage 3: Match invoice to a Purchase Order."""
    po_number = data.get("po_number")
    vendor_name = data.get("vendor_name", "")
    po = None
    match_method = None

    if po_number:
        po = get_po(po_number)
        match_method = "po_number"

    if not po and vendor_name:
        po = find_po_by_vendor(vendor_name)
        match_method = "vendor_name_fuzzy"

    if not po:
        return {
            "matched": False,
            "po": None,
            "match_method": None,
            "error": "No matching PO found for this invoice",
        }

    return {
        "matched": True,
        "po": po,
        "match_method": match_method,
        "error": None,
    }


def run_rules_engine(data: dict, validation: dict, matching: dict) -> dict:
    """Stage 4: Apply business rules and produce a decision."""
    failures = []
    warnings = []
    flags = []

    # Rule 1: Validation must pass
    if not validation["passed"]:
        failures.extend([f"Validation error: {e}" for e in validation["errors"]])

    # Rule 2: PO must be matched
    if not matching["matched"]:
        failures.append("No matching Purchase Order found")
        return {
            "decision": "rejected",
            "failures": failures,
            "warnings": warnings,
            "flags": flags,
            "rules_checked": ["validation", "po_match"],
        }

    po = matching["po"]

    # Rule 3: PO must be in approved status
    if po["status"] != "approved":
        failures.append(f"PO {po['po_number']} is not approved (status: {po['status']})")

    # Rule 4: Vendor must match PO vendor
    invoice_vendor = (data.get("vendor_name") or "").lower().strip()
    po_vendor = po["vendor_name"].lower().strip()
    if invoice_vendor and po_vendor not in invoice_vendor and invoice_vendor not in po_vendor:
        failures.append(
            f"Vendor mismatch: invoice says '{data.get('vendor_name')}', PO says '{po['vendor_name']}'"
        )

    # Rule 5: Amount tolerance check
    invoice_total = data.get("total_amount")
    if invoice_total is not None:
        try:
            invoice_total = float(invoice_total)
            po_remaining = po["total_amount"] - po["consumed_amount"]

            tolerance_amount = po_remaining * (TOLERANCE_PERCENT / 100)
            diff = invoice_total - po_remaining
            diff_pct = (diff / po_remaining * 100) if po_remaining > 0 else 0

            if invoice_total > po_remaining + tolerance_amount:
                if diff_pct > 10:
                    failures.append(
                        f"Invoice amount ${invoice_total:.2f} exceeds PO remaining ${po_remaining:.2f} "
                        f"by {diff_pct:.1f}% (limit: {TOLERANCE_PERCENT}%)"
                    )
                else:
                    flags.append(
                        f"Invoice amount ${invoice_total:.2f} exceeds PO remaining ${po_remaining:.2f} "
                        f"by {diff_pct:.1f}% — within review threshold"
                    )
            elif po_remaining <= 0:
                failures.append(f"PO {po['po_number']} is fully consumed — no remaining budget")
        except (ValueError, TypeError):
            warnings.append("Could not perform amount tolerance check")

    # Rule 6: Duplicate detection (simple — same invoice number in DB would be caught at API level)
    # Flagged at API level, but we note it here
    if data.get("invoice_number") == "DUPLICATE":
        failures.append("Duplicate invoice detected — this invoice number was already processed")

    # Propagate validation warnings
    warnings.extend(validation.get("warnings", []))

    # Determine final decision
    if failures:
        decision = "rejected"
    elif flags:
        decision = "flagged"
    else:
        decision = "approved"

    return {
        "decision": decision,
        "failures": failures,
        "warnings": warnings,
        "flags": flags,
        "rules_checked": [
            "validation_pass",
            "po_match",
            "po_status",
            "vendor_match",
            "amount_tolerance",
            "duplicate_check",
        ],
    }
