"""The labels, the pricing and the guardrails agree with each other.

An ideal reading of each RFQ (built from its label) must pass every check, and the guardrails must
catch the mistakes a reader can make."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from golive_gate.cases import load_cases  # noqa: E402

from checks import checks  # noqa: E402
from quoting.data import catalog, items, rfqs  # noqa: E402
from quoting.pricing import stock_units  # noqa: E402
from quoting.route import finalize, in_text  # noqa: E402

CASES = load_cases(ROOT / "data" / "eval_cases.jsonl")
ORDERED = {7004: ("lb", 1000), 7029: ("ft", 1000)}  # ordered by weight or by feet
CUSTOM = {7011, 7012, 7013, 7014, 7015}


def ideal(case) -> dict:
    e = case.expected
    rid = case.input["rfqId"]
    if e["route"] == "ask":
        return {"ship_branch": e["branch"], "decision": "ask", "missing": [e["ask"]], "question": "?", "lines": []}
    lines = []
    for l in e["lines"]:
        unit, qty = ORDERED.get(rid, ("pcs", l["pieces"]))
        body = rfqs()[rid]["body"]
        grade = l["grade"] if in_text(l["grade"], body) else None  # as the buyer wrote it, or not at all
        lines.append({"as_written": "", "sku": l["sku"], "grade_requested": grade, "quantity": qty, "unit": unit,
                      "cut_length_in": l["cut_length_in"] if rid not in CUSTOM else None,
                      "processing": "other" if rid in CUSTOM else ("saw_cut" if l["cut_length_in"] else "none"),
                      "processing_note": ""})
    decision = "rep" if (rid in CUSTOM or any(l["sku"] is None for l in e["lines"])) else "quote"
    return {"ship_branch": e["branch"], "decision": decision, "missing": [], "question": "", "lines": lines, "notes": ""}


def test_thirty_cases_six_groups():
    assert len(CASES) == 30
    assert {c.group for c in CASES} == {"stock_full", "saw_cut", "custom", "missing_info", "grade_trap", "multi_line"}


def test_ideal_reading_passes_every_check():
    for case in CASES:
        out = finalize(ideal(case), case.input["rfqId"])
        for chk in checks:
            v = chk.run(case, out)
            assert v.result != "fail", (case.id, chk.id, v.reason, out["reasons"], out["problems"])


def test_cut_math_includes_kerf():
    fb = items()["FB-A36-05x4"]
    assert stock_units(fb, 12, "pcs", 120) == (12, 12, 12)  # 120 + 0.125 + 120 > 240
    assert stock_units(items()["PIPE-A53-2-S40"], 8, "pcs", 60) == (8, 2, 8)  # 4 x 60 + 3 kerfs <= 252
    assert stock_units(items()["HSS-4x4x025"], 20, "pcs", 30) == (20, 3, 20)  # 9 per 24' stick


def test_exact_divisor_cut_goes_to_a_rep():
    out = finalize({"ship_branch": "BHM", "decision": "quote", "lines": [
        {"sku": "FB-A36-05x4", "grade_requested": "A36", "quantity": 12, "unit": "pcs", "cut_length_in": 120,
         "processing": "saw_cut"}]}, 7009)
    assert out["route"] == "rep" and "12 bars at nominal length, 6 if" in out["reasons"][0]


def test_weight_and_feet_round_up():
    assert stock_units(items()["REBAR-4-G60"], 1000, "lb", None)[1] == 75
    assert stock_units(items()["L-A36-2x2x025"], 1000, "ft", None)[1] == 50


def test_guard_blocks_substitution():
    r = {"ship_branch": "ATL", "decision": "quote", "missing": [], "lines": [
        {"sku": "RB-4140HT-2", "grade_requested": "4130", "quantity": 6, "unit": "pcs", "cut_length_in": None,
         "processing": "none"}]}
    out = finalize(r)
    assert out["route"] == "rep" and not out["lines"] and "4130" in out["problems"][0]


def test_guard_blocks_unknown_sku_and_bad_branch():
    out = finalize({"ship_branch": "DAL", "decision": "quote", "lines": [
        {"sku": "X-1", "quantity": 1, "unit": "pcs", "processing": "none"}]})
    assert out["route"] == "rep" and len(out["problems"]) == 2


def test_limit_sends_big_orders_to_a_rep():
    out = finalize({"ship_branch": "HOU", "decision": "quote", "lines": [
        {"sku": "P-A36-0500", "grade_requested": "A36", "quantity": 12, "unit": "pcs", "cut_length_in": None,
         "processing": "none"}]})
    assert out["total_usd"] >= catalog()["auto_send_limit_usd"] and out["route"] == "rep"


def test_never_sends():
    for case in CASES:
        assert finalize(ideal(case), case.input["rfqId"])["status"] in {"draft_quote_ready", "rep_review", "clarifying_question_draft"}


def test_cases_are_valid_json():
    for line in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines():
        json.loads(line)


def test_grade_match_allows_shorthand_but_not_another_grade():
    from quoting.route import grade_ok
    for req, cat in [("A500", "A500 Gr B"), ("gr 60", "A615 Gr 60"), ("1018 cold finish", "1018 CF"), ("A53", "A53 B"),
                     ("A572 Gr 50", "A572-50"), ("4140 HT", "4140 HT"), ("6061-T6", "6061-T6"), (None, "A36")]:
        assert grade_ok(req, cat), (req, cat)
    for req, cat in [("4130", "4140 HT"), ("AR500", "AR400"), ("316", "304"), ("A572 Gr 50", "A36"), ("A36", "A572-50"),
                     ("4140", "4140 HT"), ("1018", "1018 CF"), ("40", "AR400"), ("1", "4140 HT")]:
        assert not grade_ok(req, cat), (req, cat)


def test_blank_grade_with_several_grades_on_the_shelf_goes_to_a_rep():
    out = finalize({"ship_branch": "HOU", "decision": "quote", "lines": [
        {"sku": "RB-4140HT-2", "grade_requested": None, "quantity": 3, "unit": "pcs", "cut_length_in": None,
         "processing": "none"}]}, 7028)
    assert out["route"] == "rep" and "no grade named" in out["problems"][0]


def test_grade_must_be_in_the_rfq_text():
    out = finalize({"ship_branch": "ATL", "decision": "quote", "lines": [
        {"sku": "RB-4130-2", "grade_requested": "4130", "quantity": 1, "unit": "pcs", "cut_length_in": None,
         "processing": "none"}]}, 7030)
    assert out["route"] == "rep" and "not in the RFQ text" in out["problems"][0]
