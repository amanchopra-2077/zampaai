from google import genai
from google.genai import types
import json
import os
import time
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = "gemini-3.5-flash-lite"


EXTRACTION_PROMPT = """
You are an invoice data extraction expert. Extract the following fields from the invoice text below.

Return ONLY a valid JSON object with these exact keys:
{{
  "invoice_number": "string or null",
  "invoice_date": "string (YYYY-MM-DD format) or null",
  "vendor_name": "string or null",
  "vendor_address": "string or null",
  "bill_to": "string or null",
  "po_number": "string or null",
  "line_items": [
    {{"description": "string", "quantity": number, "unit_price": number, "amount": number}}
  ],
  "subtotal": number or null,
  "tax_amount": number or null,
  "tax_rate": number or null,
  "total_amount": number or null,
  "currency": "string (e.g. USD) or null",
  "payment_terms": "string or null",
  "due_date": "string (YYYY-MM-DD) or null",
  "notes": "string or null"
}}

Rules:
- Extract numbers as numeric values, not strings
- If a field is not present or cannot be determined, use null
- For line_items, extract as many as found; use empty array [] if none
- PO number may appear as "PO#", "Purchase Order", "PO Number", "Ref:", etc.
- Do not add any explanation, only return the JSON

Invoice text:
{invoice_text}
"""

DECISION_PROMPT = """
You are an Accounts Payable analyst. Based on the following invoice processing results, write a clear,
concise decision summary (2-4 sentences) explaining the final decision and the key reasons.

Decision: {decision}
Extracted Invoice Data: {extracted_data}
Validation Results: {validation_results}
PO Matching Results: {matching_results}
Rules Engine Results: {rules_results}

Write a professional explanation that a non-technical AP manager would understand.
Focus on what drove the decision. Be specific about amounts, PO numbers, and vendor names.
"""


def _call_gemini(prompt: str, retries: int = 3) -> str:
    for attempt in range(retries):
        try:
            response = client.models.generate_content(model=MODEL, contents=prompt)
            return response.text.strip()
        except Exception as e:
            if attempt < retries - 1 and ("503" in str(e) or "UNAVAILABLE" in str(e)):
                time.sleep(2 ** attempt)
                continue
            raise


def extract_invoice_fields(invoice_text: str) -> dict:
    prompt = EXTRACTION_PROMPT.format(invoice_text=invoice_text)
    try:
        raw = _call_gemini(prompt)
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        return json.loads(raw.strip())
    except Exception as e:
        return {"error": str(e)}


def generate_decision_reason(decision: str, extracted_data: dict, validation_results: dict,
                              matching_results: dict, rules_results: dict) -> str:
    prompt = DECISION_PROMPT.format(
        decision=decision,
        extracted_data=json.dumps(extracted_data, indent=2),
        validation_results=json.dumps(validation_results, indent=2),
        matching_results=json.dumps(matching_results, indent=2),
        rules_results=json.dumps(rules_results, indent=2),
    )
    try:
        return _call_gemini(prompt)
    except Exception as e:
        return f"Decision: {decision}. Reason generation failed: {str(e)}"
