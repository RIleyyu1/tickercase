# Consolidated prompt log

Lab Manual Chapter 13, Part 1. The provenance record of the code and of the model work that the AI coding assistant
(Claude Code) produced for TickerCase.

## What this log is, and what it is not

- **Source.** The assistant writes a transcript of every session while it runs, one line for each message with its
  time. `scripts/build_prompt_log.py` copies every message the developer typed from those transcripts, in order. The
  prompt text and the time are the record as it was written on the day. Most prompts are in Chinese, as typed.
  The copy in the public repository gives the time, the kind and the outcome of every entry and leaves the typed
  text out; the course report holds the full text.
- **Written afterwards.** The three columns Chapter, Kind and "What it led to, and the review" were written on
  2026-12-02 from the commit history, from the assistant's replies in the same transcripts and from the handoff note
  of each round. They are an index to the record. They are marked here so that nobody takes them for the record.
- **Reviewer.** One person directed and reviewed every generation: the owner of the repository (GitHub `RIleyyu1`,
  the author of all 39 commits up to v0.27.0). The review took four forms, and the column says which: a local run of
  the product by the developer; a round of reviewer agents in user roles, set up by the developer, whose findings the
  developer chose to fix or leave; a decision on a choice the assistant put; acceptance and release ("checked, no
  problems", then the push). The other four team members reviewed report tables and gave feedback (contribution tables
  of the course report); they did not review code.

## Gaps, reported as gaps

1. **Chapters 1 to 3, 2026-10-01 to 2026-10-06 19:17 UTC: no prompts are retained.** The first transcript on this
   machine starts on 2026-10-06. The 14 commits before it (v0.1.0 of 2026-10-01 to v0.8.0 of 2026-10-06) were made in
   sessions whose transcripts no longer exist. For those days the record is the commit history (`git log`, with a
   message for each version) and the handoff notes the assistant wrote at the end of each round. Neither is a prompt
   log, and no entry was written from memory to fill the gap.
2. **The walking skeleton of Chapter 2 in the team repository** (folders `Backend` and `Frontend`) was built by other
   team members. Their prompts are not in this log.
3. **Model and report work has thinner review than code.** The Innoslate entities and the report sections of
   Chapters 4 to 12 were generated in one long step for each assignment (one prompt each, entries of 2026-10-18,
   10-25, 11-01, 11-15, 11-22). The developer reviewed the result against the rubric and asked questions; the log
   shows no review of single entities. On 2026-11-22 the risk ratings were left to the assistant by the developer's
   words ("you decide"). Lab Manual 12.3.3 asks that they be the team's own. The report said so then, and it is still open.
4. **Assumptions were not logged one by one when they were made.** The assistant states its assumptions in its reply
   and the developer answers in the next prompt; that exchange is in the transcripts and the decisions are in this
   log. No separate register of assumptions existed before this chapter.
5. **Long sessions were summarised by the tool** when they grew past its limit. The developer's prompts survive in
   full; some replies of the assistant from before a summary survive only in the summary.

## What the log shows

**Generations rejected or sent back in review: 20.** Six were rejections of what the product said or how it looked
(the single long page, the wide range as the headline, the history left out of the main number, the plain simple view,
the threshold of the expert view, wording that read as written by a model). Ten were defects the developer met while
using a generation (the narrative check, the horizon without limits, a new claim that kept old values, a crash on a
stored draft, the tape header, the missing change of chief executive twice, NBIS, the event card, the stale process).
Four sent the fixes of a review round back for another round.

**Where they clustered.** Eight of the 20 fall between 2026-10-25 and 2026-10-29 and five on 2026-11-17 and 11-18.
Both clusters follow the first contact of something new with the product: in October the first review by readers
other than the developer (four reviewer agents in user roles), in November the first real event the product could not
see (the chief executive of NVDA left on 2026-11-12). The increments derived from the model (the IDEF0 of Chapters 4
and 5, the component work of Chapters 8 and 9, the timing recorder of Chapter 10, the parallel lanes of Chapter 11, the
fallback of Chapter 12) drew no rejection. The rejected generations were about what the product should tell its
reader. That points at the needs of Chapter 3: the novice reader (N13) entered the model on 2026-11-21, after most of
these rejections.

**Assumptions promoted to requirements: 15.**

| When | Assumption made while building | Promoted to |
|---|---|---|
| Chapter 9 (2026-11-01), from the fixes of the four review rounds | A peer revenue 1,000 times off is a filing error; funds are not companies; a count over part of the filings must say so; monthly windows need a grid without gaps; a missing close comes from the quote; the expiries around the earnings day are the ones to fetch; a missing earnings date is a note | CR.2.1.3, CR.2.1.4, CR.2.1.5, CR.2.2.1, CR.2.2.2, CR.2.2.3, CR.2.3.2 (7) |
| Chapter 12 (2026-11-21) | A stored market answer may stand in for 72 hours | CR.2.4.4 (1) |
| Chapter 14 (2026-12-02), by the decision records 0003 to 0007 | The annual reports 20-F and 40-F count; a change of leader is read from item 5.02; the main number is a weighted index; events move it by 5 points at most; three outcomes add up to 100 %; the backtest line stands beside the number; the answer is said in everyday sentences written by rules | SR.1.2.6, SR.1.2.7, SR.1.4.6, SR.1.4.7, SR.1.4.8, SR.1.4.9, SR.1.6.6 (7) |

Seven of the 15 were promoted only in this chapter, between two weeks and six weeks after the code that holds them was
accepted. For those weeks the product did things no requirement asked for. The first eight were promoted within days.
The difference: the first eight came out of defects, which the process of Chapters 8 and 12 turned into requirements;
the last seven came out of new features asked for in a prompt, and no step of the process sent a new feature back
through the model before it was built.

**Assumptions still held as values in the code, with no requirement of their own:** the weights 35, 30, 30 and 5 %
(ADR 0004); the half life of 30 days, the limit of 120 days and the factor 1.5 for an open story (ADR 0005 and
`contracts/model-v1.json`); the limit of 550 days for a balance sheet share count (ADR 0007); the correlation of 0.3
for a peer; the horizon of one month to ten years. Each is stated where the reader meets it or in a decision record.

**Decisions by the developer on choices the assistant put: 12** (kind "decision" in the table).

**One generation rejected by the developer before it was built:** currency conversion for companies that report in
another currency (2026-11-28, "no conversion").

## The log

| No. | Time (UTC) | Chapter | Kind | Prompt, as typed | What it led to, and the review |
|---|---|---|---|---|---|
| 1 | 2026-10-06 21:49 | 3 | accepted and released | (text in the course report) | Team PR with the latest version (v0.9.0, PR #4, merged the same day); the demo film stays out of the team repository. |
| 2 | 2026-10-06 21:54 | 3 | sent back or defect reported | (text in the course report) | Developer's finding: 10 of 22 English narrative sentences passed the number check. Cause found: the verdicts had been stored under the rules of an older version. Led to v0.10.1 (9651e4d): stored narratives are checked again with the current rules. |
| 3 | 2026-10-06 22:01 | 3 | decision | (text in the course report) | Fixes A and B accepted (v0.10.0 d00eab6, v0.10.1 9651e4d; team PR #5 and #6). Standing rule set by the developer: the personal repository is updated with every team PR. |
| 4 | 2026-10-06 22:10 | 3 | generation asked for | (text in the course report) | A demonstration script for the team and a one-page explanation of the methods M1 to M4 (course material, no code). |
| 5 | 2026-10-07 03:13 | 3 | review by the developer | (text in the course report) | Developer runs the latest version locally. |
| 6 | 2026-10-07 15:42 | 3 | review by the developer | (text in the course report) | Developer runs the product locally. |
| 7 | 2026-10-09 17:15 | 3 | review by the developer | (text in the course report) | Developer runs the product locally. |
| 8 | 2026-10-18 23:09 | 4-5 | generation asked for | (text in the course report) | Chapters 4 and 5: IDEF0 A-0 and A0, system requirements document (SR.1 and 24 functional, 9 non-functional requirements) in Innoslate, report Sections 18 to 24. |
| 9 | 2026-10-19 00:33 | 4-5 | review by the developer | (text in the course report) | Developer asks for a summary of what was changed. |
| 10 | 2026-10-19 00:36 | 4-5 | question | (text in the course report) | The three attributes Correct, Feasible and Necessary of the Innoslate quality check are set by a person; the developer asks what they are. |
| 11 | 2026-10-19 00:38 | 4-5 | review by the developer | (text in the course report) | Developer asks for a checklist to go through the requirements one by one, and whether the report says so. |
| 12 | 2026-10-19 00:58 | 4-5 | sent back or defect reported | (text in the course report) | Defect found by the developer in use: the horizon had no limits (1 day, 999 days). Led to v0.10.2 (b870d81): horizons from one month to ten years, past deadlines blocked. The limits were the assistant's proposal; the developer accepted them on 2026-10-25. |
| 13 | 2026-10-25 20:01 | 6-7 | review by the developer | (text in the course report) | Commit, then a local run for the developer's review. |
| 14 | 2026-10-25 20:11 | 6-7 | sent back or defect reported | (text in the course report) | Defect found by the developer in review: a new claim kept the values of the claim before it, and BE was not read as a ticker. Led to v0.10.2 (63b2124). |
| 15 | 2026-10-25 20:27 | 6-7 | generation asked for | (text in the course report) | Chapters 6 and 7: flow trace (OA.17 to OA.21), 23 sub-functions, function hierarchy, N-squared diagram, 43 requirements, report Sections 25 to 30. |
| 16 | 2026-10-25 21:51 | 6-7 | accepted and released | (text in the course report) | Accepted after review: "checked, no problems". v0.10.2 pushed; team PR #7. |
| 17 | 2026-10-25 22:06 | 6-7 | review by the developer | (text in the course report) | Developer asks for an audit of the report against the rubric. Led to a revision of the Chapter 1 to 7 report. |
| 18 | 2026-10-26 02:25 | 6-7 | generation asked for | (text in the course report) | Direction for two versions: market structure (v0.11.0, 7284bff) and the catalyst register (v0.12.0, f1d179e). The developer's own assumption: news about a stock's growth points matters beside the classic parameters. (Sent three times.) |
| 19 | 2026-10-26 16:03 | 6-7 | sent back or defect reported | (text in the course report) | Defect met by the developer in the review run: a stored draft without the new field peer_tickers raised a validation error. Fixed before v0.11.0 was committed. (Sent three times.) |
| 20 | 2026-10-26 16:04 | 6-7 | review by the developer | (text in the course report) | Restart for the review. (Sent three times.) |
| 21 | 2026-10-26 16:15 | 6-7 | accepted and released | (text in the course report) | v0.11.0 accepted after review: "review done". Next version asked for: the catalyst register. (Sent three times.) |
| 22 | 2026-10-26 16:48 | 6-7 | sent back or defect reported | (text in the course report) | Developer could not follow the tape: on a day the stock fell, its own part read +3.8. Cause: the column heads stood one column to the left of their numbers. Led to v0.12.1 (a4f8fdc). |
| 23 | 2026-10-26 23:07 | 6-7 | review by the developer | (text in the course report) | Restart so that the developer can review the change. |
| 24 | 2026-10-26 23:33 | 6-7 | accepted and released | (text in the course report) | Accepted: "no problems, upload this version". v0.11.0 to v0.12.1 pushed; team PR #8. |
| 25 | 2026-10-26 23:43 | 6-7 | sent back or defect reported | (text in the course report) | The developer rejects the form of the page: one long page with every unit is too complex. Led to v0.13.0 (389eec2): one step per page. |
| 26 | 2026-10-28 20:10 | 6-7 | review by the developer | (text in the course report) | Restart and a list of what to review. |
| 27 | 2026-10-28 20:38 | 6-7 | accepted and released | (text in the course report) | v0.13.0 pushed; team PR #9. |
| 28 | 2026-10-28 21:27 | 8-9 | review by the developer | (text in the course report) | Review by four reviewer agents, each in one role (retail investor, professional investor, economist, passer-by), set up by the developer. They use the live product and report defects and scores. |
| 29 | 2026-10-28 22:15 | 8-9 | decision | (text in the course report) | Decision: two versions of defect fixes first, design questions later. First group of fixes: v0.13.1. |
| 30 | 2026-10-28 22:26 | 8-9 | sent back or defect reported | (text in the course report) | Second group of fixes, then the agents test every listed defect again and look for new ones. |
| 31 | 2026-10-28 23:22 | 8-9 | sent back or defect reported | (text in the course report) | All findings of round 2 go into v0.13.2, then another round. |
| 32 | 2026-10-29 00:09 | 8-9 | sent back or defect reported | (text in the course report) | Round 3 findings fixed, then tested again. |
| 33 | 2026-10-29 01:02 | 8-9 | question | (text in the course report) | Developer asks why every round finds new defects. Answer recorded in the transcript: most were old and reached only now; the fixes had been made where reported and not by class. |
| 34 | 2026-10-29 01:03 | 8-9 | sent back or defect reported | (text in the course report) | Round 4: each finding fixed as a class, with a test that scans every report page (tests/test_page_scan.py). v0.13.2 (in 389eec2). |
| 35 | 2026-10-29 02:09 | 8-9 | review by the developer | (text in the course report) | Health check of the latest version, then a restart for the developer. |
| 36 | 2026-11-01 16:49 | 8-9 | generation asked for | (text in the course report) | Chapters 8 and 9: subsystems C.1 to C.6, 22 components, system specification (23), component requirements of C.2 (16), report Sections 31 to 37 and the update of the older sections. |
| 37 | 2026-11-01 18:13 | 8-9 | review by the developer | (text in the course report) | Developer asks whether everything is changed and the rubric is met. |
| 38 | 2026-11-01 18:14 | 8-9 | generation asked for | (text in the course report) | Two figures added to the report. |
| 39 | 2026-11-04 16:48 | 8-9 | review by the developer | (text in the course report) | Local start. |
| 40 | 2026-11-04 16:50 | 8-9 | review by the developer | (text in the course report) | Local start. |
| 41 | 2026-11-10 22:19 | 8-9 | generation asked for | (text in the course report) | Milestone Check 2: v0.14.0 (23552c2, b70d9c4): A2 as one module with its ICOM signature, traceability table, API contract, tests named by requirement ID, CI workflow; and the walkthrough video with three speaker scripts. |
| 42 | 2026-11-15 18:44 | 10 | generation asked for | (text in the course report) | Chapter 10: scenarios SC.1 and SC.2 in Innoslate, v0.15.0 (36a3147) timing recorder, 30 measured live runs, report Sections 38 to 45. |
| 43 | 2026-11-16 00:23 | 10 | review by the developer | (text in the course report) | Developer asks whether the Chapter 1 to 10 report meets every item of the rubric. |
| 44 | 2026-11-16 01:09 | 10 | generation asked for | (text in the course report) | Developer asks for a design that a reader without knowledge of stocks can use. The assistant proposes; nothing is built before the answers below. |
| 45 | 2026-11-16 01:29 | 10 | decision | (text in the course report) | Decisions: the simple view is the default, the expert view stays, the style stays, Chinese and English side by side. |
| 46 | 2026-11-16 01:39 | 10 | decision | (text in the course report) | Decision: percentages everywhere; the other proposals accepted. Led to v0.16.0 (b1ea4ce). |
| 47 | 2026-11-16 01:59 | 10 | review by the developer | (text in the course report) | Review by five reviewer agents under the rules of the earlier rounds. |
| 48 | 2026-11-16 02:26 | 10 | decision | (text in the course report) | Decision: option one of the fixes proposed. Led to v0.16.1 (c906de4). |
| 49 | 2026-11-17 16:45 | 10 | review by the developer | (text in the course report) | Local run for review. |
| 50 | 2026-11-17 16:50 | 10 | sent back or defect reported | (text in the course report) | Developer's finding: the departure of NVDA's chief executive does not show in the product. Asks whether a causal loop diagram for each company is feasible. Not built; led to v0.20.0 below. |
| 51 | 2026-11-17 16:53 | 10 | sent back or defect reported | (text in the course report) | The developer rejects the headline: a range as wide as NVDA's has no value as a reference. Led to v0.17.0 (65548e1). |
| 52 | 2026-11-17 16:54 | 10 | decision | (text in the course report) | Decision: the main number comes from the two market methods (the second of two proposals). |
| 53 | 2026-11-17 17:33 | 10 | sent back or defect reported | (text in the course report) | The developer rejects "not part of the main number" for the history and the peer rate: they join with a small weight, and a backtest is added. Led to the backtest (2fb42aa) and v0.18.0 (9100696). |
| 54 | 2026-11-17 22:10 | 10 | decision | (text in the course report) | Decision: the weights may move toward the backtest. Led to v0.18.1 (b73c1a2): the history holds 30 %. |
| 55 | 2026-11-17 23:02 | 10 | question | (text in the course report) | Developer asks how the share of each method in the index is set. |
| 56 | 2026-11-17 23:03 | 10 | question | (text in the course report) | Developer asks for the reasons behind the three weights. |
| 57 | 2026-11-17 23:04 | 10 | question | (text in the course report) | Developer asks whether these weights fit the backtest best. They do not: the answer and the reason for stopping short are in docs/method-backtest.md. |
| 58 | 2026-11-17 23:05 | 10 | sent back or defect reported | (text in the course report) | The developer rejects the plain simple view: more motion, less small print. Led to v0.19.0 (a199466). |
| 59 | 2026-11-17 23:54 | 10 | sent back or defect reported | (text in the course report) | Developer's finding: the event page does not hold the dismissal. Cause: the register is written only on request and had no kind for a change of leader. Led to v0.20.0 (f889a44). |
| 60 | 2026-11-17 23:56 | 10 | question | (text in the course report) | The key of the hosted model had expired. |
| 61 | 2026-11-17 23:58 | 10 | decision | (text in the course report) | Key replaced by the developer; after a successful check the three proposed steps go ahead. |
| 62 | 2026-11-18 22:48 | 10 | generation asked for | (text in the course report) | First wording of the next prompt. |
| 63 | 2026-11-18 22:50 | 10 | generation asked for | (text in the course report) | Direction: the model picks the important news of the catalyst page and they enter the number as an index; the page gets simpler. Led to v0.21.0 (a080c92). The assistant proposed that the model gives a score and code converts it by a fixed rule with a limit of 5 points; accepted. |
| 64 | 2026-11-18 23:15 | 10 | generation asked for | (text in the course report) | Direction: animation and style of the page with Google Stitch. Led to v0.22.0 (7a06913). |
| 65 | 2026-11-18 23:27 | 10 | review by the developer | (text in the course report) | Stitch configured by the developer; the task goes on. |
| 66 | 2026-11-21 23:13 | 11-12 | generation asked for | (text in the course report) | Pasted text on what an investor should know (five fields). Input to v0.23.0. |
| 67 | 2026-11-21 23:17 | 11-12 | sent back or defect reported | (text in the course report) | The developer finds the threshold of the expert view too high and widens the goal to every retail investor: know what the probability means and why to invest. Led to v0.23.0 (b557367) and to need N13. |
| 68 | 2026-11-21 23:21 | 11-12 | decision | (text in the course report) | Decisions on three proposals: 1 removed, 2 adopted, 3 yes. |
| 69 | 2026-11-21 23:25 | 11-12 | decision | (text in the course report) | Decision: the card "if you buy today and hold until the deadline" is open by default. |
| 70 | 2026-11-22 00:42 | 11-12 | accepted and released | (text in the course report) | v0.23.0 pushed. Direction for Chapters 11 and 12: trade study D.1 and v0.24.0 (982ab78), risk assessment and v0.25.0 (cd46b96), report Sections 46 to 55. |
| 71 | 2026-11-22 01:36 | 11-12 | decision | (text in the course report) | Decision: the proposed importance tiers, hours and scale ends are agreed. The risk ratings are left to the assistant ("you decide"). No person rated the risks; see the gaps below. |
| 72 | 2026-11-22 03:09 | 11-12 | review by the developer | (text in the course report) | Local run for the developer's review. |
| 73 | 2026-11-22 03:14 | 11-12 | sent back or defect reported | (text in the course report) | The developer rejects the wording: the small print and the three title lines read as written by a model; each card should also say its point in everyday words. Led to v0.26.0 (12059ff). |
| 74 | 2026-11-22 03:42 | 11-12 | generation asked for | (text in the course report) | Direction: the English text first, for the judges of the final demonstration. |
| 75 | 2026-11-24 16:37 | 11-12 | accepted and released | (text in the course report) | Commit of v0.26.0, then a local run for review. |
| 76 | 2026-11-27 23:57 | 11-12 | question | (text in the course report) | Developer asks whether this version is easy to demonstrate. |
| 77 | 2026-11-27 23:58 | 11-12 | review by the developer | (text in the course report) | Live demonstration, English page; the big news card is checked against the use case first. |
| 78 | 2026-11-28 00:03 | 11-12 | review by the developer | (text in the course report) | Local run for the developer's review. |
| 79 | 2026-11-28 00:16 | 11-12 | generation asked for | (text in the course report) | The English text of every page revised with the humanizer skill. |
| 80 | 2026-11-28 19:52 | 11-12 | sent back or defect reported | (text in the course report) | Developer's finding: NBIS and ANT cannot be run. Cause: only the annual report 10-K was read; ANT has filed no financial report. |
| 81 | 2026-11-28 19:54 | 11-12 | generation asked for | (text in the course report) | Direction: fix the class of NBIS. Led to v0.27.0 (a48a5ef): annual reports 20-F and 40-F. |
| 82 | 2026-11-28 20:14 | 11-12 | decision | (text in the course report) | Decision: no currency conversion. A company that reports in another currency stays without an answer. The demonstration uses this version. |
| 83 | 2026-11-30 00:00 | 13-14 | question | (text in the course report) | Developer asks whether GitHub holds the latest version (v0.27.0 pushed, team PR #14). |
| 84 | 2026-11-30 05:49 | 13-14 | sent back or defect reported | (text in the course report) | Developer's finding while rehearsing: the two big news cards both show a fall, the departure and the return. Cause: the card measures the two days around the first headline, and it does not tell a departure from a return. Not fixed; recorded as defect ID.9 in docs/integration.md. |
| 85 | 2026-11-30 05:51 | 13-14 | question | (text in the course report) | Developer asks why the return is not in the number. The register was last written on 2026-11-18. |
| 86 | 2026-11-30 05:55 | 13-14 | sent back or defect reported | (text in the course report) | Error met by the developer on UPDATE. Cause: the page process had run since 2026-11-24 and reloaded a changed module, so two versions of one class lived in it. Cured by a restart; recorded as defect ID.10. |
| 87 | 2026-11-30 15:54 | 13-14 | review by the developer | (text in the course report) | Local run. |
| 88 | 2026-11-30 16:35 | 13-14 | review by the developer | (text in the course report) | Local run again. |
| 89 | 2026-12-02 23:24 | 13-14 | generation asked for | (text in the course report) | Chapters 13 and 14: this log, the consolidated traceability, the integration record, the verification plan and results, the handover package, the model updated to as built, report Sections 56 onward. |

## Counts made by the script

- Typed prompts in the transcripts: 142, from 2026-10-06 to 2026-12-03, in 10 sessions. Sent again unchanged within the hour and counted once: 12.
- In the table: 89. generation asked for 17, review by the developer 24, decision 12, sent back or defect reported 20, question 9, accepted and released 7.
- By chapter: Chapter 3: 7, Chapter 4-5: 5, Chapter 6-7: 15, Chapter 8-9: 14, Chapter 10: 24, Chapter 11-12: 17, Chapter 13-14: 7.
- Left out: 41. 5 about demonstration film and its music (course presentation material); 24 about presentation scripts, poster, peer review forms and the Milestone 2 voice recordings; 3 about a reply to an e-mail; 9 about logins, uploads to Drive and file locations.
