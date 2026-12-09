"""Export one market's collection (no chart curves) to a file. Loads that collection first, because ui_export_collection
exports the ACTIVE collection, and checks the market inside the file.
  python3 export_collection.py <server> <SYMBOL> <PERIOD> <out.json>
Example: python3 export_collection.py "MetaTrader Demo" EURUSD H1 run/collections/EURUSD-H1.train.collection.json
Needs SBP_MCP_KEY (and SBP_DEVICE when more than one SBP tab is online); see sbp.py.
"""
import base64, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sbp import Sbp
PMIN = {'M1': 1, 'M5': 5, 'M15': 15, 'M30': 30, 'H1': 60, 'H4': 240, 'D1': 1440}


def slug(server): return re.sub(r'(?<=[a-z])(?=[A-Z])', '-', server).lower().replace(' ', '-')


def export(s, server, sym, per, out):
    s.ui('ui_navigate', destination='collection')
    r = s.ui('ui_click', target=f'load-collection-{slug(server)}-{sym.lower()}-{per.lower()}')
    time.sleep(3)   # the click answers "unverified" when that collection is already the active one: check the state instead
    act = (s.ui('ui_inspect', view='state').get('data', {}).get('values') or {}).get('active-collection')
    if act != f'{server} :: {sym} :: {per}': raise SystemExit(f'active collection is {act!r}: ' + json.dumps(r)[:200])
    buf, tid, off = b'', None, 0
    while True:
        a = dict(curves=False, offset=off, length=16384)
        if tid: a['transferId'] = tid
        r = s.ui('ui_export_collection', **a); d = r.get('data', r)
        if r.get('isError'): raise SystemExit(json.dumps(r)[:400])
        tid = d.get('transferId', tid); chunk = base64.b64decode(d.get('base64') or d.get('data') or d.get('window') or '')
        buf += chunk; off = d.get('nextOffset', off + len(chunk))
        if d.get('eof') or not chunk: break
    doc = json.loads(buf); recs = doc.get('records') or []
    mk = {(x['dataId']['server'], x['dataId']['symbol'], x['dataId']['period']) for x in recs}
    if mk != {(server, sym, PMIN[per])}: raise SystemExit(f'exported the wrong collection: {mk}')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); open(out, 'wb').write(buf)
    return recs


if __name__ == '__main__':
    if len(sys.argv) < 5: sys.exit(__doc__)
    s = Sbp()
    with s.own_device('export collection ' + sys.argv[2]):
        print(len(export(s, *sys.argv[1:5])), 'records ->', sys.argv[4])
