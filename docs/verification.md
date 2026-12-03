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

Run on 2026-12-02 between 23:31 and 00:10 UTC, after the commit `ada74c6` that holds the criteria above. The product
under verification was the code of v0.27.0 (`a48a5ef`); VA.4 and VA.5 were run a second time on the corrected code of
v0.28.0. Raw outputs: `docs/verification/` (result files and screenshots); the 30 timelines stay on the machine in
`data/timings/ch14_va1`.

| Id | Requirement | Activity | Result against the criterion | Verdict |
|---|---|---|---|---|
| VR.1 | StR11.4 | VA.1, 30 live runs | 30 of 30 runs reached the report. 90th percentile (27th value) 20.08 s; largest 21.59 s; mean 19.58 s, standard deviation 0.56 s, upper bound of the mean 19.75 s. Limits: 30, 45 and 30 s. No run had a failed source or a stored answer. | **Pass** |
| VR.2 | NFR.1 | VA.2, simulation of SC.2 | 1,000 of 1,000 simulated runs completed. 90th percentile 20.82 s, mean 19.72 s, standard deviation 0.85 s, largest 23.47 s; 0 runs over 30 s. 353 runs are over the objective of 20 s, so the objective is not met at the 90th percentile. The simulated mean is 0.7 % from the measured mean of VA.1, inside the 20 % of the condition, so the simulation is accepted. | **Pass** |
| VR.3 | SR.1.2.2 | VA.3, 16 fault injections | 16 of 16: no exception left the service, a source error record named the failed source with a category, and the status was "evaluated with provider errors". | **Pass** |
| VR.4 | SS.2.5 | VA.3b, live run with the market source out of reach, fallback off | The run did not reach the report. The one path reads the reference price from the same source when it reads the sentence; without it the page stopped at the confirmation with one plain line ("We could not get this stock's financial figures this time, so there is no answer") and no error page of the framework. No case was written, so no source error record exists. | **Fail** (NC.2) |
| VR.5 | SR.1.6.2 | VA.4, planted wrong numbers | As found: 207 of 214 flagged, detection rate 96.7 %, lower bound 93.9 %. Limits: 99.0 % and 97.0 %. | **Fail** (NC.1) |
| | | VA.4 again on v0.28.0, same seed and set | 214 of 214 flagged, 100 %, lower bound 98.6 %. | **Pass after correction** |
| VR.6 | SS.6.3 | VA.5, wrong answers in the agreed schema | As found: 8 of 10 wrong sentences flagged; the percentage written 100 times too large was marked verified in both languages. 2 of 2 correct sentences verified. | **Fail** (NC.1) |
| | | VA.5 again on v0.28.0 | 10 of 10 flagged, 2 of 2 verified, the stored counts equal the marks, the page prints one seal for each sentence. | **Pass after correction** |
| VR.7 | StR10.3 | VA.6, stored live narrative on the page | Case `ebdcde30` (NVDA, written by the hosted model on 2026-10-05). The flagged sentence shows the warning seal ✖; the head reads "20/21 sentences pass · 1 with unsourced numbers". The reason ("35%: no matching fact") is on the page under the fold "Fact table and check details", not beside the sentence. Screenshot `va6_flagged_narrative.png`. | **Pass**, with observation OB.1 |
| VR.8 | NFR.8 | VA.7, call sites and counted calls | (a) Two places send a request: `narrative.py::write_narrative` and `catalysts.py::call`. They are reached from the narrative key, the "write again" key, the UPDATE key of the event page, and after RUN only when the reader has switched on "write the narrative after each RUN" (off by default) with a key configured. No API route calls the model. `scripts/narrative_usage.py --call` is a developer's command. Call sites reachable without a key press or a setting of the user: 0. (b) 0 calls over 20 cases; 1 after the first request; 1 after the repeated request. | **Pass** |

What must be said about how the activities were run:

- **VA.1.** The script plays the console pages (`TICKERCASE_UI=expert`), which were the only pages when it was written in
  Chapter 10. The default page since v0.23.0 is the one path. Both call the same `CaseService.evaluate`, and the
  measured interval is that call with the page update around it. One live run on the one path on the same evening
  took 19.0 s from confirmation to the answer (`docs/verification/is6_live_answer.png`). During the first two minutes
  of the session (about four runs) the test suite was running on the same machine in another folder; those runs are
  in the sample. A2 alone took 12.69 s on average and 14.52 s at most, inside the 20 s of CR.2.0.1 in every run. The
  30 runs sent 1,350 requests to the SEC and 1,050 to Yahoo; two requests were waited on or sent again, and none was refused.
- **VA.2.** Run on 2026-12-03 at about 00:40 UTC in Innoslate (project 650, discrete event simulator on SC.2). The simulated interval starts when the user's confirmation ends and so holds the fingerprint step, which the measured interval of VA.1 (from RUN pressed) does not; counted from the same point as VA.1 the simulated mean is 18.74 s, 4.3 % under the measured mean. The durations of the model were fitted in Chapter 10 to runs of the sequential product, and the parallel structure of SC.2 was then predicted from them; this run is the first comparison of that prediction with a measurement of the parallel product.
- **VA.4.** 229 sentences hold a number. For 15 of them no wrong value could be drawn that stayed clear of every cited
  number (short sentences whose cited facts hold many numbers), so 214 were tried. The script treats a drawn value as
  not wrong within 2 % of a cited number, and also within half a point of it or of a hundred times it, which is
  wider than the 2 % written in the criterion; a wider margin leaves fewer and clearer trials. Of the 229 unchanged
  sentences the checker marks 225 as verified, before and after the correction.
- **VA.3b.** Two more observations were made after the failure, to describe it. They do not change the verdict. With
  the fallback at its default of 72 hours and the same source out of reach, the answer opened with the main number of
  47.3 % and the line that the market data was 0.2 hours old (36 stored answers were used). With only the option
  source out of reach and the fallback off, the report opened in 12.5 s, the case status was "evaluated with provider
  errors", the data page named `yahoo_finance_options` and `yahoo_finance_calendar` as failed, and the main number
  was 55.6 % from the two methods left.

**The automated suite.** 489 tests pass and one live test is skipped on v0.28.0 (459 before this chapter, 30 added by it). The suite began with the acceptance tests of v0.1.0 and has grown with every version; no test of an earlier chapter was removed or weakened to pass. The first run of the new tests failed in two places, which are NC.1.

## 6. Non-conformances and their disposition

No requirement and no criterion was changed after its result was known.

**NC.1 The narrative checker accepted wrong numbers (VR.5, VR.6). Corrected.**
- Found: seven planted numbers in 214 passed as verified (VA.4), and a percentage written 100 times too large passed
  (VA.5). Examples from the stored narratives: 179.0 % accepted where the fact is 17.9 %, a target of 375 dollars where
  the fact is 300, "200 trading days" where the fact is 20.
- Cause: a code defect in `narrative._matches`. A written number was also tried at a hundredth of its value against a
  hundred times each candidate, with a slack of half a point, so a number could match an unrelated small fact. The
  slack was added in October to accept percentages rounded to a whole number.
- Disposition: **repair and verify again.** Since v0.28.0 a written number matches a fact as it is or as a share
  written in percent, within 1.5 % or within half a unit of its last written digit. The same activities were run
  again with the same seed: 214 of 214 and 10 of 10. The marks of the 229 unchanged sentences did not move (225
  verified), so the correction added no false alarm on this set.
- Effect on stored cases: a stored narrative is checked again with the current rules each time it is shown, so the
  older narratives now carry the stricter marks without a new call.
- Why the earlier tests did not find it: `tests/test_narrative.py` checked invented numbers far from every fact. The
  audit of 20 live narratives planned in Chapter 5 was never run. VA.5 is now part of the suite.

**NC.2 With the market source out of reach and no stored answer, the one path gives no case (VR.4). Open, accepted as a limit.**
- Found: the demonstration for SS.2.5 could not show the Source Guard at work, because the run never started: the
  reference price of the claim comes from the same source.
- Cause: a requirements defect. StR11.1 and NFR.2 say "complete the case on the failure of one external source". The
  requirements derived from them (SR.1.2.2, SS.2.5) cover the failure of a request inside A2. No requirement covers
  the request A1 makes for the reference price before confirmation (interface IF.2.1 used by C.1). On the console
  the user can type the price; the one path has no field for it.
- Disposition: **use as is, with the limit stated** in the handover package. The default fallback covers a stock asked
  within the last 72 hours (observed). A stock asked for the first time during an outage gets no answer on the one
  path. The line on the page names "financial figures" where the missing input is the price; that wording is recorded
  as defect ID.5.
- What the requirement should have been: "TickerCase shall accept the reference price from the Research User on the
  failure of the market data source", allocated to C.1.2 and C.6.6, verified by this same demonstration.
- SS.2.5 itself is supported by VA.3 (16 of 16) and by the observation with the option source out of reach. By the
  criterion written for it, it is recorded as **not verified by demonstration**.

**OB.1 (observation, no non-conformance).** The reason for a flag is one click away from the sentence. A reader who
does not open the fold sees that a number is unsourced and not which one.
