# Demonstration script

Lab Manual 13.5. The exact sequence of actions a grader performs to see TickerCase satisfy its primary use case,
UC.1 Evaluate a Stock Claim. Part A needs no network, no key and no account. Part B adds the live sources. Part C adds
the hosted language model. `python scripts/demo_run.py primary --mode synthetic` plays Part A by itself and writes a
screenshot of every step to `data/demo/`.

Install first (`docs/handover.md`, section 1).

## Part A. The primary use case with the sample data (about 3 minutes)

| Step | Action | What you should see | Use case step, function, interface |
|---|---|---|---|
| A1 | In `.env` set `TICKERCASE_SEC_MODE=synthetic`. Run `streamlit run app.py` and open http://localhost:8501. Press ENTER on the start-up screen. | One text box and three cards that say what happens. | The front end is up (C.1.2, C.6.6) |
| A2 | Choose EN at the top right. Type `SYNT reaches $100 in five years` and press the key that reads the sentence. | The claim said back in one line: the company, the target of 100 USD, the deadline, and whether the price has to reach it on any day or close above it. | OA.1 to OA.4; A1.1, A1.2; IF.1.1 |
| A3 | Press the key that confirms. | A short wait with five lines of progress, then the answer: one of five words, one percentage, a bar with a marker, and a line that the data is synthetic. | OA.5, OA.17, then OA.6 to OA.15; A1.4, A2 to A6; IF.5 to IF.17, IF.2.1 served from the sample files |
| A4 | Read the bar under "what the number means". | Three outcomes that add up to 100 %. | A4.5 (SR.1.4.8) |
| A5 | Under the third question press "Full evidence". | The console: the four methods, each with its estimate, its share of the index and what it measures. | A4.1, A4.5; IF.16 |
| A6 | Press the step key ⑦ Data. | Every source with its address, its capture time and the data mode "synthetic". | A2.4, A6.2 (SR.1.2.1, SR.1.6.1) |
| A7 | Press the step key ⑥ Narrative. | Without a key: the page says that the model is not configured, and every other page still works. | IF.4.1, absence path |
| A8 | In a second terminal: `uvicorn --factory tickercase.api:app_factory`, then `curl -s -X POST localhost:8000/claims/extract -H "content-type: application/json" -d "{\"text\": \"SYNT reaches $100 in five years\", \"mode\": \"synthetic\"}"` | JSON with the ticker SYNT, the target 100 and the horizon 5. The same service answers the page and the API. | REST API (`contracts/api-v1.yaml`, ADR 0002) |
| A9 | `pytest -q` | Every test passes; one live test is skipped. | NFR.7 |

## Part B. With live sources (about 2 minutes, needs a network)

| Step | Action | What you should see |
|---|---|---|
| B1 | In `.env` set `TICKERCASE_SEC_MODE=live` and `SEC_USER_AGENT=TickerCase/0.28 Your Name you@your-school.edu`. Stop the page and start it again. | The start page as before. |
| B2 | Type `NVDA will hit $300 in 3 years`, read, confirm. | The answer within about 20 seconds. The percentage depends on the day. Any source that failed is counted under the cards and named on ⑦ Data. |
| B3 | Press "Full evidence", then ③ Market and ④ Events. | The last 20 days split into market, peers and own; the known dates before the deadline; any change of the chief executive found in the filings. |

## Part C. With the hosted language model (needs a key, about 0.08 dollars)

| Step | Action | What you should see |
|---|---|---|
| C1 | Put `ANTHROPIC_API_KEY=...` in `.env` and start the page again. Run the claim of B2. | As B2. No request was sent to the model. |
| C2 | Open ⑥ Narrative and press the key that writes the narrative. | After 30 to 60 seconds: six short sections. Every sentence carries a seal: OK when each of its numbers matches a fact it cites, ⚠ or ✖ when one does not. The head gives the counts, the model, the tokens and the cost. |
| C3 | Press the same key again. | The stored narrative is shown again; no second request is sent. |

## What is not built, so that nobody looks for it

| Secondary use case | State | In the model |
|---|---|---|
| A claim taken from a video transcript (the transcript service of the first operational concept) | Not built, and no stub: the claim is typed | External asset "Transcript Service", marked not built |
| Reading by the language model of a sentence the rules cannot read (OA.2 and OA.3 of the first concept) | Not built: the rules flag the unread field and the user fills it in | OA.3 Flag Unread Claim Fields describes the built behaviour |
| A company that reports in another currency than the US dollar | Refused with the name of the missing input (ADR 0007) | Stated in SR.1.2.6 |
| An event update without a key | The page says "not configured" | IF.4.2, absence path |
