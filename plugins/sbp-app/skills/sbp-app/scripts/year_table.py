#!/usr/bin/env python3
"""Year-by-year family verdict for a Strategy Builder Professional collection.

Inputs are collection exports (JSON written by the `ui_export_collection` tool):
  - one export made on the training window (the records' own training statistics), and
  - one export per unseen calendar year, made after setting the Data Horizon to that year and
    running Recalculate on the collection. Name them <label>.collection.json, e.g. 2023.collection.json.

Usage:
  python3 year_table.py --train train.collection.json --years years/ --forward 2022,2023,2024,2025,2026 \
      [--backward 2011,2012,...] [--one-per-structure] [--json out.json]

Prints, for each year, the share of records that are profitable and their summed net profit; the family verdict;
the strategy filter set against the number luck would pass; and the "next-year reads" (pick on the years so far,
read the next one). Python 3.9+, standard library only.
"""
import argparse
import json
import os
import sys


def load(path):
    with open(path, encoding='utf-8') as f:
        doc = json.load(f)
    return {r['magicNumber']: r for r in doc.get('records', [])}


def structure(rec):
    """Entry point, entry rules, exit point, exit rules and features, without their numbers."""
    st = rec['strategy']
    st = json.loads(st) if isinstance(st, str) else st
    pt = lambda x: f"{x['id']}:{x.get('logicRule')}"
    props = sorted(k + ('~trail' if k == 'stopLoss' and (v or {}).get('isTrailing') else '')
                   for k, v in (st.get('properties') or {}).items())
    return '|'.join([pt(st['entryPoint']), ','.join(sorted(pt(x) for x in st.get('entryRules', []))),
                     pt(st['exitPoint']), ','.join(sorted(pt(x) for x in st.get('exitRules', []))), ','.join(props)])


def p_at_least(ps, k):
    """Poisson-binomial: chance of at least k successes when success i has probability ps[i]."""
    dist = [1.0]
    for p in ps:
        nxt = [0.0] * (len(dist) + 1)
        for i, q in enumerate(dist):
            nxt[i] += q * (1 - p)
            nxt[i + 1] += q * p
        dist = nxt
    return sum(dist[k:])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--train', required=True, help='export made on the training window')
    ap.add_argument('--years', required=True, help='folder holding <label>.collection.json per unseen year')
    ap.add_argument('--forward', required=True, help='comma-separated labels of the years after training')
    ap.add_argument('--backward', default='', help='comma-separated labels of the years before training')
    ap.add_argument('--one-per-structure', action='store_true',
                    help='keep one record per structure (best training return/drawdown), as similar-rule detection would')
    ap.add_argument('--json', help='write the table and verdict to this file')
    a = ap.parse_args(argv)

    train = load(a.train)
    fwd = [y for y in a.forward.split(',') if y]
    back = [y for y in a.backward.split(',') if y]
    years = {}
    for y in back + fwd:
        path = os.path.join(a.years, f'{y}.collection.json')
        if not os.path.exists(path):
            sys.exit(f'missing {path}')
        years[y] = load(path)

    rows = []
    for magic, rec in train.items():
        b = rec['backtestStats']
        dd = b.get('maxDrawdown') or 0
        row = {'magic': magic, 'structure': structure(rec), 'train_net': b['profit'], 'train_dd': dd,
               'train_rdd': b['profit'] / dd if dd else 0.0}
        for y, recs in years.items():
            x = recs.get(magic)
            row[y] = None if x is None else {'net': x['backtestStats']['profit'], 'trades': x['backtestStats']['countOfTrades']}
        rows.append(row)
    if a.one_per_structure:
        best = {}
        for r in rows:
            if r['structure'] not in best or r['train_rdd'] > best[r['structure']]['train_rdd']:
                best[r['structure']] = r
        rows = list(best.values())
    n = len(rows)
    if not n:
        sys.exit('no records in the training export')
    missing = sum(1 for r in rows for y in years if r[y] is None)
    net = lambda r, y: (r.get(y) or {}).get('net', 0.0)

    print(f'{n} records, {len({r["structure"] for r in rows})} distinct structures'
          + (f'; {missing} record-years missing from the year exports (counted as 0)' if missing else ''))
    print('year     profitable          summed net')
    share = {}
    for y in back + fwd:
        pos = sum(net(r, y) > 0 for r in rows)
        share[y] = pos / n
        tag = 'back' if y in back else 'fwd '
        print(f'{tag} {y}  {pos:5d}/{n} = {100 * pos / n:5.1f} %  {sum(net(r, y) for r in rows):12.0f}')

    good = sum(share[y] > 0.5 for y in fwd)
    fsum = sum(net(r, y) for r in rows for y in fwd)
    need = len(fwd) - 1
    holds = good >= need and fsum > 0
    print(f'\nFAMILY: most records profitable in {good} of {len(fwd)} forward years; summed forward net {fsum:.0f} '
          f'-> {"HOLDS" if holds else "DOES NOT HOLD"} (rule: at least {need} years and a positive sum)')

    def passes(r):
        wins = sum(net(r, y) > 0 for y in fwd)
        gp = sum(max(net(r, y), 0) for y in fwd)
        gl = -sum(min(net(r, y), 0) for y in fwd)
        return wins >= need and (gp / gl if gl else 99) >= 1.2 and min(net(r, y) for y in fwd) >= -r['train_dd']

    surv = [r for r in rows if passes(r)]
    luck = n * p_at_least([share[y] for y in fwd], need)
    verdict = 'beats luck' if len(surv) > 1.5 * luck else 'no better than luck'
    print(f'FILTER: {len(surv)} records profitable in >= {need} of {len(fwd)} forward years, forward PF >= 1.2, '
          f'no year below -training drawdown; luck from the yearly shares alone: {luck:.1f} -> {verdict}')

    print('\nNEXT-YEAR READS (pick: profitable in every forward year so far; read the next year)')
    reads = []
    for i in range(2, len(fwd)):
        past, y = fwd[:i], fwd[i]
        pick = [r for r in rows if all(net(r, p) > 0 for p in past)]
        rest = [r for r in rows if r not in pick]
        f = lambda g: (sum(net(r, y) > 0 for r in g), len(g), sum(net(r, y) for r in g))
        pa, ra = f(pick), f(rest)
        reads.append({'past': past, 'year': y, 'picked': pa, 'others': ra})
        print(f'  {"+".join(past)} -> {y}: picked {pa[0]}/{pa[1]} profitable ({100 * pa[0] / max(pa[1], 1):.0f} %), '
              f'net {pa[2]:.0f} | others {ra[0]}/{ra[1]} ({100 * ra[0] / max(ra[1], 1):.0f} %), net {ra[2]:.0f}')

    if a.json:
        with open(a.json, 'w', encoding='utf-8') as f:
            json.dump({'records': n, 'share': share, 'holds': holds, 'forward_net': fsum, 'survivors': [r['magic'] for r in surv],
                       'luck': luck, 'reads': reads, 'rows': rows}, f, indent=1)


if __name__ == '__main__':
    main()
