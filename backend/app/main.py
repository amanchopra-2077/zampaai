import uuid
import json
from datetime import datetime
from fastapi import FastAPI, UploadFile, File, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.database import get_db, init_db, InvoiceRun
from app.extractor import extract_text_from_pdf
from app.gemini_client import extract_invoice_fields, generate_decision_reason
from app.rules_engine import validate_extracted_data, match_to_po, run_rules_engine

app = FastAPI(title="Invoice Processor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/process-invoice")
async def process_invoice(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted")

    run_id = str(uuid.uuid4())
    file_bytes = await file.read()
    stages = []

    def add_stage(name: str, status: str, detail: str = "", data: dict = None):
        stages.append({
            "name": name,
            "status": status,
            "detail": detail,
            "data": data or {},
            "timestamp": datetime.utcnow().isoformat(),
        })

    # Check for duplicate invoice number (we'll check after extraction)
    # Create initial run record
    run = InvoiceRun(
        run_id=run_id,
        filename=file.filename,
        status="processing",
        stages=stages,
    )
    db.add(run)
    db.commit()

    try:
        # Stage 1a: Extract text from PDF
        add_stage("PDF Text Extraction", "running", "Extracting text from PDF...")
        raw_text, extract_method = extract_text_from_pdf(file_bytes)

        if raw_text.startswith("OCR_ERROR"):
            add_stage("PDF Text Extraction", "failed", raw_text)
            run.status = "rejected"
            run.decision = "rejected"
            run.decision_reason = "Could not extract text from PDF."
            run.stages = stages
            db.commit()
            return {"run_id": run_id, "status": "rejected", "stages": stages}

        add_stage("PDF Text Extraction", "completed",
                  f"Extracted via {extract_method} ({len(raw_text)} chars)")

        # Stage 1b: AI field extraction
        add_stage("AI Field Extraction", "running", "Sending to Gemini for structured extraction...")
        extracted = extract_invoice_fields(raw_text)

        if "error" in extracted and not extracted.get("invoice_number"):
            add_stage("AI Field Extraction", "failed", f"Extraction error: {extracted.get('error')}")
            run.status = "rejected"
            run.decision = "rejected"
            run.decision_reason = "AI extraction failed — could not parse invoice fields."
            run.stages = stages
            db.commit()
            return {"run_id": run_id, "status": "rejected", "stages": stages}

        add_stage("AI Field Extraction", "completed",
                  f"Extracted {len([k for k, v in extracted.items() if v is not None])} fields",
                  {"invoice_number": extracted.get("invoice_number"),
                   "vendor_name": extracted.get("vendor_name"),
                   "total_amount": extracted.get("total_amount"),
                   "po_number": extracted.get("po_number")})

        # Stage 2: Validate
        add_stage("Validation", "running", "Checking required fields and formats...")

        # Duplicate check
        invoice_number = extracted.get("invoice_number")
        if invoice_number:
            existing = db.query(InvoiceRun).filter(
                InvoiceRun.extracted_data.isnot(None),
                InvoiceRun.run_id != run_id,
            ).all()
            for prev_run in existing:
                if prev_run.extracted_data and prev_run.extracted_data.get("invoice_number") == invoice_number:
                    extracted["invoice_number"] = "DUPLICATE"
                    break

        validation = validate_extracted_data(extracted)
        status_label = "completed" if validation["passed"] else "warning"
        add_stage("Validation", status_label,
                  f"{len(validation['errors'])} errors, {len(validation['warnings'])} warnings",
                  {"errors": validation["errors"], "warnings": validation["warnings"]})

        # Stage 3: PO Matching
        add_stage("PO Matching", "running", "Looking up Purchase Order...")
        matching = match_to_po(extracted)
        if matching["matched"]:
            po = matching["po"]
            add_stage("PO Matching", "completed",
                      f"Matched to {po['po_number']} via {matching['match_method']}",
                      {"po_number": po["po_number"], "po_vendor": po["vendor_name"],
                       "po_total": po["total_amount"], "po_remaining": po["total_amount"] - po["consumed_amount"]})
        else:
            add_stage("PO Matching", "failed", matching["error"])

        # Stage 4: Rules engine
        add_stage("Rules Engine", "running", "Applying business rules...")
        rules = run_rules_engine(extracted, validation, matching)
        decision = rules["decision"]
        add_stage("Rules Engine", "completed",
                  f"Decision: {decision.upper()} — {len(rules['failures'])} failures, {len(rules['flags'])} flags",
                  {"failures": rules["failures"], "flags": rules["flags"], "warnings": rules["warnings"]})

        # Stage 5: Generate AI reasoning
        add_stage("Decision Reasoning", "running", "Generating explanation...")
        reason = generate_decision_reason(decision, extracted, validation, matching, rules)
        add_stage("Decision Reasoning", "completed", "Explanation ready")

        # Save final run
        run.status = decision
        run.decision = decision
        run.decision_reason = reason
        run.extracted_data = extracted
        run.validation_results = validation
        run.matching_results = {k: v for k, v in matching.items() if k != "po"} | (
            {"po": matching["po"]} if matching.get("po") else {}
        )
        run.rules_results = rules
        run.stages = stages
        run.completed_at = datetime.utcnow()
        db.commit()

        return {
            "run_id": run_id,
            "status": decision,
            "decision": decision,
            "decision_reason": reason,
            "extracted_data": extracted,
            "validation": validation,
            "matching": matching,
            "rules": rules,
            "stages": stages,
        }

    except Exception as e:
        add_stage("Error", "failed", str(e))
        run.status = "error"
        run.decision = "error"
        run.decision_reason = str(e)
        run.stages = stages
        db.commit()
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/runs")
def get_runs(db: Session = Depends(get_db)):
    runs = db.query(InvoiceRun).order_by(InvoiceRun.created_at.desc()).limit(50).all()
    return [
        {
            "run_id": r.run_id,
            "filename": r.filename,
            "status": r.status,
            "decision": r.decision,
            "decision_reason": r.decision_reason,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            "extracted_data": r.extracted_data,
        }
        for r in runs
    ]


@app.get("/runs/{run_id}")
def get_run(run_id: str, db: Session = Depends(get_db)):
    run = db.query(InvoiceRun).filter(InvoiceRun.run_id == run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return {
        "run_id": run.run_id,
        "filename": run.filename,
        "status": run.status,
        "decision": run.decision,
        "decision_reason": run.decision_reason,
        "extracted_data": run.extracted_data,
        "validation_results": run.validation_results,
        "matching_results": run.matching_results,
        "rules_results": run.rules_results,
        "stages": run.stages,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
    }


@app.get("/pos")
def get_purchase_orders():
    from app.po_data import get_all_pos
    return get_all_pos()
