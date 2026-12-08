---
name: metatrader-ai
description: >
  Works with MetaTrader 5's AI features: its MCP servers (terminal and MetaEditor), the built-in AI Assistant and
  outside MCP servers inside it. Runs backtests and optimizations that tell the truth, picks the tester model,
  writes and compiles EAs, keeps the AI away from real trades. Trigger: "MetaTrader MCP", "run a backtest in MT5",
  "Strategy Tester", "optimize the EA", "compile the EA", "MT5 AI Assistant".
---

# MetaTrader 5 and AI

## Purpose

MetaTrader 5 has its own MCP servers. MCP (Model Context Protocol) is how AI apps call tools in other programs. The
**terminal** server offers 107 tools (Strategy Tester, journals, charts, history, files, trading), and the
**MetaEditor** server 23 (write, check and compile MQL5). With them an AI app on the same PC, such as Claude Code, can
run the Strategy Tester, read its report and journal, and write and compile Expert Advisors. MetaTrader's own **AI
Assistant** can also run on a model of your choice and call outside MCP servers.

The tools are easy to call and easy to misread. A failed test looks like a success, the report does not say which
tick model ran, and the terminal tells the AI that trading is allowed even when it is not. This skill is the set of
checks that make the results trustworthy and the account safe.

## When to use / When NOT to use

Use when the user wants to:
- connect Claude Code (or another MCP client) to MetaTrader 5 or MetaEditor;
- run a backtest or an optimization through the MCP and report it;
- choose the tester model, compare tests across brokers or against another backtester;
- write, check and compile an Expert Advisor through MetaEditor's MCP;
- set up MetaTrader's AI Assistant with their own model or an outside MCP server;
- make sure an AI cannot place trades.

Do NOT use for:
- MQL5 language and API questions on their own (use `mql5-development` / `mql-developer`);
- analysing a finished report file without the MCP (use `metatrader-research`);
- the REST bridge `mt5-httpapi`, a different product;
- trading advice or placing live trades for the user.

## Core guidance

### Setup (once per terminal, on the PC where MetaTrader runs)

The servers listen on `127.0.0.1` only, so the AI app must run on the same PC (remote access needs a port forward:
`references/setup.md`).

1. MetaTrader 5: **Tools › Options › MCP** → tick **Enable internal server**, keep or change the **Address**, generate
   an **API Key**. MetaEditor has the same tab for its own server.
2. Default ports: terminal **22346**, MetaEditor **22345**. Every terminal on a PC opens its server on the same port
   and the first one started wins; the others are silently unreachable. Give each terminal its own ports, then
   restart that terminal and its MetaEditor (a new address takes effect only after a restart).
3. Put the keys in environment variables (`MT5_MCP_TOKEN`, `MT5_METAEDITOR_MCP_TOKEN`) and add the servers to the
   project's `.mcp.json` (snippet under Code patterns). The skill ships no `.mcp.json` of its own because port and key
   differ per terminal.
4. Check: with MetaTrader open, ask "list the MetaTrader tools you can use".

### Keep the AI away from real trades (before the first connection)

- Use a demo account while trying it.
- **Tools › Options › AI Assistant › Trading = Manual confirmation.** Outside MCP clients then cannot trade at all: an
  order is refused at once ("trading is not permitted"), no dialog, and even `trade_check_market_order` is refused.
  With **Enabled**, any client with the key opens and closes positions immediately, with no confirmation; those
  trades show reason **Expert** in the history.
- **The AI cannot see that setting**: `terminal_get_info` reports `mcp_trade_allowed: true` either way. Never tell the
  user trading is blocked because of that flag; ask them to check the tab.
- Leave **Dangerous shell operations** off.
- In Claude Code, deny the six order tools (`trade_send_market_order`, `trade_send_pending_order`,
  `trade_modify_sl_tp`, `trade_delete_order`, `trade_close_single_position`, `trade_close_by_position`) in the
  project's `.claude/settings.json`. Denied tools are not offered to the model at all. The tools carry no read-only or
  destructive marking, so a client cannot tell them apart by itself.
- Never place, change or close an order unless the user asked for that exact order, on that account.

### Every session

- **Call `get_workspace_info` first** (the server's own rule). It returns the read roots (`MQL5`, `Tester`, `Logs`,
  `Common`) and write roots (`MQL5`, `Common`). Paths outside them are refused; never work around a refusal.
- Paths are absolute Windows paths under those roots. Tester `.ini` and `.set` files go in `MQL5\Profiles\Tester`.

### Backtests that tell the truth

1. **Pick the model from the strategy, before testing** (`references/metatrader-backtest.md`): bar-open entry and exit
   → `open prices`; any level entry or exit, trailing stop or small target → `real ticks`; `every tick` only for
   labelled experiments; never `m1 ohlc` for anything that acts inside a bar.
2. `tester_prepare_config`: compiled `.ex5` path, symbol, timeframe, model, `from_date` / `to_date`
   (`YYYY-MM-DDTHH:MM:SS`, whole days, end after start), deposit, currency, leverage, `execution_delay` (0 to compare
   with another engine), `forward_mode` 0, `output_path` (`.ini`).
3. `tester_prepare_inputs` when inputs differ from the defaults: `name=value` lines; they are validated against the
   compiled EA. Pass its `.set` as `inputs_path`.
4. Note the local time, then `tester_run_backtest` with `wait: true` and a `timeout_sec`. A timeout returns while the
   test keeps running: `tester_wait` / `tester_get_status` with the `run_id`.
5. **Read the tester journal for the run** (`get_tester_journal`, from the noted time to now, local time of the
   terminal's PC). Only the journal tells the truth:
   - A test the EA refuses (OnInit returns `INIT_PARAMETERS_INCORRECT`) still answers `ok: true, status: stopped`,
     and `tester_get_report` then returns **the previous run's report**. The journal says "tester stopped because
     OnInit reports incorrect input parameters".
   - The journal names the model actually used ("generating based on real ticks"); the report does not.
   - Trust the report only when the journal shows this run finished ("Test passed" / final balance).
6. `tester_get_report` (JSON) gives a summary: profit, drawdowns, profit factor, recovery factor, Sharpe, trade counts
   and streaks. It has **no deal list and no history-quality line**. For trade-level work save the XML report.
7. Report every number with its model, symbol, broker data and window.

### Optimizations

- `tester_prepare_inputs` with `name=value||start||step||stop||Y` for the optimized inputs, `tester_prepare_config`
  with `optimization: true` and an `optimization_criterion` (`balance_max`, `profit_factor_max`, `drawdown_min`,
  `recovery_factor_max`, `sharpe_ratio_max`, …), then `tester_run_optimization`.
- It uses all cores of the PC. Read the journal as for a backtest.
- The JSON report lists every pass **without its input values**. Save the XML report
  (`tester_get_report file_format=xml path=…\MQL5\Files\….xml`) and read the inputs per pass from it.
- A pass the EA rejects shows as 0 trades, not as an error.
- The best pass of an optimization is fitted to that window. Judge it on dates the optimization never saw (a hold-out),
  on real ticks if it acts inside bars, and on a second broker.

### Write and compile (MetaEditor server)

- `write_file` into `MQL5\Experts\<folder>\<name>.mq5` (or `create_new_file`), then `syntax_check`, then `compile_file`.
  Errors come with file and line, as in MetaEditor (a missing `;` is reported on the following line).
- MetaEditor's server answers only while MetaEditor is running.
- Read the code before testing it; compile before `tester_prepare_config` (it needs the `.ex5`).

### MetaTrader's own AI Assistant

- **Tools › Options › AI Assistant**: provider **OpenAI Compatible**, your endpoint and key, **Refresh**, pick the model.
  Local models can run multi-step tester tasks correctly; check their opinions, not only their numbers.
- The server list on the **MCP** tab is the other direction: servers the assistant may call (**Add new MCP server**,
  **Endpoint**, **API key**). The Algo Trading Space connector works there (`https://mcp.algotradingspace.com` with an
  Account Tracker MCP token).
- The assistant's **Trading** choice also governs outside MCP clients (above).

### Good to know

- A long optimization or a closed terminal takes the MCP down with it; plan tester-heavy work and MCP work apart.
- MetaQuotes' cloud MCP (`www.metatrader.com/mcp`) is a different service with its own sign-in; it could not be added
  to claude.ai as a custom connector when tested (Dec 2026).
- One backtest on one broker is not a robustness test: hold-out dates, two brokers, the right model.

## Code patterns

Project `.mcp.json` on the PC that runs MetaTrader (keys from the environment):

```json
{
  "mcpServers": {
    "metatrader": {
      "type": "http",
      "url": "${MT5_MCP_URL:-http://127.0.0.1:22346/mcp}",
      "headers": { "Authorization": "Bearer ${MT5_MCP_TOKEN}" }
    },
    "metaeditor": {
      "type": "http",
      "url": "${MT5_METAEDITOR_MCP_URL:-http://127.0.0.1:22345/mcp}",
      "headers": { "Authorization": "Bearer ${MT5_METAEDITOR_MCP_TOKEN}" }
    }
  }
}
```

`.claude/settings.json` in the same project, so the model never sees the order tools:

```json
{
  "permissions": {
    "deny": [
      "mcp__metatrader__trade_send_market_order",
      "mcp__metatrader__trade_send_pending_order",
      "mcp__metatrader__trade_modify_sl_tp",
      "mcp__metatrader__trade_delete_order",
      "mcp__metatrader__trade_close_single_position",
      "mcp__metatrader__trade_close_by_position"
    ]
  }
}
```

A backtest with the journal check (tool calls written `tool {arguments}`; `<MT5>` = the data folder from
`get_workspace_info`):

```text
get_workspace_info    {}
tester_prepare_config {"mql5_program_path": "<MT5>\\MQL5\\Experts\\MyEA\\MyEA.ex5",
                       "symbol": "EURUSD", "timeframe": "H1", "model": "open prices",
                       "from_date": "2025-01-01T00:00:00", "to_date": "2026-01-01T00:00:00",
                       "deposit": 10000, "deposit_currency": "USD", "leverage": 100,
                       "execution_delay": 0, "forward_mode": 0,
                       "output_path": "<MT5>\\MQL5\\Profiles\\Tester\\MyEA_EURUSD_H1_2025.ini"}
tester_prepare_inputs {"mql5_program_path": "<MT5>\\MQL5\\Experts\\MyEA\\MyEA.ex5",
                       "parameters": ["StopLoss=150", "TakeProfit=300"],
                       "output_path": "<MT5>\\MQL5\\Profiles\\Tester\\MyEA_EURUSD_H1_2025.set"}
get_time_information  {}                       # note the local time before the run
tester_run_backtest   {"config_path": "...MyEA_EURUSD_H1_2025.ini", "inputs_path": "...MyEA_EURUSD_H1_2025.set",
                       "wait": true, "timeout_sec": 600}
get_tester_journal    {"datetime_from": "<noted local time>", "datetime_to": "<now>", "limit": 200}
                      # refuse the report unless this run passed; read the model line
tester_get_report     {"run_id": "<run_id>"}
```

Scripted calls from a terminal: `scripts/mt5mcp.py` (standard library only; URL and key from the environment):

```bash
python3 scripts/mt5mcp.py terminal tools
python3 scripts/mt5mcp.py terminal call get_workspace_info '{}'
python3 scripts/mt5mcp.py metaeditor call syntax_check '{"path": "C:\\...\\MQL5\\Experts\\MyEA\\MyEA.mq5"}'
```

## Common mistakes

- **Trusting the report without the journal.** A refused run returns the previous run's report.
- **Believing `mcp_trade_allowed`.** It is true whatever the Trading setting is.
- **Testing a level-entry or trailing-stop EA on 1-minute OHLC**, or a bar-open EA on anything but open prices.
- **Reporting an optimization's best pass as a result** without a hold-out and a second broker.
- **Reading inputs from the JSON optimization report.** They are only in the XML report.
- **Two terminals on one port.** The AI silently talks to whichever started first: check the account in
  `get_trading_account_info` before anything that matters.
- **Skipping `get_workspace_info`**, or trying to reach files outside the allowed roots.
- **Leaving the order tools available** to an AI that only needs the tester.

## References

| File | Contents | Read when |
|---|---|---|
| `references/metatrader-backtest.md` | How to backtest a strategy properly in MetaTrader 5: model from the strategy, equal settings, two brokers, per-year comparison, the spread-filter caveat | Before any test you will report |
| `references/setup.md` | Connecting Claude Code, several terminals, remote access, the AI Assistant's own model, outside servers in the assistant | Setting up or debugging a connection |
| `references/tools.md` | The terminal's 107 and MetaEditor's 23 tools, grouped, with the ones that change things marked | Looking for a tool |
| `scripts/mt5mcp.py` | Small MCP client for scripts and checks | Scripted work outside the AI app |

MetaQuotes' MQL5 reference is at https://www.mql5.com/en/docs; the `mql5-development` plugin's `mql5-docs-lookup`
skill searches it. All test results are hypothetical; past performance does not guarantee future results.
