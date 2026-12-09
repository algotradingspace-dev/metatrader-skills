"""Client for the UBS Optimizer's MCP server (the app must be open on its PC). No key; the address comes from
UBS_MCP_URL (default: the app on this PC, http://127.0.0.1:8765/mcp). Keeps large set-file payloads out of the chat.
  from ubs import Ubs; u = Ubs(); u.get('/api/status'); u.post('/api/prepare', {...}); u.call('ubs_batch', run=..., batch=..., full=True)"""
import json, os, urllib.request
URL = os.environ.get('UBS_MCP_URL', 'http://127.0.0.1:8765/mcp')


class Ubs:
    def __init__(self):
        self.sid = None; self.n = 0
        self._rpc('initialize', {'protocolVersion': '2025-03-26', 'capabilities': {}, 'clientInfo': {'name': 'ubs-holdout', 'version': '1'}})
        self._rpc('notifications/initialized', None, notify=True)

    def _rpc(self, method, params, notify=False):
        self.n += 1
        body = {'jsonrpc': '2.0', 'method': method}
        if params is not None: body['params'] = params
        if not notify: body['id'] = self.n
        h = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream'}
        if self.sid: h['Mcp-Session-Id'] = self.sid
        with urllib.request.urlopen(urllib.request.Request(URL, json.dumps(body).encode(), h), timeout=180) as r:
            self.sid = r.headers.get('Mcp-Session-Id') or self.sid
            raw = r.read().decode('utf-8', 'replace')
        if notify or not raw.strip(): return None
        if raw.lstrip().startswith('{'): return json.loads(raw)
        for line in raw.splitlines():
            if line.startswith('data:'):
                j = json.loads(line[5:])
                if 'result' in j or 'error' in j: return j
        return None

    def call(self, tool, **args):
        j = self._rpc('tools/call', {'name': tool, 'arguments': args})
        if 'error' in j: raise RuntimeError(json.dumps(j['error'])[:500])
        res = j['result']; txt = ''.join(c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text')
        if res.get('isError'): raise RuntimeError(txt[:800])
        try: return json.loads(txt)
        except Exception: return txt

    def get(self, path, **k): return self.call('ubs_api_get', path=path, limit=k.pop('limit', 5000), **k)
    def post(self, path, body=None, **k): return self.call('ubs_api_post', path=path, body=body or {}, limit=k.pop('limit', 5000), **k)
