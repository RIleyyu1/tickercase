# Verification plan and results

Lab Manual Chapter 14. This file holds the eight verification requirements selected for TickerCase, the method of
each, its success criterion, the activity that checks it and, once the activity has been run, its result.

**Order of work.** The success criteria in section 3 were written and committed on 2026-12-02 before any of the
activities VA.1 to VA.7 was run. The results are in section 5, added by a later commit. `git log -- docs/verification.md`
shows the order. A criterion is not changed after its result is known; a result that misses its criterion is recorded
as a non-conformance in section 6.

## 1. Selected needs and their traces

Two stakeholder needs were selected. Each one traces through a stakeholder requirement, a system functional
requirement, a system non-functional requirement and a design output requirement of the system specification. The
IDs are those of the Innoslate model (project 650).

| Need | Stakeholder requirement | System functional requirement | System non-functional requirement | System specification |
|---|---|---|---|---|
| **N9** Keep the product running at low cost: free data sources, working when one source fails, testable without a network | StR11 Keep working when a source fails: StR11.1, StR11.2, StR11.3, **StR11.4** | SR.1.2 Acquire the evidence set; **SR.1.2.2** Convert the failed source request into the source error record; SR.1.5.2 | **NFR.1** Complete the live evaluation within 30 seconds; NFR.2 Complete the evaluation on the failure of one external source | **SS.2.5** The Source Guard shall convert the failed source request into the source error record |
| **N8** Read an explanation I can trust: plain words in my language, every number checked against the case | StR10 Check every number in the AI narrative: StR10.1, StR10.2, **StR10.3** | SR.1.6 Present the investment case; **SR.1.6.2** Flag the narrative number without the matching case fact | **NFR.8** Restrict the paid calls of the language model to the requests of the Research User | **SS.6.3** The Narrative Checker shall flag the narrative number without the matching case fact |

The eight requirements in bold are the verification requirements: two stakeholder requirements, two system
functional requirements, two system non-functional requirements and two system specifications.

## 2. Methods, and why each is the least costly one that gives credible evidence

| Id | Requirement | Type | Method (label in the model) | Why this method |
|---|---|---|---|---|
| VR.1 | StR11.4 TickerCase shall complete the live case within 30 seconds. | Stakeholder requirement | Analysis | The time of a live case varies from run to run with the outside services, so one run proves nothing. A statistic over repeated runs is the least that answers the stakeholder's question. The runs use the recorder and the script built in Chapter 10, so they cost no new code. |
| VR.2 | NFR.1 TickerCase shall complete the live evaluation within 30 seconds. | Non-functional | Modeling and Simulation | The same limit, asked of the architecture. The live runs of VR.1 give 30 samples on one day and one network. The scenario model of Chapter 10 gives 1,000 samples of the as-built sequence in seconds, and shows the tail that 30 runs cannot. It is credible only if it agrees with the measurement, so the criterion holds a condition on that. |
| VR.3 | SR.1.2.2 TickerCase shall convert the failed source request into the source error record. | Functional | Test | A failure of an outside source cannot be ordered on demand, and reading the code does not show that every fault of every source is caught. A test with injected faults has defined inputs and a counted output, and runs offline in seconds. |
| VR.4 | SS.2.5 The Source Guard shall convert the failed source request into the source error record. | System specification | Demonstration | VR.3 already measures the conversion. What is left for the component is that the running product behaves so with a real source out of reach. One observed run answers that; no further measurement is needed. |
| VR.5 | SR.1.6.2 TickerCase shall flag the narrative number without the matching case fact. | Functional | Analysis | The text of the language model changes between runs, so the property is verified over a scored set (Lab Manual 14.7). Writing 200 new narratives would cost about 12 dollars and would hold few wrong numbers. Planting one wrong number in every sentence of the narratives already stored gives a known answer for each sentence, at no cost. |
| VR.6 | SS.6.3 The Narrative Checker shall flag the narrative number without the matching case fact. | System specification | Test | The component has one input (sentences with fact ids, and a fact table) and one output (a mark per sentence). Each kind of wrong answer that is well formed can be written down as an input with its expected mark. |
| VR.7 | StR10.3 TickerCase shall flag the narrative number without the matching fact. | Stakeholder requirement | Demonstration | The stakeholder asks to see the mark. Showing the page of a stored live case with a flagged sentence settles it without instrumentation. |
| VR.8 | NFR.8 TickerCase shall restrict the paid language-model calls to the requests of the Research User. | Non-functional | Inspection | The requirement is about the structure of the code: where a paid call can start. Reading every call site settles it at the lowest cost. A counting test is added because the measure of suitability of Chapter 5 asks for a count over 20 cases. |

Five methods are used: Analysis (VR.1, VR.5), Modeling and Simulation (VR.2), Test (VR.3, VR.6), Demonstration
(VR.4, VR.7) and Inspection (VR.8).

## 3. Success criteria (written before the activities were run)

Every criterion states the conditions, the number of trials, the statistic and the threshold.

**VR.1, StR11.4, Analysis on the operating product (activity VA.1).**
- Conditions: the product at the commit under verification, default settings (parallel acquisition, fallback of 72
  hours), live data mode, on the development laptop over a home connection. The claim is "NVDA will hit $300 in 3
  years". Each run starts with no response held in memory (`TICKERCASE_TIMING_COLD=1`) and is played on the real page
  in a headless browser by `scripts/measure_runs.py`.
- Trials: 30 runs in one session. Every run is kept in the sample, including a run in which a source failed or a
  stored answer was served; such runs are counted and reported.
- Statistic: the time from RUN pressed to the report ready, in seconds. (a) the 90th percentile by nearest rank, which
  is the 27th of the 30 sorted values; (b) the largest value; (c) the one-sided 95 % upper confidence bound of the
  mean, mean + t(0.95, 29) × s / √30 with t = 1.699.
- Threshold: pass if (a) ≤ 30.0 s, (b) ≤ 45.0 s and (c) ≤ 30.0 s. A run that does not reach the report counts as
  longer than 45 s.

**VR.2, NFR.1, Modeling and Simulation (activity VA.2).**
- Conditions: the scenario SC.2 Parallel Acquisition of the Innoslate model, which is the as-built sequence since
  version 0.24.0, with the duration distributions fitted to the measured runs of Chapter 10. The discrete event
  simulator of Innoslate is run on the action diagram of SC.2.
- Trials: 1,000 simulated runs.
- Statistic: the simulated time from the start of the first system action after the user confirms to the end of the
  action that presents the report, in seconds: its 90th percentile (the measure of suitability of NFR.1) and its mean.
- Threshold: pass if the 90th percentile ≤ 30.0 s (the objective of 20.0 s is reported, it is not the pass mark).
- Condition on the model: the simulated mean must lie within 20 % of the measured mean of VA.1. If it does not, the
  simulation is not accepted as evidence for NFR.1, and the result is recorded as not verified by this method.

**VR.3, SR.1.2.2, Test (activity VA.3).**
- Conditions: the offline case of the test suite (synthetic company SYNT), with a transport that fails the requests of
  one source at a time. Sources: the filing list, the reported facts, the daily prices, the option chain. Faults: a
  timeout, an HTTP 403, an HTTP 429, and a response that is not the expected data.
- Trials: 4 sources × 4 faults = 16 runs.
- Statistic: the fault capture rate, the share of runs in which (i) no exception leaves the service, (ii) the case
  record holds a source error record that names the failed source and a failure category, and (iii) the status of the
  case is "evaluated with provider errors".
- Threshold: 100 % (16 of 16). This is the measure of performance written for SR.1.2.2 in Chapter 5.

**VR.4, SS.2.5, Demonstration on the operating product (activity VA.3b).**
- Conditions: the running page in live data mode, the claim "NVDA will hit $300 in 3 years", the fallback switched
  off (`TICKERCASE_FALLBACK_HOURS=0`) so that no stored answer hides the failure, and the host of the market source
  made unreachable for this process only.
- Trials: 1 observed run.
- Observation that counts as success: the run reaches the report; the page names the market source as failed; the
  steps of the other sources are marked as done; the case record lists a source error record for the market source;
  no error page of the framework is shown.

**VR.5, SR.1.6.2, Analysis on a scored set (activity VA.4).**
- Conditions: the evaluation set is every sentence that holds at least one number in the 12 narratives written by the
  hosted model on live cases between 2026-10-05 and 2026-11-18 and stored in `data/cases` (229 sentences, counted
  before the run without running the checker). In each sentence one number is replaced by a wrong one: the value
  times a factor drawn from 0.5, 0.8, 1.25, 2 and 10 with a fixed seed (5151), the unit kept. A draw is taken again
  when the new value lies within 2 % of a number of the facts the sentence cites or of the claim's own numbers, since
  such a value would not be wrong. The checker of the product (`narrative.verify`) then marks the changed sentence
  against the fact table stored with the narrative.
- Trials: one changed sentence per sentence of the set, 229.
- Statistic: the detection rate, the share of changed sentences that the checker marks as "unsupported" or "cited
  elsewhere" (that is, not as verified), with its exact one-sided 95 % lower confidence bound (Clopper and Pearson).
- Threshold: pass if the detection rate ≥ 99.0 % and its lower bound ≥ 97.0 %. Every miss is listed with its sentence.
- Reported beside it, without a threshold: the share of the 229 unchanged sentences that the checker marks as
  verified. The original sentences have no known truth, so this figure is context.
- This replaces the audit of 20 new live narratives named in Chapter 5 for SR.1.6.2. The property and its threshold of
  zero unflagged numbers are kept; the set is larger and its answers are known.

**VR.6, SS.6.3, Test (activity VA.5).**
- Conditions: an offline case; a stand-in for the hosted model that returns an answer in the agreed schema. The
  answer holds one correct sentence and five wrong ones: (1) a number that is in no fact; (2) a correct number that
  cites another fact than its own; (3) a fact id that does not exist; (4) a percentage written 100 times too large;
  (5) an amount with the wrong scale word (million for billion). Run once with a Chinese answer and once with an
  English one, through `CaseService.narrate`, and the narrative page is rendered.
- Trials: 5 wrong sentences × 2 languages = 10, and 2 correct sentences.
- Statistic: the count of wrong sentences marked "unsupported" or "cited elsewhere", and of correct sentences marked
  "verified".
- Threshold: 10 of 10 wrong sentences flagged, 2 of 2 correct sentences verified, the narrative stored with status
  "ok" and its count of unsupported sentences equal to the number of sentences marked "unsupported", and the page
  shows the count.

**VR.7, StR10.3, Demonstration on the operating product (activity VA.6).**
- Conditions: the running page; a case stored from a live run whose narrative, written by the hosted model, holds at
  least one sentence that the checker marks as unsupported under the rules of the commit under verification. The case
  is opened from the case store on the narrative page.
- Trials: 1 observed page, in the language of the narrative.
- Observation that counts as success: the flagged sentence is shown with its warning mark; the reason names the
  number; the head of the narrative shows the counts of checked and unsupported sentences. A screenshot is kept.
- If no stored narrative holds a flagged sentence, the demonstration is not run and VR.7 is recorded as not verified.

**VR.8, NFR.8, Inspection with a counting test (activity VA.7).**
- Conditions: (a) every place in `src/` and `app.py` where a request to the hosted model is sent is listed by a text
  search for the client call, and each is followed back to what starts it. (b) 20 offline cases (the 5 demonstration
  claims of the page scan and 15 variations of target and horizon) are run from confirmation to the stored case with a
  client that counts calls; then one narrative is requested for one case, and the same request is repeated.
- Trials: (a) all call sites; (b) 20 cases, then 2 requests.
- Statistic: (a) the number of call sites that can be reached without a key pressed by the user or a setting switched
  on by the user; (b) the number of calls counted.
- Threshold: (a) 0; (b) 0 calls over the 20 cases, 1 call after the first request, still 1 after the repeated
  request. This is the measure of suitability written for NFR.8 in Chapter 5.

## 4. Activities and what each verifies

One activity may serve several requirements, and one requirement may have several activities. Each criterion is
evaluated on its own.

| Activity | Kind | On | VR.1 StR11.4 | VR.2 NFR.1 | VR.3 SR.1.2.2 | VR.4 SS.2.5 | VR.5 SR.1.6.2 | VR.6 SS.6.3 | VR.7 StR10.3 | VR.8 NFR.8 |
|---|---|---|---|---|---|---|---|---|---|---|
| VA.1 Timing of 30 live runs | Analysis, statistical | Operating product | criterion | condition on the model | | | | | | |
| VA.2 Simulation of SC.2, 1,000 runs | Analysis, statistical | Model (Innoslate) | | criterion | | | | | | |
| VA.3 Fault injection, 16 runs | Test | Product, offline | | | criterion | supporting | | | | |
| VA.3b Live run with the market source out of reach | Demonstration | Operating product | | | supporting | criterion | | | | |
| VA.4 Planted wrong numbers, 229 sentences | Analysis, statistical | Product, on stored live output | | | | | criterion | supporting | | |
| VA.5 Wrong answers in the agreed schema | Test | Product, offline | | | | | supporting | criterion | supporting | |
| VA.6 Flagged sentence on the page | Demonstration | Operating product | | | | | | | criterion | |
| VA.7 Call sites and counted calls | Inspection, Test | Code and product, offline | | | | | | | | criterion |

## 5. Results

Not run yet. The results are added by a later commit.

## 6. Non-conformances

None recorded yet.
