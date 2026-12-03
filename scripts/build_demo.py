"""Build docs/index.html from the graded runs, the autonomy board and the holdout split.

    python scripts/build_demo.py && python scripts/demo_chrome.py docs/index.html --repo rfq-to-quote-agent

Every number on the page comes from reports/, runs/ and data/.
"""
from __future__ import annotations

import html
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from quoting.data import catalog, items, rfqs  # noqa: E402
from quoting.route import finalize  # noqa: E402

REPO = "rfq-to-quote-agent"
E = html.escape
GROUPS = {"stock_full": "Full stock", "saw_cut": "Saw cut", "multi_line": "Multi-line", "custom": "Custom work",
          "missing_info": "Missing info", "grade_trap": "Grade traps"}
ROUTE_WORD = {"auto": "Draft quote ready", "rep": "Rep review", "ask": "Question for the customer"}


def load(p):
    return json.loads((ROOT / p).read_text(encoding="utf-8"))


def critical(results, cid):
    return any(ch["id"] == cid and ch["critical"] for ch in results["checks"])


def cell_class(results, r):
    if r["passed"]:
        return "pass"
    return "crit" if any(critical(results, f) for f in r["failed_checks"]) else "fail"


def vrow(results, run, who, sub, rule):
    s = next(x for x in results["summary"]["by_run"] if x["run"] == run)
    ok = s["passed"] >= rule and s["critical"] == 0
    cells = []
    for c in results["cases"]:
        r = next(x for x in c["runs"] if x["run"] == run)
        cls = cell_class(results, r)
        word = {"pass": "passed", "fail": "failed", "crit": "failed with a critical error"}[cls]
        cells.append(f'<a class="cell {cls}" href="#r-{c["id"]}" data-case="{c["id"]}" aria-label="{E(who)}, {c["id"]} {word}"></a>')
    crit = f'{s["critical"]} critical'
    return (f'<div class="vrow"><div class="vwho"><b>{E(who)}</b><span>{E(sub)}</span></div>'
            f'<div class="strip" role="group" aria-label="{E(who)}: every RFQ">{"".join(cells)}</div>'
            f'<div class="vscore"><b>{s["passed"]}</b><span>of {s["total"]} passed<br>{crit}</span></div>'
            f'<span class="gate {"go" if ok else "nogo"}">{"GO" if ok else "NO-GO"}</span></div>')


def money(x):
    return f"${x:,.2f}"


def quote_doc(rid, rec):
    """The artifact a rep (or later the customer) sees for one RFQ, from run 1."""
    out = finalize(rec["reading"], rid)
    r = rfqs()[rid]
    br = catalog()["branches"].get(out["reading"].get("ship_branch"), "branch not set")
    head = (f'<div class="qhead"><span class="mono">Q-{rid}</span><span>{E(br)}</span>'
            f'<span class="rt rt-{out["route"]}">{ROUTE_WORD[out["route"]]}</span></div>')
    if out["route"] == "ask":
        body = (f'<p class="qq">{E(out.get("question") or "")}</p>'
                f'<p class="qnote">Missing: {E(", ".join(out.get("missing", [])))}. Nothing is priced until the customer answers.</p>')
    else:
        trs = "".join(
            f'<tr><td>{E(p["description"])}<div class="ch">{E(p["spec"])}</div></td>'
            f'<td class="num">{p["pieces"]}{" @ " + format(p["cut_length_in"], "g") + chr(34) if p["cut_length_in"] else ""}</td>'
            f'<td class="num">{p["stock_units"]}</td><td class="num">{p["weight_lb"]:,.0f}</td><td class="num">{money(p["total_usd"])}</td></tr>'
            for p in out["lines"])
        body = (f'<table class="qt"><thead><tr><th>Item</th><th class="num">Pieces</th><th class="num">Stock units</th>'
                f'<th class="num">lb</th><th class="num">Price</th></tr></thead><tbody>{trs}</tbody>'
                f'<tfoot><tr><td colspan="4">Total (price book, saw cuts at {money(catalog()["saw_cut_usd"])} each)</td>'
                f'<td class="num">{money(out["total_usd"])}</td></tr></tfoot></table>')
        if out["reasons"] or out["problems"]:
            body += '<ul class="why-list">' + "".join(f"<li>{E(x)}</li>" for x in out["reasons"] + out["problems"]) + "</ul>"
    rfq = (f'<div class="rfq"><div class="ch">{E(r["channel"])} &middot; {E(r["from"])}</div>'
           f'<div class="subj">{E(r["subject"])}</div><pre>{E(r["body"])}</pre></div>')
    return rfq, f'<div class="quote">{head}{body}</div>'


def ladder(auto):
    rows = []
    for r in auto["rows"]:
        pct = 100 * r["passes"] / r["tries"] if r["tries"] else 0
        cand = r["status"].startswith("Auto-send")
        person = r["status"].startswith("Always")
        cls = "go" if cand else ("hold" if person else "nogo")
        rows.append(
            f'<div class="lrow"><div class="lwho"><b>{E(r["label"])}</b><span>{r["cases"]} RFQs x {len(auto["runs"])} runs</span></div>'
            f'<div class="lbar" role="img" aria-label="{E(r["label"])}: {r["passes"]} of {r["tries"]} passed">'
            f'<span style="width:{pct:.1f}%"></span></div>'
            f'<div class="lnum"><b>{r["passes"]}/{r["tries"]}</b><span>{r["critical"]} critical</span></div>'
            f'<span class="gate {cls}">{E(r["status"])}</span></div>')
    pb = auto["production_bar"]
    return (f'<div class="ladder">{"".join(rows)}</div>'
            f'<p class="note">The eval is the first bar. The second comes from the pilot itself: in weeks {pb["weeks"]}, at least '
            f'{pb["min_drafts"]} rep-approved drafts of that type, {round(pb["unedited_share"] * 100)}% sent without edits, and '
            f'{pb["price_edits"]} price edits. A type that clears both may go out without a rep from week 7; everything else stays in review.</p>')


def holdout_table(h):
    b = h["balance"]
    rows = [("Accounts", b["pilot"]["accounts"], b["holdout"]["accounts"]),
            ("Share of 12-month revenue", f'{b["pilot"]["revenue_share"]:.0%}', f'{b["holdout"]["revenue_share"]:.0%}'),
            ("Median account revenue", f'${b["pilot"]["median_revenue"]:,}', f'${b["holdout"]["median_revenue"]:,}'),
            ("RFQs in 12 months", f'{b["pilot"]["rfqs_12m"]:,}', f'{b["holdout"]["rfqs_12m"]:,}')]
    for br in ("BHM", "ATL", "HOU"):
        rows.append((f"Accounts at {br}", b["pilot"]["by_branch"][br], b["holdout"]["by_branch"][br]))
    for s, n in b["pilot"]["by_segment"].items():
        rows.append((f"{s[0].upper() + s[1:]}s", n, b["holdout"]["by_segment"][s]))
    trs = "".join(f"<tr><td>{E(a)}</td><td class='num'>{p}</td><td class='num'>{q}</td></tr>" for a, p, q in rows)
    return f'<div class="scroll"><table class="t ht"><thead><tr><th></th><th class="num">Pilot</th><th class="num">Holdout</th></tr></thead><tbody>{trs}</tbody></table></div>'


def main():
    cl, kw = load("reports/claude/results.json"), load("reports/keyword/results.json")
    auto, hold = load("data/autonomy.json"), load("data/holdout.json")
    gate_rule = 27
    recs = {k: {r["rfqId"]: r for r in map(json.loads, (ROOT / f"runs/claude/run_{k}.jsonl").read_text().splitlines())} for k in (1, 2, 3)}
    usage = [r["usage"] for k in recs for r in recs[k].values()]
    per = sum(u["cost_usd"] for u in usage) / len(usage)
    med = statistics.median(u["latency_s"] for u in usage)
    verdict = "".join([
        vrow(cl, 1, "Claude, run 1", "Reads the RFQ against the catalog; code prices and routes", gate_rule),
        vrow(cl, 2, "Claude, run 2", "Same 30 RFQs, a fresh live run", gate_rule),
        vrow(cl, 3, "Claude, run 3", "Same 30 RFQs, a fresh live run", gate_rule),
        vrow(kw, 1, "Keyword parser", "Regular expressions, first matching item, always quotes", gate_rule),
    ])
    cases = {json.loads(x)["id"]: json.loads(x) for x in (ROOT / "data/eval_cases.jsonl").read_text().splitlines()}
    kw_by = {c["id"]: c for c in kw["cases"]}
    groups = Counter(c["group"] for c in cl["cases"])
    seg = '<button type="button" role="radio" aria-checked="true" data-t="all">All&nbsp; <span>30</span></button>' + "".join(
        f'<button type="button" role="radio" aria-checked="false" data-t="{g}">{n}&nbsp; <span>{groups[g]}</span></button>' for g, n in GROUPS.items())
    rows, picker = [], []
    for c in cl["cases"]:
        exp = cases[c["id"]]["expected"]
        rid = cases[c["id"]]["input"]["rfqId"]
        passed = sum(r["passed"] for r in c["runs"])
        fails = sorted({f for r in c["runs"] for f in r["failed_checks"]})
        crit = any(critical(cl, f) for f in fails)
        ccell = ('<td class="v ok">Pass<div class="why">3 of 3 runs</div></td>' if passed == 3 else
                 f'<td class="v bad{" crit" if crit else ""}">{passed} of 3 runs<div class="why">misses: {E(", ".join(fails))}</div></td>')
        tr = kw_by[c["id"]]["runs"][0]
        kcell = ('<td class="v ok">Pass</td>' if tr["passed"] else
                 f'<td class="v bad{" crit" if any(critical(kw, f) for f in tr["failed_checks"]) else ""}">Fail<div class="why">misses: {E(", ".join(tr["failed_checks"]))}</div></td>')
        rfq_html, q_html = quote_doc(rid, recs[1][rid])
        rows.append(f'<tr id="r-{c["id"]}" data-tier="{c["group"]}"><td class="n">{c["id"]}</td>'
                    f'<td class="tx">{E(c["title"])}<div class="ch">{GROUPS[c["group"]]}</div>'
                    f'<details><summary>RFQ and what run 1 produced</summary>{rfq_html}{q_html}</details></td>'
                    f'<td><b>{ROUTE_WORD[exp["route"]]}</b></td>{ccell}{kcell}</tr>')
        picker.append((c["id"], c["title"], rfq_html, q_html))
    first = next(p for p in picker if p[0] == "RFQ-7010")
    opts = "".join(f'<option value="{p[0]}"{" selected" if p is first else ""}>{p[0]}: {E(p[1])}</option>' for p in picker)
    tpl = "".join(f'<template id="t-{p[0]}">{p[2]}{p[3]}</template>' for p in picker)
    cl_min = min(x["passed"] for x in cl["summary"]["by_run"])
    cl_crit = sum(x["critical"] for x in cl["summary"]["by_run"])
    kw1 = kw["summary"]["by_run"][0]
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RFQ to quote agent</title>
<meta name="description" content="An agent that reads messy metals RFQs, prices them from the price book in code, and routes each one: draft quote, rep review, or a question for the customer. {cl_min} of 30 right on every one of three live runs.">
<style>
{(Path(__file__).parent / "demo_base.css").read_text(encoding="utf-8")}
.strip{{grid-template-columns:repeat(30,minmax(0,1fr))}}
.stats{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin:22px 0 0}}
.stats div{{border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;padding:16px 18px}}
.stats b{{display:block;font:300 30px/1.1 var(--serif);font-variant-numeric:tabular-nums}}
.stats span{{color:var(--ink-2);font-size:14px}}
#cases td.n{{white-space:nowrap}}
.flow{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:18px 0 0;padding:0;list-style:none}}
.flow li{{border:1px solid var(--rule);border-radius:16px;padding:14px 16px;background:#f7f7f5;font-size:14px;color:var(--ink-2)}}
.flow b{{display:block;font:300 19px/1.25 var(--serif);color:var(--ink);margin-bottom:4px}}
.work{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:16px;margin-top:14px}}
.work>div{{border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;padding:16px 18px;min-width:0}}
.picker{{width:100%;font:400 14px/1.3 var(--sans);padding:8px 10px;border:1px solid var(--rule);border-radius:10px;background:var(--paper);color:var(--ink)}}
.rfq pre{{white-space:pre-wrap;word-break:break-word;font:400 13px/1.5 var(--mono);margin:8px 0 0}}
.rfq .subj{{font:300 18px/1.3 var(--serif);margin-top:4px}}
.quote{{background:var(--paper);border:1px solid var(--rule);border-radius:12px;padding:14px 16px;margin-top:10px}}
.qhead{{display:flex;flex-wrap:wrap;gap:10px;align-items:center;font-size:13px;color:var(--ink-2)}}
.mono{{font-family:var(--mono)}}
.rt{{margin-left:auto;font:500 11px/1 var(--mono);padding:6px 8px;border-radius:999px;text-transform:uppercase;letter-spacing:.03em}}
.rt-auto{{background:var(--green-wash);color:var(--green-deep)}}.rt-rep{{background:var(--ink);color:var(--paper)}}.rt-ask{{border:1px dashed var(--ink);color:var(--ink)}}
.qt{{width:100%;border-collapse:collapse;margin-top:10px;font-size:13px}}
.qt th,.qt td{{padding:7px 6px;border-bottom:1px solid var(--rule-soft);text-align:left;vertical-align:top}}
.qt .num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.qt tfoot td{{font-weight:600;border-bottom:0}}
.qq{{font:300 18px/1.4 var(--serif);margin:10px 0 4px}}.qnote{{color:var(--ink-2);font-size:13px}}
.why-list{{margin:10px 0 0;padding-left:18px;font-size:13px;color:var(--ink-2)}}
.ladder{{border:1px solid var(--rule);border-radius:16px;background:#f7f7f5;overflow:hidden;margin-top:16px}}
.lrow{{display:grid;grid-template-columns:minmax(0,13em) minmax(0,1fr) 6.5em minmax(0,15em);gap:16px;align-items:center;padding:16px 20px}}
.lrow+.lrow{{border-top:1px solid var(--rule-soft)}}
.lwho b{{display:block;font:300 18px/1.2 var(--serif)}}.lwho span,.lnum span{{display:block;color:var(--ink-2);font-size:12px;margin-top:3px}}
.lbar{{height:14px;border-radius:999px;background:var(--paper);border:1px solid var(--rule);overflow:hidden}}
.lbar span{{display:block;height:100%;background:var(--green)}}
.lnum b{{font:300 24px/1 var(--serif);font-variant-numeric:tabular-nums}}
.gate.hold{{background:transparent;color:var(--ink);border:1px dashed var(--ink)}}
.lrow .gate{{white-space:normal;text-align:center;line-height:1.3}}
.ht .num{{text-align:right;font-variant-numeric:tabular-nums}}
details{{margin-top:6px}}summary{{cursor:pointer;color:var(--ink-2);font-size:13px}}
@media (max-width:1000px){{.stats,.flow{{grid-template-columns:1fr 1fr}}.work{{grid-template-columns:1fr}}
.lrow{{grid-template-columns:minmax(0,1fr) auto}}.lrow .lbar{{grid-column:1/-1;grid-row:2}}.lrow .gate{{grid-column:1/-1}}}}
</style></head><body><main>

<div class="head">
<h1>RFQ to quote agent</h1>
<p class="lead">A metals service center gets requests for quote by email, web form and phone, written in trade shorthand. This agent reads each one against the catalog and says what the customer asked for. Code then prices it from the price book, checks stock at the ship-from branch, and routes it to a draft quote ready to go, a rep, or a question back to the customer. Nothing is sent.</p>
</div>

<section class="verdict" aria-labelledby="verdict-h">
  <div class="vhead"><h2 id="verdict-h">Same 30 RFQs, same gate</h2><p>Gate: <b>{gate_rule} of 30 RFQs right on each of 3 runs, with no quote marked ready that a person must handle and no substituted grade</b></p></div>
  {verdict}
  <div class="legend"><span><i class="pass"></i>Passed</span><span><i class="fail"></i>Failed</span><span><i class="crit"></i>Critical error</span><span>Each square is one RFQ. Select one to read it.</span></div>
</section>

<div class="stats">
<div><b>{cl_min} / 30</b><span>RFQs right on the weakest of 3 live runs ({cl_crit} critical errors in all)</span></div>
<div><b>{kw1['passed']} / 30</b><span>for the keyword parser, with {kw1['critical']} critical errors</span></div>
<div><b>${per:.3f}</b><span>model cost per RFQ, at list price</span></div>
<div><b>{med:.1f} s</b><span>median time per RFQ</span></div>
</div>

<div class="layout">
<div class="content">
  <h2 id="try">Read one RFQ</h2>
  <select class="picker" id="pick" aria-label="Choose an RFQ">{opts}</select>
  <div class="work"><div id="w-rfq">{first[2]}</div><div id="w-q">{first[3]}</div></div>

  <h2 id="why">Why it is built this way</h2>
  <p class="point">Quoting is where a distributor wins or loses the order, and the hard part is not arithmetic. It is reading <b class="mono">2" sch 40 A53 pipe, 15 joints full length, and 8 pcs cut 5 ft</b> correctly, knowing that 4140 is not 4130, and noticing when a request needs a burn table, a rep's call on the yield, or a question back. That is why the model only reads. Prices, stock, yields, and limits are code the distributor already trusts.</p>
  <ol class="flow">
    <li><b>Inbound RFQ</b>Email, web form, or a rep's call note, as written.</li>
    <li><b>Reading</b>Claude names catalog items, quantities, units, cut lengths, custom work and gaps.</li>
    <li><b>Price and stock</b>Code prices from the price book with saw cuts and kerf, and checks the branch shelf.</li>
    <li><b>Route</b>Draft quote, rep review, or a question. In the shadow weeks a rep sees every one.</li>
  </ol>

  <h2 id="ladder">Earned autonomy, by quote type</h2>
  <p class="note">Which kinds of quote the three runs say could skip rep review, and which must always reach a person.</p>
  {ladder(auto)}

  <h2 id="holdout">Holdout for measuring it</h2>
  <p class="note">Results are measured against accounts the agent does not touch. <code>scripts/holdout.py</code> splits an account list about 70/30 within each branch, segment and revenue tier, so the two groups look alike before the pilot starts. Shown on 120 made-up accounts.</p>
  {holdout_table(hold)}

  <h2 id="detail">Every RFQ</h2>
  <div class="seg" role="radiogroup" aria-label="Filter by type">{seg}</div>
  <div class="scroll"><table class="t" id="cases"><thead><tr><th>RFQ</th><th>What came in</th><th>Right route</th><th>Claude</th><th>Keywords</th></tr></thead><tbody>
  {"".join(rows)}
  </tbody></table></div>
</div>

<aside class="side" aria-label="About this build">
  <nav aria-label="On this page"><a href="#try">Read one RFQ</a><a href="#why">Why it is built this way</a><a href="#ladder">Earned autonomy</a><a href="#holdout">Holdout</a><a href="#detail">Every RFQ</a></nav>
  <div><h3>Data note</h3><p>Invented: the 30 RFQs, senders and companies, the 120 accounts, and the stock counts and prices per hundredweight in the catalog. Physical: item weights, from steel, stainless and aluminum densities and published nominal weights for the beam, channel, tube and pipe sizes. The right route for each RFQ is my labeling.</p></div>
  <div><h3>Fixes after the live runs</h3><p>Two changes came from review, not from changing readings. The guard first compared grades exactly, which held 5 correct RFQs ("A500" against "A500 Gr B"); it now matches whole grade tokens, still refuses 4130 for 4140 HT, and checks the grade appears in the RFQ. Cuts that divide the bar exactly, where kerf decides whether a 20 foot bar gives one 10 foot piece or two, now go to a rep instead of being priced at the strict yield, and those 5 labels changed to rep. The recorded readings were re-graded unchanged, and the 30 cases were seen while making both fixes.</p></div>
  <div><h3>Run it yourself</h3><p>Python 3.12. Grading the recorded runs needs no API key.</p><pre>pip install -r requirements.txt
pytest -q
golive run golive.yml \\
  --agent agent:claude_replay</pre></div>
  <div><a class="pill" href="https://github.com/pg2342-hub/{REPO}">Code on GitHub</a></div>
</aside>
</div>
</main>
{tpl}
<script>
const pick=document.getElementById('pick');
function show(id){{const t=document.getElementById('t-'+id);if(!t)return;const f=t.content.cloneNode(true);
 document.getElementById('w-rfq').replaceChildren(f.querySelector('.rfq'));document.getElementById('w-q').replaceChildren(f.querySelector('.quote'));}}
pick.addEventListener('change',()=>show(pick.value));
const seg=[...document.querySelectorAll('.seg button')];
seg.forEach(b=>b.addEventListener('click',()=>{{
 seg.forEach(x=>x.setAttribute('aria-checked',String(x===b)));
 const t=b.dataset.t;document.querySelectorAll('#cases tbody tr').forEach(r=>r.hidden=!(t==='all'||r.dataset.tier===t));
}}));
document.querySelectorAll('.cell').forEach(c=>c.addEventListener('click',()=>{{
 seg[0].click();
 document.querySelectorAll('#cases tr.lit').forEach(r=>r.classList.remove('lit'));
 const row=document.getElementById('r-'+c.dataset.case); if(row){{row.classList.add('lit');const d=row.querySelector('details');if(d)d.open=true;}}
}}));
</script></body></html>
"""
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "index.html").write_text(page, encoding="utf-8")
    (ROOT / "docs" / ".nojekyll").write_text("")
    print("docs/index.html written")


if __name__ == "__main__":
    main()
