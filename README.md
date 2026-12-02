# Order Intake Eval

## What this is

Distru's AI Order Agent lets buyers submit orders "from any source in any format", and the team is building
"the eval suites that make our agents reliable in production". This is a small eval for that kind of agent:
30 wholesale cannabis order messages (texts, emails, spreadsheet rows, photo text, chat) against a mock
22-SKU catalog, each labelled with the order it should become, or with why the agent should ask the buyer
instead of guessing. It scores two versions of the same agent on Claude Haiku 5.5: one that sees the whole
catalog and writes the order itself, and one where code shortlists the catalog and then checks price,
stock and SKU before anything is written. All data is synthetic; nothing here uses Distru's data or systems.

```mermaid
flowchart LR
    subgraph IN["30 synthetic orders, labelled"]
        M["Buyer messages<br/>7 SMS, 7 email, 6 chat,<br/>5 sheet, 5 photo text"]
        L["Expected outcome<br/>15 should become orders<br/>15 should ask the buyer"]
    end

    subgraph A["Baseline"]
        A1["Model sees all 22 SKUs<br/>and writes the order,<br/>prices included"]
    end

    subgraph B["Grounded"]
        B1["Code shortlists ~5 SKUs<br/>per order line"] --> B2["Model picks from<br/>the shortlist"] --> B3["Code checks: SKU exists,<br/>stock covers it,<br/>price from catalog"]
    end

    M --> A1
    M --> B1
    A1 --> S["Scorer<br/>exact lines and price,<br/>asked when it should,<br/>right reason"]
    B3 --> S
    L --> S

    S --> F1["Both: 0 wrong orders written,<br/>30 of 30 actions right"]
    S --> F2["Grounded: same accuracy<br/>with half the prompt<br/>(5.5 SKUs shown, not 22)"]
    S --> F3["Grounded miss: shortlist empty for<br/>'rosin', so the model could not tell<br/>'not sold' from 'not shown'"]
    S --> F4["Label fixed: 'CBD tincture'<br/>should be an ask, not the<br/>THC 1:1 tincture"]
```

## What it found

| | Baseline | Grounded |
|---|---|---|
| Wrong orders written (should have asked, or a wrong SKU, quantity or price) | 0 | 0 |
| Right action (order or ask) | 30/30 | 30/30 |
| Orders exactly right, lines and price | 15/15 | 15/15 |
| Asked when it should, with a matching reason | 15/15 | 14/15 |
| SKUs shown to the model per order | 22.0 | 5.5 |
| Prompt size per order (characters) | 3,149 | 1,601 |
| Cost per order | $0.00053 | $0.00059 |
| Latency per order | 8.2 s | 7.6 s |

1. **With explicit ask rules, a small model did not guess.** Every ambiguous brand, missing quantity, unknown
   product and stock shortfall became a question to the buyer, in both versions. 30 orders is a small set,
   so this says the rules work on these cases, not that the agent never guesses.
2. **The grounded version matched that with a quarter of the catalog in the prompt.** On 22 SKUs the whole
   catalog fits, so the shortlist buys prompt size, not accuracy. Its value is at real catalog size, where
   the whole catalog no longer fits, and in moving price, stock and SKU checks out of the model and into code.
   Cost per order was not lower: the shorter prompt was offset by longer answers.
3. **Retrieval can hide the evidence that a product is not sold.** For "do you have any rosin?" the shortlist
   came back empty, and the grounded model asked which rosin the buyer meant (ambiguous) instead of saying
   rosin is not carried. The fix is to pass "no catalog match" to the model as a fact, not an empty list.
4. **The eval caught a labelling mistake of mine.** "CBD tincture" was labelled as an order for the 1:1
   CBD:THC tincture. Both agents asked instead, which is right for a compliance-bound product. The label
   was changed and the change is recorded in `HOW-IT-WAS-BUILT.md`.

Full per-order results: [`results/scorecard.md`](results/scorecard.md).

## How to run it

```
pip install -r requirements.txt
python -m pytest -q          # 9 tests on labels, retrieval, code checks and scoring
python run.py --replay       # rescore the saved model replies in results/raw (no model calls)
python run.py                # call the model again: 60 calls via the Claude Code CLI
```

Model calls use the Claude Code CLI in print mode (`claude -p`), with no tools and no local settings.
`ORDER_EVAL_MODEL` picks the model (default `haiku`).

## What is assumed or changed from the plan

- **Synthetic data.** Catalog, brands, prices, stock and orders are invented. The confusions in them
  (one strain from two brands, one cart in two sizes, one flavour in two packs, zero-stock items) are the
  kinds a wholesale catalog has, not Distru's actual catalog.
- **pgvector swapped for in-memory retrieval.** The plan named pgvector for the shortlist. With 22 SKUs a
  database adds setup and no information, so `retrieval.py` uses token overlap after normalising shorthand
  ("eighths", "joints", "gg"). In production the same step would be a vector search.
- **Photos are OCR text.** The photo orders are text with OCR-style errors ("prer0ll", "choc0late"), not images.
- **Ask reasons** are scored by their code (`out_of_stock`, `ambiguous_product`, `unknown_product`,
  `unclear_quantity`); the model's explanation after the code is kept in `results/per_order.json`.

## Layout

```
data/        catalog.json (22 SKUs), orders.json (30 labelled orders)
src/         orderintake/: agent (two variants), retrieval, guards (code checks), scorer, CLI model call
tests/       test_eval.py
results/     raw model replies, scorecard.json, per_order.json, scorecard.md (all written by run.py)
run.py       data -> agent -> scores -> results
```

`HOW-IT-WAS-BUILT.md` lists every step and where each number comes from.
