"""Build docs/traceability.md, the one consolidated traceability table (Lab Manual 13.6.1, Part 1).

    python scripts/build_traceability.py            # writes docs/traceability.md
    python scripts/build_traceability.py --check    # exits 1 when a path, symbol or test named in the table does not exist

Sources, both kept beside the result:
    docs/traceability/requirements.csv   one row for each leaf requirement of the model (need, parents, function,
                                         component, modules, tests, note)
    docs/traceability/modules.csv        one row for each source file (function, component, requirements, tests)

The IDs are those of Innoslate project 650. tests/test_traceability.py runs the checks on every push.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQS = ROOT / "docs" / "traceability" / "requirements.csv"
MODS = ROOT / "docs" / "traceability" / "modules.csv"
TYPES = {"SFR": "System functional requirement", "NFR": "System non-functional requirement", "SS": "System specification (design output)",
         "CR": "Component requirement of C.2"}


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def parts(cell: str) -> list[str]:
    return [p.strip() for p in (cell or "").split(";") if p.strip()]


def source_files() -> list[str]:
    files = [p for p in (ROOT / "src" / "tickercase").rglob("*.py") if p.name != "__init__.py"]
    files += [ROOT / "app.py"] + list((ROOT / "scripts").glob("*.py"))
    return sorted(p.relative_to(ROOT).as_posix() for p in files)


def problems() -> list[str]:
    """Everything in the table that does not exist in the repository, and every file the table does not hold."""
    found: list[str] = []
    reqs, mods = rows(REQS), rows(MODS)
    test_text: dict[str, str] = {}
    for r in reqs:
        if not parts(r["modules"]) and not parts(r["tests"]):
            found.append(f"{r['req_id']}: neither a module nor a test")
        for m in parts(r["modules"]):
            path, _, symbol = m.partition("::")
            file = ROOT / path
            if not file.exists():
                found.append(f"{r['req_id']}: no file {path}")
            elif symbol and file.is_file():
                name = symbol.split(".")[-1]
                if not re.search(rf"\b{re.escape(name)}\b", file.read_text(encoding="utf-8")):
                    found.append(f"{r['req_id']}: no {symbol} in {path}")
        for t in parts(r["tests"]):
            path, _, name = t.partition("::")
            file = ROOT / path
            if not file.is_file():
                found.append(f"{r['req_id']}: no test file {path}")
                continue
            text = test_text.setdefault(path, file.read_text(encoding="utf-8"))
            if name and not re.search(rf"def {re.escape(name)}\b", text):
                found.append(f"{r['req_id']}: no test {name} in {path}")
    listed = {m["module"]: m for m in mods}
    named_by_reqs = {m.partition("::")[0] for r in reqs for m in parts(r["modules"])}
    for path in source_files():
        if path not in listed:
            found.append(f"{path}: not in modules.csv")
            continue
        m = listed[path]
        if not (parts(m["req_ids"]) or path in named_by_reqs or m["component_ids"].startswith("E.1")):
            found.append(f"{path}: traces to no requirement and is not enabling tooling")
    for path in listed:
        if not (ROOT / path).exists():
            found.append(f"modules.csv: no file {path}")
    ids = {r["req_id"] for r in reqs}
    for m in mods:
        for rid in parts(m["req_ids"]):
            if rid not in ids and not re.match(r"SR\.1(\.\d)?$", rid):
                found.append(f"{m['module']}: unknown requirement {rid}")
    return found


def short(path: str) -> str:
    return path.replace("src/tickercase/", "").replace("tests/", "")


def cell(items: list[str], limit: int = 0) -> str:
    items = [f"`{short(i)}`" for i in items]
    return "<br>".join(items) if items else "none"


def build() -> str:
    reqs, mods = rows(REQS), rows(MODS)
    out = ["# Traceability: need, requirement, function, module, test", "",
           "The one consolidated table of TickerCase (Lab Manual Chapter 13). Each row is one leaf requirement of the Innoslate model",
           "(project 650) with the stakeholder need and the stakeholder requirement it comes from, the function and the component it is",
           "allocated to, the module that implements it and the test that checks it. Built by `scripts/build_traceability.py` from the two",
           "files in `docs/traceability/`; `tests/test_traceability.py` fails when a file, a symbol or a test named here does not exist, or",
           "when a source file is in no row.", "",
           "Function A2 Acquire Dated Evidence is traced one level deeper, to its ICOM and its internal flows, in",
           "[traceability-a2.md](traceability-a2.md). Entry points are in [route-table.md](route-table.md).", ""]
    counts = {t: sum(1 for r in reqs if r["req_type"] == t) for t in TYPES}
    no_test = [r["req_id"] for r in reqs if not parts(r["tests"])]
    out += [f"**Counts.** {len(reqs)} requirements: " + ", ".join(f"{counts[t]} {TYPES[t].lower()}s" for t in TYPES) + ". "
            f"Every one names an implementing module. {len(reqs) - len(no_test)} name at least one automated test; the {len(no_test)} without one "
            f"({', '.join(no_test)}) are verified by another method, stated in their note. {len(mods)} source files, each in at least one row "
            "or listed as enabling tooling.", ""]
    for t, title in TYPES.items():
        out += [f"## {title}s", "", "| Requirement | Need | Stakeholder requirement | Function | Component | Module | Test | Note |", "|---|---|---|---|---|---|---|---|"]
        for r in (x for x in reqs if x["req_type"] == t):
            statement = r["statement"].replace("|", "/")
            note = r["note"].replace("|", "/")
            out.append(f"| **{r['req_id']}** {statement} | {', '.join(parts(r['needs']))} | {', '.join(parts(r['stakeholder_reqs']))} | {r['function']} | "
                       f"{r['component']} | {cell(parts(r['modules']))} | {cell(parts(r['tests']))} | {note} |")
        out.append("")
    out += ["## Modules", "",
            "Every source file with the function, the component and the requirements it serves. A file marked E.1 is enabling tooling:",
            "it measures or verifies the product and is no part of it.", "",
            "| Module | What it does | Function | Component | Requirements | Tests | Since |", "|---|---|---|---|---|---|---|"]
    for m in mods:
        out.append(f"| `{m['module']}` | {m['what_it_does'].replace('|', '/')} | {m['function_ids']} | {m['component_ids']} | {', '.join(parts(m['req_ids'])) or 'none of its own'} | "
                   f"{cell(parts(m['tests']))} | {m['version_introduced']} |")
    out += ["", "## Components whose realization differs from their specification", "",
            "Each has a decision record in [decisions/](decisions/README.md) that names the model entities that became stale.", "",
            "| Component or requirement | Difference | Record |", "|---|---|---|",
            "| C.1.2 Input Console Pages, C.6.2 Console Report Pages; SR.1.1.4, SS.1.2, SS.6.2 | The one path is the way in; the console pages are the evidence behind it | 0003 |",
            "| C.4.2 Range Combiner; StR8.2, SR.1.4.3, SS.4.2, SR.1.4.1, SR.1.4.5 | The main number is a weighted index; the range is the spread beside it | 0004 |",
            "| C.4.3 Event Scenario Engine; IF.4.2, SS.2.3 | Events scored by the model move the main number within 5 points | 0005 |",
            "| A4, A2.1 | Three outcomes; four more reported series | 0006 |",
            "| C.2.1 SEC EDGAR Client; SS.2.1 | Annual reports 20-F and 40-F, IFRS figures, depositary shares | 0007 |",
            "| C.2.5, C.3.1, SS.6.1, NFR.8, SR.1.6.3, CR.2.3.2 | Realized in another file or place than the model names | 0008 |",
            "| IF.1.1, IF.1.2 | The page calls the service in process; the REST API is a second way in | 0002 |",
            "| C.2 (A2.1 and A2.2) | Parallel acquisition | 0001 |", ""]
    return "\n".join(out)


if __name__ == "__main__":
    found = problems()
    for p in found:
        print("PROBLEM", p)
    if "--check" in sys.argv:
        sys.exit(1 if found else 0)
    (ROOT / "docs" / "traceability.md").write_text(build(), encoding="utf-8")
    print("wrote docs/traceability.md;", len(found), "problems")
