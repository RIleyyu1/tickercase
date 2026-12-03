# ADR 0005: Events scored by the language model move the main number, within a fixed limit

- Status: accepted 2026-11-18 by the developer (prompt log); built in v0.20.0 and v0.21.0.
- Kind: divergence between the built system and the model (Lab Manual 13.6.1, Part 4). Model: Innoslate project 650.

## What the model says

In the model the catalyst proposals (IF.4.2) lie outside the use case UC.1, and SR.1.2.5 with SS.2.3 keeps the context signals out of the verdict; the rationale of SS.2.3 adds that they must not move the range. On 2026-11-12 the chief executive of NVDA left and the product said nothing.

## What was built

A change at the top is found by code on every run from 8-K item 5.02 and the headlines (`major_events.py`). When the reader presses UPDATE, the model picks the events from the news and the filings and gives each a direction and a strength of 0 to 3. Code checks every source, date and number, and converts the scores by one fixed rule into at most 5 percentage points (`event_tilt.py`). The index of the methods stays on the page beside the main number.

## Why

The methods read prices and cannot see what the price is waiting for. The model reads news better than rules do, and it is the least reliable part of the system, so it gives a score and never a probability, and the rule bounds what a wrong score can do.

## Consequences

Headlines are context records of C.2.3. Through the scores they now move the main number, which the rationale of SS.2.3 excluded. The verdict rules are untouched, so the statement of SR.1.2.5 still holds. The event part has no backtest. Risk R.1 describes the wrong score; its containment is tested in `tests/test_integration_interfaces.py`. The detector takes the day of the first headline and does not tell a departure from a return (defect ID.9).

## Model entities that became stale

- IF.4.2 Catalyst Proposals: the description "outside UC.1"; it is inside UC.1 on the reader's request
- SS.2.3: the rationale "must not move the verdict or the range"
- C.4.3 Event Scenario Engine: name and description (it now holds the catalyst register and the leadership detector)
- The action diagram of UC.1 and SC.2: no action for the event update
- New in the as built model: SR.1.4.7 (limit of the event adjustment), SR.1.2.7 (leadership change from item 5.02), component C.4.5

## Traceability

Modules `event_tilt.py`, `catalysts.py`, `major_events.py`, `providers/filing_text.py`, `providers/news.py`. Contract `contracts/model-v1.json`. Tests `tests/test_event_tilt.py`, `tests/test_major_events.py`, `tests/test_catalysts.py`, `tests/test_integration_interfaces.py`.
