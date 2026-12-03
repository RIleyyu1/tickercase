"""Write contracts/model-v1.json: the contract of the two interfaces with the hosted language model.

    python scripts/write_model_contract.py

IF.4.1 Narrative Model (C.6.3 and the hosted model) and IF.4.2 Catalyst Proposals (C.4.3 and the hosted model).
The schemas are the ones the code sends with each request; this file states them once, with what each side is
responsible for. tests/test_integration_interfaces.py fails when the code and this file differ.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tickercase import catalysts, event_tilt, narrative  # noqa: E402


def contract() -> dict:
    return {
        "contract": "tickercase.model/1",
        "supplier": {"provider": "Anthropic", "endpoint": "POST https://api.anthropic.com/v1/messages (beta, through the anthropic Python SDK)",
                     "default_model": narrative.MODEL, "setting": "TICKERCASE_NARRATIVE_MODEL, TICKERCASE_NARRATIVE_EFFORT",
                     "structured_output": "output_config.format = json_schema; the answer is one JSON text block"},
        "IF.4.1 Narrative Model": {
            "prompt_version": narrative.PROMPT_VERSION,
            "request": "one user message holding the numbered fact table of the case (id, label, value, unit, source), one fact per line, in one language",
            "response_schema": narrative._schema(),
            "units": "the model may change the unit of a fact (0.052 to 5.2 %, 42160000000 to 42.16B or 421.6亿) and round; it may not compute a new number",
            "absence_and_errors": {
                "no key or no SDK": "Narrative.status = not_configured; the case is unchanged",
                "request fails": "Narrative.status = error with the error text; the case is unchanged",
                "the model declines": "Narrative.status = refused",
                "answer does not match the schema": "Narrative.status = error",
            },
            "responsibility": {
                "validation": "TickerCase. narrative.verify marks every sentence: verified, qualitative, cited_elsewhere or unsupported",
                "retry": "none by TickerCase; the supplier's server side fallback is asked for with fallbacks = default",
                "failure_reporting": "TickerCase shows the status and the counts of checked and unsupported sentences on the narrative page",
            },
            "well_formed_and_wrong": "a number that matches no cited fact marks its sentence unsupported; the narrative never changes a number of the case",
        },
        "IF.4.2 Catalyst Proposals": {
            "prompt_version": catalysts.PROMPT_VERSION,
            "request": "two calls: the themes of the company, then the catalysts with their dated events, each citing numbered sources (headlines and 8-K sentences)",
            "themes_schema": catalysts.THEMES_SCHEMA,
            "catalysts_schema": catalysts.CATALYSTS_SCHEMA,
            "units": "effect is one of " + ", ".join(catalysts.EFFECTS) + "; strength is 0 to 3; the model gives no probability and no price",
            "absence_and_errors": {
                "no key, request fails, the model declines, answer does not match the schema": "the proposal carries the status and the error; the register and the main number are unchanged",
                "a value outside the agreed values": "effect becomes none and strength 0, so the event counts for nothing",
                "an event without a usable date": "dropped and counted",
            },
            "responsibility": {
                "validation": "TickerCase. catalysts.check: cited ids exist, an event is dated like one of its sources within one day, the year of the stated timing and every number appear in a cited source",
                "decision": "catalysts.prune keeps what passes and lists what does not, with the finding",
                "retry": "none by TickerCase; server side fallback as for IF.4.1",
                "failure_reporting": "the event page lists every entry left out and why",
            },
            "well_formed_and_wrong": {
                "rule": "points = direction x strength x unit x 0.5^(age / half life), times the open factor for a story that has not ended",
                "unit": event_tilt.UNIT, "half_life_days": event_tilt.HALF_LIFE_DAYS, "max_age_days": event_tilt.MAX_AGE_DAYS,
                "open_factor": event_tilt.OPEN_FACTOR, "max_events": event_tilt.MAX_EVENTS, "cap": event_tilt.CAP,
                "containment": "one catalyst counts once; the sum is cut at the cap and at half of the way to 0 % or 100 %; the index of the methods is kept and shown beside the main number; the user can remove a catalyst and the number returns",
            },
        },
    }


if __name__ == "__main__":
    out = ROOT / "contracts" / "model-v1.json"
    out.write_text(json.dumps(contract(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("wrote", out)
