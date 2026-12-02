import json
from typing import Optional

PURCHASE_ORDERS = {
    "PO-1001": {
        "po_number": "PO-1001",
        "vendor_name": "Acme Supplies Ltd",
        "vendor_id": "V001",
        "total_amount": 5000.00,
        "consumed_amount": 0.00,
        "currency": "USD",
        "status": "approved",
        "category": "Office Supplies",
    },
    "PO-1002": {
        "po_number": "PO-1002",
        "vendor_name": "TechParts Inc",
        "vendor_id": "V002",
        "total_amount": 12500.00,
        "consumed_amount": 4000.00,
        "currency": "USD",
        "status": "approved",
        "category": "Hardware",
    },
    "PO-1003": {
        "po_number": "PO-1003",
        "vendor_name": "Global Logistics Co",
        "vendor_id": "V003",
        "total_amount": 3200.00,
        "consumed_amount": 3200.00,  # fully consumed
        "currency": "USD",
        "status": "approved",
        "category": "Shipping",
    },
    "PO-1004": {
        "po_number": "PO-1004",
        "vendor_name": "CloudHost Services",
        "vendor_id": "V004",
        "total_amount": 8000.00,
        "consumed_amount": 0.00,
        "currency": "USD",
        "status": "approved",
        "category": "Software/SaaS",
    },
    "PO-1005": {
        "po_number": "PO-1005",
        "vendor_name": "Office Depot Pro",
        "vendor_id": "V005",
        "total_amount": 1500.00,
        "consumed_amount": 0.00,
        "currency": "USD",
        "status": "on_hold",  # blocked PO
        "category": "Office Supplies",
    },
}

APPROVED_VENDORS = {v["vendor_id"]: v["vendor_name"] for v in PURCHASE_ORDERS.values()}

TOLERANCE_PERCENT = 2.0  # 2% tolerance on invoice vs PO amount


def get_po(po_number: str) -> Optional[dict]:
    return PURCHASE_ORDERS.get(po_number)


def find_po_by_vendor(vendor_name: str) -> Optional[dict]:
    vendor_lower = vendor_name.lower().strip()
    for po in PURCHASE_ORDERS.values():
        if vendor_lower in po["vendor_name"].lower() or po["vendor_name"].lower() in vendor_lower:
            return po
    return None


def get_all_pos() -> list:
    return list(PURCHASE_ORDERS.values())
