"""SEC XBRL company facts: annual revenue, annual net income and shares outstanding.

Endpoint (https://www.sec.gov/search-filings/edgar-application-programming-interfaces):
- https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json

Selection rules
- Annual values: facts filed on an annual report whose period spans 330-400 days.
  The annual report is the 10-K of a US filer, or the 20-F or 40-F of a foreign
  private issuer (since v0.27.0). When several filings report the same period,
  the latest filing wins (restatements replace earlier values).
- Revenue concepts are tried in a fixed order and merged per period end, so a
  company that changed tags over the years keeps one continuous series. The
  concept used for each value is recorded.
- A filer that reports under IFRS has no us-gaap facts: its values are read
  from the ifrs-full taxonomy and the concept is recorded as "ifrs-full:<name>".
- Only USD values are used. A filer that reports in another currency gets a
  note that names the currency; nothing is converted.
- Shares outstanding: dei:EntityCommonStockSharesOutstanding from the cover
  page (a point-in-time count). When the filer reports no cover-page count, the
  balance-sheet count is used and a note says so.
- A foreign issuer counts ordinary shares. ``in_listed_shares`` restates the
  counts in units of the US listing when that is a depositary receipt for
  several shares; the listed count comes from the caller (the quote source).

Values are reported numbers as filed. This adapter does not adjust for splits,
segments, currency or non-GAAP definitions.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Optional, Sequence

from ..http_client import FetchedJson, JsonFetcher
from ..models import MetricPoint, ReportedFacts
from .base import Provider, ProviderError, ProviderParseError
from .sec import SecFilingProvider

COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"

REVENUE_CONCEPTS = (
    "RevenueFromContractWithCustomerExcludingAssessedTax",
    "Revenues",
    "RevenueFromContractWithCustomerIncludingAssessedTax",
    "SalesRevenueNet",
)
NET_INCOME_CONCEPTS = ("NetIncomeLoss", "ProfitLoss")
# since v0.23.0: what the business brings in as cash and what it spends to keep going (each list in the order tried)
OPERATING_CASH_FLOW_CONCEPTS = ("NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations")
CAPITAL_EXPENDITURE_CONCEPTS = ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets")
RESEARCH_DEVELOPMENT_CONCEPTS = ("ResearchAndDevelopmentExpense", "ResearchAndDevelopmentExpenseExcludingAcquiredInProcessCost")
SHARE_BASED_COMPENSATION_CONCEPTS = ("ShareBasedCompensation", "AllocatedShareBasedCompensationExpense")
# since v0.27.0: a company that reports under IFRS (TSM, SPOT) tags the same lines in the ifrs-full taxonomy
IFRS_REVENUE_CONCEPTS = ("Revenue",)
IFRS_NET_INCOME_CONCEPTS = ("ProfitLossAttributableToOwnersOfParent", "ProfitLoss")
IFRS_OPERATING_CASH_FLOW_CONCEPTS = ("CashFlowsFromUsedInOperatingActivities", "CashFlowsFromUsedInOperatingActivitiesContinuingOperations")
IFRS_CAPITAL_EXPENDITURE_CONCEPTS = ("PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities",)
IFRS_RESEARCH_DEVELOPMENT_CONCEPTS = ("ResearchAndDevelopmentExpense",)
IFRS_SHARE_BASED_COMPENSATION_CONCEPTS = ("AdjustmentsForSharebasedPayments",)
FOREIGN_ANNUAL_FORMS = ("20-F", "20-F/A", "40-F", "40-F/A")  # the annual report of a foreign private issuer
ANNUAL_FORMS = ("10-K", "10-K/A") + FOREIGN_ANNUAL_FORMS
SHARE_FORMS = ("10-K", "10-K/A", "10-Q", "10-Q/A") + FOREIGN_ANNUAL_FORMS + ("6-K", "6-K/A")
COVER_SHARES = ("dei", "EntityCommonStockSharesOutstanding")
# the balance-sheet counts used when the cover page carries none, in the order tried: (taxonomy, concept)
BALANCE_SHEET_SHARES = (("us-gaap", "CommonStockSharesOutstanding"), ("ifrs-full", "NumberOfSharesOutstanding"))
SHARE_MISMATCH_RATIO = 2  # a cover-page count this many times away from the balance-sheet count of the same day is reported
SHARE_MAX_AGE_DAYS = 550  # a balance-sheet count older than this, against the latest annual period, is not used
ADR_MIN_RATIO = Decimal("1.5")  # reported ordinary shares / listed shares at or above this: the listing is a depositary receipt
ANNUAL_MIN_DAYS = 330
ANNUAL_MAX_DAYS = 400


def _parse_date(value: Any) -> Optional[date]:
    if not isinstance(value, str):
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def _parse_value(value: Any) -> Optional[Decimal]:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return None
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        return None
    return result if result.is_finite() else None


def _facts_for(taxonomy: Mapping[str, Any], concept: str, unit: str) -> list[Mapping[str, Any]]:
    node = taxonomy.get(concept)
    if not isinstance(node, Mapping):
        return []
    units = node.get("units")
    if not isinstance(units, Mapping):
        return []
    rows = units.get(unit)
    return [r for r in rows if isinstance(r, Mapping)] if isinstance(rows, list) else []


def annual_series(taxonomy: Mapping[str, Any], concepts: Sequence[str], unit: str = "USD", *, prefix: str = "") -> list[MetricPoint]:
    """Merge annual-report values across concepts, one value per period end, ascending.

    ``prefix`` is written before the concept name of each point ("ifrs-full:" for the IFRS taxonomy).
    """
    by_end: dict[date, MetricPoint] = {}
    for rank, concept in enumerate(concepts):
        candidates: dict[date, MetricPoint] = {}
        for row in _facts_for(taxonomy, concept, unit):
            form = row.get("form")
            start, end, filed = _parse_date(row.get("start")), _parse_date(row.get("end")), _parse_date(row.get("filed"))
            value = _parse_value(row.get("val"))
            accession = row.get("accn")
            if form not in ANNUAL_FORMS or None in (start, end, filed, value) or not isinstance(accession, str):
                continue
            if not ANNUAL_MIN_DAYS <= (end - start).days <= ANNUAL_MAX_DAYS:
                continue
            point = MetricPoint(
                period_start=start, period_end=end, value=value, unit=unit, concept=prefix + concept, form=form,
                accession=accession, filed=filed,
                fiscal_year=row.get("fy") if isinstance(row.get("fy"), int) else None,
                fiscal_period=row.get("fp") if isinstance(row.get("fp"), str) else None,
            )
            current = candidates.get(end)
            if current is None or (point.filed, point.accession) > (current.filed, current.accession):
                candidates[end] = point
        for end, point in candidates.items():
            # an earlier concept in the list wins for the same period end
            if end not in by_end:
                by_end[end] = point
    return [by_end[k] for k in sorted(by_end)]


def reported_currencies(taxonomy: Mapping[str, Any], concepts: Sequence[str]) -> list[str]:
    """Currencies other than USD in which an annual report states one of the concepts, sorted."""
    found: set[str] = set()
    for concept in concepts:
        node = taxonomy.get(concept)
        units = node.get("units") if isinstance(node, Mapping) else None
        for unit in units if isinstance(units, Mapping) else ():
            if unit != "USD" and annual_series(taxonomy, (concept,), unit):
                found.add(unit)
    return sorted(found)


def _far(a: Decimal, b: Decimal) -> bool:
    """Two share counts that are more than SHARE_MISMATCH_RATIO times apart."""
    return not b / SHARE_MISMATCH_RATIO <= a <= b * SHARE_MISMATCH_RATIO


def is_foreign_issuer(facts: ReportedFacts) -> bool:
    """The most recently filed share count or annual value comes from a 20-F, a 40-F or a 6-K."""
    latest = [s[-1] for s in (facts.shares_outstanding, facts.revenue, facts.net_income) if s]
    if not latest:
        return False
    form = max(latest, key=lambda p: p.filed).form
    return form in FOREIGN_ANNUAL_FORMS or form.startswith("6-K")


def in_listed_shares(facts: ReportedFacts, listed: Optional[Decimal], source: str) -> ReportedFacts:
    """A foreign issuer's share counts in units of the security that trades in the US.

    The 20-F counts ordinary shares. When the US listing is a depositary receipt for several of them (TSM: 5,
    BABA: 8), price x ordinary shares overstates the market value by that number. ``listed`` is the count of the
    listed security from the quote source: when the reported count is at least ADR_MIN_RATIO times larger, every
    reported count is divided by the same ratio, so the latest equals the listed count and the reported trend is kept.
    A domestic filer, or facts without a share count, are returned unchanged.
    """
    if not facts.shares_outstanding or not is_foreign_issuer(facts):
        return facts
    latest = facts.shares_outstanding[-1]
    if listed is None or listed <= 0:
        return facts.model_copy(update={"notes": facts.notes + [
            "this company files as a foreign issuer (20-F or 40-F): the share count is in ordinary shares, and it could not be checked "
            "whether the US listing is a depositary receipt for several shares"]})
    ratio = latest.value / listed
    if ratio < ADR_MIN_RATIO:
        return facts
    scaled = [p.model_copy(update={"value": (p.value / ratio).quantize(Decimal(1)), "concept": f"{p.concept} / {ratio:.2f} (listed shares)"})
              for p in facts.shares_outstanding]  # the concept says the value is no longer the reported one
    note = (f"the US listing is a depositary receipt: {source} counts {listed:f} listed shares against {latest.value:f} ordinary shares "
            f"as of {latest.period_end} ({ratio:.2f} ordinary shares each); the share counts are divided by that ratio")
    return facts.model_copy(update={"shares_outstanding": scaled, "notes": facts.notes + [note]})


def share_series(taxonomy: Mapping[str, Any], concept: str = COVER_SHARES[1], *, prefix: str = "dei:") -> list[MetricPoint]:
    """Point-in-time share counts of one concept, one per date, ascending. The default is the cover-page count."""
    by_end: dict[date, MetricPoint] = {}
    for row in _facts_for(taxonomy, concept, "shares"):
        form = row.get("form")
        end, filed = _parse_date(row.get("end")), _parse_date(row.get("filed"))
        value = _parse_value(row.get("val"))
        accession = row.get("accn")
        if form not in SHARE_FORMS or None in (end, filed, value) or not isinstance(accession, str) or value <= 0:
            continue
        point = MetricPoint(
            period_end=end, value=value, unit="shares", concept=prefix + concept, form=form,
            accession=accession, filed=filed,
            fiscal_year=row.get("fy") if isinstance(row.get("fy"), int) else None,
            fiscal_period=row.get("fp") if isinstance(row.get("fp"), str) else None,
        )
        current = by_end.get(end)
        if current is None or (point.filed, point.accession) > (current.filed, current.accession):
            by_end[end] = point
    return [by_end[k] for k in sorted(by_end)]


class SecCompanyFactsProvider(Provider):
    provider_id = "sec_xbrl_companyfacts"
    display_name = "SEC XBRL company facts"
    capabilities = ("annual_revenue", "annual_net_income", "shares_outstanding")
    limitations = (
        "reported values as tagged by the filer; no split, segment or currency adjustment",
        "annual values from 10-K, 20-F and 40-F filings only; quarterly and 6-K interim values are not used",
        "USD values only; a filer that reports in another currency has no annual values here",
        "multi-class share counts are summed only when the filer reports a single total",
        "the share count of a foreign filer is in ordinary shares until in_listed_shares restates it with the listed count of the quote source",
    )

    def __init__(self, client: JsonFetcher, resolver: Optional[SecFilingProvider] = None):
        self.client = client
        self.resolver = resolver or SecFilingProvider(client)

    def fetch_facts(self, ticker: str) -> ReportedFacts:
        cik, title = self.resolver.resolve_cik(ticker)
        fetched = self.client.get_json(COMPANYFACTS_URL.format(cik=cik))
        return self.parse(ticker, cik, title, fetched)

    def parse(self, ticker: str, cik: str, title: Optional[str], fetched: FetchedJson) -> ReportedFacts:
        url = fetched.url
        payload = fetched.payload
        if not isinstance(payload, Mapping):
            raise ProviderParseError("parse_error", "companyfacts: expected a JSON object", url=url)
        facts = payload.get("facts")
        if not isinstance(facts, Mapping):
            raise ProviderParseError("parse_error", "companyfacts.facts: expected an object", url=url)
        taxonomies = {name: facts.get(name) if isinstance(facts.get(name), Mapping) else {} for name in ("us-gaap", "ifrs-full", "dei")}
        gaap, ifrs, dei = taxonomies["us-gaap"], taxonomies["ifrs-full"], taxonomies["dei"]
        if not gaap and not ifrs and not dei:
            raise ProviderError("no_xbrl_facts", f"SEC company facts for CIK {cik} contain no us-gaap, ifrs-full or dei facts", url=url)

        def annual(us: Sequence[str], international: Sequence[str]) -> list[MetricPoint]:
            """The us-gaap series, or the ifrs-full one for a filer that reports under IFRS."""
            return annual_series(gaap, us) or annual_series(ifrs, international, prefix="ifrs-full:")

        revenue = annual(REVENUE_CONCEPTS, IFRS_REVENUE_CONCEPTS)
        net_income = annual(NET_INCOME_CONCEPTS, IFRS_NET_INCOME_CONCEPTS)
        notes: list[str] = []
        for series, what, us, international in ((revenue, "revenue", REVENUE_CONCEPTS, IFRS_REVENUE_CONCEPTS),
                                                (net_income, "net income", NET_INCOME_CONCEPTS, IFRS_NET_INCOME_CONCEPTS)):
            if series:
                continue
            other = sorted({*reported_currencies(gaap, us), *reported_currencies(ifrs, international)})
            if other:
                notes.append(f"annual {what} is reported in {', '.join(other)} and not in USD; no currency conversion is applied, so it is not used")
            else:
                notes.append(f"no annual {what} found under " + ", ".join(us))

        shares = share_series(dei)
        annual_ends = [s[-1].period_end for s in (revenue, net_income) if s]
        newest = max(annual_ends) if annual_ends else fetched.retrieved_at.date()
        for name, concept in BALANCE_SHEET_SHARES:
            counted = share_series(taxonomies[name], concept, prefix=f"{name}:")
            if not counted:
                continue
            if not shares:
                if (newest - counted[-1].period_end).days > SHARE_MAX_AGE_DAYS:  # a tag the filer stopped using years ago is not today's count
                    notes.append(f"the only share count is the balance-sheet count as of {counted[-1].period_end} ({name}:{concept}), too old to use")
                    continue
                shares = counted
                notes.append(f"no cover-page share count; shares outstanding are the balance-sheet count ({name}:{concept})")
            else:
                cover, sheet = shares[-1], next((p for p in counted if p.period_end == shares[-1].period_end), None)
                if sheet is not None and _far(cover.value, sheet.value):
                    # one of the two is a filing error; the one that continues the earlier cover-page counts is kept
                    use_sheet = len(shares) > 1 and _far(cover.value, shares[-2].value) and not _far(sheet.value, shares[-2].value)
                    if use_sheet:
                        shares = shares[:-1] + [sheet]
                    notes.append(f"the cover-page share count for {cover.period_end} ({cover.value:f}) is far from the balance-sheet count "
                                 f"of the same day ({sheet.value:f}); the {'balance-sheet' if use_sheet else 'cover-page'} count is used")
            break
        if not shares and not any("too old to use" in n for n in notes):
            notes.append("no cover-page shares outstanding (dei:EntityCommonStockSharesOutstanding) found")
        concepts_used = sorted({p.concept for p in revenue})
        if len(concepts_used) > 1:
            notes.append("revenue series combines concepts: " + ", ".join(concepts_used))
        name = payload.get("entityName") if isinstance(payload.get("entityName"), str) else title
        return ReportedFacts(
            provider_id=self.provider_id, ticker=ticker.strip().upper(), cik=cik, company_name=name,
            revenue=revenue, net_income=net_income, shares_outstanding=shares,
            operating_cash_flow=annual(OPERATING_CASH_FLOW_CONCEPTS, IFRS_OPERATING_CASH_FLOW_CONCEPTS),
            capital_expenditure=annual(CAPITAL_EXPENDITURE_CONCEPTS, IFRS_CAPITAL_EXPENDITURE_CONCEPTS),
            research_development=annual(RESEARCH_DEVELOPMENT_CONCEPTS, IFRS_RESEARCH_DEVELOPMENT_CONCEPTS),
            share_based_compensation=annual(SHARE_BASED_COMPENSATION_CONCEPTS, IFRS_SHARE_BASED_COMPENSATION_CONCEPTS),
            source_url=url, retrieved_at=fetched.retrieved_at, source_captured_at=fetched.source_captured_at,
            data_mode=fetched.data_mode, notes=notes,
        )
