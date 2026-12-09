# ubs-app

Operate the UBS Optimizer desktop app from Claude Code through the app's own MCP server: MetaTrader 5 optimisations of
the UBS expert advisor, candidate selection, stress tests, portfolios and their export. Built for one-sentence goals:
"a portfolio of 5 uncorrelated strategies for a 10,000 account with a 4 % daily and 8 % overall loss limit and a 10 %
target, making 1-2 % a month".

## What it contains

- **Skill `ubs-app`**: the goal loop (decide the experiments, start them, read the results, decide again), the rules
  that keep a result honest (real ticks, a real hold-out, a pass weighed against the attempts behind it), and what to
  ask the user before touching.
- **Playbook** `references/goals.md`: the goal file, what to weigh for every decision, the gate, selection by
  correlation and drawdown overlap, sizing to a daily and an overall loss limit, the challenge simulation, the report.
- **Call shapes** `references/api.md`: what the app's guide leaves out (answer size cap, the optimisation payload,
  batch ids, the keys a portfolio member needs), each marked verified or not.
- **Scripts** (Python 3.9+, standard library only):
  - `goal.py`: the goal's bookkeeping. It decides nothing: it runs the plan you wrote and solves after each experiment.
  - `propfolio.py`: picks and sizes a portfolio from any pool of daily results. No app needed.
  - `portfolio.py`: pool from the app's reports, apply a variant, combined backtest, export.
  - `payload.py`, `pipeline.py`, `generator_market.sh`: build an optimisation payload, take it from start to a
    per-year verdict on the unseen period.

The app's manuals are not copied here: read them through the app (`ubs_manual`).

## Setup (on the PC where the UBS Optimizer runs)

1. Start the UBS Optimizer. In its **Settings** tab, card **AI assistant (MCP)**, tick the box that allows an AI
   assistant on this PC to use the app (it is off until you do). The card shows the address; it listens on the PC itself.
2. Working from another machine: forward the port yourself and set the address.

   | Variable | Required | Meaning |
   |---|---|---|
   | `UBS_MCP_URL` | no | Default `http://127.0.0.1:8765/mcp` |

3. Optional `skills/ubs-app/host.json` with commands for your PC: `close` and `restore` (free and give back the
   MetaTrader terminal the Optimizer needs), `log` (where a one-line note goes). Without it nothing is run.

## Status

| Part | State |
|---|---|
| Pool from the app, selection, sizing, simulation, report, applying sizes to a portfolio | run against the app |
| Building a payload from a library template, the stress batch config | run against the app |
| `pipeline.py` from start to verdict | run against the app, unattended |
| Ranges from the app's generator (`payload.py build --auto`, `generator_market.sh`) | payload built against the app; the first optimisation from it is running |
| Combined portfolio backtest and export through `portfolio.py` | not run yet: it runs once a portfolio passes the gate |

The first real use of an unconfirmed part is its test: read its output before relying on it.

Nothing here is trading advice. A backtest, an optimisation and a simulation describe the past; see the repository's
[DISCLAIMER](../../DISCLAIMER.md).
