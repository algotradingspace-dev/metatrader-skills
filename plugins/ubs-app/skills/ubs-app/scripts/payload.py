#!/usr/bin/env python3
"""payload.py: build what an optimisation needs, from the app's own library, for any market. Starts nothing in MT5
(except --auto, whose volatility probe is a short MT5 job: the terminal must be free).

  payload.py templates                         the optimisation templates of the library, with their strategy
  payload.py build --symbol AUDUSD --tf H1 --template "Advanced Scalper" --from 2020.01.01 --to 2024.11.30
                   [--auto [--style scalper|intraday|swing]]     ranges measured for this market by the app's generator
                   [--set Exit_stop=15:1:100 ...]                 one input: K=value fixes it, K=start:step:stop sweeps it
                   [--model ohlc] [--criterion recovery] [--lots 0.1] [--name "..."] --out x.payload.json
  payload.py batch --cut 2024.11.30 [--history-from 2020.01.01] [--to today] [--model ticks] --out x.batch-config.json

The payload is the body of POST /api/prepare and POST /api/runs:
  {data (the set file, base64, from /api/parse_set), filename, edits {input: {value, start, step, stop, flag}} for EVERY
   input of the set, name, symbol, tf, date_from, date_to, model, mode, criterion, agents, strategy, lot_mode, lot_value,
   hist_max_dd, deposit, currency, leverage}
The batch config is the pattern of assets/batch-config.holdout.json with the windows set: config "B" = the whole
history on real ticks (the page's test A), config "A" = real ticks against OHLC on the unseen period (the page's test B).

A library template fits the market it was made for. On another market its distances are wrong: use --auto (the
app measures the market and rescales), or scale from a tested payload with m1_range.py --scale. Never start a
template unchanged on another symbol."""
import argparse, datetime as dt, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from ubs import Ubs
K5 = ('value', 'start', 'step', 'stop', 'flag')

def templates(u): return u.get('/api/library/templates')
def pick(u, want):
    t = [x for x in templates(u) if want.lower() in (x['product'] + ' / ' + x['name']).lower()]
    if len(t) != 1: sys.exit(f"{len(t)} templates match {want!r}: " + '; '.join(x['product'] + ' / ' + x['name'] for x in (t or templates(u))))
    return t[0]

def build(a):
    u = Ubs(); t = pick(u, a.template)
    ps = u.post('/api/parse_set', {'path': t['path']}, full=True)
    items = [i for i in ps['items'] if i['kind'] == 'param']; data = ps['data']; notes = []
    if a.auto:                                               # the app's generator; its answer is kept beside the payload
        body = {'symbol': a.symbol, 'tf': a.tf, 'date_from': a.date_from, 'date_to': a.date_to, 'strategy': ps['strategy'],
                'style': a.style, 'data': data, 'filename': t['name']}
        g = u.post('/api/generate', body, full=True)
        json.dump(g, open(a.out + '.generate.json', 'w'), indent=1)
        if isinstance(g, dict) and isinstance(g.get('items'), list):
            items = [i for i in g['items'] if i.get('kind', 'param') == 'param']; data = g.get('data', data)
            notes.append('ranges from the generator (' + a.style + ')')
        else:
            sys.exit(f"the generator answered something this script does not know yet (kept in {a.out}.generate.json): "
                     f"{list(g.keys()) if isinstance(g, dict) else str(g)[:200]}")
    edits = {i['key']: {k: i.get(k) for k in K5} for i in items}
    for s in a.set or []:
        k, v = s.split('=', 1)
        if k not in edits: sys.exit(f'{k} is not an input of this set')
        if ':' in v:
            st, step, stop = v.split(':'); edits[k].update(value=st, start=st, step=step, stop=stop, flag='Y')
        else: edits[k].update(value=v, flag='N')
    swept = [k for k, e in edits.items() if e.get('flag') == 'Y']
    name = a.name or f"{a.symbol} {t['product'].split('/')[-1].strip()} IS {a.date_from[:4]}-{a.date_to[:4]} {a.model.upper()}"
    pay = {'data': data, 'filename': t['product'].split('/')[-1].strip() + ' - ' + t['name'], 'edits': edits, 'name': name,
           'symbol': a.symbol, 'tf': a.tf, 'date_from': a.date_from, 'date_to': a.date_to, 'model': a.model, 'mode': 'genetic',
           'criterion': a.criterion, 'agents': 'local', 'strategy': ps['strategy'], 'lot_mode': 0, 'lot_value': str(a.lots),
           'hist_max_dd': '', 'deposit': '10000', 'currency': 'USD', 'leverage': '100'}
    json.dump(pay, open(a.out, 'w'))
    print(json.dumps({'out': a.out, 'template': t['product'] + ' / ' + t['name'], 'strategy': ps['strategy'], 'inputs': len(edits),
                      'swept': swept, 'notes': notes}, indent=1))

def batch(a):
    cfg = json.load(open(os.path.join(HERE, '..', 'assets', 'batch-config.holdout.json')))
    to = a.to or dt.date.today().strftime('%Y.%m.%d'); c = dt.date(*map(int, a.cut.split('.'))) + dt.timedelta(1)
    cfg['B'].update({'enabled': True, 'from': a.history_from, 'to': to, 'model': a.model, 'speed': 1})
    cfg['A'].update({'enabled': True, 'from': c.strftime('%Y.%m.%d'), 'to': to, 'speed': 1})
    json.dump(cfg, open(a.out, 'w'), indent=1); print(json.dumps({'out': a.out, 'B': cfg['B'], 'A': cfg['A']}))

if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('templates')
    b = sub.add_parser('build'); b.add_argument('--symbol', required=True); b.add_argument('--tf', default='H1')
    b.add_argument('--template', required=True); b.add_argument('--from', dest='date_from', required=True); b.add_argument('--to', dest='date_to', required=True)
    b.add_argument('--auto', action='store_true'); b.add_argument('--style', default='scalper'); b.add_argument('--set', action='append')
    b.add_argument('--model', default='ohlc'); b.add_argument('--criterion', default='recovery'); b.add_argument('--lots', default='0.1')
    b.add_argument('--name'); b.add_argument('--out', required=True)
    c = sub.add_parser('batch'); c.add_argument('--cut', required=True); c.add_argument('--history-from', default='2020.01.01')
    c.add_argument('--to'); c.add_argument('--model', default='ticks'); c.add_argument('--out', required=True)
    a = ap.parse_args()
    if a.cmd == 'templates':
        for t in templates(Ubs()): print(f"{t['group']} | {t['product']} | {t['name']} | {t['optimized']} swept of {t['inputs']}")
    elif a.cmd == 'build': build(a)
    else: batch(a)
