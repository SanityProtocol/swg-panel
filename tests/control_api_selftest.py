#!/usr/bin/env python3
"""Self-test — the control API (1.8.15), /api/v2: another program manages users, groups and their limits.

  [1] silence — without a valid token of it every method and path under /api/v2 is answered byte for byte as a path the
      panel does not know, on the pages' address and on the nodes' one, whether the API is on, off or not shown yet
  [2] the owner's doors — an access made, changed, renewed, revoked, switched; only its hash is kept, and the browser is
      never given one; the first access turns the API on, and after that only the switch does; no token reaches these doors
  [3] the permission table — MADE FROM V2_ROUTES: every route × no / read / change, «only what it created» over every
      path that names a record, in lists and in bodies; a row that leaves a check out stops the panel's start
  [4] users — create with everything, the same create again, PATCH of one field, null clears, each refusal by its field
  [5] groups — the same, and a user's groups an own-only access cannot see stay
  [6] renew — the count begins at that moment over real node reports; the same renewal again counts once; a new period, a lost ledger
  [7] paging while records are added and deleted: each record that was there throughout, once
  [8] one write at a time for each access; an access revoked while a call waits writes nothing and is a stranger again
  [9] the panel's own doors take what they took, /api/v1 answers as before, and no token opens another API
  [10] the event log names the access; a log bundle carries no token
  [11] API.md and API.ru.md name every route of the table and every code, and no route that is not there

Run: python3 tests/control_api_selftest.py      (0 = pass)
     --perturb [<name>]   each guard taken out of a copy of the panel must turn ITS check red
"""
import base64, gzip, hashlib, http.client, importlib.machinery, importlib.util, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PANEL = os.environ.get("SWG_V2GATE_PANEL") or os.path.join(ROOT, "swg-panel-server")
SRC = open(PANEL, encoding="utf-8").read()

# name → (anchor, replacement, the check that must go red)
PLANTS = {
    "shown": ('CONTROL_API_SHOWN = os.environ.get("SWG_CONTROL_API") == "1"', "CONTROL_API_SHOWN = True", "[1] not shown yet"),
    "off-opens": (' or _v2_control(deps).get("on") is not True:', ":", "[2] switched off"),
    "any-token": ("    return hit\n\n\n_V2_USED = ", "    return hit or (_v2_list(deps) or [None])[0]\n\n\n_V2_USED = ", "[1] with the API on"),
    "says-401": ('        if rec is None:\n            return False\n        try:\n            _v2_used', '        if rec is None:\n            self._v2_send(403, {"ok": False})\n            return True\n        try:\n            _v2_used', "[1] with the API on"),
    "area": ("    if area and V2_LEVELS.index(", "    if False and V2_LEVELS.index(", "[3] every route"),
    "level": ("V2_LEVELS.index(_v2_areas(rec)[area]) < V2_LEVELS.index(level)", 'V2_LEVELS.index(_v2_areas(rec)[area]) < V2_LEVELS.index("read")', "[3] every route"),
    "own-path": ("        return isinstance(r, dict) and (not self.rec.get(\"own\") or self.own(r))\n", "        return isinstance(r, dict)\n", "[3] only what it created"),
    "own-list": ('if not c.sees(u) or ("external_id" in q', 'if ("external_id" in q', "[3] …nor in a list"),
    "own-members": ("if isinstance(u, str) and self.sees(users.get(u))],", "if isinstance(u, str)],", "[3] …nor in a list"),
    "own-body": ('            if V2_OBJECTS[f["of"]](call, x) is None:\n', "            if False:\n", "[3] …nor by an id in a body"),
    "bad-row": ("            raise SystemExit(\"control API: a bad row", "            print(\"control API: a bad row", "[3] a row that"),
    "twice": ("        if i:                                            # the same create again", "        if False:                                            # the same create again", "[4] the same create again"),
    "line-ends": ('_CTRL_RE = re.compile(r"[\\x00-\\x1f\\x7f-\\x9f\\u2028\\u2029]")', '_CTRL_RE = re.compile(r"[\\x00-\\x1f\\x7f]")', "[4] a name that would end a line"),
    "to-node": ('        name = strip_ctrl(" · ".join(x for x in (uname, p.get("title", "")) if x))', '        name = (" · ".join(x for x in (uname, p.get("title", "")) if x))', "[4] …and one stored"),
    "chunked": ('.strip().lower() != "chunked":\n            n = self._body_len', '.strip().lower() != "never":\n            n = self._body_len', "[4] a body sent in pieces"),
    "noop": ("        if not changed and not moved: ", "        if False: ", "[4] the values it has already"),
    "pool": ('        if "vk_links" in more:  ', '        if False:  ', "[6] call links"),
    "late-again": ("    if made and isinstance(xid, str) and xid.strip():\n", "    if made and isinstance(xid, str) and xid.strip() and _v2_fields(call, row[5].get(\"body\") or {}, body):\n", "[4] …also when a group"),
    "node-door": ("        if not path or _node_door_only() or self._require_auth():\n", "        if not path or self._require_auth():\n", "[1] the nodes' address"),
    "unwritten": ("        if not _api_settings_save(deps, cur):  ", "        if _api_settings_save(deps, cur) is None:  ", "[2] settings that cannot be written"),
    "renew-blind": ('            if not LEDGER.on and (fields["volume"]', '            if False and (fields["volume"]', "[6] no history running"),
    "saved-503": ('                log(LOG_WARNING, "control API: the traffic history could not be read: %s" % e)\n                return None\n', '                raise V2Stop("unavailable", "x")\n', "[6] a history that cannot be read"),
    "save-each": ("gone.append(_peer_drop(roster, pid, save=False))", "gone.append(_peer_drop(roster, pid))", "[6] a user deleted with three"),
    "take-over": ('    recs += [(r, "nodes") for r in (((ps.get("api")', '    recs += [(r, "none") for r in (((ps.get("api")', "[6] a node that takes over"),
    "usage-day": ("iso(_ld_day(at + step - min(step, 86400) // 2)[0])", "iso(_ld_day(at)[0])", "[6] a day's traffic"),
    "second-node": ("_fp_canon(_v2_portable(cur_u)) != _fp_canon(_v2_portable(v))", "_fp_canon(cur_u) != _fp_canon(v)", "[6] two nodes of a renewed user"),
    "own-count": ("        return {**_v2_portable(u), **{k: v for k, v in roster[\"users\"][uid].items() if k in V2_USER_LOCAL}}\n", "        return u\n", "[6] two nodes of a renewed user"),
    "arrived": ("        frm = _vol_renewed(uid, time.time(), stored_int(frm, \"x\"))\n", "", "[6] a user from another panel"),
    "confirm": ('code = "confirm" if why.endswith("_move") else', 'code =', "[8] a change that moves calls"),
    "csqtt-door": ('**c.b.get("csqtt", {})}', "}", "[5] csqtt: none at first"),
    "csqtt-none": ('_V2_CSQ = {"t": "csqtt", "null": True, "clear": dict.fromkeys(_V2_CSQTT.values()),', '_V2_CSQ = {"t": "csqtt", "null": True, "clear": {},', "[5] …a wrong one is refused"),
    "xid-taken": ("        if x and self.find(records, x)[0] not in (None, rid):\n", "        if False:\n", "[4] an external_id of another"),
    "xid-foreign": ("any(r[\"id\"] == old.get(\"i\") for r in _v2_list(self.deps)):", "False:", "[4] a user another access made"),
    "ext-dropped": ('    for k in ("limits", "volume", "ext", "vol_from"):', '    for k in ("limits", "volume", "vol_from") + (("ext",) if "ext" in fields else ()):', "[4] a user changed in the panel"),
    "hidden-groups": ("| {g for g in (c.groups_of(uid) if uid else ()) if not c.sees(gs[g])})", ")", "[5] a user's groups"),
    "renew-day": ("out.append(max(0, sum(c[n] for n in old) - max(start, stored_int(frm, k)))", "out.append(max(0, sum(c[n] for n in old) - start)", "[6] a renewal counts"),
    "renew-twice": ('    if exp and exp == have and frm.get("x") == exp:\n', "    if False:\n", "[6] the same renewal"),
    "renew-back": ("    if exp and (exp <= c.now or exp < have):\n", "    if False:\n", "[6] an end date"),
    "lost-ledger": ("old = [n for n in mine if since[n] <= at]", "old = list(mine)", "[6] a lost ledger"),
    "page-eq": ("(x[0], x[1]) > after)", "(x[0], x[1]) >= after)", "[7] every user"),
    "busy": ("            if rid in _V2_BUSY:\n", "            if False:\n", "[8] a second write"),
    "recheck": ("                rec = v2_token_lookup(deps, tok)         # again, under the lock: revoked or narrowed while this call waited\n", "", "[8] revoked while"),
    "by": ('                _REQ.app_by = str(rec.get("name") or "API")          # the event log names the access (ev_append)\n', "", "[10] the event log"),
    "redact": ('(re.compile(r"\\bswgc_[0-9a-f]{16,}"), "swgc_[redacted]", "swgc_")', '(re.compile(r"\\bswgx_[0-9a-f]{16,}"), "swgc_[redacted]", "swgx_")', "[10] a log"),
    "hash-shown": ('"list": [{"id": r["id"], "name"', '"list": [{"hash": r["hash"], "id": r["id"], "name"', "[2] the record"),
    "always-on": ('            c.setdefault("on", True) ', '            c["on"] = True ', "[2] switched off"),
    "devices-kept": ('                if body.get("devices") == "delete":\n', "                if False:\n", "[4] a user deleted"),
    "nodes-del": ('        raise V2Stop("no_access", "this user has devices on nodes', '        pass; ("no_access", "this user has devices on nodes', "[3] only chosen nodes"),
}

if "--perturb" in sys.argv:
    only = sys.argv[sys.argv.index("--perturb") + 1] if len(sys.argv) > sys.argv.index("--perturb") + 1 else ""
    if only and only not in PLANTS:
        print("no plant named %r" % only); sys.exit(2)
    bad = 0
    for name, (old, new, must) in PLANTS.items():
        if only and name != only:
            continue
        if SRC.count(old) != 1:
            print("  %-16s STALE ANCHOR (%d)" % (name, SRC.count(old))); bad += 1; continue
        d = tempfile.mkdtemp(prefix="v2gate-plant-")
        f = os.path.join(d, "swg-panel-server")
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(SRC.replace(old, new))
        os.chmod(f, 0o755)
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, SWG_V2GATE_PANEL=f), capture_output=True, text=True, timeout=600)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-16s %s" % (name, "caught" if red else ("CRASHED " + (r.stderr + r.stdout)[-300:] if "Traceback" in (r.stderr + r.stdout) else "NOT CAUGHT")), flush=True)
        bad += not red
    n = 1 if only else len(PLANTS)
    print("%d plants, %d caught" % (n, n - bad))
    sys.exit(1 if bad else 0)

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:900]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


TMP = tempfile.mkdtemp(prefix="v2gate-")
USER, PW = "adm", "correct horse battery"
ENV = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy") and k != "SWG_CONTROL_API"}
GB, MB100 = 10 ** 9, 10 ** 8          # a node's report may not claim more than its line could carry since the last one: small figures


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return p


class Panel:
    """A throwaway panel with a login and a node door of its own (tests/app_api_selftest.py's, shorter)."""

    def __init__(self, tag, shown=True, users=None):
        self.d = os.path.join(TMP, tag); self.state = os.path.join(self.d, "state"); self.stats = os.path.join(self.d, "stats")
        os.makedirs(self.state); os.makedirs(self.stats)
        self.shown = shown
        sha = lambda t: hashlib.sha256(t.encode()).hexdigest()
        json.dump({n: {"id": n, "name": n.upper(), "token_sha": sha("tok-" + n), "created": 1, "ifaces": {}} for n in ("n1", "n2")},
                  open(os.path.join(self.state, "nodes.json"), "w"))
        json.dump(users or {"users": {}, "peers": {}, "groups": {}}, open(os.path.join(self.state, "users.json"), "w"))
        salt = os.urandom(16)
        with open(os.path.join(self.d, "auth"), "w") as f:
            f.write("%s:pbkdf2_sha256$1000$%s$%s\n" % (USER, base64.b64encode(salt).decode(), base64.b64encode(hashlib.pbkdf2_hmac("sha256", PW.encode(), salt, 1000)).decode()))
        self.fleet = os.path.join(self.d, "fleet.json")
        json.dump({"nodes_path": os.path.join(self.state, "nodes.json"), "roster_path": os.path.join(self.state, "users.json"), "stats_dir": self.stats}, open(self.fleet, "w"))
        self.p = None
        self.start()

    def start(self):
        for _try in range(5):
            self.port, self.nport, self.cookie = free_port(), free_port(), ""
            log = os.path.join(self.d, "panel.log")
            mark = os.path.getsize(log) if os.path.exists(log) else 0
            self.p = subprocess.Popen([sys.executable, PANEL], stdout=open(log, "a"), stderr=subprocess.STDOUT, env={
                **ENV, **({"SWG_CONTROL_API": "1"} if self.shown else {}), "SWG_PANEL_FLEET": self.fleet, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
                "SWG_PANEL_PORT": str(self.port), "SWG_PANEL_AUTH": os.path.join(self.d, "auth"), "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "",
                "SWG_PANEL_STATE_TTL": "0", "SWG_PANEL_NODE_PORT": str(self.nport), "SWG_PANEL_NODE_HOST": "127.0.0.1", "SWG_NO_REEXEC": "1"})
            for _ in range(1800):                         # 90 s: a box busy with other gates
                since = open(log, "rb").read()[mark:]
                if ("swg-panel-server on http://127.0.0.1:%d" % self.port).encode() in since and ("node-only door on http://127.0.0.1:%d" % self.nport).encode() in since:
                    st, o, h = self.req("POST", "/api/login", {"username": USER, "password": PW}, full=True)
                    self.cookie = re.match(r"\s*(swgsess=[^;]+)", h.get("set-cookie") or "").group(1)
                    return
                if self.p.poll() is not None or b"could not bind" in since:
                    break
                time.sleep(0.05)
            self.stop()
            if b"Address already in use" not in since and b"could not bind" not in since:
                raise RuntimeError("the panel did not start: " + since[-3000:].decode("utf-8", "replace"))
        raise RuntimeError("no free port")

    def stop(self):
        if self.p and self.p.poll() is None:
            self.p.terminate()
            try:
                self.p.wait(8)
            except subprocess.TimeoutExpired:
                self.p.kill()

    def req(self, method, path, data=None, token=None, cookie=False, port=None, full=False, auth=None, raw=None):
        c = http.client.HTTPConnection("127.0.0.1", port or self.port, timeout=30)
        h = {"Content-Type": "application/json"}
        if token or auth:
            h["Authorization"] = auth or "Bearer " + token
        if cookie:
            h["Cookie"] = self.cookie
        c.request(method, path, body=raw if raw is not None else json.dumps(data).encode() if data is not None else None, headers=h)
        r = c.getresponse(); out = r.read(); c.close()
        if r.getheader("Content-Encoding") == "gzip":
            out = gzip.decompress(out)
        hdr = {k.lower(): v for k, v in r.getheaders()}
        try:
            obj = json.loads(out or b"{}")
        except ValueError:
            obj = {"raw": out.decode("utf-8", "replace")}
        return (r.status, obj, hdr) if full else (r.status, obj)

    def admin(self, path, data=None):
        return self.req("POST" if data is not None else "GET", path, data, cookie=True)

    def access(self, act="save", **body):
        return self.admin("/api/integrations/access/" + act, body)

    def make(self, name, people="change", own=False, nodes=None, **areas):
        st, o = self.access(name=name, areas={"people": people, **areas}, own=own, **({"nodes": nodes} if nodes else {}))
        assert st == 200, (st, o)
        return Caller(self, o["data"]["token"], o["data"]["id"])

    def roster(self):
        return json.load(open(os.path.join(self.state, "users.json")))

    def settings(self):
        try:
            return json.load(open(os.path.join(self.state, "panel-settings.json")))
        except OSError:
            return {}

    def sync(self, nid, peers):
        st, o = self.req("POST", "/api/node/sync", {"snapshot": {"hostname": nid, "generated_at": int(time.time()), "noded_version": "t", "kind": "bare", "interfaces": {
            "awg0": {"peers": [{"public_key": k, "rx_bytes": rx, "tx_bytes": tx} for k, rx, tx in peers]}}}}, token="tok-" + nid)
        assert st == 200, (st, o)


class Caller:
    """An outside program: its token and nothing else."""

    def __init__(self, panel, token, rid):
        self.p, self.token, self.id = panel, token, rid

    def __call__(self, method, path, data=None, **kw):
        return self.p.req(method, "/api/v2/" + path, data, token=self.token, **kw)


def module():
    os.environ["SWG_CONTROL_API"] = "1"; os.environ["SWG_NO_REEXEC"] = "1"
    ld = importlib.machinery.SourceFileLoader("swg_panel_v2gate", PANEL)
    sp = importlib.util.spec_from_loader("swg_panel_v2gate", ld)
    m = importlib.util.module_from_spec(sp); sys.dont_write_bytecode = True; ld.exec_module(m)
    return m


dev = lambda i, uid, node, key: {"id": i, "user_id": uid, "title": i, "pubkey": key, "psk": "", "created_at": 1, "targets": [{"node": node, "iface": "awg0", "ip": "10.8.0.%d/32" % (10 + len(i))}]}
NOW = int(time.time())
P = H = R = None
try:
    M = module()
    K1, K2 = base64.b64encode(b"1" * 32).decode(), base64.b64encode(b"2" * 32).decode()
    P = Panel("main", users={"users": {"hand": {"name": "By hand", "created_at": 5}, "two": {"name": "Two", "created_at": 6}},
                             "peers": {"d1": dev("d1", "hand", "n1", K1), "d22": dev("d22", "two", "n2", K2)}, "groups": {"gh": {"name": "Hand group", "users": ["hand"]}}})
    H = Panel("hidden", shown=False)

    # ── [1] ──
    print("[1] silence")
    LIKE = [(m, p) for m in ("GET", "POST", "PUT", "PATCH", "DELETE") for p in ("me", "users", "users/hand", "openapi.json", "nothing/here", "")]
    BADTOK = (None, "swgc_" + "0" * 64, "swgc_", "swgp_" + "0" * 48, "tok-n1")

    def differs(pan):
        out = []
        for door in (pan.port, pan.nport):
            for m, p in LIKE:
                for t in BADTOK:
                    for ck in (False, True):
                        body = {} if m == "POST" else None
                        strip = lambda r: (r[0], json.dumps(r[1]).replace("/api/v2/" + p, "P").replace("/api/zz/" + p, "P"), sorted(k for k in r[2]))
                        a = strip(pan.req(m, "/api/v2/" + p, body, token=t, cookie=ck, port=door, full=True))
                        b = strip(pan.req(m, "/api/zz/" + p, body, token=t, cookie=ck, port=door, full=True))
                        if a != b:
                            out.append((m, p, t, ck, door == pan.nport, a, b))
        return out
    check("[1] never used: each of them as a path the panel does not know", not differs(P), differs(P)[:1])
    basic = lambda pw: "Basic " + base64.b64encode(("%s:%s" % (USER, pw)).encode()).decode()
    got = [P.req(m, p, auth=basic(pw), port=P.nport) for m in ("PUT", "PATCH", "DELETE") for p in ("/api/node/sync", "/api/v2/users/hand", "/x") for pw in (PW, "wrong")]
    check("[1] the nodes' address answers each of them the same, whatever login is sent", all(g == got[0] and g[0] == 404 for g in got), got[:4])
    st, o = H.access(name="x", areas={"people": "change"})
    tok_h = "swgc_" + "a" * 64
    H.stop()
    json.dump({"api": {"control": {"on": True, "list": [{"id": "h", "name": "h", "hash": hashlib.sha256(("swg-control\x00" + tok_h).encode()).hexdigest(),
                                                         "areas": {"people": "change"}}]}}}, open(os.path.join(H.state, "panel-settings.json"), "w"))
    H.start()
    BADTOK += (tok_h,)
    check("[1] not shown yet: no door, no view, and a stored access opens nothing", st == 404 and not differs(H)
          and "control" not in H.admin("/api/state")[1]["data"]["panel_settings"]["api"], (st, o, differs(H)[:1]))
    H.stop()

    # ── [2] ──
    print("\n[2] the owner's doors")
    st, o = P.access(name=" Bot\n ", areas={"people": "change"})
    A = Caller(P, o["data"].get("token"), o["data"].get("id"))
    rec = P.settings()["api"]["control"]["list"][0]
    view = P.admin("/api/state")[1]["data"]["panel_settings"]["api"]["control"]
    check("[2] the record: a token of 32 random bytes, kept as its hash, and the browser is given neither",
          st == 200 and re.fullmatch(r"swgc_[0-9a-f]{64}", A.token) and rec["hash"] == hashlib.sha256(("swg-control\x00" + A.token).encode()).hexdigest()
          and A.token not in json.dumps(P.settings()) and rec["hash"] not in json.dumps(P.admin("/api/state")[1]) and rec["name"] == "Bot"
          and sorted(view["list"][0]) == ["areas", "configs", "created", "id", "name", "nodes", "own", "used"], (st, o, rec, view))
    st, o = A("GET", "me")
    check("[2] GET /me says what it may do; the first access turned the API on; v1 stays off", st == 200 and o["data"]["access"]["areas"] == {"people": "change", "servers": "no", "rules": "no", "panel": "no"}
          and o["data"]["panel"]["version"] and view["on"] and not P.settings()["api"].get("enabled"), (st, o))
    check("[1] with the API on: each of them as a path the panel does not know", not differs(P), differs(P)[:1])
    check("[2] the token opens it on the nodes' address too, and only as a Bearer header", A("GET", "me", port=P.nport)[0] == 200
          and P.req("GET", "/api/v2/me?token=" + A.token)[0] == 401 and P.req("GET", "/api/v2/me", auth="Basic " + base64.b64encode(("x:" + A.token).encode()).decode())[0] == 401)
    got = [P.req(m, "/api/v2/users", {"name": "no"} if m == "POST" else None, auth=au, cookie=ck)[0] for m in ("GET", "POST") for au, ck in ((basic(PW), False), (None, True), (basic(PW), True))]
    check("[2] only its own tokens open it: the panel's login and the page's cookie do not", all(g in (401, 404) for g in got) and "no" not in [u["name"] for u in P.roster()["users"].values()], got)
    bads = [P.access(**b) for b in ({"name": "", "areas": {"people": "read"}}, {"name": "x"}, {"name": "x", "areas": {"people": "all"}}, {"name": "x", "areas": {"zoo": "read"}},
                                    {"name": "x", "areas": {}}, {"name": "x", "areas": {"people": "read"}, "nodes": []}, {"name": "x", "areas": {"people": "read"}, "nodes": ["zz"]},
                                    {"name": "x", "areas": {"people": "read"}, "configs": True})]
    check("[2] an access that says nothing, or something unknown, is refused by its field; configs wait for their card",
          [(b[0], b[1].get("field")) for b in bads] == [(400, f) for f in ("name", "areas", "areas", "areas", "areas", "nodes", "nodes", "configs")], bads)
    check("[2] no such access: 404 on each door", all(P.access(a, id="zz", name="x", areas={"people": "read"})[0] == 404 for a in ("save", "renew", "revoke")))
    old, (st, o) = A.token, P.access("renew", id=A.id)
    A.token = o["data"].get("token")
    check("[2] a new token: the old one is a stranger at once, the access stays the same one", st == 200 and A("GET", "me")[1]["data"]["access"]["id"] == A.id
          and P.req("GET", "/api/v2/me", token=old)[0] == 401, (st, o))
    P.access("switch", on=False)
    gone = A("GET", "me")[0]
    P.access(name="second", areas={"people": "read"})
    check("[2] switched off: every token is a stranger, and an access made meanwhile does not turn it on", gone == 401 and A("GET", "me")[0] == 401, gone)
    P.access("switch", on=True)
    doors = [("POST", "/api/integrations/access/" + a) for a in ("save", "renew", "revoke", "switch")] + [("GET", "/api/state"), ("GET", "/api/v1/servers"), ("POST", "/api/users/create"),
             ("POST", "/api/events/clear"), ("GET", "/api/app/v1/nodes/n1"), ("POST", "/api/node/sync")]
    got = {p: P.req(m, p, {} if m == "POST" else None, token=A.token)[0] for m, p in doors}
    check("[2] the token opens nothing else: no door of the owner's, of v1, of an app, of a node", set(got.values()) <= {401, 403}, got)

    # ── [3] ──
    print("\n[3] the permission table")
    rows = [(m, p, a, l, more) for m, p, a, l, _f, more, _t in M.V2_ROUTES]
    fill = lambda p, **ids: re.sub(r"\{(\w+)\}", lambda x: ids[x.group(1)], p)
    wrong = []
    for area in M.V2_AREAS:
        for level in M.V2_LEVELS:
            areas = {a: "no" for a in M.V2_AREAS}; areas[area] = level
            if level == "no":
                areas["panel" if area != "panel" else "people"] = "read"           # an access must be able to do something
            st, o = P.access(name="t", areas=areas)
            C = Caller(P, o["data"]["token"], o["data"]["id"])
            for m, p, a, l, more in rows:
                # no write goes through: each is sent a body (or query) it must refuse — after the permission is checked
                bad = "?zz=1" if m in ("DELETE", "GET") else ""
                st, o = C(m, fill(p, user="hand", group="gh") + bad, {"zz": 1} if m not in ("GET", "DELETE") else None)
                may = not a or M.V2_LEVELS.index(areas[a]) >= M.V2_LEVELS.index(l)
                if (st, o.get("code")) != ((400, "invalid") if may else (403, "no_access")):
                    wrong.append((areas, m, p, st, o))
            P.access("revoke", id=C.id)
    check("[3] every route × every area × no, read, change: open or `no_access`, as its row says (%d rows)" % len(rows), not wrong and len(rows) >= 16, wrong[:2])
    before = P.roster()
    O = P.make("own only", own=True)
    U = P.make("neighbour", own=True)
    st, mine = O("POST", "users", {"name": "Mine", "external_id": "7"})
    st2, theirs = U("POST", "users", {"name": "Theirs", "external_id": "7"})
    mine, theirs = mine["data"]["id"], theirs["data"]["id"]
    wrong = []
    for m, p, a, l, more in rows:
        if "{" not in p:
            continue
        for ids in ({"user": "hand", "group": "gh"}, {"user": theirs, "group": "gh"}, {"user": "zz", "group": "zz"}, {"user": "%2e%2e", "group": "a%2fb"}):
            st, o = O(m, fill(p, **ids), {"name": "x"} if m not in ("GET", "DELETE") else None)
            if (st, o.get("code")) != (404, "not_found"):
                wrong.append((m, p, ids, st, o))
    after = P.roster()
    check("[3] only what it created: every path that names another's user or group answers as if there were none, and nothing changes",
          not wrong and after["users"]["hand"] == before["users"]["hand"] and after["groups"] == before["groups"] and theirs in after["users"], wrong[:2])
    _s, mg = O("POST", "groups", {"name": "Mine too", "members": [mine]})
    mg = mg["data"]["id"]
    P.admin("/api/groups/update", {"id": mg, "add": ["hand"]})                       # the owner puts a user of their own in
    lists = [O("GET", "users")[1]["data"], O("GET", "groups")[1]["data"], O("GET", "groups/" + mg)[1]["data"]["members"], O("GET", "users?external_id=7")[1]["data"]]
    check("[3] …nor in a list, a count of members, or by its number", [u["id"] for u in lists[0]] == [mine] and [g["id"] for g in lists[1]] == [mg] and lists[2] == [mine]
          and [u["id"] for u in lists[3]] == [mine], lists)
    got = [O("PATCH", "groups/" + mg, {"add": ["two"]}), O("PATCH", "groups/" + mg, {"remove": ["hand"]}), O("POST", "groups", {"name": "N", "members": ["hand"]}),
           O("PATCH", "users/" + mine, {"groups": ["gh"]}), O("POST", "users", {"name": "N", "groups": ["gh"]}), O("GET", "users?group=gh")]
    check("[3] …nor by an id in a body or a query", [(s, r.get("code"), r.get("field")) for s, r in got] == [(400, "invalid", "add"), (200, None, None)] + [(400, "invalid", f) for f in ("members", "groups", "groups", "group")]
          and sorted(P.roster()["groups"][mg]["users"]) == sorted([mine, "hand"]), got)
    N = P.make("one node", nodes=["n1"])
    got = [N("DELETE", "users/two?devices=delete"), N("DELETE", "users/two")]
    check("[3] only chosen nodes: a user with a device on another node is not deleted", all((s, r.get("code")) == (403, "no_access") for s, r in got) and "two" in P.roster()["users"], got)
    good = ("GET", "x", "people", "read", lambda c: 0, {"gives": "raw"}, "x")
    broken = []
    for row in (good[:2] + ("zoo",) + good[3:], good[:3] + ("all",) + good[4:], good[:1] + ("x/{thing}",) + good[2:], ("POST",) + good[1:], good[:2] + ("",) + ("change",) + good[4:],
                ("POST", "x", "people", "change", good[4], {"gives": "raw", "body": {"a": {"t": "ids", "of": "thing"}}}, "x")):
        try:
            M._v2_table((row,)); broken.append(row)
        except SystemExit:
            pass
    M._v2_table((good,))
    check("[3] a row that names no area, level or known object stops the panel's start", not broken, broken)

    # ── [4] ──
    print("\n[4] users")
    full = {"name": "Анна", "note": "line 1\nline 2", "tag": "vip", "external_id": "42", "expires_at": NOW + 86400 * 30, "speed_limit": {"download": 50, "upload": 20},
            "volume_limit": {"total": 100 * GB, "period": "month", "at_limit": "slow"}, "groups": ["gh"], "call_links": ["https://vk.ru/call/join/" + "a" * 43]}
    st, o = A("POST", "users", full)
    u = o.get("data") or {}
    check("[4] one create carries everything, and the answer gives it back", st == 201 and {k: u.get(k) for k in full} == {**full, "volume_limit": full["volume_limit"]}
          and u["state"] == "active" and u["own"] is True and u["volume"]["download"] == 0 and u["devices_count"] == 0, (st, o))
    saves = P.roster()
    st, o = A("POST", "users", {"name": "Other", "external_id": "42"})
    check("[4] the same create again: 200, the same user, nothing written", st == 200 and o["data"]["id"] == u["id"] and o["data"]["name"] == "Анна" and P.roster() == saves, (st, o))
    st, o = A("PATCH", "users/" + u["id"], {"note": "new"})
    was = {k: v for k, v in u.items() if k not in ("note", "volume")}
    check("[4] a PATCH changes the one field sent", st == 200 and {k: v for k, v in o["data"].items() if k not in ("note", "volume")} == was and o["data"]["note"] == "new", (st, o))
    st, o = A("PATCH", "users/" + u["id"], {"expires_at": None, "speed_limit": None, "volume_limit": None, "groups": [], "call_links": []})
    d = o.get("data") or {}
    check("[4] null clears", st == 200 and [d[k] for k in ("expires_at", "speed_limit", "volume_limit", "volume", "groups", "call_links")] == [None, None, None, None, [], []], (st, o))
    A("PATCH", "users/" + u["id"], {"note": "n", "tag": "t", "groups": ["gh"], "call_links": full["call_links"]})
    st, o = A("PATCH", "users/" + u["id"], {"note": None, "tag": None, "groups": None, "call_links": None})
    check("[4] …also a note, a tag, the groups and the links", st == 200 and [o["data"][k] for k in ("note", "tag", "groups", "call_links")] == ["", "", [], []], (st, o))
    bad = [({"name": ""}, "name"), ({"name": "a\nb"}, "name"), ({"name": 5}, "name"), ({"name": None}, "name"), ({"expires_at": "soon"}, "expires_at"), ({"expires_at": True}, "expires_at"),
           ({"speed_limit": {"download": -1}}, "speed_limit"), ({"speed_limit": {"d": 5}}, "speed_limit"), ({"speed_limit": 5}, "speed_limit"),
           ({"volume_limit": {"total": GB}}, "volume_limit"), ({"volume_limit": {"total": GB, "period": "month"}}, "volume_limit"), ({"volume_limit": {}}, "volume_limit"),
           ({"speed_limit": {"download": None}}, "speed_limit"), ({"speed_limit": {}}, "speed_limit"), ({"note": "a\x00b"}, "note"), ({"call_links": ["https://vk.ru/call/join/%s?r=/%s\x7f" % ("a" * 43, "b" * 20)]}, "call_links"),
           ({"call_links": ["https://vk.ru/call/join/%02d%s" % (i, "a" * 41) for i in range(17)]}, "call_links"), ({"volume_limit": {"total": GB, "period": ["day"]}}, "volume_limit"), ({"volume_limit": {"total": 5, "period": "day", "at_limit": "block"}}, "volume_limit"),
           ({"groups": ["zz"]}, "groups"), ({"groups": "gh"}, "groups"), ({"call_links": ["https://example.com/x"]}, "call_links"), ({"ext": {"i": "x"}}, "ext"), ({"vk_link": "x"}, "vk_link")]
    same = P.roster()
    got = [(b, *A("PATCH", "users/" + u["id"], b)) for b, _f in bad] + [({"name": "x", **b}, *A("POST", "users", {"name": "x", **b})) for b, _f in bad if "name" not in b]
    want = [f for _b, f in bad] + [f for b, f in bad if "name" not in b]
    check("[4] each refusal names its field, and writes nothing", all((s, r.get("code"), r.get("field")) == (400, "invalid", f) for (_b, s, r), f in zip(got, want)) and P.roster() == same,
          [g for g, f in zip(got, want) if (g[1], g[2].get("field")) != (400, f)][:3])
    got = [A("POST", "users", raw=b"[1]"), A("POST", "users", raw=b"{nope"), A("POST", "users", raw=b'{"name":"' + b"x" * 300000 + b'"}'), A("GET", "zoo"), A("PUT", "users")]
    check("[4] no JSON object, a body over 256 KiB, an unknown route", [(s, r.get("code")) for s, r in got] == [(400, "invalid")] * 2 + [(413, "too_large")] + [(404, "not_found")] * 2, got)
    got = [A("PATCH", "users/" + u["id"], {"name": "first%ssecond" % c}) for c in "\u2028\u2029\x85\x0b\x1e\t"]
    check("[4] a name that would end a line for any reader is refused", all((s, r.get("field")) == (400, "name") for s, r in got), got[:2])
    P.admin("/api/users/update", {"id": "hand", "name": "By\u2028hand\nsecond"})            # the page's own door takes any text
    _s, o = P.req("POST", "/api/node/sync", {"snapshot": {"hostname": "n1", "generated_at": int(time.time()), "noded_version": "t", "kind": "bare", "interfaces": {"awg0": {"peers": []}}}}, token="tok-n1")
    sent = [x["name"] for x in json.loads(json.dumps(o["desired"]))["awg0"]] if isinstance(o.get("desired"), dict) and isinstance(o["desired"].get("awg0"), list) else re.findall(r'"name": "([^"]*hand[^"]*)"', json.dumps(o))
    check("[4] …and one stored before reaches a node as one line", sent and all(len(x.splitlines()) == 1 and "\\u2028" not in x and "\\n" not in x for x in sent), sent)
    P.admin("/api/users/update", {"id": "hand", "name": "By hand"})
    c = http.client.HTTPConnection("127.0.0.1", P.port, timeout=30); got = []
    for m, pieces in (("PATCH", [b'{"no', b'te": "in pi', b'eces"}']), ("PATCH", [b'{"note": "', b"x" * 200000, b"y" * 100000, b'"}']), ("PATCH", [b'{"tag": "again"}'])):
        try:
            c.request(m, "/api/v2/users/" + u["id"], body=iter(pieces), headers={"Authorization": "Bearer " + A.token}, encode_chunked=True)
        except OSError:
            pass                                         # the panel answered before the end and closed
        try:
            r = c.getresponse(); got.append((r.status, json.loads(r.read() or b"{}")))
        except (OSError, http.client.HTTPException) as e:
            got.append((0, str(e)))
        if got[-1][0] != 200:
            c.close()
    c.close()
    check("[4] a body sent in pieces is read whole, one too large is refused, and the connection serves the next", [x[0] for x in got] == [200, 413, 200] and got[0][1]["data"]["note"] == "in pieces" and got[2][1]["data"]["tag"] == "again", str(got)[:600])
    now_ = {"name": "Анна", "note": "in pieces", "tag": "again", "expires_at": None, "speed_limit": None}
    asis = lambda: (lambda st: (st.st_ino, st.st_mtime_ns))(os.stat(os.path.join(P.state, "users.json")))     # a save puts a new file in its place
    n0, f0 = len(P.admin("/api/events?limit=1000")[1]["data"]), asis()
    got = [A("PATCH", "users/" + u["id"], now_)[0] for _ in range(3)]
    check("[4] the values it has already: 200, nothing written, nothing in the event log", got == [200] * 3 and asis() == f0
          and len(P.admin("/api/events?limit=1000")[1]["data"]) == n0, got)
    A("PATCH", "users/" + u["id"], {**now_, "speed_limit": {"total": 5}}); ev = P.admin("/api/events?limit=5")[1]["data"][0]
    A("PATCH", "users/" + u["id"], {"speed_limit": None})
    check("[4] the event names what changed, not every field that was sent", (ev["verb"], ev["detail"]) == ("Updated user", "limits"), ev)
    _s, tg = A("POST", "groups", {"name": "Short lived"})
    again = {"name": "Dora", "external_id": "44", "groups": [tg["data"]["id"]]}
    _s, d1 = A("POST", "users", again); A("DELETE", "groups/" + tg["data"]["id"]); st, d2 = A("POST", "users", again)
    check("[4] …also when a group it names is gone by then", st == 200 and d2["data"]["id"] == d1["data"]["id"], (st, d2))
    _s, b2 = A("POST", "users", {"name": "B", "external_id": "43"})
    b2 = b2["data"]["id"]
    got = A("PATCH", "users/" + b2, {"external_id": "42"})
    check("[4] an external_id of another of its users: 409 conflict", (got[0], got[1].get("code"), got[1].get("field")) == (409, "conflict", "external_id"), got)
    st, o = A("PATCH", "users/hand", {"external_id": "1"})
    got = A("PATCH", "users/" + theirs, {"external_id": "99"})
    check("[4] a user nobody's access made is taken over by its external_id", st == 200 and o["data"]["own"] and A("GET", "users?external_id=1")[1]["data"][0]["id"] == "hand", (st, o))
    check("[4] a user another access made keeps its number, unread and untouched", (got[0], got[1].get("code")) == (409, "conflict") and A("GET", "users/" + theirs)[1]["data"]["external_id"] is None
          and U("GET", "users/" + theirs)[1]["data"]["external_id"] == "7", got)
    P.admin("/api/users/update", {"id": u["id"], "note": "by hand", "ext": {"i": "x"}})
    check("[4] a user changed in the panel stays the access's, and a page's body sets no `ext`", P.roster()["users"][u["id"]].get("ext") == {"i": A.id, "x": "42"}, P.roster()["users"][u["id"]])
    st, o = A("POST", "users/%s/block" % u["id"])
    st2, o2 = A("GET", "users?state=blocked")
    st3, o3 = A("POST", "users/%s/unblock" % u["id"])
    check("[4] block, found by its state, unblock", (st, o["data"]["state"], [x["id"] for x in o2["data"]], o3["data"]["state"]) == (200, "blocked", [u["id"]], "active"), (o, o2, o3))
    A("PATCH", "users/" + u["id"], {"expires_at": NOW - 5})
    got = [A("GET", "users?state=expired")[1]["data"], A("GET", "users?expires_before=%d" % NOW)[1]["data"], A("GET", "users?expires_after=%d&expires_before=%d" % (NOW - 5, NOW))[1]["data"], A("GET", "users?q=%D0%90%D0%9D%D0%9D")[1]["data"]]
    check("[4] found by a past end date and by text in any case", all([x["id"] for x in g] == [u["id"]] for g in got) and A("GET", "users?expires_after=%d&expires_before=%d" % (NOW - 4, NOW))[1]["data"] == [], got)
    _s, k = A("POST", "users", {"name": "Keeps"}); k = k["data"]["id"]; r = P.roster()
    r["peers"]["d3"] = {**dev("d3", k, "n1", base64.b64encode(b"3" * 32).decode()), "psk": "old"}; json.dump(r, open(os.path.join(P.state, "users.json"), "w"))
    st, o = A("DELETE", "users/" + k); p3 = P.roster()["peers"].get("d3") or {}
    check("[4] deleted without `devices`: they stay without an owner, and their configs stop", st == 200 and p3 and not p3.get("user_id") and p3.get("psk") != "old", (o, p3))
    st, o = A("DELETE", "users/" + b2)
    st2, o2 = A("DELETE", "users/two?devices=delete")
    r = P.roster()
    check("[4] a user deleted with its devices, in one save", st == st2 == 200 and "two" not in r["users"] and "d22" not in r["peers"] and "d1" in r["peers"] and A("DELETE", "users/two")[0] == 404, (o, o2))

    # ── [5] ──
    print("\n[5] groups")
    st, o = A("POST", "groups", {"name": "Family", "external_id": "g1", "members": [u["id"]], "volume_limit": {"download": 5 * GB, "upload": 5 * GB, "period": "week", "at_limit": "block"}, "speed_limit": {"total": 30}})
    g = o.get("data") or {}
    check("[5] one create carries everything; again: the same group", st == 201 and g["members"] == [u["id"]] and g["volume_limit"] == {"download": 5 * GB, "upload": 5 * GB, "period": "week", "at_limit": "block"}
          and g["speed_limit"] == {"total": 30} and A("POST", "groups", {"name": "Z", "external_id": "g1"}) == (200, {"ok": True, "data": g}), (st, o))
    st, o = A("PATCH", "groups/" + g["id"], {"add": ["hand"], "remove": [u["id"]], "volume_limit": None})
    check("[5] a PATCH adds, removes and clears", st == 200 and o["data"]["members"] == ["hand"] and o["data"]["volume_limit"] is None and o["data"]["name"] == "Family" and o["data"]["external_id"] == "g1", (st, o))
    got = [A("POST", "groups", {"name": "Hand group"}), A("PATCH", "groups/" + g["id"], {"name": "Hand group"}), A("PATCH", "groups/" + g["id"], {"speed_limit": {"total": "x"}})]
    check("[5] a name that is taken, a bad limit: by its field", [(s, r.get("field")) for s, r in got] == [(400, "name"), (400, "name"), (400, "speed_limit")], got)
    path = "groups/" + g["id"]; csq = lambda v: A("PATCH", path, {"csqtt": v}); none = dict.fromkeys(("streams", "connections", "bind_phones"))
    got = [g["csqtt"]] + [csq(v)[1]["data"]["csqtt"] for v in ({"streams": 20, "connections": 2, "bind_phones": False}, {"connections": None}, {"bind_phones": True})]; kept = P.roster()["groups"][g["id"]]
    check("[5] csqtt: none at first; each key for itself, null clears one", got == [none, {"streams": 20, "connections": 2, "bind_phones": False}, {"streams": 20, "connections": None, "bind_phones": False},
          {"streams": 20, "connections": None, "bind_phones": True}] and (kept.get("csqtt_streams"), kept.get("csqtt_devices"), kept.get("csqtt_bind")) == (20, None, "on"), (got, kept))
    bad = [csq(v) for v in ({"streams": 2}, {"bind_phones": "on"}, {"bind": True}, {}, [])]; named = A("PATCH", path, {"name": "Family"})[1]["data"]["csqtt"]
    check("[5] …a wrong one is refused by its field, another save leaves them, null for all clears all", [(s, r.get("field")) for s, r in bad] == [(400, "csqtt")] * 5 and named["streams"] == 20 and csq(None)[1]["data"]["csqtt"] == none, (bad, named))
    st, o = A("POST", "groups", {"name": "With csqtt", "csqtt": {"connections": 1, "bind_phones": True}})
    check("[5] …and in a create", st == 201 and o["data"]["csqtt"] == {"streams": None, "connections": 1, "bind_phones": True} and A("DELETE", "groups/" + o["data"]["id"])[0] == 200, (st, o))
    P.admin("/api/groups/update", {"id": "gh", "add": [mine]})
    st, o = O("PATCH", "users/" + mine, {"groups": []})
    check("[5] a user's groups this access cannot see are not listed, and stay", st == 200 and o["data"]["groups"] == [] and mine in P.roster()["groups"]["gh"]["users"] and mine not in P.roster()["groups"][mg]["users"], (st, o))
    check("[5] deleted: its users stay", A("DELETE", "groups/" + g["id"])[0] == 200 and "hand" in P.roster()["users"] and A("GET", "groups/" + g["id"])[0] == 404)

    # ── [6] ──
    print("\n[6] renew")
    A("PATCH", "users/hand", {"volume_limit": {"total": 10 * MB100, "period": "total", "at_limit": "block"}, "expires_at": NOW + 1000})
    P.sync("n1", [(K1, 1000, 1000)])
    P.sync("n1", [(K1, 1000 + 4 * MB100, 1000 + 7 * MB100)])
    st, o = A("GET", "users/hand")
    st2, o2 = A("GET", "users/hand/usage")
    check("[6] the volume as the nodes reported it, download being what the node sent; over its limit", o["data"]["volume"]["download"] == 7 * MB100 and o["data"]["volume"]["upload"] == 4 * MB100
          and o["data"]["state"] == "over_limit" and o["data"]["volume"]["reached"] == "blocked" and [(x["download"], x["upload"]) for x in o2["data"]["rows"] if x["download"]] == [(7 * MB100, 4 * MB100)], (o, o2))
    end = NOW + 86400 * 30
    st, o = A("POST", "users/hand/renew", {"expires_at": end})
    d = o.get("data") or {}
    check("[6] a renewal counts from that moment, and the user is let back at once", st == 200 and d["expires_at"] == end and (d["volume"]["download"], d["volume"]["upload"]) == (0, 0) and d["state"] == "active"
          and d["volume"]["counted_from"] >= NOW, (st, o))
    P.sync("n1", [(K1, 1000 + 5 * MB100, 1000 + 9 * MB100)])
    st, o = A("POST", "users/hand/renew", {"expires_at": end})
    check("[6] the same renewal again counts anew once", st == 200 and (o["data"]["volume"]["download"], o["data"]["volume"]["upload"]) == (2 * MB100, 1 * MB100), (st, o))
    got = [A("POST", "users/hand/renew", b) for b in ({"expires_at": NOW - 5}, {"expires_at": end - 100}, {}, {"expires_at": 0})]
    check("[6] an end date that has passed, is earlier than the present one, or is missing: refused", all((s, r.get("field")) == (400, "expires_at") for s, r in got), got)
    r = P.roster(); r["peers"]["d1"]["expiry"] = end + 86400; json.dump(r, open(os.path.join(P.state, "users.json"), "w"))
    got = A("POST", "users/hand/renew", {"expires_at": end + 1000})
    r["peers"]["d1"].pop("expiry"); json.dump(r, open(os.path.join(P.state, "users.json"), "w"))
    check("[6] a device that ends later than the new date: refused, by the field", (got[0], got[1].get("field")) == (400, "expires_at"), got)
    use = P.admin("/api/volume?kind=user&id=hand")
    frm = P.roster()["users"]["hand"]["vol_from"]
    check("[6] the panel's own screen shows the same count", '"d": 200000000' in json.dumps(use[1]) and use[1]["data"].get("since") == frm["at"], (use, frm))
    vu = lambda C, since, base, f: M._vol_used((C[0], C[1], {}, {"u": list(range(len(since)))}, 0, since), "user", "u", ["u"], base, f)
    f = {"at": 100, "d": 70, "u": 40}
    got = [vu(([50, 9], [90, 5]), [10, 200], None, f), vu(([50], [90]), [10], ([45], [85]), f), vu(([50], [90]), [10], ([10], [20]), f)]
    check("[6] a device added later counts whole; a period begun after the renewal counts from its own start", got == [(25, 19), (5, 5), (20, 10)], got)
    check("[6] a lost ledger, begun after the renewal, takes nothing off", vu(([50], [90]), [200], None, f) == (90, 50), vu(([50], [90]), [200], None, f))
    got = [A("GET", "users/hand/usage?" + q) for q in ("from=2026-13-01", "from=2026-02-01&to=2026-01-01", "from=2020-01-01&to=2026-01-01", "by=hour", "from=20260101")]
    check("[6] usage: a day that is none, the wrong way round, over a year, an unknown unit", all(s == 400 for s, _r in got), got)

    A("POST", "users/hand/block")
    st, o = A("POST", "users/hand/renew", {"expires_at": None})
    check("[6] null: no end date, the count begins anew, and a blocked user stays blocked", st == 200 and (o["data"]["expires_at"], o["data"]["state"], o["data"]["volume"]["download"]) == (None, "blocked", 0), (st, o))
    A("POST", "users/hand/unblock")
    # in-process, with no history running: a limit of 1 GB that the panel last saw used up, and a group that slows down
    d6 = os.path.join(TMP, "blind"); os.makedirs(d6)
    U6 = {"v": {"name": "V", "created_at": 1, "volume": {"c": GB, "period": "n", "at": "cut"}, "vol_from": {"at": 5, "d": 7, "u": 8}}, "g": {"name": "G", "created_at": 1}, "s": {"name": "S", "created_at": 1}}
    json.dump({"users": U6, "peers": {}, "groups": {"gc": {"name": "C", "users": ["g"], "volume": {"c": GB, "period": "m", "at": "cut"}}, "gs": {"name": "S", "users": ["s"], "volume": {"c": GB, "period": "m", "at": "slow"}}}}, open(d6 + "/users.json", "w"))
    json.dump({}, open(d6 + "/nodes.json", "w"))
    t6 = "swgc_" + "6" * 64
    D6 = {"fleet": {}, "roster_path": d6 + "/users.json", "nodes_path": d6 + "/nodes.json", "panel_settings_path": d6 + "/panel-settings.json", "node_snaps": {}, "node_seen": {},
          "panel_settings": {"api": {"control": {"on": True, "list": [{"id": "a", "name": "a", "hash": M._v2_hash(t6), "areas": {"people": "change"}}]}}}}
    def call6(m, sub, body=None, **q):
        row, ids = M.v2_route(m, sub)
        return M.v2_call(D6, t6, row, ids, {k: [str(v)] for k, v in q.items()}, body or {})
    M._VOL_USE = {("user", "v"): {"state": "cut"}, ("group", "gc"): {"state": "cut"}, ("group", "gs"): {"state": "slow"}}
    got = [call6("GET", "users/" + i)[1]["data"] for i in "vgs"]
    check("[6] over_limit by its own volume or its group's; `slowed` by one that slows", [(x["state"], x["slowed"]) for x in got] == [("over_limit", False), ("over_limit", False), ("active", True)], got)
    st, o = call6("POST", "users/v/renew", {"expires_at": NOW + 9999})
    kept = json.load(open(d6 + "/users.json"))["users"]["v"]
    check("[6] no history running: a renewal that could not count anew is refused, and nothing is changed", (st, o.get("code")) == (503, "unavailable") and kept == U6["v"], (st, o, kept))
    vk = lambda c: "https://vk.ru/call/join/" + c * 43
    D6["panel_settings"]["vk_pool"] = [{"id": "k1", "url": vk("p")}]
    got = [call6("POST", "users", {"name": "L", **b})[1]["data"]["call_links"] for b in ({}, {"call_links": [vk("o")]}, {"call_links": []})]
    check("[6] call links: the panel's own when none are sent, exactly the sent ones otherwise", got == [[vk("p")], [vk("o")], []], got)
    # a user with three devices deleted whole: the nodes' file is saved once for all of them, with each key in it
    k3 = [base64.b64encode(bytes([65 + i]) * 32).decode() for i in range(3)]
    r6 = json.load(open(d6 + "/users.json")); r6["users"]["x"] = {"name": "X", "created_at": 1}
    r6["peers"] = {"x%d" % i: dev("x%d" % i, "x", "n1", k3[i]) for i in range(3)}
    json.dump(r6, open(d6 + "/users.json", "w")); json.dump({"n1": {"id": "n1", "name": "N", "created": 1}}, open(d6 + "/nodes.json", "w"))
    saves, save = [], M.nodes_save
    M.nodes_save = lambda *a, **k: (saves.append(1), save(*a, **k))[1]
    st, o = call6("DELETE", "users/x", devices="delete"); M.nodes_save = save
    left, held = json.load(open(d6 + "/users.json")), open(d6 + "/nodes.json").read()
    check("[6] a user deleted with three devices: all gone, the nodes' file saved once with all three keys", st == 200 and not left["peers"] and "x" not in left["users"] and len(saves) == 1 and all(k in held for k in k3), (st, o, len(saves), held[:300]))
    F6 = {"panel_settings": {"api": {"control": {"on": True, "list": [{"id": "a", "nodes": ["n1"]}, {"id": "b", "nodes": ["n3"]}, {"id": "c", "nodes": []}]}}}, "panel_settings_path": d6 + "/fo.json"}
    M.failover_carry_settings(F6, "n1", "n2")
    check("[6] a node that takes over from another: accesses kept to the old one reach it, the others stay as they are",
          [r["nodes"] for r in F6["panel_settings"]["api"]["control"]["list"]] == [["n1", "n2"], ["n3"], []] and os.path.exists(d6 + "/fo.json"), F6["panel_settings"])
    M.LEDGER.on, keep6 = True, (M._vol_snap, M.LEDGER.api)
    def torn(*a):
        raise OSError("history/")
    M._vol_snap = torn
    st, o = call6("POST", "users", {"name": "W", "volume_limit": {"total": GB, "period": "month", "at_limit": "block"}})
    check("[6] a history that cannot be read: what was saved is answered as saved, its figures null", st == 201 and o["data"]["volume"]["download"] is None and o["data"]["volume_limit"]["total"] == GB, (st, o))
    M._vol_snap = keep6[0]
    day = lambda d, h=0: int(time.mktime((2026, 12, d, h, 0, 0, 0, 0, -1)))
    M.LEDGER.api = lambda p, q: (200, {"ok": True, "data": {"points": [[day(-1), day(4) - day(-1), 1, 5], [day(4), 86400, 2, 6], [day(5, 10), 300, 3, 7]]}})   # no report for days: the point begins in November
    got = [call6("GET", "users/v/usage", **{"from": "2026-12-01", "to": "2026-12-09", "by": by})[1]["data"]["rows"] for by in ("day", "month")]
    check("[6] a day's traffic after days without reports is on the day it was reported, and in its month", [(x["date"], x["download"]) for x in got[0]] == [("2026-12-03", 5), ("2026-12-04", 6), ("2026-12-05", 7)]
          and [(x["date"], x["download"]) for x in got[1]] == [("2026-12", 18)], got)
    M.LEDGER.api = keep6[1]
    M._vol_snap = lambda: ([30], [60], {}, {"v": [0]}, 0, [1])
    a1 = M._v2_arrived({"users": {"z": {"ext": {"i": "a", "x": "1"}}}}, "v", {"name": "V", "ext": {"i": "a", "x": "1"}, "vol_from": {"at": 5, "d": 999, "u": 999, "x": 77}})
    M._vol_snap, M.LEDGER.on = keep6[0], False
    check("[6] a user from another panel: counted anew by this one's ledger; a number given to another since is left out",
          (a1["vol_from"]["d"], a1["vol_from"]["u"], a1["vol_from"]["x"], a1["ext"]) == (60, 30, 77, {"i": "a"}), a1)
    M._VOL_USE = {}
    R = Panel("receiver")
    usr = {"name": "Moved", "created_at": 5, "modified_at": 6, "volume": {"c": 50 * GB, "period": "n", "at": "cut"}, "ext": {"i": "theirs", "x": "7"}, "vol_from": {"at": 7, "d": 9 * GB, "u": 9 * GB, "x": 77}}
    def move(src, tok, **more):
        return R.req("POST", "/api/node/transfer", {"v": 1, "from": {"node": src, "url": "https://other"}, "node": {"id": src, "name": src, "ifaces": {}}, "users": {"m": {**usr, **more}},
                                                    "peers": {"p" + src: dev("p" + src, "m", src, base64.b64encode(src.encode() * 16).decode()[:43] + "=")}, "at": int(time.time())}, token=tok)
    first, kept = move("a1", "tok-n1"), R.roster()["users"]["m"]
    again, second = move("a1", "tok-n1"), move("a2", "tok-n2")
    after, other = R.roster(), move("a2", "tok-n2", name="Somebody else")
    check("[6] two nodes of a renewed user are moved one after the other, the first twice: this panel's own count stays; another person with that id is refused",
          [x[0] for x in (first, again, second, other)] == [200, 200, 200, 409] and other[1].get("code") == "collision" and after["users"]["m"] == kept
          and kept["vol_from"]["at"] != 7 and kept["vol_from"]["d"] == 0 and sorted(after["peers"]) == ["pa1", "pa2"], (first, again, second, other, kept, after["users"].get("m")))
    R.stop()

    # ── [7] ──
    print("\n[7] paging")
    G = P.make("pages", own=True)
    made = [G("POST", "users", {"name": "p%02d" % i})[1]["data"]["id"] for i in range(25)]
    seen, cur, n = [], "", 0
    while True:
        st, o = G("GET", "users?limit=4" + ("&cursor=" + cur if cur else ""))
        seen += [x["id"] for x in o["data"]]
        cur, n = o.get("next"), n + 1
        if not cur or n > 20:
            break
        if n == 2:
            G("DELETE", "users/" + seen[0]); G("DELETE", "users/" + seen[-1]); G("POST", "users", {"name": "new"})
    stay = [i for i in made if i not in (seen[0], seen[7])]
    check("[7] every user that was there throughout comes once, whatever was added or deleted between pages", len(seen) == len(set(seen)) and set(stay) <= set(seen), (len(seen), len(stay), n))
    got = [G("GET", "users?" + q) for q in ("limit=0", "limit=1001", "limit=x", "cursor=zz", "state=odd", "zz=1", "cursor=WzFlNDAwLCJ4Il0", "state=active&state=expired", "expires_before=1801785600000")]
    check("[7] a page size, a cursor or a filter that is none: refused by its name", [(s, r.get("field")) for s, r in got] == [(400, f) for f in ("limit", "limit", "limit", "cursor", "state", "zz", "cursor", "state", "expires_before")], got)
    # in-process: many users of ONE second, where only the id orders them
    call = type("C", (), {"q": {"limit": 3}})()
    rows_, out = [(5, "i%02d" % i, i) for i in range(10)], []
    for _ in range(9):
        _s, part, more = M._v2_page(call, rows_, lambda i, r: i)
        out += part
        if not more["next"]:
            break
        call.q = {"limit": 3, "cursor": more["next"]}
    check("[7] every user made in one second comes once", out == [r[1] for r in rows_], out)

    # ── [8] in-process: the lock held by somebody else ──
    print("\n[8] one write at a time")
    d8 = os.path.join(TMP, "unit"); os.makedirs(d8)
    json.dump({"users": {}, "peers": {}, "groups": {}}, open(os.path.join(d8, "users.json"), "w")); json.dump({}, open(os.path.join(d8, "nodes.json"), "w"))
    t1, t2 = "swgc_" + "1" * 64, "swgc_" + "2" * 64
    lst = [{"id": i, "name": i, "hash": M._v2_hash(t), "areas": {"people": "change"}} for i, t in (("a", t1), ("b", t2))]
    D = {"fleet": {}, "roster_path": os.path.join(d8, "users.json"), "nodes_path": os.path.join(d8, "nodes.json"), "panel_settings": {"api": {"control": {"on": True, "list": lst}}},
         "panel_settings_path": os.path.join(d8, "panel-settings.json"), "node_snaps": {}, "node_seen": {}}
    row, _ids = M.v2_route("POST", "users")
    res = {}
    run = lambda k, t: res.__setitem__(k, M.v2_call(D, t, row, {}, {}, {"name": k}))
    def held(rid):                                       # until the call has its turn, and waits for the lock
        for _ in range(2000):
            if rid in M._V2_BUSY:
                return
            time.sleep(0.01)
    with M._api_lock:
        th = [threading.Thread(target=run, args=("first", t1))]; th[0].start(); held("a")
        th += [threading.Thread(target=run, args=("second", t1)), threading.Thread(target=run, args=("other", t2))]
        th[1].start(); th[2].start(); th[1].join(30)
        early = dict(res)
    [t.join(10) for t in th]
    check("[8] a second write of one access while its first waits: 429 busy at once; another access is not held", early.get("second", (0, {}))[0] == 429 and res["second"][1]["code"] == "busy"
          and res["first"][0] == res["other"][0] == 201, res)
    with M._api_lock:
        th = threading.Thread(target=run, args=("late", t1)); th.start(); held("a")
        D["panel_settings"] = {"api": {"control": {"on": True, "list": lst[1:]}}}
    th.join(10)
    check("[8] revoked while the call waited: nothing is written, and it is a stranger", res.get("late") == (0, None) and "late" not in open(D["roster_path"]).read(), res.get("late"))
    D["panel_settings"] = {"api": {"control": {"on": True, "list": lst}}}
    json.dump({"users": {"m": {"name": "M"}}, "peers": {}, "groups": {"mg": {"name": "MG", "users": ["m"]}}}, open(D["roster_path"], "w"))
    linked, M._mcalls_linked = M._mcalls_linked, lambda roster, nodes, *a: {("n", "p1"): "x", ("n", "p2"): "y"} if "mg" in (roster.get("groups") or {}) else {("n", "p1"): "z"}
    row_d, ids_d = M.v2_route("DELETE", "groups/mg")
    ask = M.v2_call(D, t1, row_d, ids_d, {}, {}); still = "MG" in open(D["roster_path"]).read()
    yes = M.v2_call(D, t1, row_d, ids_d, {"confirm": ["true"]}, {}); M._mcalls_linked = linked
    check("[8] a change that moves calls: 409 confirm with how many, nothing done; with confirm it is", (ask[0], ask[1].get("code"), ask[1].get("devices"), still) == (409, "confirm", {"moved": 1, "cut": 1}, True)
          and yes[0] == 200 and "MG" not in open(D["roster_path"]).read(), (ask, still, yes))
    was, D["panel_settings_path"] = D["panel_settings"], os.path.join(d8, "none", "x", "panel-settings.json")
    open(os.path.join(d8, "none"), "w").close()          # a file where the folder would be: nothing can be written there
    got = [M.v2_access_door(D, a, {"id": "a", "name": "n", "areas": {"people": "read"}, "on": False}, {}, NOW) for a in ("revoke", "renew", "save", "switch")]
    check("[2] settings that cannot be written: each door says so, and nothing is changed until then", all((s, r.get("code")) == (500, "unwritten") for s, r in got) and D["panel_settings"] == was
          and M.v2_token_lookup(D, t1), got)
    codes, hdrs = [], []
    def burst(i):
        s, r, h = A("POST", "users", {"name": "burst%d" % i}, full=True)
        codes.append(s); hdrs.append((s, h.get("retry-after")))
    th = [threading.Thread(target=burst, args=(i,)) for i in range(24)]
    [t.start() for t in th]; [t.join() for t in th]
    n = sum(1 for x in P.roster()["users"].values() if x["name"].startswith("burst"))
    check("[8] 24 at once over the wire: each is made or told `busy` with Retry-After, none lost", len(codes) == 24 and set(codes) <= {201, 429} and codes.count(201) == n and all(h == "1" for s, h in hdrs if s == 429)
          and all(h is None for s, h in hdrs if s == 201), (codes, n))
    P.access("revoke", id=G.id)
    check("[8] revoked in the middle of a run: its next call is a stranger's, what it made stays", G("GET", "me")[0] == 401 and stay[0] in P.roster()["users"])

    # ── [9] ──
    print("\n[9] what was there before")
    st, o = P.admin("/api/users/create", {"name": "Page", "tag": "t", "note": "n"})
    check("[9] the page's own create: the same record as before", st == 200 and sorted(o["data"]) == ["created_at", "expiry", "id", "modified_at", "name", "note", "tag", "vk_link", "vk_links"], (st, o))
    ro = P.admin("/api/integrations/token", {"label": "g"})[1]["data"]["token"]
    got = [P.req("GET", "/api/v1/servers", token=ro)[0], P.req("GET", "/api/v2/users", token=ro)[0], P.req("GET", "/api/v1/servers", token=A.token)[0], P.req("GET", "/metrics", token=A.token)[0]]
    check("[9] a read-only token opens v1 and not v2; a control token opens v2 and not v1", got == [200, 401, 401, 401] and A("GET", "me")[0] == 200, got)
    people = json.dumps(P.req("GET", "/api/v1/peers", token=ro)[1])
    check("[9] /api/v1 says nothing of an access", A.id not in people and "ext" not in people, people[:300])

    # ── [10] ──
    print("\n[10] the event log")
    st, o = A("POST", "users", {"name": "Logged"})
    ev = next((e for e in P.admin("/api/events?limit=500")[1]["data"] if e.get("name") == "Logged"), {})
    P.admin("/api/users/update", {"id": o["data"]["id"], "note": "z"})
    ev2 = P.admin("/api/events?limit=500")[1]["data"][0]
    check("[10] the event log names the access and how it came; the owner's next change carries neither", ev.get("by") == "Bot" and ev.get("via") == "api" and "by" not in ev2 and "via" not in ev2, (ev, ev2))
    lines = [M.range_redact("plain " + A.token + " end"), M.range_redact("Authorization: Bearer " + A.token)]
    check("[10] a log handed out carries no token", all(A.token[5:30] not in x for x in lines) and A.token[5:30] not in open(os.path.join(P.d, "panel.log")).read(), lines)

    # ── [11] ──
    print("\n[11] the public text")
    want = {(m, "/api/v2/" + p) for m, p, *_r in M.V2_ROUTES}
    for doc in ("API.md", "API.ru.md"):
        text = open(os.path.join(ROOT, doc), encoding="utf-8").read()
        have = set(re.findall(r"^\| `(GET|POST|PUT|PATCH|DELETE) (/api/v2/[^`?]+)`", text, re.M))
        check("[11] %s lists every route and code, and no other" % doc, have == want and all("`%s`" % c in text for c in M.V2_CODES), (want ^ have, [c for c in M.V2_CODES if "`%s`" % c not in text]))
    st, o = A("GET", "openapi.json")
    ops = {(m.upper(), "/api/v2" + p) for p, x in (o.get("paths") or {}).items() for m in x}
    refs = set(re.findall(r'"#/components/schemas/(\w+)"', json.dumps(o)))
    check("[11] openapi.json has every route, and every schema it names", st == 200 and ops == want and refs <= set(o["components"]["schemas"]) and o["servers"] == [{"url": "../v2"}]
          and o["components"]["schemas"]["VolumeLimit"]["required"] == ["period", "at_limit"], (ops ^ want, refs))
    show = {"User": u, "Group": g, "Volume": A("GET", "users/hand")[1]["data"]["volume"], "Usage": A("GET", "users/hand/usage")[1]["data"]}
    off = {k: sorted(set(v) ^ set(M._V2_SCHEMAS[k])) for k, v in show.items() if set(v) ^ set(M._V2_SCHEMAS[k])}
    check("[11] the answers hold exactly the fields it promises", not off, off)
    check("no call left a traceback in the panel's log", "Traceback" not in open(os.path.join(P.d, "panel.log")).read(), open(os.path.join(P.d, "panel.log")).read()[-1500:])
finally:
    for x in (P, H, R):
        if x:
            x.stop()
    shutil.rmtree(TMP, ignore_errors=True)
print("\n%s" % ("ALL PASS" if not FAILS else "%d FAILED" % len(FAILS)))
sys.exit(1 if FAILS else 0)
