# The SBP MCP bridge: rate limits, circuit breaker, plan gates

`scripts/sbp.py` applies the waits below for every script. This page is for an agent that calls the tools directly, and
for reading a job's log.

## What the bridge is

The `ui_*` / `sbp_*` tools reach the SBP app through an MCP bridge (Sai). The bridge is **throttled per connection**: the
limit belongs to the bridge, not to the account, the plan or the app. Settings › SBP MCP server can show `Connected`
while the bridge is throttling.

Long operations (Generator, Walk Forward, Monte Carlo, Multi Market, collection Recalculate) are computed by the app. Once
started, they cost no bridge calls. Only *driving* the app is limited: start the run, then poll with
`ui_get_operation_status wait_seconds=15` (one call per poll) rather than repeated `ui_inspect`.

## Four failures, four different answers

| Symptom | Cause | What to do |
|---|---|---|
| `rate_limited` / HTTP 429 "Too many requests", often `retryAfter: N` | calls faster than the bridge allows (soft throttle) | wait N seconds, then make ONE call; never resend the batch |
| "Circuit breaker is open, connection attempt blocked" | repeated failures while throttled tripped a latch (hard lockout) | STOP. Every call during the cooldown keeps the latch set. Wait minutes (15-20 min observed, often ending with a "Connection not established" blip), then one cheap probe (`sbp_list_devices`); still open: wait longer |
| "Connection not established" | transient blip | one retry after a short wait |
| `plan-required` / `plan_denied` | the account's plan (e.g. the `.mq5` source is a Pro download) | never retry; tell the user |

Batching many `ui_*` calls in one turn is the main trigger. Make one call per turn, or a few with real spacing.

## What `sbp.py` does about it

- Every request of a key first waits for a shared hold (the file `hold` in the key's folder under `SBP_STATE_DIR`,
  default `~/.cache/sbp-mcp`), across all processes on the machine.
- 429 (an HTTP error or a `rate_limited` tool result): hold for the full `retryAfter`, then the same request is sent
  once more, up to 3 times.
- Circuit breaker (an HTTP error or a tool result): hold 5 minutes, then 10, then 20 while it keeps tripping; the level
  resets after the first successful call. The breaker result is returned to the caller, not retried: the caller's next
  request waits out the hold and is the probe. The log shows `sbp: bridge breaker hold until HH:MM:SS`.
- Plan gates and every other error come back unchanged and are never retried by `sbp.py`. Scripts with their own retry
  loops (`pv2.U`, `pv2.xport`) wait out a hold before each try, so they no longer feed the breaker, but they still spend
  their tries on a plan gate: read the error before raising `tries`.
- Not handled: when a hold ends, every waiting process sends its next request (spaced by `SBP_MIN_GAP`), so the probe is
  one call only when one job drives the device, which is the normal case.
