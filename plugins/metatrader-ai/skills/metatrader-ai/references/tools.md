# MetaTrader 5 MCP tools

> Recorded from MetaTrader 5 build 6380 (Dec 2026). Your build may differ: ask the AI to list its tools.
> ✱ = changes something (files, charts, settings, services, orders). Trading tools that place, change or close
> orders are marked **ORDER**: deny them unless you mean to trade (see SKILL.md).

## Terminal server (default port 22346): 107 tools

### Strategy Tester

| Tool | What it does |
|---|---|
| `get_tester_journal` | Read tester journal records, including main tester and tester-agent sources, for a required timezone-free local time interval. |
| `tester_close_result_window` ✱ | Close one completed tester result window by window_id from tester_list_result_windows. |
| `tester_get_configuration` | Return strategy tester configuration. |
| `tester_get_report` | Return report for a last completed strategy tester run as json, or save the report as json or xml to a file. |
| `tester_get_status` | Return the current status of strategy tester (started or stopped), progress and timing for a running tester job. |
| `tester_list_result_windows` | List open tester result windows, including floating windows. |
| `tester_prepare_config` ✱ | Create or update a strategy tester configuration file. |
| `tester_prepare_inputs` ✱ | Create or update Expert Advisor parameter file (.set) for strategy tester. |
| `tester_run_backtest` ✱ | Start a strategy tester backtest from a prepared configuration and return a run identifier. |
| `tester_run_optimization` ✱ | Start a strategy tester optimization run from a prepared configuration and return an optimization job identifier. |
| `tester_stop` ✱ | Stop a running strategy tester job identified by run_id. |
| `tester_wait` | Wait for a strategy tester job identified by run_id to finish. |

### Trading and account

| Tool | What it does |
|---|---|
| `get_trading_account_info` | Get trading account information from the connected MetaTrader 5 terminal account. |
| `get_trading_history_orders` | Get trading history of orders from the connected MetaTrader 5 terminal account for a datetime range. |
| `get_trading_history_positions` | Get trading history of positions from the connected MetaTrader 5 terminal account for a datetime range. |
| `get_trading_open_positions` | Get currently open trading positions and orders from the connected MetaTrader 5 terminal account. |
| `terminal_get_info` | Read terminal configuration, connection status, permissions and resource information. |
| `trade_check_market_order` | Checks whether a hypothetical buy or sell market order can be accepted for the connected MetaTrader 5 account under the current symbol, price, margin, volume co |
| `trade_check_pending_order` | Checks whether a hypothetical pending order can be accepted for the connected MetaTrader 5 account: buy_limit, sell_limit, buy_stop, sell_stop, buy_stop_limit o |
| `trade_close_by_position` **ORDER** | Close two opposite positions of the same symbol using the close-by operation. |
| `trade_close_single_position` **ORDER** | Close one existing position by position ticket. |
| `trade_delete_order` **ORDER** | Delete one existing pending order. |
| `trade_modify_sl_tp` **ORDER** | Modify stop loss and/or take profit of one existing position or one existing pending order. |
| `trade_order_calc_margin` | Calculate the margin required for a hypothetical buy or sell order using the connected MetaTrader 5 account and the current symbol trading conditions. |
| `trade_order_calc_profit` | Calculate the estimated profit or loss of a hypothetical buy or sell trade using the connected MetaTrader 5 account and the current symbol trading conditions. |
| `trade_send_market_order` **ORDER** | Send one buy or sell market order to the connected MetaTrader 5 terminal, optionally with stop loss and take profit. |
| `trade_send_pending_order` **ORDER** | Place one pending order in the connected MetaTrader 5 terminal: buy_limit, sell_limit, buy_stop, sell_stop, buy_stop_limit or sell_stop_limit, optionally with s |

### Charts, indicators and programs

| Tool | What it does |
|---|---|
| `chart_add_expert` ✱ | Add one expert advisor to an existing MetaTrader 5 chart identified by chart_id. |
| `chart_add_indicator` ✱ | Add one standard or custom indicator to an existing MetaTrader 5 chart identified by chart_id. |
| `chart_add_script` ✱ | Execute one compiled script on an existing MetaTrader 5 chart identified by chart_id. |
| `chart_apply_template` ✱ | Apply template for existing MetaTrader 5 chart by exact chart_id and name of existing template file. |
| `chart_close` ✱ | Close exactly one open MetaTrader 5 chart. |
| `chart_delete_template` ✱ | Permanently deletes one existing chart template .tpl file from data folder MQL5\Profiles\Templates. |
| `chart_get_indicator_state` | Returns the configuration and current runtime state of an indicator attached to an open MetaTrader 5 chart, including its inputs and visible buffer values order |
| `chart_get_properties` | Read display, navigation and color properties of an open MetaTrader 5 chart. |
| `chart_navigate` ✱ | Navigate an existing MetaTrader 5 chart. |
| `chart_object_create` ✱ | Queue creation of a chart object. |
| `chart_object_delete` ✱ | Queue deletion of one chart object by its exact name. |
| `chart_object_get` | Get the current state of one chart object by its exact name. |
| `chart_object_update` ✱ | Update the current settings of one chart object by its exact name. |
| `chart_objects_list` | List graphical objects on the specified chart, optionally filtered by subwindow, object type and literal name prefix. |
| `chart_open` ✱ | Open new MetaTrader 5 chart by exact symbol name and period. |
| `chart_remove_expert` ✱ | Remove expert advisor from an existing MetaTrader 5 chart identified by chart_id. |
| `chart_remove_indicator` ✱ | Remove one standard or custom indicator from an existing MetaTrader 5 chart identified by chart_id. |
| `chart_save_screenshot` ✱ | Render an existing MetaTrader 5 chart to a PNG file in MQL5\Files at the requested pixel dimensions. |
| `chart_save_template` ✱ | Save template for existing MetaTrader 5 chart by exact chart_id and name of template file. |
| `chart_set_properties` ✱ | Updates properties of an open MetaTrader 5 chart and synchronously reads back their actual values after the queued changes. |
| `chart_set_symbol_period` ✱ | Changes the symbol and period of an existing open MetaTrader 5 chart identified by chart_id. |
| `get_expert_advisor_parameters` | Get the parameters of a specified expert advisor. |
| `get_indicator_parameters` | Get the parameters of a specified indicator. |
| `get_script_parameters` | Get the parameters of a specified script. |
| `get_service_parameters` | Get the parameters of a specified service. |
| `list_available_indicators` | List indicators available to the connected MetaTrader 5 terminal. |
| `list_available_mql5_programs` | List mql5 programs available to the connected MetaTrader 5 terminal. |
| `list_open_charts` | List currently open MetaTrader 5 charts. |
| `profile_add` ✱ | Save the current set of open charts as a chart profile in the connected MetaTrader 5 terminal and select it. |
| `profile_apply` ✱ | Apply an existing chart profile in the connected MetaTrader 5 terminal. |
| `profile_delete` ✱ | Permanently delete one saved chart profile from the connected MetaTrader 5 terminal. |
| `profile_list` | List chart profiles available in the connected MetaTrader 5 terminal. |

### Market data

| Tool | What it does |
|---|---|
| `add_marketwatch_symbol` ✱ | Add an exact symbol name to the Market Watch window of the connected MetaTrader 5 terminal. |
| `get_chart_history` | Get historical chart data for a specified symbol and timeframe from the connected MetaTrader 5 terminal for a datetime range. |
| `get_chart_ticks_history` | Get historical tick data for a specified symbol from the connected MetaTrader 5 terminal for a datetime range. |
| `get_marketwatch_symbols` | Get the list of symbols currently available in the Market Watch window of the connected MetaTrader 5 terminal. |
| `market_book_get` | Return the current Depth of Market snapshot for an exact symbol from the connected MetaTrader 5 terminal, including available bid and ask levels, prices, volume |
| `market_book_subscribe` ✱ | Subscribe to Depth of Market updates for an exact symbol in the connected MetaTrader 5 terminal. |
| `market_book_unsubscribe` ✱ | Unsubscribe from Depth of Market updates for an exact symbol in the connected MetaTrader 5 terminal. |
| `remove_marketwatch_symbol` ✱ | Remove an exact symbol name from the Market Watch window of the connected MetaTrader 5 terminal. |

### News and economic calendar

| Tool | What it does |
|---|---|
| `economic_calendar_get_event_by_id` | Returns one MetaTrader 5 Economic Calendar event description by its id. |
| `economic_calendar_get_value_by_id` | Returns one dated MetaTrader 5 Economic Calendar event value by its id. |
| `economic_calendar_list_countries` | Returns the list of countries available in the MetaTrader 5 Economic Calendar, including each country’s identifier, name, code, currency, and related metadata w |
| `economic_calendar_list_events_by_country` | Returns the list of event descriptions available in the MetaTrader 5 Economic Calendar by country code. |
| `economic_calendar_list_events_by_currency` | Returns the list of event descriptions available in the MetaTrader 5 Economic Calendar by currency code. |
| `economic_calendar_list_values` | Returns the list of event values available in the MetaTrader 5 Economic Calendar for a datetime range. |
| `economic_calendar_list_values_last` | Returns the list of event values available in the MetaTrader 5 Economic Calendar since the calendar database status with a specified change_id. |
| `get_news_by_id` | Read one locally stored news item and its body by ID, without marking it as read. |
| `get_news_list` | Read news metadata for a time interval, newest first, then by descending ID. |

### Journals

| Tool | What it does |
|---|---|
| `get_expert_journal` | Read journal records produced by MQL5 programs for a required timezone-free local time interval. |
| `get_terminal_journal` | Read terminal journal records for a required timezone-free local time interval. |

### Alerts and services

| Tool | What it does |
|---|---|
| `alerts_create` ✱ | Create an alert in the connected MetaTrader 5 terminal. |
| `alerts_delete` ✱ | Delete one alert by its ID returned by alerts_list and save the alert list. |
| `alerts_list` | Lists alerts available in the connected MetaTrader 5 terminal, including their trigger configuration, notification channels, and current state. |
| `alerts_set_enabled` ✱ | Enable or disable one existing alert by its ID returned by alerts_list and save the alert list. |
| `alerts_update` ✱ | Update one existing alert by ID and save it. |
| `service_register` ✱ | Register a new instance of an existing compiled MQL5 service in the connected MetaTrader 5 terminal. |
| `service_start` ✱ | Enable and start one existing MQL5 service instance registered in the connected MetaTrader 5 terminal. |
| `service_status` | Return current status for one existing MQL5 service instance from the connected MetaTrader 5 terminal. |
| `service_stop` ✱ | Stop and disable one existing MQL5 service instance registered in the connected MetaTrader 5 terminal. |
| `service_unregister` ✱ | Unregister one existing MQL5 service instance from the connected MetaTrader 5 terminal. |
| `services_list` | Returns the service instances registered in the connected MetaTrader 5 terminal, including their current enabled and started states and metadata of the underlyi |

### Files and workspace

| Tool | What it does |
|---|---|
| `create_new_file` ✱ | Create a new workspace file with optional initial content and overwrite protection. |
| `create_new_folder` ✱ | Create a new workspace folder. |
| `delete_file` ✱ | Delete a single workspace file. |
| `delete_folder` ✱ | Delete a workspace folder. |
| `find_files_by_glob` | Find files and directories whose paths match a glob pattern relative to a selected root directory. |
| `find_files_by_name_keyword` | Find files by filename keyword when the exact path is unknown. |
| `get_time_information` | Get time information from the MetaTrader 5 terminal and the local computer. |
| `get_workspace_info` | Return workspace metadata, configured folders, compiler availability, permissions and community account. |
| `list_directory` | List files and directories under a workspace directory, with optional traversal depth and hidden-entry controls. |
| `read_binary_file` | Read binary bytes from a workspace file, optionally limited to a byte range. |
| `read_file` | Read text or bytes from a workspace file, optionally limited to a byte range. |
| `read_file_by_lines` | Read selected lines from a text workspace file. |
| `replace_text_in_file` ✱ | Replace literal case-sensitive text within a single line of a file while preserving the rest of the file unchanged. |
| `search_regex` | Search workspace files with a regular expression and return file locations with matching lines. |
| `search_text` | Search workspace files for literal text and return file locations with matching lines. |
| `send_web_request` ✱ | Send one outbound HTTP or HTTPS request and return the HTTP response status, headers and response body or output file metadata. |
| `write_binary_file` ✱ | Write binary data to a workspace file using hex encoded input, with auto directory creation, overwrite control and offset writing. |
| `write_file` ✱ | Replace the full content of a workspace file, with optional directory creation, encoding, and overwrite control. |

## MetaEditor server (default port 22345): 23 tools

### Code

| Tool | What it does |
|---|---|
| `build_project` ✱ | Run the full project build pipeline and return build status, diagnostics, outputs, and timing. |
| `compile_file` ✱ | Compile a single MQL5 source file and return compiler status, diagnostics, and generated output paths. |
| `format_source_code` ✱ | Format an MQL5 source file according to MetaEditor/MQL5 code style rules. |
| `list_open_documents` | List currently open MetaEditor documents, including source files, projects, databases, CSV and other supported document types. |
| `open_file_in_editor` ✱ | Open a workspace file in MetaEditor. |
| `syntax_check` | Run a syntax-only validation for a source file or project and return diagnostics without producing final artifacts. |

### Files and workspace

| Tool | What it does |
|---|---|
| `create_new_file` ✱ | Create a new workspace file with optional initial content and overwrite protection. |
| `create_new_folder` ✱ | Create a new workspace folder. |
| `delete_file` ✱ | Delete a single workspace file. |
| `find_files_by_glob` | Find files and directories whose paths match a glob pattern relative to a selected root directory. |
| `find_files_by_name_keyword` | Find files by filename keyword when the exact path is unknown. |
| `get_time_information` | Get current time information from the connected MetaTrader 5 terminal and the local computer. |
| `get_workspace_info` | Return workspace metadata, configured folders, compiler availability, permissions and community account. |
| `list_directory` | List files and directories under a workspace directory, with optional traversal depth and hidden-entry controls. |
| `read_binary_file` | Read binary bytes from a workspace file, optionally limited to a byte range. |
| `read_file` | Read text or bytes from a workspace file, optionally limited to a byte range. |
| `read_file_by_lines` | Read selected lines from a text workspace file. |
| `replace_text_in_file` ✱ | Replace literal case-sensitive text in a file while preserving the rest of the file unchanged. |
| `search_regex` | Search workspace files with a regular expression and return file locations with matching lines. |
| `search_text` | Search workspace files for literal text and return file locations with matching lines. |
| `send_web_request` ✱ | Send one outbound HTTP or HTTPS request and return the HTTP response status, headers and response body or output file metadata. |
| `write_binary_file` ✱ | Write binary data to a workspace file using hex encoded input, with auto directory creation, overwrite control and offset writing. |
| `write_file` ✱ | Replace the full content of a workspace file, with optional directory creation, encoding, and overwrite control. |
