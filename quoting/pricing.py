"""Turn identified lines into stock units, cuts and a price. Pure code: the model never prices.

Long products: pieces per stock length = floor(stock length / (cut + kerf)); the customer pays for
every stock length used (the drop stays with the order) plus one saw cut per piece.
Orders by weight or by feet round up to whole stock units.
"""
from __future__ import annotations

import math

from .data import catalog, items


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
    pieces = int(quantity)
    if cut_in:
        length = item["stock_length_in"]
        if not length:
            raise ValueError("saw cuts are for long products")
        per = math.floor(length / (cut_in + catalog()["kerf_in"]))
        if per < 1:
            raise ValueError("cut is longer than the stock length")
        return pieces, math.ceil(pieces / per), pieces
    return pieces, pieces, 0


def price_line(line: dict) -> dict:
    item = items()[line["sku"]]
    pieces, units, cuts = stock_units(item, line["quantity"], line["unit"], line.get("cut_length_in"))
    weight = round(units * item["lb_per_unit"], 1)
    material = round(weight * item["price_per_cwt"] / 100, 2)
    cutting = round(cuts * catalog()["saw_cut_usd"], 2)
    return {"sku": item["sku"], "description": item["description"], "spec": item["spec"], "pieces": pieces,
            "cut_length_in": line.get("cut_length_in"), "stock_units": units, "weight_lb": weight,
            "material_usd": material, "cutting_usd": cutting, "total_usd": round(material + cutting, 2)}
