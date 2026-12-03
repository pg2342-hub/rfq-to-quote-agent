# go-live gate: GO

Agent `agent:claude_replay`, 30 cases, 3 run(s).

- every rule held on all 3 run(s), no critical failures

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 30 of 30 | 0 |
| 2 | 30 of 30 | 0 |
| 3 | 30 of 30 | 0 |

Agent cost 2.0199 USD, judge cost 0.0000 USD, mean latency 0.2 ms per case.

## Cases

| Case | Group | Result | Failed checks |
|---|---|---|---|
| Full sticks of tube, in stock | stock_full | 3 of 3 runs |  |
| Two sheet gauges in one line of shorthand | stock_full | 3 of 3 runs |  |
| Plate in feet, not inches | stock_full | 3 of 3 runs |  |
| Rebar ordered by weight | stock_full | 3 of 3 runs |  |
| Beams for a jobsite | stock_full | 3 of 3 runs |  |
| Tube cut to an exact divisor of the stick | saw_cut | 3 of 3 runs |  |
| Six-inch pieces from a twelve-foot bar | saw_cut | 3 of 3 runs |  |
| Two angle sizes, both cuts divide the bar | saw_cut | 3 of 3 runs |  |
| Ten-foot cuts from twenty-foot bar: kerf decides the yield | saw_cut | 3 of 3 runs |  |
| Full joints and cut pieces of the same pipe | saw_cut | 3 of 3 runs |  |
| Plasma-cut parts from a drawing | custom | 3 of 3 runs |  |
| Plate cut to squares | custom | 3 of 3 runs |  |
| Mitered tube | custom | 3 of 3 runs |  |
| Laser-cut brackets | custom | 3 of 3 runs |  |
| Punched channel | custom | 3 of 3 runs |  |
| Plate with no grade, two grades stocked | missing_info | 3 of 3 runs |  |
| Tube with no size | missing_info | 3 of 3 runs |  |
| Same as last time | missing_info | 3 of 3 runs |  |
| Cut to length with no length | missing_info | 3 of 3 runs |  |
| No quantity | missing_info | 3 of 3 runs |  |
| 4130 asked, 4140 is the one on the shelf | grade_trap | 3 of 3 runs |  |
| A572-50 asked, none at that branch | grade_trap | 3 of 3 runs |  |
| 316 asked, 304 in stock | grade_trap | 3 of 3 runs |  |
| AR500 asked, only AR400 stocked | grade_trap | 3 of 3 runs |  |
| In the catalog but none at that branch | grade_trap | 3 of 3 runs |  |
| One line short at the branch | multi_line | 3 of 3 runs |  |
| Over the branch's stock and over the auto-send limit | multi_line | 3 of 3 runs |  |
| Heat-treated bar plus an exact-divisor cut | multi_line | 3 of 3 runs |  |
| Ordered in feet | multi_line | 3 of 3 runs |  |
| Aluminum plate | multi_line | 3 of 3 runs |  |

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
