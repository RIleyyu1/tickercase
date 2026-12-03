# Supplied system elements

Lab Manual Chapter 13 (Acquisition and Supply). Every element of TickerCase that the team did not write: the
decision to make, buy or reuse it, where it comes from, the version the build is pinned to, the terms the team read,
and how the element was accepted. Versions are those of `requirements.lock`, written by the clean checkout build of
2026-12-02 (459 tests passed). Terms were read on the supplier's own pages on 2026-12-02 unless another date is given.

## What the team made

The application itself: the claim reader, the calculations, the four probability methods, the index, the evidence
checks, the pages, the REST API, the fetcher with its recording, replay and fallback, the narrative checker and the
checks of the catalyst proposals. No source file was copied from another project (`NOTICE.md`). The reason to make
these: they are the product, and each one has requirements of its own in the model.

## Outside services (data sources and the language model)

| Element (model entity) | Decision and reason | Supplier, endpoint | Version | Terms read | Acceptance |
|---|---|---|---|---|---|
| Hosted language model (X.C.4 External AI API; IF.4.1, IF.4.2) | **Buy**, per token. A local model was not chosen: the narrative and the event scores need long inputs in Chinese and English (about 42,000 input tokens for one event update), and the product never depends on the model for its main path. | Anthropic, Messages API through the `anthropic` SDK | Model `claude-opus-5-5` by default (`TICKERCASE_NARRATIVE_MODEL`); prompt versions 4 (narrative) and 3 (catalysts) are stored with every output | Cost: 4 dollars per million input tokens and 20 per million output tokens for Claude Opus 5.5 (pricing page). Data: "Anthropic may not train models on Customer Content from Services" (Commercial Terms, section B); inputs and outputs are deleted from the supplier's backend within 30 days, with stated exceptions (privacy center). | `tests/test_narrative.py`, `tests/test_catalysts.py`, `tests/test_event_tilt.py` and `tests/test_integration_interfaces.py` with a stand-in for the model; the contract `contracts/model-v1.json`; one live narrative and one live event update on the integrated build (docs/integration.md, step IS.6). |
| SEC EDGAR (X.C.2.1; IF.18) | **Reuse** a free public service. It is the primary source of the filings and the reported figures. | U.S. Securities and Exchange Commission: `data.sec.gov/submissions`, `data.sec.gov/api/xbrl/companyfacts`, `data.sec.gov/api/xbrl/frames`, `www.sec.gov/Archives` | No version; the JSON layout of each endpoint is checked by the adapter | Free, no key. "Current max request rate: 10 requests/second." A User-Agent that declares the client is asked for. Filing content is free to access and reuse. | `tests/test_sec_provider.py`, `tests/test_facts_market.py`, `tests/test_foreign_issuers.py`; requests spaced 0.2 s and refused without a contact address (CR.2.1.1, CR.2.1.2); 0 throttled answers in the live runs of 2026-12-02. |
| Yahoo Finance (X.C.2.2; IF.19) | **Reuse**, with a known risk (R.2). No free source with published terms gives option chains. A licensed feed is the answer before any public release. | Yahoo: `query1.finance.yahoo.com/v8/finance/chart`, `query2.finance.yahoo.com/v7/finance/options`, `v10/finance/quoteSummary`, `v1/finance/search`, `v6/finance/recommendationsbysymbol` | No version; unofficial endpoints | No documentation or request rate published for these endpoints (none found). The Yahoo terms of service, section 2(d), forbid to "access or collect data ... using any automated means ... without our express, prior permission" (read 2026-11-21 and again 2026-12-02). The team has no such permission. Use is limited to coursework, one request every 0.5 s. | `tests/test_facts_market.py`, `tests/test_oracle.py`, `tests/test_fallback.py` (22 tests of the failure path); the fallback of v0.25.0; 30 live runs on 2026-12-02. |
| Polymarket (context, X.C.2.3; IF.20) | **Reuse**, context only | Polymarket Gamma API, `gamma-api.polymarket.com/public-search` | No version | "Public market data is available without credentials." Limits by address, 4,000 requests in 10 s in general; over the limit requests are delayed. | `tests/test_oracle.py`; one request for each case. |
| CNN Fear & Greed (context, X.C.2.3; IF.20) | **Reuse**, context only | `production.dataviz.cnn.io/index/fearandgreed/graphdata`, the data behind CNN's public page | No version; no documented API (none found) | CNN terms, section 2(C): content is for "non-commercial, personal, use". One request for each case, shown with its source. | `tests/test_oracle.py`; a failed request is a note and the case goes on. |
| Google News RSS (context, X.C.2.3; IF.20) | **Reuse**, headlines only | `news.google.com/rss/search` | No version | The feed states that it is "made available solely for the purpose of rendering Google News results within a personal feed reader for personal, non-commercial use. Any other use of the feed is expressly prohibited." The product reads headlines into the event page and into the prompt of the event update, which is wider than a feed reader. Recorded as a limit; a licensed news source is needed before any release. | `tests/test_catalysts.py`, `tests/test_major_events.py`. |
| Google Fonts (page) | **Reuse** | `fonts.googleapis.com`, loaded by the reader's browser | IBM Plex Mono, Noto Serif SC (both OFL) | The privacy page could not be read by the tool on 2026-12-02 (it is drawn by script); not verified. The reader's browser sends its address to Google when the page loads. | The page falls back to the bundled fonts when the request fails. |

## Software packages

All are **reused** open source packages, installed from PyPI at the pinned version. Licences are those declared in
the metadata of the installed package, read from the clean build on 2026-12-02. None asks for payment, and none sends
data anywhere by itself except Streamlit, whose usage statistics are switched off in `.streamlit/config.toml`
(`gatherUsageStats = false`; the documentation gives the default as true).

| Package | Used for (component) | Pinned version | Licence | Acceptance |
|---|---|---|---|---|
| streamlit | The pages (C.1.2, C.6.2) | 1.68.0 | Apache-2.0 | The page tests (`tests/test_app.py`, `test_simple.py`, `test_page_scan.py`, `test_ui.py`) pass on this version; before 2026-12-02 the product ran on 1.64.0 |
| fastapi, starlette, uvicorn | The REST API (`api.py`, `contracts/api-v1.yaml`) | 0.165.0, 1.10.0, 0.55.0 | MIT, BSD-3-Clause, BSD-3-Clause | `tests/test_api.py`, the contract test of `tests/test_functional_requirements.py`, the parity test of `tests/test_integration_interfaces.py` |
| pydantic, pydantic_core | Typed records at every interface (`models.py`) | 2.14.4, 2.50.5 | MIT | The whole suite |
| anthropic | Client of the hosted model (C.6.3, C.4.3) | 2.16.0 | Apache-2.0 | The stand-in tests fix the request shape; the live calls of IS.6. Before 2026-12-02 the product ran on 1.11.0 |
| pandas, numpy, pyarrow, altair | Tables and charts of the pages (through Streamlit) | 3.1.2, 2.5.5, 26.0.1, 6.3.0 | BSD-3-Clause, BSD-3-Clause and others, Apache-2.0, BSD | Page tests |
| pytest, httpx | Test runner and the test client of the API (development only) | 9.2.0, 0.29.0 | MIT, BSD-3-Clause | The suite runs |
| The other 40 packages of `requirements.lock` | Pulled in by the ones above | As pinned | MIT, BSD, Apache-2.0, MPL-2.0 (certifi), PSF-2.0 (typing_extensions) | Installed and imported by the clean build |
| Python | Runtime | 3.14.0 on the development machine; 3.12 in continuous integration; `requires-python >= 3.10` | PSF | Both run the suite |

## Other reused material

| Element | Decision | Source | Version | Terms | Acceptance |
|---|---|---|---|---|---|
| komako-workshop/digital-oracle | **Reuse of ideas only**, no code | github.com/komako-workshop/digital-oracle | Commit a63e4c1 | MIT. What was taken as an idea and what differs is listed file by file in `NOTICE.md`. | Not applicable: nothing of it runs in the product |
| Fusion Pixel 12px, VT323 (screen fonts) | **Reuse**, bundled unmodified in `static/fonts` | TakWolf/fusion-pixel-font; The VT323 Project Authors | As bundled | SIL Open Font License 1.1; licence files beside the fonts | The page renders |
| Google Stitch (design tool) | **Reuse** as a drawing aid for v0.22.0 | stitch.withgoogle.com | Not applicable | Only the look was taken; no markup, font or figure of the tool is in the repository | Not applicable |
| Claude Code (AI coding assistant) | **Buy**, a development tool | Anthropic | Sessions of 2026-10-06 to 2026-12-02 | Its output was reviewed and accepted by the developer, commit by commit (`docs/prompt-log.md`) | The test suite and the reviews |
| GitHub and GitHub Actions | **Reuse**, repository and continuous integration | github.com | `actions/checkout@v4`, `actions/setup-python@v5` | Free for a public repository | The workflow `tests` is green on main |

## What changed in this chapter

- Versions were not pinned before 2026-12-02 (`pyproject.toml` gives lower bounds only). The clean build installed
  Streamlit 1.68.0 and anthropic 2.16.0 where the development machine had 1.64.0 and 1.11.0. The suite passed on both.
  `requirements.lock` now pins every package (register entry P.5).
- Two terms were found narrower than the use the product makes of the source: Yahoo (already risk R.2) and the Google
  News feed. Both are stated in the known limits of `docs/handover.md`.
