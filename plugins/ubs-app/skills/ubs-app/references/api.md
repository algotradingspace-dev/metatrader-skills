# Call shapes we verified ourselves

The app's guide lists every path (`ubs_guide`). This file holds what the guide leaves out and we found by calling the
app (version 1.9, 9 Dec 2026). "Verified" = the call ran and answered as described. Anything else is marked.

## Answers

- Large answers are shaped by `select`, `limit` (default 40 list items) and `full`. Bulk such as day-by-day results
  is left out unless `full: true`.
- An answer is cut at about 100 KB and then arrives as broken JSON text. Ask for less: `select: "members.0"`,
  `select: "correlation.sources"`, or `a|b|c` for several keys.
- Errors come back as text: `the app answered 500: <reason>`. The reason is usually exact ("fill in the symbol and the
  in-sample window first", "the terminal is in use: optimization …", `KeyError: 'key'` names the missing body key).
- `login` and account numbers always read `[hidden]`.

## Status and lists (verified)

| Call | Answer |
|---|---|
| `GET /api/status` | `app.busy` (text or null), `app.current` (run id), `app.terminal_running`, `app.license.days_left`, `live.job` |
| `ubs_contexts` | a list: `{id, name, kind: run or collection, candidates, created, locked?}` |
| `GET /api/meta` | `strategies` (1 Breakout Support/Resistance, 2 Volatility Breakout, 3 Range Breakout), `lot_modes` (0, 9999, 999, 5555, 123), `models` (ohlc, ticks, everytick, open), `criteria`, `verdict_defaults`, `finetune_defaults`, `agents`, `speeds` |
| `GET /api/library/templates` | a list: `{path, group, product, name, inputs, optimized}` |
| `GET /api/test_accounts` | `accounts: [{id, server, settings: true for the account of Settings}]` |
| `GET /api/helpers` | the parallel test terminals |

## Starting an optimisation (verified; `scripts/payload.py` builds it, `scripts/pipeline.py` runs it)

1. `POST /api/parse_set {path}` (a template's path) or `{data, filename}` → `items` (every input:
   `{kind: param or comment, key, value, start, step, stop, flag}`), `data` (the set, base64, with missing inputs
   added), `strategy`, `swept`, `combinations`.
2. The payload, the same body for the next two calls:
   `{data, filename, edits: {<input>: {value, start, step, stop, flag}} for every param input, name, symbol, tf,
   date_from, date_to, model, mode: "genetic", criterion, agents: "local", strategy, lot_mode, lot_value, hist_max_dd,
   deposit, currency, leverage}`. `flag: "Y"` sweeps an input from `start` to `stop` by `step`.
3. `POST /api/prepare <payload>` → `notes` (what the app changed: it switches the info panel off, takes the lot from
   `lot_value`). Keep them.
4. `POST /api/runs <payload>` → the run starts; its id is in the answer or in `/api/status` `current` a moment later.
5. Follow with `/api/status` and `ubs_run <run> part: meta`. The percentage is MT5's own and can go backwards; `passes`
   reads 0 until the end.
6. `POST /api/runs/<run>/select {}` applies the default selection; `GET /api/runs/<run>/candidates` lists `candidates[].id`.

`POST /api/generate` (ranges for a market): answers "fill in the symbol and the in-sample window first" on an empty
body and refuses while the terminal is in use. **Not verified beyond that.** `payload.py build --auto` sends
`{symbol, tf, date_from, date_to, strategy, style, data, filename}` and saves the answer.

## A stress batch (verified)

- `POST /api/runs/<run>/tests {config}`. The config is `assets/batch-config.holdout.json` with `candidates` and the
  windows set. `B` = whole history (`model: "ticks"`, `speed: 1`), `A` = real ticks against OHLC on the unseen period.
- The answer does not carry the batch id: list `/api/runs/<run>/tests` (`select: "id|status|done|total|error"`) before
  and after, the new id is the batch.
- `ubs_batch run batch full: true` → `meta` (status, `notes`, `seconds`) and `scorecard.rows[]`:
  `{id, symbol, tf, overall, tests: {B: {report, verdict, shape, …}, A: {ohlc, ticks, ratio, verdict}}}`. A report has
  `net, pf, rf, trades, bal_dd, eq_dd, quality, yearly: {year: money}, r2, model, from, to`.
- Empty reports ("same port at once … attempt 2 of 3") are retried by the app; read `meta.notes`.

## The dossier (verified)

`GET /api/runs/<run>/dossier`: `strategies[]` (`key` = the swept inputs as JSON text, `symbol`, `tf`, `current_id`,
`overall`, `latest_verdicts` by config letter, `shape`) and `correlation`: `periods.daily|weekly|monthly.matrix` with
`points`, and `sources[<strategy key>] = {batch, key, window}`, the report a portfolio can take.

## Portfolios (verified up to reading; backtest and export not yet run by us)

| Call | Verified | Notes |
|---|---|---|
| `POST /api/portfolios {name}` | yes | answers the new `id` (a timestamp, no `pf-` prefix) |
| `POST /api/portfolios/<pf>/add {members: [{type: "run", run, batch, key}]}` | yes | `key` from the dossier's `sources`; answers `{added, skipped}`; a wrong key is skipped without an error |
| `GET /api/portfolios/<pf>?brief=1` | yes | members without bulk: `id, name, on, lot_mode, lots, risk, symbol, tf, window, is_window, numbers {net, pf, rf, dd, dd_bal, trades, r2}, sizing, spec, magic, source` |
| `GET /api/portfolios/<pf>` `select: "members.<n>"`, `full: true` | yes | adds `daily {YYYY.MM.DD: closed result}`, `entry_vols`, `trades_lite [[day, lots, result]]`; the daily sums equal the report's yearly figures |
| `GET /api/portfolios/<pf>/trades?ids=<member>` | yes | every trade: times, prices, `vol`, `profit`, `close_comment` (sl / tp), `open_balance` |
| `GET /api/portfolios/<pf>/readiness` | yes | per member `status` (e.g. `ready`), `now` (e.g. "fixed lots 0.10"), `can_rerun` |
| `GET /api/portfolios/<pf>/page_sizes` | yes | the sizes the page last showed: `mode`, `what`, `deposit`, `members[].sizing` |
| `GET /api/portfolios/<pf>/backtest` | yes | `backtest` (the last one: window, model, `expected {net, dd, trades}`), `history`, `running` |
| `POST /api/portfolios/<pf>/backtest`, `/export` | no | bodies as in the guide; `scripts/portfolio.py` sends `members: [{id, sizing: {kind: "lots", lots}}]` |

A member's `sizing` says how it was tested (`kind: lots`, `value: 0.1`, `compounded: false`). Results scale with the
lot only when the test was not compounded.
