"""Build docs/prompt-log.md from the session transcripts of the AI coding assistant (Lab Manual 13.1 and 13.6.1).

Usage:
    python scripts/build_prompt_log.py <folder with the .jsonl transcripts> [--out docs/prompt-log.md]

The transcripts are the files Claude Code writes while a session runs (one JSON line per message, with a UTC time).
This script copies every message the developer typed, in order, and joins it with the notes below. The prompt text and
its time come from the transcript and are not edited; a prompt longer than 240 characters is cut and marked with "…".
The notes (chapter, what the prompt led to, review) were written on 2026-12-02 from the commit history, the replies in
the same transcripts and the handoff notes of each round. They are the only part of the log written after the fact,
and the log says so.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUT = 240

# kind: G generation asked for, R review by the developer, D decision on a choice or an assumption the assistant put,
#       X the developer sends work back or reports a defect, Q question about the product or the work, P release.
# Keyed by the minute of the prompt (UTC). chapter = the Lab Manual chapter whose increment was open on that day.
NOTES: dict[str, tuple[str, str, str]] = {
    "2026-10-06T21:49": ("3", "P", "Team PR with the latest version (v0.9.0, PR #4, merged the same day); the demo film stays out of the team repository."),
    "2026-10-06T21:54": ("3", "X", "Developer's finding: 10 of 22 English narrative sentences passed the number check. Cause found: the verdicts had been stored under the rules of an older version. Led to v0.10.1 (9651e4d): stored narratives are checked again with the current rules."),
    "2026-10-06T22:01": ("3", "D", "Fixes A and B accepted (v0.10.0 d00eab6, v0.10.1 9651e4d; team PR #5 and #6). Standing rule set by the developer: the personal repository is updated with every team PR."),
    "2026-10-06T22:10": ("3", "G", "A demonstration script for the team and a one-page explanation of the methods M1 to M4 (course material, no code)."),
    "2026-10-07T03:13": ("3", "R", "Developer runs the latest version locally."),
    "2026-10-07T15:42": ("3", "R", "Developer runs the product locally."),
    "2026-10-09T17:15": ("3", "R", "Developer runs the product locally."),
    "2026-10-18T23:09": ("4-5", "G", "Chapters 4 and 5: IDEF0 A-0 and A0, system requirements document (SR.1 and 24 functional, 9 non-functional requirements) in Innoslate, report Sections 18 to 24."),
    "2026-10-19T00:33": ("4-5", "R", "Developer asks for a summary of what was changed."),
    "2026-10-19T00:36": ("4-5", "Q", "The three attributes Correct, Feasible and Necessary of the Innoslate quality check are set by a person; the developer asks what they are."),
    "2026-10-19T00:38": ("4-5", "R", "Developer asks for a checklist to go through the requirements one by one, and whether the report says so."),
    "2026-10-19T00:58": ("4-5", "X", "Defect found by the developer in use: the horizon had no limits (1 day, 999 days). Led to v0.10.2 (b870d81): horizons from one month to ten years, past deadlines blocked. The limits were the assistant's proposal; the developer accepted them on 2026-10-25."),
    "2026-10-25T20:01": ("6-7", "R", "Commit, then a local run for the developer's review."),
    "2026-10-25T20:11": ("6-7", "X", "Defect found by the developer in review: a new claim kept the values of the claim before it, and BE was not read as a ticker. Led to v0.10.2 (63b2124)."),
    "2026-10-25T20:27": ("6-7", "G", "Chapters 6 and 7: flow trace (OA.17 to OA.21), 23 sub-functions, function hierarchy, N-squared diagram, 43 requirements, report Sections 25 to 30."),
    "2026-10-25T21:51": ("6-7", "P", "Accepted after review: \"checked, no problems\". v0.10.2 pushed; team PR #7."),
    "2026-10-25T22:06": ("6-7", "R", "Developer asks for an audit of the report against the rubric. Led to a revision of the Chapter 1 to 7 report."),
    "2026-10-26T02:25": ("6-7", "G", "Direction for two versions: market structure (v0.11.0, 7284bff) and the catalyst register (v0.12.0, f1d179e). The developer's own assumption: news about a stock's growth points matters beside the classic parameters. (Sent three times.)"),
    "2026-10-26T16:03": ("6-7", "X", "Defect met by the developer in the review run: a stored draft without the new field peer_tickers raised a validation error. Fixed before v0.11.0 was committed. (Sent three times.)"),
    "2026-10-26T16:04": ("6-7", "R", "Restart for the review. (Sent three times.)"),
    "2026-10-26T16:15": ("6-7", "P", "v0.11.0 accepted after review: \"review done\". Next version asked for: the catalyst register. (Sent three times.)"),
    "2026-10-26T16:48": ("6-7", "X", "Developer could not follow the tape: on a day the stock fell, its own part read +3.8. Cause: the column heads stood one column to the left of their numbers. Led to v0.12.1 (a4f8fdc)."),
    "2026-10-26T23:07": ("6-7", "R", "Restart so that the developer can review the change."),
    "2026-10-26T23:33": ("6-7", "P", "Accepted: \"no problems, upload this version\". v0.11.0 to v0.12.1 pushed; team PR #8."),
    "2026-10-26T23:43": ("6-7", "X", "The developer rejects the form of the page: one long page with every unit is too complex. Led to v0.13.0 (389eec2): one step per page."),
    "2026-10-28T20:10": ("6-7", "R", "Restart and a list of what to review."),
    "2026-10-28T20:38": ("6-7", "P", "v0.13.0 pushed; team PR #9."),
    "2026-10-28T21:27": ("8-9", "R", "Review by four reviewer agents, each in one role (retail investor, professional investor, economist, passer-by), set up by the developer. They use the live product and report defects and scores."),
    "2026-10-28T22:15": ("8-9", "D", "Decision: two versions of defect fixes first, design questions later. First group of fixes: v0.13.1."),
    "2026-10-28T22:26": ("8-9", "X", "Second group of fixes, then the agents test every listed defect again and look for new ones."),
    "2026-10-28T23:22": ("8-9", "X", "All findings of round 2 go into v0.13.2, then another round."),
    "2026-10-29T00:09": ("8-9", "X", "Round 3 findings fixed, then tested again."),
    "2026-10-29T01:02": ("8-9", "Q", "Developer asks why every round finds new defects. Answer recorded in the transcript: most were old and reached only now; the fixes had been made where reported and not by class."),
    "2026-10-29T01:03": ("8-9", "X", "Round 4: each finding fixed as a class, with a test that scans every report page (tests/test_page_scan.py). v0.13.2 (in 389eec2)."),
    "2026-10-29T02:09": ("8-9", "R", "Health check of the latest version, then a restart for the developer."),
    "2026-11-01T16:49": ("8-9", "G", "Chapters 8 and 9: subsystems C.1 to C.6, 22 components, system specification (23), component requirements of C.2 (16), report Sections 31 to 37 and the update of the older sections."),
    "2026-11-01T18:13": ("8-9", "R", "Developer asks whether everything is changed and the rubric is met."),
    "2026-11-01T18:14": ("8-9", "G", "Two figures added to the report."),
    "2026-11-04T16:48": ("8-9", "R", "Local start."),
    "2026-11-04T16:50": ("8-9", "R", "Local start."),
    "2026-11-10T22:19": ("8-9", "G", "Milestone Check 2: v0.14.0 (23552c2, b70d9c4): A2 as one module with its ICOM signature, traceability table, API contract, tests named by requirement ID, CI workflow; and the walkthrough video with three speaker scripts."),
    "2026-11-15T18:44": ("10", "G", "Chapter 10: scenarios SC.1 and SC.2 in Innoslate, v0.15.0 (36a3147) timing recorder, 30 measured live runs, report Sections 38 to 45."),
    "2026-11-16T00:23": ("10", "R", "Developer asks whether the Chapter 1 to 10 report meets every item of the rubric."),
    "2026-11-16T01:09": ("10", "G", "Developer asks for a design that a reader without knowledge of stocks can use. The assistant proposes; nothing is built before the answers below."),
    "2026-11-16T01:29": ("10", "D", "Decisions: the simple view is the default, the expert view stays, the style stays, Chinese and English side by side."),
    "2026-11-16T01:39": ("10", "D", "Decision: percentages everywhere; the other proposals accepted. Led to v0.16.0 (b1ea4ce)."),
    "2026-11-16T01:59": ("10", "R", "Review by five reviewer agents under the rules of the earlier rounds."),
    "2026-11-16T02:26": ("10", "D", "Decision: option one of the fixes proposed. Led to v0.16.1 (c906de4)."),
    "2026-11-17T16:45": ("10", "R", "Local run for review."),
    "2026-11-17T16:50": ("10", "X", "Developer's finding: the departure of NVDA's chief executive does not show in the product. Asks whether a causal loop diagram for each company is feasible. Not built; led to v0.20.0 below."),
    "2026-11-17T16:53": ("10", "X", "The developer rejects the headline: a range as wide as NVDA's has no value as a reference. Led to v0.17.0 (65548e1)."),
    "2026-11-17T16:54": ("10", "D", "Decision: the main number comes from the two market methods (the second of two proposals)."),
    "2026-11-17T17:33": ("10", "X", "The developer rejects \"not part of the main number\" for the history and the peer rate: they join with a small weight, and a backtest is added. Led to the backtest (2fb42aa) and v0.18.0 (9100696)."),
    "2026-11-17T22:10": ("10", "D", "Decision: the weights may move toward the backtest. Led to v0.18.1 (b73c1a2): the history holds 30 %."),
    "2026-11-17T23:02": ("10", "Q", "Developer asks how the share of each method in the index is set."),
    "2026-11-17T23:03": ("10", "Q", "Developer asks for the reasons behind the three weights."),
    "2026-11-17T23:04": ("10", "Q", "Developer asks whether these weights fit the backtest best. They do not: the answer and the reason for stopping short are in docs/method-backtest.md."),
    "2026-11-17T23:05": ("10", "X", "The developer rejects the plain simple view: more motion, less small print. Led to v0.19.0 (a199466)."),
    "2026-11-17T23:54": ("10", "X", "Developer's finding: the event page does not hold the dismissal. Cause: the register is written only on request and had no kind for a change of leader. Led to v0.20.0 (f889a44)."),
    "2026-11-17T23:56": ("10", "Q", "The key of the hosted model had expired."),
    "2026-11-17T23:58": ("10", "D", "Key replaced by the developer; after a successful check the three proposed steps go ahead."),
    "2026-11-18T22:48": ("10", "G", "First wording of the next prompt."),
    "2026-11-18T22:50": ("10", "G", "Direction: the model picks the important news of the catalyst page and they enter the number as an index; the page gets simpler. Led to v0.21.0 (a080c92). The assistant proposed that the model gives a score and code converts it by a fixed rule with a limit of 5 points; accepted."),
    "2026-11-18T23:15": ("10", "G", "Direction: animation and style of the page with Google Stitch. Led to v0.22.0 (7a06913)."),
    "2026-11-18T23:27": ("10", "R", "Stitch configured by the developer; the task goes on."),
    "2026-11-21T23:13": ("11-12", "G", "Pasted text on what an investor should know (five fields). Input to v0.23.0."),
    "2026-11-21T23:17": ("11-12", "X", "The developer finds the threshold of the expert view too high and widens the goal to every retail investor: know what the probability means and why to invest. Led to v0.23.0 (b557367) and to need N13."),
    "2026-11-21T23:21": ("11-12", "D", "Decisions on three proposals: 1 removed, 2 adopted, 3 yes."),
    "2026-11-21T23:25": ("11-12", "D", "Decision: the card \"if you buy today and hold until the deadline\" is open by default."),
    "2026-11-22T00:42": ("11-12", "P", "v0.23.0 pushed. Direction for Chapters 11 and 12: trade study D.1 and v0.24.0 (982ab78), risk assessment and v0.25.0 (cd46b96), report Sections 46 to 55."),
    "2026-11-22T01:36": ("11-12", "D", "Decision: the proposed importance tiers, hours and scale ends are agreed. The risk ratings are left to the assistant (\"you decide\"). No person rated the risks; see the gaps below."),
    "2026-11-22T03:09": ("11-12", "R", "Local run for the developer's review."),
    "2026-11-22T03:14": ("11-12", "X", "The developer rejects the wording: the small print and the three title lines read as written by a model; each card should also say its point in everyday words. Led to v0.26.0 (12059ff)."),
    "2026-11-22T03:42": ("11-12", "G", "Direction: the English text first, for the judges of the final demonstration."),
    "2026-11-24T16:37": ("11-12", "P", "Commit of v0.26.0, then a local run for review."),
    "2026-11-27T23:57": ("11-12", "Q", "Developer asks whether this version is easy to demonstrate."),
    "2026-11-27T23:58": ("11-12", "R", "Live demonstration, English page; the big news card is checked against the use case first."),
    "2026-11-28T00:03": ("11-12", "R", "Local run for the developer's review."),
    "2026-11-28T00:16": ("11-12", "G", "The English text of every page revised with the humanizer skill."),
    "2026-11-28T19:52": ("11-12", "X", "Developer's finding: NBIS and ANT cannot be run. Cause: only the annual report 10-K was read; ANT has filed no financial report."),
    "2026-11-28T19:54": ("11-12", "G", "Direction: fix the class of NBIS. Led to v0.27.0 (a48a5ef): annual reports 20-F and 40-F."),
    "2026-11-28T20:14": ("11-12", "D", "Decision: no currency conversion. A company that reports in another currency stays without an answer. The demonstration uses this version."),
    "2026-11-30T00:00": ("13-14", "Q", "Developer asks whether GitHub holds the latest version (v0.27.0 pushed, team PR #14)."),
    "2026-11-30T05:49": ("13-14", "X", "Developer's finding while rehearsing: the two big news cards both show a fall, the departure and the return. Cause: the card measures the two days around the first headline, and it does not tell a departure from a return. Not fixed; recorded as defect ID.9 in docs/integration.md."),
    "2026-11-30T05:51": ("13-14", "Q", "Developer asks why the return is not in the number. The register was last written on 2026-11-18."),
    "2026-11-30T05:55": ("13-14", "X", "Error met by the developer on UPDATE. Cause: the page process had run since 2026-11-24 and reloaded a changed module, so two versions of one class lived in it. Cured by a restart; recorded as defect ID.10."),
    "2026-11-30T15:54": ("13-14", "R", "Local run."),
    "2026-11-30T16:35": ("13-14", "R", "Local run again."),
    "2026-12-02T23:24": ("13-14", "G", "Chapters 13 and 14: this log, the consolidated traceability, the integration record, the verification plan and results, the handover package, the model updated to as built, report Sections 56 onward."),
}

# Prompts left out of the table, by the minute they were sent, with the reason. Counted in the summary.
LEFT_OUT = {
    "film": "demonstration film and its music (course presentation material)",
    "presentation": "presentation scripts, poster, peer review forms and the Milestone 2 voice recordings",
    "mail": "a reply to an e-mail",
    "operation": "logins, uploads to Drive and file locations",
}
LEFT_OUT_AT = {
    "2026-10-06T19:17": "film", "2026-10-06T19:49": "film", "2026-10-06T19:55": "film", "2026-10-06T20:49": "film", "2026-10-06T21:05": "film",
    "2026-10-19T00:31": "operation", "2026-10-26T16:43": "operation", "2026-10-25T20:47": "operation", "2026-10-25T21:31": "operation",
    "2026-10-30T02:44": "presentation", "2026-10-30T03:12": "presentation", "2026-10-30T03:16": "presentation",
    "2026-11-01T23:24": "operation",
    "2026-11-04T17:03": "presentation", "2026-11-04T17:16": "presentation", "2026-11-04T17:36": "presentation", "2026-11-04T17:40": "presentation",
    "2026-11-04T21:37": "presentation", "2026-11-08T19:02": "presentation", "2026-11-08T19:05": "presentation",
    "2026-11-10T22:59": "operation", "2026-11-10T23:13": "presentation", "2026-11-10T23:55": "presentation", "2026-11-11T00:03": "presentation",
    "2026-11-11T00:09": "presentation", "2026-11-11T00:14": "presentation", "2026-11-12T00:09": "presentation", "2026-11-12T03:47": "presentation",
    "2026-11-16T00:32": "operation",
    "2026-11-18T23:55": "mail", "2026-11-18T23:56": "mail", "2026-11-18T23:58": "mail",
    "2026-11-28T00:15": "presentation", "2026-11-28T22:14": "presentation", "2026-11-29T00:48": "presentation", "2026-11-29T19:35": "presentation",
    "2026-11-29T20:05": "presentation", "2026-11-30T00:04": "presentation", "2026-11-30T05:35": "presentation",
    "2026-11-30T16:40": "operation", "2026-11-30T16:41": "operation", "2026-12-03T00:42": "operation",
}
KINDS = {"G": "generation asked for", "R": "review by the developer", "D": "decision", "X": "sent back or defect reported",
         "Q": "question", "P": "accepted and released"}


def typed_prompts(folder: Path) -> list[dict]:
    rows = []
    for f in sorted(folder.glob("*.jsonl")):
        with f.open("r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"type":"user"' not in line and '"type": "user"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except Exception:
                    continue
                if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain"):
                    continue
                c = (d.get("message") or {}).get("content")
                texts = []
                if isinstance(c, str):
                    texts.append(c)
                elif isinstance(c, list):
                    if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
                        continue
                    texts += [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"]
                t = "\n".join(texts)
                t = re.sub(r"<system-reminder>.*?</system-reminder>", "", t, flags=re.S)
                t = re.sub(r"<ide_[a-z_]+>.*?</ide_[a-z_]+>", "", t, flags=re.S).strip()
                if not t or t.startswith(("<task-notification", "<local-command", "Caveat:", "[Request interrupted")):
                    continue
                if "This session is being continued from a previous conversation" in t[:400]:
                    continue   # written by the tool when a long session is summarised, not by the developer
                m = re.search(r"<command-name>(/[^<]+)</command-name>(?:\s*<command-args>(.*?)</command-args>)?", t, flags=re.S)
                if m:
                    t = (m.group(1) + " " + (m.group(2) or "")).strip()
                t = re.sub(r"<pasted_content[^>]*>|</pasted_content[^>]*>", "", t).strip()
                rows.append({"ts": d.get("timestamp") or "", "session": f.stem[:8], "text": t})
    rows.sort(key=lambda r: r["ts"])
    return rows


def cell(text: str) -> str:
    text = " ".join(text.split()).replace("|", "\\|")
    text = re.sub(r"[A-Za-z]:\\\\?[^\s\"]+", "[local path]", text)
    return text if len(text) <= CUT else text[:CUT] + "…"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("transcripts")
    parser.add_argument("--out", default=str(ROOT / "docs" / "prompt-log.md"))
    parser.add_argument("--head", default=str(ROOT / "docs" / "prompt-log-head.md"))
    parser.add_argument("--without-text", action="store_true", help="leave the typed text out (the public copy); the course report holds it")
    args = parser.parse_args()
    rows = typed_prompts(Path(args.transcripts))
    kept, left, unknown = [], Counter(), []
    previous = None
    repeats = 0
    for r in rows:
        minute = r["ts"][:16]
        if previous is not None and r["text"] == previous["text"] and r["ts"][:13] == previous["ts"][:13]:
            repeats += 1
            continue
        previous = r
        if minute in LEFT_OUT_AT:
            left[LEFT_OUT_AT[minute]] += 1
        elif minute in NOTES:
            kept.append((r, NOTES[minute]))
        else:
            unknown.append(r)
    lines = []
    head = Path(args.head)
    if head.exists():
        lines.append(head.read_text(encoding="utf-8").rstrip() + "\n")
    lines.append("## The log\n")
    lines.append("| No. | Time (UTC) | Chapter | Kind | Prompt, as typed | What it led to, and the review |")
    lines.append("|---|---|---|---|---|---|")
    for i, (r, (chapter, kind, note)) in enumerate(kept, start=1):
        lines.append(f"| {i} | {r['ts'][:16].replace('T', ' ')} | {chapter} | {KINDS[kind]} | {'(text in the course report)' if args.without_text else cell(r['text'])} | {note} |")
    lines.append("")
    lines.append("## Counts made by the script\n")
    by_kind = Counter(n[1] for _, n in kept)
    by_chapter = Counter(n[0] for _, n in kept)
    lines.append(f"- Typed prompts in the transcripts: {len(rows)}, from {rows[0]['ts'][:10]} to {rows[-1]['ts'][:10]}, in "
                 f"{len({r['session'] for r in rows})} sessions. Sent again unchanged within the hour and counted once: {repeats}.")
    lines.append(f"- In the table: {len(kept)}. " + ", ".join(f"{KINDS[k]} {by_kind[k]}" for k in "GRDXQP") + ".")
    lines.append("- By chapter: " + ", ".join(f"Chapter {c}: {by_chapter[c]}" for c in ("3", "4-5", "6-7", "8-9", "10", "11-12", "13-14")) + ".")
    lines.append(f"- Left out: {sum(left.values())}. " + "; ".join(f"{left[k]} about {LEFT_OUT[k]}" for k in LEFT_OUT if left[k]) + ".")
    if unknown:
        lines.append(f"- Without a note: {len(unknown)} (listed below as typed).")
        for r in unknown:
            lines.append(f"  - {r['ts'][:16]} {cell(r['text'])}")
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(rows)} prompts, {len(kept)} in the table, {sum(left.values())} left out, {repeats} repeats, {len(unknown)} without a note")
    for r in unknown:
        print("  no note:", r["ts"][:16], " ".join(r["text"].split())[:90])
    print(dict(by_kind), dict(by_chapter))
    return 0


if __name__ == "__main__":
    sys.exit(main())
