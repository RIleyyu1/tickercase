# ADR 0003: One path in everyday words is the way in, and the console pages are the evidence behind it

- Status: accepted 2026-11-21 by the developer (prompt log, 2026-11-16 and 2026-11-21); built in v0.16.0, v0.19.0, v0.22.0, v0.23.0, v0.26.0.
- Kind: divergence between the built system and the model (Lab Manual 13.6.1, Part 4). Model: Innoslate project 650.

## What the model says

The physical architecture of Chapter 8 has the Input Console Pages (C.1.2) and the Console Report Pages (C.6.2): three input steps and seven report pages. Five reviewer agents and the developer found the threshold too high for a reader who does not follow stocks, and the goal was widened to every retail investor (need N13).

## What was built

The page opens on one sentence, one confirmation and one answer. The answer gives one of five words, the main number, three outcomes and three questions with cards. Every sentence is chosen by rules from the numbers of the case (`plain.py`); no model writes them. The console pages stay, one key away, as the full evidence.

## Why

The need of the novice reader was not in the model when the console was designed. The console answers N1 to N7 for a reader who knows the terms; it did not answer what the number means.

## Consequences

The default confirmation shows the claim said back in one line. The source words of each read value (SR.1.1.4, SS.1.2) and the share-count choice (SR.1.1.5, SS.1.3) are on console page 2 only. The answer page gives the count of failed sources; their names are on the data page.

## Model entities that became stale

- C.1.2 Input Console Pages and C.6.2 Console Report Pages: names and descriptions (the console is no longer the first page)
- SS.1.2 and SR.1.1.4 (source text beside the read value): met on the console page only
- SS.6.2: the provenance beside each fact is on the console pages; the cards of the one path give the source under details
- OA.4 Present Claim Review and OA.15 Present Investment Case: descriptions
- New in the as built model: need N13 in the needs document, requirement SR.1.6.6, function A6.5 Compose Plain Answer, components C.6.5 Plain Answer Composer and C.6.6 One Path Pages

## Traceability

Modules `plain.py`, `ui/simple.py`, `tiers.py`, `app.py` (`view_simple_*`). New requirement SR.1.6.6. Tests `tests/test_simple.py` (35).
