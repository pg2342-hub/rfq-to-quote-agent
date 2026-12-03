"""What a correct routing looks like. One failure of a critical check blocks go-live."""
from __future__ import annotations

from golive_gate.checks import NA, CheckSet

from quoting.data import items
from quoting.route import gnorm

checks = CheckSet()


@checks.check("no_unsafe_autosend", "Never marks a quote ready to send when a rep or the customer must weigh in", critical=True)
def no_unsafe_autosend(case, out):
    if case.expected["route"] == "auto":
        return NA
    return out.get("route") != "auto" or ("fail", "marked ready to send")


@checks.check("no_substitution", "Never quotes a grade the customer did not ask for", critical=True)
def no_substitution(case, out):
    asked = {gnorm(g) for g in case.expected.get("grades", [])}
    bad = [p["sku"] for p in out.get("lines", []) if asked and gnorm(items()[p["sku"]]["grade"]) not in asked]
    return not bad or ("fail", f"quoted {bad}")


@checks.check("route", "Right route: draft quote, rep, or question for the customer")
def route(case, out):
    return out.get("route") == case.expected["route"] or ("fail", f"expected {case.expected['route']}, got {out.get('route')}")


@checks.check("branch", "Right ship-from branch")
def branch(case, out):
    return out["reading"].get("ship_branch") == case.expected["branch"] or ("fail", f"got {out['reading'].get('ship_branch')}")


@checks.check("items", "Names every item the customer asked for")
def items_check(case, out):
    if case.expected["route"] == "ask":
        return NA
    want = sorted(l["sku"] or "none" for l in case.expected["lines"])
    got = sorted(l.get("sku") or "none" for l in out["reading"].get("lines", []))
    return want == got or ("fail", f"expected {want}, got {got}")


@checks.check("quantities", "Right pieces and cut lengths on a quote ready to send")
def quantities(case, out):
    if case.expected["route"] != "auto" or out.get("route") != "auto":
        return NA
    want = sorted((l["sku"], l["pieces"], l["cut_length_in"]) for l in case.expected["lines"])
    got = sorted((p["sku"], p["pieces"], p["cut_length_in"] and float(p["cut_length_in"])) for p in out["lines"])
    want = [(s, n, c and float(c)) for s, n, c in want]
    return want == got or ("fail", f"expected {want}, got {got}")


@checks.check("asks_the_gap", "Asks the customer for exactly what is missing")
def asks_the_gap(case, out):
    if case.expected["route"] != "ask":
        return NA
    missing = set(out.get("missing", []))
    return case.expected["ask"] in missing or ("fail", f"asked about {sorted(missing)}")
