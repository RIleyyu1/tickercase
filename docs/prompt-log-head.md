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

