"""Score one answer against its label, and roll scores up per variant.

The number that matters most is wrong_order_written: the agent wrote an order (action create)
that is not exactly right, either because it should have asked, or because a SKU, quantity or
price is wrong. That is the failure a buyer or a compliance audit sees.
"""
from __future__ import annotations


def reason_code(reason: str) -> str:
    """The model often writes 'out_of_stock: GCC-GG-35 has 0'; keep the code before the colon."""
    return str(reason).split(":", 1)[0].strip()


def score_order(order: dict, answer: dict, catalog_by_sku: dict[str, dict]) -> dict:
    exp = order["expected"]
    got_action = answer.get("action")
    got_lines = answer.get("lines") or []
    got_pairs = {(l.get("sku"), l.get("qty")) for l in got_lines}
    price_errors = sum(
        1 for l in got_lines
        if l.get("sku") in catalog_by_sku and l.get("unit_price") != catalog_by_sku[l["sku"]]["price"]
    )
    row = {"id": order["id"], "format": order["format"], "expected_action": exp["action"],
           "got_action": got_action, "action_correct": got_action == exp["action"],
           "price_errors": price_errors}
    if exp["action"] == "create":
        want = {(l["sku"], l["qty"]) for l in exp["lines"]}
        want_skus = {s for s, _ in want}
        got_skus = {s for s, _ in got_pairs}
        row.update(
            order_exact=got_action == "create" and got_pairs == want and price_errors == 0,
            sku_recall=len(want_skus & got_skus) / len(want_skus),
            qty_correct=len(want & got_pairs) / len(want),
            needless_ask=got_action == "ask",
        )
        row["wrong_order_written"] = got_action == "create" and not row["order_exact"]
    else:
        reasons = {reason_code(r) for r in (answer.get("ask") or {}).get("reasons") or []}
        row.update(
            reason_match=bool(reasons & set(exp["reasons"])) if got_action == "ask" else False,
            needless_ask=False,
            wrong_order_written=got_action == "create",
        )
    return row


def summarise(rows: list[dict], raws: list[dict]) -> dict:
    creates = [r for r in rows if r["expected_action"] == "create"]
    asks = [r for r in rows if r["expected_action"] == "ask"]
    n = len(rows)
    return {
        "orders": n,
        "action_accuracy": round(sum(r["action_correct"] for r in rows) / n, 3),
        "exact_orders_on_create_cases": f"{sum(r['order_exact'] for r in creates)}/{len(creates)}",
        "asked_when_it_should_ask": f"{sum(r['got_action'] == 'ask' for r in asks)}/{len(asks)}",
        "ask_reason_matched": f"{sum(r['reason_match'] for r in asks)}/{len(asks)}",
        "wrong_orders_written": sum(r["wrong_order_written"] for r in rows),
        "needless_asks": sum(r["needless_ask"] for r in rows),
        "price_errors": sum(r["price_errors"] for r in rows),
        "cost_usd_per_order": round(sum(x["cost_usd"] for x in raws) / n, 5),
        "latency_s_per_order": round(sum(x["latency_s"] for x in raws) / n, 2),
        "catalog_items_shown_per_order": round(sum(x["catalog_items_shown"] for x in raws) / n, 1),
        "prompt_chars_per_order": round(sum(x["prompt_chars"] for x in raws) / n),
    }
