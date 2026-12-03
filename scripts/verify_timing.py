"""Verification activity VA.1 (docs/verification.md, requirement StR11.4): the statistics of the timed live runs.

    python scripts/verify_timing.py data/timings/ch14_va1 [--out docs/verification/va1_result.json]

Reads the files that scripts/measure_runs.py wrote (runs/run_NN.json, timelines/*.json, cases/*.json) and prints, for
the time from RUN pressed to the report ready: the 90th percentile by nearest rank, the largest value, the mean with
its one-sided 95 % upper confidence bound (Student t), and the pass or fail of each part of the criterion. It also
counts the requests to each outside host, the answers that were refused or throttled, and the runs with a failed
source or a stored answer.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import Counter
from pathlib import Path

T95 = {9: 1.833, 19: 1.729, 29: 1.699}   # one-sided 95 % points of Student t for the sample sizes used here


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    parser.add_argument("--out", default="")
    parser.add_argument("--limit", type=float, default=30.0)
    parser.add_argument("--worst", type=float, default=45.0)
    args = parser.parse_args()
    folder = Path(args.folder)
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((folder / "runs").glob("run_*.json"))]
    times, failed = [], []
    for r in runs:
        if r.get("completed") and "t_report_ready" in r and "t_run_pressed" in r:
            times.append(r["t_report_ready"] - r["t_run_pressed"])
        else:
            failed.append(r.get("run"))
    n = len(runs)
    values = sorted(times + [float("inf")] * len(failed))     # a run that did not reach the report counts as longer than any
    rank = math.ceil(0.9 * n)
    p90 = values[rank - 1] if values else float("nan")
    mean = statistics.fmean(times) if times else float("nan")
    sd = statistics.stdev(times) if len(times) > 1 else float("nan")
    t = T95.get(len(times) - 1)
    upper = mean + t * sd / math.sqrt(len(times)) if t and not failed else float("inf")

    cases = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((folder / "cases").glob("*.json"))] if (folder / "cases").is_dir() else []
    with_errors = sum(1 for c in cases if c.get("provider_errors"))
    with_stale = sum(1 for c in cases if c.get("stale_sources"))
    error_codes = Counter(f"{e.get('provider_id')}:{e.get('code')}" for c in cases for e in c.get("provider_errors", []))
    numbers = [c["oracle"]["low"] for c in cases if c.get("oracle") and c["oracle"].get("low") is not None]

    hosts, retries, a2, details = Counter(), 0, [], Counter()
    for p in sorted((folder / "timelines").glob("*_evaluate_*.json")) if (folder / "timelines").is_dir() else []:
        try:
            timeline = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        detail = timeline.get("detail") or {}
        details[f"{detail.get('status')}, source errors {detail.get('source_errors')}"] += 1
        for s in timeline.get("spans", []):
            if s.get("stage") == "request":
                hosts[s["participant"]] += 1
                retries += int(s.get("attempt", 1) > 1)
            elif s.get("stage") == "retry wait":
                retries += 1
            elif s.get("participant") == "C.2" and s.get("depth") == 1:
                a2.append(s["end"] - s["start"])

    result = {
        "runs": n, "completed": len(times), "not_completed": failed,
        "seconds": [round(x, 2) for x in times],
        "p90_nearest_rank": None if math.isinf(p90) else round(p90, 2), "p90_rank": rank,
        "max": round(max(times), 2) if times else None, "min": round(min(times), 2) if times else None,
        "mean": round(mean, 2), "sd": round(sd, 2), "upper_95_of_mean": None if math.isinf(upper) else round(upper, 2),
        "runs_over_limit": sum(1 for x in values if x > args.limit),
        "criterion": {"p90_at_most_30": p90 <= args.limit, "max_at_most_45": bool(values) and values[-1] <= args.worst,
                      "upper_bound_of_mean_at_most_30": upper <= args.limit},
        "cases": len(cases), "cases_with_a_failed_source": with_errors, "cases_with_a_stored_answer": with_stale,
        "source_errors": dict(error_codes), "requests_by_host": dict(hosts), "requests_sent_again_or_waited_on": retries,
        "timelines_by_status": dict(details),
        "a2_seconds": {"mean": round(statistics.fmean(a2), 2), "max": round(max(a2), 2), "over_20": sum(1 for x in a2 if x > 20)} if a2 else None,
        "main_number_min_max": [round(min(numbers), 4), round(max(numbers), 4)] if numbers else None,
        "first_run_started": runs[0].get("started_at") if runs else None, "last_run_started": runs[-1].get("started_at") if runs else None,
    }
    result["criterion"]["pass"] = all(result["criterion"].values())
    print(json.dumps(result, indent=1))
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
