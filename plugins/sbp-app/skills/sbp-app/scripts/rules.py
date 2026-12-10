"""The skill's strategy rules in one place, used by the scripts that select or pool strategies (pool.py).

- No new entries 22:00-02:00 server time: the strategy carries Entry Hours inside 02:00-21:59. At the daily rollover a
  broker's 00:00 bar often opens away from the previous close, trading pauses and spreads widen; strategies that buy
  that open show an edge no live account gets.
- Profit factor at least 1.5 on any figure that judges a strategy (training window, unseen data, MetaTrader).
- Return to drawdown (net profit / largest drawdown in money; MetaTrader's "recovery factor") at least 2: a default
  a run may change, saying why.
A run that needs another value says why in its run notes and passes it on the command line or in its config.
"""
import json

PF_FLOOR = 1.5
RDD_DEFAULT = 2.0
BLOCK_FROM, BLOCK_TO = '02:00', '21:59'   # the allowed entry window; 22:00-01:59 is blocked


def strategy_doc(s):
    return json.loads(s) if isinstance(s, str) else s


def entry_hours(strategy):
    """The strategy's Entry Hours feature, or None."""
    p = (strategy_doc(strategy) or {}).get('properties') or {}
    e = p.get('entryHours')
    return e if isinstance(e, dict) else None


def entry_block_ok(strategy):
    """True when the strategy can open trades only inside 02:00-21:59 (bar open, server clock)."""
    e = entry_hours(strategy)
    if not e: return False
    f, t = str(e.get('fromTime', '')), str(e.get('toTime', ''))
    return len(f) == 5 and len(t) == 5 and BLOCK_FROM <= f <= t <= BLOCK_TO


def with_entry_hours(strategy, frm=BLOCK_FROM, to=BLOCK_TO):
    """A copy of the strategy with Entry Hours set to frm-to (replacing any it had)."""
    s = json.loads(json.dumps(strategy_doc(strategy)))
    s.setdefault('properties', {})['entryHours'] = {'id': 'entryHours', 'fromTime': frm, 'toTime': to}
    return s


def verdict(pf, rdd, blocked_entries, min_pf=PF_FLOOR, min_rdd=RDD_DEFAULT):
    """Which rules a tested strategy meets. None for a figure that is unknown (counts as not met)."""
    v = {'pf_ok': pf is not None and pf >= min_pf,
         'rdd_ok': (rdd is not None and rdd >= min_rdd) if min_rdd else True,
         'no_entries_22_02': blocked_entries == 0 if blocked_entries is not None else None,
         'min_pf': min_pf, 'min_rdd': min_rdd}
    v['all'] = bool(v['pf_ok'] and v['rdd_ok'] and v['no_entries_22_02'])
    return v
