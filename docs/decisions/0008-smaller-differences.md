# ADR 0008: Smaller differences between the model and the build, found by the consolidated traceability

- Status: recorded 2026-12-02 while the traceability table was merged.
- Kind: divergence between the built system and the model (Lab Manual 13.6.1, Part 4). Model: Innoslate project 650.

## What the model says

Merging the traceability records of Chapters 3 to 12 into one table showed places where the component table of Chapter 8 (report Table 57) names another file than the one that does the work, and where a statement is met in another place than it says.

## What was built

The model is corrected to the build in each case below; no code is moved.

## Why

Each difference came from a refactor made after the model entity was written (v0.14.0 moved A2 into `acquisition.py`) or from a statement written at one level and met at another.

## Consequences

None for the reader of the product.

## Model entities that became stale

- C.2.5 Source Guard: realized by `acquisition.py::SourceGuard` since v0.14.0, where the model says the step guard of `service.py`
- C.3.1 Share Projector (SS.3.1): the projection is in `validation.py::_target_shares`, where the model says `calculations.py`
- SS.6.1 and SR.1.6.5: the disclaimer is on the case record and in the page footer (`CaseResult.disclaimer`, `cockpit.footer`); the Report Composer does not write it
- NFR.8: the setting "write the narrative after each RUN" (off by default) makes a paid call after every run once the reader has switched it on; the description now says so
- SR.1.6.3: each method strip is labelled with what it measures; the main number carries the label "weighted index" and no output type of its own
- Sub-function numbers: Chapter 4 (report Table 26) numbers A3.1, A3.2, A4.3 and A4.4 in another order than Chapters 7 to 9; the model follows Chapters 7 to 9
- CR.2.3.2 is allocated to C.2.3, and the earnings date is read by `providers/calendar.py` of C.2.2
- CR.2.4.4: the model held a name and no statement; the statement is added
- Tooling without a model entity: `timing.py`, `scripts/measure_runs.py`, `scripts/timing_report.py`, `scripts/trade_study.py`, `scripts/backtest_methods.py`, `scripts/narrative_usage.py`, `scripts/live_smoke.py`, `scripts/demo_run.py`, `scripts/verify_narrative_check.py`; added as the enabling asset E.1 Measurement and Verification Tooling

## Traceability

`docs/traceability.md`, section on modules.
