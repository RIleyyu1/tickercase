"""Foreign private issuers (v0.27.0): 20-F and 40-F annual reports, IFRS tags, balance-sheet share counts and
depositary receipts. All payloads here are SYNTHETIC; the shapes follow what SEC returns for such filers."""

from datetime import date, datetime, timezone
from decimal import Decimal

from tickercase.acquisition import restate_in_listed_shares
from tickercase.analysis import analyze
from tickercase.calculations import calculate
from tickercase.http_client import FakeHttpClient
from tickercase.models import DataMode, FilingRecord, MetricPoint, ReportedFacts
from tickercase.providers.options import OPTIONS_URL, YahooOptionsProvider
from tickercase.providers.sec import SUBMISSIONS_URL, TICKERS_URL, SecFilingProvider, SecFilingQuery
from tickercase.providers.sec_facts import COMPANYFACTS_URL, SecCompanyFactsProvider, in_listed_shares, is_foreign_issuer
from tickercase.service import note_zh
from tickercase.validation import validate_draft

from conftest import FIXED_TODAY, TICKERS_PAYLOAD, ps_draft, submissions_payload

FACTS_URL = COMPANYFACTS_URL.format(cik="0001234567")
T0 = datetime(2026, 10, 1, tzinfo=timezone.utc)


def fy(year, val, form="20-F", unit_year=None):
    return {"start": f"{year}-01-01", "end": f"{year}-12-31", "val": val, "accn": f"0001234567-{(year + 1) % 100:02d}-000001",
            "fy": year, "fp": "FY", "form": form, "filed": f"{year + 1}-04-30"}


def count(year, val, form="20-F"):
    return {"end": f"{year}-12-31", "val": val, "accn": f"0001234567-{(year + 1) % 100:02d}-000001", "form": form, "filed": f"{year + 1}-04-30"}


def parse(facts):
    fake = FakeHttpClient({TICKERS_URL: TICKERS_PAYLOAD, FACTS_URL: {"entityName": "Synthetic Foreign Co", "facts": facts}})
    return SecCompanyFactsProvider(fake).fetch_facts("TEST")


def test_annual_values_of_a_20f_filer_and_the_balance_sheet_share_count():
    """The shape of NBIS: us-gaap facts on 20-F, no dei block at all."""
    facts = parse({"us-gaap": {
        "Revenues": {"units": {"USD": [fy(2024, 91_500_000), fy(2025, 529_800_000)], "RUB": [fy(2023, 800_125_000_000)]}},
        "NetIncomeLoss": {"units": {"USD": [fy(2025, 82_500_000)]}},
        "CommonStockSharesOutstanding": {"units": {"shares": [count(2024, 235_753_600), count(2025, 253_016_971)]}},
    }})
    assert [(p.period_end.year, p.value, p.form) for p in facts.revenue] == [(2024, Decimal(91_500_000), "20-F"), (2025, Decimal(529_800_000), "20-F")]
    assert facts.net_income[-1].value == Decimal(82_500_000)
    assert [(p.value, p.concept) for p in facts.shares_outstanding][-1] == (Decimal(253_016_971), "us-gaap:CommonStockSharesOutstanding")
    assert any(n.startswith("no cover-page share count; shares outstanding are the balance-sheet count") for n in facts.notes)
    assert is_foreign_issuer(facts)
    assert all(note_zh(n) != n for n in facts.notes)  # every new note has its Chinese


def test_40f_counts_as_an_annual_report_and_a_later_10k_makes_the_filer_domestic():
    facts = parse({"us-gaap": {"Revenues": {"units": {"USD": [fy(2023, 7_060, form="40-F"), fy(2025, 11_556, form="10-K")]}}},
                   "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [count(2025, 1_300, form="10-K")]}}}})
    assert [p.form for p in facts.revenue] == ["40-F", "10-K"]
    assert not is_foreign_issuer(facts)


def test_ifrs_filer_is_read_from_the_ifrs_taxonomy():
    """The shape of TSM: dei and ifrs-full, no us-gaap; a narrower revenue tag must not be taken for the total."""
    facts = parse({
        "ifrs-full": {"Revenue": {"units": {"USD": [fy(2024, 88_268), fy(2023, 70_598)], "TWD": [fy(2024, 2_894_307)]}},
                      "RevenueFromContractsWithCustomers": {"units": {"USD": [fy(2025, 606)]}},
                      "ProfitLoss": {"units": {"USD": [fy(2024, 35_301)]}},
                      "ProfitLossAttributableToOwnersOfParent": {"units": {"USD": [fy(2024, 35_327)]}}},
        "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [count(2024, 25_932)]}}}})
    assert [(p.period_end.year, p.value, p.concept) for p in facts.revenue] == [
        (2023, Decimal(70_598), "ifrs-full:Revenue"), (2024, Decimal(88_268), "ifrs-full:Revenue")]
    assert facts.net_income[-1].value == Decimal(35_327)  # the owners' share, as NetIncomeLoss is
    assert not any("no annual" in n for n in facts.notes)


def test_a_filer_that_reports_in_another_currency_gets_a_note_and_no_converted_value():
    """The shape of ASML and SPOT: annual values in EUR only."""
    facts = parse({"us-gaap": {"NetIncomeLoss": {"units": {"EUR": [fy(2025, 9_609)]}}},
                   "ifrs-full": {"Revenue": {"units": {"EUR": [fy(2025, 17_186)]}}},
                   "dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": [count(2025, 385_417_665)]}}}})
    assert facts.revenue == [] and facts.net_income == [] and facts.shares_outstanding[-1].value == Decimal(385_417_665)
    assert "annual revenue is reported in EUR and not in USD; no currency conversion is applied, so it is not used" in facts.notes
    assert any(n.startswith("annual net income is reported in EUR") for n in facts.notes)
    assert all(note_zh(n) != n for n in facts.notes)


def test_a_balance_sheet_count_from_years_ago_is_not_todays_count():
    """The shape of SHOP: the tag was last used in a 20-F for 2014; the company reports revenue for 2025."""
    facts = parse({"us-gaap": {"Revenues": {"units": {"USD": [fy(2025, 11_556, form="10-K")]}},
                               "CommonStockSharesOutstanding": {"units": {"shares": [count(2014, 39_310_446)]}}}})
    assert facts.shares_outstanding == []
    assert any("too old to use" in n for n in facts.notes) and all(note_zh(n) != n for n in facts.notes)


def test_a_cover_page_count_that_breaks_from_its_own_history_gives_way_to_the_balance_sheet():
    """The shape of BABA for FY2026: the cover page lost a digit, the balance sheet has the count."""
    cover = [count(2024, 19_469_126_956), count(2025, 18_474_235_708), count(2026, 1_858_037_427)]
    sheet = [count(2025, 18_474_235_708), count(2026, 18_580_374_278)]
    facts = parse({"dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": cover}}},
                   "us-gaap": {"CommonStockSharesOutstanding": {"units": {"shares": sheet}}}})
    assert [p.value for p in facts.shares_outstanding] == [Decimal(19_469_126_956), Decimal(18_474_235_708), Decimal(18_580_374_278)]
    assert facts.shares_outstanding[-1].concept == "us-gaap:CommonStockSharesOutstanding"
    note = next(n for n in facts.notes if "far from the balance-sheet count" in n)
    assert note.endswith("the balance-sheet count is used") and note_zh(note) != note

    # with no earlier cover-page count there is nothing to judge by: the cover page stays and the note says so
    alone = parse({"dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": cover[-1:]}}},
                   "us-gaap": {"CommonStockSharesOutstanding": {"units": {"shares": sheet}}}})
    assert alone.shares_outstanding[-1].value == Decimal(1_858_037_427)
    assert any(n.endswith("the cover-page count is used") and note_zh(n) != n for n in alone.notes)

    # counts that agree add no note
    same = parse({"dei": {"EntityCommonStockSharesOutstanding": {"units": {"shares": cover[:2]}}},
                  "us-gaap": {"CommonStockSharesOutstanding": {"units": {"shares": sheet[:1]}}}})
    assert not any("far from" in n for n in same.notes)


# ---------------------------------------------------------------- depositary receipts


def point(year, value, form="20-F", concept="dei:EntityCommonStockSharesOutstanding"):
    return MetricPoint(period_end=date(year, 12, 31), value=Decimal(value), unit="shares", concept=concept, form=form,
                       accession="0001234567-26-000001", filed=date(year + 1, 4, 16))


def reported(points, revenue=()):
    return ReportedFacts(provider_id="sec_xbrl_companyfacts", ticker="TEST", cik="0001234567", shares_outstanding=list(points),
                         revenue=list(revenue), source_url="https://example.org/f", retrieved_at=T0, data_mode=DataMode.SYNTHETIC)


def test_ordinary_shares_are_restated_in_listed_shares_and_the_trend_is_kept():
    """The shape of TSM: one receipt stands for five ordinary shares."""
    facts = reported([point(2024, 25_932_733_242), point(2025, 25_932_524_521)])
    out = in_listed_shares(facts, Decimal(5_186_472_994), "Yahoo Finance")
    assert out.shares_outstanding[-1].value == Decimal(5_186_472_994)
    assert out.shares_outstanding[0].value == Decimal(5_186_514_738)  # 25,932,733,242 / the same ratio
    assert "listed shares" in out.shares_outstanding[-1].concept and facts.shares_outstanding[-1].value == Decimal(25_932_524_521)
    note = out.notes[-1]
    assert "5.00 ordinary shares each" in note and "ADR" in note_zh(note)


def test_a_one_for_one_listing_a_domestic_filer_and_a_silent_quote_source():
    foreign = reported([point(2025, 253_016_971)])
    assert in_listed_shares(foreign, Decimal(259_597_352), "Yahoo Finance") is foreign  # NBIS, ARM, ASML: the listing is the share
    domestic = reported([point(2025, 24_100_000_000, form="10-Q")])
    assert in_listed_shares(domestic, Decimal(1_000), "Yahoo Finance") is domestic
    unchecked = in_listed_shares(foreign, None, "Yahoo Finance")
    assert unchecked.shares_outstanding == foreign.shares_outstanding
    assert "could not be checked" in unchecked.notes[-1] and note_zh(unchecked.notes[-1]) != unchecked.notes[-1]


def quote_payload(shares):
    return {"optionChain": {"result": [{"expirationDates": [], "quote": {"regularMarketPrice": 353.34, "sharesOutstanding": shares}}], "error": None}}


def test_the_listed_count_comes_from_the_quote_and_a_domestic_filer_costs_no_request():
    url = OPTIONS_URL.format(symbol="TEST")
    fake = FakeHttpClient({url: quote_payload(5_186_472_994)})
    assert YahooOptionsProvider(fake).listed_shares("TEST") == Decimal(5_186_472_994)
    assert YahooOptionsProvider(FakeHttpClient({url: quote_payload(None)})).listed_shares("TEST") is None

    opened = []

    def open_options():
        opened.append(1)
        return fake

    foreign = reported([point(2025, 25_932_524_521)])
    assert restate_in_listed_shares(foreign, None, open_options, "TEST").shares_outstanding[-1].value == Decimal(5_186_472_994)
    assert opened == [1]
    domestic = reported([point(2025, 24_100_000_000, form="10-K")])
    assert restate_in_listed_shares(domestic, None, open_options, "TEST") is domestic and opened == [1]
    assert restate_in_listed_shares(None, None, open_options, "TEST") is None

    def broken():
        raise RuntimeError("the quote source is away")

    assert "could not be checked" in restate_in_listed_shares(foreign, None, broken, "TEST").notes[-1]


# ---------------------------------------------------------------- filings and the checks


def test_20f_and_6k_are_listed_and_the_annual_report_survives_a_crowd_of_6k():
    rows = [(f"0001234567-26-{i:06d}", f"2026-{6 + i // 28:02d}-{1 + i % 28:02d}", "", "6-K", "ex.htm", "") for i in range(1, 60)]
    rows.append(("0001234567-26-000900", "2026-04-30", "2025-12-31", "20-F", "a.htm", "20-F"))
    fake = FakeHttpClient({TICKERS_URL: TICKERS_PAYLOAD, SUBMISSIONS_URL.format(cik="0001234567"): submissions_payload(rows)})
    r = SecFilingProvider(fake).fetch_filings(SecFilingQuery(ticker="TEST", max_records=10))
    forms = [x.form_type for x in r.records]
    assert len(forms) == 10 and forms.count("20-F") == 1 and forms[-1] == "20-F"  # still newest first
    assert any("most recent of 60" in w for w in r.warnings)
    kept = next(w for w in r.warnings if "older periodic report" in w)
    assert kept.startswith("1 older") and note_zh(kept) != kept


def filing(form, day):
    return FilingRecord(provider_id="sec_edgar_submissions", ticker="SYNT", cik="0001234567", accession_number="0001234567-26-000900",
                        form_type=form, is_amendment=False, filing_date=day, filing_index_url="https://example.org/i",
                        source_response_url="https://example.org/s", retrieved_at=T0, data_mode=DataMode.SYNTHETIC)


def test_freshness_and_rechecks_speak_of_the_annual_report_of_a_foreign_issuer():
    claim = validate_draft(ps_draft(current_shares="95000000"), today=FIXED_TODAY).claim
    facts = reported([point(2023, 92_100_000), point(2025, 95_000_000)])
    out = analyze(claim, calculate(claim), facts=facts, market=None, filings=[filing("20-F", date(2026, 4, 30)), filing("6-K", date(2026, 9, 20))],
                  today=FIXED_TODAY)
    e5 = next(i for i in out.items if i.id == "E5")
    assert e5.stance == "missing" and "6-K" in e5.detail and "6-K" in e5.detail_zh  # the 6-K of September is not a periodic report
    ids = {r.id for r in out.rechecks}
    assert "R4F" in ids and "R4" not in ids
    r4f = next(r for r in out.rechecks if r.id == "R4F")
    assert "2027-04-30" in r4f.trigger and "20-F" in r4f.trigger_zh
    r2 = next(r for r in out.rechecks if r.id == "R2")
    assert "20-F or 40-F" in r2.watch and "10-Q" not in r2.watch

    fresh = analyze(claim, calculate(claim), facts=facts, market=None, filings=[filing("20-F", date(2026, 8, 30))], today=FIXED_TODAY)
    assert next(i for i in fresh.items if i.id == "E5").stance == "neutral"
    domestic = analyze(claim, calculate(claim), facts=None, market=None, filings=[filing("10-Q", date(2026, 8, 1))], today=FIXED_TODAY)
    assert "R4" in {r.id for r in domestic.rechecks}
