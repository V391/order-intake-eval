"""Catalog retrieval: split the message into order lines and shortlist the closest SKUs for each.

Plain token overlap after normalising wholesale shorthand (eighths, joints, carts, brand
initials). In production this would be pgvector search over the full catalog; here the catalog
is small and in memory, so the scoring is done in Python with no database.
"""
from __future__ import annotations

import re

SYNONYMS = {
    "eighth": "3.5g", "eighths": "3.5g", "8ths": "3.5g", "8th": "3.5g", "3.5": "3.5g",
    "prerolls": "pre-roll", "preroll": "pre-roll", "prer0ll": "pre-roll", "pr": "pre-roll",
    "joints": "pre-roll", "joint": "pre-roll", "pre-rolls": "pre-roll",
    "carts": "cart", "cartridge": "cart", "half": "0.5g",
    "choc": "chocolate", "choc0late": "chocolate", "distilate": "distillate",
    "tinc": "tincture", "5pk": "5-pack", "10pk": "10-pack", "20pk": "20-pack",
    "bd": "blue dream", "blu": "blue", "gg": "gorilla glue", "wc": "wedding cake",
    "sd": "sour diesel", "d": "diesel", "og": "og kush",
    "gcc": "golden coast", "redwood": "redwood remedies", "night": "night owl",
    "lemonade": "lemonade can", "cans": "can",
}
STOP = {"of", "the", "x", "and", "a", "pls", "please", "need", "cases", "case", "cs", "units",
        "unit", "for", "to", "i", "can", "u", "do", "get", "want", "some", "me", "send", "yo"}


def tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9.:#-]+", text.lower())
    out: list[str] = []
    for w in words:
        w = w.strip(".-")
        if not w or w in STOP or re.fullmatch(r"\d+", w):
            continue
        out.extend(SYNONYMS.get(w, w).split())
    return set(out)


def item_tokens(item: dict) -> set[str]:
    return tokens(f"{item['sku']} {item['brand']} {item['name']} {item['size']} {item['category']}")


def segments(message: str) -> list[str]:
    parts = re.split(r"\n|,(?![^()]*\))|;| and ", message)
    return [p for p in (s.strip() for s in parts) if p]


def shortlist(message: str, catalog: list[dict], per_line: int = 4) -> list[dict]:
    """Top SKUs for each line of the message, merged, in catalog order."""
    chosen: set[str] = set()
    for seg in segments(message):
        seg_tok = tokens(seg)
        if not seg_tok:
            continue
        scored = []
        for item in catalog:
            overlap = len(seg_tok & item_tokens(item))
            if item["sku"].lower() in seg.lower():
                overlap += 10
            if overlap:
                scored.append((overlap, item["sku"]))
        scored.sort(key=lambda s: -s[0])
        chosen.update(sku for _, sku in scored[:per_line])
    return [i for i in catalog if i["sku"] in chosen]
