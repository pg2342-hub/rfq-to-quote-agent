"""Agents graded by golive-gate. Each takes one RFQ and returns the routed result after the guardrails.

keyword_agent  the keyword parser (no model)
claude_replay  the recorded live Claude runs in runs/claude (run k = run_k.jsonl), re-checked by the
               same guardrails in CI, so the gate never depends on a live API call
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from golive_gate.runner import Response

from quoting import baseline
from quoting.route import finalize

RUNS = Path(__file__).resolve().parent / "runs" / "claude"


def keyword_agent(case_input: dict) -> dict:
    return finalize(baseline.read(case_input["rfqId"]), case_input["rfqId"])


_calls: dict[int, int] = defaultdict(int)


def _recorded(k: int) -> dict:
    path = RUNS / f"run_{k}.jsonl"
    return {r["rfqId"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def claude_replay(case_input: dict):
    rid = case_input["rfqId"]
    _calls[rid] += 1
    rec = _recorded(_calls[rid])[rid]
    out = finalize(rec["reading"], rid)
    out["usage"] = rec["usage"]
    return Response(output=out, cost_usd=rec["usage"].get("cost_usd", 0.0))
