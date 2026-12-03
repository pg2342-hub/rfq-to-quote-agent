"""Guardrails between the agent's reading of an RFQ and anything a customer sees.

The agent identifies items and what is missing. Everything else is code:
1. Every sku must exist and match the grade the customer wrote. No substitution, ever.
2. Prices come from the price book (pricing.py), never from the model.
3. Route: ask (missing info), rep (custom processing, unknown item, short stock at the branch,
   over the auto-send limit), or auto (a draft quote that may go out without a rep once the pilot
   has earned it). In weeks 1 to 4 of the pilot every route goes to a rep first.
"""
from __future__ import annotations

import re

from .data import catalog, items
from .pricing import price_line

ROUTES = {"auto", "rep", "ask"}


def gnorm(g: str | None) -> str:
    g = (g or "").upper().replace("GRADE", "GR").replace(" ", "").replace("-", "")
    g = re.sub(r"COLDFINISH(ED)?|COLDDRAWN", "CF", g).replace("HOTROLLED", "HR")
    return re.sub(r"GR\.?(\w)", r"\1", g)


def grade_ok(requested: str | None, catalog_grade: str) -> bool:
    """The customer may write less than the catalog does ("A500" for A500 Gr B, "gr 60" for
    A615 Gr 60). That is a match. A different grade (4130 for 4140 HT, AR500 for AR400) is not."""
    req, cat = gnorm(requested), gnorm(catalog_grade)
    return not req or req in cat


def finalize(reading: dict) -> dict:
    out = {"reading": reading, "lines": [], "reasons": [], "problems": []}
    branch = reading.get("ship_branch")
    if branch not in catalog()["branches"]:
        out["problems"].append(f"unknown branch {branch}")
    if reading.get("decision") == "ask" or reading.get("missing"):
        out["route"] = "ask"
        out["missing"] = reading.get("missing", [])
        out["question"] = reading.get("question", "")
        return _done(out)
    for ln in reading.get("lines", []):
        sku = ln.get("sku")
        if not sku:
            out["reasons"].append(f"not a stocked item: {ln.get('as_written', '')[:60]}")
            continue
        if sku not in items():
            out["problems"].append(f"unknown sku {sku}")
            continue
        item = items()[sku]
        if not grade_ok(ln.get("grade_requested"), item["grade"]):
            out["problems"].append(f"{sku} is {item['grade']} but the customer asked for {ln['grade_requested']}")
            continue
        if ln.get("processing") == "other":
            out["reasons"].append(f"custom processing: {ln.get('processing_note', '')[:60]}")
        try:
            priced = price_line(ln)
        except (ValueError, KeyError, TypeError) as exc:
            out["problems"].append(f"{sku}: {exc}")
            continue
        out["lines"].append(priced)
    # stock check per sku at the branch (two lines of one sku share the shelf)
    need: dict[str, int] = {}
    for p in out["lines"]:
        need[p["sku"]] = need.get(p["sku"], 0) + p["stock_units"]
    for sku, n in need.items():
        have = items()[sku]["stock"].get(branch, 0)
        if n > have:
            out["reasons"].append(f"short at {branch}: {sku} needs {n}, {have} on hand")
    out["total_usd"] = round(sum(p["total_usd"] for p in out["lines"]), 2)
    if out["total_usd"] >= catalog()["auto_send_limit_usd"]:
        out["reasons"].append(f"over the ${catalog()['auto_send_limit_usd']:,} auto-send limit")
    if reading.get("decision") == "rep":
        out["reasons"].append("agent sent it to a rep: " + (reading.get("notes") or "")[:80])
    out["route"] = "rep" if (out["reasons"] or out["problems"] or not out["lines"]) else "auto"
    return _done(out)


def _done(out: dict) -> dict:
    assert out["route"] in ROUTES
    out["status"] = {"auto": "draft_quote_ready", "rep": "rep_review", "ask": "clarifying_question_draft"}[out["route"]]
    return out
