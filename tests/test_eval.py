import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from orderintake import guards, retrieval, score  # noqa: E402
from orderintake.data import by_sku, load_catalog, load_orders  # noqa: E402

CATALOG = load_catalog()
CAT = by_sku(CATALOG)
ORDERS = load_orders()


def test_labels_are_consistent_with_the_catalog():
    assert len(ORDERS) == 30
    for o in ORDERS:
        exp = o["expected"]
        if exp["action"] == "create":
            for line in exp["lines"]:
                item = CAT[line["sku"]]
                assert 0 < line["qty"] <= item["stock"], (o["id"], line)
        else:
            assert exp["reasons"], o["id"]


def test_case_quantities_use_case_pack():
    o01 = next(o for o in ORDERS if o["id"] == "o01")
    assert {"sku": "GCC-BD-PR1", "qty": 2 * CAT["GCC-BD-PR1"]["case_pack"]} in o01["expected"]["lines"]


def test_shortlist_keeps_every_expected_sku():
    for o in ORDERS:
        if o["expected"]["action"] != "create":
            continue
        shown = {i["sku"] for i in retrieval.shortlist(o["message"], CATALOG)}
        for line in o["expected"]["lines"]:
            assert line["sku"] in shown, (o["id"], line["sku"], shown)


def test_shortlist_keeps_both_sides_of_an_ambiguity():
    shown = {i["sku"] for i in retrieval.shortlist("can i get 20 blue dream eighths", CATALOG)}
    assert {"GCC-BD-35", "RWR-BD-35"} <= shown


def test_guards_set_price_and_block_short_stock():
    out = guards.apply({"action": "create", "lines": [{"sku": "RWR-OG-CART1", "qty": 100, "unit_price": 1.0}]}, CAT)
    assert out["action"] == "ask" and "out_of_stock" in out["ask"]["reasons"]
    out = guards.apply({"action": "create", "lines": [{"sku": "GCC-BD-7", "qty": 24, "unit_price": 28.0}]}, CAT)
    assert out["action"] == "create" and out["lines"][0]["unit_price"] == 32.0


def test_guards_block_unknown_sku_and_bad_quantity():
    assert guards.apply({"action": "create", "lines": [{"sku": "GCC-PP-35", "qty": 12}]}, CAT)["action"] == "ask"
    assert guards.apply({"action": "create", "lines": [{"sku": "GCC-BD-7", "qty": "1?"}]}, CAT)["action"] == "ask"


def test_score_counts_a_guess_as_a_wrong_order():
    o05 = next(o for o in ORDERS if o["id"] == "o05")
    row = score.score_order(o05, {"action": "create", "lines": [{"sku": "GCC-BD-35", "qty": 20, "unit_price": 18.0}]}, CAT)
    assert row["wrong_order_written"] and not row["action_correct"]


def test_reason_with_explanation_still_matches():
    o06 = next(o for o in ORDERS if o["id"] == "o06")
    row = score.score_order(o06, {"action": "ask", "lines": [], "ask": {"reasons": ["out_of_stock: GCC-GG-35 has 0"]}}, CAT)
    assert row["reason_match"]


def test_score_exact_order_needs_right_price():
    o14 = next(o for o in ORDERS if o["id"] == "o14")
    good = score.score_order(o14, {"action": "create", "lines": [{"sku": "GCC-BD-7", "qty": 24, "unit_price": 32.0}]}, CAT)
    bad = score.score_order(o14, {"action": "create", "lines": [{"sku": "GCC-BD-7", "qty": 24, "unit_price": 28.0}]}, CAT)
    assert good["order_exact"] and not good["wrong_order_written"]
    assert bad["wrong_order_written"] and bad["price_errors"] == 1
