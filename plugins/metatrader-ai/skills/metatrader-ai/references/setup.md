# Setting up MetaTrader 5 for AI

> Checked on MetaTrader 5 build 6380, Dec 2026. Labels can move between builds; if one is missing, look for the
> nearest match and say so rather than guessing.

## Three settings that look alike

| Where | What it is |
|---|---|
| **Tools › Options › MCP**, top part: **Enable internal server**, **Address**, **API Key** | MetaTrader's own MCP server for AI apps **outside** MetaTrader. The key is the password those apps send as `Authorization: Bearer <key>`. MetaEditor has the same tab for its code server |
| **Tools › Options › MCP**, the server list below | The other direction: MCP servers that MetaTrader's **own** assistant may call |
| **Tools › Options › AI Assistant** | Which model the built-in assistant uses and what it may do (trading, web, shell). Its **Trading** choice also applies to outside apps |

## Connect Claude Code (same PC)

1. Enable the terminal's server and generate its API key; do the same in MetaEditor for the code tools.
2. Set the keys as environment variables of the user that runs Claude Code, for example in PowerShell:
   `[Environment]::SetEnvironmentVariable('MT5_MCP_TOKEN', '<key>', 'User')` and the same for
   `MT5_METAEDITOR_MCP_TOKEN`. Restart Claude Code afterwards.
3. Add the project `.mcp.json` and the `.claude/settings.json` deny rules from SKILL.md (Code patterns).
4. Open MetaTrader (and MetaEditor), start Claude Code in the project and approve the two project servers when it
   asks (first use only). Run `/mcp`: both servers should be connected.
   Ask "list the MetaTrader tools you can use".

The servers listen on `127.0.0.1` only. Apps on the same PC reach them; nothing else does.

## Several terminals on one PC

Every terminal opens its server at the default ports (terminal 22346, MetaEditor 22345). The first one started takes
the port; the others cannot be reached and nothing tells you. Your AI may then be talking to a different terminal
(and account) than you think.

1. In each terminal, set its own **Address** (for example `127.0.0.1:22356` for the terminal, `22355` for its
   MetaEditor).
2. Restart that terminal and its MetaEditor: a new address takes effect only after a restart.
3. One `.mcp.json` entry per terminal, each with its own URL and key variable (`MT5_MCP_URL` overrides the default).
4. Before anything that matters, confirm the account with `get_trading_account_info`.

## From another PC (advanced)

Only if you know what you are doing: a Windows port forward on the MetaTrader PC (`netsh interface portproxy`) from
a LAN address to `127.0.0.1:<port>`, plus a firewall rule that allows that port from your own network only. Never
expose the port to the internet: the key is the only protection, and with Trading enabled it can place orders.

## Trading safety

| AI Assistant › Trading | Outside MCP clients |
|---|---|
| **Enabled** | Orders execute at once, no confirmation in the terminal; history reason **Expert** |
| **Manual confirmation** | Every order tool is refused ("trading is not permitted"), including order checks; no dialog appears |
| **Disabled** | Not tested; expected to refuse as well |

`terminal_get_info` reports `mcp_trade_allowed: true` in every case, so the AI cannot tell which is set. Also leave
**Dangerous shell operations** off, and deny the six order tools in your AI app.

## MetaTrader's AI Assistant on your own model

**Tools › Options › AI Assistant**: provider **OpenAI Compatible**, your endpoint and API key, **Refresh**, pick the
model. Any OpenAI-compatible gateway works, including a local model behind one. Local models can carry out multi-step
tester tasks correctly (set up, run, read the report); their commentary is less reliable than their numbers.

## Outside MCP servers inside the assistant

**Tools › Options › MCP** → **Add new MCP server** → **Endpoint** and **API key** → **OK**. For example the Algo
Trading Space connector: endpoint `https://mcp.algotradingspace.com`, key = an MCP token from the Account Tracker
(Pro or VIP). The assistant can then search the help centre, read your tracked accounts and so on.

## MetaQuotes' cloud MCP

`https://www.metatrader.com/mcp` is a separate MetaQuotes service with its own sign-in (OAuth). In Dec 2026 it could
not be added to claude.ai as a custom connector (no dynamic client registration; "Couldn't connect"). The local
servers above are the ones this skill uses.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Server not connected in `/mcp` | MetaTrader (or MetaEditor) not running; wrong port; key variable not set before Claude Code started |
| Connected, but wrong account or symbols | Another terminal holds the port: give each terminal its own address |
| MetaEditor tools missing | MetaEditor not open, or its server not enabled |
| Every order refused | Trading is on Manual confirmation (intended) |
| Server gone during a long optimization | The terminal is busy or was closed for the run; reconnect when it is back |
| Report numbers identical to the last run | The run failed; read `get_tester_journal` |
