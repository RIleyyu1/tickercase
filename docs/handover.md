# Handover package

Lab Manual Chapter 14.5. Everything a reader outside Team 12 needs to install, run, understand, maintain and retire
TickerCase. Version 0.28.0, 2026-12-02. Each step in sections 1 and 2 was carried out on 2026-12-02 on a new checkout
of the public repository with a new virtual environment (Windows 11, Python 3.14.0), and the same steps run on every
push in continuous integration (Ubuntu, Python 3.12).

## 1. Install

You need Python 3.10 or later, git, and about 600 MB of disk. Chrome is needed only for the scripts that play the
page by themselves.

```bash
git clone https://github.com/RIleyyu1/tickercase.git
cd tickercase
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -c requirements.lock -e ".[dev]"
cp .env.example .env                   # Windows: copy .env.example .env
pytest                                 # about two and a half minutes; every test passes, one live test is skipped
```

- `requirements.lock` pins every package to the version of the build that was tested. Without `-c requirements.lock`
  pip takes the newest versions, which worked on 2026-12-02 and may not later.
- **On Windows, clone into a short folder** such as `C:\tc`. In a folder whose path is longer than about 150
  characters the installation stops with "No such file or directory", because one of the packages holds very long
  file names and Windows limits a path to 260 characters unless long paths are switched on. This was met in the clean
  checkout test (defect ID.1).
- No database, no container and no account are needed to run the product with the sample data.

## 2. Operate

**Start the page.**

```bash
streamlit run app.py                   # opens http://localhost:8501
```

**With the sample data (no network, no key).** Set `TICKERCASE_SEC_MODE=synthetic` in `.env` before starting. Type
"SYNT reaches $100 in five years", press the key that reads the sentence, confirm, and the answer page opens. SYNT is
a fictional company; every page says that the data is synthetic.

**With live data.** Set `TICKERCASE_SEC_MODE=live` and `SEC_USER_AGENT` to an application name and an e-mail address
you control, for example `TickerCase/0.28 Jane Doe jane@example.edu`. The SEC asks every automated client to say who
it is; the product refuses a live filing request without it. Then type a sentence about a company listed in the United
States, for example "NVDA will hit $300 in 3 years". A case takes about 20 seconds.

**The language model (optional).** The model is hosted: Anthropic's Messages API, model `claude-opus-5-5` by default.
Put `ANTHROPIC_API_KEY` in `.env`. Nothing is started locally and no model file is downloaded. The model is called
only when the reader presses the narrative key or the UPDATE key of the event page, and each call is paid by the
owner of the key (about 0.06 to 0.08 dollars for a narrative, about 0.25 for an event update). Without a key the page
says "not configured" and everything else works. `TICKERCASE_NARRATIVE_MODEL` selects another model
(`claude-sonnet-5-5`, `claude-haiku-4-5`); answers differ between models, and each stored output keeps the name of
the model that wrote it.

**The other ways in.**

```bash
uvicorn --factory tickercase.api:app_factory            # REST API on http://localhost:8000, contract in contracts/api-v1.yaml
python -m tickercase.cli run examples/synthetic_claim_ps.json --sec-mode synthetic --confirm --out result.json
```

**Settings** (all in `.env`; `.env.example` lists them with their defaults): `TICKERCASE_SEC_MODE` (live, record,
replay, synthetic), `SEC_USER_AGENT`, `ANTHROPIC_API_KEY`, `TICKERCASE_NARRATIVE_MODEL`, `TICKERCASE_NARRATIVE_EFFORT`,
`TICKERCASE_ACQUISITION` (parallel or sequential), `TICKERCASE_FALLBACK_HOURS` (72; 0 switches the fallback off),
`TICKERCASE_CASE_DIR`, `TICKERCASE_SNAPSHOT_DIR`, `TICKERCASE_BOOT_SCREEN`, and the limits of the SEC client
(`SEC_TIMEOUT_SECONDS`, `SEC_MAX_RETRIES`, `SEC_MIN_INTERVAL_SECONDS`, `SEC_MAX_RETRY_AFTER_SECONDS`).

**After an update of the code, stop the page and start it again.** A page process that stays up across a change of
the source files can hold two versions of one class, and the event update then fails (met on 2026-11-30, defect ID.10).

**The demonstration.** `docs/demo-script.md` gives the exact sequence of actions for the primary use case.

## 3. Data the product depends on

| Data | Source | Refresh | What breaks when it changes |
|---|---|---|---|
| Filing list, 8-K items | SEC EDGAR `data.sec.gov/submissions` | Fetched on every run; held in memory for 10 minutes | A change of the JSON layout fails the filing step: no evidence records, the freshness check is "missing", the verdict is "insufficiently specified". The number is still computed. |
| Reported figures (revenue, net income, share count, cash flow) | SEC XBRL company facts | Every run; new values arrive with each 10-Q, 10-K, 20-F or 40-F | Without them the growth check E1 and the fundamentals cards are missing. A company that tags its figures in an unusual way gives no share count (SHOP), and the page says which input is missing. |
| Peer base rate | SEC XBRL frames, all filers of two calendar years | Every run; the frames of a year fill up over the following months | Method M3 drops out and the other methods share its weight (5 %). |
| Insider trades | SEC Archives, Form 4 | Every run, at most 40 filings | The insider signal is missing; the number does not depend on it. |
| Daily and monthly prices, the 10-year yield, SPY, QQQ, IWM, VIX, peers | Yahoo Finance chart endpoint, unofficial | Every run; the last bar is the latest session | **The largest dependency.** Without prices M2 and M4 cannot be computed and the market split is missing. Yahoo publishes no terms for this endpoint and its terms of service forbid automated collection without permission (risk R.2). When the source does not answer, the last good answer to the same request is served for up to 72 hours and the page says how old it is. A change of layout that still parses is not caught by the fallback. |
| Option chains, earnings date | Yahoo Finance options and quote summary, unofficial; needs a session cookie and crumb | Every run | Without the chain M1 drops out (35 % of the index) and no event move is priced. A change of the cookie handshake breaks this first. |
| Headlines | Yahoo Finance search, Google News RSS | Every run, 30 days; two years on an event update | No big news card and no sources for an event update. The Google News feed states that it is for personal feed readers; a licensed source is needed before any release. |
| Market mood, event contracts | CNN Fear & Greed, Polymarket | Every run | Context only; a failure is a note. |
| The backtest table | `src/tickercase/calibration.json`, written by `scripts/backtest_methods.py --export` | By hand, after any change of the weights or the methods | The line "when the index said x, it came true y of the time" would describe another index than the one on the page. |
| Sample data | `examples/sec_synthetic_snapshots`, written by `scripts/build_synthetic_snapshots.py` | Fixed; the last synthetic price is dated 2026-09-30 | The tests fix the evaluation day; the page in synthetic mode works on any day. |

Stored on the machine that runs the product, all under `data/` (not in the repository): `data/cases` (one JSON file
for each evaluated case, with any narrative written for it), `data/catalysts` (one register for each stock, written by
event updates), `data/snapshots/last_good` (the last good answers of the market source), `data/snapshots/live` (only
in record mode), `data/timings` (only when the recorder is on).

## 4. Known limits

**Of the product**

- The main number is a model output under stated assumptions. It is no forecast and no advice. The backtest behind
  the line beside it holds companies that survived and no past option prices.
- Companies that report in another currency than the US dollar (ASML, SPOT), companies without a usable share count
  in the SEC data (SHOP), and companies that have filed no financial report get no answer. Stocks listed outside the
  United States and crypto assets are not covered.
- Horizons from about one month to ten years.
- The measured time of a live case was within the limit of 30 seconds in the runs of 2026-12-02 (`docs/verification.md`);
  it depends on the outside sources.
- The market source has no published terms for the endpoints used (above). The product is fit for coursework and
  personal study, and not for a public release, until that source is replaced by a licensed one.
- The big news card dates an event at its first headline and does not tell a departure from a return (defect ID.9).
- The one path shows how many sources failed; their names are on the data page.
- The console pages still carry their first design for a reader who knows the terms; the one path is the tested way in.

**When the output of the language model should not be trusted, and what the system does then**

| Condition | What the system does |
|---|---|
| A sentence of the narrative holds a number that matches no fact it cites | The sentence is marked with a warning seal (unsupported, or cited elsewhere), the head of the narrative counts such sentences, and the mark is stored with the case. The numbers of the case are never changed by a narrative. |
| The narrative's numbers are right and its reasoning is wrong | **Not detected.** The checker reads numbers, not arguments. Read the narrative as a summary written by a model; the cards and the evidence pages are the product's own statement. |
| The model scores an event with the wrong direction or strength | The score passes if its source, date and numbers check out, and it moves the main number. The movement of all events together is cut at 5 percentage points, the index of the methods stays on the page beside the main number, the note says the scores are the model's reading, and removing the catalyst from the register brings the number back. There is no backtest of this part. |
| The model cites a source that does not exist, dates an event unlike its source, or writes a number its source does not hold | The event or the catalyst is left out and listed with the finding on the event page. |
| The model returns a value outside the agreed ones, or text that is not the agreed JSON | The value counts for nothing; a malformed answer is reported as an error and the case is unchanged. |
| The model declines, the key is missing or the service is down | The page says so; the main number does not need the model. |
| A headline written to steer the model reaches the prompt | Headlines go into the prompt as they are (risk R.3). What comes back passes the same checks and the same limit of 5 points. No stronger defence exists. |
| A new model version | The name of the model and the version of the prompt are stored with every output; stored narratives are checked again with the current rules when shown. Nobody has run the product against a newer model than `claude-opus-5-5`. |

## 5. Support concept

**Who would maintain it.** One developer who reads Python, for about two hours a month, more in a month in which an
outside source changes. Today that is the owner of the repository. The product has no operations staff and no server:
each user runs it on a machine of their own.

**Routine maintenance.**

- Before each use for a demonstration or a release: `python scripts/live_smoke.py --ticker AAPL` and one live case on the page.
- Monthly: install without the constraints file in a new environment, run `pytest`, and write `requirements.lock`
  again if the suite passes.
- After a change of the weights or the methods: `python scripts/backtest_methods.py --export`.
- When the supplier retires a model: set `TICKERCASE_NARRATIVE_MODEL`, write one narrative and one event update, and
  read the marks.
- Each term: read the terms of the outside sources again (`docs/supplied-elements.md` gives the pages and the dates).
- Delete old files from `data/cases` and `data/snapshots` as wanted; nothing else grows.

**The first three likely failures.**

| Failure | How it shows | First response |
|---|---|---|
| 1. Yahoo changes or blocks its endpoints (risk R.2, rated the highest) | The answer page says the market data is some hours old, or three methods are missing and the data page lists `yahoo_finance_chart` or `yahoo_finance_options` as failed | Within 72 hours nothing is needed for stocks asked before. Then repair the adapter (`providers/market.py`, `providers/options.py`, `providers/yahoo_auth.py`); each adapter has tests with recorded layouts. The lasting answer is a licensed source behind the same adapter. |
| 2. A new version of Streamlit or of the model client breaks the page or the call | The page shows an error of the framework, or page tests fail after an installation without the constraints file | Install with `-c requirements.lock`. Then fix against the new version and pin again. The clean build of 2026-12-02 already moved four minor versions of Streamlit at once without a failure, and that will not always hold. |
| 3. The key of the hosted model expires or runs out of credit (happened on 2026-11-17) | The narrative page or the event page reports an authentication error; the main number is unaffected | Replace the key in `.env` and restart the page. |

Next in line: the SEC blocks a client that sends no contact address or asks too fast (the product refuses to start a
live filing request without the address and spaces its requests 0.2 s); a page process left running across an update.

**Reporting a problem.** Open an issue on the repository with the sentence typed, the data mode and the case file
from `data/cases`.

## 6. Retirement and disposal

The product is retired when its market source can no longer be read and no licensed source replaces it, when the
course ends and nobody takes over the repository, or when the hosted model is withdrawn without a successor (then
only the narrative and the event update end).

| What | Where | Disposition |
|---|---|---|
| Evaluated cases, with the claim text typed by the user | `data/cases` on each user's machine | Delete the folder. The cases hold public figures and the user's sentence; no account data. A user who wants a record keeps the JSON files, which are readable without the product. |
| Cached outputs of the language model | Narratives inside the case files; event scores inside `data/catalysts/<TICKER>.json` | Deleted with those folders. They are not reused by any other system. |
| What the supplier of the model holds | The fact tables and the news sources sent with each request | By the supplier's statement, inputs and outputs are deleted from its backend within 30 days and are not used for training. Nothing more can be done from here; no request needs to be sent. |
| Last good answers of the market source, recordings | `data/snapshots` | Delete. They are copies of third party data and must not be redistributed. |
| Keys and the contact address | `.env` on each machine | Delete the file; revoke the key at the supplier's console. |
| Model artifacts | No model weights exist: the model is hosted. The artifacts are the two prompts with their versions (`narrative.py`, `catalysts.py`), the contract `contracts/model-v1.json`, the backtest table `calibration.json` and the 49,332 cases it was computed from (rebuilt by script, not stored) | They stay in the archived repository. |
| Systems model | Innoslate project 650 | Export the project and the final quality report into the course record; the project stays on the university's Innoslate until the university removes it. |
| Source code, tests, decision records, this package | github.com/RIleyyu1/tickercase and the folder `tickercase-oracle` of the team repository | Mark the repository as archived (read only) with a line in the README that gives the date and the reason. The repository has no licence, so no one else may reuse the code without asking its owner. |
| Timing records, demonstration screenshots | `data/timings`, `data/demo` | Delete; the figures that matter are in the course report. |
| Users | Each user runs a copy of their own | A notice in the README; no accounts to close, no data to return. |
