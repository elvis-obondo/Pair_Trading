# Edge plan after HL-SIZE1 / HL-MIDPICKS1 (2026-11-23)

User (in the builder's chat): "the economics just aren't working for me ... how could we use [the market data and the
dislocation data] to expand the edge or discover new ones". The builder proposed a list and the user said "yes go with
that list". The planner orders it below. One item at a time: each starts only after the previous result is reported to
the user. A result is a report, not a redirect. Any AWS, S3 or spend needs the user's own yes in the builder's chat.

Test-month discipline (as HL-TARGET2): every design choice is written down before its result is seen. A filter or model
that looks good on test months is not trusted until the vault is scored once at the end of the plan.

| # | Item | Data / cost | Brief |
|---|---|---|---|
| 1 | HL-FUND1: funding at entry as a filter on the step C top 1% | existing, local | docs/prompts/HL_FUND1_FUNDING_FILTER.md |
| 2 | HL-MAKER1 revised: limit-order fills on the step C top 1% | 1-min bars + G8, local | revise docs/prompts/HL_MAKER1_LIMIT_ORDERS.md |
| 3 | Better model. Planner's order: (a) a two-part score from SAVED predictions (P(revert) x the prize known at entry, minus an expected timeout loss and cost), no refit, local; (b) then trees or the propagator model, user's call, AWS | (a) local; (b) AWS spend | after 2 |
| 4 | Timeouts / path study (why ~69% of events time out) | minute prices, local or AWS | after 3, own go |
| 5 | Sizing by dislocation size | existing | after 4 |
| - | New edges: funding carry, market-wide regime features, dislocation as a volatility signal | - | the user's call after 1-5 |

Direction prediction stays out (OKX-era lesson). Vault scoring happens once, at the end, on the user's yes.
