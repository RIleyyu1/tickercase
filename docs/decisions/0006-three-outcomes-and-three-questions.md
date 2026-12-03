# ADR 0006: The answer says what the number means as three outcomes, and three questions hold the reasons

- Status: accepted 2026-11-21 by the developer (prompt log); built in v0.23.0.
- Kind: divergence between the built system and the model (Lab Manual 13.6.1, Part 4). Model: Innoslate project 650.

## What the model says

No function of A4 or A6 in the model says what the probability means for a reader who buys today, and A2.1 reads revenue, net income and the share count only.

## What was built

Under the main number one bar is divided by three outcomes that add up to 100 %: the claim comes true; it does not and the price ends at or above today's; it does not and the price ends below today's (`outcomes.py`). Three questions each hold a row of cards. For the second question four more series are read from the annual reports: operating cash flow, capital spending, research and development, share-based pay.

## Why

The goal of the product grew from a probability to knowing what the claim rests on (need N13).

## Consequences

The outcomes are a model output under the assumptions of the methods, without dividends or taxes. A case stored before v0.23.0 shows no bar.

## Model entities that became stale

- The decomposition of A4: no function for the outcomes (added to A4.5 in the as built update)
- A2.1 Request Filings and Reported Facts and IO.37 Filing Records: the list of reported facts
- New in the as built model: SR.1.4.8 (three outcomes)

## Traceability

Modules `outcomes.py`, `plain.py`, `providers/sec_facts.py`. Tests `tests/test_simple.py`, `tests/test_probability.py`.
