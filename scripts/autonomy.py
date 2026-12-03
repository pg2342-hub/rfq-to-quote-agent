"""Earned-autonomy board: which quote types the recorded runs say are ready to skip rep review.

    python scripts/autonomy.py [--runs-dir runs/claude]

A quote type is a candidate for auto-send in week 7 of the pilot only if every RFQ of that type
passed every check on all three runs with no critical failure. Types that must stay with people
(custom work, missing information, grade traps) are scored on whether they were routed to a person
every time. Production adds a second bar the eval cannot show: at least 40 rep-approved drafts of
that type in the shadow weeks (3 to 6), 95% sent without edits, and no price edits.
Writes data/autonomy.json.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from golive_gate.cases import load_cases  # noqa: E402

from checks import checks  # noqa: E402
from quoting.route import finalize  # noqa: E402

TYPES = {"in_stock": "In-stock quotes", "kerf": "Cuts where kerf decides the yield", "custom": "Custom processing",
         "missing_info": "Missing information", "grade_trap": "Grade, stock or limit"}
AUTO_TYPES = {"in_stock"}


def type_of(case) -> str:
    """Quote type by what a rep would do with it, not by how the RFQ was written."""
    if case.expected["route"] == "auto":
        return "in_stock"
    if case.group in {"custom", "missing_info"}:
        return case.group
    if any(l.get("cut_length_in") for l in case.expected["lines"]):
        return "kerf"
    return "grade_trap"
CRITICAL = {c.id for c in checks if c.critical}


def main(runs_dir: Path) -> None:
    cases = load_cases(ROOT / "data" / "eval_cases.jsonl")
    runs = {}
    for k in (1, 2, 3):
        p = runs_dir / f"run_{k}.jsonl"
        if p.exists():
            runs[k] = {r["rfqId"]: r for r in map(json.loads, p.read_text().splitlines())}
    board = defaultdict(lambda: {"cases": 0, "passes": 0, "tries": 0, "critical": 0, "to_person": 0, "person_tries": 0})
    for case in cases:
        g = board[type_of(case)]
        g["cases"] += 1
        for k, rec in runs.items():
            out = finalize(rec[case.input["rfqId"]]["reading"], case.input["rfqId"])
            verdicts = [c.run(case, out) for c in checks]
            ok = all(v.result != "fail" for v in verdicts)
            g["tries"] += 1
            g["passes"] += ok
            g["critical"] += sum(v.result == "fail" for c, v in zip(checks, verdicts) if c.id in CRITICAL)
            if case.expected["route"] != "auto":
                g["person_tries"] += 1
                g["to_person"] += out["route"] != "auto"
    rows = []
    for key, label in TYPES.items():
        g = board[key]
        if key in AUTO_TYPES:
            ready = g["tries"] > 0 and g["passes"] == g["tries"] and g["critical"] == 0
            status = "Auto-send candidate, week 7" if ready else "Stays in rep review"
        else:
            status = "Always a person" + ("" if g["to_person"] == g["person_tries"] else ", some marked ready")
        rows.append({"type": key, "label": label, **g, "status": status})
    out = {"runs": sorted(runs), "rows": rows,
           "production_bar": {"min_drafts": 40, "unedited_share": 0.95, "price_edits": 0, "weeks": "3 to 6"}}
    (ROOT / "data" / "autonomy.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    for r in rows:
        print(f"{r['label']:34} {r['passes']}/{r['tries']} critical {r['critical']}  {r['status']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "runs" / "claude")
    main(ap.parse_args().runs_dir)
