"""Write data/catalog.json: a synthetic stock list and price book for a metals service center.

Weights are physical (steel 0.2836 lb/in3, 304/316 stainless 0.289, 6061 aluminum 0.0975; AISC
nominal weights for the W shape, channel, HSS and pipe). Stock counts and prices per cwt are made up.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEEL, SS, AL = 0.2836, 0.289, 0.0975


def plate(t, w=96, l=240, dens=STEEL):
    return round(t * w * l * dens, 1)


def per_ft(lb_ft, ft):
    return round(lb_ft * ft, 1)


# sku, form, grade, spec, description, stock unit, stock length in (long products) or None, lb per stock unit, $/cwt, stock BHM/ATL/HOU, size key
ROWS = [
    ("P-A36-0250", "plate", "A36", "ASTM A36", '1/4" plate 96" x 240"', "sheet", None, plate(0.25), 72, (40, 25, 30), {"thickness": 0.25}),
    ("P-A36-0375", "plate", "A36", "ASTM A36", '3/8" plate 96" x 240"', "sheet", None, plate(0.375), 72, (30, 20, 0), {"thickness": 0.375}),
    ("P-A36-0500", "plate", "A36", "ASTM A36", '1/2" plate 96" x 240"', "sheet", None, plate(0.5), 72, (22, 12, 18), {"thickness": 0.5}),
    ("P-A572-0500", "plate", "A572-50", "ASTM A572 Grade 50", '1/2" plate 96" x 240"', "sheet", None, plate(0.5), 78, (10, 0, 14), {"thickness": 0.5}),
    ("P-A572-0750", "plate", "A572-50", "ASTM A572 Grade 50", '3/4" plate 96" x 240"', "sheet", None, plate(0.75), 78, (6, 0, 8), {"thickness": 0.75}),
    ("P-AR400-0500", "plate", "AR400", "AR400 abrasion resistant", '1/2" plate 96" x 240"', "sheet", None, plate(0.5), 185, (4, 0, 6), {"thickness": 0.5}),
    ("AL-6061-0250", "plate", "6061-T6", "ASTM B209 6061-T6", '1/4" aluminum plate 48" x 144"', "sheet", None, plate(0.25, 48, 144, AL), 420, (12, 6, 4), {"thickness": 0.25}),
    ("S-HR-11GA", "sheet", "A1011 CS", "ASTM A1011 CS Type B", '11 ga (0.1196") hot rolled sheet 48" x 120"', "sheet", None, plate(0.1196, 48, 120), 64, (120, 80, 90), {"gauge": 11}),
    ("S-HR-14GA", "sheet", "A1011 CS", "ASTM A1011 CS Type B", '14 ga (0.0747") hot rolled sheet 48" x 120"', "sheet", None, plate(0.0747, 48, 120), 64, (150, 100, 60), {"gauge": 14}),
    ("S-304-16GA", "sheet", "304", "ASTM A240 304 2B", '16 ga (0.0598") 304 stainless sheet 48" x 120"', "sheet", None, plate(0.0598, 48, 120, SS), 260, (30, 10, 0), {"gauge": 16}),
    ("S-316-16GA", "sheet", "316", "ASTM A240 316 2B", '16 ga (0.0598") 316 stainless sheet 48" x 120"', "sheet", None, plate(0.0598, 48, 120, SS), 340, (0, 0, 8), {"gauge": 16}),
    ("FB-A36-025x2", "flat bar", "A36", "ASTM A36", '1/4" x 2" flat bar, 20\'', "length", 240, per_ft(3.4 * 0.25 * 2, 20), 85, (200, 150, 120), {}),
    ("FB-A36-0375x3", "flat bar", "A36", "ASTM A36", '3/8" x 3" flat bar, 20\'', "length", 240, per_ft(3.4 * 0.375 * 3, 20), 85, (120, 0, 90), {}),
    ("FB-A36-05x4", "flat bar", "A36", "ASTM A36", '1/2" x 4" flat bar, 20\'', "length", 240, per_ft(3.4 * 0.5 * 4, 20), 85, (80, 60, 50), {}),
    ("L-A36-2x2x025", "angle", "A36", "ASTM A36", 'L2 x 2 x 1/4 angle, 20\'', "length", 240, per_ft(3.19, 20), 86, (180, 160, 140), {}),
    ("L-A36-3x3x025", "angle", "A36", "ASTM A36", 'L3 x 3 x 1/4 angle, 20\'', "length", 240, per_ft(4.9, 20), 86, (150, 120, 100), {}),
    ("C-A36-6x8.2", "channel", "A36", "ASTM A36", 'C6 x 8.2 channel, 20\'', "length", 240, per_ft(8.2, 20), 90, (40, 30, 0), {}),
    ("W-A992-8x31", "beam", "A992", "ASTM A992", 'W8 x 31 wide flange beam, 40\'', "length", 480, per_ft(31.0, 40), 92, (20, 0, 25), {}),
    ("HSS-2x2x0188", "square tube", "A500 Gr B", "ASTM A500 Grade B", 'HSS 2 x 2 x 3/16 square tube, 24\'', "length", 288, per_ft(4.32, 24), 88, (160, 140, 120), {}),
    ("HSS-3x3x0188", "square tube", "A500 Gr B", "ASTM A500 Grade B", 'HSS 3 x 3 x 3/16 square tube, 24\'', "length", 288, per_ft(6.87, 24), 88, (90, 80, 0), {}),
    ("HSS-4x4x025", "square tube", "A500 Gr B", "ASTM A500 Grade B", 'HSS 4 x 4 x 1/4 square tube, 24\'', "length", 288, per_ft(12.21, 24), 88, (60, 45, 40), {}),
    ("PIPE-A53-2-S40", "pipe", "A53 B", "ASTM A53 Grade B", '2" schedule 40 pipe, 21\'', "length", 252, per_ft(3.65, 21), 95, (100, 80, 90), {}),
    ("PIPE-A53-4-S40", "pipe", "A53 B", "ASTM A53 Grade B", '4" schedule 40 pipe, 21\'', "length", 252, per_ft(10.79, 21), 95, (40, 30, 35), {}),
    ("RB-1018-1", "round bar", "1018 CF", "1018 cold finished", '1" round bar, 12\'', "length", 144, per_ft(2.673, 12), 110, (120, 100, 80), {}),
    ("RB-1018-2", "round bar", "1018 CF", "1018 cold finished", '2" round bar, 12\'', "length", 144, per_ft(2.673 * 4, 12), 110, (40, 30, 20), {}),
    ("RB-4140HT-2", "round bar", "4140 HT", "4140 quenched and tempered", '2" round bar, 12\'', "length", 144, per_ft(2.673 * 4, 12), 165, (12, 0, 10), {}),
    ("RB-4130-2", "round bar", "4130", "4130 annealed", '2" round bar, 12\'', "length", 144, per_ft(2.673 * 4, 12), 175, (0, 0, 6), {}),
    ("RB-A36-075", "round bar", "A36", "ASTM A36 hot rolled", '3/4" round bar, 20\'', "length", 240, per_ft(2.673 * 0.5625, 20), 82, (200, 150, 150), {}),
    ("REBAR-4-G60", "rebar", "A615 Gr 60", "ASTM A615 Grade 60", '#4 rebar, 20\'', "length", 240, per_ft(0.668, 20), 60, (500, 400, 600), {}),
]


def main() -> None:
    items = []
    for sku, form, grade, spec, desc, unit, length, lb, cwt, stock, _ in ROWS:
        items.append({"sku": sku, "form": form, "grade": grade, "spec": spec, "description": desc,
                      "stock_unit": unit, "stock_length_in": length, "lb_per_unit": lb, "price_per_cwt": cwt,
                      "stock": dict(zip(("BHM", "ATL", "HOU"), stock))})
    out = {"note": "Synthetic. Weights are physical; stock and prices are invented.",
           "branches": {"BHM": "Birmingham, AL", "ATL": "Atlanta, GA", "HOU": "Houston, TX"},
           "saw_cut_usd": 4.5, "kerf_in": 0.125, "auto_send_limit_usd": 25000, "items": items}
    (ROOT / "data" / "catalog.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(len(items), "items")


if __name__ == "__main__":
    main()
