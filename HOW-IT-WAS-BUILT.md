# How it was built

Steps in the order they were done. A reader can rebuild the repository from this file alone.

## 1. Read what Distru says publicly

- The job posting (Senior AI Product Engineer, Lever, posted July 2026): the AI Order Agent "lets buyers submit orders from any source in any format", and the team is building "the eval suites that make our agents reliable in production".
- distru.com: "The AI Order Agent turns texts, photos, and napkin scribbles into real orders", and Distru's MCP lets Claude "read live data and take actions, like drafting a PO".
- Nothing internal was used. No Distru data, catalog, customers or code.

## 2. Make the mock catalog (`data/catalog.json`)

22 invented SKUs across four invented brands, chosen to create the confusions a real wholesale catalog has:
the same strain from two brands (Blue Dream 3.5g at $18 and $16), one strain in two sizes (OG Kush cart 0.5g and 1g),
one flavour in two packs (Watermelon gummies 10 and 20), and four items at zero stock. Each has a price, stock and case size.

## 3. Write and label the orders (`data/orders.json`)

30 messages written by hand in five formats: SMS (7), email (7), chat (6), spreadsheet rows (5), photo text with OCR errors (5).
15 should become an order; each carries the exact lines with quantities in units (cases converted with `case_pack`).
15 should make the agent ask the buyer instead of guessing, each with its reason:
ambiguous product (4), out of stock (4), unknown product (4), unclear quantity (3, one of which is also ambiguous).

**One label changed after the first run.** o26 ("CBD tincture, 10") was first labelled as an order for the
1:1 CBD:THC tincture. Both variants asked the buyer instead, because the catalog has no CBD-only tincture and
filling a CBD request with a THC product is wrong. The agents were right, so o26 is now an ask. The first run's
scorecard showed 15/16 orders and 1 needless ask for both variants because of that label.
`tests/test_eval.py` checks every label against the catalog (SKU exists, stock covers it, case maths).

## 4. Build the agent in two variants (`src/orderintake/`)

- `agent.py`: one prompt (`INSTRUCTIONS`) asking for a JSON order or an ask, with the reasons above.
- **baseline**: the model sees the whole catalog and writes the final order, prices included.
- **grounded**: `retrieval.py` splits the message into lines and shortlists the 4 closest SKUs per line (token overlap after normalising shorthand such as "eighths", "joints", "gg"). The model picks from that shortlist. Then `guards.py` checks the answer in code: SKU must exist, quantity must be a positive whole number, stock must cover it, and the price is always taken from the catalog.
- `llm.py`: each model call runs the Claude Code CLI in print mode with no tools, no local settings and a fresh temp folder, and records cost and latency.

## 5. Write the scorer (`src/orderintake/score.py`)

Per order: action right or wrong; for orders that should be created, exact match on every (SKU, quantity) pair and on price;
for orders that should be asks, whether it asked and whether a stated reason matches. The headline number is
`wrong_orders_written`: the agent created an order that is not exactly right.

## 6. Test

```
pip install -r requirements.txt
python -m pytest -q
```

9 tests: labels match the catalog, case maths, retrieval keeps every expected SKU for all 15 create orders,
retrieval keeps both sides of an ambiguity, guards set price and block short stock, unknown SKU and bad quantity,
scoring (a guess counts as a wrong order, an exact order needs the right price, a reason written as
"out_of_stock: explanation" still matches).

**Scorer fix after the first run.** The model writes reasons with an explanation after a colon
("out_of_stock: GCC-GG-35 has 0 in stock"); the first scorer compared whole strings and reported 7/14 reasons
matched. `score.reason_code` now keeps the code before the colon. `python run.py --replay` rescored the saved
replies; no model call was repeated.

## 7. Run

```
python run.py              # 60 model calls (30 orders x 2 variants), saves results/raw/, writes the scorecard
python run.py --replay     # rescore the saved replies without calling the model
```

Model: Claude Haiku 5.5 through the Claude Code CLI (`ORDER_EVAL_MODEL` changes it).

## Where every number comes from

Every number in the README comes from `results/scorecard.json` and `results/per_order.json`, written by `python run.py`.
Costs are the CLI's own `total_cost_usd` per call. Latency is wall-clock time per call, measured with 6 calls in parallel.
