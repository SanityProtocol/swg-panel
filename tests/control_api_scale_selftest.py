#!/usr/bin/env python3
"""Self-test — the control API (1.8.15) on a big panel: 10,000 devices of 5,000 users, one of them over a limit, one group of all of them, 20 nodes.

  [1] three programs write without a pause, one change after another, while every node syncs: no sync is refused (the panel
      refuses one that waited 10 s for its turn) or kept past 7 s, and no change is lost. On a box so busy that one change
      alone takes over 200 ms (60 when it is idle) the 7 s are not asked: they would measure the box
  [2] every user read a page at a time, each once; a page of 1,000 and a filter that looks at every user are answered in time
  [3] the same of the devices, where each row also says what its server last reported, and of the servers and interfaces
  The times are printed; the limits below are wide, for a busy box.

Run: python3 tests/control_api_scale_selftest.py      (0 = pass)
     --perturb <name>   PLANTS: one guard out of a copy of the panel; its check must go red
"""
import base64, hashlib, http.client, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PANEL = os.path.join(ROOT, "swg-panel-server")
PLANTS = {
    # each change reads the whole ledger and every user under the lock: what the syncs would wait for
    "heavy": ("[1]", "                _v2_allow(rec, row)\n                _REQ.app_by", "                _v2_allow(rec, row); time.sleep(4)\n                _REQ.app_by"),
    "members": ("[2] the one user", "        return self.volume(\"group\", gid, g, lambda: [u for u in (g.get(\"users\") or ()) if isinstance(u, str) and u in users])",
                "        m = [u for u in (g.get(\"users\") or ()) if isinstance(u, str) and u in users]\n        return self.volume(\"group\", gid, g, lambda: m)"),
    "perrow": ("[2]", "        return self.memo(\"groups\", make).get(uid, [])", "        return make().get(uid, [])"),
    "reports": ("[3]", "        if k not in self._idx:\n            snap", "        if True:\n            snap"),
    "seats": ("[3] the servers", "        return self.memo(\"seats\", make)", "        return make()"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
TMP = tempfile.mkdtemp(prefix="v2scale-")
if MODE:
    src = open(PANEL, encoding="utf-8").read()
    _sec, old, new = PLANTS[MODE]
    if src.count(old) != 1:
        print("STALE ANCHOR (%d)" % src.count(old)); sys.exit(1)
    PANEL = os.path.join(TMP, "swg-panel-server")
    open(PANEL, "w", encoding="utf-8").write(src.replace(old, new))
FAILS = []
NODES, USERS, DEVS = 20, 5000, 10000


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + "  — " + str(detail)[:600], flush=True)
    if not ok:
        FAILS.append(name)


def req(method, path, data=None, token=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=60)
    t = time.monotonic()
    c.request(method, path, body=json.dumps(data) if data is not None else None, headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    r = c.getresponse(); out = r.read(); c.close()
    return r.status, json.loads(out or b"{}"), time.monotonic() - t


key = lambda i: base64.b64encode(hashlib.sha256(str(i).encode()).digest()).decode()
pct = lambda a, q: sorted(a)[min(len(a) - 1, int(len(a) * q))] if a else 0
P = None
try:
    st = os.path.join(TMP, "state"); os.makedirs(st); os.makedirs(os.path.join(TMP, "stats"))
    json.dump({"n%d" % n: {"id": "n%d" % n, "name": "node %d" % n, "created": 1, "ifaces": {}, "token_sha": hashlib.sha256(b"tok-n%d" % n).hexdigest()} for n in range(NODES)}, open(st + "/nodes.json", "w"))
    toks = ["swgc_" + str(i) * 64 for i in range(3)]
    json.dump({"api": {"control": {"on": True, "list": [{"id": "a%d" % i, "name": "a%d" % i, "hash": hashlib.sha256(("swg-control\x00" + t).encode()).hexdigest(), "areas": {"people": "change", "servers": "read"}} for i, t in enumerate(toks)]}}},
              open(st + "/panel-settings.json", "w"))
    json.dump({"users": {"u%05d" % i: {"name": "User %d" % i, "created_at": 1700000000 + i // 50, **({"volume": {"c": 10 ** 8 if i == 7 else 10 ** 11, "period": "m", "at": "cut"}} if i % 2 else {})} for i in range(USERS)},
               "groups": {"g%d" % g: {"name": "Group %d" % g, "users": ["u%05d" % i for i in range(g, USERS, 20)]} for g in range(20)} | {"all": {"name": "Everyone", "users": ["u%05d" % i for i in range(USERS)]}},
               "peers": {"p%05d" % i: {"id": "p%05d" % i, "user_id": "u%05d" % (i % USERS), "title": "d%d" % i, "pubkey": key(i), "psk": "", "created_at": 1,
                                       "targets": [{"node": "n%d" % (i % NODES), "iface": "awg0", "ip": "10.%d.%d.%d/32" % (i % NODES, i // NODES // 250, i // NODES % 250 + 2)}]} for i in range(DEVS)}}, open(st + "/users.json", "w"))
    json.dump({"nodes_path": st + "/nodes.json", "roster_path": st + "/users.json", "stats_dir": TMP + "/stats"}, open(TMP + "/fleet.json", "w"))
    sk = socket.socket(); sk.bind(("127.0.0.1", 0)); PORT = sk.getsockname()[1]; sk.close()
    P = subprocess.Popen([sys.executable, PANEL], stdout=open(TMP + "/log", "w"), stderr=subprocess.STDOUT, env={
        **os.environ, "SWG_CONTROL_API": "1", "SWG_PANEL_FLEET": TMP + "/fleet.json", "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1", "SWG_PANEL_PORT": str(PORT),
        "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_NO_REEXEC": "1"})
    for _ in range(600):
        try:
            if req("GET", "/api/v1/health")[0] == 200:
                break
        except OSError:
            pass
        time.sleep(0.1)
    grown = False
    shot = lambda: [{"hostname": "n", "noded_version": "t", "kind": "bare", "interfaces": {"awg0": {"peers": [
        {"public_key": key(i), "rx_bytes": 1000, "tx_bytes": 1000 + (2 * 10 ** 8 if i == 7 and grown else 0)} for i in range(n, DEVS, NODES)]}}} for n in range(NODES)]
    snaps = shot()
    stop, syncs, writes, bad, lost = threading.Event(), [], [], [], []

    def node(n, quiet):
        while not stop.is_set():
            try:
                s, o, t = req("POST", "/api/node/sync", {"snapshot": {**snaps[n], "generated_at": int(time.time())}}, token="tok-n%d" % n)
            except Exception as e:                       # no answer at all: as bad as a refusal
                s, o, t = 0, repr(e), 60
            (quiet if quiet is not None else syncs).append(t)
            if s != 200 or "desired" not in o:
                bad.append((s, str(o)[:200]))
            stop.wait(5)

    def program(i):
        n = 0
        while not stop.is_set():
            try:
                s, o, t = req("POST", "/api/v2/users", {"name": "w", "external_id": str(n), "expires_at": int(time.time()) + 9999}, token=toks[i])
            except Exception as e:
                s, o, t = 0, repr(e), 60
            writes.append(t); n += 1
            if s != 201:
                lost.append((s, o))
    print("[1] writes without a pause beside %d nodes" % NODES)
    first, calm = [], []                                 # a panel's first sync of every node fills what later ones reuse: not counted
    for into in (first, calm):
        th = [threading.Thread(target=node, args=(n, into)) for n in range(NODES)]
        [t.start() for t in th]; time.sleep(1 if into is first else 15); stop.set(); [t.join() for t in th]; stop.clear()
        grown = True; snaps = shot()                     # user 7's device has used 200 MB since: over its limit of 100
    bad.clear()
    alone = [req("POST", "/api/v2/users", {"name": "w0"}, token=toks[0])[2] for _ in range(10)]
    th = [threading.Thread(target=node, args=(n, None)) for n in range(NODES)] + [threading.Thread(target=program, args=(i,)) for i in range(3)]
    [t.start() for t in th]; time.sleep(20); stop.set(); [t.join() for t in th]
    said = "a change alone: median %.0f ms; %d changes, one: median %.0f ms, worst %.0f ms; a sync: median %.0f ms, worst %.0f ms (without changes: %.0f, %.0f)" % (
        pct(alone, .5) * 1e3, len(writes), pct(writes, .5) * 1e3, max(writes) * 1e3, pct(syncs, .5) * 1e3, max(syncs) * 1e3, pct(calm, .5) * 1e3, max(calm) * 1e3)
    have = sum(1 for u in json.load(open(st + "/users.json"))["users"].values() if u["name"] == "w")
    slow_box = MODE == "" and pct(alone, .5) > 0.2
    check("[1] every sync answered, none refused or kept past 7 s", not bad and (slow_box or max(syncs) < 7), (said, bad[:2], "a busy box: the 7 s not asked" if slow_box else ""))
    check("[1] every change answered is there", not lost and have == len(writes), (len(writes), have, lost[:2]))

    have += len(alone)
    print("[2] reading %d users" % (USERS + have))
    seen, cur, times = [], "", []
    while True:
        s, o, t = req("GET", "/api/v2/users?limit=1000" + ("&cursor=" + cur if cur else ""), token=toks[0])
        seen += [u["id"] for u in o["data"]]; times.append(t); cur = o["next"]
        if not cur:
            break
    check("[2] every user once, a page of 1,000 within 2 s", len(seen) == len(set(seen)) == USERS + have and max(times) < 2, "%d pages, worst %.0f ms" % (len(times), max(times) * 1e3))
    walk = min(req("GET", "/api/v2/users?q=nobody-has-this", token=toks[0])[2] for _ in range(3))     # every user looked at, no limit read
    s, o, t = min((req("GET", "/api/v2/users?state=over_limit", token=toks[0]) for _ in range(3)), key=lambda x: x[2])
    check("[2] the one user over a limit among all of them, without walking each group's members for each user", s == 200 and [u["id"] for u in o["data"]] == ["u00007"]
          and t < max(0.3, 12 * walk), ("%.0f ms, a plain walk %.0f ms" % (t * 1e3, walk * 1e3), str(o)[:120]))
    print("[3] reading %d devices" % DEVS)
    seen, cur, times = [], "", []
    while True:
        s, o, t = req("GET", "/api/v2/devices?limit=1000" + ("&cursor=" + cur if cur else ""), token=toks[0])
        seen += [u["id"] for u in o["data"]]; times.append(t); cur = o["next"]
        if not cur:
            break
    applied = {x["applied"] for u in o["data"] for x in u["connections"]}
    check("[3] every device once, a page of 1,000 within 2 s", len(seen) == len(set(seen)) == DEVS and max(times) < 2 and applied <= {"yes", "waiting", "server_offline"}, "%d pages, worst %.0f ms, %s" % (len(times), max(times) * 1e3, applied))
    for q in ("devices?online=true", "devices?state=over_limit", "devices?server=n3&kind=wireguard&limit=10", "users?online=true"):
        s, o, t = min((req("GET", "/api/v2/" + q, token=toks[0]) for _ in range(3)), key=lambda x: x[2])
        check("[3] %s, asked of every row, the reports read once" % q, s == 200 and t < max(0.15, 30 * walk) and (len(o["data"]) == 10) == ("limit=10" in q), "%.0f ms, %d rows" % (t * 1e3, len(o["data"])))
    s, o, t = min((req("GET", "/api/v2/servers", token=toks[0]) for _ in range(3)), key=lambda x: x[2])
    s2, o2, t2 = min((req("GET", "/api/v2/interfaces?accepts=true", token=toks[0]) for _ in range(3)), key=lambda x: x[2])
    check("[3] the servers and their interfaces, each device counted in one pass", s == s2 == 200 and len(o["data"]) == NODES and sum(x["devices"] for x in o["data"]) == DEVS and max(t, t2) < max(0.04, 8 * walk), "%.0f and %.0f ms, a plain walk %.0f ms" % (t * 1e3, t2 * 1e3, walk * 1e3))
    check("the panel's log holds no traceback", "Traceback" not in open(TMP + "/log").read(), "")
finally:
    if P:
        P.terminate()
        try:
            P.wait(20)
        except subprocess.TimeoutExpired:
            P.kill()
    shutil.rmtree(TMP, ignore_errors=True)
if MODE:
    hit = [f for f in FAILS if f.startswith(PLANTS[MODE][0])]
    print("perturb %s: %s" % (MODE, "caught" if hit else "NOT CAUGHT")); sys.exit(0 if hit else 1)
print("\n%s" % ("ALL PASS" if not FAILS else "%d FAILED" % len(FAILS)))
sys.exit(1 if FAILS else 0)
