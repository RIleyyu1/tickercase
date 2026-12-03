"""The consolidated traceability table (docs/traceability.md, Lab Manual 13.6.1) names only what exists, and leaves no file out."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _builder():
    spec = importlib.util.spec_from_file_location("build_traceability", ROOT / "scripts" / "build_traceability.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_module_symbol_and_test_named_in_the_table_exists_and_no_source_file_traces_to_nothing():
    assert _builder().problems() == []


def test_every_requirement_names_a_module_and_the_written_table_is_the_built_one():
    b = _builder()
    reqs = b.rows(b.REQS)
    assert len(reqs) >= 83 and all(b.parts(r["modules"]) for r in reqs)
    assert {r["req_type"] for r in reqs} == {"SFR", "NFR", "SS", "CR"}
    assert (ROOT / "docs" / "traceability.md").read_text(encoding="utf-8") == b.build(), "run python scripts/build_traceability.py"
