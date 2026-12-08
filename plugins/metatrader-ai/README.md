# metatrader-ai

Work with MetaTrader 5's AI features from Claude Code: its own MCP servers (terminal and MetaEditor) and its built-in
AI Assistant.

## What it contains

- **Skill `metatrader-ai`**:
  - **Setup:** connect Claude Code to the terminal's and MetaEditor's servers, and fix the port race when several
    terminals run on one PC.
  - **Safety:** keep the AI away from real trades. The Trading setting decides it, the terminal's own flag can't be
    trusted, and Claude Code deny rules hide the order tools.
  - **Backtests and optimizations that tell the truth:** always read the tester journal, because a refused run
    returns the previous run's report. Optimization inputs appear only in the XML report.
  - **Write and compile Expert Advisors** through MetaEditor's server.
  - **MetaTrader's AI Assistant** on your own model, with outside MCP servers such as the Algo Trading Space connector.
- **How to backtest a strategy properly in MetaTrader 5**
  (`skills/metatrader-ai/references/metatrader-backtest.md`):
  - choose the model from the strategy: Open prices for bar-open strategies, real ticks for level entries, trailing
    stops and anything that fills inside a bar, never 1-minute OHLC;
  - equal settings, at least two brokers, a per-year comparison, and the spread-filter caveat.
- **Tool reference** (`references/tools.md`): the terminal's 107 and MetaEditor's 23 tools, grouped, with the ones
  that change something marked.
- **Script** `scripts/mt5mcp.py`: a small MCP client for scripts (Python 3.9+, standard library only).

There is no `.mcp.json` in this plugin. MetaTrader's servers listen only on the PC where it runs, and each terminal has
its own port and key, so you add them to your project yourself (below).

## Setup (on the PC where MetaTrader 5 runs)

1. MetaTrader 5: **Tools › Options › MCP**. Tick **Enable internal server**, then generate an **API Key**. Do the
   same in MetaEditor for the code tools.
2. Set **Tools › Options › AI Assistant › Trading** to **Manual confirmation**, unless you really want the AI to trade.
3. Put the keys in your environment, then restart Claude Code:

   | Variable | Required | Meaning |
   |---|---|---|
   | `MT5_MCP_TOKEN` | yes | API key of the terminal's MCP server |
   | `MT5_METAEDITOR_MCP_TOKEN` | for the code tools | API key of MetaEditor's MCP server |
   | `MT5_MCP_URL` | no | Default `http://127.0.0.1:22346/mcp`; set it if this terminal uses another port |
   | `MT5_METAEDITOR_MCP_URL` | no | Default `http://127.0.0.1:22345/mcp` |

4. Add the servers to your project's `.mcp.json`, and the deny rules for the order tools to `.claude/settings.json`.
   Both snippets are in the skill's "Code patterns" section.
5. Install: `/plugin install metatrader-ai@trader-skills`.
6. Start Claude Code in the project and approve the project's MCP servers when asked (first use only).
7. Check: `/mcp` shows `metatrader` (and `metaeditor`) connected; ask "list the MetaTrader tools you can use".

## Usage

Ask, for example:
- "Backtest MyEA on EURUSD H1 for 2025 with the right tick model, then check the tester journal."
- "Optimize StopLoss 100 to 300 step 50, save the XML report and show the five best passes with their inputs."
- "Write an EA that …, check its syntax, compile it and fix any errors."

All test results are hypothetical. Past performance does not guarantee future results.
