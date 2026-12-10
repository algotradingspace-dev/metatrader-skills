"""Client for Strategy Builder Professional's Sai MCP server, safe to use from several processes at once.

Why a client at all: one MCP key has ONE rate limit, and one SBP browser tab is ONE device. Every script that uses the
key shares both. A burst of requests (for example a documentation crawl) can get a running job rate-limited (HTTP 429)
and break it, and two scripts driving the same tab navigate each other's pages away ("exactly one ui_* call runs at a
time per device"). So this client:
  - paces every request of a key across all processes on this machine and waits out HTTP 429;
  - holds every process through a rate limit (the full retryAfter) and a circuit breaker (5, 10, 20 minutes),
    and never retries a plan gate (references/bridge-limits.md);
  - lets exactly one ui_* call run at a time per device (file lock);
  - lets a long job own the device (`with s.own_device('what for'):`); other scripts then refuse to drive the UI
    instead of silently navigating the page away.

Configuration (environment variables; the key is never printed):
  SBP_MCP_KEY      required. Your key from SBP > Settings > SBP MCP server.
  SBP_DEVICE       optional. The device to drive: its label as shown in SBP's MCP settings, or its deviceId.
                   Needed as soon as more than one SBP tab is online for your account.
  SBP_MCP_URL      optional. Default https://sai.forexsb.com/mcp
  SBP_MIN_GAP      optional. Seconds between two requests of this key, all processes together. Default 0.35
  SBP_STATE_DIR    optional. Where the pacing and device locks live. Default ~/.cache/sbp-mcp

Library:
  from sbp import Sbp
  s = Sbp()
  s.call('kb_search', query='trailing stop')      # server tools need no device
  s.ui('ui_inspect', view='state')                # ui_* call on the selected device, under the device lock
  with s.own_device('generator run EURUSD H1'):   # a job of many calls owns the app
      s.ui('ui_navigate', destination='generator')

Command line (Python 3.9+, standard library only):
  python3 sbp.py tools | devices | who | call <tool> '<json args>'
"""
import contextlib, hashlib, json, os, sys, time, urllib.error, urllib.request

URL = os.environ.get('SBP_MCP_URL', 'https://sai.forexsb.com/mcp')
MIN_GAP = float(os.environ.get('SBP_MIN_GAP', '0.35'))
STATE_ROOT = os.path.expanduser(os.environ.get('SBP_STATE_DIR', '~/.cache/sbp-mcp'))
BREAKER_TEXT = 'circuit breaker is open'

if os.name == 'nt':
    import msvcrt

    def _lock(f, block=True):
        f.seek(0)
        while True:
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); return
            except OSError:
                if not block: raise BlockingIOError
                time.sleep(0.1)

    def _unlock(f):
        f.seek(0)
        with contextlib.suppress(OSError): msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
else:
    import fcntl

    def _lock(f, block=True):
        fcntl.flock(f, fcntl.LOCK_EX if block else fcntl.LOCK_EX | fcntl.LOCK_NB)

    def _unlock(f):
        fcntl.flock(f, fcntl.LOCK_UN)


def _key():
    k = os.environ.get('SBP_MCP_KEY', '').strip()
    if not k:
        raise SystemExit('SBP_MCP_KEY is not set. Create a key in SBP > Settings > SBP MCP server and export it '
                         'in your shell profile (never paste it into a chat or a command line).')
    return k


class DeviceBusy(RuntimeError):
    pass


class Sbp:
    def __init__(self, timeout=90, device=None):
        self.sid = None; self.n = 0; self.timeout = timeout; self._k = _key(); self._own = False
        self._want = device or os.environ.get('SBP_DEVICE') or None; self._dev = None
        # state is per key, so two keys on one machine do not slow each other down
        self.state = os.path.join(STATE_ROOT, hashlib.sha256(self._k.encode()).hexdigest()[:12])
        os.makedirs(self.state, exist_ok=True)
        r = self._rpc('initialize', {'protocolVersion': '2025-03-26', 'capabilities': {},
                                     'clientInfo': {'name': 'sbp-skill', 'version': '1'}})
        if 'error' in r:
            raise SystemExit(f"Sai MCP refused the connection: {r['error'].get('code')} (check SBP_MCP_KEY)")
        self.info = r.get('result', {})
        self._rpc('notifications/initialized', None, notify=True)

    # ---- bridge holds (references/bridge-limits.md) ----
    # A 429 / rate_limited is a soft throttle: wait retryAfter, then one call. "Circuit breaker is open" is a hard lockout
    # that every further call keeps latched. Both set a hold that EVERY process of this key waits out before its next
    # request; the breaker backs off 5, 10, 20 minutes and the first request after the hold is the single probe. Plan
    # gates (plan_denied, plan-required) are never retried here.
    def _hold(self, update=None):
        with open(os.path.join(self.state, 'hold'), 'a+') as f:
            _lock(f)
            try:
                f.seek(0)
                try: h = json.loads(f.read() or '{}')
                except ValueError: h = {}
                if update and update(h):
                    f.seek(0); f.truncate(); f.write(json.dumps(h)); f.flush()
                return h
            finally:
                _unlock(f)

    def _trip(self, kind, seconds=None):
        def upd(h):
            now = time.time()
            if kind == 'breaker':
                h['level'] = h.get('level', 0) + 1
                h['until'] = max(h.get('until', 0), now + min(1200, 300 * 2 ** (h['level'] - 1)))
            else:
                h['until'] = max(h.get('until', 0), now + float(seconds or 15) + 1)
            h['why'] = kind
            return True
        h = self._hold(upd)
        print(f'sbp: bridge {kind} hold until {time.strftime("%H:%M:%S", time.localtime(h["until"]))} (all processes)',
              file=sys.stderr, flush=True)

    def _hold_clear(self):
        def upd(h):
            if not h.get('level'): return False
            h['level'] = 0; return True
        self._hold(upd)

    def _hold_wait(self):
        until = self._hold().get('until', 0)
        if until > time.time(): time.sleep(until - time.time())

    # ---- transport: paced across processes, waits out 429 ----
    def _pace(self):
        with open(os.path.join(self.state, 'pace'), 'a+') as f:
            _lock(f)
            try:
                f.seek(0)
                try: last = float(f.read().strip() or 0)
                except ValueError: last = 0
                wait = last + MIN_GAP - time.time()
                if wait > 0: time.sleep(wait)
                f.seek(0); f.truncate(); f.write(str(time.time())); f.flush()
            finally:
                _unlock(f)

    def _rpc(self, method, params, notify=False):
        self.n += 1
        body = {'jsonrpc': '2.0', 'method': method}
        if params is not None: body['params'] = params
        if not notify: body['id'] = self.n
        h = {'Content-Type': 'application/json', 'Accept': 'application/json, text/event-stream',
             'Authorization': 'Bearer ' + self._k}
        if self.sid: h['Mcp-Session-Id'] = self.sid
        raw, ct = '', ''
        for attempt in range(9):
            self._hold_wait()                              # a rate or breaker hold set by any process of this key
            self._pace()
            req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers=h, method='POST')
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    self.sid = resp.headers.get('Mcp-Session-Id') or self.sid
                    raw = resp.read().decode('utf-8', 'replace'); ct = resp.headers.get('Content-Type', '')
                break
            except urllib.error.HTTPError as e:
                msg = e.read().decode('utf-8', 'replace')[:500]
                if BREAKER_TEXT in msg.lower():            # hard lockout: hold everyone, do not retry here
                    self._trip('breaker'); return {'error': {'code': e.code, 'message': msg}}
                if e.code == 429 and attempt < 8:          # soft throttle: wait the full retryAfter
                    try: wait = float(json.loads(msg).get('retryAfter', 15))
                    except Exception: wait = 15
                    self._trip('rate', wait); continue
                return {'error': {'code': e.code, 'message': msg}}
        if notify or not raw.strip(): return {}
        if 'text/event-stream' in ct:
            out = None
            for line in raw.splitlines():
                if line.startswith('data:'):
                    try:
                        j = json.loads(line[5:].strip())
                        if j.get('id') == body.get('id'): out = j
                    except Exception: pass
            return out or {}
        return json.loads(raw)

    def tool_list(self):
        return self._rpc('tools/list', {}).get('result', {}).get('tools', [])

    def call(self, tool, **args):
        """Any tool. Returns structuredContent when the server gives it, else parsed JSON text, else {'text': ...}.
        A rate_limited result is waited out (retryAfter) and sent once more, up to 3 times; a circuit-breaker result sets
        the shared hold and comes back as the error (the caller's next request waits the hold out)."""
        for _ in range(4):
            out = self._call(tool, **args)
            failed = isinstance(out, dict) and (out.get('isError') or out.get('outcome') in ('rate_limited', 'error', 'failed'))
            if not failed:                                 # only error results are read: a docs answer may quote these words
                self._hold_clear(); return out
            flat = json.dumps(out).lower()
            if BREAKER_TEXT in flat:
                self._trip('breaker'); return out
            if 'rate_limited' in flat or 'too many requests' in flat:
                ra = next((d.get('retryAfter') for d in (out, out.get('error'), out.get('data'))
                           if isinstance(d, dict) and d.get('retryAfter')), None)
                self._trip('rate', ra or 15); continue
            return out                                     # any other error, plan gates included: no retry here
        return out

    def _call(self, tool, **args):
        r = self._rpc('tools/call', {'name': tool, 'arguments': args})
        if 'error' in r: return {'isError': True, 'error': r['error']}
        res = r.get('result', {})
        if res.get('structuredContent') is not None:
            out = res['structuredContent']
            if res.get('isError') and isinstance(out, dict): out.setdefault('isError', True)
            return out
        txt = '\n'.join(c.get('text', '') for c in res.get('content', []) if c.get('type') == 'text')
        try: out = json.loads(txt)
        except Exception: out = {'text': txt}
        if res.get('isError') and isinstance(out, dict): out['isError'] = True
        return out

    # ---- device: pick it on purpose, one ui_* call at a time, one owner for a long job ----
    def devices(self):
        return self.call('sbp_list_devices').get('devices', [])

    def device(self):
        """The deviceId to drive. With SBP_DEVICE set: the device with that label or id, which must be online.
        Without it: the single online device; refuses to guess when several are online."""
        if self._dev: return self._dev
        devs = self.devices(); on = [d for d in devs if d.get('online')]
        if self._want:
            hit = [d for d in devs if self._want in (d.get('deviceId'), d.get('label'))]
            if not hit: raise SystemExit(f'No SBP device labelled {self._want!r}. Run `python3 sbp.py devices`.')
            if not hit[0].get('online'):
                raise SystemExit(f'SBP device {self._want!r} is offline: open its SBP tab and check Settings > SBP MCP server.')
            self._dev = hit[0]['deviceId']
        elif len(on) == 1:
            self._dev = on[0]['deviceId']
        elif not on:
            raise SystemExit('No SBP device online: open SBP in a browser tab and connect it in Settings > SBP MCP server.')
        else:
            names = ', '.join(repr(d.get('label')) for d in on)
            raise SystemExit(f'{len(on)} SBP devices online ({names}). Set SBP_DEVICE to the label of the tab you mean; '
                             'never drive a tab someone else is using.')
        return self._dev

    def _p(self, name):
        return os.path.join(self.state, f'{name}-{self.device()}')

    def owner(self):
        try:
            with open(self._p('owner') + '.json') as f: return json.load(f)
        except Exception: return None

    @contextlib.contextmanager
    def own_device(self, what):
        """Hold the app for a multi-call job (a generator run, a strategy's validation stages).
        Other processes get DeviceBusy from ui() until the block ends."""
        f = open(self._p('owner') + '.lock', 'a+')
        try: _lock(f, block=False)
        except BlockingIOError:
            f.close(); raise DeviceBusy(f'SBP device is owned by {self.owner()}')
        with open(self._p('owner') + '.json', 'w') as o:
            json.dump({'pid': os.getpid(), 'what': what, 'since': time.strftime('%Y-%m-%d %H:%M:%S')}, o)
        self._own = True
        try: yield self
        finally:
            self._own = False
            with contextlib.suppress(OSError): os.remove(self._p('owner') + '.json')
            _unlock(f); f.close()

    def ui(self, tool, read_only=False, **args):
        """A ui_* call on the device. Refuses while another process owns the device, unless read_only=True for a
        call that does not touch the page (ui_read_record, ui_export_collection, ui_export_expert with an explicit
        document)."""
        if not self._own and not read_only:
            with open(self._p('owner') + '.lock', 'a+') as f:
                try: _lock(f, block=False); _unlock(f)
                except BlockingIOError: raise DeviceBusy(f'SBP device is owned by {self.owner()}; do not drive the UI now')
        if tool == 'ui_set_option' and 'value' in args and not isinstance(args['value'], str):
            v = args['value']; args['value'] = ('true' if v else 'false') if isinstance(v, bool) else str(v)
        with open(self._p('call') + '.lock', 'a+') as f:
            _lock(f)                                   # exactly one ui_* call at a time per device
            try: return self.call(tool, deviceId=self.device(), **args)
            finally: _unlock(f)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    s = Sbp()
    if a[0] == 'tools':
        print('\n'.join(t['name'] for t in s.tool_list()))
    elif a[0] == 'devices':
        for d in s.devices():
            print(f"{'online ' if d.get('online') else 'offline'}  {d.get('label')!r:30}  last seen {d.get('lastSeen')}")
    elif a[0] == 'who':
        o = s.owner(); print(json.dumps(o) if o else 'nobody owns the device')
    elif a[0] == 'call':
        args = json.loads(a[2]) if len(a) > 2 else {}
        r = s.ui(a[1], **args) if a[1].startswith('ui_') else s.call(a[1], **args)
        print(json.dumps(r, indent=1)[:int(os.environ.get('SBP_MAX_PRINT', '6000'))])
    else:
        sys.exit(__doc__)
