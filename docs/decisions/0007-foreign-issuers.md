# ADR 0007: Companies that file the annual report 20-F or 40-F get an answer, and figures in another currency are not converted

- Status: accepted 2026-11-28 by the developer (prompt log: fix the class of NBIS; no currency conversion); built in v0.27.0.
- Kind: divergence between the built system and the model (Lab Manual 13.6.1, Part 4). Model: Innoslate project 650.

## What the model says

C.2.1 read the forms 10-K and 10-Q in the us-gaap taxonomy and took the share count from the cover page. A claim about NBIS, ARM, TSM or BABA gave no answer.

## What was built

The yearly figures of 20-F and 40-F are read, in us-gaap or ifrs-full. When the cover page gives no share count the balance sheet count is used, and refused when older than 550 days. Depositary shares are restated with the listed share count of the market source. A company that reports in another currency than the US dollar stays without an answer, and the page says which input is missing.

## Why

The developer met the gap while preparing the final demonstration and asked for the class to be fixed. Conversion was declined: an exchange rate would be one more outside source and one more assumption inside every figure.

## Consequences

ASML, SPOT and SHOP still get no answer. The limit of 550 days is a judgment.

## Model entities that became stale

- C.2.1 SEC EDGAR Client and SS.2.1: descriptions that name the 10-K and 10-Q only
- IO.37 Filing Records: description
- CR.2.1.x: no component requirement covers the foreign forms (new SR.1.2.6 in the as built update)

## Traceability

Modules `providers/sec.py`, `providers/sec_facts.py`, `providers/options.py`, `acquisition.py::restate_in_listed_shares`. Tests `tests/test_foreign_issuers.py` (11).
