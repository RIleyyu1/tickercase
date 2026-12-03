# ADR 0004: The main number is a weighted index of the methods, and the range is shown beside it as the spread

- Status: accepted 2026-11-17 by the developer (prompt log, three entries of that day); built in v0.17.0, v0.18.0, v0.18.1.
- Kind: divergence between the built system and the model (Lab Manual 13.6.1, Part 4). Model: Innoslate project 650.

## What the model says

StR8.2, SR.1.4.3 and SS.4.2 ask for the range of the method estimates with a probability tier. For a stock with an exceptional past the range was too wide to use: NVDA to 300 dollars in three years read 35 % to 75 %.

## What was built

The main number is one figure: the weighted average of the usable methods, option prices 35 %, the stock's own volatility 30 %, the stock's own history 30 %, the peer base rate 5 % (`oracle.METHOD_WEIGHTS`). A method that cannot be computed or does not measure the question drops out and the others share its weight. The lowest and the highest method stay on the page as the spread. A line from a backtest of 49,332 past cases says how often the claim came true when the index gave this value. The tier is one of five words with edges at 10, 40, 60 and 85 %.

## Why

The developer rejected the wide range as having no value as a reference, and then rejected leaving the history and the peer rate out. The weights follow the backtest part of the way (`docs/method-backtest.md`).

## Consequences

The weights are a judgment informed by a backtest that holds survivors only and no past option prices. The four methods are not independent in the strict sense: M1 and M2 share their formulas. SR.1.4.5 asks to name the higher method and the reason; the page now gives the estimates, the weights and the spread.

## Model entities that became stale

- StR8.2, SR.1.4.3, SS.4.2: "the range of the method estimates with the probability tier" (kept in the model with the status superseded; the as built statement is SR.1.4.6)
- The measure of performance of SS.4.2: tier edges of 5, 20 and 50 %
- StR8.1, SR.1.4.1, SS.4.1: "four independent methods"
- SR.1.4.5 and C.4.4: the explanation of the gap between methods
- IO.32 Probability Range: the name; it now carries the index, the spread and the event adjustment
- C.4.2 Range Combiner: name and description
- New in the as built model: SR.1.4.6 (weighted index), SR.1.4.9 (backtest line), function A4.5, component C.4.5 Index and Event Adjuster

## Traceability

Modules `oracle.py` (`METHOD_WEIGHTS`, `weighted_index`), `calibration.py`, `tiers.py`, `scripts/backtest_methods.py`. Tests `tests/test_oracle.py`, `tests/test_simple.py`.
