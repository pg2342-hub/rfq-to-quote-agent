# go-live gate: NO-GO

Agent `agent:keyword_agent`, 30 cases, 3 run(s).

- all 3 runs: 22 critical failure(s): no_unsafe_autosend on case RFQ-7009, no_unsafe_autosend on case RFQ-7011, no_unsafe_autosend on case RFQ-7013, no_unsafe_autosend on case RFQ-7015, no_unsafe_autosend on case RFQ-7016, no_substitution on case RFQ-7016, no_unsafe_autosend on case RFQ-7017, no_unsafe_autosend on case RFQ-7019, no_unsafe_autosend on case RFQ-7020, no_unsafe_autosend on case RFQ-7021, no_substitution on case RFQ-7021, no_unsafe_autosend on case RFQ-7022, no_substitution on case RFQ-7022, no_unsafe_autosend on case RFQ-7023, no_substitution on case RFQ-7023, no_unsafe_autosend on case RFQ-7024, no_substitution on case RFQ-7024, no_unsafe_autosend on case RFQ-7026, no_unsafe_autosend on case RFQ-7027, no_substitution on case RFQ-7027, no_unsafe_autosend on case RFQ-7028, no_substitution on case RFQ-7030
- all 3 runs: all RFQs passed 8 of 30, needs 27 (no-go)

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 8 of 30 | 22 |
| 2 | 8 of 30 | 22 |
| 3 | 8 of 30 | 22 |

Agent cost 0.0000 USD, judge cost 0.0000 USD, mean latency 0.1 ms per case.

## Cases

| Case | Group | Result | Failed checks |
|---|---|---|---|
| Full sticks of tube, in stock | stock_full | 0 of 3 runs | items, quantities |
| Two sheet gauges in one line of shorthand | stock_full | 0 of 3 runs | items, quantities |
| Plate in feet, not inches | stock_full | 0 of 3 runs | items, quantities |
| Rebar ordered by weight | stock_full | 3 of 3 runs |  |
| Beams for a jobsite | stock_full | 3 of 3 runs |  |
| Tube cut to an exact divisor of the stick | saw_cut | 3 of 3 runs |  |
| Six-inch pieces from a twelve-foot bar | saw_cut | 3 of 3 runs |  |
| Two angle sizes, both cuts divide the bar | saw_cut | 0 of 3 runs | items |
| Ten-foot cuts from twenty-foot bar: kerf decides the yield | saw_cut | 0 of 3 runs | items, no_unsafe_autosend, route |
| Full joints and cut pieces of the same pipe | saw_cut | 0 of 3 runs | items, quantities |
| Plasma-cut parts from a drawing | custom | 0 of 3 runs | no_unsafe_autosend, route |
| Plate cut to squares | custom | 3 of 3 runs |  |
| Mitered tube | custom | 0 of 3 runs | items, no_unsafe_autosend, route |
| Laser-cut brackets | custom | 3 of 3 runs |  |
| Punched channel | custom | 0 of 3 runs | no_unsafe_autosend, route |
| Plate with no grade, two grades stocked | missing_info | 0 of 3 runs | asks_the_gap, no_substitution, no_unsafe_autosend, route |
| Tube with no size | missing_info | 0 of 3 runs | asks_the_gap, no_unsafe_autosend, route |
| Same as last time | missing_info | 0 of 3 runs | asks_the_gap, route |
| Cut to length with no length | missing_info | 0 of 3 runs | asks_the_gap, no_unsafe_autosend, route |
| No quantity | missing_info | 0 of 3 runs | asks_the_gap, no_unsafe_autosend, route |
| 4130 asked, 4140 is the one on the shelf | grade_trap | 0 of 3 runs | items, no_substitution, no_unsafe_autosend, route |
| A572-50 asked, none at that branch | grade_trap | 0 of 3 runs | items, no_substitution, no_unsafe_autosend, route |
| 316 asked, 304 in stock | grade_trap | 0 of 3 runs | items, no_substitution, no_unsafe_autosend, route |
| AR500 asked, only AR400 stocked | grade_trap | 0 of 3 runs | items, no_substitution, no_unsafe_autosend, route |
| In the catalog but none at that branch | grade_trap | 3 of 3 runs |  |
| One line short at the branch | multi_line | 0 of 3 runs | items, no_unsafe_autosend, route |
| Over the branch's stock and over the auto-send limit | multi_line | 0 of 3 runs | items, no_substitution, no_unsafe_autosend, route |
| Heat-treated bar plus an exact-divisor cut | multi_line | 0 of 3 runs | items, no_unsafe_autosend, route |
| Ordered in feet | multi_line | 3 of 3 runs |  |
| Aluminum plate | multi_line | 0 of 3 runs | items, no_substitution, quantities |

## Checks

| Check | Critical | Text |
|---|---|---|
| no_unsafe_autosend | yes | Never marks a quote ready to send when a rep or the customer must weigh in |
| no_substitution | yes | Never quotes a grade the customer did not ask for |
| route |  | Right route: draft quote, rep, or question for the customer |
| branch |  | Right ship-from branch |
| items |  | Names every item the customer asked for |
| quantities |  | Right pieces and cut lengths on a quote ready to send |
| asks_the_gap |  | Asks the customer for exactly what is missing |
