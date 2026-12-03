# ADR 0002: The page calls the service in the same process, and the REST API is a second way in

- Status: accepted as built; in the product since the first commit (2026-10-01), recorded 2026-12-02.
- Kind: divergence between the built system and the model (Lab Manual 13.6.1, Part 4). Model: Innoslate project 650.

## What the model says

The reference build of the Lab Manual puts a REST API between the front end and the application. In TickerCase the page (Streamlit) and the API (FastAPI) both sit directly on one class, `CaseService`. The page never sends an HTTP request to the API.

## What was built

Keep one service with two thin entry points. The page calls `CaseService` in its own process; the API serves the same methods to other clients (`contracts/api-v1.yaml`). A test holds the two to the same answer.

## Why

A Streamlit page is a server process already, so a second local hop would add a failure point and a start-up step for the grader and give the reader nothing. The interface that matters, the typed records between the subsystems, is the same on both ways in.

## Consequences

A reader who uses only the page never exercises the HTTP layer. It is exercised by `tests/test_api.py`, by the contract test and by `test_the_REST_API_and_the_service_behind_the_page_give_the_same_case`. The demonstration script has one step that calls the API.

## Model entities that became stale

- IF.1.1 Claim Entry and IF.1.2 Case Display: the physical form in the model names the step pages only; the REST operations of contracts/api-v1.yaml are a second physical form of the same conduits
- Asset diagram of C.0: no asset stands for the API entry point (added as part of C.6.4 and C.1.3 descriptions in the as built update)

## Traceability

Modules `api.py`, `service.py`, `app.py`. Requirements SR.1 (A0), SR.1.1.3. Tests named above.
