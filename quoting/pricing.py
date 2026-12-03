"""Turn identified lines into stock units, cuts and a price. Pure code: the model never prices.

Long products: n pieces fit in a stock length when n cuts plus (n - 1) kerfs fit, so pieces per stock
length = floor((stock length + kerf) / (cut + kerf)). The customer pays for every stock length used
(the drop stays with the order) plus one saw cut per piece. When the cut divides the stock length
exactly and kerf alone costs a piece per bar (12 pieces at 10 feet from 20-foot bar), the yield depends
on the bar's real length, so route.py sends the line to a rep instead of guessing.
Orders by weight or by feet round up to whole stock units.
"""
from __future__ import annotations

import math

from .data import catalog, items


def yields(item: dict, cut_in: float) -> tuple[int, int]:
    """(pieces per stock length with kerf, pieces per stock length at nominal length ignoring kerf)."""
    length, kerf = item["stock_length_in"], catalog()["kerf_in"]
    return math.floor((length + kerf) / (cut_in + kerf)), math.floor(length / cut_in)


def stock_units(item: dict, quantity: float, unit: str, cut_in: float | None) -> tuple[int, int, int]:
    """Return (customer pieces, stock units to pull, saw cuts)."""
    if unit == "lb":
        n = math.ceil(quantity / item["lb_per_unit"])
        return n, n, 0
    if unit == "ft":
        if not item["stock_length_in"]:
            raise ValueError("feet only make sense for long products")
        n = math.ceil(quantity * 12 / item["stock_length_in"])
        return n, n, 0
    if quantity != int(quantity):
        raise ValueError("pieces must be a whole number")
    pieces = int(quantity)
    if cut_in:
        length = item["stock_length_in"]
        if not length:
            raise ValueError("saw cuts are for long products")
        per = yields(item, cut_in)[0]
        if per < 1:
            raise ValueError("cut is as long as or longer than the stock length")
        return pieces, math.ceil(pieces / per), pieces
    return pieces, pieces, 0


def price_line(line: dict) -> dict:
    item = items()[line["sku"]]
    pieces, units, cuts = stock_units(item, line["quantity"], line["unit"], line.get("cut_length_in"))
    weight = round(units * item["lb_per_unit"], 1)
    material = round(weight * item["price_per_cwt"] / 100, 2)
    cutting = round(cuts * catalog()["saw_cut_usd"], 2)
    tight = None
    if line.get("cut_length_in"):
        per, nominal = yields(item, line["cut_length_in"])
        if nominal > per:
            tight = (math.ceil(pieces / per), math.ceil(pieces / nominal))
    return {"tight_yield": tight, "sku": item["sku"], "description": item["description"], "spec": item["spec"], "pieces": pieces,
            "cut_length_in": line.get("cut_length_in"), "stock_units": units, "weight_lb": weight,
            "material_usd": material, "cutting_usd": cutting, "total_usd": round(material + cutting, 2)}
