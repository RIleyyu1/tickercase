"""Verification activity VA.4 (docs/verification.md, requirement SR.1.6.2): plant one wrong number in every
sentence of the stored narratives and count how many the narrative checker flags.

Usage:
    python scripts/verify_narrative_check.py [--cases data/cases] [--seed 5151] [--out docs/verification/va4_result.json]

The evaluation set is every sentence with at least one number in the narratives that the hosted model wrote on live
cases and that are stored in the case folder. In each sentence one number is replaced by the value times a factor
drawn from FACTORS with a fixed seed, the unit kept. A draw is taken again when the new value lies within 2 % of a
number of the facts the sentence cites or of the claim's own numbers: such a value would not be wrong. That test is
made here with plain arithmetic, apart from the checker. The checker (`tickercase.narrative.verify`) then marks the
changed sentence against the fact table stored with the narrative.

Detection = the changed sentence is marked "unsupported" or "cited_elsewhere". The script prints the detection rate
and its exact one-sided 95 % lower confidence bound (Clopper and Pearson), and lists every miss.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from tickercase.models import CaseResult, NarrativeSentence  # noqa: E402
from tickercase.narrative import CONTEXT_LABELS, SCALES, _fact_numbers, numbers_in, verify  # noqa: E402

FACTORS = (Decimal("0.5"), Decimal("0.8"), Decimal("1.25"), Decimal("2"), Decimal("10"))
FLAGGED = ("unsupported", "cited_elsewhere")


def lower_bound(successes: int, n: int, alpha: float = 0.05) -> float:
    """Exact one-sided lower confidence bound of a proportion (Clopper and Pearson), by bisection on the binomial tail."""
    if successes == 0:
        return 0.0
    if successes == n:
        return alpha ** (1.0 / n)
    from math import comb

    def tail(p: float) -> float:   # P(X >= successes) under p
        return sum(comb(n, k) * p ** k * (1 - p) ** (n - k) for k in range(successes, n + 1))

    lo, hi = 0.0, successes / n
    for _ in range(200):
        mid = (lo + hi) / 2
        if tail(mid) < alpha:
            lo = mid
        else:
            hi = mid
    return lo


def forms(value: Decimal, unit: str) -> list[Decimal]:
    """The plain values a written number may stand for: with its scale word, as a percentage and as a share."""
    if unit in SCALES:
        return [value * SCALES[unit]]
    return [value, value / 100, value * 100]


def near(value: Decimal, unit: str, pool: list[Decimal]) -> bool:
    for v in forms(value, unit):
        for c in pool:
            for cand in (c, -c):
                if cand == 0 and v == 0:
                    return True
                if cand != 0 and abs(v - cand) / abs(cand) <= Decimal("0.02"):
                    return True
                if abs(v - cand) <= Decimal("0.51"):   # whole percentages and small counts written rounded
                    return True
    return False


def write_number(value: Decimal, like: str) -> str:
    """The new value written with as many decimals as the number it replaces."""
    digits = like.replace(",", "").replace("−", "-").replace("+", "").strip()
    decimals = len(digits.split(".")[1]) if "." in digits else 0
    text = f"{value:.{decimals}f}"
    return text


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cases", default=str(ROOT / "data" / "cases"))
    parser.add_argument("--seed", type=int, default=5151)
    parser.add_argument("--out", default=str(ROOT / "docs" / "verification" / "va4_result.json"))
    args = parser.parse_args()
    rng = random.Random(args.seed)

    narratives = []
    seen = set()
    for path in sorted(Path(args.cases).glob("*.json")):
        try:
            case = CaseResult.model_validate_json(path.read_text(encoding="utf-8"))
        except Exception:
            continue
        for n in list(case.narratives.values()) + ([case.narrative] if case.narrative else []):
            if n is None or n.status != "ok" or not n.facts:
                continue
            key = (n.cache_key, n.created_at.isoformat())
            if key in seen:
                continue
            seen.add(key)
            narratives.append((path.stem, case.confirmed_claim.values.ticker if getattr(case, "confirmed_claim", None) else "", n))

    trials = []
    unchanged_verified = unchanged_total = 0
    for case_id, ticker, n in narratives:
        context = [x for f in n.facts if f.label_en in CONTEXT_LABELS for x in _fact_numbers(f)]
        by_id = {f.id: f for f in n.facts}
        for section, sentences in n.sections.items():
            for index, s in enumerate(sentences):
                lang = "zh" if s.zh else "en"
                text = s.zh or s.en
                found = numbers_in(text)
                if not found:
                    continue
                original = NarrativeSentence(**{lang: text}, fact_ids=list(s.fact_ids))
                verify([original], n.facts)
                unchanged_total += 1
                unchanged_verified += original.status == "verified"
                cited = [x for i in s.fact_ids if i in by_id for x in _fact_numbers(by_id[i])] + context
                order = list(range(len(found)))
                rng.shuffle(order)
                planted = None
                for pick in order:
                    raw, value, unit = found[pick]
                    if value == 0:
                        continue
                    for _ in range(10):
                        new_value = value * rng.choice(FACTORS)
                        if not near(new_value, unit, cited):
                            planted = (raw, value, unit, new_value)
                            break
                    if planted:
                        break
                if planted is None:
                    trials.append(dict(case=case_id, ticker=ticker, section=section, index=index, language=lang, planted=None,
                                       status="no_wrong_value_found", text=text))
                    continue
                raw, value, unit, new_value = planted
                digits = raw[: len(raw) - len(unit)].strip()
                changed_text = text.replace(raw, raw.replace(digits, write_number(new_value, digits), 1), 1)
                changed = NarrativeSentence(**{lang: changed_text}, fact_ids=list(s.fact_ids))
                verify([changed], n.facts)
                trials.append(dict(case=case_id, ticker=ticker, section=section, index=index, language=lang, original=raw,
                                   planted=str(new_value), status=changed.status, text=changed_text, fact_ids=list(s.fact_ids)))

    usable = [t for t in trials if t["planted"] is not None]
    flagged = [t for t in usable if t["status"] in FLAGGED]
    misses = [t for t in usable if t["status"] not in FLAGGED]
    n_trials = len(usable)
    rate = len(flagged) / n_trials if n_trials else 0.0
    bound = lower_bound(len(flagged), n_trials) if n_trials else 0.0
    summary = dict(seed=args.seed, narratives=len(narratives), sentences_with_numbers=len(trials), trials=n_trials,
                   without_a_wrong_value=len(trials) - n_trials, flagged=len(flagged), misses=len(misses), detection_rate=rate,
                   lower_bound_95=bound, unchanged_sentences=unchanged_total, unchanged_marked_verified=unchanged_verified,
                   by_status={k: sum(1 for t in usable if t["status"] == k) for k in sorted({t["status"] for t in usable})},
                   by_language={k: sum(1 for t in usable if t["language"] == k) for k in ("zh", "en")})
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(summary=summary, misses=misses), ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    for t in misses:
        print("MISS", t["case"][:8], t["section"], t["index"], t["original"], "->", t["planted"], "|", t["text"][:160])
    return 0


if __name__ == "__main__":
    sys.exit(main())
