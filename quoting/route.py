"""Guardrails between the agent's reading of an RFQ and anything a customer sees.

The agent identifies items and what is missing. Everything else is code:
1. Every sku must exist and match the grade the customer wrote. No substitution, ever.
2. Prices come from the price book (pricing.py), never from the model.
3. Route: ask (missing info), rep (custom processing, unknown item, short stock at the branch,
   over the auto-send limit, a cut whose yield depends on the bar's real length), or auto (a draft
   quote that may go out without a rep once the pilot has earned it). In the shadow weeks (3 to 6)
   every route goes to a rep first.
"""
from __future__ import annotations

import re

from .data import catalog, items, rfqs
from .pricing import price_line

ROUTES = {"auto", "rep", "ask"}


FILLER = {"SS", "STAINLESS", "STEEL", "ASTM", "TYPE", "AISI", "SAE"}
CONDITION = {"HT", "CF", "HR", "T6", "ANNEALED", "QT"}  # a buyer counts these as a different product


def tokens(g: str | None) -> set[str]:
    g = (g or "").upper()
    g = re.sub(r"COLD[\s-]*FINISH(ED)?|COLD[\s-]*DRAWN", " CF ", g)
    g = re.sub(r"HOT[\s-]*ROLLED", " HR ", g)
    g = re.sub(r"\bHEAT[\s-]*TREATED\b|Q\s*&\s*T", " HT ", g)
    g = re.sub(r"\bGRADE\b|\bGR\b\.?", " ", g)
    return {t for t in re.split(r"[^A-Z0-9]+", g) if t and t not in FILLER}


def grade_ok(requested: str | None, catalog_grade: str) -> bool:
    """Whole-token match. The buyer may write less than the catalog ("A500" for A500 Gr B,
    "gr 60" for A615 Gr 60), but every token they wrote must be in the catalog grade, and a
    condition the catalog item has (HT, CF) must be one they asked for. 4130 is not 4140 HT,
    AR500 is not AR400, and "40" matches nothing."""
    req, cat = tokens(requested), tokens(catalog_grade)
    if not req:
        return True
    return req <= cat and (cat & CONDITION) <= req


def in_text(requested: str, body: str) -> bool:
    return tokens(requested) <= tokens(body) | {t for t in tokens(body.replace("-", " "))}


def finalize(reading: dict, rfq_id: int | None = None) -> dict:
    out = {"reading": reading, "lines": [], "reasons": [], "problems": []}
    body = rfqs()[rfq_id]["body"] if rfq_id in rfqs() else ""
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
        asked = ln.get("grade_requested")
        if not grade_ok(asked, item["grade"]):
            out["problems"].append(f"{sku} is {item['grade']} but the customer asked for {asked}")
            continue
        if asked and body and not in_text(asked, body):
            out["problems"].append(f"grade {asked} is not in the RFQ text")
            continue
        same_size = {i["grade"] for i in items().values() if i["description"] == item["description"]}
        if not asked and len(same_size) > 1:
            out["problems"].append(f"no grade named and {item['description']} is stocked in {sorted(same_size)}")
            continue
        if ln.get("processing") == "other":
            out["reasons"].append(f"custom processing: {ln.get('processing_note', '')[:60]}")
        try:
            priced = price_line(ln)
        except (ValueError, KeyError, TypeError) as exc:
            out["problems"].append(f"{sku}: {exc}")
            continue
        if priced["tight_yield"]:
            a, b = priced["tight_yield"]
            out["reasons"].append(f"{sku}: cut divides the bar exactly; {a} bars at nominal length, {b} if the bar runs long enough for kerf, rep confirms")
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
