#!/usr/bin/env python3
"""The panel's own port, open in plain HTTP past the owner's proxy (docs/PANEL-PORT-NOTICE-1814-DESIGN.md): a REAL panel on 0.0.0.0 in a
network of its own (unshare), this script being the proxy on 127.0.0.1 and, from the machine's other address, the outside.

  [1] 0.0.0.0 -> 127.0.0.1 on the same port: Save opens it beside; a confirmation from outside is refused; Cancel puts all back; a restart in
      the middle keeps the change; confirmed, the outside is shut and a connection kept from before is not a way in
  [2] the notice: only where a proxy on this server was seen, not where a server dials the port, not once hidden

Run: python3 tests/open_port_selftest.py      (0 = pass)      --perturb   each rule taken out must turn its own check red
"""
import http.client, json, os, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.abspath(os.environ.get("SWG_OP_PANEL") or os.path.join(HERE, "..", "swg-panel-server"))
PLANTS = {
    "127.0.0.1 is not opened beside": ('beside=srv if d["beside"] or d["widen"] else None)', "beside=None)", "[1] Save"),
    "a kept connection stays on the old listener": ('(pend.get("d") or {}).get("beside"))', "False)", "[1] a connection the proxy"),
    "…and outlives the closed port": ("or LISTENERS.get(lid) is None):", "or False):", "[1] …and one from outside"),
    "the notice for a visit from outside": ("elif not node and local and _url_host(", "elif not node and _url_host(", "[2] not for a visit from outside"),
    "the notice through a tunnel": ('_url_host(handler.headers.get("Host") or "").lower() == ', '"" != ', "[2] not for a visit by another"),
    "a server that dials the port is cut": ('or now_ - _OPEN_PORT["node"] < 86400 ', "", "[2] a server that dials"),
    "hidden comes back": ('            cur["open_port_ok"] = True\n', "            pass\n", "[2] hidden"),
    "opening it again waits for a proof": ('        if d["widen"]:', "        if False:", "[1] opened again"),
    "a server not heard since the start is forgotten": ('now_ - PANEL_STARTED < 86400', "False", "[2] after a start"),
}
if "--perturb" in sys.argv:
    src, bad = open(PANEL, encoding="utf-8").read(), 0
    one = sys.argv[sys.argv.index("--perturb") + 1] if sys.argv[-1] != "--perturb" else ""        # none named: all of them
    todo = {k: v for k, v in PLANTS.items() if one in ("", k)}
    for name, (old, new, want) in todo.items():
        d = tempfile.mkdtemp(prefix="op-plant-"); f = d + "/swg-panel-server"
        if src.count(old) != 1:
            print("  FAIL anchor not found once: " + name); bad += 1; continue
        open(f, "w", encoding="utf-8").write(src.replace(old, new)); shutil.copy2(os.path.join(HERE, "..", "VERSION"), d)
        r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, SWG_OP_PANEL=f), capture_output=True, text=True)
        red = [x for x in r.stdout.splitlines() if x.startswith("  FAIL " + want)]
        print(("  caught  " if red else "  MISSED  ") + name, flush=True); bad += not red
        shutil.rmtree(d, ignore_errors=True)
    print("%d plants, %d caught" % (len(todo), len(todo) - bad)); sys.exit(bool(bad) or not todo)
if os.environ.get("SWG_OP_NET") != "own":
    pre = [] if os.geteuid() == 0 else ["sudo", "-n"]
    if subprocess.run(pre + ["unshare", "--net", "true"], capture_output=True).returncode:
        print("  SKIP a network of its own cannot be made here (no root, no `sudo -n`, or no unshare)"); sys.exit(0)
    sys.exit(subprocess.run(pre + ["unshare", "--net", "sh", "-c", 'ip link set lo up && ip addr add 192.0.2.9/24 dev lo && exec setpriv --reuid=$0 --regid=$1 --clear-groups env SWG_OP_NET=own SWG_OP_PANEL="$2" "$3" "$4"',
                                   str(os.getuid()), str(os.getgid()), PANEL, sys.executable, os.path.abspath(__file__)]).returncode)

FAILS = []
def check(name, ok, d=""):
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  — " + str(d)[:400]), flush=True)
    if not ok: FAILS.append(name)

P, NAME, OUT = 8088, "panel.example.com", "192.0.2.9"
D = tempfile.mkdtemp(prefix="open-port-"); S = D + "/state/panel-settings.json"
for x in ("state", "conf", "stats"): os.makedirs(D + "/" + x)
json.dump({"nodes_path": D + "/state/nodes.json", "roster_path": D + "/state/users.json", "panel_settings_path": S, "config_dir": D + "/conf",
           "stats_dir": D + "/stats", "store_configs": False}, open(D + "/fleet.json", "w"))
json.dump({"access": {"panel": {"url": "https://" + NAME, "host": "0.0.0.0", "port": P}, "sub": {"url": "", "host": "127.0.0.1", "port": 8444}, "tls": {"mode": ""}}}, open(S, "w"))

def ask(c, m, u, b=None, name=NAME, tok=None):
    h = {"Host": name, "Content-Type": "application/json", **({"Authorization": "Bearer " + tok} if tok else {})}
    c.request(m, u, json.dumps(b) if b is not None else None, h); r = c.getresponse(); t = r.read()
    try: return r.status, json.loads(t)
    except ValueError: return r.status, {}
def conn(to="127.0.0.1"):       # from outside: bound to the other address, so that it does not look local
    return http.client.HTTPConnection(to, P, timeout=15, source_address=None if to == "127.0.0.1" else (OUT, 0))
def rq(m, u, b=None, to="127.0.0.1", **k):
    c = conn(to)
    try: return ask(c, m, u, b, **k)
    except OSError as e: return 0, {"e": repr(e)}
    finally: c.close()
def state(**k): time.sleep(1.2); rq("GET", "/api/state", **k); time.sleep(1.2); r = rq("GET", "/api/state", **k)[1]; return r.get("data", r)      # past the state's short memo
def start():
    p = subprocess.Popen([sys.executable, PANEL], stdout=open(D + "/log", "a"), stderr=subprocess.STDOUT, env=dict(os.environ, SWG_PANEL_FLEET=D + "/fleet.json",
        SWG_PANEL_WEB=os.path.join(HERE, ".."), SWG_PANEL_HOST="0.0.0.0", SWG_PANEL_PORT=str(P), SWG_PANEL_AUTH="", SWG_PANEL_TLS_CERT="", SWG_PANEL_TLS_KEY=""))
    end = time.time() + 40
    while rq("GET", "/healthz", name="localhost")[0] != 200:
        if time.time() > end or p.poll() is not None: print("  FAIL the panel does not start  " + open(D + "/log").read()[-800:]); sys.exit(1)
        time.sleep(.1)
    return p
def stop(p): p.terminate(); p.wait(20)
def binds(): return sorted(x.split()[3] for x in subprocess.run(["ss", "-ltnH"], capture_output=True, text=True).stdout.splitlines() if x.split()[3].endswith(":%d" % P))
def host(): return json.load(open(S))["access"]["panel"]["host"]
def save(to="127.0.0.1"): return rq("POST", "/api/access/apply", {"panel": {"url": "https://" + NAME, "host": to, "port": P}, "tls": {"mode": ""}})
def outside(): return rq("GET", "/healthz", to=OUT)[0]
BOTH, WIDE, OWN = ["0.0.0.0:%d" % P, "127.0.0.1:%d" % P], ["0.0.0.0:%d" % P], ["127.0.0.1:%d" % P]

p = start()
try:
    state(to=OUT); check("[2] not for a visit from outside", state(to=OUT).get("open_port") == 0)
    state(name="localhost"); check("[2] not for a visit by another name on 127.0.0.1: a tunnel", state(to=OUT).get("open_port") == 0)
    a = state(); check("[2] a proxy on this server was seen: the port is named", a.get("open_port") == P, a.get("open_port"))
    kept, far = conn(), conn(OUT); ask(kept, "GET", "/healthz"); ask(far, "GET", "/healthz"); ks, fs = kept.sock, far.sock
    r = save(); c = state().get("access_pending") or {}
    check("[1] Save opens 127.0.0.1 beside, and saves nothing", r[0] == 200 and c.get("beside") is True and c.get("state") == "proxy" and binds() == BOTH and host() == "0.0.0.0", (r, c, binds(), host()))
    ask(kept, "GET", "/healthz"); check("[1] a connection the proxy kept is closed after its answer, so the next one shows where it leads", kept.sock is None)
    r = rq("POST", "/api/access/confirm", {"nonce": c.get("nonce")}, to=OUT); check("[1] a confirmation from outside is refused", r[0] == 409 and host() == "0.0.0.0" and outside() == 200, r)
    r = rq("POST", "/api/access/cancel", {}); time.sleep(.3); a = state()
    check("[1] Cancel puts all back", r[0] == 200 and binds() == WIDE and outside() == 200 and not a.get("access_pending") and a.get("open_port") == P, (r, binds(), a.get("open_port")))
    save(); n = (state().get("access_pending") or {}).get("nonce"); stop(p); p = start(); c = state().get("access_pending") or {}
    check("[1] a restart in the middle: the change waits and both answer", n and c.get("nonce") == n and binds() == BOTH and outside() == 200, (n, c, binds()))
    far = conn(OUT); far.connect(); time.sleep(.3)
    r = rq("POST", "/api/access/confirm", {"nonce": n}); time.sleep(.3)
    check("[1] confirmed: the outside is shut, the proxy goes on", r[0] == 200 and binds() == OWN and outside() == 0 and rq("GET", "/healthz")[0] == 200 and host() == "127.0.0.1", (r, binds(), outside(), host()))
    try: ask(far, "GET", "/healthz"); a = far.sock is None
    except OSError: a = True
    check("[1] …and one from outside, open since before, gets no second answer", a)
    a = state(); check("[2] and there is nothing to say any more", a.get("open_port") == 0 and not a.get("access_pending"), a.get("open_port"))
    end = time.time() + 90
    while (r := save("0.0.0.0"))[1].get("code") == "cooldown" and time.time() < end: time.sleep(1)
    time.sleep(.3)
    check("[1] opened again on every address at once: nothing that reached the panel loses it", r[0] == 200 and r[1].get("applied") is True and binds() == WIDE and outside() == 200 and rq("GET", "/healthz")[0] == 200 and host() == "0.0.0.0"
          and not state().get("access_pending"), (r, binds(), outside(), host()))
    tok = (rq("POST", "/api/nodes/create", {"name": "far", "endpoint_host": "203.0.113.7"})[1].get("data") or {}).get("token")
    sync = lambda **k: rq("POST", "/api/node/sync", {"snapshot": {"hostname": "far", "generated_at": int(time.time()), "noded_version": "1.8.13", "interfaces": {}}}, tok=tok, **k)[0]
    a = sync(), state().get("open_port"), sync(to=OUT), state().get("open_port")
    check("[2] a server that dials the port itself would lose the panel: nothing is said", a == (200, P, 200, 0), a)
    stop(p); p = start(); a = state().get("open_port"); sync(); b = state().get("open_port")
    check("[2] after a start a server not heard yet may be the one that dials the port: nothing until it is", (a, b) == (0, P), (a, b))
    a = b; r = rq("POST", "/api/panel/settings", {"open_port_ok": True}); b = state().get("open_port")
    rq("POST", "/api/panel/settings", {"top_talkers": 12}); stop(p); p = start(); c = state().get("open_port")
    check("[2] hidden is hidden for good, over a restart and another Save", (a, r[0], b, c) == (P, 200, 0, 0), (a, r, b, c))
finally:
    stop(p); shutil.rmtree(D, ignore_errors=True)
print("%d FAILED" % len(FAILS) if FAILS else "all passed"); sys.exit(bool(FAILS))
