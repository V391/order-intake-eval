"""Code decides: checks applied to the model's answer before an order can be written.

The model proposes lines. Code sets the price from the catalog and turns the answer into an ask
when a SKU does not exist, a quantity is not a positive whole number, or stock is short.
"""
from __future__ import annotations


def apply(answer: dict, catalog_by_sku: dict[str, dict]) -> dict:
    lines = answer.get("lines") or []
    reasons = list((answer.get("ask") or {}).get("reasons") or [])
    checked = []
    for line in lines:
        sku, qty = line.get("sku"), line.get("qty")
        item = catalog_by_sku.get(sku)
        if item is None:
            reasons.append("unknown_product")
            continue
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            reasons.append("unclear_quantity")
            continue
        if qty > item["stock"]:
            reasons.append("out_of_stock")
        checked.append({"sku": sku, "qty": qty, "unit_price": item["price"]})
    action = answer.get("action")
    if reasons or action == "ask" or not checked:
        action = "ask"
        if not reasons:
            reasons = ["unclear_quantity"]
    return {
        "action": action,
        "lines": checked,
        "ask": {"reasons": sorted(set(reasons)), "question": (answer.get("ask") or {}).get("question", "")},
        "guarded": True,
    }
