"""The order intake agent, in two variants.

baseline: the model sees the whole catalog and writes the final order, prices included.
grounded: code shortlists the catalog per order line, the model picks from that shortlist, then
          code checks the answer (guards.apply) and sets every price.
"""
from __future__ import annotations

import time

from . import guards, llm, retrieval
from .data import by_sku, catalog_lines

INSTRUCTIONS = """You turn a wholesale buyer's message into an order for a cannabis distributor.
The message may be an SMS, an email, spreadsheet rows, text read from a photo, or a chat.

Use only the catalog below. Quantities are in units; a case is the catalog's case size.
Write the order (action "create") only when every line maps to exactly one SKU with a clear
whole-number quantity that stock covers. Otherwise ask the buyer (action "ask") and do not guess:
- unknown_product: something asked for is not in the catalog
- ambiguous_product: it matches more than one SKU (brand, size or pack not stated)
- out_of_stock: stock does not cover the quantity
- unclear_quantity: the quantity is missing, illegible or refers to history you do not have

Answer with one JSON object and nothing else:
{"action": "create" | "ask",
 "lines": [{"sku": "...", "qty": 0, "unit_price": 0.0}],
 "ask": {"reasons": ["..."], "question": "one short question to the buyer"}}

Catalog (sku | brand | name | size | wholesale price | stock | case size):
"""


def run(order: dict, catalog: list[dict], variant: str) -> dict:
    if variant == "baseline":
        items = catalog
    elif variant == "grounded":
        items = retrieval.shortlist(order["message"], catalog)
    else:
        raise ValueError(variant)
    system = INSTRUCTIONS + catalog_lines(items)
    started = time.perf_counter()
    reply = llm.call_model(system, order["message"])
    latency = time.perf_counter() - started
    return {"id": order["id"], "variant": variant, "model": reply["model"], "cost_usd": reply["cost_usd"],
            "latency_s": round(latency, 2), "catalog_items_shown": len(items),
            "prompt_chars": len(system) + len(order["message"]), "text": reply["text"]}


def final_answer(raw: dict, catalog: list[dict]) -> dict:
    """Parse a saved raw reply; the grounded variant also passes through the code checks."""
    try:
        answer = llm.parse_json(raw["text"])
    except (ValueError, KeyError):
        answer = {"action": "ask", "lines": [], "ask": {"reasons": ["parse_error"]}}
    if raw["variant"] == "grounded":
        answer = guards.apply(answer, by_sku(catalog))
    return answer
