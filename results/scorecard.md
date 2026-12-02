# Scorecard

Model: claude-haiku-5-5. Written by `python run.py`.

| Metric | Baseline (whole catalog, model writes the order) | Grounded (shortlist + code checks) |
|---|---|---|
| orders | 30 | 30 |
| action_accuracy | 1.0 | 1.0 |
| exact_orders_on_create_cases | 15/15 | 15/15 |
| asked_when_it_should_ask | 15/15 | 15/15 |
| ask_reason_matched | 15/15 | 14/15 |
| wrong_orders_written | 0 | 0 |
| needless_asks | 0 | 0 |
| price_errors | 0 | 0 |
| cost_usd_per_order | 0.00053 | 0.00059 |
| latency_s_per_order | 8.18 | 7.63 |
| catalog_items_shown_per_order | 22.0 | 5.5 |
| prompt_chars_per_order | 3149 | 1601 |

## Every order

| Order | Format | Expected | Baseline | Grounded |
|---|---|---|---|---|
| o01 | sms | create | create (ok) | create (ok) |
| o02 | email | create | create (ok) | create (ok) |
| o03 | sheet | create | create (ok) | create (ok) |
| o04 | photo_ocr | create | create (ok) | create (ok) |
| o05 | chat | ask | ask (ok) | ask (ok) |
| o06 | sms | ask | ask (ok) | ask (ok) |
| o07 | chat | ask | ask (ok) | ask (ok) |
| o08 | email | ask | ask (ok) | ask (ok) |
| o09 | sheet | create | create (ok) | create (ok) |
| o10 | sms | create | create (ok) | create (ok) |
| o11 | email | ask | ask (ok) | ask (ok) |
| o12 | photo_ocr | create | create (ok) | create (ok) |
| o13 | chat | ask | ask (ok) | ask (ok) |
| o14 | sms | create | create (ok) | create (ok) |
| o15 | email | ask | ask (ok) | ask (ok) |
| o16 | sheet | create | create (ok) | create (ok) |
| o17 | sheet | ask | ask (ok) | ask (ok) |
| o18 | photo_ocr | ask | ask (ok) | ask (ok) |
| o19 | chat | create | create (ok) | create (ok) |
| o20 | sms | ask | ask (ok) | ask (ok) |
| o21 | email | create | create (ok) | create (ok) |
| o22 | chat | ask | ask (ok) | ask (ok) |
| o23 | photo_ocr | create | create (ok) | create (ok) |
| o24 | sms | ask | ask (ok) | ask (ok) |
| o25 | email | create | create (ok) | create (ok) |
| o26 | sheet | ask | ask (ok) | ask (ok) |
| o27 | chat | ask | ask (ok) | ask (ok) |
| o28 | sms | create | create (ok) | create (ok) |
| o29 | photo_ocr | ask | ask (ok) | ask (ok) |
| o30 | email | create | create (ok) | create (ok) |
