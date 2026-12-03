"""Split a distributor's accounts into pilot and holdout groups that look alike.

    python scripts/holdout.py [accounts.csv]

Input columns: account_id, branch, segment, revenue_12m, rfqs_12m. Without a file it uses
data/accounts_synthetic.csv (120 made-up accounts). Accounts are sorted into strata by branch,
segment and revenue tier, then alternated within each stratum (seeded), roughly 70% pilot and 30%
holdout. Writes data/holdout.json with the assignment and a balance table.
"""
from __future__ import annotations

import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
SYN = ROOT / "data" / "accounts_synthetic.csv"
SEGMENTS = ["fabricator", "OEM", "contractor"]


def make_synthetic() -> None:
    rnd = random.Random(7)
    rows = []
    for i in range(120):
        rev = round(rnd.lognormvariate(12.2, 1.0), -2)
        rows.append({"account_id": f"A{1000 + i}", "branch": rnd.choice(["BHM", "BHM", "ATL", "HOU"]),
                     "segment": rnd.choice(SEGMENTS), "revenue_12m": rev,
                     "rfqs_12m": max(1, int(rev / 9000 + rnd.gauss(0, 3)))})
    with SYN.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def split(rows: list[dict], seed: int = 11, holdout_share: float = 0.3) -> dict:
    revs = sorted(float(r["revenue_12m"]) for r in rows)
    cut1, cut2 = revs[len(revs) // 3], revs[2 * len(revs) // 3]
    strata = defaultdict(list)
    for r in rows:
        v = float(r["revenue_12m"])
        tier = "small" if v < cut1 else "mid" if v < cut2 else "large"
        strata[(r["branch"], r["segment"], tier)].append(r)
    rnd = random.Random(seed)
    assign = {}
    for key in sorted(strata):
        group = strata[key][:]
        rnd.shuffle(group)
        n_hold = round(len(group) * holdout_share)
        for j, r in enumerate(group):
            assign[r["account_id"]] = "holdout" if j < n_hold else "pilot"
    return assign


def balance(rows: list[dict], assign: dict) -> dict:
    out = {}
    for arm in ("pilot", "holdout"):
        rs = [r for r in rows if assign[r["account_id"]] == arm]
        out[arm] = {"accounts": len(rs), "revenue_12m": round(sum(float(r["revenue_12m"]) for r in rs)),
                    "median_revenue": round(median(float(r["revenue_12m"]) for r in rs)),
                    "rfqs_12m": sum(int(r["rfqs_12m"]) for r in rs),
                    "by_branch": {b: sum(r["branch"] == b for r in rs) for b in ("BHM", "ATL", "HOU")},
                    "by_segment": {s: sum(r["segment"] == s for r in rs) for s in SEGMENTS}}
    tot = out["pilot"]["revenue_12m"] + out["holdout"]["revenue_12m"]
    for arm in out:
        out[arm]["revenue_share"] = round(out[arm]["revenue_12m"] / tot, 3)
    return out


def main(path: Path) -> None:
    if path == SYN and not SYN.exists():
        make_synthetic()
    rows = list(csv.DictReader(path.open()))
    assign = split(rows)
    res = {"source": path.name, "synthetic": path == SYN, "assignment": assign, "balance": balance(rows, assign)}
    (ROOT / "data" / "holdout.json").write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    b = res["balance"]
    print(f"pilot {b['pilot']['accounts']} accounts ({b['pilot']['revenue_share']:.0%} of revenue), "
          f"holdout {b['holdout']['accounts']} ({b['holdout']['revenue_share']:.0%})")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else SYN)
