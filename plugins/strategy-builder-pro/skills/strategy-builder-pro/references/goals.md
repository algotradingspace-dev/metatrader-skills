# From a goal to a portfolio

How a sentence becomes a goal file, what the solver does with it, what to try when the goal is not met, and how to
report. The method is the same for any app that produces tested strategies; the UBS calls are in section 8, the builder in section 9.

## 1. The goal file: the user's numbers and your decisions

**Nothing in the scripts chooses for you.** They are tools; your knowledge decides how to use them to reach the goal.
There is no default market list, no ladder of methods, no fixed
threshold and no built-in stop rule. `goal.py new` writes what the user said and leaves every other field empty; the
tools refuse to run until you have decided them. Write each decision with its reason (`goal.py note`), so the user and
the next agent can see why.

```json
{"tag": "prop10k", "text": "<the user's words, unchanged>",
 "account": 10000, "daily_loss_pct": 4, "overall_loss_pct": 8, "target_pct": 10, "monthly_pct": [1, 2], "strategies": 5,
 "model": "...", "cut": "...", "history_from": "...", "gate": "...", "distinct": "...", "max_corr": ..., "max_dd_overlap": ...,
 "safety": {"daily": ..., "overall": ...}, "variants": ..., "exclude": [...], "export_folder": "",
 "plan": [{"method": "generator", "symbol": "GBPUSD", "tf": "H1", "template": "Daytrade Pro", "style": "intraday", "why": "..."}],
 "decisions": [{"at": "...", "note": "what I decided or learned, and why"}]}
```

**From the user** (ask only when a number that changes the result is missing): `account`, `daily_loss_pct`,
`overall_loss_pct`, `overall_type` (`static` floor or `trailing`), `target_pct` (0 for an account without a target),
`monthly_pct` [low, high] (below low a variant "misses"; above high the size is lowered), `strategies`.

**Yours to decide.** How to think about each, not what to put:

| Field | What it controls | What to weigh |
|---|---|---|
| `model` | which tests may enter the pool | How the strategy trades. Anything that enters or exits inside a bar needs real ticks; a faster model can be far off in either direction, so test that before relying on one |
| `cut`, `history_from` | what the optimiser may see, what stays unseen | Enough history to cover different market regimes, enough unseen time to judge (a year or more with trades in it). A rule the user set on the cut outranks your preference |
| `gate` | what a strategy must show on the unseen period (`every_year`, `oos_net`, `none`) | What a loss limit punishes. A strategy that loses a whole unseen year would have ended a challenge. A looser gate needs a reason you can defend |
| `distinct`, `max_corr`, `max_dd_overlap` | how different the members must be | What the user asked ("uncorrelated by symbol and by drawdown" = all three). How many candidates you have: a limit so tight that nothing combines tells you to find more different strategies, not to loosen it quietly |
| `safety` | share of each loss limit the history may use | What the history cannot show: losses open inside a day, a future drawdown deeper than the past one, slippage. Thin history or few trades = a smaller share |
| `variants` | how many alternatives to return | What the user will compare |
| `exclude` | symbols not to use | The user's rules, the broker's symbol list |
| `plan` | the experiments, in your order | Section 6 |
| `budget_hours` | optional: a time limit for one `run` | A deadline the user gave. No limit otherwise: you stop when you judge that more tries no longer add evidence |

Reading a sentence:
- "prop challenge, max daily loss 4 %, max overall 8 %, target 10 %" → the four numbers as given. Phase 2 of a
  two-step challenge usually has a lower target: ask only if the user mentions phases.
- "uncorrelated, both symbol and drawdown" → one member per symbol plus both pair limits.
- "1-2 % a month" → `monthly_pct: [1, 2]`. A wish above what the loss limits allow is reported as a miss, never
  reached by raising the size.
- "funded account", "my own account" → `target_pct: 0`; the report then drops the pass chance and keeps the breach chance.
- "trailing drawdown" → `overall_type: trailing`.

Check the arithmetic before starting, and tell the user when the wish is steep: 1-2 % a month with the history's worst
drawdown held at half of an 8 % limit means a yearly return of 12-24 % on a 4 % drawdown, a return-to-drawdown of 3
to 6 a year on unseen data. Few portfolios do that. Say so up front; do not wait for the campaign to prove it.

**Untested tools.** A method marked `"tested": false` in `methods.json` runs only when the goal file says
`"allow_untested": true` (the user's yes; note it in `owner_ok`). With `"untested_needs": "<payload file>"` it also
waits until that probe left a usable payload in the work folder.

## 2. The gate

A strategy enters the pool only with a full-history test on the goal's model, and stays only if it made money after
its own in-sample end: in every calendar year after it with at least 60 unseen trading days (`every_year`). A
strategy optimised on later data than the goal's cut moves the cut for the whole pool.

Why so strict: the optimiser's window proves nothing, and one good unseen year is common by luck. The count that
matters is how many sets pass against how many were tried. `pipeline.py` writes that count for every run.

## 3. Selection

Every strategy is scaled to the same worst drawdown (equal risk). Then a beam search finds the sets of N that
maximise the unseen-period profit per unit of combined drawdown, under three constraints per pair:

- **Correlation** of weekly results ≤ `max_corr`. Weekly, because daily results of strategies that trade a few times a
  week are mostly zeros.
- **Drawdown overlap** ≤ `max_dd_overlap`: the worst drawdown of the two together, at equal risk, divided by two. 1.0
  means their worst drawdowns fall on the same days; near 0.5 means one is flat while the other is at its worst. This
  is the "uncorrelated in drawdown" the app has no figure for.
- **One per symbol** when `distinct` is `symbol`.

Up to `variants` sets are returned; two variants share at most N-2 members, so they are real alternatives.

## 4. Sizing to the limits

With the account A, the daily limit Ld and the overall limit Lo in money, the size factor k is the smallest of:

| Constraint | Formula |
|---|---|
| worst day in the history | k ≤ `safety.daily` × Ld ÷ worst day of the combined curve |
| worst drawdown in the history | k ≤ `safety.overall` × Lo ÷ worst drawdown of the combined curve |
| every member has its worst day on the same day | k ≤ Ld ÷ sum of the members' worst days |

If that size earns more than the top of the monthly range on the unseen period, k is lowered to the top of the range
(less risk for the same goal). Sizes are then rounded down to the broker's lot step and everything is recomputed.
A member whose size falls below the smallest lot makes the variant a miss.

For the best set two more sizes are given: 0.6 × and 1.5 × the safety factors (capped at 1.0). They show the trade:
a higher chance to pass against a higher chance to break a limit.

What the history cannot show, and the reason for the safety factors: day results are closed trades by closing day, so
a loss that is open at the day's worst moment is missing; prop firms measure the daily loss on equity; the future's
worst drawdown is usually deeper than the past's. Half of each limit is a common working margin. Never size to the
limit itself.

## 5. The challenge simulation

2,000 runs. Each draws blocks of 5 consecutive days from the unseen days (from the whole history when there are fewer
than 120 unseen days; the report says which) until the target is reached, a limit breaks, or the horizon ends
(`challenge_days`, default 365). Reported: passed, daily limit broken, overall limit broken, undecided, and the median
days to pass. It is a way to compare variants, not a forecast.

## 6. The loop: decide, run, read, decide again

"Not met" on what exists is where the work starts, not the answer (start a new optimisation so the goal can be reached). You run the search; the scripts only carry out what you chose.

1. **Decide the next experiments** and write them into `plan` with a `why`. An experiment is one tool of
   `methods.json` on one market with the arguments you pick (template, style, timeframe; `env` for the dates), or any
   payload you build yourself with `payload.py build --set …` and run with `pipeline.py`. Use what you know:
   - What the strategy needs from a market: a breakout robot needs range expansion and a spread that is small against
     its stops; a pair asleep in the robot's trading hours will not give trades.
   - What the app holds: `payload.py templates`, the app's manuals (`ubs_manual`), the generator's own ranges.
   - What you have measured so far: keep your own notes of which ideas failed on which model and market, and how long a run takes.
   - What the goal needs: five uncorrelated members means candidates on at least five symbols that move differently;
     three pairs that all hang on the dollar are one bet.
   - What the data allows: check that the symbol has history for your window before you spend a night on it.
2. **Start them and let go:** queue `goal.py run` (it works through the plan in order and solves after each). Arrange
   to be called back when it ends (a background wait on the job in a coding agent; "check when you are next here" in a chat).
3. **Read the result yourself**, not only the verdict: the per-year table, how many sets survived, what the survivors
   have in common, where the failures lost (costs, one bad year, a regime change). Note what you learned (`goal.py note`).
4. **Decide again.** More markets for an idea that held somewhere; a different idea where one failed; robustness
   checks on a survivor before building on it. Close an idea when further tries would only repeat the answer, and say
   why. Loosen the goal itself (fewer members, a lower monthly wish) only with the user.
5. **Stop** when a variant meets the goal, or when you judge the search exhausted. Then report what was tried, what
   each try showed and what would change the picture (other data, another robot, a different goal).

What you may not decide away: the gate may not be lowered to get a pass, a faster test model may not replace the one
the strategy needs, 1-minute OHLC tests do not count, and the unseen period may not be optimised on. Every extra try on
the same unseen period uses it up a little: count your tries in the report, and prefer a few well-reasoned experiments
to a sweep.

## 7. The report

Lead with MET or NOT MET. Then, per variant: members with symbol and size; which constraint set the size; worst day,
worst drawdown and "all worst days together" in % of the account; unseen months (average, how many up, worst, best);
highest correlation and drawdown overlap; the challenge figures. Then what was tried (method, market, sets that held
out of how many), the number of attempts, the limits of the figures, and where the portfolio is in the app.

When nothing met the goal, say what the best pool was and which constraint failed (too few strategies passed the
gate, too few symbols, correlation, or return too low for the limits), and what would be tried next.

## 8. By hand through the MCP

For an assistant with the MCP tools and no shell. Same steps, same rules.

1. `ubs_guide` once; `ubs_status`. `ubs_contexts` lists runs and collections.
2. Per run: `ubs_api_get /api/runs/<run>/dossier` with `select: "correlation.sources"` gives, per strategy, the
   `{batch, key}` of its latest full-history report; the key ends in the model. Keep `_ticks` only.
   `select: "strategies.key|symbol|tf|current_id|overall|latest_verdicts|shape"` gives the verdicts.
3. A pool portfolio: `ubs_api_post /api/portfolios {name}` → id; then `/api/portfolios/<id>/add
   {members: [{type: "run", run, batch, key}]}`. The answer says `added` and `skipped`; a wrong key is skipped silently.
4. Read members one at a time: `ubs_api_get /api/portfolios/<id>` with `select: "members.<n>"`, `full: true`. Use
   `daily` (closed result per day), `sizing` (how it was tested), `is_window` (its in-sample), `spec` (lot step).
5. Gate, select and size as in sections 2-4. Without code, use the app's own figures as far as they go: the dossier's
   `correlation.periods.weekly.matrix`, each member's yearly results, and for the combined drawdown the portfolio
   backtest of step 6. Say which figures are the app's and which are your arithmetic.
6. Confirm: `ubs_api_post /api/portfolios/<id>/backtest {from, to, deposit, model: "ticks", speed: 1,
   members: [{id, sizing: {kind: "lots", lots}}]}`; follow with `ubs_status`; read `/api/portfolios/<id>/backtest`.
7. Export: `/api/portfolios/<id>/export` with `check: true` first, then with `folder` and the same `members`.
8. A new optimisation: the app's Optimization manual (`ubs_manual`) for the page's logic, `references/api.md` for the body of
   `/api/prepare` and `/api/runs`; then `/api/runs/<run>/select {}`, and a batch with `config.B.model: "ticks"`.

## 9. In Strategy Builder Professional

Same goal file, same solver, same loop; the pool comes from the builder (`strategy-builder-pro/scripts/goal.py`,
`pool.py`). The goal file lives in the run folder. Yours to decide there, besides the fields above:

| Field | What it controls | What to weigh |
|---|---|---|
| `plan` | experiments: `{"variant", "server", "period", "markets", "train": "warm-up,start,end", "minutes", "why"}`; `dir` adopts an earlier run folder | What data is imported (run `preflight.py` first: a timeframe with 0 bars cannot be used, a short one shortens the training window). Which generator variant (`pv2.py` lists them; the skill's research method says what to change one at a time). One change per experiment, so a result can be read |
| `cut`, `unseen_years` | end of training, the years the screen reads | As above; the builder's Data Horizon end is exclusive |
| `rounds_required`, `screen_share_pct` | when a market's whole collection counts as a family | A single good strategy out of 1,000 generated is chance. The share of profitable record-years swings widely between generator seeds, so one round proves little. Fix the rule before you see results; changing it afterwards fits the rule to the data |
| `per_family` | strategies taken from each family, ranked on the training window only | Enough to give the solver a choice, few enough that near-copies do not fill the pool |
| `destructive_ok` | the user's yes for emptying collections before later rounds | Never yours: ask the user once, write their words and the date |

What differs from UBS:
- **Families before strategies.** A market enters the pool only when its collection holds on the unseen years in
  every round you required.
- **The pool is the builder's backtest**, read from Strategy Backtest History with the Data Horizon opened to today.
  A variant is a proposal until each member is checked in MetaTrader on the model its entry type needs (bar-open
  entries: Open prices; level entries: real ticks). Then rebuild the pool from those reports and solve again.
- **Near-copies.** A collection holds many records with the same trades. `pool.py` keeps one per (profit, trade count);
  the solver's correlation limit removes the rest.
- **Lots.** The base size is the record's `maxLots`; results scale with the lot only for fixed-lot strategies.
