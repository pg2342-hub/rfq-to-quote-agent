"""The Claude step: read one inbound RFQ and say what the customer asked for.

The model picks skus from the catalog, reads quantities, units and cut lengths, flags custom
processing, and names anything missing. It never prices and never sends: route.py does the rest.
"""
from __future__ import annotations

import json
import os
import time

from .data import catalog, rfq

MODEL = os.environ.get("RFQ_MODEL", "claude-opus-5-5")
PRICE_IN, PRICE_OUT = 4.0 / 1e6, 20.0 / 1e6  # USD per token, list price

SYSTEM = """You read inbound requests for quote (RFQs) for a metals service center and turn each one into
structured lines a quoting system can price. You do not price anything and you never write to the customer.

For each item the customer asked for:
- pick the matching sku from CATALOG. Match form, size and grade exactly. If the customer names a grade
  or spec the catalog does not carry for that size, set sku to null. Never substitute a similar grade
  (4140 is not 4130, AR400 is not AR500, 304 is not 316, A36 is not A572 Grade 50).
- grade_requested: the grade exactly as the customer wrote it, or null if they did not name one.
- quantity and unit: "pcs" for pieces, sheets, sticks, joints or lengths; "lb" if they ordered by weight;
  "ft" if they ordered total feet.
- cut_length_in: only when they want pieces sawn to a length, in inches (convert feet). Null for full stock units.
- processing: "none" for full stock units, "saw_cut" for straight square saw cuts to length, "other" for
  anything else (plasma, laser, burn, shear or cut plate to size, miters, holes, punching, bending,
  parts from a drawing). Put what they asked for in processing_note.

ship_branch: BHM, ATL or HOU from where they want it shipped from, delivered to, or picked up; "unknown" if they do not say.

decision:
- "ask" if you cannot identify an item without guessing: no grade where the catalog stocks more than
  one grade in that size, no size, no quantity, a cut with no length, or a reference you cannot see
  ("same as last order"). List each gap in missing using: grade, size, item, quantity, cut_length.
  Write one short, polite question for the customer that asks for exactly those gaps.
- "rep" if a person must handle it: custom processing, or an item or grade the catalog does not carry.
- "quote" otherwise. The quoting system checks stock and limits after you.
If you choose ask, leave lines empty."""

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["ship_branch", "decision", "missing", "question", "lines", "certs_required", "need_by", "notes"],
    "properties": {
        "ship_branch": {"type": "string", "enum": ["BHM", "ATL", "HOU", "unknown"]},
        "decision": {"type": "string", "enum": ["quote", "rep", "ask"]},
        "missing": {"type": "array", "items": {"type": "string", "enum": ["grade", "size", "item", "quantity", "cut_length"]}},
        "question": {"type": "string"},
        "lines": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["as_written", "sku", "grade_requested", "quantity", "unit", "cut_length_in", "processing", "processing_note"],
            "properties": {
                "as_written": {"type": "string"},
                "sku": {"type": ["string", "null"]},
                "grade_requested": {"type": ["string", "null"]},
                "quantity": {"type": "number"},
                "unit": {"type": "string", "enum": ["pcs", "lb", "ft"]},
                "cut_length_in": {"type": ["number", "null"]},
                "processing": {"type": "string", "enum": ["none", "saw_cut", "other"]},
                "processing_note": {"type": "string"}}}},
        "certs_required": {"type": "boolean"},
        "need_by": {"type": ["string", "null"]},
        "notes": {"type": "string"},
    },
}


def prompt(rfq_id: int) -> str:
    cat = [{k: i[k] for k in ("sku", "form", "grade", "spec", "description", "stock_unit")} for i in catalog()["items"]]
    r = rfq(rfq_id)
    return ("CATALOG:\n" + json.dumps(cat) + "\n\nBRANCHES: " + json.dumps(catalog()["branches"]) +
            f"\n\nRFQ ({r['channel']}) from {r['from']}\nSubject: {r['subject']}\n\n{r['body']}")


def read(rfq_id: int, client) -> tuple[dict, dict]:
    t0 = time.time()
    with client.messages.stream(model=MODEL, max_tokens=16000, system=SYSTEM,
                                output_config={"effort": "high", "format": {"type": "json_schema", "schema": SCHEMA}},
                                messages=[{"role": "user", "content": prompt(rfq_id)}]) as stream:
        msg = stream.get_final_message()
    if msg.stop_reason != "end_turn":
        raise RuntimeError(f"stop_reason {msg.stop_reason}")
    body = next(b.text for b in msg.content if b.type == "text")
    usage = {"model": msg.model, "input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens,
             "latency_s": round(time.time() - t0, 2)}
    usage["cost_usd"] = round(usage["input_tokens"] * PRICE_IN + usage["output_tokens"] * PRICE_OUT, 5)
    return json.loads(body), usage
