"""Load the mock catalog and the labelled order set."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def load_catalog() -> list[dict]:
    return json.loads((DATA / "catalog.json").read_text(encoding="utf-8"))["items"]


def load_orders() -> list[dict]:
    return json.loads((DATA / "orders.json").read_text(encoding="utf-8"))["orders"]


def by_sku(catalog: list[dict]) -> dict[str, dict]:
    return {item["sku"]: item for item in catalog}


def catalog_lines(items: list[dict]) -> str:
    """The catalog as the model sees it: one line per SKU."""
    return "\n".join(
        f"{i['sku']} | {i['brand']} | {i['name']} | {i['size']} | ${i['price']:.2f} | "
        f"stock {i['stock']} | case of {i['case_pack']}"
        for i in items
    )
