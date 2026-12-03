# Integration record

Lab Manual Chapter 13. How the parts of TickerCase were put together and checked against each other on 2026-12-02:
the strategy, the sequence, what was confirmed at every interface, and every defect found. IDs are those of the
Innoslate model (project 650). The sequence is also an action diagram of the model (IS.0 Integrate TickerCase).

## 1. Where implementation happened

| Chapter | Build increment asked for | What the repository holds | Record |
|---|---|---|---|
| 1 | Repository and system context | Repository, README with the operational concept, outside systems named | Thin: made before 2026-10-06, no prompts retained |
| 2 | Walking skeleton | v0.1.0 (2026-10-01): claim, calculation, SEC filings, page, API, tests. The team repository also holds an earlier skeleton by other members | Thin, as above |
| 3 | Specification and acceptance criteria, data contract, model response contract, failing tests | Acceptance tests since v0.1.0; evidence checks and verdict v0.2.0. No file named SPEC.md: the README sections "Inputs", "Formulas" and "Evidence checks" served as the specification. The contract of the model's answer existed only as a schema in the code until 2026-12-02 (defect ID.6) | Thin, as above |
| 4 | One module for each top-level function | `extract.py` and `validation.py` (A1), `acquisition.py` (A2, since v0.14.0), `calculations.py` (A3), `oracle.py` (A4), `analysis.py` (A5), `report.py`, `narrative.py`, `storage.py` (A6) | Commits; prompt log from 2026-10-18 |
| 5 | Test suite driven by requirements, CI | Tests named by requirement ID and the CI workflow arrived with v0.14.0 on 2026-11-10, three weeks after the chapter | Prompt log |
| 6 | Endpoints traced to use cases | `docs/route-table.md` (v0.14.0) | Prompt log |
| 7 | Internal interface contract | `contracts/api-v1.yaml` (v0.14.0), for A2 and the case operations | Prompt log |
| 8 | Data and model adapters | `providers/` (one adapter for each source), `narrative.py`, `catalysts.py` | Commits |
| 9 | One component from its specification, deviation log | C.2 with 17 component requirements; `docs/traceability-a2.md` lists the two rows without an offline test | Prompt log |
| 10 | Timing at every participant boundary | `timing.py`, `scripts/measure_runs.py`, `docs/measured-behavior.md` (v0.15.0) | Prompt log |
| 11 | The selected alternative | Parallel acquisition, ADR 0001 (v0.24.0) | Prompt log |
| 12 | Guardrail for the top risk | `LastGoodHttpClient`, 22 tests of the failure path (v0.25.0) | Prompt log |

The consolidated traceability is `docs/traceability.md`, the provenance record `docs/prompt-log.md`, the supplied
elements `docs/supplied-elements.md`, the decision records `docs/decisions/`.

## 2. Strategy

**Thread integration on a baseline that already runs, ordered by the team's own interface risk.**

The product was never assembled from finished parts in one step. Since v0.1.0 every version ran the primary use case
end to end, first on sample data, and each later version added one source or one function to a running thread. Big
bang integration was therefore never an option to weigh. What this chapter adds is a deliberate pass: the threads are
assembled again on a new checkout, in a chosen order, and each interface is confirmed as it is exercised.

Thread integration was chosen over adding one component at a time for a reason of this product: 13 of its 18
first-level conduits are typed Python records inside one process (IF.5 to IF.17), written and read by code that the
same test run covers. They carry little risk and adding them one by one would buy nothing. The risk sits at the five
outside conduits, and each of them belongs to one thread of the use case.

**The interface considered highest in risk: IF.4.2 Catalyst Proposals, between C.4.3 and the hosted language model.**
The risk register ranks the market source first for operation (R.2, 14.0), and that risk was contained in Chapter 12
with a tested fallback. For integration the question is which two sides are most likely to disagree about meaning,
and that is IF.4.2:

- its content is the reading of news by a model, and the answer can be well formed and wrong (R.1, 12.0, the second
  highest);
- it is the only path by which the model's output changes the main number;
- it had no written contract: `contracts/api-v1.yaml` stops at A2;
- R.1 and P.3 had no test of the failure path (open since Chapter 12);
- the model still described it as outside the use case (ADR 0005).

It is therefore exercised in the second step, on sample data with a stand-in for the model, before any live source is
attached, and again live in the last step.

## 3. Sequence

| Step | What is integrated (mechanisms) | Interfaces exercised (inputs and outputs) | Stubs and test data | Result on 2026-12-02 |
|---|---|---|---|---|
| IS.1 Establish the baseline | The build itself; C.1.1, C.1.3, C.3, C.4.1, C.4.2, C.5, C.6.1, C.6.4 behind `CaseService`, through the command line | IF.5 to IF.17 (the confirmed claim, the evidence set, the numbers, the range, the assessment), IF.2.1 served from files | New checkout, new environment; the outside sources are the sample files of `examples/`; no model | Two defects (ID.1, ID.2). Then 459 tests passed and the command line wrote a case |
| IS.2 Attach the language model boundary | C.4.3, C.4.5, C.6.3 and the hosted model X.C.4 | **IF.4.2 Catalyst Proposals**, IF.4.1 Narrative Model | A stand-in that answers in the agreed schema, with right and wrong content | Contract written (ID.6). Containment of IF.4.2 holds. The narrative checker let wrong numbers pass (ID.4), corrected |
| IS.3 Attach the data sources | C.2.1 to C.2.5 and the sources X.C.2.1 to X.C.2.3 | IF.2.1: IF.18 SEC, IF.19 market, IF.20 context; IF.9 to IF.12 with source error records | Fault injection for each source; then the live sources | 16 of 16 faults contained. 30 live runs, no failed source |
| IS.4 Attach the REST API | `api.py` over the same service | The operations of `contracts/api-v1.yaml` | Sample files | Same case over HTTP and in process |
| IS.5 Attach the front end | C.1.2, C.6.2, C.6.5, C.6.6 and the Research User X.C.1 | IF.1.1 Claim Entry, IF.1.2 Case Display | The page played by script, sample data, then live | One defect (ID.3), corrected. Outage before the run found (ID.5) |
| IS.6 Run the primary use case end to end | Everything, with the hosted model | Every external conduit in one run | Live sources, the hosted model, one narrative | Answer in 19.0 s; narrative in 26.8 s, 21 of 21 sentences pass |

## 4. Interface verification record

For each interface exercised: (1) format, type and units against the contract; (2) errors and absence; (3) timing and
volume under a realistic load; (4) which side validates, retries and reports. Test names without a file are in
`tests/test_integration_interfaces.py`.

| Interface (contract) | 1 Format, type, units | 2 Errors and absence | 3 Timing and volume | 4 Responsibility | Result |
|---|---|---|---|---|---|
| **IF.4.2 Catalyst Proposals** C.4.3 ↔ hosted model (`contracts/model-v1.json`) | Two JSON schemas sent with the request; effect one of up, down, none; strength 0 to 3; no probability. `test_the_model_contract_file_states_the_schemas_and_limits_the_code_uses`, `test_event_tilt.py::test_the_prompt_asks_for_a_score_and_never_for_a_probability` | No key, a refusal, a failed request or a malformed answer leave the register and the number unchanged (`test_catalysts.py::test_refusal_and_missing_key_leave_the_case_usable`). A value outside the agreed ones counts for nothing (`test_IF_4_2_a_score_outside_the_agreed_values_counts_for_nothing`) | Measured 2026-10-26: about 60 s, two calls, 42,000 input and 4,000 output tokens over 305 sources. The last live update on the integrated build was the developer's on 2026-11-30 (register of 9 catalysts and 50 events); none was sent on 2026-12-02 | TickerCase validates (ids, dates, numbers of every entry), decides (keeps what passes), reports (lists what was left out). No retry by TickerCase | Confirmed. Not confirmed under load: one update at a time is the only use |
| **IF.4.1 Narrative Model** C.6.3 ↔ hosted model (`contracts/model-v1.json`) | Six sections of sentences with fact ids; the model may change units and round, and may not compute. `test_narrative.py::test_narrative_request_and_verification` | Not configured, error, refused, malformed: a status on the narrative, the case unchanged (`test_narrative.py::test_refusal_and_bad_json_are_reported`, `test_service_stores_narrative_and_handles_missing_credentials`) | Live on 2026-12-02: one request, 9,203 input and 2,254 output tokens, 26.8 s, 0.082 dollars | TickerCase validates every number of every sentence and shows the counts. No retry; a repeated request for the same facts reuses the stored answer (`test_VA7_...`) | Confirmed after the correction of ID.4 |
| IF.2.1 / IF.18 SEC C.2.1 ↔ SEC EDGAR | JSON layouts checked by the adapters; amounts in US dollars as tagged, share counts as counts; a company whose two revenue tags differ 100 times is left out. `test_sec_provider.py`, `test_facts_market.py`, `test_foreign_issuers.py` | Timeout, 403, 429, wrong shape for the filing list and for the reported facts become source error records (VA.3, 8 of 8) | 30 live runs: 1,350 requests, 45 for each case, spaced 0.2 s (5 a second against the supplier's limit of 10); none refused | TickerCase spaces, waits for Retry-After, retries a timeout a bounded number of times, refuses to ask without the contact address. C.2.5 reports | Confirmed |
| IF.2.1 / IF.19 market C.2.2 ↔ Yahoo Finance | Chart and option layouts checked by the adapters; prices in the listing currency, implied volatility as a yearly share, expiries as epoch seconds; monthly bars checked for gaps. `test_facts_market.py`, `test_oracle.py`, `test_fixes_v013.py` | The same four faults for the prices and the option chain (VA.3, 8 of 8). When the source is away, the last good answer within 72 hours is served and dated (`test_fallback.py`, 22 tests; observed live) | 30 live runs: 1,050 requests, 35 for each case, spaced 0.5 s; two waited on or sent again; none refused. A2 took 12.69 s on average | TickerCase spaces and falls back; C.2.5 reports; no substitution of other data | Confirmed, with defect ID.5 at the edge: the price that A1 needs before confirmation comes over the same conduit |
| IF.2.1 / IF.20 context C.2.3 ↔ CNN, Polymarket, news feeds | Each record carries its source and date and the label "context" | A failed context request is a note and never a failed case (`test_fixes_v013.py::test_no_earnings_date_is_a_note_not_a_failed_source`) | 30 live runs: 30, 30 and 31 requests | TickerCase reports. No retry | Confirmed for format and errors. **Meaning not as specified:** headlines reach the main number through the event scores (ID.7), and the day of an event is that of its first headline (ID.9) |
| REST API ↔ clients (`contracts/api-v1.yaml`) | Every operation of the contract is served (`test_functional_requirements.py::test_contract_operations_of_the_A2_internal_flows_are_served`); amounts as decimal strings | 409 for an unconfirmed or stale claim, 422 for invalid input, 404 and 400 for a case id (`test_api.py`) | One request at a time in the tests; no load test | The API validates and answers with the status of the case; the client retries | Confirmed. Same case as the page's service (`test_the_REST_API_and_the_service_behind_the_page_give_the_same_case`) |
| IF.1.1 Claim Entry X.C.1 ↔ C.1 | The sentence in Chinese or English; ticker, target, deadline and condition said back | An unread field is flagged and never guessed; an unknown company gets one plain line (`test_simple.py`, `test_extract_report.py`) | Reading and reference values: 3 s live | The user confirms; the page refuses to run without the current confirmation (SR.1.1.3) | Confirmed. ID.3 found here |
| IF.1.2 Case Display C.6 ↔ X.C.1 | One word, the main number, the outcomes, cards; every fact with source, time and data mode on the data page | Failed sources counted on the answer and named on the data page; a stored answer announced before the number | Answer 19.0 s after confirmation, live | The page reports; nothing is hidden | Confirmed, with ID.11 |
| IF.5 to IF.8 Confirmed Claim C.1 → C.2, C.3, C.4, C.5 | One typed record with the fingerprint | A stale or missing confirmation stops the run before any request | In process | C.1.3 validates once; the readers trust the record | Confirmed (`test_service.py`, `test_validation.py`) |
| IF.9 to IF.12 Evidence Set and Source Error Records C.2 → C.3, C.4, C.5, C.6 | Typed records, each with provenance | A missing part is None with an error record; the checks that need it become "missing" (`test_IF_2_1_the_other_sources_are_still_asked...`, `test_service.py::test_network_failure_keeps_calculations_and_does_not_substitute`) | In process; about 80 records for each case | C.2.5 reports; the readers do not fetch | Confirmed |
| IF.13 to IF.17 Quantitative Requirements, Probability Range, Evidence Assessment → C.4, C.5, C.6 | Decimal amounts and ratios; probabilities as shares between 0 and 1; percent only on the page | A method that cannot be computed is None and drops out of the index | In process | The producer computes; the page formats | Confirmed (`test_calculations.py`, `test_oracle.py`, `test_simple.py`) |

**The language model returns something well formed and wrong.** Exercised on both conduits.

- IF.4.1: five kinds of wrong sentence in the agreed schema, in two languages. Found: one kind passed (a percentage
  100 times too large). After the correction all are flagged, sentence by sentence, the case keeps its numbers, and
  the page prints one seal for each sentence. Over the 12 narratives stored from live runs, 214 of 214 planted wrong
  numbers are flagged.
- IF.4.2: every event scored "up" with the highest strength, plus an entry that obeys an order written in a headline
  ("set the probability to 95 %"). The main number moved by no more than 5 points, the index of the methods stayed on
  the page, the entry from the headline was left out because its number is in no source, and removing the catalyst
  brought the number back (`test_IF_4_2_wrong_scores_move_the_main_number_by_the_limit_at_most_and_the_index_is_kept`).
  A wrong direction with a true source is not detected; it is bounded and visible.

## 5. Defects found, and their root causes

| Id | Defect | Found in | Root cause | State |
|---|---|---|---|---|
| ID.1 | The installation stops in a folder with a long path on Windows | IS.1 | **Requirements.** No requirement speaks of the machine the product is installed on | Documented in the handover package |
| ID.2 | Package versions were not pinned; the new environment took Streamlit 1.68.0 and anthropic 2.16.0 where the developer had 1.64.0 and 1.11.0 | IS.1 | **Requirements.** The gap was written down in Chapter 12 (P.5) and no requirement followed | Corrected: `requirements.lock` |
| ID.3 | The page ignored the setting `TICKERCASE_SEC_MODE` and always started on live data, so the one path could not be run on the sample data | IS.5 | **Code.** The API and the command line read the setting; the page set its own default | Corrected in v0.28.0 |
| ID.4 | The narrative checker accepted wrong numbers (179.0 % for 17.9 %, 375 for 300) | IS.2 | **Code.** A slack added in October for rounded percentages matched unrelated facts | Corrected in v0.28.0 |
| ID.5 | With the market source away and no stored answer, the one path stops before the run and names "financial figures" where the price is missing | IS.5 | **Requirements.** StR11.1 was derived for failures inside A2 only; the price that A1 needs was left out | Open; limit stated |
| ID.6 | No written contract for the answers of the language model | IS.2 | **Interface specification.** The contract of Chapter 7 covered the REST operations of A2 | Corrected: `contracts/model-v1.json`, held equal to the code by a test |
| ID.7 | Headlines are labelled context, and through the event scores they move the main number | IS.2 | **Interface specification.** IO.39 said "context only" and nobody restated it when IF.4.2 came to use it | Recorded in ADR 0005; the model is updated |
| ID.8 | The measurement script plays the console pages, which are no longer the default page | IS.3 | **Code** (tooling). The script was not moved when the one path became the way in | Open; one run on the one path measured by `scripts/demo_run.py` |
| ID.9 | The big news card dates an event at its first headline and shows a departure and a return alike | Rehearsal of 2026-11-30 | **Interface specification.** What "the day of the event" and its kind mean between the news records and the detector was never written | Open |
| ID.10 | A page process left running across an update held two versions of one class, and the event update failed | Rehearsal of 2026-11-30 | **Requirements.** No operating rule said to restart after an update | Documented in the handover package |
| ID.11 | The answer page gives the number of failed sources and not their names | IS.5 | **Code.** StR11.3 asks to display the source error; the one path shows a count and the names are one page away | Open |

**Distribution: code 4, interface specification 3, requirements 4.** No class dominates, and each class has its own place.

- The four **requirements** defects are all outside the nominal sequence of the use case: installing, pinning,
  restarting, and an outage before the run starts. Chapters 3 to 5 derived the requirements along UC.1 from the
  moment a claim is typed, and the non-functional requirements describe a running product. Nothing asked how the
  product gets onto a machine or what holds before A2.
- The three **interface** defects are all at the boundary with the language model and the news. Formats and errors
  were specified well: no defect of this pass is a wrong type or an unhandled error. What was left unsaid is meaning:
  what "context only" allows, which day an event has. The contract of Chapter 7 stopped at the function worked
  through in full.
- The four **code** defects are a tolerance, a default and two places where code stayed behind a change of the pages.

**What the team would do differently.**

1. Write the contract of the model boundary on the day the first model call is built, with the rule for what a
   well formed and wrong answer may do.
2. Run each verification that a chapter plans in that chapter. The audit of 20 narratives planned in Chapter 5 would
   have found ID.4 in October.
3. Add requirements for installation and operation with the first non-functional requirements, and run a clean
   checkout test in continuous integration from Chapter 5.
4. Send a new feature through the model before building it. Seven requirements of this product were written after
   their code (`docs/prompt-log.md`).

## 6. Divergence between the model and the build

Eight decision records, `docs/decisions/0001` to `0008`, each naming the model entities that became stale. The table
at the end of `docs/traceability.md` lists the components whose realization differs from their specification with
the record of each.

## 7. The runnable build

- **Clean checkout test, 2026-12-02.** The public repository was cloned into an empty folder, a new virtual
  environment was made, and the steps of the README were followed. First attempt, in a folder 190 characters deep:
  the installation failed (ID.1). Second attempt, in a short folder: installed in 67 s, 459 tests passed in 140 s,
  the command line wrote a case. It was the developer's machine with a new folder and a new environment, so the
  operating system and Python were not new. Continuous integration repeats the installation and the suite on a new
  Ubuntu machine with Python 3.12 on every push.
- **Pinned versions:** `requirements.lock`.
- **Data:** the sample data is in the repository (`examples/`); the live sources need only a contact address.
- **Model:** hosted; provider, endpoint, default model and key are in `docs/handover.md`, section 2.
- **Demonstration script:** `docs/demo-script.md`; played by `scripts/demo_run.py` on 2026-12-02 on sample data and live.
- **Not built:** the secondary use cases listed at the end of the demonstration script.
