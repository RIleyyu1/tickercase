"""TickerCase Streamlit page: one claim sentence -> public data -> probability report with layered evidence.

Run: streamlit run app.py
One script laid out as a console (v0.9), one step per page since v0.13: three input steps (the claim,
checking and confirming every input, the run) and seven report pages (answer, methods, market, events,
fundamentals, narrative, data), with step keys at the top and back / next at the bottom. The bridge
switches between the case, the history and the setup-and-guide page, and between Chinese and English.
The look lives in tickercase/ui.
"""

from __future__ import annotations

import json
import os
import re
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Optional

import altair as alt
import pandas as pd
import streamlit as st

from tickercase import __version__
from tickercase.config import REPO_ROOT, load_settings, write_env_value
from tickercase.fmt import pct, prob
from tickercase.http_client import validate_user_agent
from tickercase.models import VERDICT_DISPLAY_ZH, CaseResult, ClaimDraft, Confirmation, PlainReport, ReferenceSnapshot, Text
from tickercase.narrative import estimate_cost, recheck
from tickercase.oracle import event_move, p_end_above, p_touch, scenario
from tickercase.providers.options import iv_at
from tickercase.service import CLAIM_TEXT_PREFIX, DEFAULT_PREFIX, CaseService
from tickercase.storage import CaseStore
from tickercase import plain
from tickercase.calculations import deadline_from
from tickercase.ui import cockpit as ck
from tickercase.ui import simple as sm
from tickercase.ui.kline import kline_html
from tickercase.validation import ConfirmationError, confirm, confirmation_state, fingerprint, validate_draft

# ------------------------------------------------------------------ text (zh, en)

S = {
    # ---- simple view (v0.16.0)
    "ui": ("界面", "View"),
    "ui_simple": ("简单", "Simple"),
    "ui_expert": ("专家", "Expert"),
    "s_placeholder": ("例如：英伟达三年内会涨到 300 美元", "For example: NVDA will hit $300 in 3 years"),
    "s_claim_label": ("一句关于股票价格的话", "One sentence about a stock price"),
    "s_read": ("看看可能性 →", "See the odds →"),
    "s_try": ("试试：", "Try: "),
    "s_confirm_h": ("你是这个意思，对吗？", "Did we read it right?"),
    "s_you_wrote": ("你写的是：", "You wrote: "),
    "s_yes": ("对，开始查", "Yes, look it up"),
    "s_edit": ("改一下", "Change it"),
    "s_edit_done": ("收起", "Hide"),
    "s_more": ("更多假设", "More assumptions"),
    "s_back": ("◀ 换一句话", "◀ Another sentence"),
    "s_missing": ("还缺{what}，请在下面填上。", "Still needed: {what}. Please fill it in below."),
    "s_m_target": ("目标价（涨到多少）", "the price it should reach"),
    "s_bad_number": ("目标价和期限要填数字，例如 300 和 3。", "The price and the time have to be numbers, for example 300 and 3."),
    "s_basis": ("这个数是下面几种算法合起来的", "The number blends these methods"),
    "s_context": ("另外值得看的", "Also worth knowing"),
    "s_m_horizon": ("期限（几年）", "the time (in years)"),
    "s_no_data": ("这只股票的财务数据这次没拿到，算不了。换一只试试，或者点“更多假设”自己填。",
                  "We could not get this stock's financial figures this time, so there is no answer. Try another stock, or press “More assumptions” and fill them in yourself."),
    "s_defaults": ("哪里读错了，点“改一下”就能改。别的假设先按常规的来，答案页会一条条列给你。",
                   "If something was read wrong, press “Change it”. The other assumptions start at their usual values, and the answer page lists each one."),
    "s_need_text": ("先写一句话，或点一个例句。", "Write a sentence first, or press one of the examples."),
    "s_no_company": ("没认出是哪家公司。这里只能查美国上市的股票，请写公司名或股票代码，例如“英伟达三年内会涨到 300 美元”。茅台、港股、比特币暂时查不了。",
                     "We could not tell which company you mean. Only stocks listed in the US can be checked; name the company or its symbol, for example “NVDA will hit $300 in 3 years”."),
    "s_down": ("这句话说的是下跌（“{w}”）。这里目前只能检查“涨到”或“不低于”某个价格的说法，例如“特斯拉明年年底到 500 美元”。",
               "This sentence is about a fall (“{w}”). For now only claims that a price is reached or held can be checked, for example “Tesla will reach $500 by the end of next year”."),
    "s_reasons": ("主要理由", "Main reasons"),
    "s_mean_h": ("要是你真买了，会怎样", "If you bought today"),
    "s_why_h": ("为什么是这个数？看三个问题", "Why this number? Three questions"),
    "s_why_lead": ("一张卡片讲一个数。点 ⓘ 先看一句大白话，再看细节；想看算法和原始数据，点「看完整依据」。", "Each card explains one number. Press ⓘ for a plain sentence, then the detail. For the methods and the raw data, press “Full evidence”."),
    "s_q_price": ("现在这个价，已经把多少增长算进去了？", "How much growth is already in today's price?"),
    "s_q_money": ("它赚的钱，有多少落到股东手里？", "How much of what it earns reaches its owners?"),
    "s_q_number": ("{p} 是怎么算出来的？", "How was {p} worked out?"),
    "s_q_none": ("这个问题的数据这次没拿到。", "We could not get the data for this question this time."),
    "s_evidence": ("看完整依据 →", "Full evidence →"),
    "s_to_answer": ("◀ 回到答案", "◀ Back to the answer"),
    "s_to_answer_help": ("回到答案那一页。", "Back to the answer page."),
    "s_again": ("换一句话", "Another sentence"),
    "s_assume": ("有 {n} 件事我们替你先定了", "We settled {n} things for you"),
    "s_not_advice": ("这个数是用公开数据算出来的可能性。买还是不买，这里不给建议。数据截至 {d}。", "This number is a likelihood worked out from public data. It gives no advice to buy or sell. Data as of {d}."),
    "s_sources_missing": ("有 {n} 处数据这次没拿到，结果可能不全。详细报告里写了是哪几处。", "{n} data source(s) did not answer this time, so the result may be incomplete. The detailed report names them."),
    "s_synthetic": ("现在用的是示例数据，真实行情没有接上。", "This run uses example data. Real market data is not connected."),
    "s_failed": ("这次没算出来：", "This run did not finish: "),
    "s_retry": ("再试一次", "Try again"),
    "s_stale": ("你改过内容了，再确认一次。", "You changed something. Please confirm again."),
    # start-up screen
    "boot_enter": ("ENTER ▸ 进入控制台", "ENTER ▸ open the console"),
    "boot_replay": ("⟲ 重播开机", "⟲ Replay start-up"),
    "boot_note": ("也可以直接按 ↵。开机过程约 1.5 秒，每次打开页面时播放一次，任何时候都能直接进入。",
                  "You can also press ↵. The start-up takes about 1.5 s, plays once each time the page opens, and can be skipped at any moment."),
    "language": ("语言", "Language"),
    "view": ("页面", "Page"), "view_new": ("CASE 观点", "CASE"), "view_history": ("HIST 历史", "HIST"), "view_sys": ("SYS 设置·说明", "SYS · setup"),
    "tube": ("荧光颜色", "Phosphor"),
    "back_new": ("+ NEW 新观点", "+ NEW claim"),
    "back_new_help": ("清空输入，开始一个新观点；这个案例保留在 HIST 里。", "Clear the inputs and start a new claim; this case stays in HIST."),
    "data_chip": ("数据源", "DATA"),
    "mode": ("DATA · 数据源模式", "DATA · data source"),
    "mode_help": ("实时数据会请求 SEC、行情和期权接口；合成示例使用虚构公司 SYNT 的数据。", "Live calls SEC, quote and option sources; the synthetic example uses the fictional company SYNT."),
    "ex_ps": ("EX-1 合成示例 P/S", "EX-1 · synthetic P/S"), "ex_pe": ("EX-2 合成示例 P/E", "EX-2 · synthetic P/E"),
    "clear": ("CLR 清除", "CLR · clear"),
    "sec_setup": ("SEC · 联系邮箱", "SEC · contact email"),
    "sec_missing": ("实时读取 SEC 数据需要一个联系邮箱（SEC 规定，只发送给 SEC），保存在本机 .env。设置之前，READ 和 RUN 只能用回放或示例数据。",
                    "Live SEC requests need a contact email (SEC rule; sent only to SEC). It is saved to the local .env file. Until then READ and RUN can only use replay or example data."),
    "sec_email": ("你的邮箱", "Your email"), "sec_save": ("SAVE 保存", "SAVE"),
    "sec_saved": ("已保存。", "Saved."), "sec_ok": ("SEC 联系邮箱已设置", "SEC contact email is set"),
    "sec_bad": ("请输入有效邮箱。", "Enter a valid email."),
    "ai_setup": ("NAR · AI 叙述", "NAR · AI narrative"),
    "ai_optional": ("可选。把事实表写成文字，数字逐一核对；调用 Claude，按用量计费。", "Optional. Writes the fact table up as text and checks every number; one Claude call, billed by usage."),
    "ai_missing": ("填写 Anthropic API key 后可生成 AI 叙述。key 只保存在本机 .env。", "Enter an Anthropic API key to write the AI narrative. It is stored only in the local .env."),
    "ai_ok": ("Claude API key 已设置", "Claude API key is set"),
    "ai_key": ("API key", "API key"), "ai_save": ("SAVE 保存 key", "SAVE key"),
    "ai_auto": ("RUN 后自动生成叙述", "Write the narrative after each RUN"),
    "ai_auto_help": ("开启后，每次生成报告都会写一次当前语言的叙述（相同事实直接复用，不再调用）。默认关闭。",
                     "When on, each report also gets a narrative in the current language (the same facts are reused without a call). Off by default."),
    "no_advice": ("不执行交易，不构成投资建议。", "No trading. Not investment advice."),
    # steps and pages
    "nav_input": ("输入", "INPUT"), "nav_report": ("报告", "REPORT"),
    "prev": ("◀ 上一步 · {p}", "◀ Back · {p}"), "next": ("下一步 · {p} ▶", "Next · {p} ▶"),
    "info": ("ⓘ 说明", "ⓘ Notes"),
    # step 1: the claim
    "u_clm": ("STEP 1 · CLM 观点", "STEP 1 · CLM claim"),
    "clm_flow": ("READ 识别 → ② 核对 → RUN 运行", "READ → ② check → RUN"),
    "prefill": ("READ 识别并补全 ↵", "READ · read and fill in ↵"),
    "prefill_help": ("从句子里读出代码、目标价、时间和条件，再用公开数据补全价格、股本和财务数据。改了句子就再按一次。",
                     "Reads ticker, target, time and condition from the sentence, then fills price, shares and financials from public data. Press again after editing the sentence."),
    "need_text": ("先写一句观点。", "Write the claim first."),
    "need_ticker": ("先填写股票代码。", "Enter a ticker first."),
    "recognized": ("从原文识别：{items}", "Read from the claim: {items}"),
    "recognized_none": ("没有从原文读出代码、目标价或时间", "Nothing could be read from the claim"),
    "kept_user": ("保留了你手动填写的：{items}。要改用原文的值，请先清空这些框再点识别。",
                  "Kept the values you typed: {items}. To use the claim's values, clear those fields and read again."),
    "multiple_target": ("目标价 = 参考价 {ref} × {x}（原文「{text}」）", "Target = reference {ref} × {x} (from “{text}”)"),
    "condition": ("怎样算实现", "What counts as coming true"),
    "condition_help": ("期间触及：截止日前任何一天达到目标价就算，适合「冲到」「脉冲」这类说法。到期站上：截止日当天仍在目标价以上。",
                       "Touch: reaching the target on any day before the deadline counts, as in “spike to”. On the date: still at or above the target on the deadline."),
    "cond_touch": ("期间任意时点触及", "Touch at any time"), "cond_end": ("到期时站在上面", "At or above on the date"),
    "filled": ("已补全 {n} 项。", "Filled {n} fields."),
    "defaults_used": ("默认假设：{items}。可在下方修改。", "Default assumptions: {items}. You can change them below."),
    "not_fetched": ("未取到：{errors}", "Not fetched: {errors}"),
    "nothing_fetched": ("没有取到公开数据。{errors}", "No public data fetched. {errors}"),
    # step 2: check and confirm
    "u_cnf": ("STEP 2 · CNF 核对与确认", "STEP 2 · CNF check and confirm"),
    "claim_quote": ("观点原文", "Claim"),
    "key_inputs": (("关键输入", "从句子和公开数据读出，最容易读错，请逐项看过"), ("Main inputs", "Read from the sentence and public data; the easiest to misread, so check each one")),
    "more_inputs": ("高级参数 · 其余 {n} 项", "More inputs · {n} more"),
    "more_defaults": ("，其中 ◇ 默认假设 {d} 项", ", {d} of them ◇ default assumptions"),
    "refill": ("↻ 按代码重新补全", "↻ Fill again"),
    "refill_help": ("用公开数据重新补全价格、股本和财务数据；你改过的假设不会被覆盖。", "Fills price, shares and financials again from public data for this ticker; assumptions you changed are kept."),
    "read_log": ("ⓘ 读取记录", "ⓘ What was read"),
    "ticker_switched": ("句子讲的是 {new}，不是之前的 {old}：代码、目标价和时间都按这句话重新读取。",
                        "The sentence is about {new}, not {old}: ticker, target and time are read from it again."),
    "target_of": ("目标为参考价的 {x} 倍（「{text}」）", "target {x} times the reference price (“{text}”)"),
    "no_xbrl": ("SEC 没有这家公司的{what}数据（外国公司按 IFRS 申报时常见）：请在「高级参数」里手动填写，否则无法确认。",
                "SEC has no {what} data for this company (common for foreign filers reporting under IFRS): enter it under “More inputs”, or the inputs cannot be confirmed."),
    "mode_dropped": ("数据源换成了 {m}：原来的确认已解除，之前按另一个数据源补全的价格、股本、财务数据和估值假设已清空。",
                     "The data source is now {m}: the confirmation was released, and the price, shares, financials and valuation assumptions filled from the other source were cleared."),
    "data_dropped": ("代码换了（{old} → {new}）：上一只股票的价格、股本、财务数据和估值假设已清空。", "The ticker changed ({old} → {new}): the previous stock's price, shares, financials and valuation assumptions were cleared."),
    "cnf_stby": ("按 READ 后，这里列出读到的每一项输入和它的来源：✎ 原文、ⓘ 公开数据、◇ 默认假设。核对无误后按 ARM 确认，RUN 才会亮；之后改动任何一项，都需要重新确认。",
                 "After READ, every input and its source is listed here: ✎ claim, ⓘ public data, ◇ default assumption. Check them and press ARM to confirm; only then does RUN light up. Any later edit needs a new confirmation."),
    "cnf_hint": ("核对每一项和它的来源，尤其是 ◇ 默认假设。无误后按 ARM 确认，RUN 才会亮。", "Check every input and its source, especially ◇ defaults. Press ARM when they are right; then RUN lights up."),
    "marks": ("✎ 原文　ⓘ 公开数据　◇ 默认假设　· 你填的", "✎ claim　ⓘ public data　◇ default assumption　· typed by you"),
    "g_claim": (("观点", "从句子里读出来的几项，最容易读错，请先看这里"), ("Claim", "Read from the sentence; the easiest to misread, so check these first")),
    "g_price": (("价格与股本", "公开数据，带来源与时间"), ("Price and shares", "Public data, with source and time")),
    "g_val": (("估值", "用哪种倍数、多少倍来估目标日的公司价值"), ("Valuation", "Which multiple, and how high, values the company at the target date")),
    "g_extra": (("同类篮子、申报范围与附加项", "可选；同类篮子用来拆分近期涨跌，漂移率和波动率只用于 ⑦ 数据页里的旧版概率参考"),
                ("Peers, filing window and extras", "Optional. The peer basket splits the recent move; drift and volatility only feed the older model reference on ⑦ Data")),
    "you_changed": ("你修改了这一项 · 原值 {v}", "you changed this · was {v}"),
    "method": ("估值方法", "Valuation method"), "method_help": ("假设：目标日期用哪种倍数估值。", "Assumption: which multiple values the company at the target date."),
    "m_ps": ("市销率 P/S", "Price-to-sales (P/S)"), "m_pe": ("市盈率 P/E", "Price-to-earnings (P/E)"),
    "share_mode": ("目标期股份数怎么定", "Share count at the target date"),
    "share_mode_help": ("大多数人无法直接估计几年后的股数。默认按 SEC 披露的近年趋势推算（已排除拆股）；也可以选择不变、自定义年变化率，或直接填目标股数。",
                        "Few people can estimate a future share count. The default extends the recent trend in SEC filings (splits excluded); you can also keep it flat, set a yearly %, or enter a count."),
    "sm_trend": ("按近年趋势", "Recent trend"), "sm_flat": ("保持不变", "Flat"), "sm_rate": ("自定义年变化率", "Custom yearly %"), "sm_absolute": ("直接填股数", "Enter a count"),
    "shares_result": ("目标期股份数 ≈ {n} 股（当前 {c} × (1 {sign} {r}%)^{y} 年）", "Shares at the target date ≈ {n} (current {c} × (1 {sign} {r}%)^{y} years)"),
    "shares_need_current": ("需要当前股份数才能推算目标期股份数。", "Current shares are needed to work out the count at the target date."),
    "flat_note": ("每年变化 0%：目标期股份数等于当前股份数。", "0% a year: the share count at the target date equals the current count."),
    "prob_note": ("漂移率和波动率只用于 ⑦ 数据页里的旧版概率参考，不影响概率区间。", "Drift and volatility only feed the older model reference on ⑦ Data; the headline probability does not use them."),
    "checks": ("检查结果 · 核心字段缺失或无效时不能确认", "Checks · inputs cannot be confirmed while core fields are missing or invalid"),
    "checks_ok": ("核心字段齐全，没有无效输入。", "Core fields are complete; no invalid input."),
    "missing_core": ("还缺：", "Still missing: "), "optional_missing": ("可选项未填：", "Optional inputs empty: "),
    "confirm": ("ARM 确认输入", "ARM · confirm inputs"), "run": ("RUN 生成报告 ↵", "RUN · build report ↵"),
    "confirmed": ("已确认（{t} UTC）。修改任何输入都需要重新确认。", "Confirmed ({t} UTC). Any edit needs a new confirmation."),
    "stale": ("确认后输入已修改，原确认失效，请重新确认。", "Inputs changed after confirmation; confirm again."),
    "unconfirmed": ("尚未确认。请核对输入，尤其是标 ◇ 的默认假设，然后按 ARM。", "Not confirmed yet. Check the inputs, especially defaults marked ◇, then press ARM."),
    "invalid_confirm": ("输入无效或缺少核心字段，未确认。", "Inputs are invalid or incomplete; not confirmed."),
    "run_failed": ("运行失败：", "Run failed: "),
    "run_kept": ("输入和确认都保留着，重试不需要重新填写。", "Your inputs and confirmation are kept; you can retry without entering them again."),
    "hidden": ("已有报告对应修改前的输入或数据来源，已隐藏。请重新确认并运行。旧报告仍在 HIST 里。",
               "The previous report belongs to older inputs or another data source and is hidden. Confirm and build again; the old report stays in HIST."),
    "open_report": ("▶ 打开当前报告", "▶ Open the current report"),
    "ready": ("这组输入已经生成过报告。", "These inputs already have a report."),
    # step 3: the run
    "u_run": ("STEP 3 · RUN 运行", "STEP 3 · RUN build the report"),
    "run_wait": ("正在拉取数据并计算，完成后自动打开报告。", "Fetching data and computing; the report opens when it is done."),
    "run_none": ("还没有要运行的输入：在 ② 核对页确认后按 RUN。", "Nothing to run yet: confirm on ② Check, then press RUN."),
    "run_back": ("◀ 回到 ② 核对", "◀ Back to ② Check"),
    "run_ready": ("输入已确认，还没有运行。按 RUN 拉取数据并生成报告。", "Inputs are confirmed and not run yet. Press RUN to fetch data and build the report."),
    "rerun": ("↻ 重新运行（重新拉取数据）", "↻ Run again (fetch the data again)"),
    # setup and guide page, recent tapes
    "u_sys": ("SYS · 系统设置", "SYS · setup"),
    "u_feed": ("FEED · 采用的信息 · 10 CH", "FEED · data we use · 10 CH"),
    "u_mth": ("MTH · 四种方法 · 互相核对", "MTH · four methods · cross-checked"),
    "u_hist": ("HIST · 最近的磁带", "HIST · recent tapes"),
    "hist_hint": ("▶ PLAY 直接打开这盘磁带的报告", "▶ PLAY opens that tape's report"),
    "play": ("▶ PLAY", "▶ PLAY"), "hist_all": ("全部历史 ▶", "All history ▶"),
    # report pages
    "u_clm_r": ("① CLM 观点", "① CLM claim"),
    "u_kln": ("① KLN K 线 · {tk}", "① KLN K-line · {tk}"),
    "kln_src": ("YAHOO · 截至 {d} 收盘 · 与案例同一份数据", "YAHOO · to the {d} close · the same data as the case"),
    "kln_src_syn": ("合成示例 · 截至 {d} 收盘 · 不是真实行情", "SYNTHETIC · to the {d} close · not real prices"),
    "kln_none": ("这份报告没有行情数据，画不出 K 线。", "This report has no price data, so there is no K-line."),
    "u_prb": ("① PRB 概率", "① PRB probability"),
    "prb_chip": ("平方根刻度 · 同一把尺子", "square-root scale · one ruler"),
    "u_mth_r": ("② MTH 四种方法", "② MTH four methods"),
    "u_lvl": ("② LVL 价位与方法", "② LVL levels and methods"),
    "u_mkt": ("③ MKT 市场结构 · Δ 变化归因", "③ MKT market structure · Δ change"),
    "u_cat": ("④ CAT 催化剂档案", "④ CAT catalyst register"),
    "u_scn": ("④ SCN 情景推演", "④ SCN scenario"),
    "u_fnd": ("⑤ FND 基本面结论", "⑤ FND fundamentals"),
    "u_sig": ("⑤ SIG 信号", "⑤ SIG signals"),
    "u_nar": ("⑥ NAR 叙述 · DOT-MATRIX", "⑥ NAR narrative · DOT-MATRIX"),
    "u_rpt": ("⑥ RPT 分层报告 · 规则生成", "⑥ RPT layered report · rules"),
    "rpt_open": ("逐层证据、交叉验证、情景与需要关注的信号", "Evidence by layer, cross-check, scenarios and signals to watch"),
    "u_feed_r": ("⑦ FEED 数据源读数 · 10 CH", "⑦ FEED source readings · 10 CH"),
    "u_warn": ("⑦ SIG 系统警示", "⑦ SIG system warnings"),
    "u_raw": ("⑦ RAW 原始数据", "⑦ RAW raw data"),
    "fnd_details": ("证据、计算与敏感性", "Evidence, calculations and sensitivity"),
    "tab_fund": (["证据", "计算", "敏感性", "何时复查"], ["Evidence", "Calculations", "Sensitivity", "When to review"]),
    "prob_none": ("数据不足，无法计算概率", "Not enough data to compute a probability"),
    "target": ("目标价", "Target"), "now_price": ("现价", "Now"),
    "r_layers": ("数据分层", "Evidence by layer"), "r_analysis": ("交叉验证", "Cross-check"),
    "r_agree": ("一致的信号", "Signals that agree"), "r_diverge": ("关键分歧", "Where the checks disagree"), "r_against": ("对观点不利的信号", "Signals against the claim"),
    "r_agree_none": ("没有两项检查明显指向同一方向，请逐层查看。", "No two checks point clearly the same way; read the layers one by one."),
    "r_notes": ("说明", "Notes"),
    "mkt_how": ("拆分口径：每天的涨跌按对数收益分成大盘、同类和个股三部分。顶部 20 天合计时，三部分的对数和按同一比例换算成简单收益，所以三部分相加等于总涨跌。"
                "逐日表里每一列各自从对数换算成百分比，所以同一行的「大盘+同类」加「个股」和「本股」会差一点，个股一列直接相加也会和顶部略有出入。原始对数值在 ⑦ 数据页。",
                "How the split adds up: each day's move is split in log returns into market, peers and own. For the 20-day totals at the top, the three log sums "
                "are scaled by one factor into simple returns, so the three parts add up to the total. In the daily table each column is converted from logs to "
                "percent on its own, so “mkt+peers” plus “own” in a row differs slightly from “stock”, and adding the own column differs slightly from the top. "
                "The raw log values are on ⑦ Data."),
    "r_diverge_none": ("各项检查之间没有明显矛盾。", "No notable disagreement between the checks."),
    "r_time": ("时间维度", "Time view"), "r_scen": ("情景推演", "Scenarios"),
    "r_concl": ("结论", "Conclusion"), "r_up": ("什么会让判断变好", "What would strengthen the case"),
    "r_down": ("什么会让判断变差", "What would weaken the case"), "r_monitor": ("需要关注的信号", "Signals to watch"),
    "r_cols": (("", "信号", "数据", "说明了什么"), ("", "Signal", "Data", "What it says")),
    "r_scen_cols": (("情景", "假设", "目标日股价", "相对目标价", "含义"), ("Scenario", "Assumptions", "Price at target date", "vs target", "Meaning")),
    "r_mon_cols": (("信号", "当前", "触发条件", "含义"), ("Signal", "Now", "Trigger", "Meaning")),
    "r_time_cols": (("时间", "要看什么", "说明"), ("When", "What", "Note")),
    "r_none": ("这份报告没有分层内容（由旧版本生成）。", "This report has no layers (made by an older version)."),
    # catalyst register
    "cat_chip": ("Claude 挑选评分 · 代码核对并换算", "Claude picks and scores · code checks and converts"),
    "cat_update": ("更新事件", "UPDATE events"),
    "cat_update_note": ("读新闻和公告，挑出重要的事并评分，核对出处后自动写入事件表，主数字随之调整。调用两次 Claude，按用量计费。",
                        "Reads the news and filings, picks and scores what matters, checks the sources, writes what passes into the register, and the main number follows. Two Claude calls, billed by usage."),
    "cat_done": ("上次更新 {t}：收录 {n} 项{drop}。", "Last update {t}: {n} items written{drop}."),
    "cat_done_drop": ("，核对未通过而没有写入 {m} 处", ", {m} findings kept out by the checks"),
    "cat_dropped": ("核对未通过、没有写入的内容（{m}）", "Kept out by the checks ({m})"),
    "cat_take": ("收录通过核对的提议", "Write what passes the checks"),
    "cat_take_note": ("这份提议是旧版本留下的，还没有处理。", "This proposal was left by an older version and is still waiting."),
    "cat_full": ("完整事件表和时间线（{n} 项）", "The full register and timelines ({n} items)"),
    "cat_tilt_how": ("事件怎样进入主数字：Claude 给每件事一个方向（利好或利空）和强度（1 到 3），不给概率。代码按固定规则换算：点数 = 方向 × 强度 × 1 个百分点 × 0.5^(天数/30)，"
                     "事情还没结束且不晚于截止日的再乘 1.5；同一个催化剂只取点数最大的一件事，再取其中最大的 5 件，合计不超过 ±5 个百分点，也不超过指数到 0% 或 100% 距离的一半。超过 120 天的事不计。"
                     "这一部分没有回测：没有可以重放的历史新闻库。回测对照的是调整前的指数。",
                     "How events enter the main number: Claude gives each event a direction (up or down) and a strength (1 to 3). It gives no probability. Code converts by a fixed rule: "
                     "points = direction × strength × 1 point × 0.5^(days/30), times 1.5 when the story is still open and not dated after the deadline; one catalyst counts once, by its largest event, and only the 5 largest count, "
                     "their sum is at most ±5 points and never more than half of the way from the index to 0% or 100%. Events older than 120 days are left out. "
                     "This part has no backtest: there is no archive of past news to replay. The backtest line refers to the index before events."),
    "cat_up": ("截止日前已知的日期", "Known dates before the deadline"),
    "target_not_above": ("目标价 {t} 不高于参考价 {r}：观点今天已经成立，或者其实是看跌。下面的概率仍按这个目标价计算。",
                         "The target {t} is not above the reference price {r}: the claim is already met today, or it is about a fall. The probability below is still computed for this target."),
    "cat_up_none": ("截止日前没有已知日期：下一次财报在截止日之后，档案里也没有带时间的催化剂。", "No known dates before the deadline: the next earnings come after it and no catalyst in the register is dated."),
    "cat_up_none_nodate": ("截止日前没有已知日期：暂未取得下一次财报日期（Yahoo 日历还没列出，不代表这段时间没有财报），档案里也没有带时间的催化剂。",
                           "No known dates before the deadline: the next earnings date is not available yet (the Yahoo calendar does not list it; that does not mean there are no earnings in this time), and no catalyst in the register is dated."),
    "cat_use": ("→ 情景", "→ scenario"),
    "cat_use_help": ("把这个日期和期权定价的幅度填进下方情景推演。", "Fills this date and the move that options price into the scenario below."),
    "cat_used": ("已填入下方情景推演：{name}，{day}。", "Filled into the scenario below: {name}, {day}."),
    "cat_reg": ("档案 · 已确认的催化剂", "Register · confirmed catalysts"),
    "cat_alert": ("代码发现的重大事件：{day} {what}（8-K 第 5.02 项，{n} 条相关标题{move}）。档案{reg}，尚未收录。按下面的「更新事件」。",
                  "Found by code: {day} {what} (8-K item 5.02, {n} matching headlines{move}). The register {reg} and does not hold it. Press UPDATE below."),
    "cat_alert_done": ("代码发现的重大事件：{day} {what}（8-K 第 5.02 项，{n} 条相关标题{move}）。档案已收录。",
                       "Found by code: {day} {what} (8-K item 5.02, {n} matching headlines{move}). The register holds it."),
    "cat_alert_weak": ("{day} 有一份 8-K 第 5.02 项公告（高管、董事或薪酬计划的变动；代码没有读正文，新闻标题里也没有对应报道）。",
                       "An 8-K under item 5.02 was filed on {day} (a change of officers, directors or pay plans; the code did not read the text and no headline reports it)."),
    "cat_reg_none": ("这只股票的事件表还是空的。按「更新事件」，Claude 会根据 8-K 新闻稿和新闻标题写出催化剂和事件，通过核对的自动写入。",
                     "This stock's register is empty. Press UPDATE: Claude writes catalysts and events from 8-K press releases and headlines, and what passes the checks is written in."),
    "cat_reg_note": ("档案按股票保存（data/catalysts），以后每次 RUN 都会读入并补算反应。反应 = 事件当天和次日的涨跌，以及扣除大盘和同类后的个股部分。",
                     "The register is kept per stock (data/catalysts); every later RUN reads it and measures new reactions. Reaction = the move on the event day and the next, and the part the market and the peers do not explain."),
    "cat_manage": ("管理档案", "Manage the register"),
    "cat_remove": ("移除 {id}", "Remove {id}"),
    "cat_scan": ("SCAN 生成催化剂提议", "SCAN · propose catalysts"),
    "cat_scan_help": ("读取近一年的 8-K 新闻稿和新闻标题，调用两次 Claude（{model}，effort {effort}）：先找主题和检索词，再按主题检索两年的新闻并写出催化剂和时间线。按用量计费。",
                      "Reads a year of 8-K press releases and headlines and makes two Claude calls ({model}, effort {effort}): themes and search words first, then a two-year news search per theme and the catalysts with their timelines. Billed by usage."),
    "cat_rescan": ("RESCAN 重新提议", "RESCAN · propose again"),
    "cat_running": ("正在生成催化剂提议…", "Proposing catalysts…"),
    "cat_step": {"filings": ("读取 8-K 新闻稿", "reading 8-K press releases"), "news": ("取新闻标题", "fetching headlines"),
                 "themes": ("Claude：找主题和检索词", "Claude: themes and search words"), "catalysts": ("Claude：写催化剂和时间线", "Claude: catalysts and timelines"),
                 "reactions": ("计算每个事件的市场反应", "measuring each event's reaction")},
    "cat_prop": ("提议 · 待你确认", "Proposal · waiting for you"),
    "cat_prop_meta": ("{n} 项 · {src} 条来源 · 检索词：{themes} · {model}", "{n} items · {src} sources · searched: {themes} · {model}"),
    "cat_accept": ("接受 {id}", "Accept {id}"),
    "cat_confirm": ("CONFIRM 写入档案", "CONFIRM · write to the register"),
    "cat_discard": ("DISCARD 放弃这份提议", "DISCARD this proposal"),
    "cat_decided": ("这份提议已于 {t} 处理：接受 {n} 项。", "This proposal was decided at {t}: {n} accepted."),
    "cat_failed": ("催化剂提议未生成：", "Catalysts not proposed: "),
    "cat_heads": ("近期新闻标题", "Recent headlines"),
    "cat_rule": ("未通过核对的提议默认不勾选。接受的进入档案；没接受的新名称会记下来，以后不再提议。", "Proposals that fail a check start unticked. Accepted ones join the register; new names you do not accept are remembered and not proposed again."),
    # AI narrative
    "ai_intro": ("由 Claude 根据本报告的事实表撰写，每句话的数字都会逐个核对出处。", "Written by Claude from this report's fact table; every number in every sentence is checked against its source."),
    "ai_button": ("PRINT 生成 AI 叙述", "PRINT · write AI narrative"),
    "ai_button_help": ("只写当前语言。同样的事实已经写过时直接复用，不再调用；否则调用一次 Claude（{model}，effort {effort}），按用量计费。",
                       "Writes the current language only. Reuses a narrative already written for the same facts; otherwise one Claude call ({model}, effort {effort}), billed by usage."),
    "ai_retry_help": ("忽略已有结果，重新调用一次 Claude（{model}，effort {effort}），按用量计费。", "Ignores the saved narrative and makes a new Claude call ({model}, effort {effort}), billed by usage."),
    "ai_summary": ("{ok}/{total} 句通过核对 · {bad} 句含无出处数字 · {model}", "{ok}/{total} sentences pass · {bad} with unsourced numbers · {model}"),
    "ai_usage": ("输入 {inp:,} · 输出 {out:,} token · 约 ${cost:.3f}", "{inp:,} input · {out:,} output tokens · about ${cost:.3f}"),
    "ai_reused": ("复用案例 {case} 中相同事实的叙述，这次没有调用 API", "Reused from case {case} with the same facts; no API call this time"),
    "ai_rechecked": ("已按当前核对规则重新核对（写成时为 {ok}/{total}）", "checked again with today's rules (it scored {ok}/{total} when written)"),
    "ai_failed": ("AI 叙述未生成：", "AI narrative not written: "),
    "ai_facts": ("事实表与核对明细", "Fact table and check details"),
    "ai_legend": ("核 数字与引用的事实一致 · ○ 无数字的解释 · ⚠ 数字存在但引用了别的事实 · ✖ 数字找不到出处",
                  "OK numbers match the cited facts · ○ no numbers · ⚠ number exists but another fact is cited · ✖ number has no source"),
    "ai_retry": ("RETRY 重新生成", "RETRY · write again"),
    # scenario
    "sc_intro": ("如果你认为某个事件（发射、财报、审批）会让股价跳一下，在这里把它写成情景：事件日期、成功的可能性、成功或失败时股价大概怎么动。结果随滑块即时更新，不会重新拉数据。",
                 "If you think one event (a launch, earnings, an approval) will move the stock, describe it here: the date, how likely success is, and how the price moves either way. Results update as you drag; nothing is fetched again."),
    "sc_event": ("事件", "Event"), "sc_event_ph": ("例如：Neutron 首飞", "e.g. first Neutron launch"),
    "sc_date": ("预计日期", "Expected date"),
    "sc_market": ("期权市场怎么看这个日期", "What the option market prices for this date"),
    "sc_move_ok": ("期权价格里为 {d} 前后额外留出了约 **±{m}** 的波动（一个标准差），依据 {b} 和 {a} 两个到期日的隐含波动率。同一段时间里的财报等消息也会算在里面。",
                   "Option prices set aside about **±{m}** of extra movement around {d} (one standard deviation), from the implied volatility of the {b} and {a} expiries. Earnings and other news in the same stretch are included too."),
    "sc_too_close": ("截止日 {d} 离这份报告的数据日太近，中间放不下一个事件日期，所以没有事件情景。",
                     "The deadline {d} is too close to this report's data day to place an event before it, so there is no event scenario."),
    "sc_move_ok_first": ("期权价格里为 {d} 前后额外留出了约 **±{m}** 的波动（一个标准差），依据从今天到 {a} 这个最近到期日的隐含波动率（事件前没有可用的到期日）。同一段时间里的财报等消息也会算在里面。",
                         "Option prices set aside about **±{m}** of extra movement around {d} (one standard deviation), from the implied volatility from today to the nearest expiry, {a} (no expiry before the event can be used). Earnings and other news in the same stretch are included too."),
    "sc_move_flat": ("期权价格没有为 {d} 前后额外加价波动：市场目前不认为这个日期特别。", "Option prices add no extra volatility around {d}: the market does not treat the date as special right now."),
    "sc_move_na": ("算不出来：", "Not computable: "),
    "sc_use_market": ("用市场幅度填入", "Use the market's size"),
    "sc_no_term": ("本报告没有期权期限结构数据（旧版本生成或期权不可用），无法读出市场对事件的定价。", "This report has no option term structure (older version or no options), so the market's event pricing is unavailable."),
    "sc_yours": ("你的情景", "Your scenario"),
    "sc_p": ("事件成功的可能性", "Chance the event succeeds"),
    "sc_up": ("成功时股价变化", "Price move on success"), "sc_down": ("失败时股价变化", "Price move on failure"),
    "sc_vol": ("日常波动率（年化）", "Ordinary volatility (yearly)"),
    "sc_vol_help": ("事件以外的日常波动。默认取历史波动率；期权隐含波动率已经包含事件，用它会重复计算。", "Day-to-day volatility outside the event. Defaults to historical volatility; implied volatility already contains the event and would count it twice."),
    "sc_result": ("按你的情景", "Under your scenario"), "sc_if_up": ("如果成功", "If it succeeds"), "sc_if_down": ("如果失败", "If it fails"),
    "sc_market_p": ("期权市场（M1）", "Option market (M1)"),
    "sc_break": ("要让概率达到 50%，你需要相信事件成功的可能性至少是 **{p}**。", "For a 50% chance you would need to believe the event succeeds at least **{p}** of the time."),
    "sc_break_zero": ("即使事件失败，概率也已超过 50%。", "Even if the event fails the chance is already above 50%."),
    "sc_break_none": ("即使事件一定成功，按这个幅度概率也只有 **{p}**，到不了 50%。", "Even if the event certainly succeeds, this size gives only **{p}**, short of 50%."),
    "sc_implied": ("按你填的涨跌幅，现在的期权价格相当于市场认为成功的可能性{p}。你填的是 {u}。", "With your move sizes, today's option prices put the chance of success at {p}. You entered {u}."),
    "sc_note": ("算法：普通波动之外，在事件日期加一次跳动。「到期站上」是精确解；「期间触及」把事件当天的价格近似为今天的价格。用的是无风险利率作漂移，与期权方法一致。",
                "Method: ordinary volatility plus one jump on the event date. Exact for “on the date”; for “touch” the price on the event day is approximated by today's. The drift is the risk-free rate, as in the option method."),
    "sc_need": ("这份报告缺少现价或波动率，无法推演情景。", "This report lacks a current price or volatility, so no scenario can be computed."),
    # levels and methods
    "lv_title": ("不同价位的概率", "Probability by price level"),
    "lv_note": ("曲线用期权隐含波动率（无期权时用历史波动率）按价位逐个计算。", "Each level uses the volatility that options imply at that strike (historical volatility when there are no options)."),
    "lv_end": ("到期时 ≥ 该价", "On the date ≥ level"), "lv_touch": ("期间曾触及", "Touched before"),
    "lv_level": ("价位", "Level"), "lv_prob": ("概率", "Probability"),
    "m_title": ("四种方法", "The four methods"),
    "m_cols": (("方法", "到期 ≥ 目标", "期间触及", "衡量的是什么", "计入区间"), ("Method", "End ≥ target", "Touch", "What it measures", "In range")),
    "m_yes": ("是", "yes"), "m_no": ("参考", "context"),
    "method_detail": ("每种方法的算法、输入和限制", "How each method works, its inputs and limits"),
    "why_trust": ("为什么比直接问 AI 更可信", "Why this is more reliable than asking an AI directly"),
    "why_trust_body": (
        "- 每个数字都是本次实时抓取或计算出来的，带来源链接和时间；不靠模型记忆。\n"
        "- 概率由几种独立方法分别计算并并排展示，分歧会被说明。\n"
        "- 同样的输入得到同样的结果，可以用回放模式复现。\n"
        "- 取不到的数据会明确列出，不会被编造补齐。\n"
        "- 内部人交易按类型区分，授予、行权、代扣税不算作卖出。",
        "- Every number was fetched or computed in this run, with a source link and time; nothing comes from model memory.\n"
        "- Several independent methods are computed and shown side by side, and disagreements are explained.\n"
        "- The same inputs give the same result, replayable in replay mode.\n"
        "- Missing data is listed, never filled in.\n"
        "- Insider trades are separated by type: grants, exercises and tax withholding are not counted as selling."),
    # fundamentals
    "f_intro": ("这一页检查业绩能否撑起目标价：按你确认的估值假设，算出目标价需要多少营收或利润，再和已披露的数据比较；结论描述的是当日的证据，并列出什么时候需要重新评估。",
                "This page checks whether the business can carry the target: under your valuation assumptions it works out the revenue or profit the target needs and compares it with reported data; the verdict describes the evidence on that date and lists when to review it again."),
    "disclaimer": ("TickerCase 用公开数据计算观点的概率区间，并按你的假设检查观点需要什么。概率是期权市场隐含或模型的输出，基本面结论描述的是某一天的证据；都不是价格预测、保证或投资建议。",
                   "TickerCase computes probability ranges for a claim from public data and checks what the claim requires under your assumptions. Probabilities are market-implied or model outputs, and the fundamentals verdict describes the evidence on a date; neither is a price prediction, a guarantee or investment advice."),
    "inputs_of": ("输入：", "Inputs: "), "data_modes": ("各数据步骤的模式：", "Data mode per step: "),
    "as_of": ("证据截至 {d} · {r}", "Evidence as of {d} · {r}"),
    "rationale": ("判断依据", "Rationale"), "rechecks": ("何时需要重新评估", "When to review again"),
    "watch": ("观察：", "Watch: "), "threshold": ("阈值：", "Threshold: "), "linked": ("关联：", "Linked to: "),
    "limits": ("这个结论的限制", "Limits of this verdict"),
    "evidence": ("证据", "Evidence"), "rule": ("规则：", "Rule: "), "sources": ("来源与数值", "Sources and values"),
    "calcs": ("计算", "Calculations"),
    "calc_note": ("全部基于你确认的输入与假设，用 Decimal 精确计算，不依赖网络数据。", "Based only on your confirmed inputs and assumptions; exact Decimal arithmetic, no network data."),
    "provenance": ("输入值来源", "Where each input came from"),
    "sens": ("敏感性：不同估值倍数和时间下所需的年增速", "Sensitivity: required yearly growth for other multiples and horizons"),
    "sens_note": ("行是估值倍数，列是时间（年）。基数：{b}。对比已披露增速 {h}：✔ 不高于，◐ 高出不超过 5 个百分点，✖ 高出更多。加粗为你的假设。",
                  "Rows are multiples, columns are horizons (years). Base: {b}. Compared with reported growth {h}: ✔ at or below, ◐ up to 5 pp above, ✖ more. Bold marks your assumption."),
    "sens_offset": ("列是从参考价日（{ref}）算起的年数；增速从基期财年末算起，所以每一列都多算 {y} 年（例如“{h} 年”一列按 {t} 年算）。各列都沿用观点期限下的目标期股份数。",
                    "Columns count years from the reference date ({ref}); the growth runs from the base fiscal year end, so each column adds {y} years (the “{h} y” column uses {t} years). Every column keeps the share count assumed for the claim's own target date."),
    "sens_none": ("没有可用的基期数值，无法计算敏感性。", "No base value available, so no sensitivity table."),
    "verdict_kinds": ("结论的四种结果", "The four verdicts"),
    "verdict_kinds_body": (
        "- **✔ 目前证据支持**：所需增长不高于已披露增长，且没有反对证据\n- **◐ 部分支持**：有支持，也有差距或反对项\n"
        "- **✖ 目前证据不支持**：所需增长远高于已披露增长，或还有其他反对项\n- **? 信息不足**：核心检查缺数据，无法判断\n\n规则为 v1（临时），阈值待团队验证；E1 的增速差距超过 15 个百分点时直接判为「目前证据不支持」。",
        "- **✔ Supported Today**: required growth is at or below reported growth and nothing is contrary\n"
        "- **◐ Partially Supported**: some support, with gaps or contrary items\n"
        "- **✖ Not Supported Today**: required growth far above reported growth, or other contrary items\n"
        "- **? Insufficiently Specified**: the core check lacks data\n\nRules are v1 (provisional); thresholds await team validation; an E1 growth gap above 15 percentage points makes the verdict Not Supported Today on its own."),
    # raw data
    "facts_title": ("SEC 已披露财务数据", "SEC reported financials"), "data_table": ("数据表", "Data table"),
    "price_title": ("股价历史", "Price history"), "filings_title": ("SEC 申报记录", "SEC filings"),
    "mkt_title": ("市场结构 · 逐日拆分", "Market structure · day by day"),
    "mkt_raw": ("大盘贝塔 {b} · 同类贝塔 {bp} · 同类篮子自身的大盘贝塔 {c} · R² {r2} · 日残差 {sd} · 估计窗 {e0} 至 {e1}。对数收益；本股一列是简单收益。",
                "market beta {b} · peer beta {bp} · the basket's own market beta {c} · R² {r2} · daily residual {sd} · estimation window {e0} to {e1}. Log returns; the stock column is a simple return."),
    "mkt_sources": ("这一步读取的数据", "Data read by this step"),
    "filings_note": ("申报记录只有元数据，本版本不读取正文。", "Filing records are metadata only; documents are not read in this version."),
    "no_public": ("本次没有取到公开数据，见下方运行记录中的数据错误。", "No public data in this run; see the data errors in the run log below."),
    "prob_model": ("旧版概率参考（按你填写的漂移率）", "Older model reference (your drift)"),
    "prob_extra": ("模型输出，不参与首页概率，也不是价格预测。", "A model output; not part of the headline probability and not a price prediction."),
    "prob_off": ("未计算：在 ② 核对页的「高级参数」里填写年化漂移率 μ（例如 0.07）后重新运行。", "Not computed: enter a yearly drift μ (e.g. 0.07) under “More inputs” on ② Check and run again."),
    "prob_na": ("无法计算：", "Not computable: "),
    "assumptions": ("假设", "Assumptions"), "limitations": ("限制", "Limitations"),
    "run_log": ("运行记录", "Run log"), "data_errors": ("数据错误", "Data errors"), "missing_items": ("缺失项", "Missing inputs"),
    "notes": ("提示（{n}）", "Notes ({n})"),
    "download": ("下载报告 JSON", "Download report JSON"),
    # history
    "u_hist_all": ("HIST · 全部磁带", "HIST · all tapes"),
    "history_empty": ("还没有保存的报告。", "No saved reports yet."),
    "history_hint": ("选一行打开报告；选两行或更多进行对比。", "Select one row to open a report; select two or more to compare."),
    "compare": ("CMP · 对比", "CMP · comparison"),
}

FIELD_META = {
    # name: (zh label, en label, placeholder, zh help, en help)
    "claim_text": ("观点原文", "Claim", ("例如：RKLB 3 年内冲到 200", "e.g. NVDA will hit $300 in 3 years"), "要核验的原始说法，原样记录。", "The claim as stated, recorded verbatim."),
    "ticker": ("股票代码", "Ticker", "AAPL", "美股代码。", "US ticker."),
    "target_price": ("目标价", "Target price", "100", "观点给出的目标价格。", "The price the claim names."),
    "horizon_years": ("时间（年）", "Horizon (years)", "3", "观点在多少年内或多少年后兑现，可填小数；范围约 1 个月（0.08）到 10 年。",
                      "Years until the claim should hold; decimals allowed, from about one month (0.08) to 10 years."),
    "currency": ("币种", "Currency", "USD", "3 位 ISO 代码。SEC 财务数据按 USD 比较。", "3-letter ISO code. SEC amounts are compared in USD."),
    "reference_price": ("参考价", "Reference price", "50", "参考值：当前或某日的股价。", "Reference value: the price on a date."),
    "reference_price_date": ("参考价日期", "Reference date", "YYYY-MM-DD", "参考价对应的交易日。", "Trading day of the reference price."),
    "reference_price_source": ("参考价来源", "Reference source", "", "记录参考价从哪里来。", "Where the reference price came from."),
    "current_shares": ("当前股份数（可选）", "Current shares (optional)", "95000000", "参考值：最近一次披露的流通股数。", "Reference value: latest reported shares."),
    "target_assumed_shares": ("目标期股份数", "Shares at the target date", "100000000", "假设：目标日期的总股数。只在选择「直接填股数」时使用。", "Assumption: total shares at the target date. Used only with “Enter a count”."),
    "share_rate_pct": ("股份数年变化（%）", "Yearly share change (%)", "1.0", "假设：每年股数增减的百分比。正数是增发稀释，负数是回购。默认取近年趋势。",
                       "Assumption: yearly % change in share count. Positive = dilution, negative = buybacks. Default: recent trend."),
    "valuation_multiple": ("估值倍数", "Valuation multiple", "25", "假设：目标日期的 P/S 或 P/E。默认等于当前倍数。", "Assumption: P/S or P/E at the target date. Default: today's multiple."),
    "base_annual_metric": ("基期年度指标（可选）", "Base annual metric (optional)", "200000000", "参考值：P/S 填年营收，P/E 填年净利润。", "Reference value: annual revenue for P/S, net income for P/E."),
    "base_metric_currency": ("基期指标币种（可选）", "Base metric currency (optional)", "USD", "须与价格币种一致。", "Must match the price currency."),
    "base_metric_period": ("基期期间（可选）", "Base period (optional)", "FY2025", "基期指标对应的财年。", "Fiscal year of the base metric."),
    "filings_since": ("申报检索起始日（可选）", "Filings since (optional)", "YYYY-MM-DD", "检查 SEC 申报覆盖范围的起点。", "Start of the SEC filing window."),
    "probability_drift": ("年化漂移率 μ（可选）", "Yearly drift μ (optional)", "0.07", "0.07 = 7%。留空则不计算旧版概率参考。", "0.07 = 7%. Leave empty to skip the older model reference."),
    "probability_volatility": ("年化波动率 σ（可选）", "Yearly volatility σ (optional)", "", "留空时使用历史波动率。", "Empty uses historical volatility."),
    "peer_tickers": ("同类篮子（可选）", "Peer basket (optional)", "ASTS, IONQ",
                     "用来把近期涨跌拆成大盘、同类和个股三部分。默认取 Yahoo 的相似股票；与本股日相关系数低于 0.3 的不放进篮子。最多 8 只，用逗号分开。",
                     "Splits the recent move into market, peers and own. Defaults to Yahoo's similar stocks; stocks whose daily correlation with this one is below 0.3 are left out. Up to 8, separated by commas."),
    "price_condition": ("怎样算实现", "What counts as coming true", "", "", ""),
}
TEXT_FIELDS = [n for n in FIELD_META if n != "price_condition"]
DRAFT_FIELDS = [n for n in TEXT_FIELDS if n != "share_rate_pct"]  # the page's % field maps to share_change_rate
FIELD_ALIASES = {"share_change_rate": "share_rate_pct", "share_change_mode": "share_rate_pct"}
SHARE_MODES = ("trend", "flat", "rate", "absolute")
CLAIM_FIELDS = ("claim_text", "ticker", "target_price", "horizon_years")
METHODS = ("price_to_sales", "price_to_earnings")
MODES = {"live": ("LIVE 实时", "LIVE"), "record": ("REC 实时并录制", "REC · live + record"), "replay": ("PLAY 回放", "PLAY · replay"),
         "synthetic": ("DEMO 合成示例", "DEMO · synthetic")}
MODE_NOTES = {
    "live": ("请求 SEC、行情和期权接口；SEC 需要联系邮箱。", "Calls SEC, quote and option sources; SEC needs a contact email."),
    "record": ("同实时，并把每个响应录制到本机，之后可以回放。", "Same as live, and records every response locally for replay."),
    "replay": ("只读本机录制的响应，不联网；没有录制的数据会显示为失败。", "Reads recorded responses only, offline; anything not recorded shows as failed."),
    "synthetic": ("虚构公司 SYNT 的示例数据，不是真实行情，只用来演示。", "Example data for the fictional company SYNT; not real market data, for demos only."),
}
EXAMPLES = {"ps": REPO_ROOT / "examples" / "synthetic_claim_ps.json", "pe": REPO_ROOT / "examples" / "synthetic_claim_pe.json"}
STANCE = {"supporting": ("✔", "支持", "Supporting", "good"), "contrary": ("✖", "反对", "Contrary", "bad"),
          "missing": ("…", "缺失", "Missing", "neutral"), "neutral": ("·", "背景", "Context", "neutral")}
STATUS = {
    "evaluated": ("已完成", "Done"),
    "evaluated_with_provider_errors": ("已完成（部分数据源失败）", "Done (some sources failed)"),
    "blocked_invalid_input": ("输入无效", "Invalid input"),
    "blocked_unconfirmed": ("未确认", "Not confirmed"),
    "blocked_confirmation_stale": ("确认已失效", "Confirmation stale"),
}
CALC = {
    "required_return": ("所需总收益", "Required total return"),
    "annualized_price_return": ("所需年化收益", "Required yearly return"),
    "target_market_cap": ("目标市值", "Target market cap"),
    "implied_share_count_change": ("股份数变化", "Share count change"),
    "target_assumed_shares": ("目标期股份数（推算）", "Shares at the target date (derived)"),
    "required_annual_revenue": ("所需年营收", "Required annual revenue"),
    "required_annual_net_income": ("所需年净利润", "Required annual net income"),
    "required_metric_cagr": ("所需指标年增速（从基期算起）", "Required metric growth (from the base period)"),
}
ISSUE_ZH = {
    "not_a_number": "{f}：不是数字", "nan_not_allowed": "{f}：不能是 NaN", "infinity_not_allowed": "{f}：不能是无穷大",
    "must_be_positive": "{f}：必须大于 0", "invalid_date": "{f}：日期格式应为 YYYY-MM-DD", "date_in_future": "{f}：日期不能晚于今天",
    "invalid_ticker": "{f}：格式不正确", "invalid_currency": "{f}：须为 3 位字母代码",
    "currency_mismatch": "{f}：与价格币种不一致，不做汇率换算", "unsupported_method": "{f}：只能是 P/S 或 P/E",
    "out_of_range": "{f}：超出允许范围", "unknown_field": "{f}：包含未知字段", "unsupported_mode": "{f}：选项无效",
    "horizon_too_short": "{f}：太短，最短约 1 个月（0.08 年）；更短的期限无法用月度股价和年度基础比率评估",
    "horizon_too_long": "{f}：太长，最长 10 年；更长的期限超出基础比率的数据窗口和期权到期日",
    "deadline_passed": "{f}：参考价日期加上这个期限，截止日已经过去",
}
MISSING_ZH = {
    "base_annual_metric": "未填基期指标，不计算相对基期的增速",
    "base_metric_currency": "未填基期币种，不计算相对基期的增速",
    "filings_since": "未填检索起始日，不检查申报覆盖范围",
}
STEP_LABELS = {
    "sec_filings": ("SEC 申报列表", "SEC filings"), "sec_facts": ("SEC 财务数据", "SEC financials"), "price_history": ("日线行情", "Daily prices"),
    "options": ("期权链", "Option chain"), "risk_free_rate": ("美债利率", "Treasury yield"), "price_base_rate": ("本股历史涨幅", "Own price history"),
    "benchmarks": ("大盘对标", "Benchmarks"), "base_rate": ("同规模公司基准率", "Peer base rate"), "insiders": ("内部人交易", "Insider trades"),
    "prediction_markets": ("预测市场", "Prediction markets"), "fear_greed": ("恐惧贪婪指数", "Fear & Greed"),
    "market_structure": ("市场结构", "Market structure"), "news": ("新闻标题", "Headlines"), "earnings_date": ("财报日期", "Earnings date"),
    "claim_inputs": ("观点输入", "Claim inputs"), "market_prices": ("日线行情", "Daily prices"), "analysis": ("分析规则", "Analysis rules"),
}
TONE_OF_ROW = {"good": "good", "bad": "bad", "missing": "neutral", "neutral": "neutral"}
NARR_BADGE = {"verified": "✔", "qualitative": "○", "cited_elsewhere": "⚠", "unsupported": "✖"}
INPUT_STEPS = {"claim": ("观点", "Claim"), "check": ("核对", "Check"), "run": ("运行", "Run")}
REPORT_PAGES = {"answer": ("答案", "Answer"), "methods": ("方法", "Methods"), "market": ("市场", "Market"), "events": ("事件", "Events"),
                "fund": ("基本面", "Fundamentals"), "nar": ("叙述", "Narrative"), "data": ("数据", "Data")}
CIRCLED = "①②③④⑤⑥⑦"
KEY_FIELDS = ("ticker", "target_price", "horizon_years", "reference_price", "reference_price_date")  # on ② Check; the rest fold into "More inputs"
MORE_FIELDS = [n for n in TEXT_FIELDS if n not in KEY_FIELDS and n not in ("claim_text", "target_assumed_shares")]
# values that belong to one company: they are cleared when the ticker changes (the claim, the target, the time and the drift stay)
COMPANY_FIELDS = [n for n in TEXT_FIELDS if n not in ("claim_text", "ticker", "target_price", "horizon_years", "probability_drift")]
KLINE_HEIGHT = 520


SCROLL_TOP = ("<script>(() => { const top = () => { const m = document.querySelector('[data-testid=\"stMain\"]'); if (m) m.scrollTo(0, 0); "
              "window.scrollTo(0, 0); }; setTimeout(top, 60); setTimeout(top, 400); })()</script>")
# HIST keeps its table above the open report: a page of that report opens at the report's status bar, not at the table
SCROLL_REPORT = ("<script>(() => { const go = () => { const el = document.getElementById('tc-report-top'); "
                 "const m = document.querySelector('[data-testid=\"stMain\"]'); if (!el) return; "
                 "if (m && m.scrollHeight > m.clientHeight) m.scrollTo(0, el.getBoundingClientRect().top + m.scrollTop - 12); "
                 "else window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 12); }; "
                 "setTimeout(go, 60); setTimeout(go, 400); })()</script>")


def lang() -> str:
    return st.session_state.get("lang", "zh")


def zh() -> bool:
    return lang() == "zh"


def t(key: str, **kw) -> str:
    text = S[key][0 if zh() else 1]
    return text.format(**kw) if kw else text


def pick(en: str, zh_text: str) -> str:
    return zh_text if zh() and zh_text else en


def tr(text: Optional[Text]) -> str:
    return ck.tr(text, zh())


def labels(options: dict[str, tuple[str, str]]):
    """format_func with the language fixed when the widget is drawn (it may be called outside the script run)."""
    i = 0 if zh() else 1
    return lambda x: options[x][i]


esc = ck.esc


def label_of(name: str) -> str:
    meta = FIELD_META.get(FIELD_ALIASES.get(name, name))
    if meta is None:
        return name
    return meta[0] if zh() else meta[1]


def html_block(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


def chart_colors() -> dict:
    """Chart colours for the channel screens; they follow the phosphor switch."""
    if st.session_state.get("tube") == "amb":
        return dict(accent="#FFB23E", second="#FFE4A8", muted="#C9933F", grid="#3A2A14", surface="#0F120F", text="#F1DFC0")
    return dict(accent="#74FF9A", second="#FFB23E", muted="#5FCB82", grid="#1E3A26", surface="#0F120F", text="#D6E8D6")


def finish(chart: alt.Chart) -> alt.Chart:
    return chart.configure_view(strokeWidth=0).configure(background="transparent", font="IBM Plex Mono")


# ------------------------------------------------------------------ formatting


def fmt_amount(value: Optional[Decimal], unit: str = "") -> str:
    if value is None:
        return "—"
    if zh() and unit in ("USD", "shares"):  # 亿 / 万亿 with the unit in words
        return f"{ck.amount(value, True)} {'美元' if unit == 'USD' else '股'}"
    v = abs(value)
    sign = "-" if value < 0 else ""
    for size, suffix in ((Decimal("1e12"), "T"), (Decimal("1e9"), "B"), (Decimal("1e6"), "M")):
        if v >= size:
            return f"{sign}{v / size:,.2f}{suffix}{(' ' + unit) if unit else ''}"
    return f"{sign}{v:,.2f}{(' ' + unit) if unit else ''}"


def fmt_pct(value: Optional[Decimal]) -> str:
    return pct(value, 2)


def pct_p(p) -> str:
    return prob(p, 1)


def fmt_calc(item) -> str:
    if item.value is None:
        return "无法计算" if zh() else "not computable"
    if item.unit.startswith("ratio"):
        return fmt_pct(item.value)
    return fmt_amount(item.value, item.unit.split(" ")[0])


def issue_text(issue) -> str:
    if zh() and issue.code in ISSUE_ZH:
        return ISSUE_ZH[issue.code].format(f=label_of(issue.field))
    return f"{label_of(issue.field)} ({issue.code}): {issue.message}"


def missing_text(m) -> str:
    if zh():
        return f"{label_of(m.field)}（{MISSING_ZH.get(m.field, m.message)}）"
    return f"{label_of(m.field)} ({m.message})"


def table(cols, rows, *, nums: tuple[int, ...] = (), on: Optional[int] = None) -> str:
    """Escaped HTML table. A cell given as ("html", markup) is inserted as is."""
    def cell(x, i, tag):
        cls = []
        if i in nums:
            cls.append("num")
        if on is not None and i == on:
            cls.append("on")
        attr = f' class="{" ".join(cls)}"' if cls else ""
        body = x[1] if isinstance(x, tuple) and x and x[0] == "html" else esc(x)
        return f"<{tag}{attr}>{body}</{tag}>"
    head = "".join(cell(c, i, "th") for i, c in enumerate(cols))
    body = "".join("<tr>" + "".join(cell(c, i, "td") for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<table class="tc-table"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def tone_dot(tone: str) -> tuple[str, str]:
    return ("html", f'<span class="tc-dotmark tc-{tone}"></span>')


def bullets(items: list[str]) -> str:
    return '<ul class="tc-list">' + "".join(f"<li>{esc(x)}</li>" for x in items) + "</ul>"


def notes_of(result: CaseResult) -> list[str]:
    return result.warnings_zh if zh() and len(result.warnings_zh) == len(result.warnings) else result.warnings


# ------------------------------------------------------------------ state


def _build_service() -> CaseService:
    settings = load_settings()
    fixed = os.environ.get("TICKERCASE_TODAY", "").strip()  # a fixed evaluation day, so a replayed or synthetic case gives the same pages on any day
    if fixed:
        moment = datetime.combine(date.fromisoformat(fixed), time(12, 0), tzinfo=timezone.utc)
        return CaseService(settings, store=CaseStore(settings.case_dir), now=lambda: moment)
    return CaseService(settings, store=CaseStore(settings.case_dir))


_shared_service = st.cache_resource(_build_service)


def read_dotenv_mode() -> str:
    """TICKERCASE_SEC_MODE as the settings read it (the environment first, then the local .env)."""
    try:
        return get_service().settings.sec_mode or ""
    except Exception:
        return ""


def get_service() -> CaseService:
    """The service of the page. It is shared by every session, so a response fetched for one case can serve the next.

    With TICKERCASE_TIMING_COLD=1 (measurement runs, Lab Manual 10.4) each browser session gets its own service, so every
    run starts with nothing held in memory.
    """
    if os.environ.get("TICKERCASE_TIMING_COLD", "").strip() not in ("", "0"):
        if "_cold_service" not in st.session_state:
            st.session_state["_cold_service"] = _build_service()
        return st.session_state["_cold_service"]
    return _shared_service()


get_service.clear = _shared_service.clear


def _init_state() -> None:
    for name in TEXT_FIELDS:
        st.session_state.setdefault(f"f_{name}", "")
    st.session_state.setdefault("f_valuation_method", "price_to_sales")
    st.session_state.setdefault("f_share_mode", "trend")
    st.session_state.setdefault("f_price_condition", "end")
    st.session_state.setdefault("example_values", {})
    # the data source the page starts with is the setting TICKERCASE_SEC_MODE (v0.28.0; before, the page always started on
    # "live", so the one path could not be run on the sample data without the console: defect ID.3 of docs/integration.md)
    configured = (os.environ.get("TICKERCASE_SEC_MODE") or read_dotenv_mode() or "live").strip().lower()
    st.session_state.setdefault("sec_mode", configured if configured in ("live", "record", "replay", "synthetic") else "live")
    st.session_state.setdefault("lang", "zh")
    # the simple view is the default; TICKERCASE_UI=expert opens the console with its three input steps and seven report pages
    st.session_state.setdefault("ui", "expert" if os.environ.get("TICKERCASE_UI", "").strip().lower() == "expert" else "simple")
    st.session_state.setdefault("s_edit", False)
    st.session_state.setdefault("s_msg", None)
    st.session_state.setdefault("view", "new")
    st.session_state.setdefault("tube", "grn")
    st.session_state.setdefault("booted", False)  # the start-up screen shows once per session
    st.session_state.setdefault("boot_n", 0)  # bumped by "replay": a new container key replays the start-up motion
    st.session_state.setdefault("page", "claim")  # an input step (claim, check, run) or "result" inside the "new" view
    st.session_state.setdefault("rpage", "answer")  # the report page shown, in the case and in the history view
    st.session_state.setdefault("run_pending", False)  # RUN pressed: the run page fetches and computes once
    st.session_state.setdefault("ai_auto", False)
    st.session_state.setdefault("animated", set())  # case ids whose report has already played its first-view motion
    for key in ("confirmation", "confirm_feedback", "result", "result_mode", "run_error", "prefill_msg", "prefill_snapshot", "sec_msg",
                "extract_msg", "extraction", "ai_msg", "open_case"):
        st.session_state.setdefault(key, None)
    st.session_state.setdefault("prefill_sources", {})
    st.session_state.setdefault("history_selected", None)
    st.session_state.setdefault("data_ticker", None)  # the ticker the price, shares and financials in the form belong to


SCENARIO_KEYS = ("sc_name_", "sc_date_", "sc_p_", "sc_vol_", "sc_up_", "sc_down_", "cat_acc_")


def _keep_widget_state() -> None:
    """Widgets that are not drawn on every page, or whose label changes with the language, would lose their value.

    Writing the value back keeps it: the inputs while a report page is shown, the bridge switches (view, phosphor,
    language) when the language changes their labels, and the scenario controls.
    """
    keys = [f"f_{n}" for n in TEXT_FIELDS] + ["f_valuation_method", "f_share_mode", "f_price_condition", "sec_mode", "ai_auto", "view", "tube", "lang", "ui"]
    keys += [k for k in list(st.session_state.keys()) if isinstance(k, str) and k.startswith(SCENARIO_KEYS)]
    for key in keys:
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]


def _reset_confirmation() -> None:
    st.session_state["confirmation"] = None
    st.session_state["confirm_feedback"] = None


def _load_example(key: str) -> None:
    draft = json.loads(Path(EXAMPLES[key]).read_text(encoding="utf-8"))["draft"]
    for name in TEXT_FIELDS:
        st.session_state[f"f_{name}"] = str(draft.get(name) or "")
    for name in ("reference_price_source", "base_metric_period"):  # labels, written in the page's language
        st.session_state[f"f_{name}"] = source_text(st.session_state[f"f_{name}"])
    st.session_state["f_valuation_method"] = draft["valuation_method"]
    st.session_state["f_share_mode"] = "absolute" if draft.get("target_assumed_shares") else "trend"
    st.session_state["f_price_condition"] = draft.get("price_condition") or "end"
    # example values count as untouched, so "Read and fill in" for another ticker replaces them
    st.session_state["example_values"] = {name: st.session_state[f"f_{name}"] for name in TEXT_FIELDS} | {"share_mode": st.session_state["f_share_mode"]}
    st.session_state["data_ticker"] = (draft.get("ticker") or "").strip().upper() or None
    st.session_state["sec_mode"] = "synthetic"
    st.session_state["view"] = "new"
    st.session_state["page"] = "check"  # an example is complete: next is checking it
    st.session_state["prefill_sources"] = {}
    st.session_state["prefill_msg"] = None
    st.session_state["extract_msg"] = None
    _reset_confirmation()


def _clear_form() -> None:
    for name in TEXT_FIELDS:
        st.session_state[f"f_{name}"] = ""
    st.session_state["f_valuation_method"] = "price_to_sales"
    st.session_state["f_share_mode"] = "trend"
    st.session_state["f_price_condition"] = "end"
    st.session_state["example_values"] = {}
    st.session_state["prefill_sources"] = {}
    st.session_state["prefill_msg"] = None
    st.session_state["extract_msg"] = None
    st.session_state["prefill_snapshot"] = None
    st.session_state["data_ticker"] = None
    st.session_state["claim_valuation"] = None
    _reset_confirmation()


def _drop_company_data() -> None:
    """Clear every value that belongs to the previous stock: public data, defaults and the user's own valuation inputs."""
    sources = st.session_state["prefill_sources"]
    for name in COMPANY_FIELDS:
        st.session_state[f"f_{name}"] = ""
        sources.pop(name, None)
    st.session_state["f_share_mode"] = "trend"
    st.session_state["f_valuation_method"] = "price_to_sales"  # the new stock starts from the default method, not the old one's
    if st.session_state["example_values"].get("probability_drift") and _is_untouched("probability_drift"):
        st.session_state["f_probability_drift"] = ""  # an example's μ is not this stock's
    st.session_state["claim_valuation"] = None
    st.session_state["example_values"] = {}
    st.session_state["prefill_snapshot"] = None
    _reset_confirmation()


def _is_number(text: str) -> bool:
    try:
        return Decimal(text.strip().replace(",", "")).is_finite()
    except Exception:
        return False


def _sync_company_data() -> Optional[tuple[str, str]]:
    """When the ticker is no longer the one the form's data belongs to, that data goes; returns the (zh, en) note saying so."""
    old, new = st.session_state.get("data_ticker"), st.session_state["f_ticker"].strip().upper()
    if not old or new == old:
        return None
    _drop_company_data()
    st.session_state["data_ticker"] = None
    return S["data_dropped"][0].format(old=old, new=new or "—"), S["data_dropped"][1].format(old=old, new=new or "—")


def _mode_changed() -> None:
    """Another data source: the confirmation belonged to the old one (DEMO -> LIVE kept it, and RUN then took synthetic
    values for real ones), and values filled from the old source's data or an example go; the stock's own data is filled again."""
    _reset_confirmation()
    filled = st.session_state["prefill_sources"] or st.session_state["example_values"] or st.session_state.get("data_ticker")
    if not filled:
        return
    _drop_company_data()
    st.session_state["data_ticker"] = None
    mode = MODES[st.session_state["sec_mode"]]
    note = (S["mode_dropped"][0].format(m=mode[0]), S["mode_dropped"][1].format(m=mode[1]))
    st.session_state["prefill_msg"] = None
    if st.session_state["f_ticker"].strip():
        _prefill()
    kind, (zh_text, en_text) = st.session_state["prefill_msg"] or ("warning", ("", ""))
    _msg("prefill_msg", "error" if kind == "error" else "warning", (f"{note[0]} {zh_text}".strip(), f"{note[1]} {en_text}".strip()))


def _ticker_changed() -> None:
    """A ticker typed on ② Check: drop the old stock's data and fill in the new one's."""
    dropped = _sync_company_data()
    st.session_state["prefill_msg"] = None
    st.session_state["extract_msg"] = None  # what READ said about the sentence's stock no longer applies
    if st.session_state["f_ticker"].strip():
        _prefill()
    if dropped:
        kind, (zh_text, en_text) = st.session_state["prefill_msg"] or ("warning", ("", ""))
        _msg("prefill_msg", "error" if kind == "error" else "warning", (f"{dropped[0]} {zh_text}".strip(), f"{dropped[1]} {en_text}".strip()))


def _new_claim() -> None:
    """◀ NEW starts from an empty form; the finished case stays in HIST and settings (mode, language, AI) are kept."""
    _clear_form()
    st.session_state["extraction"] = None
    st.session_state["result"] = None
    st.session_state["run_error"] = None
    st.session_state["page"] = "claim"


def _metric_suggestion(snap: ReferenceSnapshot, method: str):
    return snap.revenue_suggestion if method == "price_to_sales" else snap.net_income_suggestion


def _multiple_suggestion(snap: ReferenceSnapshot, method: str):
    return snap.assumption_suggestions.get("valuation_multiple_ps" if method == "price_to_sales" else "valuation_multiple_pe")


def _is_untouched(name: str) -> bool:
    """Empty, or still holding the value the prefill or a loaded example put there."""
    current = st.session_state.get(f"f_{name}", "")
    src = st.session_state["prefill_sources"].get(name)
    example = st.session_state["example_values"].get(name)
    return not current.strip() or (src is not None and current == src[0]) or (example is not None and current == example)


def _pct_text(rate: str) -> str:
    """'0.0104' -> '1.04'"""
    return format((Decimal(rate) * 100).quantize(Decimal("0.01")).normalize(), "f")


def _apply(name: str, sug, sources: dict) -> None:
    # the two labels that are filled in as text are written in the page's language; the rest are numbers and tickers
    value = source_text(sug.value) if name in ("reference_price_source", "base_metric_period") else sug.value
    st.session_state[f"f_{name}"] = value
    sources[name] = (value, sug.source)


def _msg(key: str, kind: str, zh_en: tuple[str, str]) -> None:
    st.session_state[key] = (kind, zh_en)


def _prefill() -> None:
    ticker = st.session_state["f_ticker"].strip()
    if not ticker:
        _msg("prefill_msg", "error", S["need_ticker"])
        return
    try:
        snap = get_service().reference_snapshot(ticker, mode=st.session_state["sec_mode"])
    except ValueError as exc:
        _msg("prefill_msg", "error", (str(exc), str(exc)))
        return
    st.session_state["data_ticker"] = ticker.upper()
    sources: dict[str, tuple[str, str]] = dict(st.session_state["prefill_sources"])
    method = st.session_state["f_valuation_method"]
    for name, sug in snap.suggestions.items():  # public reference values are refreshed
        if f"f_{name}" in st.session_state:
            _apply(name, sug, sources)
    metric = _metric_suggestion(snap, method)
    if metric is not None:
        _apply("base_annual_metric", metric, sources)
    if snap.period_suggestion is not None:
        _apply("base_metric_period", snap.period_suggestion, sources)
    st.session_state["prefill_sources"] = sources
    defaults = []
    for name, sug in (("valuation_multiple", _multiple_suggestion(snap, method)),
                      ("peer_tickers", snap.assumption_suggestions.get("peer_tickers")),
                      ("filings_since", snap.assumption_suggestions.get("filings_since"))):
        claim_said = (sources.get(name) or ("", ""))[1].startswith(CLAIM_TEXT_PREFIX)
        if sug is not None and _is_untouched(name) and not claim_said:  # assumptions only fill empty or untouched fields, never what the claim said
            _apply(name, sug, sources)
            if name != "filings_since":
                defaults.append((name, sug.value))
    rate = snap.assumption_suggestions.get("share_change_rate")
    mode_untouched = st.session_state["f_share_mode"] == "trend" or _is_untouched("share_mode")
    if rate is not None and mode_untouched and (st.session_state["f_share_mode"] != "trend" or _is_untouched("share_rate_pct")):
        st.session_state["f_share_mode"] = "trend"
        st.session_state["f_target_assumed_shares"] = ""
        pct = _pct_text(rate.value)
        st.session_state["f_share_rate_pct"] = pct
        sources["share_rate_pct"] = (pct, rate.source)
        defaults.append(("share_rate_pct", pct + "%"))
    st.session_state["example_values"] = {}
    st.session_state["prefill_snapshot"] = snap
    errors = "; ".join(f"{e.provider_id}: {e.code}" for e in snap.provider_errors)
    n = len(sources)
    absent = [(zh_w, en_w) for name, zh_w, en_w in (("current_shares", "股本", "share count"), ("base_annual_metric", "营收或利润", "revenue or profit"))
              if name not in sources and not st.session_state.get(f"f_{name}", "").strip()]
    if not sources:
        _msg("prefill_msg", "error", (S["nothing_fetched"][0].format(errors=errors), S["nothing_fetched"][1].format(errors=errors)))
    else:
        zh_text, en_text = S["filled"][0].format(n=n), S["filled"][1].format(n=n)
        if defaults:
            zh_text += " " + S["defaults_used"][0].format(items="；".join(f"{FIELD_META[k][0]} = {v}" for k, v in defaults))
            en_text += " " + S["defaults_used"][1].format(items="; ".join(f"{FIELD_META[k][1]} = {v}" for k, v in defaults))
        if errors:
            zh_text += " " + S["not_fetched"][0].format(errors=errors)
            en_text += " " + S["not_fetched"][1].format(errors=errors)
        if absent and not errors:
            zh_text += " " + S["no_xbrl"][0].format(what="、".join(a for a, _ in absent))
            en_text += " " + S["no_xbrl"][1].format(what=" and ".join(b for _, b in absent))
        _msg("prefill_msg", "warning" if errors or absent else "success", (zh_text, en_text))
    _horizon_from_reference_date()
    _reset_confirmation()


def _horizon_from_reference_date() -> None:
    """A date in the sentence ("明年" = 31 December) was turned into years from today, but the deadline counts from the
    reference price's date (the last close, often the day before): count the years from that date so the deadline is the date."""
    ex = st.session_state.get("extraction")
    src = st.session_state["prefill_sources"].get("horizon_years")
    current = st.session_state["f_horizon_years"].strip()
    if ex is None or ex.target_date is None or src is None or not src[1].startswith(CLAIM_TEXT_PREFIX) or current != src[0]:
        return
    try:
        ref = date.fromisoformat(st.session_state["f_reference_price_date"].strip())
    except ValueError:
        return
    if ex.target_date <= ref:
        return
    years = format((Decimal((ex.target_date - ref).days) / Decimal("365.25")).quantize(Decimal("0.0001")), "f")
    st.session_state["f_horizon_years"] = years
    st.session_state["prefill_sources"]["horizon_years"] = (years, src[1])


def _extract_and_fill() -> None:
    """Read ticker, target, horizon and condition from the sentence, then fill the rest from public data."""
    text = st.session_state["f_claim_text"].strip()
    if not text:
        if st.session_state["f_ticker"].strip():
            st.session_state["extract_msg"] = None
            _prefill()  # no sentence, but a ticker: fill from public data only
        else:
            _msg("prefill_msg", "error", S["need_text"])
        return
    ex = get_service().extract(text, mode=st.session_state["sec_mode"])
    sources = dict(st.session_state["prefill_sources"])
    found_zh, found_en, kept_zh, kept_en = [], [], [], []
    notes: list[tuple[str, str]] = []
    new_t, old_t = (ex.ticker or "").upper(), st.session_state["f_ticker"].strip().upper()
    if new_t and old_t and new_t != old_t:
        # the sentence names another stock: what was typed for the old one does not carry over
        for name in ("ticker", "target_price", "horizon_years"):
            st.session_state[f"f_{name}"] = ""
            sources.pop(name, None)
            st.session_state["prefill_sources"].pop(name, None)
        notes.append((S["ticker_switched"][0].format(new=new_t, old=old_t), S["ticker_switched"][1].format(new=new_t, old=old_t)))
    for name, value, src in (("ticker", ex.ticker, ex.ticker_text), ("target_price", ex.target_price, ex.target_text),
                             ("horizon_years", ex.horizon_years, ex.horizon_text)):
        current, old = st.session_state[f"f_{name}"].strip(), sources.get(name)
        if value is None:
            # a value read from an earlier sentence does not belong to this one
            if old is not None and old[1].startswith(CLAIM_TEXT_PREFIX) and current == old[0]:
                st.session_state[f"f_{name}"] = ""
                sources.pop(name)
            continue
        val = format(value.normalize(), "f") if isinstance(value, Decimal) else str(value)
        if not _is_untouched(name) and (name == "ticker" or _is_number(current)):  # a typed value that is not a number gives way
            if current != val:  # the user's own entry wins, but say so instead of skipping it silently
                kept_zh.append(f"{FIELD_META[name][0]} {current}（原文是 {val}）")
                kept_en.append(f"{FIELD_META[name][1]} {current} (the claim says {val})")
            continue
        st.session_state[f"f_{name}"] = val
        sources[name] = (val, f"{CLAIM_TEXT_PREFIX}{src}")
        if name == "horizon_years" and ex.target_date is not None:
            found_zh.append(f"截止日 {ex.target_date}（「{src}」）")
            found_en.append(f"deadline {ex.target_date} (“{src}”)")
            continue
        found_zh.append(f"{FIELD_META[name][0]} {val}（「{src}」）")
        found_en.append(f"{FIELD_META[name][1]} {val} (“{src}”)")
    cond_src = sources.get("price_condition")
    if ex.condition and (cond_src is None or st.session_state["f_price_condition"] == cond_src[0]):
        st.session_state["f_price_condition"] = ex.condition
        sources["price_condition"] = (ex.condition, f"{CLAIM_TEXT_PREFIX}{ex.condition_text}")
        found_zh.append(f"{S['cond_' + ex.condition][0]}（「{ex.condition_text}」）")
        found_en.append(f"{S['cond_' + ex.condition][1]} (“{ex.condition_text}”)")
    elif not ex.condition and cond_src is not None and cond_src[1].startswith(CLAIM_TEXT_PREFIX) and st.session_state["f_price_condition"] == cond_src[0]:
        st.session_state["f_price_condition"] = "end"  # the earlier sentence's touch / close wording is gone
        sources.pop("price_condition")
    st.session_state["prefill_sources"] = sources
    st.session_state["extraction"] = ex
    dropped = _sync_company_data()  # a new sentence about another stock (or none) must not keep the old stock's numbers
    if ex.target_multiple is not None and ex.target_price is None:
        x = format(ex.target_multiple.normalize(), "f")
        found_zh.append(S["target_of"][0].format(x=x, text=ex.target_text))
        found_en.append(S["target_of"][1].format(x=x, text=ex.target_text))
    old_val = sources.get("valuation_multiple")
    if not ex.valuation_method and old_val is not None and old_val[1].startswith(CLAIM_TEXT_PREFIX) \
            and st.session_state["f_valuation_multiple"] == old_val[0]:
        st.session_state["f_valuation_multiple"] = ""  # the earlier sentence's valuation is not in this one
        sources.pop("valuation_multiple")
        if st.session_state["claim_valuation"] is not None:
            st.session_state["f_valuation_method"] = "price_to_sales"  # so is the method it named
        st.session_state["claim_valuation"] = None
    zh_text = S["recognized"][0].format(items="；".join(found_zh)) if found_zh else S["recognized_none"][0]
    en_text = S["recognized"][1].format(items="; ".join(found_en)) if found_en else S["recognized_none"][1]
    if ex.valuation_method and ex.valuation_multiple is not None:
        val = format(ex.valuation_multiple.normalize(), "f")
        kind = ("市盈率 P/E", "P/E") if ex.valuation_method == "price_to_earnings" else ("市销率 P/S", "P/S")
        current, old = st.session_state["f_valuation_multiple"].strip(), sources.get("valuation_multiple")
        if not current or _is_untouched("valuation_multiple") or (old is not None and old[1].startswith(CLAIM_TEXT_PREFIX)):
            st.session_state["f_valuation_method"] = ex.valuation_method
            st.session_state["f_valuation_multiple"] = val
            st.session_state["prefill_sources"]["valuation_multiple"] = (val, f"{CLAIM_TEXT_PREFIX}{ex.valuation_text}")
            st.session_state["claim_valuation"] = (ex.valuation_method, val, ex.valuation_text)
            zh_text = zh_text.rstrip("。") + f"；估值 {kind[0]} {val} 倍（「{ex.valuation_text}」）"
            en_text = en_text.rstrip(".") + f"; valuation {kind[1]} {val} (“{ex.valuation_text}”)"
        elif current != val:
            kept_zh.append(f"估值倍数 {current}（原文是 {kind[0]} {val}）")
            kept_en.append(f"valuation multiple {current} (the claim says {kind[1]} {val})")
    parts_zh, parts_en = [zh_text], [en_text]
    parts_zh += ex.notes_zh
    parts_en += ex.notes_en
    if kept_zh:
        parts_zh.append(S["kept_user"][0].format(items="；".join(kept_zh)))
        parts_en.append(S["kept_user"][1].format(items="; ".join(kept_en)))
    parts_zh += [n[0] for n in notes] + ([dropped[0]] if dropped else [])
    parts_en += [n[1] for n in notes] + ([dropped[1]] if dropped else [])
    zh_text = " ".join(x if x.endswith(("。", "！", "？")) else x + "。" for x in parts_zh if x)
    en_text = " ".join((x[0].upper() + x[1:]) if x.endswith((".", "!", "?")) else (x[0].upper() + x[1:] + ".") for x in parts_en if x)
    _msg("extract_msg", "warning" if (ex.notes_zh and not found_zh) or kept_zh or dropped or notes else "info", (zh_text, en_text))
    st.session_state["prefill_msg"] = None
    if st.session_state["f_ticker"].strip():
        _prefill()
    # "doubles" / "10x": the target is the reference price times the factor
    ref = st.session_state["f_reference_price"].strip()
    if ex.target_multiple is not None and ref and _is_untouched("target_price"):
        try:
            target = (Decimal(ref) * ex.target_multiple).quantize(Decimal("0.01"))
        except Exception:
            return
        val = format(target.normalize(), "f")
        st.session_state["f_target_price"] = val
        st.session_state["prefill_sources"]["target_price"] = (val, f"{CLAIM_TEXT_PREFIX}{ex.target_text} x {ex.target_multiple} of reference {ref}")
        note = (S["multiple_target"][0].format(ref=ref, x=ex.target_multiple, text=ex.target_text),
                S["multiple_target"][1].format(ref=ref, x=ex.target_multiple, text=ex.target_text))
        kind, (mzh, men) = st.session_state["extract_msg"]
        _msg("extract_msg", kind, (mzh + " " + note[0] + "。", men + " " + note[1] + "."))


def _method_changed() -> None:
    """Keep the prefilled base metric and default multiple consistent with the valuation method."""
    snap: Optional[ReferenceSnapshot] = st.session_state.get("prefill_snapshot")
    sources = st.session_state["prefill_sources"]
    if snap is None:
        return
    method = st.session_state["f_valuation_method"]
    claim_val = st.session_state.get("claim_valuation")
    for name, sug in (("base_annual_metric", _metric_suggestion(snap, method)), ("valuation_multiple", _multiple_suggestion(snap, method))):
        if name == "valuation_multiple" and claim_val and claim_val[0] == method:
            st.session_state["f_valuation_multiple"] = claim_val[1]  # back to the method the claim named: its multiple again
            sources[name] = (claim_val[1], f"{CLAIM_TEXT_PREFIX}{claim_val[2]}")
            continue
        if name not in sources or st.session_state[f"f_{name}"] != sources[name][0]:
            continue  # empty or edited by the user; leave it alone
        if sug is None:
            st.session_state[f"f_{name}"] = ""
            sources.pop(name)
        else:
            _apply(name, sug, sources)


def _save_sec_contact() -> None:
    email = st.session_state.get("sec_email_input", "").strip()
    ua = f"TickerCase/0.2 {email}"
    if not email or validate_user_agent(ua):
        _msg("sec_msg", "error", S["sec_bad"])
        return
    try:
        write_env_value("SEC_USER_AGENT", ua)
    except ValueError:
        _msg("sec_msg", "error", S["sec_bad"])
        return
    get_service.clear()
    _msg("sec_msg", "success", S["sec_saved"])


def _share_rate_value() -> Optional[str]:
    """The page takes a percent; the draft takes a yearly rate (1.5 -> 0.015). Unparseable text passes through for validation."""
    mode = st.session_state["f_share_mode"]
    if mode == "absolute":
        return None
    if mode == "flat":
        return "0"
    text = st.session_state["f_share_rate_pct"].strip().rstrip("%").strip()
    if not text:
        return None
    try:
        return format(Decimal(text) / 100, "f")
    except Exception:
        return text


def _save_ai_key() -> None:
    key = st.session_state.get("ai_key_input", "").strip()
    if not key.startswith("sk-ant-") or len(key) < 20 or " " in key:
        _msg("ai_msg", "error", ("key 格式不对（应以 sk-ant- 开头）。", "The key should start with sk-ant-."))
        return
    write_env_value("ANTHROPIC_API_KEY", key)
    get_service.clear()
    _msg("ai_msg", "success", ("已保存。", "Saved."))


def _narrate(key_suffix: str, force: bool = False) -> None:
    result = st.session_state["history_selected"] if key_suffix != "current" else st.session_state["result"]
    if result is None:
        return
    get_service().narrate(result, language=lang(), force=force)


def _case_of(key_suffix: str) -> Optional[CaseResult]:
    return st.session_state["result"] if key_suffix == "current" else st.session_state["history_selected"]


def _case_mode(result: CaseResult) -> str:
    """The data mode a case ran in, so a proposal reads the same kind of data (live, replay or synthetic)."""
    modes = {result.data_modes.get(k, "") for k in ("market_prices", "sec_filings")}
    return "synthetic" if "synthetic" in modes else "replay" if "replay" in modes else "live"


def _use_catalyst(key_suffix: str, name: str, day, move: Optional[float]) -> None:
    result = _case_of(key_suffix)
    if result is None:
        return
    lo, hi = result.created_at.date() + timedelta(days=1), ck.deadline_of(result)
    st.session_state[f"sc_name_{key_suffix}"] = name
    st.session_state[f"sc_date_{key_suffix}"] = min(max(day, lo), hi)
    if move is not None:
        _use_market_move(key_suffix, move)
    st.session_state[f"cat_msg_{key_suffix}"] = (name, str(day))


def _confirm_catalysts(key_suffix: str) -> None:
    result = _case_of(key_suffix)
    if result is None or result.catalyst_proposal is None:
        return
    accepted = [c.id for c in result.catalyst_proposal.catalysts if st.session_state.get(f"cat_acc_{key_suffix}_{c.id}")]
    get_service().confirm_catalysts(result, accepted)


def _discard_proposal(key_suffix: str) -> None:
    result = _case_of(key_suffix)
    if result is not None and result.catalyst_proposal is not None:
        get_service().confirm_catalysts(result, [])


def _auto_confirm(key_suffix: str) -> None:
    result = _case_of(key_suffix)
    if result is not None:
        get_service().auto_confirm(result)


def _remove_catalyst(key_suffix: str, catalyst_id: str) -> None:
    result = _case_of(key_suffix)
    if result is not None:
        get_service().remove_catalyst(result, catalyst_id)


def _go(page: str) -> None:
    st.session_state["page"] = page


def _go_report(rpage: str) -> None:
    st.session_state["page"] = "result"
    st.session_state["rpage"] = rpage


def _read_and_next() -> None:
    """READ on ① Claim: read the sentence and fill in; when there is something to check, ② Check opens."""
    _extract_and_fill()
    if st.session_state["f_ticker"].strip():
        st.session_state["page"] = "check"


def _start_run() -> None:
    """RUN: the run page fetches and computes once, then opens ① Answer."""
    draft = current_draft()
    if confirmation_state(draft, st.session_state["confirmation"]) != "confirmed":
        return
    st.session_state["run_pending"] = True
    st.session_state["run_error"] = None
    st.session_state["page"] = "run"


def _enter_console() -> None:
    st.session_state["booted"] = True


def _replay_boot() -> None:
    st.session_state["boot_n"] += 1


def _open_tape(case_id: str) -> None:
    st.session_state["view"] = "history"
    st.session_state["open_case"] = case_id
    st.session_state["rpage"] = "answer"


def _show_history() -> None:
    st.session_state["view"] = "history"


def sec_gate() -> bool:
    """True while live SEC requests are impossible because no valid contact email is set."""
    return bool(validate_user_agent(get_service().settings.sec_user_agent))


def current_draft() -> ClaimDraft:
    values = {name: (st.session_state[f"f_{name}"] or None) for name in DRAFT_FIELDS}
    values["valuation_method"] = st.session_state["f_valuation_method"]
    mode = st.session_state["f_share_mode"]
    values["share_change_mode"] = mode
    values["share_change_rate"] = _share_rate_value()
    values["price_condition"] = st.session_state["f_price_condition"]
    if mode != "absolute":
        values["target_assumed_shares"] = None
    # a source label only applies while the field still holds the value it filled in
    sources = {("share_change_rate" if name == "share_rate_pct" else name): src
               for name, (val, src) in st.session_state["prefill_sources"].items() if st.session_state.get(f"f_{name}") == val}
    if mode != "trend":
        sources.pop("share_change_rate", None)
    values["field_sources"] = sources or None
    return ClaimDraft(**values)


def show_msg(key: str, container=None, only: tuple[str, ...] = ("success", "warning", "error", "info")) -> None:
    msg = st.session_state.get(key)
    if not msg or msg[0] not in only:
        return
    kind, (zh_text, en_text) = msg
    target = container or st
    {"success": target.success, "warning": target.warning, "error": target.error, "info": target.info}[kind](zh_text if zh() else en_text)


# ------------------------------------------------------------------ start-up screen


def view_boot() -> None:
    """First page of a session: the console powers on (about 1.5 s of stepped motion), then ENTER opens it."""
    z = zh()
    mode = st.session_state["sec_mode"]
    settings = get_service().settings
    store = get_service().store
    rows = ck.boot_rows(z, version=__version__, mode=mode, mode_label=MODES[mode][0 if z else 1], sec_set=not sec_gate(),
                        ai_set=bool(settings.anthropic_api_key), tapes=store.count() if store is not None else 0)
    link = ("amber" if sec_gate() else "green") if mode in ("live", "record") else "off"
    st.html(ck.BOOT_CSS)
    with st.container(key=f"boot-{st.session_state['boot_n']}"):
        top, switch = st.columns([6, 1], vertical_alignment="center")
        top.markdown(ck.boot_top(z, link=link, warn=sec_gate() and mode in ("live", "record"), clock=f"TC {get_service().now():%Y-%m-%d · %H:%M} UTC"),
                     unsafe_allow_html=True)
        switch.radio(t("language"), options=["zh", "en"], format_func=lambda x: "中" if x == "zh" else "EN", key="lang", horizontal=True,
                     label_visibility="collapsed")
        html_block(ck.boot_main(z, rows))
        with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
            st.button(t("boot_enter"), key="btn_boot_enter", type="primary", on_click=_enter_console, shortcut="Enter")
            html_block(ck.para(t("boot_note"), "tc-bootnote"))
            st.space("stretch")
            st.button(t("boot_replay"), key="btn_boot_replay", on_click=_replay_boot)


# ------------------------------------------------------------------ bridge, step keys and footer (every page)


def bridge_unit(*, result_page: bool, warn: int) -> None:
    mode = st.session_state["sec_mode"]
    link = ("amber" if sec_gate() else "green") if mode in ("live", "record") else "off"
    chips = [f"TC {get_service().now():%Y-%m-%d · %H:%M} UTC", f"{t('data_chip')} · {MODES[mode][0 if zh() else 1]}"]
    with st.container(key="u-c-bridge"):
        left, right = st.columns([1, 1], vertical_alignment="center")
        left.markdown(ck.bridge(zh(), sys_on=result_page, link=link, warn=warn, chips=chips), unsafe_allow_html=True)
        with right, st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small"):
            if result_page:
                st.button(t("back_new"), key="btn_new", on_click=_new_claim, help=t("back_new_help"))
            st.button(t("s_to_answer"), key="btn_to_simple", on_click=_to_simple, help=t("s_to_answer_help"))
            st.radio(t("view"), options=["new", "history", "sys"], key="view", horizontal=True, label_visibility="collapsed",
                     format_func=labels({"new": S["view_new"], "history": S["view_history"], "sys": S["view_sys"]}))
            st.radio(t("tube"), options=["grn", "amb"], format_func=lambda x: "GRN" if x == "grn" else "AMB", key="tube", horizontal=True,
                     label_visibility="collapsed")
            st.radio(t("language"), options=["zh", "en"], format_func=lambda x: "中" if x == "zh" else "EN", key="lang", horizontal=True,
                     label_visibility="collapsed")


def footer_unit() -> None:
    with st.container(key="u-o-footer"):
        html_block(ck.footer(zh()))
        # a new step or page opens at its top: Streamlit keeps the scroll position of the page before
        hist = st.session_state.get("history_selected")
        here = (st.session_state["view"], st.session_state["page"], st.session_state["rpage"], hist.case_id if hist is not None else "")
        if st.session_state.get("shown_at") != here:
            st.session_state["shown_at"] = here
            st.session_state["scroll_n"] = st.session_state.get("scroll_n", 0) + 1
            # identical markup in two runs in a row would be kept, not run again: the counter makes each one new
            script = SCROLL_REPORT if st.session_state["view"] == "history" and hist is not None else SCROLL_TOP
            st.html(script.replace("<script>", f"<script>/* {st.session_state['scroll_n']} */", 1), unsafe_allow_javascript=True)


def step_label(steps: dict, key: str) -> str:
    """'② 核对' / '② Check'."""
    return f"{CIRCLED[list(steps).index(key)]} {steps[key][0 if zh() else 1]}"


def _set_rpage(rpage: str) -> None:
    st.session_state["rpage"] = rpage


def nav_keys(*, here: str, inputs: bool, report_on: bool, run_on: bool, report_click, warn: int = 0) -> None:
    """The step keys: the three input steps (case view only), then the seven report pages. The current one is lit."""
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key="navrow"):
        if inputs:
            st.markdown(ck.dymo(t("nav_input"), small=True), unsafe_allow_html=True, width="content")
            for k in INPUT_STEPS:
                # the run key opens the run page; only its RUN button fetches and computes
                st.button(step_label(INPUT_STEPS, k), key=f"nav_{k}", type="primary" if here == k else "secondary", on_click=_go, args=(k,),
                          disabled=k == "run" and not run_on and not report_on and here != "run")
            st.markdown('<span class="tc-navsep"></span>', unsafe_allow_html=True, width="content")
        st.markdown(ck.dymo(t("nav_report"), small=True), unsafe_allow_html=True, width="content")
        for k in REPORT_PAGES:
            label = step_label(REPORT_PAGES, k) + (f" ● {warn}" if k == "data" and warn else "")
            st.button(label, key=f"nav_{k}", type="primary" if here == k else "secondary", on_click=report_click, args=(k,), disabled=not report_on)


def nav_foot(back: Optional[tuple[str, object, tuple]], on: Optional[tuple[str, object, tuple]]) -> None:
    """◀ back and next ▶ at the bottom of a page: (label, callback, args) each."""
    with st.container(horizontal=True, vertical_alignment="center", key="navfoot"):
        if back:
            st.button(t("prev", p=back[0]), key="nav_prev", on_click=back[1], args=back[2])
        st.space("stretch")
        if on:
            st.button(t("next", p=on[0]), key="nav_next", type="primary", on_click=on[1], args=on[2])


def info(*texts: str) -> None:
    """The explanations of a part, folded under ⓘ: the page shows the result first."""
    texts = [x for x in texts if x]
    if texts:
        with st.expander(t("info")):
            for x in texts:
                st.caption(x)


def _sync_url(**params) -> None:
    """Keep the open report in the address, so a reload opens the same page (inputs that were never run are not kept)."""
    want = {k: str(v) for k, v in params.items() if v}
    if st.query_params.to_dict() != want:
        st.query_params.from_dict(want)


def _restore_from_url() -> None:
    """First run of a session: reopen the report page (or view) the address names."""
    if st.session_state.get("url_read"):
        return
    st.session_state["url_read"] = True
    qp = st.query_params
    case_id, page, view = qp.get("case"), qp.get("p"), qp.get("v")
    store = get_service().store
    case = None
    if case_id and store is not None:
        try:
            case = store.load(case_id)
        except (ValueError, OSError):
            case = None
    if case is not None:
        st.session_state.update(view="history", open_case=case.case_id, rpage=page if page in REPORT_PAGES else "answer", booted=True, ui="expert")
    elif view in ("history", "sys"):
        st.session_state["view"] = view
        st.session_state["ui"] = "expert"  # these pages belong to the console


# ------------------------------------------------------------------ input steps


def field(name: str, container=None, on_change=None) -> None:
    zh_label, en_label, placeholder, help_zh, help_en = FIELD_META[name]
    label, help_text = (zh_label, help_zh) if zh() else (en_label, help_en)
    target = container or st
    src = st.session_state["prefill_sources"].get(name)
    line = ""
    if src and st.session_state.get(f"f_{name}") == src[0]:
        kind = "def" if src[1].startswith(DEFAULT_PREFIX) else "claim" if src[1].startswith(CLAIM_TEXT_PREFIX) else "data"
        text = source_text(src[1].removeprefix(DEFAULT_PREFIX).removeprefix(CLAIM_TEXT_PREFIX))
        label = f"{label} {ck.MARKS[kind]}"
        line = ck.src_line(kind, (f"「{text}」" if zh() else f"“{text}”") if kind == "claim" else text, zh())
    elif src and st.session_state.get(f"f_{name}", "").strip():
        line = ck.src_line("user", t("you_changed", v=src[0]), zh())
    if name == "claim_text":
        target.text_area(label, key=f"f_{name}", placeholder=placeholder[0 if zh() else 1], help=help_text, height=110, label_visibility="collapsed")
    else:
        hint = placeholder if not placeholder or placeholder.startswith("YYYY") else (f"例如 {placeholder}" if zh() else f"e.g. {placeholder}")
        target.text_input(label, key=f"f_{name}", placeholder=hint, help=help_text, on_change=on_change)
    if line:
        target.markdown(line, unsafe_allow_html=True)


def render_sec_form() -> None:
    st.caption(t("sec_missing"))
    c = st.columns([3, 1], vertical_alignment="bottom")
    c[0].text_input(t("sec_email"), key="sec_email_input", placeholder="you@example.org")
    c[1].button(t("sec_save"), key="btn_sec_save", on_click=_save_sec_contact, width="stretch")
    show_msg("sec_msg")


def render_clm() -> None:
    i = 0 if zh() else 1
    html_block(ck.unit_head(t("u_clm"), ck.chip(t("clm_flow")), "u-clm") + ck.hero(zh()))
    field("claim_text")
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.button(t("ex_ps"), on_click=_load_example, args=("ps",), key="btn_example_ps")
        st.button(t("ex_pe"), on_click=_load_example, args=("pe",), key="btn_example_pe")
        st.button(t("clear"), on_click=_clear_form, key="btn_clear")
        st.space("stretch")
        st.button(t("prefill"), key="btn_prefill", on_click=_read_and_next, help=t("prefill_help"), type="primary")
    # a READ that found a ticker moves on to ② Check and shows its messages there; one that did not stays here and says why
    stayed = not st.session_state["f_ticker"].strip()
    show_msg("extract_msg", only=("success", "warning", "error", "info") if stayed else ("error",))
    show_msg("prefill_msg", only=("success", "warning", "error", "info") if stayed else ("error",))
    st.radio(t("mode"), options=list(MODES), format_func=labels(MODES), key="sec_mode", horizontal=True,
             help=t("mode_help") + " " + MODE_NOTES[st.session_state["sec_mode"]][i], on_change=_mode_changed)
    if sec_gate() and st.session_state["sec_mode"] in ("live", "record"):
        render_sec_form()


def render_sys() -> None:
    i = 0 if zh() else 1
    html_block(ck.unit_head(t("u_sys"), "", "u-sys"))
    st.radio(t("mode"), options=list(MODES), format_func=labels(MODES), key="sec_mode", horizontal=True, help=t("mode_help"), on_change=_mode_changed)
    st.caption(MODE_NOTES[st.session_state["sec_mode"]][i])
    if sec_gate():
        html_block(ck.sub_head(t("sec_setup")))
        render_sec_form()
    else:
        html_block(ck.sub_head(t("sec_setup")) + f'<div style="margin:10px 0 14px">{ck.lamp_row("green", t("sec_ok"))}</div>')
        show_msg("sec_msg")
    html_block(ck.sub_head(t("ai_setup")) + f'<p class="tc-para" style="margin:10px 0 4px">{esc(t("ai_optional"))}</p>')
    if not get_service().settings.anthropic_api_key:
        st.caption(t("ai_missing"))
        st.text_input(t("ai_key"), key="ai_key_input", type="password", placeholder="sk-ant-...")
        st.button(t("ai_save"), key="btn_ai_save", on_click=_save_ai_key)
    else:
        html_block(f'<div style="margin:6px 0 10px">{ck.lamp_row("green", t("ai_ok"))}</div>')
        st.toggle(t("ai_auto"), key="ai_auto", help=t("ai_auto_help"))
    show_msg("ai_msg")


def group(key: str) -> None:
    title, note = S[key][0 if zh() else 1]
    html_block(ck.group_head(title, note))


def render_share_input() -> None:
    mode = st.session_state["f_share_mode"]
    if mode == "absolute":
        field("target_assumed_shares")
        return
    if mode == "flat":
        st.caption(t("flat_note"))
    else:
        field("share_rate_pct")
    rate = _share_rate_value()
    current, years = st.session_state["f_current_shares"].strip(), st.session_state["f_horizon_years"].strip()
    if not current:
        st.caption(t("shares_need_current"))
        return
    try:
        r, c, y = Decimal(rate or "0"), Decimal(current.replace(",", "")), Decimal(years)
        n = c * ((1 + r).ln() * y).exp()
    except Exception:
        return
    st.caption(t("shares_result", n=f"{n:,.0f}", c=f"{c:,.0f}", sign="+" if r >= 0 else "−", r=f"{abs(r) * 100:.2f}", y=format(y.normalize(), "f")))


def render_key_inputs() -> None:
    """The five values a claim stands on: what counts, ticker, target, time, and the price it starts from."""
    with st.container(key="g-claim"):
        group("key_inputs")
        src = st.session_state["prefill_sources"].get("price_condition")
        mark = " ✎" if src and src[0] == st.session_state["f_price_condition"] else ""
        st.radio(t("condition") + mark, options=["touch", "end"], format_func=labels({x: S[f"cond_{x}"] for x in ("touch", "end")}), key="f_price_condition",
                 horizontal=True, help=t("condition_help"))
        c = st.columns(3)
        field("ticker", c[0], on_change=_ticker_changed)
        field("target_price", c[1])
        field("horizon_years", c[2])
        c = st.columns([2, 2, 2], vertical_alignment="bottom")
        field("reference_price", c[0])
        field("reference_price_date", c[1])
        c[2].button(t("refill"), key="btn_refill", on_click=_prefill, help=t("refill_help"), width="stretch")


def _more_defaults() -> int:
    """How many of the folded inputs still hold a default assumption (◇)."""
    sources = st.session_state["prefill_sources"]
    return sum(1 for n in MORE_FIELDS if n in sources and sources[n][1].startswith(DEFAULT_PREFIX) and st.session_state.get(f"f_{n}") == sources[n][0])


MORE_ISSUE_FIELDS = set(MORE_FIELDS) | {"share_change_rate", "share_change_mode", "valuation_method", "target_assumed_shares"}


def render_more_inputs(validation) -> None:
    """Valuation, shares, peers and extras, folded; open by themselves when one of them is wrong or missing."""
    trouble = any(i.field in MORE_ISSUE_FIELDS for i in validation.issues) or any(m.blocking and m.field in MORE_ISSUE_FIELDS for m in validation.missing_fields)
    d = _more_defaults()
    label = t("more_inputs", n=len(MORE_FIELDS) + 2) + (t("more_defaults", d=d) if d else "")
    with st.expander(label, expanded=trouble, key="more_inputs"):  # a key keeps it open while its label (the ◇ count) changes
        a, b = st.columns(2)
        with a, st.container(key="g-price"):
            group("g_price")
            c = st.columns(2)
            field("currency", c[0])
            field("current_shares", c[1])
            field("reference_price_source")
            st.selectbox(t("share_mode"), options=list(SHARE_MODES), format_func=labels({x: S[f"sm_{x}"] for x in SHARE_MODES}), key="f_share_mode",
                         help=t("share_mode_help"))
            render_share_input()
        with b, st.container(key="g-val"):
            group("g_val")
            c = st.columns(2)
            c[0].selectbox(t("method"), options=list(METHODS), format_func=labels({"price_to_sales": S["m_ps"], "price_to_earnings": S["m_pe"]}),
                           key="f_valuation_method", on_change=_method_changed, help=t("method_help"))
            field("valuation_multiple", c[1])
            field("base_annual_metric")
            c = st.columns(2)
            field("base_metric_currency", c[0])
            field("base_metric_period", c[1])
        with st.container(key="g-extra"):
            group("g_extra")
            c = st.columns(2)
            field("peer_tickers", c[0])
            field("filings_since", c[1])
            c = st.columns(2)
            field("probability_drift", c[0])
            field("probability_volatility", c[1])
            st.caption(t("prob_note"))


def render_checks(validation) -> None:
    blocking = [m for m in validation.missing_fields if m.blocking]
    if not validation.issues and not blocking:  # heading and lamp in one block, so the lamp sits under the rule
        html_block(ck.sub_head(t("checks")) + f'<div style="margin:8px 0 14px">{ck.lamp_row("green", t("checks_ok"))}</div>')
    else:
        html_block(ck.sub_head(t("checks")))
    for issue in validation.issues:
        st.error(issue_text(issue))
    if blocking:
        st.warning(t("missing_core") + ("、" if zh() else ", ").join(label_of(m.field).replace("（可选）", "").replace(" (optional)", "") for m in blocking))
    optional = [m for m in validation.missing_fields if not m.blocking]
    if optional:
        st.caption(t("optional_missing") + ("；" if zh() else "; ").join(missing_text(m) for m in optional))
    for w in (validation.warnings_zh if zh() else validation.warnings):
        st.caption("⚠ " + w)


def _forget_case_widgets(key_suffix: str) -> None:
    """Drop the scenario sliders, date and catalyst ticks kept under this suffix, so a new report starts from its own values."""
    for key in [k for k in list(st.session_state.keys()) if isinstance(k, str)]:
        if key.startswith(SCENARIO_KEYS + ("cat_msg_",)) and (key.endswith(f"_{key_suffix}") or key.startswith(f"cat_acc_{key_suffix}_")):
            del st.session_state[key]


def run_case(draft: ClaimDraft, confirmation: Confirmation, board, painter=None) -> None:
    """Fetch and evaluate, showing each data step on the pipeline screen, then open ① Answer."""
    paint = painter or ck.pipeline
    st.session_state["result"] = None
    st.session_state["run_error"] = None
    st.html(ck.page_css([], flowing=True))
    auto = bool(st.session_state.get("ai_auto")) and bool(get_service().settings.anthropic_api_key)
    steps_shown = STEP_LABELS | ({"narrative": ("AI 叙述", "AI narrative")} if auto else {})
    live_steps: dict[str, str] = {}

    def on_step(step: str, step_state: str) -> None:
        live_steps[step] = step_state
        board.markdown(paint(live_steps, zh(), steps_shown), unsafe_allow_html=True)

    board.markdown(paint(live_steps, zh(), steps_shown), unsafe_allow_html=True)
    try:
        result = get_service().evaluate(draft, confirmation, sec_mode=st.session_state["sec_mode"], progress=on_step)
        st.session_state["result"] = result
        st.session_state["result_mode"] = st.session_state["sec_mode"]
        if auto and result.oracle is not None:
            on_step("narrative", "running")
            try:
                get_service().narrate(result, language=lang())
            except Exception as exc:  # the report stands without a narrative
                _msg("ai_msg", "error", (S["ai_failed"][0] + f"{type(exc).__name__}: {exc}", S["ai_failed"][1] + f"{type(exc).__name__}: {exc}"))
        st.session_state["page"] = "result"
        st.session_state["rpage"] = "answer"
        _forget_case_widgets("current")  # the scenario and catalyst choices of the previous report belong to it
    except Exception as exc:  # unexpected failure; keep page usable and show it
        st.session_state["run_error"] = f"{type(exc).__name__}: {exc}"
    st.rerun()


def render_cnf(current: bool) -> None:
    filled = any(st.session_state[f"f_{n}"].strip() for n in TEXT_FIELDS if n != "claim_text") or bool(st.session_state["prefill_sources"])
    head = st.empty()
    claim = st.session_state["f_claim_text"].strip()
    if claim:
        html_block(f'<div class="tc-quote"><span class="tc-tiny">{esc(t("claim_quote"))}</span><b class="tc-serif">{esc(claim)}</b></div>')
    # what READ found: problems stay in sight, the rest of the log folds
    show_msg("extract_msg", only=("warning", "error"))
    show_msg("prefill_msg", only=("warning", "error"))
    if any((st.session_state.get(k) or ("",))[0] in ("success", "info") for k in ("extract_msg", "prefill_msg")):
        with st.expander(t("read_log")):
            show_msg("extract_msg", only=("success", "info"))
            show_msg("prefill_msg", only=("success", "info"))
    validation = validate_draft(current_draft(), today=get_service().today())
    render_key_inputs()
    render_more_inputs(validation)
    draft = current_draft()
    if filled:
        render_checks(validation)
    info(t("cnf_hint") if filled else t("cnf_stby"), t("marks"))
    row = st.columns([3, 2, 2], vertical_alignment="center")
    if row[1].button(t("confirm"), key="btn_confirm", width="stretch"):
        try:
            st.session_state["confirmation"] = confirm(draft, now=get_service().now, today=get_service().today())
            st.session_state["confirm_feedback"] = None
        except ConfirmationError:
            st.session_state["confirmation"] = None
            st.session_state["confirm_feedback"] = fingerprint(draft)  # shown until the inputs change
    confirmation = st.session_state["confirmation"]
    state = confirmation_state(draft, confirmation)
    row[2].button(t("run"), key="btn_run", type="primary", disabled=state != "confirmed", width="stretch", on_click=_start_run)
    row[0].markdown(ck.keyswitch(state == "confirmed", zh()), unsafe_allow_html=True)
    if st.session_state["confirm_feedback"] and st.session_state["confirm_feedback"] == fingerprint(draft):
        st.error(t("invalid_confirm"))
    if state == "confirmed":
        st.success(t("confirmed", t=f"{confirmation.confirmed_at:%Y-%m-%d %H:%M:%S}"))
    elif state == "stale":
        st.warning(t("stale"))
    elif filled:
        st.info(t("unconfirmed"))
    word = {"confirmed": "ARM", "stale": "SAFE · STALE"}.get(state, "SAFE" if filled else "STBY")
    head.markdown(ck.unit_head(t("u_cnf"), ck.chip(word), "u-cnf"), unsafe_allow_html=True)
    result = st.session_state["result"]
    if result is None:
        return
    if current:
        html_block(ck.lamp_row("green", t("ready")) + ck.tape(result, zh()))
        st.button(t("open_report"), key="btn_open", on_click=_go_report, args=("answer",), type="primary")
    elif result.confirmed_claim is None:  # blocked before any data was fetched
        for issue in result.validation_issues:
            st.error(issue_text(issue))
        for w in notes_of(result):
            st.warning(w)
    else:
        st.warning(t("hidden"))


def render_tapes() -> None:
    html_block(ck.unit_head(t("u_hist"), ck.chip(t("hist_hint")), "u-hist"))
    store = get_service().store
    cases = [c for c in (store.list_cases() if store is not None else []) if c.confirmed_claim is not None][:3]
    if not cases:
        st.caption(t("history_empty"))
        return
    for c in cases:
        a, b = st.columns([7, 1], vertical_alignment="center")
        a.markdown(ck.tape(c, zh()), unsafe_allow_html=True)
        b.button(t("play"), key=f"btn_tape_{c.case_id}", on_click=_open_tape, args=(c.case_id,), width="stretch")
    st.button(t("hist_all"), key="btn_hist_all", on_click=_show_history)


def input_frame(page: str, current: bool) -> None:
    """Bridge and step keys above an input step."""
    bridge_unit(result_page=False, warn=1 if sec_gate() and st.session_state["sec_mode"] in ("live", "record") else 0)
    state = confirmation_state(current_draft(), st.session_state["confirmation"])
    with st.container(key="u-c-nav"):
        nav_keys(here=page, inputs=True, report_on=current, run_on=state == "confirmed", report_click=_go_report)


def view_claim(current: bool) -> None:
    input_frame("claim", current)
    with st.container(key="u-c-clm"):
        render_clm()
    with st.container(key="u-c-hist"):
        render_tapes()
    nav_foot(None, (step_label(INPUT_STEPS, "check"), _go, ("check",)))
    footer_unit()
    st.html(ck.page_css([("u-c-clm", 1)]))


def view_check(current: bool) -> None:
    input_frame("check", current)
    with st.container(key="u-b-cnf"):
        render_cnf(current)
    nav_foot((step_label(INPUT_STEPS, "claim"), _go, ("claim",)), (step_label(REPORT_PAGES, "answer"), _go_report, ("answer",)) if current else None)
    footer_unit()
    st.html(ck.page_css([("u-b-cnf", 2)]))


def view_run(current: bool) -> None:
    input_frame("run", current)
    with st.container(key="u-c-run"):
        html_block(ck.unit_head(t("u_run"), "", "u-run"))
        claim = st.session_state["f_claim_text"].strip() or st.session_state["f_ticker"].strip()
        if claim:
            html_block(f'<h1 class="tc-claim tc-claim-dark">{esc(claim)}</h1>')
        board = st.empty()
        if st.session_state["run_pending"]:
            st.session_state["run_pending"] = False
            st.caption(t("run_wait"))
            run_case(current_draft(), st.session_state["confirmation"], board)
        else:
            confirmed = confirmation_state(current_draft(), st.session_state["confirmation"]) == "confirmed"
            if st.session_state["run_error"]:
                st.error(t("run_failed") + st.session_state["run_error"])
                st.caption(t("run_kept"))
            elif current:
                html_block(ck.lamp_row("green", t("ready")) + ck.tape(st.session_state["result"], zh()))
            elif confirmed:
                st.info(t("run_ready"))
            else:
                st.info(t("run_none"))
            with st.container(horizontal=True, key="runkeys"):
                st.button(t("run_back"), key="btn_run_back", on_click=_go, args=("check",))
                if current:
                    st.button(t("open_report"), key="btn_run_open", on_click=_go_report, args=("answer",), type="primary")
                if confirmed:
                    st.button(t("rerun") if current or st.session_state["run_error"] else t("run"), key="btn_run_again",
                              on_click=_start_run, type="secondary" if current else "primary")
    footer_unit()
    st.html(ck.page_css([("u-c-run", 3)]))


def view_sys() -> None:
    """Setup (data mode, SEC contact, Claude key) and the guide to the ten data sources and four methods."""
    bridge_unit(result_page=False, warn=1 if sec_gate() and st.session_state["sec_mode"] in ("live", "record") else 0)
    with st.container(key="u-o-sys"):
        render_sys()
    with st.container(key="u-o-feed"):
        html_block(ck.feed_info(zh(), t("u_feed")))
    with st.container(key="u-b-mth"):
        html_block(ck.methods_info(zh(), t("u_mth")))
    footer_unit()
    _sync_url(v="sys")
    st.html(ck.page_css([("u-o-sys", 1), ("u-o-feed", 2), ("u-b-mth", 3)]))


# ------------------------------------------------------------------ report channel 1: layered report


def render_report(report: Optional[PlainReport]) -> None:
    if report is None:
        st.caption(t("r_none"))
        return
    i = 0 if zh() else 1
    html_block(f'<div class="tc-h">{esc(t("r_layers"))}</div>')
    for layer in report.layers:
        html_block(f'<div class="tc-layer">{esc(tr(layer.title))}</div>'
                   + table(S["r_cols"][i], [(tone_dot(TONE_OF_ROW[r.tone]), tr(r.signal), tr(r.data), tr(r.meaning)) for r in layer.rows], nums=(2,)))
    html_block(f'<div class="tc-h">{esc(t("r_analysis"))}</div>')
    agree, against, split, notes = ck.sorted_signals(report)
    cards = [(t("r_agree"), [f"{m} {tr(x)}" for _, m, x in agree] or [t("r_agree_none")]),
             (t("r_diverge"), [tr(x) for _, _, x in split] or [t("r_diverge_none")])]
    if against:
        cards.append((t("r_against"), [tr(x) for _, _, x in against]))
    if notes:
        cards.append((t("r_notes"), [tr(x) for _, _, x in notes]))
    for col, (title, items) in zip(st.columns(len(cards)), cards):
        col.markdown(f'<div class="tc-card"><b>{esc(title)}</b>{bullets(items)}</div>', unsafe_allow_html=True)
    if report.time_view:
        html_block(f'<div class="tc-layer">{esc(t("r_time"))}</div>'
                   + table(S["r_time_cols"][i], [(tr(r.signal), tr(r.data), tr(r.meaning)) for r in report.time_view]))
    if report.scenarios:
        html_block(f'<div class="tc-h">{esc(t("r_scen"))}</div>'
                   + table(S["r_scen_cols"][i], [(tr(x.name), tr(x.assumptions), x.price or "—", x.vs_target or "—", tr(x.meaning))
                                                 for x in report.scenarios], nums=(2, 3)))
        st.caption(tr(report.scenario_note))
    html_block(f'<div class="tc-h">{esc(t("r_concl"))}</div><div class="tc-sub" style="font-size:.95rem;opacity:1">{esc(tr(report.verdict_meaning))}</div>')
    c1, c2 = st.columns(2)
    c1.markdown(f'<div class="tc-card"><b class="tc-good">↑ {esc(t("r_up"))}</b>{bullets([tr(x) for x in report.upside] or ["—"])}</div>', unsafe_allow_html=True)
    c2.markdown(f'<div class="tc-card"><b class="tc-bad">↓ {esc(t("r_down"))}</b>{bullets([tr(x) for x in report.downside] or ["—"])}</div>', unsafe_allow_html=True)
    if report.monitor:
        html_block(f'<div class="tc-h">{esc(t("r_monitor"))}</div>'
                   + table(S["r_mon_cols"][i], [(tr(m.signal), tr(m.current), tr(m.threshold), tr(m.meaning)) for m in report.monitor]))


# ------------------------------------------------------------------ report channel 2: scenario


def _years_left(result: CaseResult) -> float:
    return max((result.oracle.target_date - result.created_at.date()).days / 365.25, 1 / 365.25)


def _use_market_move(key_suffix: str, move: float) -> None:
    pct = int(round(min(move, 3.0) * 100))
    st.session_state[f"sc_up_{key_suffix}"] = max(1, pct)
    st.session_state[f"sc_down_{key_suffix}"] = -min(90, max(1, pct))


def kpi(label: str, value: str, main: bool = False) -> str:
    return f'<div class="tc-kpi{" main" if main else ""}"><div class="k">{esc(label)}</div><div class="v">{esc(value)}</div></div>'


@st.fragment
def tab_scenario(result: CaseResult, key_suffix: str) -> None:
    o = result.oracle
    vol0 = o.base_volatility or o.implied_volatility if o is not None else None
    if o is None or not o.spot or not vol0:
        st.info(t("sc_need"))
        return
    today = result.created_at.date()
    k = key_suffix
    if o.target_date <= today + timedelta(days=1):  # no day is left between tomorrow and the deadline for an event
        st.info(t("sc_too_close", d=o.target_date))
        return
    c1, c2 = st.columns([2, 1])
    c1.text_input(t("sc_event"), key=f"sc_name_{k}", placeholder=t("sc_event_ph"))
    default_date = min(today + timedelta(days=182), o.target_date - timedelta(days=1))
    kept = st.session_state.get(f"sc_date_{k}")
    if kept is not None and not (today + timedelta(days=1) <= kept <= o.target_date):
        st.session_state[f"sc_date_{k}"] = default_date  # a date from another report outside this one's span
    st.session_state.setdefault(f"sc_date_{k}", default_date)
    ev_date = c2.date_input(t("sc_date"), min_value=today + timedelta(days=1), max_value=o.target_date, key=f"sc_date_{k}")

    with st.container(border=True):
        st.markdown(f"**{t('sc_market')}**")
        term = result.options.term if result.options is not None else []
        if not term:
            st.caption(t("sc_no_term"))
        else:
            ev = event_move(term, ev_date, today)
            if ev.status == "ok":
                st.markdown(t("sc_move_ok" if ev.before_expiry else "sc_move_ok_first", d=ev_date, m=f"{ev.move * 100:.0f}%", b=ev.before_expiry, a=ev.after_expiry))
                st.button(t("sc_use_market"), key=f"sc_use_{k}", on_click=_use_market_move, args=(k, ev.move))
            elif ev.status == "not_priced":
                st.markdown(t("sc_move_flat", d=ev_date))
            else:
                st.caption(t("sc_move_na") + tr(ev.note))
            if ev.note and ev.status == "ok":
                st.caption(tr(ev.note))

    st.markdown(f"**{t('sc_yours')}**")
    st.session_state.setdefault(f"sc_up_{k}", 60)
    st.session_state.setdefault(f"sc_down_{k}", -30)
    st.session_state.setdefault(f"sc_p_{k}", 50)
    st.session_state.setdefault(f"sc_vol_{k}", int(round(min(vol0, 2.0) * 100)))
    c = st.columns(2)
    p_succ = c[0].slider(t("sc_p"), 0, 100, key=f"sc_p_{k}", format="%d%%")
    vol = c[1].slider(t("sc_vol"), 5, 200, key=f"sc_vol_{k}", format="%d%%", help=t("sc_vol_help"))
    c = st.columns(2)
    up = c[0].slider(t("sc_up"), 0, 300, key=f"sc_up_{k}", format="+%d%%")
    down = c[1].slider(t("sc_down"), -90, 0, key=f"sc_down_{k}", format="%d%%")

    touch = o.condition == "touch"
    m1 = next((m for m in o.methods if m.id == "M1" and m.status == "ok"), None)
    market_p = (m1.touch_probability if touch else m1.probability) if m1 else None
    r = float(o.risk_free_rate) if o.risk_free_rate is not None else 0.0
    res = scenario(spot=o.spot, target=float(o.target_price), vol=vol / 100, rate=r, years=_years_left(result),
                   event_years=(ev_date - today).days / 365.25, up=up / 100, down=down / 100, p_success=p_succ / 100, touch=touch, market_p=market_p)
    html_block('<div class="tc-kpis">' + kpi(t("sc_result"), pct_p(res.probability), main=True) + kpi(t("sc_if_up"), pct_p(res.p_if_success))
               + kpi(t("sc_if_down"), pct_p(res.p_if_failure)) + (kpi(t("sc_market_p"), pct_p(market_p)) if market_p is not None else "") + "</div>")
    th = chart_colors()
    lo, hi = ck.sqrt_x(res.p_if_failure), ck.sqrt_x(res.p_if_success)
    marks = [(res.probability, th["second"], f'{t("sc_result")} {pct_p(res.probability)}', ""), (0.5, th["muted"], "50%", "below")]
    if market_p is not None:
        near_half = abs(ck.sqrt_x(market_p) - ck.sqrt_x(0.5)) < 12
        near_result = abs(ck.sqrt_x(market_p) - ck.sqrt_x(res.probability)) < 12
        marks.append((market_p, th["accent"], f"M1 {pct_p(market_p)}", "below2" if near_half and near_result else "" if near_half else "below"))
    def edge(p: float) -> str:
        x = ck.sqrt_x(p)
        return " tc-edge-l" if x < 10 else " tc-edge-r" if x > 90 else ""
    mk = "".join(f'<div class="mk {cls}{edge(p)}" style="left:{ck.sqrt_x(p):.2f}%;background:{col}"><b>{esc(lbl)}</b></div>' for p, col, lbl, cls in marks)
    html_block(f'<div class="tc-gauge"><div class="rail"></div><div class="fill" style="left:{lo:.2f}%;width:{max(hi - lo, .5):.2f}%"></div>{mk}</div>')
    if res.break_even == 0:
        st.markdown(t("sc_break_zero"))
    elif res.break_even is not None:
        st.markdown(t("sc_break", p=prob(res.break_even, 0)))
    else:
        st.markdown(t("sc_break_none", p=pct_p(res.p_if_success)))
    if res.market_implied is not None:
        p_txt = prob(res.market_implied, 0)
        st.markdown(t("sc_implied", p=f" **{p_txt}**" if p_txt.startswith(("<", ">")) else (f"约 **{p_txt}**" if zh() else f"about **{p_txt}**"), u=f"{p_succ}%"))
    info(t("sc_intro"), t("sc_note"))


# ------------------------------------------------------------------ report channel 3: levels and methods


def tab_levels(result: CaseResult) -> None:
    o = result.oracle
    th = chart_colors()
    i = 0 if zh() else 1
    touch = o.condition == "touch"
    if o.spot:
        years = _years_left(result)
        r = float(o.risk_free_rate) if o.risk_free_rate is not None else 0.0
        target = float(o.target_price)
        top = max(target * 1.3, o.spot * 2.2)
        rows = []
        for j in range(61):
            level = o.spot * 0.5 + (top - o.spot * 0.5) * j / 60
            iv = None
            if result.options is not None:
                iv, _ = iv_at(result.options.calls, level)
            vol = iv or o.base_volatility
            if not vol:
                continue
            rows.append({"level": level, "kind": t("lv_end"), "p": p_end_above(o.spot, level, vol, years, r)})
            rows.append({"level": level, "kind": t("lv_touch"), "p": p_touch(o.spot, level, vol, years, r)})
        if rows:
            html_block(f'<div class="tc-h">{esc(t("lv_title"))}</div>')
            df = pd.DataFrame(rows)
            hover = alt.selection_point(fields=["level"], nearest=True, on="pointerover", empty=False)
            base = alt.Chart(df).encode(
                x=alt.X("level:Q", title=t("lv_level"), scale=alt.Scale(domain=[o.spot * 0.5, top], nice=False), axis=alt.Axis(grid=False, labelColor=th["muted"], titleColor=th["muted"])),
                y=alt.Y("p:Q", title=t("lv_prob"), scale=alt.Scale(domain=[0, 1]),
                        axis=alt.Axis(format="%", gridColor=th["grid"], labelColor=th["muted"], titleColor=th["muted"], domain=False)),
                color=alt.Color("kind:N", scale=alt.Scale(domain=[t("lv_end"), t("lv_touch")], range=[th["accent"], th["second"]]),
                                legend=alt.Legend(orient="top", title=None, labelColor=th["text"])),
            )
            lines = base.mark_line(strokeWidth=2.2)
            points = base.mark_point(size=70, filled=True, stroke=th["surface"], strokeWidth=2).encode(
                opacity=alt.condition(hover, alt.value(1), alt.value(0)),
                tooltip=[alt.Tooltip("level:Q", title=t("lv_level"), format=",.2f"), alt.Tooltip("kind:N", title=" "),
                         alt.Tooltip("p:Q", title=t("lv_prob"), format=".1%")]).add_params(hover)
            rules = alt.Chart(pd.DataFrame({"v": [target, o.spot], "lbl": [f"{t('target')} {target:g}", f"{t('now_price')} {o.spot:,.2f}"]}))
            rule = rules.mark_rule(strokeDash=[4, 3], color=th["muted"], strokeWidth=1).encode(x="v:Q")
            text = rules.mark_text(align="left", dx=4, y=10, color=th["muted"], fontSize=11).encode(x="v:Q", text="lbl:N")
            st.altair_chart(finish((lines + points + rule + text).properties(height=300)), width="stretch")
            st.caption(t("lv_note"))

    html_block(f'<div class="tc-h">{esc(t("m_title"))}</div>')
    rows = []
    for m in o.methods:
        p = m.touch_probability if touch else m.probability
        used = m.status == "ok" and p is not None and o.low is not None and ck.counted(result, m)
        rows.append((f"{m.id} {tr(m.name)}", pct_p(m.probability) if m.status == "ok" else "—", pct_p(m.touch_probability) if m.status == "ok" else "—",
                     tr(m.measures), t("m_yes") if used else (t("m_no") if m.status == "ok" else "—")))
    html_block(table(S["m_cols"][i], rows, nums=(1, 2), on=2 if touch else 1))
    st.caption(tr(o.agreement) + ((" " if not zh() else "") + tr(o.event_note) if o.event_note else ""))
    st.markdown(f"**{t('method_detail')}**")
    for m in o.methods:
        p = m.touch_probability if touch else m.probability
        with st.expander(f"{m.id} · {tr(m.name)} · {pct_p(p) if m.status == 'ok' else '—'}"):
            st.markdown(tr(m.detail))
            for lim in m.limitations:
                st.markdown(f"- {tr(lim)}")
            if m.inputs:
                st.caption(t("inputs_of") + " · ".join(f"{INPUT_NAMES.get(k, (k, k))[0 if zh() else 1]} {v}" for k, v in m.inputs.items()))
    with st.expander(t("why_trust")):
        st.markdown(t("why_trust_body"))


# ------------------------------------------------------------------ report channel 4: fundamentals


def render_key_numbers(result: CaseResult) -> None:
    calc = {c.name: c for c in result.calculations}
    claim = result.confirmed_claim.values
    metric = "required_annual_revenue" if claim.valuation_method.value == "price_to_sales" else "required_annual_net_income"
    growth = next((i for i in result.evidence_items if i.id == "E1"), None)
    req = Decimal(growth.measured["required_cagr_from_reported"]) if growth and "required_cagr_from_reported" in growth.measured else None
    hist = Decimal(growth.measured["reported_cagr"]) if growth and "reported_cagr" in growth.measured else None
    i = 0 if zh() else 1
    names = ("required_return", "annualized_price_return", "target_market_cap", metric) if claim.horizon_years >= 1 else ("required_return", "target_market_cap", metric)
    cards = [kpi(CALC[name][i], fmt_calc(calc[name])) for name in names if name in calc]
    if req is not None:
        cards.append(kpi("所需指标年增速（相对已披露）" if zh() else "Required metric growth (from reported)", fmt_pct(req)))
        if hist is not None:
            cards.append(kpi("近年已披露增速" if zh() else "Reported growth", fmt_pct(hist)))
            cards.append(kpi("差距（百分点）" if zh() else "Gap (pp)", f"{(req - hist) * 100:+.2f}"))
    html_block('<div class="tc-kpis">' + "".join(cards) + "</div>")


INPUT_NAMES = {
    "spot": ("现价", "spot"), "target": ("目标价", "target"), "years": ("年数", "years"), "implied_volatility": ("隐含波动率", "implied volatility"),
    "historical_volatility": ("历史波动率", "historical volatility"), "rate": ("无风险利率", "risk-free rate"), "windows": ("时间段", "windows"),
    "hits": ("到期达到", "ended above"), "touch_hits": ("期间达到", "reached"), "companies": ("公司数", "companies"), "achieved": ("达到的公司", "reached"),
    "required_cagr": ("所需年增速", "required growth"), "required_cagr_from_reported": ("所需年增速（相对已披露）", "required growth (from reported)"),
    "reported_cagr": ("已披露年增速", "reported growth"), "latest_reported_revenue": ("最近年度营收", "latest revenue"),
    "latest_reported_net_income": ("最近年度净利润", "latest net income"), "latest_period_end": ("最近财年末", "latest fiscal year end"),
    "years_from_period_end_to_target": ("财年末到目标日的年数", "years from fiscal year end"), "current_multiple": ("当前倍数", "current multiple"),
    "assumed_multiple": ("假设倍数", "assumed multiple"), "assumed_over_current": ("假设 ÷ 当前", "assumed / current"),
    "current_market_cap": ("当前市值", "current market cap"), "reported_shares": ("已披露股数", "reported shares"), "reported_as_of": ("股数截至", "shares as of"),
    "target_assumed_shares": ("目标期股数", "shares at the target date"), "implied_annual_change": ("假设的年变化", "assumed yearly change"),
    "years_to_target": ("到目标日的年数", "years to target"), "reported_annual_change": ("已披露年变化", "reported yearly change"),
    "reported_window": ("已披露区间", "reported window"), "last_close": ("最近收盘", "last close"), "required_annual_revenue": ("所需年营收", "required revenue"),
    "required_annual_net_income": ("所需年净利润", "required net income"), "latest_net_income": ("最近年度净利润", "latest net income"),
    "past_annualized_price_change": ("过去的年化涨幅", "past yearly price change"),
    "latest_reported_annual_revenue": ("最近年度营收", "latest revenue"), "latest_reported_annual_net_income": ("最近年度净利润", "latest net income"),
    "gap": ("增速差距", "growth gap"), "age_days": ("距今天数", "days old"), "window": ("区间", "window"), "shares": ("股数", "shares"),
    "latest_periodic_filing": ("最近定期报告", "latest periodic filing"),
}
MODE_WORDS = {"live": ("实时", "live"), "replay": ("回放", "replay"), "synthetic": ("合成", "synthetic"), "record": ("录制", "record"),
              "unavailable": ("未取得", "unavailable"), "user_input": ("用户输入", "user input")}
def mode_word(v: str) -> str:
    """'live' -> '实时', 'live,replay' -> '实时、回放', 'deterministic rules-v1 (provisional)' -> '确定性规则 v1（临时）'."""
    if v.startswith("deterministic "):
        return "确定性规则 v1（临时）" if zh() and "rules-v1" in v else v
    return ("、" if zh() else ", ").join(MODE_WORDS.get(x, (x, x))[0 if zh() else 1] for x in v.split(","))


_RATE_WORDS = ("cagr", "rate", "change", "return", "over_current")


def measured_text(key: str, raw) -> str:
    """A measured value for reading: rates as percentages, amounts in 亿 / B, other numbers shortened."""
    try:
        value = Decimal(str(raw))
    except Exception:
        m = re.fullmatch(r"(\S+) to (\S+)", str(raw).strip())  # a period: '2022-12-31 to 2025-12-31'
        return f"{m[1]} 至 {m[2]}" if m and zh() else str(raw)
    if key == "gap":  # a difference of two yearly rates
        return f"{value * 100:+.2f} 个百分点" if zh() else f"{value * 100:+.2f} pp"
    if any(w in key for w in _RATE_WORDS) and abs(value) < 100:
        return fmt_pct(value) if "over_current" not in key else f"{value:.2f}"
    if abs(value) >= 1000:
        return ck.amount(value, zh())
    return f"{value:,.0f}" if value == value.to_integral_value() else f"{value:,.2f}"


_SOURCE_ZH = [
    (r"yahoo_finance_chart close (\S+) \((\w+)\)", lambda m: f"Yahoo 日线收盘价 {m[1]}（{MODE_WORDS.get(m[2], (m[2], m[2]))[0]}）"),
    (r"SEC XBRL (\S+) as of (\S+), (\S+) filed (\S+) \((\w+)\)", lambda m: f"SEC XBRL {m[1]}，截至 {m[2]}，{m[4]} 提交的 {m[3]}（{MODE_WORDS.get(m[5], (m[5], m[5]))[0]}）"),
    (r"SEC XBRL (\S+) FY ending (\S+), (\S+) filed (\S+) \((\w+)\)", lambda m: f"SEC XBRL {m[1]}，截至 {m[2]} 的财年，{m[4]} 提交的 {m[3]}（{MODE_WORDS.get(m[5], (m[5], m[5]))[0]}）"),
    (r"SEC XBRL unit", lambda m: "SEC XBRL 的单位"),
    (r"today's (\S+) \(close (\S+) x shares / FY ending (\S+)\)", lambda m: f"今天的 {m[1]}（{m[2]} 收盘价 × 股数 ÷ 截至 {m[3]} 的财年）"),
    (r"Yahoo Finance similar stocks for (\S+)", lambda m: f"Yahoo Finance 的相似股票（{m[1]}）"),
    (r"two calendar years of filings", lambda m: "两个日历年的申报"),
    (r"no change from reported shares as of (\S+)", lambda m: f"与 {m[1]} 披露的股数相同"),
    (r"reported share trend (\S+) to (\S+) \(after any split\)", lambda m: f"已披露股数 {m[1]} 至 {m[2]} 的趋势（拆股之后）"),
    (r"no change \(not enough share history after the last split\)", lambda m: "不变（最近一次拆股后股数历史不够）"),
    (r"(.+) x (\S+) of reference (\S+)", lambda m: f"{m[1]}：参考价 {m[3]} 的 {m[2]} 倍"),
    (r"FY ending (\S+)", lambda m: f"截至 {m[1]} 的财年"),
    (r"synthetic example value", lambda m: "合成示例值"),
    (r"FY(\d{4}) \(synthetic\)", lambda m: f"FY{m[1]}（合成）"),
    # evidence sources on ⑤
    (r"([a-z ]+): (\S+), FY ending (\S+), (\S+) filed (\S+)", lambda m: f"{_WHAT_ZH.get(m[1], m[1])}：{m[2]}，截至 {m[3]} 的财年，{m[5]} 提交的 {m[4]}"),
    (r"([a-z ]+): (\S+), as of (\S+), (\S+) filed (\S+)", lambda m: f"{_WHAT_ZH.get(m[1], m[1])}：{m[2]}，截至 {m[3]}，{m[5]} 提交的 {m[4]}"),
    (r"close ([\d,.]+) on (\S+) \((\S+)\)", lambda m: f"{m[2]} 收盘价 {m[1]}（{_PROVIDER_ZH.get(m[3], m[3])}）"),
    (r"daily closes \((\S+)\)", lambda m: f"日线收盘价（{_PROVIDER_ZH.get(m[1], m[1])}）"),
    (r"(\S+) filed (\S+)", lambda m: f"{m[2]} 提交的 {m[1]}"),
]
_WHAT_ZH = {"latest annual revenue": "最近年度营收", "earlier annual revenue": "较早年度营收", "latest annual net income": "最近年度净利润",
            "earlier annual net income": "较早年度净利润", "shares outstanding": "股份数", "earlier shares outstanding": "较早的股份数"}
_PROVIDER_ZH = {"yahoo_finance_chart": "Yahoo 日线"}


def source_text(text: str) -> str:
    """Where a value came from, in the page's language (labels are stored in English, or in Chinese when a Chinese page filled them)."""
    for pattern, fn in (_SOURCE_ZH if zh() else _SOURCE_EN):
        m = re.fullmatch(pattern, text.strip())
        if m:
            return fn(m)
    return text


_MODE_EN = {zh_word: en for zh_word, en in MODE_WORDS.values()}
_SOURCE_EN = [
    (r"截至 (\S+) 的财年", lambda m: f"FY ending {m[1]}"),
    (r"Yahoo 日线收盘价 (\S+)（(\S+)）", lambda m: f"Yahoo daily close {m[1]} ({_MODE_EN.get(m[2], m[2])})"),
    (r"合成示例值", lambda m: "synthetic example value"),
    (r"FY(\d{4})（合成）", lambda m: f"FY{m[1]} (synthetic)"),
]


_PROVENANCE = (("public_data:", ("公开数据：", "public data: ")), (CLAIM_TEXT_PREFIX, ("观点原文：", "claim text: ")),
               (DEFAULT_PREFIX, ("默认假设：", "default assumption: ")), ("derived:", ("推算：", "derived: ")))


RAW_COLS = {"metric": ("指标", "metric"), "period_end": ("期末", "period end"), "value": ("数值", "value"), "concept": ("XBRL 概念", "concept"),
            "form": ("表格", "form"), "filed": ("申报日", "filed"), "accession": ("申报编号", "accession"), "day": ("日期", "day"),
            "stock": ("本股（简单收益）", "stock (simple)"), "market_log": ("大盘（对数）", "market (log)"), "peers_log": ("同类（对数）", "peers (log)"),
            "own_log": ("个股（对数）", "own (log)"), "flagged": ("标记 ◆", "flagged ◆"), "filings": ("SEC 申报", "SEC filings"),
            "period": ("报告期", "period"), "document": ("文件", "document"), "index": ("索引", "index"), "data_mode": ("数据模式", "data mode")}


def raw_cols(rows: list[dict]) -> list[dict]:
    """The raw tables on ⑦ with column names in the page's language (and data modes as words)."""
    i = 0 if zh() else 1
    return [{RAW_COLS.get(k, (k, k))[i]: (mode_word(v) if k == "data_mode" else v) for k, v in row.items()} for row in rows]


_TERMS = {"base_annual_revenue": ("基期年营收", "base annual revenue"), "base_annual_net_income": ("基期年净利润", "base annual net income"),
          "assumed_price_to_sales": ("假设市销率", "assumed P/S"), "assumed_price_to_earnings": ("假设市盈率", "assumed P/E"),
          "years_from_base_period_end": ("基期财年末到目标日的年数", "years from the base year end"), "base_period_end": ("基期财年末", "base year end"),
          "share_change_rate": ("股份数年变化率", "yearly share change"), "valuation_method": ("估值方法", "valuation method")}
_USER_CODES = {"user_input": ("你填写的", "entered by you"), "user_input:assumption": ("你填写的假设", "your assumption"),
               "user_input:claim": ("你写的观点", "your claim"), "user_input:manual_reference_value": ("你填写的参考值", "reference value entered by you")}


def term_label(name: str) -> str:
    """A field or calculation name as the page calls it: 'target_price' -> '目标价'."""
    i = 0 if zh() else 1
    for table in (_TERMS, CALC, INPUT_NAMES):
        if name in table:
            return table[name][i]
    return label_of(name)


def formula_text(formula: str) -> str:
    text = re.sub(r"[a-z]+(?:_[a-z]+)+", lambda m: term_label(m.group(0)), formula)
    return text.replace(", rounded to whole shares", "，取整到股" if zh() else ", rounded to whole shares")


_NOTES_ZH = [
    (r"reference price is a manual value entered by the user", lambda m: "参考价是手动填写的值"),
    (r"(\w+) is a user assumption \((\w+)\)", lambda m: f"{term_label(m[1])}是用户假设（{S.get('sm_' + m[2], (m[2], m[2]))[0]}）"),
    (r"(\w+) is a user assumption", lambda m: f"{term_label(m[1])}是用户假设"),
    (r"target_assumed_shares is the user's assumed share count at the target date, separate from the current count",
     lambda m: "目标期股份数是用户对目标日股数的假设，和当前股数分开"),
    (r"(\w+) is a manual reference value entered by the user", lambda m: f"{term_label(m[1])}是手动填写的参考值"),
    (r"(\w+) at the target date is a user assumption", lambda m: f"目标日的{term_label(m[1])}是用户假设"),
    (r"base period: (.+)", lambda m: f"基期：{source_text(m[1])}"),
    (r"(.*?)base period: (.+)", lambda m: f"{m[1]}基期：{source_text(m[2])}"),
    (r"the base is the reported fiscal year ending (\S+), so the growth runs (\S+) years from then to the target date",
     lambda m: f"基期是截至 {m[1]} 的已披露财年，所以增速从那时算到目标日，共 {m[2]} 年"),
    (r"base metric currency not provided", lambda m: "基期指标币种未填写"),
    (r"base metric currency (\S+) differs from (\S+)", lambda m: f"基期指标币种 {m[1]} 与 {m[2]} 不同"),
    (r"(\w+) not provided", lambda m: f"{term_label(m[1])}未填写"),
    (r"(\w+) is (\S+); a compound growth rate from a zero or negative base is undefined",
     lambda m: f"{term_label(m[1])}为 {m[2]}；从零或负数起算的复合增速没有意义"),
]


def note_text(text: str) -> str:
    """An assumption or reason of a calculation in the page's language (stored in English)."""
    if zh():
        for pattern, fn in _NOTES_ZH:
            m = re.fullmatch(pattern, text.strip())
            if m:
                return fn(m)
        return text
    m = re.fullmatch(r"base period: (.+)", text.strip())  # the period itself may have been filled on a Chinese page
    return f"base period: {source_text(m[1])}" if m else text


def provenance_text(raw: str) -> str:
    """'public_data:yahoo_finance_chart close 2026-10-28 (live)' -> '公开数据：Yahoo 日线收盘价 2026-10-28（实时）'."""
    if raw in _USER_CODES:
        return _USER_CODES[raw][0 if zh() else 1]
    for prefix, words in _PROVENANCE:
        if raw.startswith(prefix):
            rest = raw.removeprefix(prefix)
            if prefix == "derived:":  # field names in the formula read as their labels
                rest = re.sub(r"[a-z]+(?:_[a-z]+)+", lambda m: label_of(m.group(0)), rest)
            return words[0 if zh() else 1] + source_text(rest)
    return source_text(raw)


def threshold_text(raw: str) -> str:
    """'225634975' -> '2.26 亿' / '225.63M'; anything with words stays as written."""
    try:
        value = Decimal(raw.replace(",", ""))
    except Exception:
        return raw
    return ck.amount(value, zh()) if abs(value) >= 1000 else format(value.normalize(), "f")


def render_rationale(result: CaseResult) -> None:
    v = result.verdict
    html_block(f'<div class="tc-h">{esc(t("rationale"))}</div>' + bullets(v.rationale_zh if zh() and v.rationale_zh else v.rationale))


def render_rechecks(result: CaseResult) -> None:
    v = result.verdict
    html_block(f'<div class="tc-h">{esc(t("rechecks"))}</div>')
    cols = st.columns(2)
    for idx, r in enumerate(result.recheck_conditions):
        with cols[idx % 2].container(border=True):
            st.markdown(f"**{r.id}** · {pick(r.trigger, r.trigger_zh)}")
            st.caption(t("watch") + pick(r.watch, r.watch_zh))
            extra = []
            if r.threshold:
                extra.append(t("threshold") + threshold_text(r.threshold))
            if r.linked_to:
                extra.append(t("linked") + ("、" if zh() else ", ").join(x if x[:1] == "E" and x[1:].isdigit() else label_of(x) for x in r.linked_to))
            if extra:
                st.caption(" · ".join(extra))
    if v is not None:
        with st.expander(t("limits")):
            for line in (v.limitations_zh if zh() and v.limitations_zh else v.limitations):
                st.markdown(f"- {line}")
    with st.expander(t("verdict_kinds")):
        st.markdown(t("verdict_kinds_body"))


def render_evidence(result: CaseResult) -> None:
    i = 1 if zh() else 2
    html_block(f'<div class="tc-h">{esc(t("evidence"))}</div>')
    order = {"contrary": 0, "supporting": 1, "missing": 2, "neutral": 3}
    for item in sorted(result.evidence_items, key=lambda x: (order[x.stance], x.id)):
        icon, _, _, tone = STANCE[item.stance]
        with st.container(border=True):
            html_block(f'<b class="tc-{tone}">{icon} {esc(STANCE[item.stance][i])}</b> · <b>{esc(item.id)} {esc(pick(item.title, item.title_zh))}</b>')
            st.write(pick(item.detail, item.detail_zh))
            if item.rule:
                st.caption(t("rule") + pick(item.rule, item.rule_zh or ""))
            if item.sources:
                with st.expander(t("sources")):
                    for s in item.sources:
                        mode = MODE_WORDS.get(s.data_mode.value, (s.data_mode.value,) * 2)[0 if zh() else 1] if s.data_mode else ""
                        text = source_text(s.label) + (f" · {mode}" if mode else "")
                        st.markdown(f"- [{text}]({s.url})" if s.url else f"- {text}")
                    if item.measured:
                        st.caption(" · ".join(f"{INPUT_NAMES.get(k, (k, k))[0 if zh() else 1]} {measured_text(k, v)}" for k, v in item.measured.items()))


def render_sensitivity(result: CaseResult) -> None:
    html_block(f'<div class="tc-h">{esc(t("sens"))}</div>')
    sens = result.sensitivity
    if sens is None:
        st.caption(t("sens_none"))
        return
    hist = Decimal(sens.reported_cagr) if sens.reported_cagr else None
    th = chart_colors()

    def cell(v: Optional[str]) -> str:
        if v is None:
            return "—"
        d = Decimal(v)
        mark = "" if hist is None else (" ✔" if d <= hist else " ◐" if d - hist <= Decimal("0.05") else " ✖")
        return f"{pct(d)}{mark}"

    unit = "年" if zh() else "y"
    cols = [f"{h} {unit}" for h in sens.horizons]
    rows = [f"{('倍数' if zh() else 'multiple')} {m}" for m in sens.multiples]
    df = pd.DataFrame([[cell(v) for v in row] for row in sens.required_cagr], index=rows, columns=cols)
    a_row = sens.multiples.index(sens.assumed_multiple) if sens.assumed_multiple in sens.multiples else None
    a_col = sens.horizons.index(sens.assumed_horizon) if sens.assumed_horizon in sens.horizons else None
    # no red: within reach is green, a stretch is pale amber, far out of reach is strong amber
    tone = {"✔": "rgba(116,255,154,0.16)", "◐": "rgba(255,178,62,0.14)", "✖": "rgba(255,178,62,0.32)"}

    def style(frame: pd.DataFrame) -> pd.DataFrame:
        out = pd.DataFrame("", index=frame.index, columns=frame.columns)
        for rr in range(frame.shape[0]):
            for cc in range(frame.shape[1]):
                css = next((f"background-color: {col}" for sym, col in tone.items() if frame.iat[rr, cc].endswith(sym)), "")
                if rr == a_row and cc == a_col:
                    css += f"; font-weight: 700; border: 2px solid {th['accent']}"
                elif rr == a_row or cc == a_col:
                    css += "; font-weight: 600"
                out.iat[rr, cc] = css
        return out

    st.dataframe(df.style.apply(style, axis=None))
    base_label = re.sub(r"reported FY ending (\S+)", r"已披露的截至 \1 的财年", sens.base_label) if zh() else sens.base_label
    base_label = re.sub(r"your base value \((.*)\)", r"你填写的基期值（\1）", base_label) if zh() else base_label
    st.caption(t("sens_note", b=f"{fmt_amount(sens.base_value, 'USD')}（{base_label}）" if zh() else f"{fmt_amount(sens.base_value)} ({base_label})",
                 h=fmt_pct(hist) if hist is not None else "—"))
    if sens.base_offset_years and Decimal(sens.base_offset_years) > 0:
        off = Decimal(sens.base_offset_years)
        st.caption(t("sens_offset", ref=result.confirmed_claim.values.reference_price_date, y=format(off.normalize(), "f"), h=sens.assumed_horizon,
                     t=format((Decimal(sens.assumed_horizon) + off).normalize(), "f")))


def render_calculations(result: CaseResult) -> None:
    html_block(f'<div class="tc-h">{esc(t("calcs"))}</div>')
    st.caption(t("calc_note"))
    i = 0 if zh() else 1
    rows = [
        {
            ("项目" if zh() else "Item"): CALC.get(c.name, (c.name, c.name))[i],
            ("数值" if zh() else "Value"): fmt_calc(c),
            ("原始值" if zh() else "Exact value"): "" if c.value is None else format(c.value, "f"),
            ("公式" if zh() else "Formula"): formula_text(c.formula),
            ("输入" if zh() else "Inputs"): ("；" if zh() else "; ").join(f"{term_label(k)} = {v}" for k, v in c.inputs.items()),
            ("假设/说明" if zh() else "Assumptions / notes"): ("；" if zh() else "; ").join(note_text(x) for x in c.assumptions + ([c.reason] if c.reason else [])),
        }
        for c in result.calculations
        if not (c.name == "annualized_price_return" and result.confirmed_claim.values.horizon_years < 1)  # no yearly rate for a claim under a year
    ]
    st.dataframe(rows, hide_index=True)
    with st.expander(t("provenance")):
        st.dataframe([{("字段" if zh() else "Field"): term_label(k), ("来源" if zh() else "Source"): provenance_text(v)}
                      for k, v in result.confirmed_claim.value_provenance.items()], hide_index=True)


# ------------------------------------------------------------------ report channel 5: raw data


def _rule(value: float, text: str, color: str) -> alt.Chart:
    df = pd.DataFrame({"v": [value], "t": [text]})
    rule = alt.Chart(df).mark_rule(strokeWidth=1, strokeDash=[4, 3], color=color).encode(y="v:Q")
    label = alt.Chart(df).mark_text(align="left", dx=4, dy=-6, color=color, fontSize=11).encode(y="v:Q", text="t:N", x=alt.value(0))
    return rule + label


def tab_raw(result: CaseResult, key_suffix: str) -> None:
    th = chart_colors()
    facts, market = result.reported_facts, result.market
    claim = result.confirmed_claim.values
    axis = dict(labelColor=th["muted"], titleColor=th["muted"], gridColor=th["grid"], domain=False)
    if facts is not None:
        html_block(f'<div class="tc-h">{esc(t("facts_title"))} · {esc(facts.company_name or facts.ticker)}</div>')
        is_ps = claim.valuation_method.value == "price_to_sales"
        series = (facts.revenue if is_ps else facts.net_income)[-6:]
        required = next((c.value for c in result.calculations if c.name in ("required_annual_revenue", "required_annual_net_income")), None)
        if series:
            label = ("年营收" if is_ps else "年净利润") if zh() else ("Annual revenue" if is_ps else "Annual net income")
            unit_div = 1e8 if zh() else 1.0
            df = pd.DataFrame({"FY": [f"FY{p.period_end.year}" for p in series], "v": [float(p.value) / unit_div for p in series],
                               "end": [p.period_end.isoformat() for p in series], "filed": [f"{p.form} {p.filed}" for p in series]})
            chart = alt.Chart(df).mark_bar(size=26, color=th["accent"]).encode(
                x=alt.X("FY:N", title=None, sort=None, axis=alt.Axis(labelAngle=0, labelColor=th["muted"], domain=False, ticks=False)),
                y=alt.Y("v:Q", title=f"{label}（亿美元）" if zh() else f"{label} (USD)", axis=alt.Axis(format=",.0f" if zh() else "~s", **axis)),
                tooltip=[alt.Tooltip("FY:N"), alt.Tooltip("v:Q", format=",.0f"), alt.Tooltip("end:N"), alt.Tooltip("filed:N")],
            )
            peak = max(float(p.value) / unit_div for p in series)
            if required is not None and float(required) / unit_div <= 5 * peak:
                chart = chart + _rule(float(required) / unit_div, ("观点所需 " if zh() else "Claim needs ") + fmt_amount(required, "USD"), th["second"])
            st.altair_chart(finish(chart.properties(height=240)), width="stretch")
            if required is not None and float(required) / unit_div > 5 * peak:
                st.caption(f"观点所需 {fmt_amount(required, "USD")}，超过图中最大值 5 倍，未画参考线。" if zh()
                           else f"The claim needs {fmt_amount(required, "USD")}, more than 5x the chart's maximum, so no line is drawn.")
        rows = []
        for kzh, ken, pts, unit in (("营收", "Revenue", facts.revenue, "USD"), ("净利润", "Net income", facts.net_income, "USD"),
                                    ("股份数", "Shares", facts.shares_outstanding, "shares")):
            for p in pts[-5:]:  # in 亿 like the chart above, not "26.91B"
                rows.append({"metric": kzh if zh() else ken, "period_end": p.period_end.isoformat(), "value": fmt_amount(p.value, unit),
                             "concept": p.concept, "form": p.form, "filed": p.filed.isoformat(), "accession": p.accession})
        with st.expander(t("data_table")):
            st.dataframe(raw_cols(rows), hide_index=True)
            st.caption(facts.source_url)
    if market is not None:
        html_block(f'<div class="tc-h">{esc(t("price_title"))} · {esc(market.symbol)}</div>')
        vol = fmt_pct(market.annualized_volatility) if market.annualized_volatility is not None else "—"
        close = f"{float(market.last_close):,.2f}"
        st.caption(f"最新收盘 {close}（{market.last_date}），历史年化波动率 {vol}；K 线见 ① 答案。" if zh()
                   else f"Latest close {close} ({market.last_date}); historical volatility {vol}. The K-line is on ① Answer.")
    if result.structure is not None:
        stc = result.structure
        html_block(f'<div class="tc-h">{esc(t("mkt_title"))} · {stc.window_start} → {stc.window_end}</div>')
        st.caption(t("mkt_raw", b=f"{stc.beta_market:.3f}", bp="—" if stc.beta_peers is None else f"{stc.beta_peers:.3f}",
                     c="—" if stc.peers_market_beta is None else f"{stc.peers_market_beta:.3f}", r2=f"{stc.r_squared:.3f}",
                     sd=f"{stc.residual_sd * 100:.2f}%", e0=stc.estimation_start, e1=stc.estimation_end))
        with st.expander(t("data_table")):
            st.dataframe(raw_cols([{"day": d.day.isoformat(), "stock": round(d.stock, 5), "market_log": round(d.market, 5), "peers_log": round(d.peers, 5),
                                    "own_log": round(d.own, 5), "flagged": d.flagged, "filings": "; ".join(d.filings)} for d in stc.days]), hide_index=True)
        with st.expander(t("mkt_sources")):
            for u in stc.source_urls:
                st.caption(u)
    if result.coverage is not None:
        html_block(f'<div class="tc-h">{esc(t("filings_title"))}</div>')
        (st.warning if result.coverage.coverage_gap else st.caption)(pick(result.coverage.message, result.coverage.message_zh))
    if result.evidence_records:
        rows = [{"form": r.form_type, "filed": r.filing_date.isoformat(), "period": r.report_date.isoformat() if r.report_date else "",
                 "document": r.document_url or "", "index": r.filing_index_url, "data_mode": r.data_mode.value}
                for r in result.evidence_records]
        with st.expander(t("data_table")):
            st.dataframe(raw_cols(rows), hide_index=True, column_config={RAW_COLS[k][0 if zh() else 1]: st.column_config.LinkColumn() for k in ("document", "index")})
            st.caption(t("filings_note"))
    if facts is None and market is None and not result.evidence_records:
        st.info(t("no_public"))
    with st.expander(t("prob_model")):
        render_model_probability(result)
    html_block(f'<div class="tc-h">{esc(t("run_log"))}</div>')
    status = STATUS[result.status.value][0 if zh() else 1]
    st.caption(f"{'案例编号' if zh() else 'case'} {result.case_id} · {result.created_at:%Y-%m-%d %H:%M:%S} UTC · {status}")
    st.caption(t("data_modes") + " · ".join(f"{STEP_LABELS.get(k, (k, k))[0 if zh() else 1]} {mode_word(v)}" for k, v in result.data_modes.items()))
    notes = notes_of(result)
    if notes:
        st.markdown(f"**{t('notes', n=len(notes))}**")
        for w in notes:
            st.warning(w)
    if result.provider_errors:
        st.markdown(f"**{t('data_errors')}**")
        for e in result.provider_errors:
            st.error(f"[{e.provider_id}] {e.code}" + (f" (HTTP {e.http_status})" if e.http_status else "") + f": {e.message}")
    if result.missing_fields:
        st.markdown(f"**{t('missing_items')}**")
        for m in result.missing_fields:
            st.write("- " + missing_text(m))
    st.caption(t("disclaimer"))
    st.download_button(t("download"), result.model_dump_json(indent=2), file_name=f"tickercase_{result.case_id}.json",
                       mime="application/json", key=f"dl_{key_suffix}")


def render_model_probability(result: CaseResult) -> None:
    p = result.probability
    st.caption(t("prob_extra"))
    if p is None:
        st.caption(t("prob_off"))
        return
    if p.status != "ok":
        st.warning(t("prob_na") + pick(p.reason or "", p.reason_zh or ""))
        return
    html_block('<div class="tc-kpis">'
               + kpi((f"到期价 ≥ {p.target_price} 的概率" if zh() else f"P(price ≥ {p.target_price})"), f"{p.target_probability * 100:.1f}%")
               + kpi("中位数价格" if zh() else "Median price", f"{p.median_price:,.2f}")
               + kpi("10% 分位价格" if zh() else "10th percentile", f"{p.p10_price:,.2f}")
               + kpi("90% 分位价格" if zh() else "90th percentile", f"{p.p90_price:,.2f}") + "</div>")
    st.markdown(f"**{t('assumptions')}**")
    for a in (p.assumptions_zh if zh() and p.assumptions_zh else p.assumptions):
        st.markdown(f"- {a}")
    st.markdown(f"**{t('limitations')}**")
    for a in (p.limitations_zh if zh() and p.limitations_zh else p.limitations):
        st.markdown(f"- {a}")


# ------------------------------------------------------------------ report page units


def render_cat(result: CaseResult, key_suffix: str) -> None:
    z, k = zh(), key_suffix
    html_block(ck.unit_head(t("u_cat"), ck.chip(t("cat_chip")), "u-cat"))
    settings = get_service().settings
    model_kw = dict(model=settings.narrative_model, effort=settings.narrative_effort)
    html_block(ck.tilt_block(result, z))  # what the events do to the main number, first
    for e in result.major_events:
        if not e.strong:
            st.caption(t("cat_alert_weak", day=e.filing_date))
            continue
        role = plain.ROLE_NAMES.get(e.role or "", ("top management", "高层"))
        what = f"{role[1]} 变动" if z else f"change of {role[0]}"
        move = ""
        if e.reaction is not None:
            move = (f"，两天内股价 {pct(e.reaction.stock, 1, signed=True)}" if z else f", stock {pct(e.reaction.stock, 1, signed=True)} over two days")
        reg = ((f"上次更新于 {e.register_updated}" if z else f"was last updated on {e.register_updated}") if e.register_updated
               else ("还是空的" if z else "is empty"))
        if e.in_register:
            st.info(t("cat_alert_done", day=e.day, what=what, n=e.headlines, move=move))
        else:
            st.warning(t("cat_alert", day=e.day, what=what, n=e.headlines, move=move, reg=reg))
    # one key: read, pick, score, check, write
    prop = result.catalyst_proposal
    if prop is not None and prop.status != "ok":
        st.warning(t("cat_failed") + (prop.error or prop.status))
    elif prop is not None and prop.decided_at is not None:
        cost = estimate_cost(prop.model, prop.usage)
        st.caption(t("cat_done", t=f"{prop.decided_at:%Y-%m-%d %H:%M} UTC", n=len(prop.accepted),
                     drop=t("cat_done_drop", m=len(prop.dropped)) if prop.dropped else "")
                   + (" " + t("ai_usage", inp=prop.usage.get("input_tokens", 0), out=prop.usage.get("output_tokens", 0), cost=cost) if cost is not None else ""))
        if prop.dropped:
            with st.expander(t("cat_dropped", m=len(prop.dropped))):
                for pid, name_en, name_zh, finding in prop.dropped:
                    st.caption(f"{pid} · {name_zh if z and name_zh else name_en} · {ck.problem_text(finding, z)}")
    no_key = not settings.anthropic_api_key
    if no_key:
        st.caption(t("ai_missing"))
    if prop is not None and prop.status == "ok" and prop.decided_at is None:  # left by a version before v0.21.0
        st.caption(t("cat_take_note"))
        st.button(t("cat_take"), key=f"cat_take_{k}", type="primary", on_click=_auto_confirm, args=(k,))
    else:
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            pressed = st.button(t("cat_update"), key=f"cat_scan_{k}", type="primary", disabled=no_key, help=t("cat_scan_help", **model_kw))
            st.caption(t("cat_update_note"))
        if pressed:
            steps = S["cat_step"]
            with st.status(t("cat_running"), expanded=True) as box:
                def note(step: str) -> None:
                    name, _, term = step.partition(":")
                    label = (("检索：" if z else "searching: ") + term) if name == "search" else steps.get(name, (name, name))[0 if z else 1]
                    box.write("· " + label)
                get_service().update_catalysts(result, mode=_case_mode(result), progress=note)
            st.rerun()
    # known dates before the deadline
    html_block(ck.sub_head(t("cat_up")))
    rows = ck.upcoming_rows(result, z)
    if not rows:
        st.caption(t("cat_up_none" if result.earnings is not None else "cat_up_none_nodate"))
    for i, (row, data) in enumerate(rows):
        c = st.columns([7, 1], vertical_alignment="center")
        c[0].markdown(row, unsafe_allow_html=True)
        if result.oracle is not None:
            c[1].button(t("cat_use"), key=f"cat_use_{k}_{i}", help=t("cat_use_help"), on_click=_use_catalyst, args=(k, data["name"], data["day"], data["move"]),
                        width="stretch")
    used = st.session_state.get(f"cat_msg_{k}")
    if used:
        st.success(t("cat_used", name=used[0], day=used[1]))
    # the full register, folded
    reg = result.catalysts
    if reg is None or not reg.catalysts:
        st.caption(t("cat_reg_none"))
    else:
        with st.expander(t("cat_full", n=len(reg.catalysts))):
            html_block('<div class="tc-cats">' + "".join(ck.catalyst_card(c, z) for c in reg.catalysts) + "</div>")
            for c in reg.catalysts:
                st.button(t("cat_remove", id=c.id) + f" · {c.name_zh if z and c.name_zh else c.name_en}", key=f"cat_rm_{k}_{c.id}",
                          on_click=_remove_catalyst, args=(k, c.id))
    info(t("cat_tilt_how"), t("cat_reg_note"), t("cat_scan_help", **model_kw))
    with st.expander(t("cat_heads")):
        html_block(ck.headlines_html(result.news, z))


def render_kline(result: CaseResult) -> None:
    v = result.confirmed_claim.values
    m = result.market
    has_data = m is not None and (m.price_series or (m.kline is not None and m.kline.daily))
    html_block(ck.unit_head(t("u_kln", tk=v.ticker), ck.chip(t("kln_src_syn" if m.data_mode.value == "synthetic" else "kln_src", d=m.last_date)) if has_data else "", "u-kln"))
    if not has_data:
        st.info(t("kln_none"))
        return
    touch_text, end_text = ck.kline_notes(result, zh())
    st.iframe(kline_html(m, target=float(v.target_price), deadline=ck.deadline_of(result), zh=zh(), ticker=v.ticker, last_day=m.last_date,
                         touch_text=touch_text, end_text=end_text, anim=False, phosphor=st.session_state["tube"]), height=KLINE_HEIGHT)


def render_nar(result: CaseResult, key_suffix: str, anim: bool) -> None:
    n = result.narratives.get(lang())
    if n is None and result.narrative is not None and result.narrative.language == "both":  # written before v0.8
        n = result.narrative
    stored = n
    if n is not None:
        n = recheck(n)  # stored verdicts can predate today's rules; checking again costs no API call
    rechecked = n is not None and stored is not None and (n.verified, n.unsupported) != (stored.verified, stored.unsupported)
    settings = get_service().settings
    model_kw = dict(model=settings.narrative_model, effort=settings.narrative_effort)
    if n is None or n.status != "ok":
        html_block(ck.unit_head(t("u_nar"), "", "u-nar") + ck.para(t("ai_intro")))
        if n is not None:
            st.warning(t("ai_failed") + (n.error or n.status))
        no_key = not settings.anthropic_api_key
        if no_key:
            st.caption(t("ai_missing"))
            c = st.columns([3, 1], vertical_alignment="bottom")
            c[0].text_input(t("ai_key"), key="ai_key_input", type="password", placeholder="sk-ant-...")
            c[1].button(t("ai_save"), key="btn_ai_save", on_click=_save_ai_key, width="stretch")
            show_msg("ai_msg")
        st.button(t("ai_button") if n is None else t("ai_retry"), key=f"btn_narrate_{key_suffix}", help=t("ai_button_help", **model_kw),
                  on_click=_narrate, args=(key_suffix,), type="primary", disabled=no_key)
        info(t("ai_button_help", **model_kw))
        return
    summary = t("ai_summary", ok=n.verified, total=n.total, bad=n.unsupported, model=n.model + (f" · effort {n.effort}" if n.effort else ""))
    if rechecked:
        summary += " · " + t("ai_rechecked", ok=stored.verified, total=stored.total)
    cost = estimate_cost(n.model, n.usage)
    if n.reused_from:
        summary += " · " + t("ai_reused", case=n.reused_from[:8])
    elif cost is not None:
        summary += " · " + t("ai_usage", inp=n.usage.get("input_tokens", 0), out=n.usage.get("output_tokens", 0), cost=cost)
    html_block(ck.unit_head(t("u_nar"), ck.chip(summary), "u-nar") + ck.nar_paper(n, zh(), anim))
    info(t("ai_legend"))
    with st.expander(t("ai_facts")):
        for k, x in [(k, x) for k, v in n.sections.items() for x in v if x.problems]:
            st.markdown(f"- {NARR_BADGE[x.status]} **{ck.L(zh(), *ck.NARR_TITLES.get(k, (k, k)))}**: {'；'.join(x.problems)}")
        st.dataframe([{"id": f.id, "label": f.label_zh if zh() else f.label_en, "value": f.value, "unit": f.unit, "source": f.source} for f in n.facts],
                     hide_index=True)
    st.button(t("ai_retry"), key=f"btn_narrate_{key_suffix}", on_click=_narrate, args=(key_suffix, True), help=t("ai_retry_help", **model_kw))


# ------------------------------------------------------------------ report pages (one question each)


def page_answer(result: CaseResult, key_suffix: str, anim: bool) -> None:
    """① Answer: the claim, the probability range, and the price against the target."""
    z = zh()
    with st.container(key="u-b-clm"):
        html_block(ck.claim_unit(result, z, t("u_clm_r")))
        v = result.confirmed_claim.values
        if v.target_price <= v.reference_price:  # the range then answers a claim that is already met (or is about a fall)
            st.warning(t("target_not_above", t=format(v.target_price, "f"), r=format(v.reference_price, "f")))
    with st.container(key="u-c-prb"):
        html_block(ck.unit_head(t("u_prb"), ck.chip(t("prb_chip")), "u-prb"))
        if result.oracle is None:
            st.info(t("prob_none"))
        else:
            html_block(ck.prb_screen(result, z, anim))
            info(tr(result.oracle.agreement), tr(result.oracle.event_note) if result.oracle.event_note else "")
    with st.container(key="u-c-kln"):
        render_kline(result)


def page_methods(result: CaseResult, key_suffix: str, anim: bool) -> None:
    """② Methods: each method's reading, the curve over price levels, how each method works."""
    with st.container(key="u-c-mth"):
        html_block(ck.unit_head(t("u_mth_r"), ck.chip(t("prb_chip")), "u-mth"))
        if result.oracle is None:
            st.info(t("prob_none"))
            return
        html_block(ck.method_strips(result, zh(), anim, solo=True))
        html_block(ck.sub_head(t("u_lvl")))
        with st.container(key="scr-levels"):
            tab_levels(result)


def page_market(result: CaseResult, key_suffix: str, anim: bool) -> None:
    """③ Market: the last 20 days split into market, peers and own; why the probability moved since the last run."""
    z = zh()
    with st.container(key="u-c-mkt"):
        html_block(ck.mkt_unit(result, z, t("u_mkt"), anim, notes=False))
        stc, ch = result.structure, result.change
        info(*([tr(n) for n in stc.notes] if stc is not None else []), t("mkt_how") if stc is not None else "",
             tr(ch.note) if ch is not None and ch.note else "", ck.L(z, *ck.DELTA_HOW) if ch is not None else "")


def page_events(result: CaseResult, key_suffix: str, anim: bool) -> None:
    """④ Events: the catalyst register and known dates, and the event scenario they feed."""
    with st.container(key="u-c-cat"):
        render_cat(result, key_suffix)
    with st.container(key="u-c-scn"):
        html_block(ck.unit_head(t("u_scn"), "", "u-scn"))
        if result.oracle is None:
            st.info(t("sc_need"))
        else:
            with st.container(key="scr-scn"):
                tab_scenario(result, key_suffix)


def page_fund(result: CaseResult, key_suffix: str, anim: bool) -> None:
    """⑤ Fundamentals: can the business carry the target; the signals that agree and diverge; the evidence behind it."""
    z = zh()
    left, right = st.columns([1, 2])
    with left, st.container(key="u-r-fnd"):
        html_block(ck.fnd_unit(result, z, t("u_fnd")))
    with right, st.container(key="u-c-sig"):
        html_block(ck.sig_unit(result, z, t("u_sig"), warnings=False))
    with st.container(key="u-c-fdt"):
        with st.container(key="scr-fnd"):
            render_key_numbers(result)
            if result.verdict is not None:
                render_rationale(result)
        info(t("f_intro"))
        html_block(ck.sub_head(t("fnd_details")))
        tabs = st.tabs(S["tab_fund"][0 if z else 1])
        with tabs[0]:
            render_evidence(result)
        with tabs[1]:
            render_calculations(result)
        with tabs[2]:
            render_sensitivity(result)
        with tabs[3]:
            render_rechecks(result)


def page_nar(result: CaseResult, key_suffix: str, anim: bool) -> None:
    """⑥ Narrative: the AI write-up (optional), and the rules-based layered report."""
    with st.container(key="u-b-nar"):
        render_nar(result, key_suffix, anim)
    n = result.narratives.get(lang())
    written = n is not None and n.status == "ok"
    with st.container(key="u-c-rpt"):
        html_block(ck.unit_head(t("u_rpt"), "", "u-rpt"))
        with st.expander(t("rpt_open"), expanded=not written):  # folded when the narrative above already tells the story
            with st.container(key="scr-rpt"):
                render_report(result.report)


def page_data(result: CaseResult, key_suffix: str, anim: bool) -> None:
    """⑦ Data: what every source returned, system warnings, the raw tables and the run log."""
    z = zh()
    with st.container(key="u-o-feed"):
        html_block(ck.feeds_unit(result, z, t("u_feed_r"), anim))
    with st.container(key="u-c-sig"):
        html_block(ck.sig_unit(result, z, t("u_warn"), signals=False))
    with st.container(key="u-c-raw"):
        html_block(ck.unit_head(t("u_raw"), "", "u-raw"))
        with st.container(key="scr-raw"):
            tab_raw(result, key_suffix)


PAGES = {"answer": (page_answer, "u-b-clm"), "methods": (page_methods, "u-c-mth"), "market": (page_market, "u-c-mkt"), "events": (page_events, "u-c-cat"),
         "fund": (page_fund, "u-r-fnd"), "nar": (page_nar, "u-b-nar"), "data": (page_data, "u-o-feed")}


def render_report_page(result: CaseResult, key_suffix: str, *, history: bool) -> list[tuple[str, object]]:
    """Status bar and step keys, one report page, back / next; returns (container key, junction label) for the data bus."""
    if result.validation_issues:
        for i in result.validation_issues:
            st.error(issue_text(i))
        return []
    if result.confirmed_claim is None:
        return []
    rpage = st.session_state["rpage"] if st.session_state["rpage"] in REPORT_PAGES else "answer"
    click = _set_rpage if history else _go_report
    seen = f"{result.case_id}:{rpage}"
    anim = seen not in st.session_state["animated"]  # the first view of each page of a new report plays its motion once
    st.session_state["animated"].add(seen)
    warn = len(ck.warnings_of(result, zh()))
    html_block('<div id="tc-report-top"></div>')  # where a HIST report page scrolls to (the bar below sticks to the top)
    with st.container(key="u-c-status-bar"):
        html_block(ck.status_bar(result, zh()))
        run_on = not history and confirmation_state(current_draft(), st.session_state["confirmation"]) == "confirmed"
        nav_keys(here=rpage, inputs=not history, report_on=True, run_on=run_on, report_click=click, warn=warn)
    render, first = PAGES[rpage]
    render(result, key_suffix, anim)
    keys = list(REPORT_PAGES)
    i = keys.index(rpage)
    back = (step_label(REPORT_PAGES, keys[i - 1]), click, (keys[i - 1],)) if i > 0 else (
        None if history else (step_label(INPUT_STEPS, "check"), _go, ("check",)))
    on = (step_label(REPORT_PAGES, keys[i + 1]), click, (keys[i + 1],)) if i < len(keys) - 1 else None
    nav_foot(back, on)
    _sync_url(case=result.case_id, p=rpage)
    return [(first, i + 1)]


def view_result(result: CaseResult) -> None:
    bridge_unit(result_page=True, warn=len(ck.warnings_of(result, zh())))
    nodes = render_report_page(result, "current", history=False)
    footer_unit()
    st.html(ck.page_css(nodes))


# ------------------------------------------------------------------ history page


def view_history() -> None:
    bridge_unit(result_page=False, warn=0)
    store = get_service().store
    cases = store.list_cases() if store is not None else []

    def prob_text(c: CaseResult) -> str:
        o = c.oracle
        if o is None or o.low is None:
            return "—"
        return ck.range_str(o.low, o.high)

    def verdict_text(c: CaseResult) -> str:
        if c.verdict is None:
            return "—"
        return (c.verdict.display_zh or VERDICT_DISPLAY_ZH[c.verdict.label]) if zh() else c.verdict.display

    selected: list[CaseResult] = []
    with st.container(key="u-c-hist"):
        html_block(ck.unit_head(t("u_hist_all"), ck.chip(t("history_hint")), "u-hist"))
        if not cases:
            st.info(t("history_empty"))
        else:
            rows = []
            for c in cases:
                v = c.confirmed_claim.values if c.confirmed_claim else None
                rows.append({
                    ("时间" if zh() else "Time"): c.created_at.strftime("%Y-%m-%d %H:%M"),
                    ("代码" if zh() else "Ticker"): v.ticker if v else "—",
                    ("观点" if zh() else "Claim"): v.claim_text if v else "—",
                    ("概率" if zh() else "Probability"): prob_text(c),
                    ("基本面结论" if zh() else "Fundamentals"): verdict_text(c),
                    ("数据" if zh() else "Data"): MODES.get(c.data_modes.get("sec_filings", ""), ("—", "—"))[0 if zh() else 1]
                    if c.data_modes.get("sec_filings") in MODES else mode_word(c.data_modes.get("sec_filings", "—")),
                })
            event = st.dataframe(rows, hide_index=True, on_select="rerun", selection_mode="multi-row", key="history_table")
            selected = [cases[i] for i in (event.selection.rows if event and event.selection else [])]
            if selected:
                st.session_state["open_case"] = None
            elif st.session_state["open_case"]:  # a tape played from the console
                selected = [c for c in cases if c.case_id == st.session_state["open_case"]][:1]
    nodes = [("u-c-hist", "H")]
    if len(selected) == 1:
        st.session_state["history_selected"] = selected[0]
        nodes += render_report_page(selected[0], selected[0].case_id, history=True)
    else:
        _sync_url(v="history")
    if len(selected) >= 2:
        tbl = {}
        for c in selected:
            v = c.confirmed_claim.values if c.confirmed_claim else None
            calc = {x.name: x for x in c.calculations}
            e1 = next((i for i in c.evidence_items if i.id == "E1"), None)
            req_metric = calc.get("required_annual_revenue") or calc.get("required_annual_net_income")
            tbl[f"{c.created_at:%m-%d %H:%M} {v.ticker if v else ''}"] = {
                ("观点" if zh() else "Claim"): v.claim_text if v else "—",
                ("概率" if zh() else "Probability"): prob_text(c),
                ("条件" if zh() else "Condition"): (t("cond_touch") if c.oracle and c.oracle.condition == "touch" else t("cond_end")) if c.oracle else "—",
                ("目标价" if zh() else "Target"): format(v.target_price, "f") if v else "—",
                ("参考价" if zh() else "Reference"): f"{format(v.reference_price, 'f')} ({v.reference_price_date})" if v else "—",
                ("时间（年）" if zh() else "Horizon"): format(v.horizon_years, "f") if v else "—",
                ("估值" if zh() else "Valuation"): f"{'P/S' if v.valuation_method.value == 'price_to_sales' else 'P/E'} {format(v.valuation_multiple, 'f')}" if v else "—",
                ("所需年指标" if zh() else "Required annual metric"): fmt_calc(req_metric) if req_metric else "—",
                ("所需增速" if zh() else "Required growth"): fmt_pct(Decimal(e1.measured["required_cagr_from_reported"])) if e1 and "required_cagr_from_reported" in e1.measured else "—",
                ("已披露增速" if zh() else "Reported growth"): fmt_pct(Decimal(e1.measured["reported_cagr"])) if e1 and "reported_cagr" in e1.measured else "—",
                ("基本面结论" if zh() else "Fundamentals"): verdict_text(c),
            }
        with st.container(key="u-c-compare"):
            html_block(ck.unit_head(t("compare")))
            st.dataframe(pd.DataFrame(tbl))
        nodes.append(("u-c-compare", 2))
    footer_unit()
    st.html(ck.page_css(nodes))


# ------------------------------------------------------------------ simple view (v0.16.0)
# One sentence in, one sentence to confirm, one page of answer. The words come from plain.py, the markup from ui/simple.py;
# the form, the confirmation and the run are the same ones the console uses.

SIMPLE_EXAMPLES = (("英伟达三年内会涨到 300 美元", "NVDA will hit $300 in 3 years"),
                   ("特斯拉明年年底到 500 美元", "Tesla will reach $500 by the end of next year"),
                   ("苹果两年内翻倍", "Apple doubles within 2 years"))


def _to_simple() -> None:
    """From a page of evidence back to the one path (since v0.23.0 there is no switch between two views)."""
    st.session_state["ui"] = "simple"
    st.session_state["booted"] = True  # the start-up screen is for a session that opens on the console
    st.session_state["view"] = "new"
    if st.session_state["page"] == "run" and not st.session_state["run_pending"]:
        st.session_state["page"] = "check"


def _simple_read() -> None:
    """Read the sentence as a new claim. What the page says about it is one plain message (s_msg), never the console's log."""
    text = st.session_state["f_claim_text"]
    _clear_form()  # a new sentence is a new claim: nothing of the stock before is carried over or mentioned
    st.session_state["f_claim_text"] = text
    st.session_state["s_edit"] = False
    st.session_state["s_msg"] = None
    if not text.strip():
        st.session_state["s_msg"] = S["s_need_text"]
        return
    _extract_and_fill()
    ex = st.session_state.get("extraction")
    if ex is not None and ex.direction == "down":
        st.session_state["s_msg"] = (S["s_down"][0].format(w=ex.direction_text), S["s_down"][1].format(w=ex.direction_text))
    elif not st.session_state["f_ticker"].strip():
        st.session_state["s_msg"] = S["s_no_company"]
    else:
        st.session_state["page"] = "check"


def _simple_example(text: str) -> None:
    _clear_form()
    st.session_state["f_claim_text"] = text
    _simple_read()


def _simple_toggle_edit() -> None:
    st.session_state["s_edit"] = not st.session_state["s_edit"]


def _simple_go() -> None:
    """'Yes, start': the confirmation and the run in one key."""
    draft = current_draft()
    try:
        st.session_state["confirmation"] = confirm(draft, now=get_service().now, today=get_service().today())
        st.session_state["confirm_feedback"] = None
    except ConfirmationError:
        st.session_state["confirmation"] = None
        st.session_state["confirm_feedback"] = fingerprint(draft)
        st.session_state["s_edit"] = True
        return
    _start_run()


def _to_expert(page: str, rpage: Optional[str] = None) -> None:
    st.session_state["ui"] = "expert"
    st.session_state["booted"] = True
    st.session_state["page"] = page
    if rpage:
        st.session_state["rpage"] = rpage


def simple_bridge() -> None:
    with st.container(key="u-c-bridge"):
        left, right = st.columns([4, 1], vertical_alignment="center")
        left.markdown(sm.bridge(zh()), unsafe_allow_html=True)
        with right, st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small"):
            st.radio(t("language"), options=["zh", "en"], format_func=lambda x: "中" if x == "zh" else "EN", key="lang", horizontal=True,
                     label_visibility="collapsed")


def _simple_restated(draft: ClaimDraft) -> plain.Restated:
    snap = st.session_state.get("prefill_snapshot")
    ticker = (draft.ticker or "").strip().upper()
    company = snap.company_name if (snap is not None and snap.ticker.upper() == ticker) else None
    deadline = None
    try:
        start = date.fromisoformat(str(draft.reference_price_date)) if draft.reference_price_date else get_service().today()
        if draft.horizon_years:
            deadline = deadline_from(start, Decimal(str(draft.horizon_years))).isoformat()
    except Exception:
        deadline = None
    if draft.target_price and not _is_number(str(draft.target_price).strip()):
        draft = draft.model_copy(update={"target_price": None})  # "abc" is not a price to say back
    return plain.restate(draft, company=company, deadline=deadline)


def view_simple_start() -> None:
    simple_bridge()
    with st.container(key="u-b-start"):
        html_block(sm.start_head(zh()))
        st.text_area(t("s_claim_label"), key="f_claim_text", placeholder=t("s_placeholder"), height=80, label_visibility="collapsed")
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            for n, pair in enumerate(SIMPLE_EXAMPLES):
                text = pair[0 if zh() else 1]
                st.button(t("s_try") + text, key=f"btn_s_ex{n}", on_click=_simple_example, args=(text,))
            st.space("stretch")
            st.button(t("s_read"), key="btn_s_read", type="primary", on_click=_simple_read)
        if st.session_state.get("s_msg"):
            st.warning(st.session_state["s_msg"][0 if zh() else 1])
        if st.session_state["sec_mode"] == "synthetic":
            st.caption(t("s_synthetic"))
        if sec_gate() and st.session_state["sec_mode"] in ("live", "record"):
            render_sec_form()
    with st.container(key="u-b-how"):
        html_block(sm.cards(zh()))
    footer_unit()
    _sync_url()
    st.html(ck.page_css([("u-b-start", 1), ("u-b-how", 2)]))


def _simple_sync_multiple() -> None:
    """"Doubles", "up 50%": the target is a multiple of the price today. When the stock is changed on this page the
    target follows the new stock's price, as long as the reader has not typed a target of their own."""
    ex = st.session_state.get("extraction")
    src = st.session_state["prefill_sources"].get("target_price")
    ref = st.session_state["f_reference_price"].strip()
    if ex is None or ex.target_multiple is None or src is None or not _is_number(ref) or st.session_state["f_target_price"] != src[0]:
        return
    val = format((Decimal(ref) * ex.target_multiple).quantize(Decimal("0.01")).normalize(), "f")
    if val != src[0]:
        st.session_state["f_target_price"] = val
        st.session_state["prefill_sources"]["target_price"] = (val, f"{CLAIM_TEXT_PREFIX}{ex.target_text} x {ex.target_multiple} of reference {ref}")


def view_simple_confirm() -> None:
    simple_bridge()
    _simple_sync_multiple()
    draft = current_draft()
    validation = validate_draft(draft, today=get_service().today())
    blocking = bool(validation.issues) or any(m.blocking for m in validation.missing_fields)
    with st.container(key="u-b-cnf"):
        html_block(f'<h2 class="tcs-h2">{esc(t("s_confirm_h"))}</h2>')
        claim = st.session_state["f_claim_text"].strip()
        if claim:
            st.caption(t("s_you_wrote") + claim)
        html_block(sm.confirm_sentence(zh(), _simple_restated(draft)))
        # one plain message: what the reader has to add, or that this stock cannot be worked out here
        needs = [t(k) for k, name in (("s_m_target", "target_price"), ("s_m_horizon", "horizon_years")) if not st.session_state[f"f_{name}"].strip()]
        bad = [name for name in ("target_price", "horizon_years") if st.session_state[f"f_{name}"].strip() and not _is_number(st.session_state[f"f_{name}"].strip())]
        other = blocking and not needs and not bad
        if bad:
            st.warning(t("s_bad_number"))
            needs = needs or [""]  # keep the form open
        elif needs:
            st.warning(t("s_missing", what=("、" if zh() else " and ").join(needs)))
        elif other:
            st.warning(t("s_no_data"))
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.button(t("s_yes"), key="btn_s_yes", type="primary", on_click=_simple_go, disabled=blocking)
            if not needs:  # with something missing the form is already open
                st.button(t("s_edit_done") if st.session_state["s_edit"] else t("s_edit"), key="btn_s_edit", on_click=_simple_toggle_edit)
            st.space("stretch")
            st.button(t("s_more"), key="btn_s_more", on_click=_to_expert, args=("check",))
        if st.session_state["s_edit"] or needs:
            render_key_inputs()
        if st.session_state["confirm_feedback"] and st.session_state["confirm_feedback"] == fingerprint(draft):
            st.error(t("invalid_confirm"))
        st.caption(t("s_defaults"))
        if st.session_state["sec_mode"] == "synthetic":
            st.caption(t("s_synthetic"))
    with st.container(horizontal=True, vertical_alignment="center", key="navfoot"):
        st.button(t("s_back"), key="btn_s_back", on_click=_go, args=("claim",))
    footer_unit()
    _sync_url()
    st.html(ck.page_css([("u-b-cnf", 2)]))


def view_simple_working() -> None:
    simple_bridge()
    with st.container(key="u-c-run"):
        claim = st.session_state["f_claim_text"].strip() or st.session_state["f_ticker"].strip()
        if claim:
            html_block(f'<h1 class="tc-claim tc-claim-dark">{esc(claim)}</h1>')
        board = st.empty()
        pending = st.session_state["run_pending"]
        if pending:
            for _ in range(12):  # blank the slots of the page before, which would otherwise stay on screen, greyed, during the run
                st.empty()
        elif st.session_state["run_error"]:
            st.error(t("s_failed") + st.session_state["run_error"])
            with st.container(horizontal=True, key="runkeys"):
                st.button(t("s_back"), key="btn_s_back", on_click=_go, args=("claim",))
                if confirmation_state(current_draft(), st.session_state["confirmation"]) == "confirmed":
                    st.button(t("s_retry"), key="btn_s_retry", type="primary", on_click=_start_run)
        else:  # nothing is running: back to the sentence to confirm
            st.session_state["page"] = "check"
            st.rerun()
    footer_unit()
    st.html(ck.page_css([("u-c-run", 3)]))
    if pending:  # the rest of the page is drawn first; the run then fills the board and opens the answer
        for _ in range(4):
            st.empty()
        st.session_state["run_pending"] = False
        run_case(current_draft(), st.session_state["confirmation"], board, painter=sm.working)


def view_simple_answer(result: CaseResult) -> None:
    simple_bridge()
    head = plain.headline(result)
    with st.container(key="u-c-ans"):
        old_data = plain.stale_note(result)
        if old_data is not None:      # the fallback of risk R.2: the reader sees it before the number
            html_block(sm.warn(old_data[1 if zh() else 0]))
        html_block(sm.answer_screen(zh(), head, plain.claim_sentence(result), plain.answer_chips(result), plain.index_parts(result),
                                    result.oracle.calibrated if result.oracle is not None else None))
    means = plain.outcomes(result)
    if means is not None:
        with st.container(key="u-b-mean"):
            html_block(f'<h2 class="tcs-h2">{esc(t("s_mean_h"))}</h2>' + sm.outcomes(zh(), *means))
    with st.container(key="u-b-why"):
        html_block(sm.events(zh(), plain.major_event_cards(result)))
        html_block(f'<h2 class="tcs-h2">{esc(t("s_why_h"))}</h2><p class="tcs-lead" style="margin:6px 0 0">{esc(t("s_why_lead"))}</p>')
        number = head.range_text[1 if zh() else 0].replace("about ", "").replace("大约 ", "").replace("roughly ", "")
        rows = (("price", t("s_q_price"), plain.price_cards(result), "fund"), ("money", t("s_q_money"), plain.money_cards(result), "fund"),
                ("number", t("s_q_number", p=number), plain.number_cards(result), "methods"))
        for n, (name, title, cards, page) in enumerate(rows, start=1):
            with st.container(key=f"s-q-{name}"):
                with st.container(horizontal=True, vertical_alignment="center", gap="small"):
                    html_block(sm.question(n, title))
                    st.space("stretch")
                    st.button(t("s_evidence"), key=f"btn_s_ev_{name}", on_click=_to_expert, args=("result", page))
                html_block(sm.reasons(zh(), cards) if cards else sm.none_yet(t("s_q_none")))
        made = plain.assumptions(result)
        if made:
            with st.expander(t("s_assume", n=len(made))):
                html_block(sm.assumptions(zh(), made))
        failed = sorted({e.provider_id for e in result.provider_errors})
        if failed:
            st.warning(t("s_sources_missing", n=len(failed)))
        if "synthetic" in result.data_modes.values():
            st.caption(t("s_synthetic"))
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.button(t("s_again"), key="btn_s_again", type="primary", on_click=_new_claim)
        as_of = result.market.last_date if result.market is not None else result.created_at.date()  # the day of the latest price used
        html_block(sm.warn(t("s_not_advice", d=f"{as_of:%Y-%m-%d}")))
    footer_unit()
    _sync_url()
    st.html(ck.page_css([("u-c-ans", 4), ("u-b-mean", 5), ("u-b-why", 6 if means is not None else 5)]))


def view_simple(result: Optional[CaseResult], current: bool) -> None:
    page = st.session_state["page"]
    if page == "result":
        if current:
            view_simple_answer(result)
            return
        page = st.session_state["page"] = "check"  # the answer no longer matches the sentence
    if page == "run":
        view_simple_working()
    elif page == "check" and st.session_state["f_ticker"].strip():
        view_simple_confirm()
    else:
        st.session_state["page"] = "claim"
        view_simple_start()


# ------------------------------------------------------------------ page


def view_new() -> None:
    draft = current_draft()
    result: Optional[CaseResult] = st.session_state["result"]
    current = (result is not None and result.confirmed_claim is not None and result.input_fingerprint == fingerprint(draft)
               and st.session_state["result_mode"] == st.session_state["sec_mode"])
    if st.session_state["ui"] == "simple":
        view_simple(result, current)
        return
    page = st.session_state["page"]
    if page == "result":
        if current:
            view_result(result)
            return
        page = st.session_state["page"] = "check"  # the report no longer matches the inputs
    if page not in INPUT_STEPS:
        page = st.session_state["page"] = "claim"
    if page != "run":
        _sync_url()
    {"claim": view_claim, "check": view_check, "run": view_run}[page](current)


def main() -> None:
    st.set_page_config(page_title="TickerCase", page_icon="📈", layout="wide", initial_sidebar_state="collapsed")
    _init_state()
    _restore_from_url()
    _keep_widget_state()
    st.html(ck.CSS)
    st.html(sm.CSS)
    if st.session_state["tube"] == "amb":
        st.html(ck.AMBER_CSS)
    simple = st.session_state["ui"] == "simple"
    if simple:
        st.html(sm.SKIN)  # the keys of the simple pages; the console keeps its own
        st.session_state["view"] = "new"  # history and setup are pages of the console
    elif not st.session_state["booted"] and get_service().settings.boot_screen:
        view_boot()
        return
    if st.session_state["view"] == "history":
        view_history()
    elif st.session_state["view"] == "sys":
        view_sys()
    else:
        view_new()


main()
