# TickerCase

**Write one sentence about a stock, such as "NVDA will hit $300 in 3 years", and get a probability range you can trace.** Four independent methods are computed from free public data, every number carries its source and time, and an optional AI narrative has each of its numbers checked against the facts it cites.

![Step 2 of 3: the key inputs with their sources, more inputs folded, confirm and run](docs/screenshots/console.jpg)

![Report page 1 of 7, Answer: step keys, the claim and the probability range](docs/screenshots/report-kline.jpg)

![Report page 3 of 7, Market: the last 20 days split into market, peers and own, and why the probability moved](docs/screenshots/report-probability.jpg)

## What it does

- **Reads the claim.** Fixed rules (no AI) pick out the ticker, target price and time frame, and whether the claim means touching the price before the deadline ("hit", "冲到") or closing above it on the date. Public data fills in the price, share count and financials. Every value shows where it came from, and the user confirms the exact inputs, which are tied to a SHA-256 fingerprint.
- **Computes the probability in code.** M1 uses the option market's implied volatility (Black-Scholes N(d2), and the first-passage formula for touch claims), M2 the same formulas with historical volatility, M3 the share of similar-size US companies that grew as fast as the claim needs (SEC XBRL frames), and M4 this stock's own past windows of the same length. The headline is the range of the usable methods, and disagreements between them are explained.
- **Shows the evidence.** Ten data sources (Yahoo option chains and prices, the 10-year Treasury yield, SEC filings and XBRL facts, peer base rates, Form 4 insider trades, Polymarket, CNN Fear & Greed, the market structure: SPY, QQQ, IWM, VIX and a peer basket, and news: headlines, 8-K press releases and the earnings date), a K-line, a layered plain-language report, an event-scenario calculator and a fundamentals check (an evidence-as-of verdict with recheck conditions).
- **Checks the AI.** The optional narrative (Claude) sees only a numbered fact table. A verifier checks every number in every sentence against the facts it cites, and a narrative already written for the same facts is reused. Measured cost: about $0.06 per narrative.
- **Separates the market from the stock.** The last 20 trading days are split into the part that came with the market, the part that came with similar stocks and the stock's own part, day by day with the SEC filings of each day; when the same claim is run again, the page shows why the probability moved (price parts, volatility, time, rate).
- **Tracks what the price is waiting for.** A catalyst register per stock (a product launch, a deal, an approval): Claude proposes catalysts and their dated history from 8-K press releases and headlines, code checks every citation, date and number, you confirm, and each event shows how the stock reacted. Dated catalysts feed the event scenario.
- **One step per page.** Three input steps (claim, check, run) and seven report pages (answer, methods, market, events, fundamentals, narrative, data), each answering one question, with explanations folded under ⓘ.
- **Reproducible.** Live, record, replay and synthetic data modes, exact `Decimal` arithmetic, and 489 offline tests.

Chinese and English interface. Research use only; not investment advice.

**Tech:** Python, Streamlit (a custom console interface: CSS and HTML units, K-line chart in an iframe), Pydantic, FastAPI, pandas and Altair, the Anthropic API, pytest. Data: SEC EDGAR and XBRL, Yahoo Finance, Polymarket, CNN Fear & Greed. All free; SEC needs only a contact email.

**Background:** course project for SYSEN 5151, Team 12. The team's operational concept defines the use case (UC.1 "Evaluate a Stock Claim"). The TickerCase application in this repository, from the first commit to the current version, was built by [@RIleyyu1](https://github.com/RIleyyu1) with Claude Code as an AI pair programmer; the commit history records this. The team repository [Yunynl/Sysen5151_t12](https://github.com/Yunynl/Sysen5151_t12) carries the same code under `tickercase-oracle/`.

To run it, see [Quick start](#quick-start). The sections below describe each version and the details.

## Scope since v0.5

TickerCase is a stock-only take on [komako-workshop/digital-oracle](https://github.com/komako-workshop/digital-oracle): the headline answer to a claim such as "RKLB reaches $300 within 3 years" or "RKLB spikes to $200" is a probability range computed by independent methods and cross-checked, with every number traced to a source. The original evidence-as-of verdict (OA.13) is kept as a secondary view. The Team 12 course documents still describe the earlier scope (a verdict without price prediction) and need revising.

## Probability and cross-checks (v0.5)

| Method | What it measures | Source |
| --- | --- | --- |
| M1 option market | risk-neutral P(price at the target date ≥ target) from the implied volatility at the target strike of the expiry nearest the target date (Black-Scholes N(d2)); also the probability of touching the target before the date | Yahoo option chains (session crumb), 10-year Treasury yield (^TNX) |
| M2 statistical model | the same formula with the stock's historical volatility | daily prices |
| M3 base rate | share of US companies of similar size (0.5x–2x, widened to 0.25x–4x below 30 companies) whose revenue or net income grew at least as fast as the claim needs over the same number of years | SEC XBRL frames (all filers); survivors only, so optimistic |
| M4 own history | share of past windows of the same length in which this stock rose enough | monthly closes; used in the range only when the history holds ≥ 4 non-overlapping windows |

The range is [min, max] of the usable methods; the tier follows the middle estimate (<5% lottery, 5–20% unlikely, 20–50% possible, >50% likely). Where methods disagree, the page says which is higher and what each measures. Context layers: insider Form 4 transactions split by code (only P purchases and S sales are trades by choice; grants, exercises and tax withholding are not selling), Polymarket contracts on the ticker, CNN Fear & Greed, S&P 500 and Nasdaq-100 returns over the same length. The page shows each data step as it runs and which ones failed. A live RKLB run fetches all eleven steps in about 12 seconds.

## Integrated, verified and handed over (v0.28.0)

The last increment of the course (Lab Manual Chapters 13 and 14) put the parts together on a new checkout, checked every interface, and wrote down what a reader outside the team needs.

- **Records.** [docs/traceability.md](docs/traceability.md): one table from need to requirement, function, module and test (83 requirements, every source file in a row). [docs/prompt-log.md](docs/prompt-log.md): every prompt typed to the coding assistant since 2026-10-06, with what it led to and the review; the earlier days are a stated gap. [docs/supplied-elements.md](docs/supplied-elements.md): every outside service and package with its pinned version and the terms read. [docs/decisions/](docs/decisions/README.md): eight records of where the build left the model.
- **Integration.** [docs/integration.md](docs/integration.md): the sequence, what was confirmed at each interface, and eleven defects with their root causes. The boundary with the language model has a written contract now, [contracts/model-v1.json](contracts/model-v1.json).
- **Verification.** [docs/verification.md](docs/verification.md): eight requirements, criteria written before the runs, results, and two non-conformances. Thirty live runs: 19.6 s on average, 21.6 s at most.
- **Corrected.** The narrative checker accepted some wrong numbers (179.0 % passed where the fact is 17.9 %); a written number now matches a fact as it is or as a share in percent, within the rounding of its last digit. The page starts on the data source of the setting `TICKERCASE_SEC_MODE`, so the sample data can be used on the one path. Versions are pinned in `requirements.lock`.
- **Handover.** [docs/handover.md](docs/handover.md): install, operate, the data it depends on, known limits (with the conditions under which the language model is not to be trusted), support and retirement. [docs/demo-script.md](docs/demo-script.md): the grader's sequence, played by `python scripts/demo_run.py primary --mode synthetic`.
- Open: with the market source away and no stored answer the one path gives no answer; the big news card does not tell a departure from a return.

## Companies that file from abroad (v0.27.0)

A claim about NBIS, ARM, TSM or BABA now gets an answer. These companies file the annual report 20-F or 40-F with the SEC, and the product used to read only the 10-K and 10-Q.

- **Annual reports 20-F and 40-F**: their yearly figures are read, in the `us-gaap` or the `ifrs-full` taxonomy, and 6-K and 20-F appear in the filing list. The next annual report is the recheck condition for a company that files once a year.
- **Share count**: when the cover page gives none, the count on the balance sheet is used, and a count older than 550 days is refused. A cover page count that breaks from the company's own history is replaced by the balance sheet count.
- **Depositary shares**: when one listed share stands for several ordinary shares, the figures per share are restated with the count of listed shares from the market source (`OptionsSnapshot.listed_shares`).
- **Still without an answer**: a company that reports in another currency than the US dollar (ASML, SPOT), a company with no usable share count in the SEC data (SHOP), and a company that has filed no financial report yet. The page says which input is missing.
- **Tests**: `tests/test_foreign_issuers.py`; the offline suite holds 459 tests.

## Said as a person would say it (v0.26.0)

The words of the one path were rewritten in both languages, and every card now opens with one everyday sentence.

- **The start page**: three cards say what happens (tell us what you heard, we go through the data, you see the odds). The key reads "See the odds".
- **In plain words**: the details of each card (the chips of the answer screen, the big news card, and every card under the three questions) begin with one sentence that says what the figures come to, for example "Buying at today's price is paying 14 years of its revenue up front." The exact figures and the limits of each number stay below it.
- **Written by rules**: each sentence is chosen by code from the same numbers as the card (`Reason.plain`, `Chip.plain`, `EventCard.plain` in `plain.py`), by the same three bands as the sign of the card. No model writes one.
- **The disclaimer** keeps its meaning: "This number is a likelihood worked out from public data. It gives no advice to buy or sell."

## When the market source does not answer (v0.25.0)

The risk assessment of Lab Manual Chapter 12 (`docs/risks.md`) put one risk in the red area: the market data source changes, slows or blocks the product, and three of the four methods lose their inputs (R.2). The product now contains that failure.

- **Fallback.** Every good answer of the market source is kept (`data/snapshots/last_good`). When the source does not answer, the last good answer to the same request is used, and the answer page says, before the number, which source was away and how many hours old its figures are. The case record keeps it (`stale_sources`).
- **Guardrail on the fallback.** A stored answer older than 72 hours (`TICKERCASE_FALLBACK_HOURS`, 0 switches the fallback off) is refused, and so is a stored file that is damaged, dated in the future or written for another request. An old price must never pass for today's.
- **Tests of the failure path** (`tests/test_fallback.py`, 22 tests): the source refuses every request and the case gives the same number and says the data is 20 hours old; past the limit the market steps are reported as failed; six kinds of damaged or planted file are not served; a wrong request is never hidden by a stored answer.
- Not covered: a change of the response format that still parses (the step fails as before), and a stock asked for the first time during an outage.
- `docs/risks.md` is the product risk register: five system-level risks from the interactions of the architecture model, six risks of an AI-enabled product, the scales, and what the product does about each one.

## Two lanes: the SEC and the market sources are asked side by side (v0.24.0)

A trade study (Lab Manual Chapter 11) settled how A2 asks its sources. Three alternatives were measured with 10 live runs each on 2026-11-21:

| Alternative | RUN to the report, mean | Range |
|---|---|---|
| AL.1 Sequential (the product until now) | 27.3 s | 26.7 to 28.3 s |
| AL.2 Parallel by source | 19.6 s | 18.6 to 25.7 s |
| AL.3 Parallel, half the spacing to the market source | 16.7 s | 15.0 to 24.9 s |

AL.2 was selected by a swing weight matrix over five criteria (time, standing with the market source, completion when a source is down, the same record on replay, life cycle cost) and is the default. The decision, the criteria, the measures, the sources checked and what the other two would have required are in `docs/decisions/0001-acquisition-mode.md`; the judgments and figures are in `docs/decisions/0001-inputs.json` and `python scripts/trade_study.py` recomputes every table.

- `TICKERCASE_ACQUISITION=sequential` brings the old order back. Both modes must write the same case (`tests/test_acquisition_mode.py`).
- Each source keeps its own fetcher and its own request spacing, so no source is asked faster than before.
- A failure in one lane is counted against that lane's step only, and the page is told of progress from the calling thread only.
- Not done: `scripts/timing_report.py` adds the waits of the two lanes together, so its "own work" figure is wrong for a parallel run; A4 still sends its 14 follow-up requests after A2.

## One path: what the number means, and why (v0.23.0)

The goal of the project grew: a reader should leave knowing what the probability means and what the claim rests on, in place of "I like this sector". The audience is every retail investor, so the page for novices stays the only way in.

- **One path.** The switch between a simple and an expert view is gone. Everyone opens on one sentence and one answer; the pages of the console are the full evidence behind a row of cards (the key "Full evidence"), and one key leads back to the answer.
- **What the number means** (`outcomes.py`). Under the answer, one bar divided by three outcomes that add up to 100 %: the claim comes true; it does not, and the price ends at or above today's; it does not, and the price ends below today's. Each price method splits its own result three ways (closed forms for the two lognormal methods, counted windows for the stock's own past) and the splits are joined with the weights of the main number. A path that reached the target and fell back below today's price belongs to the first outcome.
- **Three questions**, each a row of cards with one number and one line:
  1. *What does today's price already count on?* Today's multiple of yearly revenue (or profit), the growth the target needs at that multiple, how often companies of this size grew that fast, and how fast this one grew.
  2. *How much of what it earns is left for its owners?* Profit per 100 dollars sold, free cash flow, what goes to research and equipment, and the change in the number of shares over a year. All from the company's annual reports to the SEC (four more XBRL series are read: operating cash flow, capital spending, research and development, share-based pay). A card is left out when the company did not report the figure.
  3. *How was the number worked out?* The method cards the page had before.
- Limits: the outcomes are a model output under the assumptions of the methods, without dividends or taxes, and a case stored before this version shows no bar (its history holds no down windows). The cards of question 2 describe one fiscal year. The fundamentals page of the console does not show the cash-flow figures yet; the card's details hold the amounts and the fiscal year.
- Later versions: who the company competes with, the few numbers that drive its business, a self-check of which of these the reader can answer, and a one-page statement of the reader's own reasons.

## One machine (v0.22.0)

The simple view was drawn again in Google Stitch: a base screen of the answer page and three directions (quiet instrument, control panel, printout; the screens are in `docs/design/stitch`). The control panel was chosen and written into the existing style sheet by hand. Stitch's markup, fonts and invented figures were not taken; only the look was.

- **Bridge.** The name is a brass plate with two studs, and three lamps come on one after the other.
- **Screen.** The bezel has four screws. The main number is larger (up to 136 px), the marker is a white needle with two arrowheads that settles after it slides, and each method's label is a small box.
- **Reasons.** A card is a meter module: a stamped plate (for, against, neutral) that lands after the card, and a segmented gauge for its share of the index that fills in steps. The big-news card has an amber edge.
- **Keys.** On the simple pages a key stands on a visible side and travels 4 px when pressed (`SKIN` in `ui/simple.py`, added by `app.py` on these pages only; the console keeps its keys).
- Everything is CSS. A reader who asked the system for less motion gets none of it, and every element rests in its final state.

## Events in the main number (v0.21.0)

Until v0.20 the events were shown beside the number. Now the scored events of the catalyst register move it, by a bounded amount.

- **Claude picks and scores, code converts.** For each event Claude gives a direction (up or down for the share price) and a strength (1 minor, 2 material, 3 changes the outlook). It gives no probability. Code checks the sources as before and converts by one fixed rule (`src/tickercase/event_tilt.py`): points = direction × strength × 1 point × 0.5^(days/30), times 1.5 when the story is still open and not dated after the deadline.
- **Limits.** One catalyst counts once, by its largest event. Only the five largest count. Their sum is at most ±5 points and never more than half of the way from the index to 0 % or 100 %. Events older than 120 days are left out.
- **Both numbers stay on the page.** The weighted index of the methods is kept (`OracleSummary.base`); the main number is the index plus the events ("index 46.7% → main number 43.7%"). The backtest line refers to the index. The event part has no backtest: there is no archive of past news to replay.
- **One key on the event page.** UPDATE reads the news and filings, makes the two Claude calls, and writes what passes the checks into the register; a finding about one event leaves out that event, a finding about the catalyst leaves out the catalyst, and both are listed. The model is told what the free detector of v0.20 found, so a change at the top is not left out. The full register and its timelines are folded under one line; a catalyst can be removed there, and the number follows.
- **Simple view.** A chip "Recent events 47% → 44%" beside the answer; the big-news card says "in the number" once the register holds the event.

A register written before v0.21.0 carries no scores: its events count for nothing until UPDATE is pressed.

## A change at the top is seen (v0.20.0)

NVDA's chief executive left on 2026-11-12 and the page said nothing: the catalyst register is written by Claude only when the SCAN key is pressed, it was last updated in October, and its definition of a catalyst had no place for a change of leader.

- **A kind of catalyst.** `leadership` joins the kinds, and both prompts name a change of the chief executive or another top leader (departure, removal, interim appointment, search, successor). Prompt version 2.
- **Found by code on every run, at no cost** (`major_events.py`). A company reports such a change in an 8-K under item 5.02. A 5.02 filing of the last 45 days, with at least three headlines that name a top role next to a word of change, is a strong event; its day is the first report, and the stock's move over two days is measured as for any catalyst event. A 5.02 filing without such headlines is only listed on the event page (the item also covers directors and pay plans, and the code does not read the text).
- **Said in both views.** The event page says what was found and whether the register holds it ("the register was last updated on 2026-10-28 and does not hold it; press SCAN"). The simple view shows a card above the reasons: the event, the move, and under "details" the sources and the sentence that this event does not change the number directly: the methods read prices, and the option prices and swings since then hold what the market thinks of it.
- Limits: headlines of 30 days in English; the role comes from the headlines, not from the filing; only leadership changes are looked for.

## A simple view that moves (v0.19.0)

The simple view was plain: a number, three paragraphs and a list. It now shows the same facts as a picture, and the small print opens on request.

- **The answer arrives.** The screen flickers on, the verdict is uncovered, the main number counts up from zero while its marker slides along the bar. One dot per method drops onto the bar where that method stands, sized by its share, and a spark flies from each dot to the marker: the weighted average, drawn instead of described.
- **Three chips replace three paragraphs.** "In the past it really happened: about 56%" (a diamond on the bar marks the place), "Still there on the last day: about 15%" and "3 methods, weighted". Each opens in place and shows the full sentence it replaced.
- **Reasons are cards.** A title, one large number, one short line and the share of the main number as a bar; the full sentence and the limit of the number open under "details". The numbers shown for context are smaller cards below.
- **Nothing was removed.** Every limit the page stated before is still in the page, one tap away. The page takes no script: all of it is CSS, and a reader who asked the system for less motion gets the finished page without the animation.
- A note for whoever edits the style sheet: Streamlit drops a whole style block that holds an angle bracket, so the one in the counter's property is written as a CSS escape.

## One index, checked against the past (v0.18.0, weights of v0.18.1)

v0.17.0 took the stock's own history and the peer rate out of the main number. Since v0.18.0 they are in it with a weight, and the main number is one figure.

- **The main number is a weighted index.** `oracle.METHOD_WEIGHTS`: option prices (M1) 35 %, the stock's own volatility (M2) 30 %, the stock's own history (M4) 30 %, the peer base rate (M3) 5 %. A method that could not be computed, or that does not measure the question (M3 for "reaches on any day", M4 with fewer than four separate periods), drops out and the others share its weight in proportion. NVDA to $300 in three years: options 35 % at 37 %, volatility 36 % at 32 %, history 75 % at 32 %, index **48 %**.
- **The spread stays visible.** `oracle.spread_low` and `spread_high` are the lowest and the highest of the methods in the index; the simple view draws them as a faint band behind the marker and the console lights them on the ruler. Each reason shows its share.
- **A line from the backtest.** `scripts/backtest_methods.py --export` replays the index on 49,332 past cases and writes `src/tickercase/calibration.json`; the page reads it and says "when this index said 48 %, the claim came true about 55 % of the time", with what the backtest leaves out (survivors only; no past option prices, so the volatility method stands in for them). The main number itself is not shifted by it. Bins with fewer than 1,000 cases are not used, and outside the bins the line is not shown.
- **The weights follow the backtest part of the way (v0.18.1).** v0.18.0 gave the history 15 %. In the backtest the index scored best with the history near a half, and ran less low as its share rose; v0.18.1 moves it to 30 %, which takes most of that gain (see `docs/method-backtest.md`). It stays under a third because the backtest holds survivors only and no stock with a past as extreme as the ones this method misjudges most. After a change of the weights, run the script with `--export` again so that the line on the page describes the index as it is.

## A main number you can use (v0.17.0)

Until now the headline was the lowest to the highest of every method. For a stock with an exceptional past that range was too wide to mean anything: NVDA to $300 in three years read "35% to 75%", because the stock's own history (75%) sat far from what the market prices in (35%).

- **The headline is the two market-based methods**, M1 (option prices) and M2 (the stock's own volatility). They ask the same question of independent data, so the range is narrow when they agree: the same claim now reads "Unlikely: roughly 34% to 36%".
- **The stock's own history (M4) and the peer base rate (M3) are context.** They are shown, with their numbers, under "For context (not part of the main number)", and each says why: the history is what happens if the stock repeats its own past, which is optimistic for a stock that is asked about because it rose; the peer rate is about the business, not the price.
- When neither market method can be computed, the older rule applies and the page says so. Cases stored before keep the range they were saved with.
- Each case records which methods made its headline (`oracle.counted`), and the console, the report text and the simple view read that one list.
- Also from the second review round: a date written out ("2028-11-13") is the deadline as written, not the end of its year; a target that is not a number is named as that; "doubles" follows the new stock when the stock is changed on the confirmation page.

## One story in both views (v0.16.1)

Five reviewers (retail investor, professional, economist, and two readers new to stocks, one Chinese and one English) used v0.16.0. What they found, fixed by class:

- **One set of words.** `src/tickercase/tiers.py` holds the five words for a range; the console, the report text and the simple view all use it. The older four tiers ("lottery-ticket odds" and the rest) are gone, and a stored case reads by today's rule.
- **The simple view counts what the console counts.** The number of methods in "why a range" and the "on the last day" range now follow the console's rule (a method shown only for context is not counted).
- **Limits are kept.** Each reason from a method carries the limit the console states: overlapping periods, option prices include a charge for risk, only surviving companies are counted.
- **Plain messages.** An unknown company, a sentence about a fall, or a missing price or date each get one plain line; the console's log lines no longer show in the simple view, and a new sentence carries nothing over from the one before.
- **The reader.** "一千二", "rise another 5%" are read; "跌到 200" / "falls to 200" is recognised as a fall and not turned into "at or above 200".
- **Numbers.** A price already above the target is said as that, not as "needs to rise -16%"; 99.6% is no longer written ">99.9%"; a needed rise above 100% is not capped.

## Simple view (v0.16.0)

The page now opens on a view for a reader who does not follow stocks. The console with its three input steps and seven report pages is still there, one key away.

- **One sentence, one confirmation, one answer.** The start page says what the site does and takes one sentence. The next page says the claim back in one line ("NVIDIA (NVDA) trades at 300 USD or higher on at least one day before 2029-11-13") and asks only whether that is right; the four underlined parts can be changed. The answer page gives one of five words (very unlikely, unlikely, possible but uncertain, likely, very likely) with the percentage range, a 0 to 100 % bar, up to four reasons marked for or against, the assumptions made for the reader, and a line that this is not advice.
- **Written by rules.** `src/tickercase/plain.py` builds every sentence from numbers the case already holds (the range, the method estimates, the two base rates, the growth check); no model writes them. `src/tickercase/ui/simple.py` holds the markup.
- **The wait in plain words.** The fourteen data steps show as five lines ("Reading the company's filings", ...).
- **Switching.** The Simple / Expert key is on every page; "See the detailed report (7 pages)" opens the console on the same case. `TICKERCASE_UI=expert` makes the console the default. Chinese and English as before.
- Screens: [docs/design/](docs/design/).

## Measured behavior (v0.15.0)

The product can now time itself at the boundaries of the model's sequence diagram (SYSEN 5151 Lab Manual, Chapter 10.4):

- **Timeline recorder.** `src/tickercase/timing.py` records an entry and an exit time each time a run enters and leaves a participant: the subsystems C.1 to C.6, the components of C.2 (A2.1 to A2.4), every request to an outside service (named by host) and every request spacing wait of the fetcher. It is off unless `TICKERCASE_TIMING_DIR` names a folder; with it on, each call of the service writes one JSON file of spans. Pages and numbers are unchanged.
- **Measurement runs.** `python scripts/measure_runs.py --runs 30` plays the user on the real page in a headless Chrome (type the claim, READ, CONFIRM, RUN) and keeps the times of the user's side. `TICKERCASE_TIMING_COLD=1` gives every browser session its own service, so each run starts with no response held in memory. `python scripts/timing_report.py <folder>` joins the two sides into `stages.csv` and `summary.json`.
- **What 30 live runs showed** (NVDA, 2026-11-15, [docs/measured-behavior.md](docs/measured-behavior.md)): 28.3 s on average from RUN to the report, 21.1 s of it in A2. 60 % of a case is the wait the fetcher inserts between requests (0.2 s for SEC EDGAR, 0.5 s for Yahoo Finance), 38 % is spent inside the outside services, 2 % is TickerCase's own work. The acquisition is over the 20 s budget of CR.2.0.1 in every run; the three clients still ask one after another.

## Model to code (v0.14.0)

The code now names the systems model it was built from (Innoslate project 650). The function worked through in full is A2 Acquire Dated Evidence, performed by C.2 Evidence Acquisition Subsystem:

- **One module per function.** `src/tickercase/acquisition.py` is A2. Its docstring carries the function ID, and the signature of `acquire_dated_evidence` is the ICOM of the A2 box: the inputs and controls are the parameters (confirmed claim, source evidence, provider access terms, data mode setting) and the outputs are the result (evidence query, evidence set, source error records). A2.1 to A2.5 are one function or class each. The case workflow in `service.py` calls it; the pages and the numbers are unchanged.
- **Traceability.** [docs/traceability.md](docs/traceability.md) lists function ID, module path, requirement ID and test name; [docs/route-table.md](docs/route-table.md) maps each entry point (page key, API route, command) to the step of use case UC.1 it serves.
- **Contract.** [contracts/api-v1.yaml](contracts/api-v1.yaml) has one operation per internal flow of the A2 diagram (`POST /evidence/filings`, `/evidence/market`, `/evidence/context`) and `POST /evidence` for the whole function. A test checks every `operationId` against the running API.
- **Tests named by requirement ID.** `tests/test_functional_requirements.py` has one test per requirement (`test_SR_1_2_1_…`, `test_CR_2_5_1_…`); `.github/workflows/tests.yml` runs it and the whole offline suite on every push.
- The insider summary now carries the URL and capture time of the filing list it was read from (found by the SR.1.2.1 test). `TICKERCASE_TODAY=YYYY-MM-DD` fixes the evaluation day of the page, so a synthetic or replayed case gives the same pages on any day.

## Consistent numbers and plain wording (v0.13.2)

The second group of bugs from the same review:

- **One time base for the share count.** A target share count derived as current shares × (1 + rate)^horizon is now checked (E3) on that rate. E3 used to measure it from the reported share date over a longer span, so the default trend looked lower than itself (7.36% shown as 6.82%), and for short claims the default was judged contrary and pulled the verdict down.
- **One required growth.** When the base is the reported fiscal year, the calculation runs the growth from that year's end, as E1 and the sensitivity table do (one RKLB claim showed 61.65% in one place and 45.75% in two others). The sensitivity table says that its columns count from today and how many years the base adds.
- **One deadline rule.** Whole-year horizons are calendar years ("2 years" from 2026-10-28 ended on 2028-10-27 while "3 years" ended on 2029-10-28).
- **Method texts that match the numbers.** M1 names the strike whose volatility it used (the highest listed one when none is listed at the target); M4 gives both counts, ending above and reaching at some month-end; M2 says it is M1's formula with past volatility; M1 is described as risk-neutral.
- **The sentence says more.** "10万" without a verb is read as the target, and a valuation in the claim ("按 40 倍市盈率", "P/S 20", "at 30x P/S") sets the method and multiple instead of being ignored.
- **Chinese throughout.** SEC notes, the Fear & Greed label and the disclaimer are in Chinese; raw "{...}" JSON became short lines; recheck conditions name fields and amounts plainly; course codes (OA.10–OA.14) left the page; "元" became 美元 where dollars were meant.
- **A missing earnings date is not a failure.** When Yahoo's calendar lists no date yet, the step is a note instead of a red warning lamp.
- **Smaller.** Method marks that sit close on the ruler share one label; scenario labels no longer print over each other; the required move and its yearly rate sit on two lines; a correlation of 0.297 shows as 0.297, not "0.30, below 0.3"; Δ rows add up to the change shown; R2 drops a clause that was already true for buyback assumptions; "touch is likelier than close" is shown as a note, not a divergence.

A second round of the same four reviewers re-tested every listed bug on this version and found more, fixed here too:

- **Each report keeps its own scenario.** The ④ sliders, date and catalyst ticks of the previous report carried over to the next one in the same session (a date past the new deadline even raised an error); a new run now starts them from its own stock.
- **A sentence about another stock is a new claim.** A ticker typed on ② used to win over the stock named in a new sentence, so a report titled "英伟达…" carried Apple's numbers; the sentence now wins, and the target and time typed for the old stock are cleared, with a note.
- **New pages really open at the top.** The scroll script was identical on two consecutive pages, so the browser kept the old element and did not run it again; each one is now new.
- **Short claims.** Whole months are calendar months and parts of a year keep four decimals ("明年" ends on 31 December, "一个月内" a month later to the day); a one-month M4 window cannot tell touching from closing, so it is not used for a touch claim; the K-line keeps a readable future zone ("not to scale" when it is widened); no yearly rate is shown for a claim shorter than a year; a range below 0.1% reads "<0.1%".
- **Checks that read right.** E2 treats a default multiple equal to today's after rounding as equal; E4 speaks of dilution only after a loss; the event move ignores expiries in the next two days; benchmarks are annualised over the real span from the start month's close; a target not above the price is flagged; missing XBRL shares or revenue (common for foreign filers) is explained; the catalyst number check skips dates and allows for written precision ("2.6亿" for $255.4 million) and reports in Chinese.
- **Wording.** CNN's own Fear & Greed bands; "WARN 0" no longer claims complete coverage; notes (·) are kept out of "key divergences"; all-10b5-1 selling is not a signal against the claim; sources under ② read in Chinese; legends, counts and plurals match what is shown.

A third round found these, also fixed here:

- **Yesterday's close after midnight UTC.** Just after 00:00 UTC Yahoo sends the latest session's bar with open, high and low but no close, so every run fell back a day (RKLB 58.60 → 58.31). The quote's own regular-market price for that same exchange day now fills the close.
- **Mis-scaled companies leave M3.** A company whose two SEC revenue concepts differ by more than 100x in one year (Tigo Energy: 81,323,000 and 81,323,000,000) is left out, and the M3 fold says how many were and which size band was used (0.5x–2x, or 0.25x–4x when fewer than 30 companies qualify).
- **Prices that look like years.** "涨到 2000", "$1950" and "reaches 2000" are targets; "2030年" and "by 2030" stay years. "下个月", "下周" and "下季度" are horizons.
- **The ③ Run key opens the run page** and no longer runs the case again; the page offers "open the current report" and a separate "run again".
- **A new stock starts from P/S.** A valuation method named in one sentence ("按 40 倍市盈率") no longer stays for the next stocks; a typed time or target that is not a number gives way to the sentence.
- **Short claims, everywhere.** ⑤ E6, the calculations table, ⑥'s layers and the benchmarks state the move needed by the date instead of a yearly rate; ⑥'s time view leaves out rows after the deadline; Δ shows the time left in days under a year.
- **Small numbers.** Every range and method list uses one rule: "<0.1%" below a tenth of a percent, one decimal below 1% ("<0.1%–0.6%"), never "-0.0%"; the options-vs-base-rate divergence is not drawn between two near-zeros.
- **Smaller.** The event move uses one- and two-week expiries and says "from today to the first expiry" when none lies before the event; the expected year of a catalyst may come from its source's own date ("later this year"); the claim's path in the scenarios ends at the target; a claimed multiple equal to today's makes one scenario row and no "expansion" upside; multiples show two decimals; an empty upside card shows "—"; repeated 8-K links are shown once; DEMO data is labelled synthetic; the advanced fold on ② stays open while its label changes; "万亿" and K-line ranges do not break mid-word; the ② levels title is no longer cut after a fold opens (screen panels clip instead of hiding overflow, which focus could scroll); the remaining English labels (evidence sources and keys on ⑤, ⑥'s data mode, ⑦'s run log, the no-filings note, the revenue chart's line) read in Chinese.

A fourth round found these. This time each was fixed as a class, not only where it was reported, and a test now scans for the class:

- **M4 counted quarters as months.** For stocks listed before about 1985 (AMD, AAPL) Yahoo answers the full-history request with quarterly bars, so AMD's "24-month windows" were partly 24 quarters (145 windows, a best window of +6611%) and its M4 of 81% topped the headline range. The monthly request now names an explicit span (1970 to a fixed far date, which keeps monthly bars and a stable URL for replay), and only a run of consecutive months is used (AMD: 478 windows, best +641%).
- **Funds are not companies.** Gold, bitcoin and other commodity trusts and ETFs file 10-Ks; their "revenue" follows what they hold. They are left out of M3 and counted in its fold (AMD: 4 left out, base rate 2.0% → 0.7%).
- **Another data source is a new confirmation.** Switching DEMO → LIVE kept "confirmed", and RUN then took the synthetic price and revenue for real ones; the switch now releases the confirmation, clears values filled from the old source and fills them again from the new one.
- **One way to write a probability.** A single formatter (`tickercase/fmt.py`) writes every probability on every page: "<0.1%" and ">99.9%" for bounds, "0.0%" and "100.0%" only for exact counts, one decimal below 1%, "≈" dropped before a bound. Amounts keep two decimals everywhere ("4.30 万亿", not "4.3 万亿" beside it). The required growth in the calculations table is E1's own number, not a recomputation that differed in the last digit.
- **Chinese throughout, checked.** ⑤'s calculations table (formulas, inputs, assumptions) and input-source table, ⑦'s raw tables (column names, amounts in 亿), the DEMO example's labels, HIST's data column and the last "rules-v1" are translated. `tests/test_page_scan.py` renders all seven report pages of five DEMO cases in Chinese and fails on raw English keys, "-0.0%", a range of zeros, None/nan or an English data-mode word.
- **Medium.** The insider check says when it read only part of the year's Form 4 filings ("在 80 份中读取的最近 40 份里"); "the price outran the business" is drawn only when it did (AMD's profit grew faster than its price); a report page opened from HIST scrolls to the report, not to the table above it; a sentence's date ("明年") counts from the reference date, so the deadline is 31 December.
- **Light.** The K-line's target and price tags are pushed apart when close; the event move fetches the expiries right around the earnings day and weekly ones in the first five weeks (NVDA's 11-17 earnings: 11-13 and 11-20, not 11-13 and 12-04); "涨一半" and "涨三成" are targets; the 15-point rule that decides "Not Supported Today" is stated in the E1 rule; the ① scenario keeps exactly the own part shown on ③, and Δ's price parts add up to the move shown; "过去 N 年" says how long the price history is; the range line counts the methods in it separately from those shown for context; ③ says why there is no Δ when there is no earlier run; ④ explains when the deadline is too close for an event date instead of raising an error; a price is never a past year in the checks ("涨到 2000").
- **Health check before release.** A live run of the pages found two more of the same classes: a rate that rounds to zero printed "-0.0%" in AAPL's sensitivity table (rates now go through one formatter too, `fmt.pct`), and a base period filled on a Chinese page showed in Chinese on English pages (labels now read in the page's language both ways).

## Fixes from a persona review (v0.13.1)

Four reviewer agents used v0.13 with live data, each in one role (a retail investor, a professional investor, an economist and a first-time visitor), and reported bugs. This version fixes the first group:

- **The previous stock's numbers no longer stay.** When the ticker changes (a new sentence about another stock, a sentence without a stock, or a ticker typed on ② Check), the previous stock's price, shares, financials and valuation inputs are cleared and filled again for the new ticker, with a note saying so. Before, a sentence without a readable stock kept the old stock's price, ARM accepted it for another ticker, and the report used the wrong price.
- **Signals are sorted by direction.** "Insiders made no open-market purchases while selling" and "market mood is fearful" are signals against the claim (▼), no longer listed with the checks that agree and marked green ++; checks that agree against the claim are marked −−; "no notable disagreement" is no longer marked as a divergence (!!). Reports stored earlier are sorted the same way when shown.
- **READ says why it stopped.** When the sentence holds no US-listed stock, ① Claim now shows the reason (crypto and shares listed outside the US are not covered) instead of nothing.
- **A new page opens at its top**, instead of keeping the scroll position of the page before.
- **Notes are readable.** The ⓘ notes on ② Check and ⑥ Narrative were dark text on the dark fold.
- **Switching 中 / EN keeps the page.** On a history report the view switch lost its value and the next switch fell back to ① Claim.
- Smaller: a close-above claim reads "P(close above X on date)" (it said "by"); "Use the market's size" can set an event move below 5%; "inputs invalid" goes away once the inputs change; the "touch is much likelier" divergence needs at least a 1% touch probability.

## Step pages (v0.13)

The console and the report were two long pages: the report ran to about 13 screens (11,600 px for an RKLB case) with nine units one after another, and the console mixed the input with the guide to every data source and method. v0.13 shows one step per page. Logic, inputs, stored cases, the API and the CLI are unchanged.

- **Step keys.** Under the bridge a row of keys shows where you are: INPUT ① Claim ② Check ③ Run, then REPORT ① Answer ② Methods ③ Market ④ Events ⑤ Fundamentals ⑥ Narrative ⑦ Data. The current key is lit, and any key opens its page. ③ Run is live only once the inputs are confirmed, and the report keys only while the inputs have a report. On report pages the keys sit in the status bar (claim, range, the other condition, the last run, warnings), which stays on screen; ⑦ Data shows the warning count. Every page ends with ◀ back and next ▶.
- **Input.** ① Claim holds the sentence, the two examples and READ, the data source, and the three most recent tapes. READ opens ② Check when it finds a ticker; problems stay on ① with the message. ② Check shows the sentence and the five key inputs (what counts as coming true, ticker, target, time, reference price and date) with their sources, and "↻ Fill again" for a changed ticker. Valuation, shares, peers and the extras fold under "More inputs · 14 more, n of them ◇ default assumptions", which opens by itself when one of them is wrong or missing. ARM and RUN sit at the bottom. ③ Run shows the pipeline screen and opens ① Answer when it finishes; a failure stays there with "◀ Back to ② Check".
- **Report.** ① Answer: the claim, the probability screen and the K-line. ② Methods: the four method strips, the curve over price levels and how each method works. ③ Market: the market, peer and own split and the change since the last run. ④ Events: the catalyst register and known dates, with the event scenario below it ("→ scenario" fills it on the same page). ⑤ Fundamentals: the verdict panel, the signals that agree and diverge, the key numbers and rationale, then evidence, calculations, sensitivity and recheck conditions as four channel keys. ⑥ Narrative: the AI narrative; the rules-based layered report folds under it once a narrative exists. ⑦ Data: the ten source readings, system warnings, the raw tables (folded) and the run log.
- **Less text in view.** Explanations (how the scenario is computed, the split's caveats, the Shapley note, the register and scan notes, the seal legend) fold under "ⓘ Notes" on the part they explain. Nothing was removed.
- **Setup and guide.** A third view on the bridge, "SYS · setup", holds the data source, the SEC contact email, the Claude key and the narrative-after-RUN switch, and the guide to the ten data sources and four methods that used to fill the console. A missing SEC email is still asked for on ① Claim in live mode.
- **Reload.** The address carries the open report (`?case=…&p=market`), so a reload reopens the same page from the case store without the start-up screen. Inputs that were never run are not kept.
- **Phone width.** The keys wrap; the market screen no longer overflows its unit, and its day table scrolls sideways.

Measured on the same RKLB case, opened from HIST both times: the pages are 2,100 to 3,000 px each (⑥ Narrative 3,600 px, as the case has an AI narrative), instead of one 11,600 px page.

## Catalyst register (v0.12)

The probability methods see the price; they do not see what the price is waiting for. For RKLB that is Neutron's first launch and the Iridium deal; for INTC, 18A and foundry customers. v0.12 keeps a register of these catalysts for each stock, with their dated history, and measures how the stock reacted each time the story changed. The headline range is unchanged.

- **Sources (code).** Sentences from the company's 8-K press releases of the last year (the Exhibit 99 file, with the safe-harbor and "About" boilerplate cut, only sentences with dates, plans or milestones kept) and headlines from Google News (RSS search, `when:730d` so a recorded search replays) and Yahoo Finance. Every source has a date, an outlet and a link; articles themselves are not read.
- **Proposal (Claude, two calls).** "SCAN" asks Claude for the main themes and their search words, runs a targeted two-year Google News search per theme (theme headlines come first, spread over time so the early history stays in), then asks Claude for the catalysts: name, kind, status, the latest stated timing (2027, 2027-H1, 2027-Q2, a month or a day), and the dated events, each citing source ids. Structured JSON output, the model and effort of the narrative setting, server-side fallbacks on.
- **Checks (code).** Cited ids must exist, each event must be dated like one of its sources (±1 day), the year of the stated timing must appear in a cited source, and every number in the text (English and Chinese) must appear in a cited source. Problems are listed on the card, and such proposals start unticked.
- **Reactions (code).** Each event gets the stock's move over the event day and the next (news after the close moves the next session), and the part the market and the peers do not explain, with the betas of the v0.11 split.
- **Your decision.** Tick the proposals to keep and press CONFIRM. Accepted catalysts go into `data/catalysts/<TICKER>.json`; names you do not accept are remembered and not proposed again; a catalyst can be removed later. Every later RUN reads the register and measures reactions for new events; a later SCAN may propose updates (new events) to a confirmed catalyst.
- **Dates and scenarios.** The CAT unit lists the known dates before the claim's deadline: the next earnings (Yahoo calendar, marked when Yahoo only estimates it) and confirmed catalysts with a stated timing (the middle of the span: 2027 → 2027-07-01). Each row shows the move the option market prices around the date, warns when the expiries around it are far apart, and "→ scenario" fills the date and that move into RPT · CH2.
- **Elsewhere.** The flagged days of the MKT tape list the headlines published since the previous close; a new data channel (CH-10 NEWS); the AI narrative gets the earnings date, the confirmed catalysts, their latest events and reactions (prompt version 4). The CAT unit sits under MKT, so the later units move down one (FEED 06 with ten channels, RPT 07, SIG 08, NAR 09) and the jump keys gain CAT.

A live RKLB scan on 2026-10-26 took about 60 seconds and two calls (about 42,000 input and 4,000 output tokens, about $0.24 at list price) over 305 sources. It proposed six catalysts, all passing the checks: Neutron's first launch (2025-11-10 slip to mid-2026; 2026-01-23 tank rupture in testing; 2026-05-07 still aiming for late 2026; 2026-08-10 the 2026 window narrowing; 2026-10-14 moved to 2027, a two-day own move of −8.9%), the Iridium acquisition (signed 2026-06-29, +10.8% own), the at-the-market share sale that funds it, the protest of NASA's Mars orbiter award, and two contracts. A following RUN read the register, found the next earnings on 2026-11-09, and listed the 2026-10-15 headlines ("Rocket Lab Announces Neutron Launch Delay", "...slips to 2027") next to that day's −10.6% own move.

## Market structure and probability change (v0.11)

A stock can fall 25% in two weeks for two different reasons: news about the company, or money leaving everything that trades like it. The four methods all start from today's price, so both kinds of fall go into the probability in full and the page could not say which happened. v0.11 measures the split and shows it; the headline range is unchanged and nothing assumes that a fall will reverse.

- **The split (UNIT 04 · MKT).** Daily log returns of the stock are regressed on SPY and on a peer basket's move beyond its own market exposure, over the 120 trading days before the last 20. Over those last 20 days the move is then split into market (beta × SPY), peers (beta × the basket's extra move) and own (the rest); the three parts add up to the window's return. Each day is listed the same way, and a day whose own part exceeds twice the daily residual is marked with ◆ together with the SEC filings of that day and the day before (8-K item numbers are now read from SEC submissions and named: 7.01 Reg FD, 8.01 other events, 2.02 results...). A statistical split, not a cause: the peers have news of their own.
- **The peer basket.** "READ" fills it with Yahoo Finance's similar stocks as a ◇ default (for RKLB: ASTS, NBIS, IONQ, IREN, CRWV); it can be edited in UNIT 02 (up to 8, comma-separated). The split keeps a peer only when its daily returns correlated at least 0.3 with the stock and lists the others with their correlation (for INTC, Yahoo's list includes PFE, which is left out). SEC's industry-code company lists were tested and left out: for SIC 3760 they return mostly inactive filers, without Rocket Lab itself.
- **Market readings.** SPY, QQQ, IWM, VIX and 3-month VIX with their change over the window, and whether the VIX curve is inverted.
- **A scenario line, not a forecast.** Under the headline: the range the same methods give if the market and peer parts of the window returned (the price divided by those two parts). M3 does not depend on the price; M4 is recounted from the monthly closes.
- **Why the probability moved (Δ).** When an earlier run of the same claim exists (same ticker, target and condition, deadline within about three months, older prices), the unit shows the change of M1 and M2 split into market, peers, own, volatility, time and rate. The split is a Shapley value: it does not depend on the order of the steps, and the parts add up to the change. The status bar shows the earlier range.
- **Page.** The new unit sits under the probability screen, so the later report units move down one (FEED 05 with nine channels, RPT 06, SIG 07, NAR 08) and the jump keys gain MKT. The raw-data channel lists the daily split with the betas and every URL the step read. The AI narrative gets the split, the marked days, the scenario (labelled as one) and the change as facts; its prompt version is now 3.

A live RKLB run on 2026-10-26 ("RKLB三年内股价到达200", touch by 2029-10-23) takes about 22 seconds: range 16.5–16.9%, against 29.5–29.8% on 2026-10-06. Over the 20 trading days to 2026-10-23 RKLB fell 28.9%: market −4.6%, peers −27.2% (ASTS, IONQ, IREN; beta 0.79), own +2.9%. 2026-10-15 is the one marked day, −10.1% on its own, the day after the 8-K of 2026-10-14 (7.01, 8.01) that moved Neutron's first launch. M1 went from 29.8% to 16.5%: market −3.1, peers −9.0, own −0.3, volatility −0.7, rate −0.2 percentage points. If the market and peer parts returned, the price would be about 76.48 and the range 29–30%.

## Console page and K-line (v0.9)

The page is redrawn as a cassette-futurist console (design "驾驶舱 v1.1"). Logic, inputs, stored cases, the API and the CLI are unchanged.

- **Two pages.** The console: the claim box (UNIT 01 · CLM) with READ; the system unit (data source, SEC contact email, Claude key, and an optional "write the narrative after each RUN", off by default); the check-and-confirm unit (UNIT 02 · CNF), where every input shows where it came from (✎ claim, ⓘ public data, ◇ default assumption, · typed by you) and ARM confirms; the eight data channels and four methods a case uses; the three most recent tapes. RUN shows each data step on a pipeline screen, then opens the report: a status bar that stays on screen (range, the other condition, warnings, jump keys), the claim (UNIT 01), the K-line (02), the probability screen with the four method strips (03), the eight source readings (04), the report as five channels (05: report, scenario, levels and methods, fundamentals, raw data), signals and the fundamentals verdict (06), and the AI narrative printed on continuous paper (07). "◀ EDIT" returns to the console with every input kept; an edit there makes the report stale (it stays under HIST). "+ NEW" clears the inputs for a new claim; the finished case stays under HIST.
- **K-line.** The daily price request now keeps open, high, low and volume as well (no extra request) and builds daily (about 6 months), weekly (2 years) and monthly (5 years) candles, stored as `MarketSnapshot.kline`. The chart has a timeframe switch, a cursor (hover or ◀ ▶), the target line and a zone up to the deadline that holds only the computed probabilities, never a forecast path. Up bars are hollow and down bars solid, so red is not used for prices. A source with closes only, and cases saved before v0.9, get a close line instead.
- **Rules of the look.** Light only inside screens (phosphor green, or amber with the GRN / AMB switch); cel shading only on hardware; red only for system warnings (failed sources, filing coverage gaps), while market divergences are amber; motion in steps, only on the first view of a new report, and off under reduced motion. Fonts: Fusion Pixel 12px and VT323 (both OFL, in `static/fonts`), IBM Plex Mono and Noto Serif SC (Google Fonts). On narrow screens the units stack and the data bus folds away.
- **Start-up screen.** Each time the page opens, the console powers on first: the emblem's candle lights, the two K-line bars rise and a self-test types out on the screen (version, data sources, methods, SEC email, Claude key, number of stored cases, data mode), all read from the real configuration; with no SEC email in live mode the WARN lamp turns red. About 1.5 s of stepped motion; ENTER (key or button) opens the console at any moment, and it shows once per session. `TICKERCASE_BOOT_SCREEN=0` opens the console directly.
- **Where.** `src/tickercase/ui/cockpit.py` holds the page CSS and the HTML of each unit, `src/tickercase/ui/kline.py` the chart page; native widgets keep their keys and are only restyled.

## Fewer tokens for the AI narrative (v0.8)

The data never needed a model: every source is a plain HTTP fetch and every probability is computed by code. The only paid call is the optional AI narrative, and v0.8 makes it cheaper:

- **One language per call.** The narrative is written in the page's language only, with a fact table labelled in that language and written one fact per line. Switching language and pressing the button writes the other one; both are kept in the case (`narratives.zh`, `narratives.en`).
- **Model and effort are settings.** `TICKERCASE_NARRATIVE_MODEL` (default `claude-opus-5-5`) and `TICKERCASE_NARRATIVE_EFFORT` (default `medium`, was `high`). `claude-sonnet-5-5` and `claude-haiku-4-5` also work; Haiku takes no effort setting and no server-side fallback, so neither is sent.
- **No second call for the same facts.** Each narrative stores a `cache_key` (prompt version, model, effort, language, fact table). "Write AI narrative" reuses a stored narrative with the same key, from this case or any stored case, and says so; "Write again" always calls.
- **Measured, not guessed.** Usage now records input, output and cache tokens, and the page shows the tokens and the list-price cost per model. `python scripts/narrative_usage.py` prints the prompt size of every stored case; `--count` adds exact input tokens (free `count_tokens`), `--call` makes real calls and prints usage, cost and the number check, so models and effort levels can be compared on the same cases.

## Touch claims, event pricing and scenarios (v0.7)

- **What counts as coming true.** A claim such as "冲到 200", "脉冲到 200", "hit $300" or "3年内达到 300" is about touching the price at any time before the deadline; "收在 500 以上", "closes above", "2027年底" is about the price on the date. The extractor reads this from the wording (`ClaimExtraction.condition`), the page shows it as a choice the user confirms (`price_condition`), and the probability range follows it: for touch claims M1 and M2 use the first-passage formula, M4 counts windows whose highest month-end close reached the target, and M3 (business base rate) is shown as context only, because a spike does not need the business to grow into the price.
- **What the option market prices for an event.** The options provider also reads the at-the-money implied volatility of up to 12 more expiries (about monthly for the first half year, then every 2–6 months to 24 months). `oracle.event_move` takes the extra implied variance between the expiries just before and after a date, minus what an ordinary stretch of that length costs, as the market's priced move for an event on that date (one standard deviation). Earnings in the same stretch are mixed in, and wide gaps between expiries are flagged.
- **Your scenario.** The "情景推演" tab takes an event date, the chance it succeeds and the price move on success and on failure, and gives the probability under that scenario (`oracle.scenario`: ordinary volatility plus one jump; exact for "on the date", approximate for "touch"), the success probability needed for 50%, and the success probability that today's option prices imply for those move sizes. It updates as the sliders move, without fetching again.
- **Page.** The result reads as a report: a header with the claim, the probability range on a square-root strip showing each method, then tabs for the layered report (with the AI narrative), the scenario, probability by price level and the four methods, the fundamentals check (OA.13/OA.14 verdict, evidence, calculations, sensitivity) and raw data. Muted colours with light and dark themes, short eased transitions (off under reduced-motion). The page is either Chinese or English, switched in the sidebar; no label shows both.

A live RKLB run ("RKLB 3年内脉冲到200") fetches all eleven steps plus the term structure in about 17 seconds: touch probability 26.6%–27.1% (end-above 9.1%), and the option market prices about ±11% of extra movement around 2027-03-01.

## AI narrative with number checking (v0.6)

On the result page, "生成 AI 叙述" (Write AI narrative) makes one call to Claude (since v0.8: model and effort from settings, one language per call; structured JSON output, server-side refusal fallback `fallbacks: "default"`). Claude receives only a numbered fact table built from the case (every value fetched or computed, with its source) and returns six sections (core logic, agreeing signals, divergences, conclusion, upside, downside), each sentence with the fact ids it uses. `narrative.verify` then checks every number in every sentence against the cited facts, allowing unit changes and rounding (%, 亿, 万亿, B, M): ✔ matches, ○ no numbers, ⚠ the number exists but under another fact, ✖ the number has no source. The counts and the token cost are shown with the narrative and stored in the case.

Setup: put `ANTHROPIC_API_KEY` in `.env` (the SYS unit on the console does this), or log in with `ant auth login`. The call is billed per token (Claude Opus 5.5: $4 / $20 per million input / output tokens); one narrative typically uses a few thousand input and output tokens. The narrative is only written when the button is pressed. Without a key the page reports "not configured" and everything else works.

TickerCase turns a stock claim ("SYNT will be $100 in five years") into an inspectable investment case: explicit assumptions, reproducible numbers, dated public evidence, an evidence-as-of verdict and the conditions that should trigger a new review. It follows UC.1 *Evaluate a Stock Claim* from the Team 12 operational concept.

It does **not** trade, manage portfolios or give investment advice. The probabilities are market-implied or model outputs under stated assumptions, not guarantees; the fundamentals verdict describes the state of the evidence on a date.

## Flow (UC.1)

1. Write the claim as one sentence. "识别并补全" (Read and fill in) reads the ticker, target price and time frame from it by fixed rules (no AI): tickers such as `TSLA` or `$TSLA` checked against SEC's ticker list, common Chinese and English company names, prices such as "1000一股", "$1.5k", "两百美元", relative targets such as "翻倍", "10x", "涨50%", and times such as "2030年", "五年后", "in 3 years", "明年", "18个月", "999天后", "两周内" or "in 30 days". Horizons from about one month to 10 years can be evaluated; a shorter or longer time frame is read but blocked with a message that names the limit. Tickers that are also English words (BE, IT, ON) are read when written in capitals and listed by SEC, with a note. Reading a different sentence replaces or clears the values read from the previous one; values you typed yourself are kept, and the message names them with what the sentence says. It then adds reference values from public data (latest close, reported shares, latest annual revenue / net income) and default assumptions for empty fields (target shares = current shares, multiple = today's multiple). Every filled value is visible and labelled with its source. (OA.1, OA.4)
2. Confirm. The confirmation is bound to a SHA-256 fingerprint of the exact inputs; any edit makes it stale. (OA.5)
3. Deterministic calculation (`Decimal`, no network). (OA.8)
4. Public evidence: SEC filings, SEC XBRL financial facts, daily prices. (OA.6, OA.7, OA.9)
5. Deterministic evidence checks classified as supporting / contrary / missing / context, a verdict and recheck conditions. (OA.12–OA.14)
6. Result with calculations, evidence and sources, verdict, recheck conditions, gaps, provider errors and the data mode of every part. (OA.15)

Not implemented yet: AI extraction for sentences the rules cannot read (OA.2–OA.3 currently use rules). Filing text is read since v0.12, for the catalyst register only (8-K press releases); the evidence checks still use XBRL facts and filing metadata.

## Plain report

The first result tab is a layered report for readers without a finance background, adapted from the report template of komako-workshop/digital-oracle (layered signal tables, analysis, scenarios, conclusion, signals to monitor):

- a one-sentence headline: what the claim needs against what the company has done;
- four layers, each a table of signal | data | what it means: what the claim needs, what the company has done, how the market prices it today, how reliable the data is;
- analysis: checks that agree, key divergences (for example "valuation is not the problem, results are"), and a time view (next report, next fiscal year, target date);
- scenarios: the price at the target date if the business keeps its past pace at today's or the claimed valuation, and the claim's own path. These are formulas without probabilities;
- conclusion: what the verdict means, what would strengthen or weaken the case, and signals to watch with current values and triggers.

Every number in the report comes from the calculations, checks and data of the case; the report adds wording, not judgement. Amounts use 亿/万亿 in Chinese and B/T in English.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -c requirements.lock -e ".[dev]"   # the pinned versions of the tested build
cp .env.example .env    # set SEC_USER_AGENT for live SEC requests
pytest                  # offline test suite
```

Page:

```bash
streamlit run app.py
```

The page is in Chinese and English (中 / EN on the bridge at the top). On ① Claim press "EX-1 合成示例 P/S" (or EX-2 for P/E); ② Check opens with the example's inputs. Press "ARM 确认输入", then "RUN 生成报告"; the report opens on ① Answer, and the step keys or next ▶ lead through the seven pages. The examples use the fictional company `SYNT` and synthetic data.

For a real company choose LIVE on ① Claim. If no SEC contact is configured, the page asks for an email and saves `SEC_USER_AGENT` to the local `.env` (also under SYS · setup, with the Claude key). Write the claim and press READ, check the values and their sources on ② Check, then ARM and RUN. The ② Check key goes back to the inputs with everything kept; "+ NEW" starts an empty claim. Past cases are under HIST, where two or more can be compared side by side; ▶ PLAY on a tape on ① Claim opens one directly.

API:

```bash
uvicorn --factory tickercase.api:app_factory --reload
# POST /claims/extract, POST /claims/validate, POST /claims/confirm, POST /cases, GET /cases/{id}, GET /reference/{ticker}, GET /health
# A2 on its own: POST /evidence, POST /evidence/filings, POST /evidence/market, POST /evidence/context (contracts/api-v1.yaml)
```

Command line:

```bash
python -m tickercase.cli run examples/synthetic_claim_ps.json --sec-mode synthetic --confirm --out result.json
```

## Inputs

| Field | Kind | Notes |
| --- | --- | --- |
| `claim_text`, `ticker`, `currency` | required | currency is a 3-letter ISO code |
| `target_price` | required, > 0 | the claim |
| `reference_price`, `reference_price_date` | required, > 0 | reference value; typed or prefilled from the quote source |
| `horizon_years` | required, from 0.08 (about one month) to 10 | assumption, fractional allowed; the reference date plus the horizon must be after today |
| `target_assumed_shares` | required unless derived, > 0 | share count at the target date; give it directly, or give `current_shares` + `share_change_rate` |
| `share_change_rate` | optional assumption | yearly share change between -0.5 and 1 (0.01 = +1% a year); target shares = current x (1 + rate) ^ horizon |
| `share_change_mode` | optional | `trend`, `flat`, `rate` or `absolute`; records how the page chose the share count |
| `valuation_method` | required | `price_to_sales` or `price_to_earnings` |
| `valuation_multiple` | required, > 0 | assumption |
| `current_shares` | optional | reference value; adds `implied_share_count_change` |
| `base_annual_metric`, `base_metric_currency`, `base_metric_period` | optional | revenue for P/S, net income for P/E; only `required_metric_cagr` depends on them |
| `filings_since` | optional | start of the filing window; enables the coverage check |
| `probability_drift` | optional extra | yearly drift assumption, between -1 and 1; enables the probability section |
| `probability_volatility` | optional extra | yearly volatility, > 0 and <= 3; defaults to historical volatility |
| `peer_tickers` | optional | similar stocks for the market-structure split, comma-separated, at most 8; the claim's own ticker is dropped. READ fills Yahoo's similar stocks as a default |
| `field_sources` | set by prefill | field -> public source, or `default_assumption:...` for a default; recorded as provenance while the value is unchanged |

Which inputs matter most: the claim gives the ticker, target price and horizon. Reference price, current shares and base metric are facts the page fills from public data. The valuation multiple and the target share count are assumptions the claim usually leaves open, and they drive the result: the required revenue or net income scales with 1 / multiple and with the share count. The defaults are today's multiple ("no re-rating") and the reported share trend; the sensitivity table shows how the requirement moves when the multiple changes.

Target share count: few people can estimate it directly, so the page asks how the share count should change instead: recent trend (default), flat, a custom yearly %, or an absolute count. The trend is the yearly change of SEC cover-page share counts over up to 3 years, using only reports after the last jump of more than 40% between neighbouring reports (a stock split). E3 uses the same split rule. A yearly change outside -10%..+20% produces a warning before confirmation. Values loaded from an example are replaced when "Fill in the rest" runs, so they cannot carry over to another company.

A year in the claim text that is already past, or that disagrees with the horizon by more than a year, produces a warning.

Rejected: missing core fields, non-numbers, NaN, Infinity, non-positive prices/multiples/shares, a horizon shorter than about one month (0.08 years) or longer than 10 years, a deadline (reference date + horizon) that has already passed, future dates, and a base-metric currency different from the price currency (no FX conversion is applied). Nothing is filled in silently: prefilled values are visible, labelled with their source and confirmed like any other input.

## Formulas

```
required_return          = target_price / reference_price - 1
annualized_price_return  = (target_price / reference_price) ** (1 / horizon_years) - 1
target_market_cap        = target_price * target_assumed_shares
P/S: required_annual_revenue    = target_market_cap / assumed_price_to_sales
P/E: required_annual_net_income = target_market_cap / assumed_price_to_earnings
required_metric_cagr     = (required_metric / base_annual_metric) ** (1 / horizon_years) - 1   (base > 0 only)
```

Precision: `Decimal` with 34 significant digits, ROUND_HALF_EVEN. Non-integer powers are computed as `exp(ln(x) / years)`, correctly rounded to 34 digits; tests use a tolerance of 1e-12. Results are ratios (0.25 = 25%); percent formatting happens only on the page. A zero or negative base metric returns `not_computable` with a reason; the other calculations remain.

Acceptance example (synthetic): reference 50, target 100, 5 years, 100,000,000 target shares, P/S 25, base revenue 200,000,000 -> return 1.0, market cap 10,000,000,000, required revenue 400,000,000, CAGR 0.148698355. With P/E 20: required net income 500,000,000.

## Public data sources and cost

| Source | Used for | Key / cost | Notes |
| --- | --- | --- | --- |
| SEC EDGAR submissions `data.sec.gov/submissions` | 10-K / 10-Q / 8-K filing list, links | free, no key | requires a User-Agent with contact email (`SEC_USER_AGENT`); max 10 requests/s |
| SEC XBRL company facts `data.sec.gov/api/xbrl/companyfacts` | annual revenue, annual net income, shares outstanding | free, no key | same User-Agent rule; reported values as tagged by the filer |
| Yahoo Finance chart `query1.finance.yahoo.com/v8/finance/chart` | daily and monthly closes, K-line candles (from the same response), historical volatility, ^TNX, SPY, QQQ | free, no key | unofficial endpoint without published terms or service guarantee; may rate-limit; sent with `TickerCase/0.2` as User-Agent, no email |
| Yahoo Finance options `query2.finance.yahoo.com/v7/finance/options` | option chains, implied volatility | free, no key | needs a session cookie and crumb (handled by `YahooAuthedClient`); unofficial |
| SEC XBRL frames `data.sec.gov/api/xbrl/frames` | revenue / net income of all filers for a calendar year | free, no key | SEC User-Agent rule |
| SEC Archives Form 4 XML | insider transactions | free, no key | SEC User-Agent rule; at most 40 filings per run |
| Yahoo Finance chart, one year daily | SPY, QQQ, IWM, ^VIX, ^VIX3M and the peer basket for the market-structure split | free, no key | same unofficial endpoint as the prices |
| Yahoo Finance `query2.finance.yahoo.com/v6/finance/recommendationsbysymbol` | similar stocks, the default peer basket | free, no key | built from what users view together, so it mixes industry peers and theme stocks |
| Yahoo Finance `query1.finance.yahoo.com/v1/finance/search` | the 20 latest headlines on the ticker | free, no key | headlines only |
| Google News RSS `news.google.com/rss/search` | headline searches on the company and each catalyst theme | free, no key | up to 100 items per search; headlines only; GDELT was tested and rate-limits anonymous use |
| Yahoo Finance `quoteSummary?modules=calendarEvents` | the next earnings date | free, no key | needs the session crumb like the option chains; Yahoo marks estimated dates |
| SEC Archives filing index and Exhibit 99 | 8-K press release sentences for the catalyst register | free, no key | SEC User-Agent rule; at most 10 filings of the last year per scan |
| Anthropic API (optional) | the catalyst proposal (two calls) and the narrative (one call) | billed per token | only when the button is pressed; about $0.24 for one RKLB scan |
| Polymarket `gamma-api.polymarket.com/public-search` | event contracts on the ticker | free, no key | usually weekly or monthly contracts |
| CNN Fear & Greed `production.dataviz.cnn.io` | market sentiment | free, no key | needs browser headers |

None of the sources in this version needs a paid plan. Paid items would only appear with later features: an AI API for OA.2–OA.3 / OA.10–OA.11 is billed per token, and a licensed market-data feed would replace the unofficial quote endpoint for production use. Stooq was tested as an alternative price source and now requires a browser JavaScript check, so it cannot be called from code.

## Data modes

| Mode | Network | Data mode on records | Use |
| --- | --- | --- | --- |
| `live` | yes | `live` | real requests; SEC needs `SEC_USER_AGENT` |
| `record` | yes | `live` | live + writes a snapshot per URL to `TICKERCASE_SNAPSHOT_DIR` |
| `replay` | no | `replay` | reads recorded snapshots; a missing snapshot is an error, never a live fallback; `source_captured_at` keeps the original capture time |
| `synthetic` | no | `synthetic` | bundled fictional company `SYNT` (filings, XBRL facts, prices) for demos and tests |

The mode applies to every external source. Each source fails on its own: a failure produces a `provider_errors` entry, the affected checks become *missing*, and the calculations stay. No mode substitutes data from another mode or source.

SEC access: requests send the configured User-Agent (application name + your contact email; there is no default), are throttled (default 0.2 s between requests), time out (default 10 s), retry a bounded number of times on timeouts and 5xx, honour `Retry-After` on 429 up to a cap, and report 403 with the likely causes. Responses are cached in memory (ticker map 24 h, submissions 10 min, company facts 1 h, prices 5 min).

## Evidence checks and verdict (rules-v1, provisional)

| Check | Compares | supporting | neutral | contrary |
| --- | --- | --- | --- | --- |
| E1 growth (core) | required CAGR of the valuation metric from the latest reported fiscal year vs reported CAGR over up to 3 years | required <= reported | gap <= 5 pp | gap > 5 pp, or reported base <= 0 |
| E2 multiple | assumed multiple vs today's (last close x reported shares / latest annual metric) | <= today's | <= 1.25x | > 1.25x |
| E3 share count | implied yearly share change vs reported change over up to 3 years | >= reported - 1 pp | >= reported - 3 pp | faster reduction |
| E4 profitability | latest net income (P/S cases) | context only | | |
| E5 freshness | age of the latest 10-K / 10-Q | | <= 135 days | older -> *missing* |
| E6 price history | past yearly price change vs required | context only | | |

Verdict:

- **Insufficiently Specified** – E1 could not be checked (missing data, one year of history, non-USD claim).
- **Not Supported Today** – E1 contrary and (another check contrary, or growth gap > 15 pp, or reported base <= 0).
- **Supported Today** – E1 supporting and no check contrary.
- **Partially Supported** – every other case.

Time base: required growth runs from the end of the latest reported fiscal year to the target date (reference date + horizon), so the months already passed since that fiscal year end are counted. Share-count changes use the same rule.

Sensitivity: the result includes the required yearly growth of the valuation metric for multiples at 0.5x–2x the assumed one and horizons from h-2 to h+5 years, marked against the reported growth with the E1 thresholds.

Recheck conditions link to the check or input they come from: next annual metric below the required path (R1), share count above the assumed path (R2), today's multiple falling far below the assumption (R3), the next 10-Q / 10-K (R4), each missing item (R-Ex), and any change to a confirmed assumption (R9).

The thresholds are provisional engineering choices. The Business or Mission Analysis leaves quantitative verdict thresholds to team validation; change them in `src/tickercase/analysis.py` and its docstring together. Synthetic examples: the P/S example gives Partially Supported, the P/E example Not Supported Today.

## Probability reference (optional extra)

With `probability_drift` set, the result includes P(price at the horizon >= level) for a ladder of price levels and the target, plus the 10/50/90 % price quantiles, under a lognormal model with constant drift and volatility. S_0 is the confirmed reference price; volatility is yours or the historical volatility of daily adjusted closes. The section lists its assumptions and limitations, is labelled as a model output and is not market-implied. It does not change the verdict.

## Result shape (`CaseResult`)

`case_id`, `created_at`, `status`, `input_fingerprint`, `confirmed_claim` (values, fingerprint, `confirmed_at`, per-field provenance), `calculations[]`, `evidence_records[]` (filings), `coverage`, `reported_facts`, `market`, `evidence_items[]`, `verdict` (label, display, as_of, rationale, limitations, basis, rules_version), `recheck_conditions[]`, `probability`, `sensitivity`, `provider_errors[]`, `validation_issues[]`, `missing_fields[]`, `warnings[]`, `warnings_zh[]`, `data_modes`, `mixed_sources`, `analysis_status`, `disclaimer`. Evidence items, verdict, recheck conditions, coverage and probability texts carry a `_zh` Chinese counterpart next to each English field. Example outputs: `examples/output_synthetic_ps.json`, `examples/output_synthetic_pe.json`.

Statuses: `evaluated`, `evaluated_with_provider_errors`, `blocked_invalid_input` (HTTP 422), `blocked_unconfirmed` and `blocked_confirmation_stale` (HTTP 409). Cases are stored as JSON in `TICKERCASE_CASE_DIR` (default `data/cases`, git-ignored).

## Layout

```
app.py                              Streamlit page (three input steps, seven report pages, history, setup)
src/tickercase/ui/cockpit.py        console look: page CSS and the HTML of each unit
src/tickercase/ui/kline.py          K-line chart page (iframe)
static/                             screen fonts (OFL) and textures, served at /app/static
.streamlit/config.toml              theme, fonts and static file serving
src/tickercase/models.py            typed inputs, results, evidence, verdict
src/tickercase/validation.py        validation, missing fields, confirmation fingerprint
src/tickercase/calculations.py      pure Decimal calculations
src/tickercase/analysis.py          evidence checks, verdict rules, recheck conditions
src/tickercase/probability.py       optional lognormal probability reference
src/tickercase/extract.py           rule-based ticker / target / horizon extraction from the claim sentence
src/tickercase/report.py            layered plain-language report
src/tickercase/oracle.py            probability methods and cross-check
src/tickercase/narrative.py         Claude narrative and number verifier
scripts/narrative_usage.py          narrative prompt size, token count and cost per stored case
src/tickercase/http_client.py       live / record / replay / fake network boundary
src/tickercase/providers/sec.py     SEC submissions adapter
src/tickercase/providers/sec_facts.py SEC XBRL company facts adapter
src/tickercase/providers/market.py  daily price adapter
src/tickercase/service.py           workflow, prefill and CaseResult assembly
src/tickercase/api.py               FastAPI app
src/tickercase/cli.py               command line
scripts/live_smoke.py               one-off live check with recording
scripts/build_synthetic_snapshots.py
examples/                           synthetic inputs, outputs and snapshots
tests/                              pytest suite (offline); tests/fixtures/README.md explains data provenance
```

## Live verification

`scripts/live_smoke.py --ticker AAPL` performs one recorded live run of all three sources and writes a summary to `data/smoke/`. The opt-in test `TICKERCASE_RUN_LIVE=1 pytest -m live` checks SEC filings without recording.

Status (2026-10-02, Windows, home network): a full live case ran through the page (TSLA, target 1000 by 2030) with SEC filings, XBRL facts and Yahoo prices all returning data; live reference snapshots for TSLA and NVDA returned split-aware share trends. No live run has been recorded as replayable snapshots yet.

## Next batch (not implemented)

AI extraction of claim fields (OA.2–OA.3), AI-drafted and checked analysis of filing text (OA.10–OA.11), fetching older submission files, team validation of the rules-v1 thresholds.

Design references and what was adapted: see `NOTICE.md`.
