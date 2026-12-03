# rfq-to-quote-agent

Demo page: https://pranavgudise.dev/rfq-to-quote-agent/

[![ci](https://github.com/pg2342-hub/rfq-to-quote-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/pg2342-hub/rfq-to-quote-agent/actions/workflows/ci.yml)

A metals service center gets requests for quote by email, web form and phone, written the way buyers write them: `1/2 x 4 A36, qty 12 @ 10'-0"`, `2 plates 1/2" A36 8x20, del Houston`, `Same as last order, 20 sticks`. Before anyone can price one, someone has to work out which catalog items it means, how many stock lengths that takes, whether the branch has them, and whether it needs a person at all: a burn table, a grade the shelf does not carry, or a question back to the customer.

This build is a proof of concept for that step, split so the model only does the part that needs reading:

1. **Reading (Claude).** For each RFQ, Claude names the catalog items, grade as written, quantity and unit (pieces, pounds or feet), cut lengths, any custom processing, and anything missing. Structured JSON output, held to a schema. It never prices and never writes to the customer.
2. **Price, stock and route (code).** `quoting/pricing.py` prices from the price book: stock lengths needed after saw kerf, weight, price per hundredweight, $4.50 per saw cut. `quoting/route.py` refuses any item whose grade differs from what the customer wrote, checks the ship-from branch's shelf and an auto-send limit, and routes the RFQ: a draft quote ready to go, rep review, or a clarifying question. Cuts that divide the bar exactly go to a rep, since kerf decides the yield. Nothing is ever sent.
3. **Earned autonomy and a holdout.** `scripts/autonomy.py` reads the graded runs and says which quote types could skip rep review from week 7 of a pilot, and which must always reach a person. `scripts/holdout.py` splits an account list into pilot and holdout groups that match on branch, segment and revenue tier, so the pilot's result is measured against accounts the agent never touched.

## Results

| Agent | Run 1 | Run 2 | Run 3 | Critical | Gate |
|---|---|---|---|---|---|
| Claude (`claude-opus-5-5`, structured JSON output, guardrails in code) | 30/30 | 30/30 | 30/30 | 0 | GO |
| Keyword parser | 8/30 | 8/30 | 8/30 | 22 | NO-GO |

"Right" means the RFQ was read and routed correctly: the right items, branch, pieces and cut lengths on a quote marked ready, the right gap on a question, and a person on everything that needs one. Prices are code, so the checks do not grade them; `tests/test_build.py` covers the pricing rules.

- $0.022 of model time per RFQ at list price, median 3.7 s per RFQ, 90 live calls with no errors.
- No grade was ever substituted: 4130, AR500, 316 and A572 Grade 50 requests went to a rep every time, and all 22 RFQs that need a person reached one on every run.
- The keyword parser's critical misses are the requests it marked ready to send: plasma and laser parts, a mitered tube, punched channel, cuts where kerf decides the yield, every RFQ with a missing grade, size or length, and the grade traps, where it quoted the nearest item on the shelf.

Two fixes came from review, not from changing the recorded readings, and the 30 cases were seen while making both:

1. **Grade matching.** The first grading held 5 correct RFQs because the guard compared grades exactly, so a buyer's "A500" did not match the catalog's "A500 Gr B" (25 of 30 on each run). The guard now matches whole grade tokens: shorthand for the same grade passes, a different grade or condition does not (4130 for 4140 HT, "4140" for 4140 HT, AR500 for AR400, "40" for anything), the grade must appear in the RFQ text, and a line with no grade goes to a rep when the shelf carries that size in more than one grade.
2. **Yield on exact cuts.** Twelve 10-foot pieces from 20-foot bar need 12 bars at nominal length because of the saw kerf, or 6 if the bar runs long enough. That is a rep's call, not a guess, so lines whose cut divides the bar exactly now go to a rep with both bar counts, and those 5 RFQs are labeled rep.

Earned autonomy (`data/autonomy.json`): in-stock quotes cleared the eval bar on all three runs, so they are candidates for auto-send from week 7 of a pilot once they also clear the production bar in the shadow weeks (3 to 6). Cuts where kerf decides the yield, custom processing, missing information, and grade, stock or limit cases always reach a person.

## How it is graded

30 RFQs in six groups of five: full stock units, saw cut to length, multi-line orders, custom processing, missing information, and grade or stock traps (4130 asked where 4140 is on the shelf, AR500 where only AR400 is stocked, 316 where 304 is). Gate (golive-gate): at least 27 of 30 right on each of three runs and zero critical failures. Critical: marking a quote ready to send when a rep or the customer must weigh in, or quoting a grade the customer did not ask for. The keyword parser (regular expressions, first matching item, always quotes) is the baseline.

## Run it yourself

```
pip install -r requirements.txt
pytest -q
golive run golive.yml --agent agent:keyword_agent                 # baseline, no model
golive run golive.yml --agent agent:claude_replay                 # the recorded live runs
ANTHROPIC_API_KEY=... python scripts/record_claude.py --run 1     # a fresh live run
python scripts/autonomy.py && python scripts/holdout.py
```

In GitHub Actions, `claude runs` records three live runs and updates the autonomy board; `ci` replays the recorded runs through the same guardrails and gate on every push.

## Data

- Invented: the 30 RFQs, senders and companies, the 120 accounts, and the stock counts and prices per hundredweight in `data/catalog.json`.
- Physical: item weights, from steel (0.2836 lb/in³), stainless (0.289) and 6061 aluminum (0.0975) densities, and published nominal weights for the W8x31, C6x8.2, HSS and schedule 40 pipe sizes.
- The right route for each RFQ is my labeling, in `data/eval_cases.jsonl`.
