# Driving SBP through its Sai MCP server

> **Last verified:** 2026-12-07. Identifiers are stable but the app adds pages; `ui_list_screens` lists them and
> `ui_find {"query": "..."}` finds a handle by its label. Never guess an identifier.

## Before the first call

- `sbp_list_devices`: your tab must be online. Several online: use the one the user named (its label, also set as
  `SBP_DEVICE` for `scripts/sbp.py`); if nobody named one, ask. Never drive a tab someone else may be using.
- One driver per device. A second assistant or script on the same tab navigates pages away mid-job.
- Calls share one key and one rate limit. Pace bursts; on HTTP 429 wait and retry. Scripts go through
  `scripts/sbp.py`, which does both and locks the device.

## The loop: inspect, act, verify

| Tool | Use |
|---|---|
| `ui_navigate {"destination": ...}` | `generator`, `collection`, `strategy-editor`, `data-horizon`, `data-statistics`, `data-import`, `strategy-monte-carlo`, `strategy-multi-market`, `strategy-walk-forward`, `strategy-optimizer` |
| `ui_inspect {"view": "state"}` | `data.values` (numbers, flags), `data.tables`, `data.domain` (the page's document) |
| `ui_set_option {"option", "value"}` | Values as strings: `"true"`, `"2017-01-01"`, `"30"` |
| `ui_click {"target"}` | Buttons and loaders by handle |
| `ui_apply_document {"target", "document"}` | Whole documents, all or nothing: `generator-config`, `strategy`, `collection-records`, `workflow`, run documents (`monte-carlo-run`, `multi-market-run`, `walk-forward-run`, `optimizer-run`) |
| `ui_get_operation_status {"wait_seconds": 15}` | Wait on a background job |
| `ui_export_collection` | The active collection as JSON, in chunks |
| `ui_export_expert` | One strategy as MQL5 source or a compiled expert advisor |
| `kb_search`, `kb_read`, `sbp_help` | The vendor's documentation |

Outcomes: `completed` and `unchanged` succeed; `invalid` applied nothing (read `data.issues`, which usually names
the right field); `blocked` means the page owns its state right now (wait until `busy` is false; never fall back to
setting single controls). `unverified` after a click: read the state to see what happened.

## Pages and identifiers

**Generator.** Its market is its own: `market-server`, `market-symbol`, `market-period`. After setting them, wait
until `generator-market-full` and `generator-data-summary` name the new market. State keys: `generator-running`,
`generator-data-summary` (shows the horizon: check it before every start), `generator-calculated`,
`generator-accepted`, `generator-seed`, `generator-outcome`, `generator-target-collection-count` ("557 / 1000",
parse the number), `-added`, `-refused`, `-pruned`, `-correlated`, `-duplicates`. Start: `start-generator`.

**Data Horizon.** `max-bars-enabled`, `duration-enabled`, `start-time-enabled`, `start-time`,
`trade-start-enabled`, `trade-start`, `end-time-enabled`, `end-time` (exclusive), `timezone-enabled`,
`timezone-index` (the label text as listed on the page). Saves on leave: navigate away and back, then read
`data.domain.settings` (`startTime`, `tradeStartTime`, `endTime` in ms).

**Collection.** One collection per server, symbol and period. Load: `load-collection-<server>-<symbol>-<period>`
(lower case; a server name in camel case becomes hyphenated, e.g. `MetaTrader Demo` → `meta-trader-demo`).
Check `active-collection` ("Server :: SYMBOL :: H1"). `recalculate-collection` runs a background job
(`collection-recalculate-running`). Options in the reference on settings.

**Export.** `ui_export_collection {"curves": false, "offset": 0, "length": 16384}` returns a `transferId`, a
base64 chunk and `nextOffset`; repeat with the `transferId` until `eof`. It exports the **active** collection: load
it first and check `dataId` (server, symbol, period in minutes) inside the file. Large collections can time out on
the first try: retry the export, not the job.

Each exported record has `magicNumber` (stable id), `dataId`, `backtestStats` (`profit`, `profitFactor`,
`countOfTrades`, `maxDrawdown`, `maxDrawdownPercent`, ...) and `strategy` (the strategy document as a JSON string).

**Expert export.** `ui_export_expert {"document": <strategy>, "market": <dataId>, "artifacts": ["compiled"],
"delivery": "url"}` returns a download URL. Compilation has an hourly quota: check a strategy with `ui_inspect_expert` first (no quota) and reuse
files.

## Background jobs

Generator, recalculation, Monte Carlo, Multi Market, Walk Forward and Optimizer run in the background. Start, then
call `ui_get_operation_status {"wait_seconds": 15}` until idle, then read the page's state. Flags: `generator-running`,
`collection-recalculate-running`, `mc-running`, `mm-running`, `wf-running`, `optimizer-running`. Do not reload the
tab during a job; leaving a page is fine.

## Deleting

The connector refuses deletions unless the user ticks "Allow destructive actions" in the app's MCP settings.
Delete only what the user approved, export a backup first, and ask the user to untick it afterwards.
