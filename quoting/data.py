"""Catalog and RFQ loaders."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@lru_cache
def catalog() -> dict:
    return json.loads((ROOT / "data" / "catalog.json").read_text(encoding="utf-8"))


@lru_cache
def items() -> dict:
    return {i["sku"]: i for i in catalog()["items"]}


@lru_cache
def rfqs() -> dict:
    return {r["rfqId"]: r for r in json.loads((ROOT / "data" / "rfqs.json").read_text(encoding="utf-8"))}


def rfq(rfq_id: int) -> dict:
    return rfqs()[rfq_id]
