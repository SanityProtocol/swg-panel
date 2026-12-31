#!/usr/bin/env python3
"""Self-test — the call-link pool with no size limit, bare hashes, the pool out of the poll, and the alive check (S12b; since
1.8.14 it asks about VK Teams links and Dion rooms, and no more about VK's own).

Drives the REAL panel over HTTP against a stub of both providers (SWG_PANEL_DION_API, SWG_PANEL_TEAMS_API,
SWG_PANEL_OKCALLS_API), with the check's timings shortened. The run's own rules are shown on Dion rooms, one request each:

  [1]  a pool of 100 links is saved and read back whole — no 64 cap
  [2]  a bare hash becomes https://vk.ru/call/join/<hash> on every server entry path (pool save, user vk_link, user
       vk_links); a 15-character one is refused on both; a full link is stored as typed; a link the users door refuses
       (http://, a #fragment, a path after the hash, another site) is refused by the pool's save too (1.8.12)
  [3]  the poll carries no vk_pool, but vk_pool_rev and the live count; GET /api/vk-pool carries the list
  [4]  a row check against the stub: alive → nothing marked; dead twice → marked `dead_by: "check"` and its holders
       moved; dead once then alive → not marked
  [5]  "Check all" and the automatic run never ask about a dead link; a row check does
  [6]  a row check revives a link the CHECK marked dead, and leaves one the OPERATOR marked dead as it is
  [7]  the editor's save keeps `dead_by` on a link still dead under its URL, drops it on an un-mark, and never takes
       it from the body
  [8]  a run racing an edit: a link edited while it was being asked about is not marked
  [9]  a run's dead marks are saved together: one event for three links, their holders moved
  [10] golden: an empty pool asks nothing and writes nothing across the settle and a whole period
  [17] "Check all" runs at once, even in the minute after a start (the settle delays only the automatic run)
  [11] the switch off: no automatic run; [12] switched off mid-run: the run stops
  [13] captcha and flood control stop a run ("limited"), no answer stops it ("failed"); later links are not asked
  [14] "Check all" while a run is going starts nothing; with no live link it starts nothing
  [15] a link's answer is shown only while it still holds the URL that was asked about
  [16] a row check waits for its answer WITHOUT holding the panel's lock: another save goes through meanwhile
  [18] a save that does not say it was built from GET /api/vk-pool (a tab running the pre-S12b editor) is refused
  [19] a newer answer about a link (a row's Check during the run) decides over the run's own dead verdict  (in-process)
  [20] every ask is paced, a row's included: two row checks at once ask at least the gap apart
  [21] an answer of an unknown shape (a string, a room status that is no text, a 404 that is not Dion's own) reads unknown; the
       run goes on
  [22] one dropped connection is asked again, not taken for "didn't answer"
  [23] a run that was stopped resumes at the link it stopped on
  [24] a row's dead answer about a link edited meanwhile says nothing was marked
  [25] the panel settings save no longer echoes the pool
  [26] GET /api/vk-pool reads the rev before the pool (a torn read is refused, never accepted)  (in-process)
  [27] the automatic run waits out the settle after a start
  [28] a run that finds most of a provider's links dead marks none of them and says so ("suspect"), however many of another
       provider's live beside them; a row's Check still marks
  [31] VK Teams: a guest joins by the link's code and hangs up the conversation the answer named; one guest serves the next link
  [32] …"join_link.decode_error" twice marks it dead, the second time asked by a NEW guest; a guest VK has forgotten, or guests
       closed (9005), reads unknown and marks nothing, and that guest is not used again
  [33] …a calls server other than OK's is sent nothing; a join that got no answer is not made twice, reads unknown and does not end
       the run's part; OK's own code for «call limit reached» is a limit
  [34] a limit ends that provider's part of a run only: the other's links are still asked, the state names who stopped, and each
       provider's part resumes at its own place
  [35] VK's own links, with no csqtt server that can ask (with one: calls_selftest [4], [11]), are asked about nowhere: no run with only them, a row's Check says unknown, no request leaves; one 1.8.11's check
       marked dead is marked alive by hand
  [36] what an earlier version stored about its VK check is neither served nor kept
  [37] «Create link» (1.8.14 card 23): the panel makes a VK Teams call as a guest, hangs up, and the link goes to the pool or to one
       user; a full user is refused before a call is made; no answer, a limit and an answer without a link say why and add nothing
  [29] a row an older build stored that the users door refuses, unchanged, does not refuse a save of another; edited,
       or a new link of that shape, is refused (1.8.12)  (in-process)
  [30] …and that row is DEAD, read so where the pool is read: not live, never picked, a holder's copy replaced at the
       cascade; a "mark alive" saves it dead; a stored bare hash is a good link; the editor marks the row and offers no
       "mark alive" for it (1.8.12, card pool-old-row)  (in-process, and the editor's source)

Run: python3 tests/vk_pool_check_selftest.py     (0 = pass)
     --perturb   plant each defect in turn → every one must go RED (exit 0 when all are caught)
"""
import http.client, json, os, shutil, socket, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")
FIRST_FAIL = os.environ.get("VKCHK_FIRST_FAIL") == "1"     # a plant's run stops at its first FAIL

PLANTS = {   # name: (old text, planted text)
    "limit": ('    return out\n\n\ndef _vk_pool_live', '    return out[:64]\n\n\ndef _vk_pool_live'),
    "norm-off": ('    return VK_JOIN_URL + s if _VK_HASH_RE.fullmatch(s) else s', '    return s'),
    "poll-pool": ('    out = {k: v for k, v in ps.items() if k != "vk_pool"}', '    out = dict(ps)'),
    "one-ask": ('    v = _call_ask(kind, key)\n    if v != "dead":\n        return v', '    v = _call_ask(kind, key)\n    if True:\n        return v'),
    "bare-404": ('    if a and a[0] == 404 and _call_field(a, "code") == "404":', '    if a and a[0] == 404:'),
    "limit-missed": ('    return "limited" if a[0] == 429 or', '    return "limited" if False and a[0] == 429 or'),
    "no-hangup": ('        if _okcalls("vchat.hangupConversation", conversationId=cid, session_key=g[1], reason="HUNGUP") is None:', '        if False:'),
    "guest-each": ('        _VK_CHECK["guest"] = g\n        return "alive"', '        return "alive"'),
    "dead-keeps-guest": ('    g, _VK_CHECK["guest"] = _VK_CHECK["guest"], None', '    g = _VK_CHECK["guest"]'),
    "any-error-dead": ('    return "dead" if "join_link.decode_error" in said or "call not found" in said else _call_refusal(a)', '    return "dead" if said else _call_refusal(a)'),
    "make-stays": ('    if a is None or _call_field(a, "id"):             # no answer', '    if False:             # no answer'),
    "make-nolink": ('conversationId=cid, isVideo="false",\n                 protocolVersion="6", createJoinLink="true")',
                    'conversationId=cid, isVideo="false",\n                 protocolVersion="6", createJoinLink="false")'),
    "make-user-pool": ('        if not _call_link_add(deps, url, uid):', '        if not _call_link_add(deps, url, ""):'),
    "make-unpaced": ('    url, why = _call_paced(_teams_make)', '    url, why = _teams_make()'),
    "make-full": ('    if sum(_call_kind(x) == kind for x in links) >= VK_POOL_PER_USER_MAX:', '    if False:'),
    "any-server": ('    if not tok or _call_field(a, "results", "apiServer").rstrip("/") != OKCALLS_SERVER:', '    if not tok:'),
    "join-twice": ('    a = _okcalls("vchat.joinConversationByLink", tries=1,', '    a = _okcalls("vchat.joinConversationByLink", tries=2,'),
    "stop-all": ('            if kind in stop:\n', '            if stop:\n'),
    "suspect-pool": ('if len(xs) >= 3 and len(xs) * 2 > answered[k]]:', 'if len(xs) >= 3 and len(xs) * 2 > sum(answered.values())]:'),
    "old-mark-stuck": ('            dead = bool(e.get("dead"))\n', '            dead = bool(e.get("dead")) or (kind == "vk" and prev.get("dead_by") == "check")\n'),
    "vk-asked": ('CALL_CHECK_KINDS = ("teams", "dion")', 'CALL_CHECK_KINDS = ("teams", "dion", "vk")'),
    "old-state-served": ('    out.pop("vk_check", None) ', '    pass '),
    "old-state-kept": ('            ps.pop("vk_check", None) ', '            pass '),
    "no-stop": ('            elif v in ("limited", "neterr"):', '            elif v in ():'),
    "skip-off": ('for e in _vk_pool_live(ps) if e["kind"] in kinds]', 'for e in _vk_pool_list(ps) if e["kind"] in kinds]'),
    "revive-any": ('    if not dead and e.get("dead") and e.get("dead_by") == "check":', '    if not dead and e.get("dead"):'),
    "body-deadby": ('if dead and prev.get("dead_by") == "check" and prev.get("url") == url else {})',
                    'if dead and (e.get("dead_by") == "check" or prev.get("dead_by") == "check") else {})'),
    "keep-off": ('if dead and prev.get("dead_by") == "check" and prev.get("url") == url else {})', 'if False else {})'),
    "commit-by-id": ('        return False                                  # edited while it was being asked about\n', '        pass\n'),
    "commit-per-link": ('            if v == "dead":\n                dead.setdefault(kind, []).append((eid, url))',
                        '            if v == "dead":\n                with _api_lock:\n                    _ps = deps.get("panel_settings") or {}\n'
                        '                    if _vk_mark(_vk_raw_index(_ps).get(eid), url, True):\n'
                        '                        _ps["vk_pool_rev"] = int(_ps.get("vk_pool_rev") or 0) + 1\n'
                        '                        _vk_check_save(deps, _ps, roster_path, 1)'),
    "empty-runs": ('                   and _call_check_todo(ps, _call_kinds(deps)))', '                   and True)'),
    "auto-ignored": ('            due = (ps.get("vk_check_auto") is not False and time.time()', '            due = (True and time.time()'),
    "switch-midrun": ('            if not manual and ps.get("vk_check_auto") is False:', '            if False:'),
    "running-guard": ('            if _VK_CHECK["running"] or _VK_CHECK["kick"].is_set():   # a run going, or one asked for and not begun\n'
                      '                return 200, {"ok": True, "data": {"started": False, "checking": True}}\n', ''),
    "default-off": ('            due = (ps.get("vk_check_auto") is not False and time.time()', '            due = (ps.get("vk_check_auto") is True and time.time()'),
    "nolive-guard": ('            if not _call_check_todo(deps.get("panel_settings") or {}, _call_kinds(deps)):\n'
                     '                return 200, {"ok": True, "data": {"started": False, "checking": False}}\n', ''),
    "res-anyurl": ('if at >= cut and urls.get(k) == u}', 'if at >= cut and k in urls}'),
    "settle-sleep": ('    wait = VK_CHECK_SETTLE ', '    time.sleep(VK_CHECK_SETTLE); wait = VK_CHECK_TICK '),
    "poolv-off": ('        if body.get("pool_v") != 2:', '        if False:'),
    "pool-door-rule": ('            if (prev.get("url") != url and not kind) or (kind in ("vk", "") and (not h', '            if (kind in ("vk", "") and (not h'),
    "dead-derived": ('            dead = bool(e.get("dead")) or not kind',
                     '            dead = bool(e.get("dead"))'),
    # card calls: the shape's rule is _call_kind's, which normalises a bare hash first
    "dead-unnormed": ('    s = _vk_link_norm(s)\n    m = _CALL_HOST_RE.match(s)', '    s = str(s or "").strip()\n    m = _CALL_HOST_RE.match(s)'),
    "stored-flag-off": ('                dead = bool(stored.get("dead"))\n', '                pass\n'),
    "edit-new-row": ('            if stored and not _call_kind(str(stored.get("url") or "")):',
                     '            if not _call_kind(str(stored.get("url") or "")):'),
    "writes-shape": ('                dead = bool(stored.get("dead"))\n', '                dead = bool(stored.get("dead"))\n            dead = dead or not _VK_CALL_RE.match(url)\n'),
    "reply-unread": ('{"pool": _vk_pool_list(ps), "rev": ps["vk_pool_rev"], "reassigned": moved}', '{"pool": pool, "rev": ps["vk_pool_rev"], "reassigned": moved}'),
    "pool-door-kept": ('            if (prev.get("url") != url and not kind) or (kind in ("vk", "") and (not h',
                       '            if (not kind) or (kind in ("vk", "") and (not h'),
    "newer-off": ('                         if (_VK_CHECK["res"].get(eid) or (0, "dead"))[1] == "dead" and _vk_mark(idx.get(eid), url, True))',
                  '                         if _vk_mark(idx.get(eid), url, True))'),
    "pace-off": ('            if gap <= 0:\n                try:', '            if True:\n                try:'),
    "shape-off": ('        v = v.get(k) if isinstance(v, dict) else None', '        v = v.get(k)'),
    "retry-off": ('    for left in range(tries - 1, -1, -1):', '    for left in (0,):'),
    "resume-off": ('        todo += part[at:] + part[:at]', '        todo += part'),
    "one-place": ('if t[0] == nxt.get(k)), 0)', 'if t[0] == next(iter(nxt.values()), None)), 0)'),
    "ok-limit": ('in ("7", "8", "9", "11", "402")', 'in ("7", "8", "9", "402")'),
    "join-ends-run": ('    if a is None:\n        return "unknown"\n    cid', '    if a is None:\n        return "neterr"\n    cid'),
    "marked-on": ('"moved": 0, "marked": False,', '"moved": 0, "marked": v == "dead",'),
    "echo-pool": ('                     "data": {**{k: v for k, v in cur.items() if k != "vk_pool"},', '                     "data": {**cur,'),
    "torn-get": ('    rev = int(ps.get("vk_pool_rev") or 0)\n    return 200, {"ok": True, "data": {"pool": _vk_pool_list(ps), "rev": rev,',
                 '    pool = _vk_pool_list(ps)\n    return 200, {"ok": True, "data": {"pool": pool, "rev": int(ps.get("vk_pool_rev") or 0),'),
    "suspect-off": ('if len(xs) >= 3 and len(xs) * 2 > answered[k]]:', 'if False]:'),
    "settle-zero": ('    wait = VK_CHECK_SETTLE ', '    wait = 0 '),
    "lock-held": ('            if path in _LOCKLESS_POST or path in _SELF_LOCKING_POST:', '            if path in _LOCKLESS_POST:'),
}

J, T, V = "https://dion.vc/event/", "https://calls.myteam.mail.ru/join/", "https://vk.ru/call/join/"
def H(kind, n):
    """A stub room, code or hash: the first two letters say how the stub answers, the rest make it unique and long enough."""
    return "%s%s%04d" % (kind, "x" * 14, n)


# ── the stub of the two providers ──
class Stub:
    def __init__(self):
        self.log = []                                 # (what, key) of every request about a link, in order
        self.previews = {}                            # key → how often it was asked about
        self.flipped = set()                          # FP rooms that now answer alive
        self.hold = {}                                # key → (reached Event, release Event): block on that ask
        self.tokens = []                              # (monotonic time, room) of every room request
        self.firsts = set()                           # RS / C1 rooms already answered once
        self.guests = 0                               # VK Teams guests made
        self.guest_mode = ""                          # how a new guest is refused: "limit" | "server" (another calls server)
        self.left = []                                # (session, conversation) of every hang-up
        self.forgot = set()                           # sessions VK no longer knows
        self.now, self.most = 0, 0                    # calls being made at this moment, and the most at once
        self.made, self.make_mode = 0, ""             # calls made, and how a creation is answered
        self.lock = threading.Lock()

    def dion(self, h):
        kind = h[:2]
        with self.lock:
            self.log.append(("room", h))
            self.tokens.append((time.monotonic(), h))
            self.previews[h] = n = self.previews.get(h, 0) + 1
            first = h not in self.firsts
            self.firsts.add(h)
        held = self.hold.get(h)
        if held and (kind == "HA" or n == 2):         # HA: its first ask; HD: the confirming second one
            held[0].set()
            held[1].wait(30)
        alive, dead = (200, {"id": "e1", "status": "active"}), (404, {"code": 404, "message": "Объект не найден"})
        if kind == "NE":
            return 500, {}
        if kind == "RS" and first:
            return None, None                         # the connection is dropped, no answer
        if kind == "CP" or (kind == "C1" and first):
            return 403, {"code": 403, "message": "Captcha needed"}
        if kind == "FL":
            return 429, {}
        if kind == "WR":
            return 200, "ok"
        if kind == "WI":
            return 200, {"id": "e1", "status": float("inf")}
        if kind == "B4":
            return 404, {}                            # a moved address: no word of Dion's own about the room
        if kind in ("DX", "HD") or (kind == "D1" and n == 1) or (kind == "FP" and h not in self.flipped):
            return dead
        return alive

    def teams(self, path, body):
        f = {k: v[0] for k, v in parse_qs(body).items()}
        if path == "/teams/rapi/auth/guest":
            if self.guest_mode == "limit":
                return 200, {"status": {"code": 42900, "reason": "Rate limit exceeded"}}
            with self.lock:
                self.guests += 1
                return 200, {"status": {"code": 20000}, "results": {"token": "g%d" % self.guests, "sn": "sn", "ts": 1}}
        if path == "/teams/wim/aim/startSession":
            return 200, {"response": {"statusCode": 200, "data": {"aimsid": "aim-" + f["a"]}}}
        if path == "/teams/rapi/okcalls/getAuthToken":
            return 200, {"status": {"code": 20000}, "results": {"token": "ct-" + json.loads(body)["aimsid"],
                         "apiServer": "https://example.com" if self.guest_mode == "server" else "https://calls.okcdn.ru/"}}
        if f.get("method") == "auth.anonymLogin":
            with self.lock:
                self.log.append(("login", ""))
            return 200, {"session_key": "sk-" + json.loads(f["session_data"])["auth_token"]}
        if f.get("method") == "vchat.hangupConversation":
            self.left.append((f["session_key"], f["conversationId"]))
            return 200, {}
        if f.get("method") == "vchat.startConversation":
            with self.lock:
                self.log.append(("make", f["conversationId"]))
                self.made += 1; self.now += 1; self.most = max(self.most, self.now)
            time.sleep(0.2)
            with self.lock:
                self.now -= 1
            if self.make_mode == "lost":
                return None, None
            if self.make_mode == "limit":
                return 200, {"error_code": 9, "error_msg": "Flood control"}
            return 200, {"id": "own-" + f["conversationId"], "turn_server": {}, **({} if self.make_mode == "bare" or f.get("createJoinLink") != "true"
                         else {"join_link": "Made" + "%016d" % self.made})}
        code = f.get("joinLink") or ""
        with self.lock:
            self.log.append(("join", code))
            self.previews[code] = self.previews.get(code, 0) + 1
        if f["session_key"] in self.forgot:
            return 200, {"error_code": 102, "error_msg": "PARAM_SESSION_EXPIRED"}
        if f["anonymToken"] not in f["session_key"] or code[:2] == "GC":
            return 200, {"error_code": 9005, "error_msg": "anonymous calls are disabled"}
        if code[:2] == "TX":
            return 200, {"error_code": 1114, "error_msg": "VCHAT_DETAILED_ERROR : join_link.decode_error"}
        if code[:2] == "TL":
            return 200, {"error_code": 9, "error_msg": "Flood control"}
        if code[:2] == "TR":
            return 200, {"error_code": 11, "error_msg": "Request call count is over"}
        if code[:2] == "TN":
            return None, None
        return 200, {"id": "conv-" + code, "turn_server": {}}

    def asked(self, h):
        with self.lock:
            return any(x == h for _, x in self.log)


def start_stub(stub):
    class Hd(BaseHTTPRequestHandler):
        def send(self, code, obj):
            if code is None:
                self.close_connection = True
                return
            raw = json.dumps(obj).encode()
            self.send_response(code); self.send_header("Content-Length", str(len(raw))); self.end_headers()
            self.wfile.write(raw)
        def do_GET(self):
            self.send(*stub.dion(self.path.rsplit("/", 1)[-1]))
        def do_POST(self):
            self.send(*stub.teams(self.path, self.rfile.read(int(self.headers.get("Content-Length") or 0)).decode()))
        def log_message(self, *a):
            pass
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Hd)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return p


def run(server):
    """One full pass against `server`; returns the names of the failed checks."""
    fails = []
    def check(name, cond, detail=""):
        print(("  PASS " if cond else "  FAIL ") + name + (("  — %s" % (detail,)) if detail and not cond else ""), flush=True)
        if not cond:
            fails.append(name)
            if FIRST_FAIL:
                raise SystemExit(1)

    inproc(server, check)
    D = tempfile.mkdtemp(prefix="vkchk-")
    for d in ("state", "conf", "stats"):
        os.makedirs(os.path.join(D, d))
    json.dump({"nodes_path": D + "/state/nodes.json", "roster_path": D + "/state/users.json",
               "panel_settings_path": D + "/state/panel-settings.json", "config_dir": D + "/conf", "stats_dir": D + "/stats",
               "store_configs": False}, open(os.path.join(D, "fleet.json"), "w"))
    json.dump({"vk_pool": [{"id": "seed", "url": J + H("AL", 3001), "dead": False, "added": 1},
                           {"id": "vkold", "url": V + H("ZV", 9), "dead": True, "dead_by": "check", "added": 1}], "vk_pool_rev": 1,
               "vk_check": {"at": 1, "state": "limited", "next": "seed"}},
              open(D + "/state/panel-settings.json", "w"))   # a pool from before the start: its run waits out the settle
    stub = Stub(); ss = start_stub(stub)
    PORT = free_port()
    EVERY, SETTLE = 4.0, 6.0
    env = dict(os.environ, SWG_PANEL_FLEET=D + "/fleet.json", SWG_PANEL_WEB=ROOT, SWG_PANEL_HOST="127.0.0.1",
               SWG_PANEL_PORT=str(PORT), SWG_PANEL_AUTH="", SWG_PANEL_TLS_CERT="", SWG_PANEL_TLS_KEY="", SWG_NO_REEXEC="1",
               SWG_PANEL_DION_API="http://127.0.0.1:%d/room/" % ss.server_address[1],
               SWG_PANEL_TEAMS_API="http://127.0.0.1:%d/teams/" % ss.server_address[1],
               SWG_PANEL_OKCALLS_API="http://127.0.0.1:%d/ok" % ss.server_address[1],
               SWG_PANEL_VK_CHECK_GAP="0.05", SWG_PANEL_VK_CHECK_AGAIN="0.2",
               SWG_PANEL_VK_CHECK_EVERY=str(EVERY), SWG_PANEL_VK_CHECK_SETTLE=str(SETTLE))
    srv = subprocess.Popen([sys.executable, server], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def call(method, path, body=None, timeout=60):
        c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=timeout)
        c.request(method, path, body=json.dumps(body) if body is not None else None, headers={"Content-Type": "application/json"})
        r = c.getresponse(); raw = r.read(); c.close()
        return r.status, json.loads(raw or b"{}")
    def get_pool():
        return call("GET", "/api/vk-pool")[1]["data"]
    def save_pool(pool):
        return call("POST", "/api/vk-pool", {"pool": pool, "rev": get_pool()["rev"], "pool_v": 2})
    def by_url(url):
        return next((e for e in get_pool()["pool"] if e["url"] == url), None)
    def ps_poll():
        return call("GET", "/api/state")[1]["data"]["panel_settings"]
    def users():
        return json.load(open(D + "/state/users.json"))["users"]
    def holders(url):
        return [u for u in users().values() if url in (u.get("vk_links") or [])]
    def settings_file():
        try:
            return json.load(open(D + "/state/panel-settings.json"))
        except FileNotFoundError:
            return {}
    def row_check(url):
        e = by_url(url)
        return call("POST", "/api/vk-pool/check", {"id": e["id"]})[1].get("data") or {}
    def check_all_and_wait():
        # every run here asks at least one link, so its end is: not checking, and the answers' seq moved past `before`
        before = (ps_poll().get("call_check") or {}).get("seq") or 0
        r = call("POST", "/api/vk-pool/check", {})[1]["data"]
        for _ in range(300):
            ck = ps_poll().get("call_check") or {}
            if not ck.get("checking") and (ck.get("seq") or 0) > before:
                break
            time.sleep(0.1)
        time.sleep(0.2)
        return r, ps_poll().get("call_check") or {}
    def events(verb):
        try:
            return [x for x in (json.loads(l) for l in open(D + "/state/events.jsonl") if l.strip()) if x.get("verb") == verb or x.get("action") == verb]
        except FileNotFoundError:
            return []

    try:
        for _ in range(200):
            try:
                if call("GET", "/api/state", timeout=5)[0] == 200:
                    break
            except Exception:
                time.sleep(0.1)
        else:
            check("the panel came up", False); return fails

        check("[36] the state of an earlier version's VK check is not served", "vk_check" not in ps_poll()
              and set(ps_poll()["call_check"]) == {"checking", "cur", "seq"}, ps_poll().get("call_check"))
        # [27] the automatic run waits out the settle: the seeded pool has never been checked, yet nothing is asked
        time.sleep(2.0)
        check("[27] the automatic run waits out the settle after a start", not stub.asked(H("AL", 3001)), stub.log[:2])
        old = by_url(V + H("ZV", 9)) or {}
        save_pool([dict(e, dead=False) if e["id"] == "vkold" else e for e in get_pool()["pool"]])
        new = by_url(V + H("ZV", 9)) or {}
        check("[35] a VK link an earlier version's check marked dead is freed by hand", old.get("dead_by") == "check" and new.get("dead") is False
              and "dead_by" not in new and ps_poll()["vk_pool_live"] == 2, (old, new, ps_poll().get("vk_pool_live")))
        # [17] "Check all" inside the settle runs at once
        t0 = time.time()
        save_pool([{"url": J + H("AL", 1)}])
        call("POST", "/api/vk-pool/check", {})
        for _ in range(40):
            if (settings_file().get("call_check") or {}).get("at"):
                break
            time.sleep(0.1)
        check("[17] \"Check all\" runs at once after a start", stub.asked(H("AL", 1)) and time.time() - t0 < 1.5, time.time() - t0)
        check("[36] …and a run drops it from the file", "vk_check" not in settings_file(), settings_file().get("vk_check"))
        # [10] golden: an empty pool, the switch on by default — the settle and a whole period pass, nothing is asked
        save_pool([])
        n_log, ck0 = len(stub.log), settings_file().get("call_check")
        time.sleep(SETTLE + EVERY + 1.5)
        check("[10] an empty pool asks nothing", len(stub.log) == n_log, stub.log[n_log:n_log + 3])
        check("[10] …and writes no check state", settings_file().get("call_check") == ck0, (ck0, settings_file().get("call_check")))
        # [11] on by default: nobody has touched the switch, a live link gets its automatic run; nothing is stored for it
        check("[11] the switch is stored nowhere until it is used", "vk_check_auto" not in settings_file() and "vk_check_auto" not in ps_poll())
        save_pool([{"url": J + H("AL", 2)}])
        for _ in range(int((EVERY + 3) * 10)):
            if stub.asked(H("AL", 2)):
                break
            time.sleep(0.1)
        check("[11] the switch is on by default: the automatic run comes", stub.asked(H("AL", 2)))
        for _ in range(50):
            if not ps_poll()["call_check"].get("checking"):
                break
            time.sleep(0.1)
        save_pool([])
        code, r = call("POST", "/api/vk-pool/check-auto", {"on": False})
        check("[11] the switch saves", code == 200 and settings_file().get("vk_check_auto") is False, r)
        check("[14] \"Check all\" with no live link starts nothing", call("POST", "/api/vk-pool/check", {})[1]["data"].get("started") is False)

        # [1] no size limit
        code, r = save_pool([{"url": J + H("AL", i)} for i in range(100)])
        check("[1] a pool of 100 links is accepted", code == 200, r)
        check("[1] …and read back whole", len(get_pool()["pool"]) == 100, len(get_pool()["pool"]))

        # [2] a bare hash on every server entry path
        a, b, c, d, e = H("AL", 1001), H("DX", 1002), H("D1", 1003), H("AL", 1004), H("FP", 1005)
        bare = H("ZB", 1001)
        code, r = save_pool([{"url": bare}, {"url": J + a}, {"url": J + b}, {"url": J + c}, {"url": J + d, "dead": True}, {"url": J + e}])
        urls = [x["url"] for x in get_pool()["pool"]]
        check("[2] a bare hash in the pool becomes its link", code == 200 and V + bare in urls and bare not in urls, (code, r, urls[:2]))
        check("[2] a full link is stored as typed", J + b in urls)
        check("[2] a 15-character hash is refused in the pool", save_pool([{"url": "A" * 15}])[0] == 400)
        # …and a link the users door refuses is refused by the pool too: the pool's own check was the hash alone, so it
        # took these and handed them to every new user, whose saves were then refused (1.8.12: one check for both doors)
        door_no = ["http://vk.com/call/join/" + H("HT", 1), V + H("FR", 2) + "#frag", V + H("SG", 3) + "/extra",
                   "https://example.com/call/join/" + H("EX", 4)]
        pool_codes = [save_pool([{"url": u}])[0] for u in door_no]
        check("[2] a link the users door refuses is refused by the pool's save as well (http://, a #fragment, a path after "
              "the hash, another site)", pool_codes == [400] * len(door_no), list(zip(door_no, pool_codes)))
        for n in ("u1", "u2", "u3", "u4"):
            call("POST", "/api/users/create", {"name": n})
        uid = sorted(users())[0]
        h1, h2 = H("ZZ", 1), H("ZZ", 2)
        code, r = call("POST", "/api/users/update", {"id": uid, "vk_link": h1})
        check("[2] a bare hash as a user's link becomes its link", code == 200 and users()[uid].get("vk_link") == V + h1, (code, r))
        code, r = call("POST", "/api/users/update", {"id": uid, "vk_links": [h2, V + h1]})
        check("[2] a bare hash in a user's links becomes its link", code == 200 and users()[uid].get("vk_links") == [V + h2, V + h1], users()[uid].get("vk_links"))
        check("[2] a 15-character hash is refused for a user", call("POST", "/api/users/update", {"id": uid, "vk_link": "B" * 15})[0] == 400)
        check("[2] …and the users door refuses each link the pool refuses above (the same rule, not a stricter one)",
              [call("POST", "/api/users/update", {"id": uid, "vk_links": [u]})[0] for u in door_no] == [400] * len(door_no))

        # [3] the poll
        ps = ps_poll()
        check("[3] the poll carries no vk_pool", "vk_pool" not in ps, list(ps)[:5])
        check("[3] …but the live count and the rev", ps.get("vk_pool_live") == 5 and ps.get("vk_pool_rev") == get_pool()["rev"],
              (ps.get("vk_pool_live"), ps.get("vk_pool_rev")))

        # [4] row checks against the stub
        r = row_check(J + a)
        check("[4] alive → nothing marked", r.get("verdict") == "alive" and not by_url(J + a)["dead"], r)
        r = row_check(J + c)
        check("[4] dead once then alive → not marked", r.get("verdict") == "alive" and not by_url(J + c)["dead"]
              and stub.previews.get(c) == 2, (r, stub.previews.get(c)))
        had = len(holders(J + b))
        r = row_check(J + b)
        eb = by_url(J + b)
        check("[4] dead twice → marked dead by the check", r.get("verdict") == "dead" and eb["dead"] and eb.get("dead_by") == "check", (r, eb))
        check("[4] …and its holders moved off", had > 0 and not holders(J + b) and r.get("moved") == had, (had, r))

        # [5] [6] the operator's dead link: a row check asks (a run would not), and does not revive it
        r = row_check(J + d)
        ed = by_url(J + d)
        check("[5] a row check asks about a dead link", stub.asked(d))
        check("[6] alive on an operator-dead link leaves it dead", r.get("verdict") == "alive" and ed["dead"] and "dead_by" not in ed
              and r.get("operator_dead") is True, (r, ed))
        r = row_check(J + e)
        check("[6] (the check marks the flip link dead)", by_url(J + e).get("dead_by") == "check", r)

        # [7] dead_by through the editor's whole-pool save
        code, _ = save_pool(get_pool()["pool"])
        check("[7] the editor's save keeps dead_by on a link still dead", code == 200 and by_url(J + e).get("dead_by") == "check"
              and by_url(J + b).get("dead_by") == "check", by_url(J + e))
        stub.flipped.add(e)
        r = row_check(J + e)
        ee = by_url(J + e)
        check("[6] alive on a check-dead link revives it", r.get("revived") is True and not ee["dead"] and "dead_by" not in ee, (r, ee))
        pool = get_pool()["pool"]
        for x in pool:
            if x["url"] == J + b:
                x["dead"] = False
        save_pool(pool)
        check("[7] un-marked by the operator → dead_by is gone", not by_url(J + b)["dead"] and "dead_by" not in by_url(J + b), by_url(J + b))
        pool = get_pool()["pool"]
        for x in pool:
            if x["url"] in (J + b, J + a):
                x["dead"], x["dead_by"] = x["url"] == J + b, "check"
        save_pool(pool)
        check("[7] a link the operator marks dead carries no dead_by, whatever the body says",
              by_url(J + b)["dead"] and "dead_by" not in by_url(J + b) and "dead_by" not in by_url(J + a), (by_url(J + b), by_url(J + a)))

        # [15] an answer is shown only while the link holds the URL asked about
        res = get_pool()["res"]
        ida, idb = by_url(J + a)["id"], by_url(J + b)["id"]
        check("[15] the pool read carries each link's answer", (res.get(ida) or {}).get("v") == "alive", res)
        pool = get_pool()["pool"]
        for x in pool:
            if x["id"] == ida:
                x["url"] = J + H("AL", 1999)
        save_pool(pool)
        check("[15] an edited link's answer is no longer shown", ida not in get_pool()["res"], get_pool()["res"].get(ida))

        # [16] a row check does not hold the panel's lock while VK answers
        ha = H("HA", 1)
        stub.hold[ha] = (threading.Event(), threading.Event())
        pool = get_pool()["pool"] + [{"url": J + ha}]
        save_pool(pool)
        t = threading.Thread(target=row_check, args=(J + ha,)); t.start()
        check("[16] (the row check reached the provider)", stub.hold[ha][0].wait(10))
        t0 = time.time()
        try:
            code, _ = call("POST", "/api/vk-pool/per-user", {"n": 3}, timeout=3)
        except Exception:
            code = 0
        check("[16] another save goes through while a row check waits for its answer", code == 200 and time.time() - t0 < 2.5, (code, time.time() - t0))
        stub.hold[ha][1].set(); t.join(30)

        # [13] [5] runs that stop: captcha, flood, no answer — and a run never asks about a dead link
        for kind, st in (("CP", "limited"), ("FL", "limited"), ("NE", "failed")):
            first, stopper, after, opd = H("AL", 2000 + ord(kind[0])), H(kind, 1), H("AL", 2100 + ord(kind[0])), H("AL", 2200 + ord(kind[0]))
            save_pool([{"url": J + first}, {"url": J + opd, "dead": True}, {"url": J + stopper}, {"url": J + after}])
            r, ck = check_all_and_wait()
            check("[13] %s stops the run: %s" % (kind, st), r.get("started") is True and ck.get("stop") == {"dion": st} and stub.asked(first)
                  and stub.asked(stopper) and not stub.asked(after), (r, ck, stub.asked(after)))
            check("[5] \"Check all\" skips a dead link (%s)" % kind, not stub.asked(opd))
            check("[13] …and marks nothing (%s)" % kind, not any(x["dead"] for x in get_pool()["pool"] if x["url"] != J + opd))

        # [14] "Check all" while a run is going
        hb = H("HA", 2)
        stub.hold[hb] = (threading.Event(), threading.Event())
        save_pool([{"url": J + hb}, {"url": J + H("AL", 2300)}])
        r1 = call("POST", "/api/vk-pool/check", {})[1]["data"]
        stub.hold[hb][0].wait(10)
        r2 = call("POST", "/api/vk-pool/check", {})[1]["data"]
        check("[14] \"Check all\" while a run is going starts nothing", r1.get("started") is True and r2.get("started") is False
              and r2.get("checking") is True and ps_poll()["call_check"].get("checking") is True, (r1, r2))
        stub.hold[hb][1].set()
        for _ in range(100):
            if not ps_poll()["call_check"].get("checking"):
                break
            time.sleep(0.1)

        # [8] [9] one run, three dead links and one edited while VK was asked about it
        x2, x3, x4, hd = H("DX", 2), H("DX", 3), H("DX", 4), H("HD", 1)
        stub.hold[hd] = (threading.Event(), threading.Event())
        save_pool([{"url": J + x2}, {"url": J + x3}, {"url": J + hd}, {"url": J + x4}]
                  + [{"url": J + H("AL", 2450 + i)} for i in range(5)])   # dead a minority: not a suspect run ([28])
        for n in ("v1", "v2", "v3", "v4", "v5"):
            call("POST", "/api/users/create", {"name": n})
        held_before = sum(len(holders(J + x)) for x in (x2, x3, x4))
        n_ev = len(events("Call link check marked links dead"))
        threading.Thread(target=check_all_and_wait).start()
        stub.hold[hd][0].wait(15)
        pool = get_pool()["pool"]
        for x in pool:
            if x["url"] == J + hd:
                x["url"] = J + H("AL", 2400)
        save_pool(pool)
        stub.hold[hd][1].set()
        for _ in range(200):
            time.sleep(0.1)
            if not ps_poll()["call_check"].get("checking"):
                break
        time.sleep(0.3)
        pl = get_pool()["pool"]
        dx = [x for x in pl if x["url"] in (J + x2, J + x3, J + x4)]
        check("[9] the run marked its three dead links", len(dx) == 3 and all(x["dead"] and x.get("dead_by") == "check" for x in dx), dx)
        check("[8] a link edited while it was asked about is not marked", not by_url(J + H("AL", 2400))["dead"])
        check("[9] …saved together: one event", len(events("Call link check marked links dead")) == n_ev + 1,
              len(events("Call link check marked links dead")) - n_ev)
        check("[9] …and the holders moved off", held_before > 0 and not any(holders(J + x) for x in (x2, x3, x4)), held_before)

        # [18] a save not built from GET /api/vk-pool
        n0 = len(get_pool()["pool"])
        code, r = call("POST", "/api/vk-pool", {"pool": [], "rev": get_pool()["rev"]})
        check("[18] a save from a pre-S12b editor is refused", code == 409 and len(get_pool()["pool"]) == n0, (code, r))
        # [20] two row checks at once are paced
        p1, p2 = H("AL", 2601), H("AL", 2602)
        save_pool([{"url": J + p1}, {"url": J + p2}])
        k0 = len(stub.tokens)
        ts = [threading.Thread(target=row_check, args=(J + x,)) for x in (p1, p2)]
        [t.start() for t in ts]; [t.join(30) for t in ts]
        tk = [t for t, h in stub.tokens[k0:] if h in (p1, p2)]
        check("[20] two row checks at once ask the gap apart", len(tk) == 2 and abs(tk[1] - tk[0]) >= 0.04, tk)
        # [21] answers of an unknown shape read unknown, and the run goes on
        b4 = H("B4", 1)
        save_pool([{"url": J + b4}])
        check("[21] a 404 that is not Dion's own word about the room reads unknown", row_check(J + b4).get("verdict") == "unknown")
        wr, wi, tail = H("WR", 1), H("WI", 1), H("AL", 2603)
        save_pool([{"url": J + wr}, {"url": J + wi}, {"url": J + tail}])
        check("[21] a string response reads unknown", row_check(J + wr).get("verdict") == "unknown")
        check("[21] a status that is no text reads unknown", row_check(J + wi).get("verdict") == "unknown")
        k0 = len(stub.log)
        r, ck = check_all_and_wait()
        check("[21] …and a run goes on past both", "stop" not in ck and any(h == tail for _, h in stub.log[k0:]), ck)
        # [22] one dropped connection is asked again
        rs = H("RS", 1)
        save_pool([{"url": J + rs}])
        check("[22] a dropped connection is asked again", row_check(J + rs).get("verdict") == "alive")
        # [23] a stopped run resumes where it stopped
        r1, c1, r2 = H("AL", 2701), H("C1", 1), H("AL", 2702)
        save_pool([{"url": J + r1}, {"url": J + c1}, {"url": J + r2}])
        _, ck = check_all_and_wait()
        check("[23] (the first run is stopped at the captcha)", ck.get("stop") == {"dion": "limited"} and not stub.asked(r2), ck)
        k0 = len(stub.tokens)
        _, ck = check_all_and_wait()
        order = [h for _, h in stub.tokens[k0:]]
        check("[23] the next run resumes at the link it stopped on", order[:1] == [c1] and r2 in order and "stop" not in ck, order)
        # [24] a row's dead answer about a link edited meanwhile
        hq = H("HD", 2)
        stub.hold[hq] = (threading.Event(), threading.Event())
        save_pool([{"url": J + hq}])
        got = {}
        t = threading.Thread(target=lambda: got.update(row_check(J + hq))); t.start()
        stub.hold[hq][0].wait(10)
        pool = get_pool()["pool"]; pool[0]["url"] = J + H("AL", 2801); save_pool(pool)
        stub.hold[hq][1].set(); t.join(30)
        check("[24] a dead answer about a link edited meanwhile marks nothing and says so",
              got.get("verdict") == "dead" and got.get("marked") is False and not get_pool()["pool"][0]["dead"], got)
        # [28] most of the pool dead in one run
        xs = [H("DX", 2900 + i) for i in range(4)]
        save_pool([{"url": J + x} for x in xs] + [{"url": J + H("AL", 2910)}]
                  + [{"url": T + H("TA", 2920 + i)} for i in range(5)])   # five live Teams links: the four are a minority of the pool
        _, ck = check_all_and_wait()
        check("[28] a run finding most of a provider's links dead marks none of them", ck.get("stop") == {"dion": "suspect"}
              and not any(x["dead"] for x in get_pool()["pool"]), (ck, [x["dead"] for x in get_pool()["pool"]]))
        check("[28] …while a row's Check still marks", row_check(J + xs[0]).get("marked") is True)
        # [31] [32] [33] VK Teams, as a guest
        t1, t2, tx, gc, tn = H("TA", 1), H("TA", 2), H("TX", 1), H("GC", 1), H("TN", 1)
        save_pool([{"url": T + x} for x in (t1, t2, tx, gc, tn)] + [{"url": V + H("ZV", 1)}])
        stub.left.clear(); g0 = stub.guests
        r1, r2 = row_check(T + t1), row_check(T + t2)
        check("[31] a guest joins and hangs up the conversation it was let into", r1.get("verdict") == r2.get("verdict") == "alive"
              and [c for _, c in stub.left] == ["conv-" + t1, "conv-" + t2], (r1, r2, stub.left))
        check("[31] …one guest for both", stub.guests - g0 <= 1 and stub.left[0][0] == stub.left[1][0], (stub.guests - g0, stub.left))
        g0 = stub.guests
        r = row_check(T + tx)
        check("[32] a code VK cannot read, twice → marked dead, the second ask by a new guest", r.get("marked") is True
              and stub.previews.get(tx) == 2 and stub.guests - g0 == 1, (r, stub.previews.get(tx), stub.guests - g0))
        r = row_check(T + gc)
        check("[32] guests closed reads unknown, nothing marked", r.get("verdict") == "unknown" and not by_url(T + gc)["dead"], r)
        row_check(T + t1); stub.forgot.add(stub.left[-1][0])
        r1, r2 = row_check(T + t1), row_check(T + t1)
        check("[32] a guest VK has forgotten reads unknown and is not used again", (r1.get("verdict"), r2.get("verdict")) == ("unknown", "alive"), (r1, r2))
        r = row_check(T + tn)
        check("[33] a join that got no answer is not made twice, and reads unknown", r.get("verdict") == "unknown" and stub.previews.get(tn) == 1, (r, stub.previews.get(tn)))
        ta = H("TA", 3)
        save_pool([{"url": T + tn}, {"url": T + ta}])
        _, ck = check_all_and_wait()
        check("[33] …and in a run it does not end VK Teams' part: the next link is asked", "stop" not in ck and stub.asked(ta), (ck, stub.asked(ta)))
        tr = H("TR", 1)
        save_pool([{"url": T + tr}, {"url": T + t2}])
        check("[33] OK's «call limit reached» (its code 11) is a limit", row_check(T + tr).get("verdict") == "limited")   # …and leaves no guest behind
        stub.guest_mode, n_login = "server", stub.log.count(("login", ""))
        r = row_check(T + t2)
        check("[33] another calls server is sent nothing", r.get("verdict") == "unknown" and stub.log.count(("login", "")) == n_login, r)
        # [34] a limit ends one provider's part
        stub.guest_mode = "limit"
        a1, a2, d1 = H("TA", 11), H("TA", 12), H("AL", 3101)
        save_pool([{"url": T + a1}, {"url": T + a2}, {"url": J + d1}])
        _, ck = check_all_and_wait()
        ids = {e["url"]: e["id"] for e in get_pool()["pool"]}
        check("[34] a limit ends that provider's part only, and the state says whose", ck.get("stop") == {"teams": "limited"}
              and stub.asked(d1) and ck.get("next") == {"teams": ids[T + a1]} and ids[T + a2] not in get_pool()["res"], (ck, stub.asked(d1)))
        d2, c2, d3 = H("AL", 3102), H("C1", 2), H("AL", 3103)
        save_pool([{"url": T + a1}, {"url": J + d2}, {"url": J + c2}, {"url": J + d3}])
        _, ck = check_all_and_wait()
        ids = {e["url"]: e["id"] for e in get_pool()["pool"]}
        check("[34] both stopped: each provider keeps its own place", ck.get("next") == {"teams": ids[T + a1], "dion": ids[J + c2]}, ck)
        k0 = len(stub.tokens)
        _, ck = check_all_and_wait()
        order = [h for _, h in stub.tokens[k0:]]
        check("[34] …and Dion goes on from its own while VK Teams stops at its first link again", order[:2] == [c2, d3]
              and ck.get("stop") == {"teams": "limited"}, (order, ck))
        stub.guest_mode = ""
        # [37] «Create link»: a VK Teams call the panel makes itself
        save_pool([{"url": J + d1}])
        g1, rev1, stub.left[:] = stub.guests, get_pool()["rev"], []
        code, r = call("POST", "/api/calls/make", {"kind": "teams"})
        new = T + "Made" + "%016d" % 1
        cid = next((x for k, x in stub.log if k == "make"), "")
        check("[37] a new guest makes a call and hangs it up at once; the link is at the end of the pool, its rev moved", code == 200
              and (r.get("data") or {}).get("url") == new and [e["url"] for e in get_pool()["pool"]] == [J + d1, new] and get_pool()["rev"] == rev1 + 1
              and stub.guests - g1 == 1 and [c for _, c in stub.left] == ["own-" + cid], (code, r, stub.left, get_pool()))
        uid = call("POST", "/api/users/create", {"name": "Made"})[1]["data"]["id"]
        call("POST", "/api/users/update", {"id": uid, "vk_links": [T + H("TA", 40)]})
        code, r = call("POST", "/api/calls/make", {"kind": "teams", "user": uid})
        mine = users()[uid]["vk_links"]
        check("[37] …for one user: at the end of their links, the pool as it was", code == 200 and mine == [T + H("TA", 40), r["data"]["url"]]
              and len(get_pool()["pool"]) == 2, (code, r, mine))
        call("POST", "/api/users/update", {"id": uid, "vk_links": [T + H("TA", 50 + i) for i in range(16)]})
        n_made = stub.made
        code, r = call("POST", "/api/calls/make", {"kind": "teams", "user": uid})
        check("[37] …a user with 16 already: refused, and no call is made", code == 409 and r.get("code") == "full" and stub.made == n_made, (code, r))
        said = []
        for mode in ("lost", "limit", "bare"):
            stub.make_mode, stub.left[:], k0 = mode, [], len(stub.log)
            code, r = call("POST", "/api/calls/make", {"kind": "teams"})
            ids = {x for k, x in stub.log[k0:] if k == "make"}
            said.append((code, r.get("code"), len(ids), len(stub.left)))
        stub.make_mode = ""
        check("[37] no answer (asked again under the same id, and hung up), a limit, an answer with no link: each says why, nothing is added",
              said == [(409, "neterr", 1, 1), (409, "limited", 1, 0), (409, "unknown", 1, 1)] and len(get_pool()["pool"]) == 2, said)
        with ThreadPoolExecutor(2) as ex:
            rs = list(ex.map(lambda _: call("POST", "/api/calls/make", {"kind": "teams"})[0], range(2)))
        check("[37] two at once: made one after the other, both in the pool", rs == [200, 200] and stub.most == 1 and len(get_pool()["pool"]) == 4,
              (rs, stub.most, len(get_pool()["pool"])))
        # [35] VK's own links
        save_pool([{"url": V + H("ZV", 2)}])
        n_log, n_g = len(stub.log), stub.guests
        r = call("POST", "/api/vk-pool/check", {})[1]["data"]
        r1 = row_check(V + H("ZV", 2))
        check("[35] a pool of VK links only: Check all starts nothing, a row's Check says unknown, nothing is asked",
              r.get("started") is False and r1.get("verdict") == "unknown" and (len(stub.log), stub.guests) == (n_log, n_g), (r, r1))
        # [25] the settings save does not echo the pool
        code, r = call("POST", "/api/panel/settings", {})
        check("[25] the panel settings save does not echo the pool", code == 200 and "vk_pool" not in (r.get("data") or {}), list((r.get("data") or {}))[:4])

        # [11] the switch off: no automatic run over a whole period
        save_pool([{"url": J + H("AL", 2500)}])
        n_log, ck0 = len(stub.log), settings_file().get("call_check")
        time.sleep(EVERY + 4.5)
        check("[11] switched off, no automatic run", len(stub.log) == n_log, stub.log[n_log:n_log + 3])
        check("[11] …and no run's state written", settings_file().get("call_check") == ck0, (ck0, settings_file().get("call_check")))

        # [12] [5] an automatic run: skips a dead link, and stops when switched off mid-run
        hc, a8, a9, opd = H("HA", 3), H("AL", 2508), H("AL", 2509), H("AL", 2510)
        stub.hold[hc] = (threading.Event(), threading.Event())
        save_pool([{"url": J + opd, "dead": True}, {"url": J + hc}, {"url": J + a8}, {"url": J + a9}])
        call("POST", "/api/vk-pool/check-auto", {"on": True})
        reached = stub.hold[hc][0].wait(EVERY + 6)
        check("[12] switched on, the automatic run comes", reached)
        check("[5] the automatic run skips a dead link", not stub.asked(opd))
        call("POST", "/api/vk-pool/check-auto", {"on": False})
        stub.hold[hc][1].set()
        time.sleep(1.0)
        check("[12] switched off mid-run, the run stops", not stub.asked(a8) and not stub.asked(a9))
        check("[12] …and keeps its place", (settings_file().get("call_check") or {}).get("next") == {"dion": by_url(J + a8)["id"]}, settings_file().get("call_check"))
    finally:
        srv.terminate()
        try:
            srv.wait(5)
        except Exception:
            srv.kill()
        ss.shutdown()
        shutil.rmtree(D, ignore_errors=True)
    return fails


def inproc(server, check):
    """[19] and [26], with the panel's functions called in-process: the interleavings they need cannot be timed over HTTP."""
    import types
    os.environ.update(SWG_NO_REEXEC="1", SWG_PANEL_VK_CHECK_GAP="0", SWG_PANEL_VK_CHECK_AGAIN="0")
    m = types.ModuleType("swgpanel_vk"); m.__file__ = server
    exec(compile(open(server, encoding="utf-8").read(), server, "exec"), m.__dict__)
    D = tempfile.mkdtemp(prefix="vkin-")
    try:
        x, y = J + H("DX", 9001), J + H("AL", 9002)
        ps = {"vk_pool": [{"id": "x", "url": x, "dead": False, "added": 1}, {"id": "y", "url": y, "dead": False, "added": 1}],
              "vk_pool_rev": 3}
        deps = {"panel_settings": ps, "panel_settings_path": D + "/panel-settings.json", "roster_path": D + "/users.json"}
        def verdict(u):                               # x: dead twice; while y is asked, a row's Check answers alive for x
            if u == x:
                return "dead"
            m._vk_note("x", x, "alive")
            return "alive"
        m._call_verdict = verdict
        m._vk_check_run(deps, True)
        check("[19] a newer alive answer decides over the run's dead verdict", not ps["vk_pool"][0]["dead"], ps["vk_pool"][0])
        # [26] the order of the two reads, through a dict that records them
        class Rec(dict):
            def __init__(self, *a):
                super().__init__(*a); self.order = []
            def get(self, k, d=None):
                self.order.append(k); return super().get(k, d)
        rec = Rec(ps)
        m.vk_pool_api_get("/api/vk-pool", {"panel_settings": rec})
        o = [k for k in rec.order if k in ("vk_pool", "vk_pool_rev")]
        check("[26] GET /api/vk-pool reads the rev before the pool", o[:1] == ["vk_pool_rev"] and "vk_pool" in o, o)
        # [29] a pool an older build saved holds a link the users door refuses (its check was the hash alone): the editor
        # sends the whole pool, so that row, unchanged, must not refuse a save of another; a new or edited one is refused
        json.dump({"users": {}, "peers": {}, "groups": {}}, open(D + "/users.json", "w"))
        old, good = V + H("LG", 9101) + "#from-an-older-build", V + H("AL", 9102)
        deps2 = {"panel_settings": {"vk_pool": [{"id": "old", "url": old, "dead": False, "added": 1},
                                                {"id": "ok", "url": good, "dead": False, "added": 1}], "vk_pool_rev": 5},
                 "panel_settings_path": D + "/ps2.json", "roster_path": D + "/users.json", "node_snaps": {},
                 "fleet": {"stats_dir": D}, "nodes_path": D + "/nodes.json"}
        json.dump({}, open(D + "/nodes.json", "w"))
        save2 = lambda pool: m.api("POST", "/api/vk-pool", {}, {"pool": pool, "rev": deps2["panel_settings"].get("vk_pool_rev"),
                                                               "pool_v": 2}, deps2)[0]
        kept = save2([{"id": "old", "url": old, "added": 1}, {"id": "ok", "url": good, "dead": True, "added": 1}])
        after_kept = [(e["id"], e["dead"]) for e in deps2["panel_settings"]["vk_pool"]]
        edited = save2([{"id": "old", "url": old + "x", "added": 1}, {"id": "ok", "url": good, "dead": True, "added": 1}])
        added = save2([{"id": "old", "url": old, "added": 1}, {"id": "ok", "url": good, "dead": True, "added": 1},
                       {"url": "http://vk.com/call/join/" + H("HT", 9103)}])
        check("[29] a row an older build stored, unchanged, does not refuse the save of another (here: marked dead)",
              kept == 200 and after_kept == [("old", False), ("ok", True)], (kept, after_kept))   # its stored flag kept: read dead ([30])
        check("[29] …but that row edited, or a new link of that shape, is refused", (edited, added) == (400, 400), (edited, added))
        # [30] that row is dead wherever the pool is read
        bare = H("BH", 9201)                              # a bare hash stored as it was typed (a hand-edited settings file)
        ps3 = {"vk_pool": [{"id": "old", "url": old, "dead": False, "added": 1}, {"id": "ok", "url": good, "dead": False, "added": 1},
                           {"id": "bare", "url": bare, "dead": False, "added": 1}], "vk_pool_rev": 7}
        lst = {e["id"]: e["dead"] for e in m._vk_pool_list(ps3)}
        check("[30] the old row reads dead; a good link and a stored bare hash do not", lst == {"old": True, "ok": False, "bare": False}, lst)
        picks = {(m._vk_pool_pick(ps3, counts={}) or {}).get("id") for _ in range(30)}
        check("[30] …so it is not live and never handed out", sorted(e["id"] for e in m._vk_pool_live(ps3)) == ["bare", "ok"]
              and "old" not in picks, picks)
        u = {"vk_links": [old], "vk_link": old, "vk_pool": {"old": old}}
        moved = m._vk_user_sync(u, ps3)
        check("[30] …a user holding it gets another pool link at the cascade, as for a dead one",
              moved and old not in u["vk_links"] and len(u["vk_links"]) == 1 and "old" not in u["vk_pool"], (moved, u))
        deps3 = dict(deps2, panel_settings=ps3, panel_settings_path=D + "/ps3.json")
        st3, r3 = m.api("POST", "/api/vk-pool", {}, {"pool": [{"id": "old", "url": old, "dead": False, "added": 1},
                                                             {"id": "ok", "url": good, "added": 1}, {"id": "bare", "url": bare, "added": 1}],
                                                    "rev": 7, "pool_v": 2}, deps3)
        stored = {e["id"]: e.get("dead") for e in deps3["panel_settings"]["vk_pool"]}
        check("[30] …a save keeps its stored flag whatever dead it sends for it (the shape's dead is read, never written), "
              "and its reply reads it dead",
              st3 == 200 and stored["old"] is False and stored["ok"] is False
              and {e["id"]: e["dead"] for e in (r3.get("data") or {}).get("pool") or []}.get("old") is True, (st3, stored, r3))
        # …fixed by an edit (as the operator's hint says), it is alive again: the editor echoes the dead it read, and that
        # dead was the shape's — the stored flag decides; one the operator had marked dead stays so; a NEW row sent dead stays dead
        def edit_save(stored_dead, new_url, rows_extra=()):
            ps4 = {"vk_pool": [{"id": "old", "url": old, "dead": stored_dead, "added": 1}], "vk_pool_rev": 9}
            d4 = dict(deps2, panel_settings=ps4, panel_settings_path=D + "/ps4.json")
            st4, _r4 = m.api("POST", "/api/vk-pool", {}, {"pool": [{"id": "old", "url": new_url, "dead": True, "added": 1}, *rows_extra],
                                                          "rev": 9, "pool_v": 2}, d4)
            return st4, [(e.get("url"), e.get("dead")) for e in d4["panel_settings"]["vk_pool"]]
        fixed = edit_save(False, V + H("FX", 9301))
        kept_dead = edit_save(True, V + H("FX", 9302))
        new_dead = edit_save(False, V + H("FX", 9303), ({"url": V + H("NW", 9304), "dead": True, "added": 1},))
        check("[30] …an old row fixed by an edit is saved alive (the editor sends the dead it read)",
              fixed == (200, [(V + H("FX", 9301), False)]), fixed)
        ps5 = {"vk_pool": [{"id": "old", "url": old, "dead": False, "added": 1}, {"id": "ok", "url": good, "dead": False, "added": 1}],
               "vk_pool_rev": 11}
        d5 = dict(deps2, panel_settings=ps5, panel_settings_path=D + "/ps5.json")
        echo = [{"id": e["id"], "url": e["url"], "dead": e["dead"], "added": 1} for e in m._vk_pool_list(ps5)]   # as the editor holds it
        s1 = m.api("POST", "/api/vk-pool", {}, {"pool": [dict(x, dead=True) if x["id"] == "ok" else x for x in echo],
                                               "rev": 11, "pool_v": 2}, d5)[0]               # an unrelated save: another link marked dead
        echo = [{"id": e["id"], "url": e["url"], "dead": e["dead"], "added": 1} for e in m._vk_pool_list(ps5)]
        s2 = m.api("POST", "/api/vk-pool", {}, {"pool": [dict(x, url=V + H("FX", 9305)) if x["id"] == "old" else x for x in echo],
                                               "rev": 12, "pool_v": 2}, d5)[0]               # then the old row fixed by an edit
        flow = (s1, s2, {e["id"]: e.get("dead") for e in ps5["vk_pool"]})
        check("[30] …and so after any save first: the old row fixed by an edit is saved alive",
              flow == (200, 200, {"old": False, "ok": True}), flow)
        check("[30] …one the operator had marked dead stays dead; a new row sent dead stays dead",
              kept_dead == (200, [(V + H("FX", 9302), True)]) and new_dead[0] == 200 and new_dead[1][1] == (V + H("NW", 9304), True),
              (kept_dead, new_dead))
        js = open(os.path.join(ROOT, "js", "screen-settings.js"), encoding="utf-8").read()
        ru = open(os.path.join(ROOT, "js", "lang", "ru.js"), encoding="utf-8").read()
        check("[30] …the editor marks the row from its own URL — one label — and offers neither \"mark alive\" nor a Check for "
              "it (no answer can change it), in both languages; a VK row has a Check only while a csqtt server can ask",
              "const kind = callKind(e.url), notCall = !kind;" in js and "${notCall && !edited ? html`<span class=\"vkpool-gone\"" in js
              and "${notCall ? null : html`<button class=${\"btn btn-ghost btn-mini iconbtn vkpool-dead\"" in js
              and '${notCall ? null : callChecked(kind) ? html`<${VkCheckBtn} P=${P} e=${e} kind=${kind}/>`' in js
              and '${e.dead_by === "check" && !edited && !notCall ? html`<span class="vkpool-gone"' in js
              and '"Not a call link": "Не ссылка на звонок"' in ru)
    finally:
        shutil.rmtree(D, ignore_errors=True)


def plant_one(item):
    name, (old, new) = item
    src = open(SERVER, encoding="utf-8").read()
    if src.count(old) != 1:
        return name, "anchor missing — fix the plant"
    d = tempfile.mkdtemp(prefix="vkplant-")
    path = os.path.join(d, "swg-panel-server")
    open(path, "w").write(src.replace(old, new))
    pr = subprocess.Popen([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, SWG_PANEL_SERVER=path, VKCHK_FIRST_FAIL="1"),
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        out, _ = pr.communicate(timeout=600)
    except subprocess.TimeoutExpired:
        os.killpg(pr.pid, 9)                          # the child's panel with it (its own session)
        pr.communicate()
        shutil.rmtree(d, ignore_errors=True)
        return name, "TIMEOUT — not caught"
    shutil.rmtree(d, ignore_errors=True)
    failed = [l.strip()[5:] for l in out.splitlines() if l.strip().startswith("FAIL ")]
    return name, ("RED  (" + failed[0][:90] + ")") if failed else "GREEN — NOT CAUGHT"


def main():
    if "--perturb" in sys.argv:
        with ThreadPoolExecutor(4) as ex:
            out = list(ex.map(plant_one, PLANTS.items()))
        missed = [n for n, v in out if not v.startswith("RED")]
        for n, v in out:
            print("PLANT %-16s %s" % (n, v))
        print("perturb:", "all caught" if not missed else "MISSED " + ", ".join(missed))
        return 1 if missed else 0
    f = run(SERVER)
    print("vk_pool_check_selftest:", "PASS" if not f else "FAIL (%d)" % len(f))
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main())
