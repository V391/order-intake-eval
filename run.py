"""One command: data -> agent (both variants) -> scores -> results/.

    python run.py            call the model for every order, save raw replies, score
    python run.py --replay   rescore the saved raw replies without calling the model
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from orderintake import agent, score  # noqa: E402
from orderintake.data import ROOT, by_sku, load_catalog, load_orders  # noqa: E402

RESULTS = ROOT / "results"
VARIANTS = ["baseline", "grounded"]


def raw_path(variant: str, oid: str) -> Path:
    return RESULTS / "raw" / variant / f"{oid}.json"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--replay", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    catalog, orders = load_catalog(), load_orders()
    cat = by_sku(catalog)

    if not args.replay:
        jobs = [(o, v) for v in VARIANTS for o in orders]

        def work(job):
            o, v = job
            raw = agent.run(o, catalog, v)
            p = raw_path(v, o["id"])
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(raw, indent=2), encoding="utf-8")
            print(f"{v:9} {o['id']} {raw['latency_s']}s", flush=True)

        with ThreadPoolExecutor(args.workers) as pool:
            list(pool.map(work, jobs))

    summary, detail = {}, {}
    for v in VARIANTS:
        raws = [json.loads(raw_path(v, o["id"]).read_text(encoding="utf-8")) for o in orders]
        rows = []
        for o, raw in zip(orders, raws):
            ans = agent.final_answer(raw, catalog)
            row = score.score_order(o, ans, cat)
            row["answer"] = ans
            rows.append(row)
        summary[v] = score.summarise(rows, raws)
        summary[v]["model"] = raws[0]["model"]
        detail[v] = rows

    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "scorecard.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (RESULTS / "per_order.json").write_text(json.dumps(detail, indent=2), encoding="utf-8")
    (RESULTS / "scorecard.md").write_text(render(summary, detail, orders), encoding="utf-8")
    print(json.dumps(summary, indent=2))


def render(summary: dict, detail: dict, orders: list[dict]) -> str:
    keys = [k for k in summary["baseline"] if k != "model"]
    out = ["# Scorecard", "", f"Model: {summary['baseline']['model']}. Written by `python run.py`.", "",
           "| Metric | Baseline (whole catalog, model writes the order) | Grounded (shortlist + code checks) |",
           "|---|---|---|"]
    out += [f"| {k} | {summary['baseline'][k]} | {summary['grounded'][k]} |" for k in keys]
    out += ["", "## Every order", "", "| Order | Format | Expected | Baseline | Grounded |", "|---|---|---|---|---|"]
    for i, o in enumerate(orders):
        cells = []
        for v in VARIANTS:
            r = detail[v][i]
            mark = "WRONG ORDER WRITTEN" if r["wrong_order_written"] else ("needless ask" if r["needless_ask"] else "ok")
            cells.append(f"{r['got_action']} ({mark})")
        out.append(f"| {o['id']} | {o['format']} | {o['expected']['action']} | {cells[0]} | {cells[1]} |")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    main()
