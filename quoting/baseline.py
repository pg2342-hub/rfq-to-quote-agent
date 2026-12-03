"""The keyword parser: the rules a team writes first. Finds sizes and forms with regular expressions,
takes the first catalog item that matches, and always quotes. No model."""
from __future__ import annotations

import re

from .data import catalog, rfq

BRANCH_WORDS = {"BHM": ["birmingham", "bhm"], "ATL": ["atlanta", "atl"], "HOU": ["houston", "hou"]}
FORM_WORDS = [("square tube", ["tube", "hss"]), ("angle", ["angle", "l3x3", "l2x2"]), ("flat bar", ["flat bar"]),
              ("round bar", ["round", " rd"]), ("pipe", ["pipe"]), ("rebar", ["rebar"]), ("beam", ["w8x31"]),
              ("channel", ["channel", "c6x8"]), ("sheet", ["ga", "gauge", "sheet"]), ("plate", ["plate"])]


def _branch(text: str) -> str | None:
    t = text.lower()
    for b, words in BRANCH_WORDS.items():
        if any(w in t for w in words):
            return b
    return None


def read(rfq_id: int) -> dict:
    r = rfq(rfq_id)
    text = r["body"].lower()
    lines = []
    for chunk in re.split(r"\+|, plus|\bplus\b|\n", text):
        form = next((f for f, words in FORM_WORDS if any(w in chunk for w in words)), None)
        if not form:
            continue
        cands = [i for i in catalog()["items"] if i["form"] == form]
        nums = re.findall(r"\d+(?:\.\d+)?", chunk.replace(",", ""))
        # prefer a candidate whose description shares a number with the chunk
        pick = next((i for i in cands if any(n in i["description"] for n in nums[1:3])), cands[0] if cands else None)
        qty = re.search(r"(\d[\d,]*)\s*(pcs|pieces|sheets|sticks|joints|plates|lbs|ft)", chunk)
        q, unit = (float(qty.group(1).replace(",", "")), qty.group(2)) if qty else (1.0, "pcs")
        unit = {"lbs": "lb", "ft": "ft"}.get(unit, "pcs")
        cut = re.search(r"(?:cut(?: to)?|@)\s*(\d+)\s*(\"|in|inches)", chunk)
        lines.append({"as_written": chunk.strip(), "sku": pick["sku"] if pick else None, "grade_requested": None,
                      "quantity": q, "unit": unit, "cut_length_in": float(cut.group(1)) if cut else None,
                      "processing": "saw_cut" if cut else "none", "processing_note": ""})
    return {"ship_branch": _branch(text), "decision": "quote", "missing": [], "question": "", "lines": lines,
            "certs_required": "mtr" in text, "need_by": None, "notes": "keyword parser"}
