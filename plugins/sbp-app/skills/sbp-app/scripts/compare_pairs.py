"""The screen: per market and run, the share of profitable record-years on the unseen years after the training window, for
the run's own records, and their summed net. Reads what pv2.py wrote (collections/*.magics.json, years/<SYM>/<V>r<k>/).
  cd <run folder>; python3 -I compare_pairs.py     writes results/pairs.json and prints the table
PV2_FWD = the unseen years to judge (default 2022..2026); PAIRS = markets (default: every market with a magics file)."""
import json, os

HERE = os.path.abspath(os.environ.get('PV2_RUN') or os.getcwd())
FWD = (os.environ.get('PV2_FWD') or '2022,2023,2024,2025,2026').split(',')
_cd = os.path.join(HERE, 'collections')
PAIRS = (os.environ.get('PAIRS') or '').split() or sorted({f.split('-')[0] for f in (os.listdir(_cd) if os.path.isdir(_cd) else []) if f.endswith('.magics.json')})
V, MIN_RECS = os.environ.get('VARIANT') or 'T0', 10


def load(p):
    return json.load(open(p)) if os.path.exists(p) else None


def stats(m, k):
    tag = f'{m}-{V}r{k}'
    mag = load(os.path.join(HERE, 'collections', f'{tag}.magics.json'))
    if mag is None: return None
    out = {'records': len(mag), 'share': None, 'fwd_net': 0.0, 'by_year': {}}
    yrs = {}
    for y in FWD:
        d = load(os.path.join(HERE, 'years', m, f'{V}r{k}', f'{m}-{y}.collection.json'))
        if d: yrs[y] = {r['magicNumber']: r['backtestStats']['profit'] for r in d.get('records', [])}
    if len(mag) >= MIN_RECS and len(yrs) == len(FWD):
        nets = [yrs[y].get(x, 0.0) for x in mag for y in FWD]
        out['share'] = round(100 * sum(n > 0 for n in nets) / len(nets), 1)
        out['fwd_net'] = round(sum(nets), 0)
        out['by_year'] = {y: round(100 * sum(yrs[y].get(x, 0.0) > 0 for x in mag) / len(mag), 1) for y in FWD}
    return out


res = {m: {k: stats(m, k) for k in (1, 2, 3)} for m in PAIRS}
print('pair     run: share % of profitable record-years 2022-26 (records, forward net) | share profitable per year')
for m in PAIRS:
    for k, r in res[m].items():
        if r is None: continue
        sh = f"{r['share']:5.1f}" if r['share'] is not None else '  n/a'
        flag = ' CANDIDATE' if r['share'] is not None and r['share'] >= 55 and r['fwd_net'] > 0 else ''
        print(f"{m} r{k}: {sh} ({r['records']}, {r['fwd_net']:.0f}) | {r['by_year']}{flag}")
os.makedirs(os.path.join(HERE, 'results'), exist_ok=True)
json.dump(res, open(os.path.join(HERE, 'results', 'pairs.json'), 'w'), indent=1)
