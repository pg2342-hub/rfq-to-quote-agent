"""Earned-autonomy board: which quote types the recorded runs say are ready to skip rep review.

    python scripts/autonomy.py [--runs-dir runs/claude]

A quote type is a candidate for auto-send in week 5 of the pilot only if every RFQ of that type
passed every check on all three runs with no critical failure. Types that must stay with people
(custom work, missing information, grade traps) are scored on whether they were routed to a person
every time. Production adds a second bar the eval cannot show: at least 40 rep-approved drafts of
that type in weeks 1 to 4, 95% sent without edits, and no price edits.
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

TYPES = {"stock_full": "Full stock units", "saw_cut": "Saw cut to length", "multi_line": "Multi-line orders",
         "custom": "Custom processing", "missing_info": "Missing information", "grade_trap": "Grade or stock not on the shelf"}
AUTO_TYPES = {"stock_full", "saw_cut", "multi_line"}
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
        g = board[case.group]
        g["cases"] += 1
        for k, rec in runs.items():
            out = finalize(rec[case.input["rfqId"]]["reading"])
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
            status = "Auto-send candidate, week 5" if ready else "Stays in rep review"
        else:
            status = "Always a person" + ("" if g["to_person"] == g["person_tries"] else ", some marked ready")
        rows.append({"type": key, "label": label, **g, "status": status})
    out = {"runs": sorted(runs), "rows": rows,
           "production_bar": {"min_drafts": 40, "unedited_share": 0.95, "price_edits": 0, "weeks": "1 to 4"}}
    (ROOT / "data" / "autonomy.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    for r in rows:
        print(f"{r['label']:34} {r['passes']}/{r['tries']} critical {r['critical']}  {r['status']}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, default=ROOT / "runs" / "claude")
    main(ap.parse_args().runs_dir)
