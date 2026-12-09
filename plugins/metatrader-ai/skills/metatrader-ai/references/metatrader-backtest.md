# How to backtest a strategy properly in MetaTrader 5

> Applies to any expert advisor, and in particular to strategies exported from Strategy Builder Professional.
> The model choice comes from the strategy itself, before anything is queued.

## 1. Choose the tester model from the strategy

Read how the strategy enters and exits. For an SBP export, read the record's `strategy` document: `entryPoint.id`,
`exitPoint.id`, the exit rules and the protections in `properties`.

| The strategy… | Model | Why |
|---|---|---|
| enters and exits only at the bar open (`barOpen` entry and exit point); fixed stop loss / take profit in pips are fine | **Open prices only** | It decides once per bar on closed bars. Every other model only adds run time; the builder's bar model matches it closely |
| has any level entry or exit (bands, channels, moving average, fractal, previous high/low, round numbers: anything that fills inside a bar), a trailing stop, or a target small against the bar range | **Every tick based on real ticks** | The result is made inside bars. Only real ticks show where the robot really fills. The report's History Quality must read **real ticks at 95 % or more** |
| is an experiment and real ticks are missing or too slow | Every tick (generated ticks) | Allowed for experiments only. Write the model next to every number. It can overstate tight trailing exits |

Never **1-minute OHLC** for anything that acts inside a bar. With four synthetic ticks a minute a level-entry robot
fills far beyond its level, so the test understates it; for tight trailing exits the same model can overstate a robot
many times over. It is wrong in both directions, so no 1-minute OHLC number can be trusted for these strategies.

Rules that keep the model honest:
- Decide the model before the first test and keep it for the whole study. Changing it after seeing a result is
  choosing the result.
- A bar-open robot that "Open prices only" refuses to run (for example a D1 export that reads H1 bars) is **not
  tested**. Report it as not tested; do not quietly move it to another model.
- If the broker has no real ticks for part of the window, that part is not tested on real ticks. Say so.
- Through the MCP, the JSON report does not name the model: confirm it in the tester journal ("generating based on
  real ticks") for every run you report.

## 2. Make the settings equal

A comparison with the builder (or with another tester) means nothing unless the settings are the same.

| Setting | Must equal |
|---|---|
| Symbol, timeframe | the market the strategy was built for |
| Window | the window you are judging. For research, the **hold-out years only**; the training window is used once, for the fidelity check of a template |
| Deposit, account currency, leverage | the builder's Settings (for example 10,000 USD, 1:100) |
| Lot size / sizing | the strategy's own; check the inputs of the exported robot |
| Costs | spread from the broker's history; commission and swap as the broker charges them. The builder charges the commission and swap set in its Symbol Settings; a demo server may charge no commission at all, which makes its results the optimistic ones. Set the builder's costs to what the real broker charges, or report the difference |
| Execution delay | zero latency when comparing with the builder; a random delay is an extra stress test, labelled |

Turn off optimisation and visual mode; the tester's own "forward" split is not used (the hold-out is chosen by
dates).

## 3. Test on at least two brokers

Run the same robot, model and window on at least two brokers' data. One broker's history can carry gaps, a different
clock (summer time switches on different dates), or spreads that block a filter. A result that holds on one broker
only is a property of that feed, not of the strategy.

## 4. Compare per year and per broker, not only totals

For each year and each broker, put side by side: trades, net profit, and the builder's own figures for the same
year (from a collection recalculated on that year).

- **Trade counts first.** Open-prices tests of bar-open strategies should land within a few trades of the builder per
  year. A level-entry robot on real ticks differs more, but the same years should be busy and quiet on both sides.
- **A year (or month) with no trades on one broker** where the other trades normally is not a market fact: it is a
  spread filter or missing history. Look at the strategy's spread protection first.
- **The spread-filter caveat.** SBP's "Max spread protection" is set in points. A value that is generous on one
  broker can block every entry on another whose spread is wider for weeks at a time. Set it from the spread the
  broker you will trade actually quotes (check the tester's spread over the window), or remove it for the comparison
  and report the result both ways. Always report the filter value next to the result.
- **Training-window gaps are partly selection.** Strategies picked for their builder profit carry the builder's luck;
  on the training window MetaTrader will usually pay less. The fair comparison is on data nothing was selected on: the
  hold-out.
- **Trade by trade**, when totals disagree: match deals by time and direction, then count entry-price differences
  (a level fill in the builder against a market fill after a tick crosses the level), "flips" (a trade that reaches
  its target in one engine and its stop in the other) and unmatched trades. After a flip the two sides hold different
  positions, so their later trades differ too.

## 5. Report

- Every number carries its model, broker data and window: "real ticks, broker A, 2025-01-01 to 2026-12-01".
- Family first, then single strategies; say what was not done or not tested.
- A gap between the builder and MetaTrader is reported with screenshots of both and proof that the settings were
  equal (section 2), not explained away.

## Checklist

- [ ] Model chosen from the strategy's entry and exit before queueing; never 1-minute OHLC
- [ ] Real-tick reports read real ticks at a History Quality of 95 % or more
- [ ] Deposit, currency, leverage, sizing equal to the builder; costs checked on both sides
- [ ] Hold-out window only (training window only for a template's fidelity check)
- [ ] At least two brokers
- [ ] Trades and net compared per year and per broker; zero-trade periods explained
- [ ] Spread filter value checked against the broker's spread and reported
- [ ] Model, broker and window next to every number
