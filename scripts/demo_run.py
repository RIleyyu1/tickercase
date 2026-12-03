"""Play the demonstration script of docs/demo-script.md on the real page and keep what was seen.

Usage:
    python scripts/demo_run.py primary --mode synthetic                 # no network, no key: the fictional company SYNT
    python scripts/demo_run.py primary --mode live --claim "NVDA will hit $300 in 3 years" [--narrate]
    python scripts/demo_run.py blocked --claim "NVDA will hit $300 in 3 years"   # the market source out of reach (VA.3b)
    python scripts/demo_run.py stored --case <case id> --page nar [--lang zh]    # a stored case on one report page (VA.6)

It starts the page as a person would (`streamlit run app.py`), opens it in a headless Chrome and presses the same keys
as the script for the grader: the sentence, READ, YES, then the evidence pages. Each step writes a screenshot and the
text of the page to <out>/, and `observations.json` lists what was found. Needs Chrome and the `websockets` package.

`blocked` makes the hosts of the market source unreachable for the page process only (a proxy address on which nothing
listens, with every other host exempt) and switches the fallback off, so the failure is not hidden by a stored answer.
`--narrate` presses the narrative key, which sends one paid request to the hosted model.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from measure_runs import CHROME_CANDIDATES, Page, utc, wait_http  # noqa: E402

W, H = 1440, 900
OTHER_HOSTS = "localhost,127.0.0.1,sec.gov,www.sec.gov,data.sec.gov,anthropic.com,api.anthropic.com,cnn.io,polymarket.com,google.com,googleapis.com,gstatic.com"
SYNTHETIC_CLAIM = "SYNT reaches $100 in five years"


class Demo:
    def __init__(self, page: Page, out: Path):
        self.page, self.out, self.n, self.steps = page, out, 0, []

    async def text(self) -> str:
        return await self.page.js("document.querySelector('[data-testid=stMain]') ? document.querySelector('[data-testid=stMain]').innerText : ''") or ""

    async def shot(self, name: str, note: str = "") -> str:
        self.n += 1
        await self.page.idle(first=0.6)
        await asyncio.sleep(1.2)  # the stepped motion of a new page ends
        height = await self.page.js("(() => { const m = document.querySelector('[data-testid=stMain]'); return m ? Math.ceil(m.scrollHeight) : 900; })()") or H
        height = max(H, min(int(height) + 40, 12000))
        await self.page.call("Emulation.setDeviceMetricsOverride", width=W, height=height, deviceScaleFactor=1, mobile=False)
        await asyncio.sleep(0.6)
        data = await self.page.call("Page.captureScreenshot", format="png")
        stem = f"{self.n:02d}_{name}"
        (self.out / f"{stem}.png").write_bytes(base64.b64decode(data["data"]))
        text = await self.text()
        (self.out / f"{stem}.txt").write_text(text, encoding="utf-8")
        await self.page.call("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=False)
        self.steps.append({"step": stem, "note": note, "at": utc(), "characters": len(text)})
        print(f"  {stem}: {len(text)} characters", flush=True)
        return text

    async def has(self, selector: str) -> bool:
        return bool(await self.page.js(f"!!document.querySelector({json.dumps(selector)})"))


async def primary(demo: Demo, url: str, claim: str, lang: str, narrate: bool) -> dict:
    page, seen = demo.page, {}
    await page.call("Page.navigate", url=url)
    await page.wait_for("!!document.querySelector('.st-key-f_claim_text textarea')", limit=90)
    await page.idle(first=1.0)
    await page.click(".st-key-lang label", "EN" if lang == "en" else "中")
    await page.idle()
    await demo.shot("start", "the page as it opens: one sentence")
    await page.click(".st-key-f_claim_text textarea")
    await page.call("Input.insertText", text=claim)
    await page.click(".st-key-btn_s_read button")
    seen["read_pressed"] = time.time()
    ok = await page.wait_for("!!document.querySelector('.st-key-btn_s_yes button')", limit=120)
    seen["confirm_page"] = bool(ok)
    await demo.shot("confirm", "the claim said back in one line, to confirm")
    await page.click(".st-key-btn_s_yes button")
    seen["yes_pressed"] = time.time()
    done = await page.wait_for("!!document.querySelector('.st-key-btn_s_again button') || !!document.querySelector('.st-key-btn_s_retry button')", limit=300)
    seen["answer_seen"] = time.time()
    seen["seconds_yes_to_answer"] = round(seen["answer_seen"] - seen["yes_pressed"], 1)
    seen["reached_answer"] = bool(done) and await demo.has(".st-key-btn_s_again button")
    answer = await demo.shot("answer", "the answer: one word, the main number, three outcomes, three questions")
    seen["answer_first_line"] = " ".join(answer.split())[:300]
    if not seen["reached_answer"]:
        return seen
    await page.click(".st-key-btn_s_ev_number button")
    await page.wait_for("!!document.querySelector('.st-key-nav_data button')", limit=60)
    await demo.shot("methods", "full evidence: the methods behind the number")
    await page.click(".st-key-nav_data button")
    data_text = await demo.shot("data", "full evidence: every source with its time and data mode, and the failed sources")
    seen["data_page_mentions_failure"] = any(w in data_text for w in ("failed", "FAILED", "失败", "WARN"))
    await page.click(".st-key-nav_nar button")
    await demo.shot("narrative", "the narrative page before a narrative is asked for")
    if narrate and await demo.has(".st-key-btn_narrate_current button"):
        await page.click(".st-key-btn_narrate_current button")
        started = time.time()
        await page.idle(first=2.0, limit=240)
        seen["seconds_narrative"] = round(time.time() - started, 1)
        nar = await demo.shot("narrative_written", "the narrative written by the hosted model, each sentence with its seal")
        seen["narrative_head"] = " ".join(nar.split())[:400]
    return seen


async def stored(demo: Demo, url: str, case_id: str, page_name: str, lang: str) -> dict:
    page = demo.page
    await page.call("Page.navigate", url=f"{url}?case={case_id}&p={page_name}")
    await page.wait_for("!!document.querySelector('.st-key-nav_answer button')", limit=90)
    await page.idle(first=1.0)
    if await demo.has(".st-key-lang label"):
        await page.click(".st-key-lang label", "EN" if lang == "en" else "中")
        await page.idle()
    text = await demo.shot(f"stored_{page_name}", f"the stored case {case_id[:8]} on the page {page_name}")
    seals = await page.js("(() => ({all: document.querySelectorAll('.tc-seal').length, bad: document.querySelectorAll('.tc-seal-bad').length}))()")
    return {"case": case_id, "page": page_name, "seals": seals, "page_head": " ".join(text.split())[:600]}


async def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("scenario", choices=["primary", "blocked", "stored"])
    parser.add_argument("--mode", default="synthetic", choices=["synthetic", "live"])
    parser.add_argument("--claim", default="")
    parser.add_argument("--lang", default="en", choices=["en", "zh"])
    parser.add_argument("--narrate", action="store_true")
    parser.add_argument("--case", default="")
    parser.add_argument("--page", default="nar")
    parser.add_argument("--out", default="")
    parser.add_argument("--port", type=int, default=8641)
    parser.add_argument("--case-dir", default="")
    parser.add_argument("--fallback-hours", default="0", help="blocked only: 0 switches the fallback off, 72 is the default of the product")
    parser.add_argument("--only-host", default="", help="blocked only: block this host alone, for example query2.finance.yahoo.com")
    args = parser.parse_args()

    import websockets  # noqa: PLC0415

    mode = "live" if args.scenario == "blocked" else args.mode
    claim = args.claim or (SYNTHETIC_CLAIM if mode == "synthetic" else "NVDA will hit $300 in 3 years")
    out = Path(args.out) if args.out else ROOT / "data" / "demo" / f"{args.scenario}_{mode}"
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, TICKERCASE_BOOT_SCREEN="0", TICKERCASE_SEC_MODE=mode)
    if args.scenario == "stored":
        if args.case_dir:
            env["TICKERCASE_CASE_DIR"] = args.case_dir
    else:
        env["TICKERCASE_CASE_DIR"] = str(out / "cases")
        env["TICKERCASE_UI"] = "simple"
    if args.scenario == "blocked":
        free = OTHER_HOSTS + ("," + ",".join(h for h in ("query1.finance.yahoo.com", "query2.finance.yahoo.com", "fc.yahoo.com")
                                            if h != args.only_host) if args.only_host else "")
        env.update(HTTPS_PROXY="http://127.0.0.1:9", https_proxy="http://127.0.0.1:9", NO_PROXY=free, no_proxy=free,
                   TICKERCASE_FALLBACK_HOURS=args.fallback_hours)
    chrome = next((c for c in CHROME_CANDIDATES if Path(c).is_file()), None)
    if chrome is None:
        raise RuntimeError("Chrome was not found")
    log = open(out / "streamlit.log", "w", encoding="utf-8")
    server = subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(ROOT / "app.py"), "--server.port", str(args.port),
                               "--server.headless", "true", "--browser.gatherUsageStats", "false"],
                              cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
    debug_port = args.port + 1000
    profile = tempfile.mkdtemp(prefix="tc-demo-")
    browser = subprocess.Popen([chrome, "--headless=new", f"--remote-debugging-port={debug_port}", f"--user-data-dir={profile}",
                                "--hide-scrollbars", f"--window-size={W},{H}", "about:blank"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://localhost:{args.port}/"
    record = {"scenario": args.scenario, "mode": mode, "claim": claim, "language": args.lang, "started_at": utc(),
              "fallback_hours": args.fallback_hours if args.scenario == "blocked" else None, "only_host": args.only_host or None}
    try:
        wait_http(url + "_stcore/health")
        wait_http(f"http://127.0.0.1:{debug_port}/json")
        tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{debug_port}/json").read())
        ws_url = next(t["webSocketDebuggerUrl"] for t in tabs if t["type"] == "page")
        async with websockets.connect(ws_url, max_size=64 * 1024 * 1024) as ws:
            page = Page(ws)
            await page.call("Runtime.enable")
            await page.call("Emulation.setFocusEmulationEnabled", enabled=True)
            await page.call("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=False)
            demo = Demo(page, out)
            if args.scenario == "stored":
                record["seen"] = await stored(demo, url, args.case, args.page, args.lang)
            else:
                record["seen"] = await primary(demo, url, claim, args.lang, args.narrate)
            record["steps"] = demo.steps
            await page.call("Browser.close")
    finally:
        record["finished_at"] = utc()
        cases = sorted((out / "cases").glob("*.json")) if (out / "cases").is_dir() else []
        if cases:
            case = json.loads(cases[-1].read_text(encoding="utf-8"))
            record["case"] = {"case_id": case.get("case_id"), "status": case.get("status"),
                              "provider_errors": [[e.get("provider_id"), e.get("code")] for e in case.get("provider_errors", [])],
                              "data_modes": case.get("data_modes"), "stale_sources": case.get("stale_sources"),
                              "main_number": (case.get("oracle") or {}).get("low")}
        (out / "observations.json").write_text(json.dumps(record, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        for proc in (browser, server):
            try:
                proc.terminate()
                proc.wait(timeout=10)
            except Exception:
                proc.kill()
        log.close()
    print(json.dumps({k: v for k, v in record.items() if k != "steps"}, indent=1, ensure_ascii=False)[:3000])
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
