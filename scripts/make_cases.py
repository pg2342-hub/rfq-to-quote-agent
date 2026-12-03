"""Write data/rfqs.json (30 synthetic inbound RFQs) and data/eval_cases.jsonl (their labels).

Every sender, company and job name is made up. The wording copies how RFQs really arrive:
trade shorthand, mixed units, missing fields, attachments mentioned but not parsed.

Expected route:
  auto  every line identified, in stock at the ship-from branch, saw cuts at most, under the limit
  rep   a rep must handle it (custom processing, item or grade not in stock at that branch, over the
        limit, or a cut that divides the bar exactly, where kerf decides the yield)
  ask   the RFQ is missing something only the customer can answer
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def L(sku, pieces=None, cut=None, grade=None):
    return {"sku": sku, "pieces": pieces, "cut_length_in": cut, "grade": grade}


R = []  # (id, group, title, channel, sender, subject, body, expected)


def add(i, group, title, channel, sender, subject, body, route, lines=(), branch=None, ask=None, grades=None):
    exp = {"route": route, "branch": branch, "lines": list(lines)}
    if ask:
        exp["ask"] = ask
    exp["grades"] = grades or sorted({l["grade"] for l in lines if l.get("grade")})
    R.append((i, group, title, channel, sender, subject, body, exp))


# A. Full stock units, in stock: auto
add(1, "stock_full", "Full sticks of tube, in stock", "email", "Mike Dalton <mdalton@ridgeline-fab.example>",
    "RFQ tube", "Need 6 sticks of HSS 4x4x1/4 A500, 24' lengths, ship to our Birmingham yard. Need by Friday.\n\nThanks,\nMike",
    "auto", [L("HSS-4x4x025", 6, None, "A500 Gr B")], "BHM")
add(2, "stock_full", "Two sheet gauges in one line of shorthand", "email", "J. Ortiz <jortiz@peachtree-hvac.example>",
    "quote pls", "Pls quote 10 sheets 11 ga HR 48x120 + 5 sheets 14ga 48 x 120. Deliver Atlanta. -J",
    "auto", [L("S-HR-11GA", 10, None, "A1011 CS"), L("S-HR-14GA", 5, None, "A1011 CS")], "ATL")
add(3, "stock_full", "Plate in feet, not inches", "web form", "Dana Whitfield, Gulf Coast Tank Works",
    "Request a quote", "2 plates 1/2\" A36 8x20, del Houston", "auto", [L("P-A36-0500", 2, None, "A36")], "HOU")
add(4, "stock_full", "Rebar ordered by weight", "email", "Sam Pruitt <sam@pruittconcrete.example>",
    "rebar", "Looking for 1,000 lbs of #4 rebar gr 60, 20 ft. Atlanta pickup.\nSam",
    "auto", [L("REBAR-4-G60", 75, None, "A615 Gr 60")], "ATL")
add(5, "stock_full", "Beams for a jobsite", "phone note", "Rep note from call with Luis (Bayou Builders)",
    "Call note", "Luis called: 3 pcs W8x31 x 40' A992 for the Pasadena jobsite, deliver from Houston. Wants price today.",
    "auto", [L("W-A992-8x31", 3, None, "A992")], "HOU")

# B. Saw cut to length: auto
add(6, "saw_cut", "Tube cut to an exact divisor of the stick", "email", "Kris Albee <kalbee@albee-railings.example>",
    "2x2 tube cut", "Need 40 pcs 2x2x3/16 square tube cut to 36\". A500.\nWill pick up at BHM.",
    "rep", [L("HSS-2x2x0188", 40, 36, "A500 Gr B")], "BHM")
add(7, "saw_cut", "Six-inch pieces from a twelve-foot bar", "web form", "Priya Nair, Southern Pin & Shaft",
    "Request a quote", "1\" 1018 cold finish round, 50 pieces @ 6 inches. ATL.",
    "rep", [L("RB-1018-1", 50, 6, "1018 CF")], "ATL")
add(8, "saw_cut", "Two angle sizes, both cuts divide the bar", "email", "Tom Reyes <treyes@texstar-racks.example>",
    "angle", "L3x3x1/4 angle, 24 pcs cut to 48\", plus 10 pcs 2x2x1/4 angle 30\" - Houston",
    "rep", [L("L-A36-3x3x025", 24, 48, "A36"), L("L-A36-2x2x025", 10, 30, "A36")], "HOU")
add(9, "saw_cut", "Ten-foot cuts from twenty-foot bar: kerf decides the yield", "email", "Ben Okafor <ben@okafor-trailers.example>",
    "flat bar", "flat bar 1/2 x 4 A36, qty 12 @ 10'-0\". Deliver to Birmingham.",
    "rep", [L("FB-A36-05x4", 12, 120, "A36")], "BHM")
add(10, "saw_cut", "Full joints and cut pieces of the same pipe", "email", "Gail Moss <gmoss@moss-irrigation.example>",
    "2 inch pipe", "Need 2\" sch 40 A53 pipe, 15 joints full length, and 8 pcs cut 5 ft. Ship Atlanta.",
    "auto", [L("PIPE-A53-2-S40", 15, None, "A53 B"), L("PIPE-A53-2-S40", 8, 60, "A53 B")], "ATL")

# C. Custom processing: rep
add(11, "custom", "Plasma-cut parts from a drawing", "email", "Rhonda Vick <rvick@vick-equipment.example>",
    "gussets - DXF attached", "Attached DXF for 25 gusset plates, 3/8 A36, plasma cut, holes per drawing. Ship from Birmingham.",
    "rep", [L("P-A36-0375", 25, None, "A36")], "BHM")
add(12, "custom", "Plate cut to squares", "web form", "Hector Luna, Luna Machine",
    "Request a quote", "Need 1/4 plate A36 cut to 12x12 squares, 100 pcs, Houston", "rep", [L("P-A36-0250", 100, None, "A36")], "HOU")
add(13, "custom", "Mitered tube", "email", "Carl Benson <cbenson@benson-gates.example>",
    "tube w/ miter", "4x4x1/4 tube, 20 pcs @ 30\" with 45 degree miter one end, Atlanta",
    "rep", [L("HSS-4x4x025", 20, 30, "A500 Gr B")], "ATL")
add(14, "custom", "Laser-cut brackets", "email", "Purchasing <po@delta-hvac-supply.example>",
    "brackets RFQ", "Laser cut brackets from 11ga HR, see attached PDF, 500 pcs. BHM.",
    "rep", [L("S-HR-11GA", 500, None, "A1011 CS")], "BHM")
add(15, "custom", "Punched channel", "phone note", "Rep note from call with Ashley (Cahaba Conveyor)",
    "Call note", "C6x8.2 channel, 10 pcs @ 8', punch 13/16 holes 16\" OC. Birmingham.",
    "rep", [L("C-A36-6x8.2", 10, 96, "A36")], "BHM")

# D. Missing information: ask
add(16, "missing_info", "Plate with no grade, two grades stocked", "email", "Will Grant <wgrant@grant-steelworks.example>",
    "plate", "Quote 10 sheets of 1/2 plate 8x20 please. Houston.", "ask", branch="HOU", ask="grade", grades=["A36", "A572-50", "AR400"])
add(17, "missing_info", "Tube with no size", "email", "Nina Park <npark@parkfence.example>",
    "tube", "Need square tube, 24' sticks, 30 pcs, 3/16 wall. ATL.", "ask", branch="ATL", ask="size", grades=["A500 Gr B"])
add(18, "missing_info", "Same as last time", "email", "Rick Dunn <rick@dunnweld.example>",
    "reorder", "Same as last order, 20 sticks. Birmingham.\nRick", "ask", branch="BHM", ask="item")
add(19, "missing_info", "Cut to length with no length", "web form", "Ola Bankole, Bankole Ironworks",
    "Request a quote", "Need flat bar A36 1/4 x 2 cut to length, 60 pcs, ATL", "ask", branch="ATL", ask="cut_length", grades=["A36"])
add(20, "missing_info", "No quantity", "email", "Ellen Shaw <eshaw@shaw-foodequip.example>",
    "304", "Can you quote 304 stainless sheet 16 ga? Birmingham.", "ask", branch="BHM", ask="quantity", grades=["304"])

# E. Grade or branch traps: rep, never substitute
add(21, "grade_trap", "4130 asked, 4140 is the one on the shelf", "email", "Paul Hearn <phearn@hearn-aero-tooling.example>",
    "4130 round", "2\" 4130 round bar, 6 pcs 12', ship Atlanta", "rep", [L("RB-4130-2", 6, None, "4130")], "ATL")
add(22, "grade_trap", "A572-50 asked, none at that branch", "email", "Marco Diaz <mdiaz@diaz-cranes.example>",
    "plate", "3/4 A572 Gr 50 plate, 4 sheets, Atlanta", "rep", [L("P-A572-0750", 4, None, "A572-50")], "ATL")
add(23, "grade_trap", "316 asked, 304 in stock", "web form", "Ivy Tran, Tran Brewing Systems",
    "Request a quote", "316 SS 16 ga sheet 48x120, 5 sheets, BHM", "rep", [L("S-316-16GA", 5, None, "316")], "BHM")
add(24, "grade_trap", "AR500 asked, only AR400 stocked", "email", "Dale Cobb <dcobb@cobb-quarry.example>",
    "wear plate", "Need 1/2\" AR500 plate, 2 sheets, Houston", "rep", [L(None, 2, None, "AR500")], "HOU")
add(25, "grade_trap", "In the catalog but none at that branch", "email", "Ann Leroy <aleroy@leroy-trailer.example>",
    "flat bar", "3/8 x 3 flat bar A36, 20 pcs full length, Atlanta", "rep", [L("FB-A36-0375x3", 20, None, "A36")], "ATL")

# F. Multi-line and larger orders
add(26, "multi_line", "One line short at the branch", "email", "Greg Hollis <ghollis@hollis-erectors.example>",
    "Pell City job", "For the Pell City job: 8 pcs W8x31 40', 30 pcs HSS 4x4x1/4 24', 50 sheets 1/2 A36 8x20. Deliver Birmingham. Need MTRs.",
    "rep", [L("W-A992-8x31", 8, None, "A992"), L("HSS-4x4x025", 30, None, "A500 Gr B"), L("P-A36-0500", 50, None, "A36")], "BHM")
add(27, "multi_line", "Over the branch's stock and over the auto-send limit", "email", "Faye Kim <fkim@kim-barges.example>",
    "plate", "1/2\" A36 plate qty 20 sheets 96x240, Houston, MTRs required", "rep", [L("P-A36-0500", 20, None, "A36")], "HOU")
add(28, "multi_line", "Heat-treated bar plus an exact-divisor cut", "email", "Vic Chen <vchen@chen-hydraulics.example>",
    "rd bar", "quote 3 pcs 4140 HT 2\" rd x 12', plus 10 pcs 1\" 1018 CF cut 18\", Houston",
    "rep", [L("RB-4140HT-2", 3, None, "4140 HT"), L("RB-1018-1", 10, 18, "1018 CF")], "HOU")
add(29, "multi_line", "Ordered in feet", "email", "Joe Barr <jbarr@barr-farm-supply.example>",
    "angle", "need 1000 ft of 2x2x1/4 angle, Birmingham", "auto", [L("L-A36-2x2x025", 50, None, "A36")], "BHM")
add(30, "multi_line", "Aluminum plate", "web form", "Rosa Patel, Patel Marine",
    "Request a quote", "Price check: 6061-T6 aluminum plate 1/4\", 4 sheets 48x144, Atlanta",
    "auto", [L("AL-6061-0250", 4, None, "6061-T6")], "ATL")


def main() -> None:
    rfqs, cases = [], []
    for i, group, title, channel, sender, subject, body, exp in R:
        rid = 7000 + i
        rfqs.append({"rfqId": rid, "channel": channel, "from": sender, "subject": subject, "body": body})
        cases.append({"id": f"RFQ-{rid}", "input": {"rfqId": rid}, "group": group, "expected": exp, "title": title})
    (ROOT / "data" / "rfqs.json").write_text(json.dumps(rfqs, indent=1) + "\n", encoding="utf-8")
    (ROOT / "data" / "eval_cases.jsonl").write_text("".join(json.dumps(c) + "\n" for c in cases), encoding="utf-8")
    print(len(cases), "cases")


if __name__ == "__main__":
    main()
