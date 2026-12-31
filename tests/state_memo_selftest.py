#!/usr/bin/env python3
"""Self-test: a page that asks after a save never gets the settings from before it (1.8.14).

/api/state is built once for every open tab and kept for STATE_CACHE_TTL. A build that was running when something was saved had read the
stores before that, ended after it, and counted as fresh: every tab, the one that saved too, got the old values for the TTL.

  [1] a build under way at the save: the next one who asks gets the new value; so does one who was already waiting for that build
  [2] nothing saved: one build serves everybody within the TTL, and the one after it is a new one
  [3] a save between two builds: the next one who asks gets the new value; a failed build is not kept
  [5] a tab still compressing the build from before a save writes nothing into the build after it
  [4] many tabs, many saves: a build at most once per save, however many ask, and the last value for everybody after the last save

Run: python3 tests/state_memo_selftest.py      (0 = pass)
     --perturb <name>   plants one regression and expects RED in its section
"""
import gzip, importlib.machinery, importlib.util, json, os, sys, threading, time, types

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PLANTS = {   # name: (section, anchor, replacement)
    "running": ("[1]", 'c["of"] is _STATE_CACHE["gen"] and ', ""),
    "after":   ("[1]", '        c = {"of": of} ', '        c = {"of": _STATE_CACHE["gen"]} '),
    "never":   ("[2]", '        return c if c and ', '        return c if False and '),
    "forever": ("[2]", ' and (time.monotonic() - c["at"]) < STATE_CACHE_TTL else None\n', " else None\n"),
    "nosave":  ("[3]", '    _STATE_CACHE["gen"] = object()\n', "    pass\n"),
    "waiters": ("[4]", '    with _state_cache_lock:\n        c = fresh()\n', "    with _state_cache_lock:\n        c = None\n"),
    "failed":  ("[3]", "        if code != 200:\n            return code, obj\n        c = {", '        c = {'),
    "shared":  ("[5]", '        c = {"of": of} ', '        c = _STATE_CACHE["memo"] or {}; c["of"] = of '),
}
src = open(os.path.join(ROOT, "swg-panel-server"), encoding="utf-8").read()
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
for n, (_, old, new) in PLANTS.items():
    if src.count(old) != 1:
        print("PERTURB FAILED: %s matched %d times" % (n, src.count(old))); sys.exit(1)
if MODE:
    src = src.replace(PLANTS[MODE][1], PLANTS[MODE][2])
P = importlib.util.module_from_spec(importlib.util.spec_from_loader("sp", importlib.machinery.SourceFileLoader("sp", os.path.join(ROOT, "swg-panel-server"))))
P.__file__ = os.path.join(ROOT, "swg-panel-server"); os.environ["SWG_NO_REEXEC"] = "1"
exec(compile(src, "swg-panel-server", "exec"), P.__dict__)
P.STATE_CACHE_TTL = 1.0

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + ("" if cond else "  - %s" % (detail,)))
    if not cond:
        FAILS.append(name)

store, inside, go, builds = {"v": "old", "code": 200}, threading.Event(), threading.Event(), [0]
def api(method, path, q, body, deps):
    builds[0] += 1; v, code = store["v"], store["code"]          # the stores are read, then the rest of the build goes on
    inside.set(); go.wait(10)
    return code, {"v": v}
P.api = api
def ask():
    code, c = P.state_memo({})
    return json.loads(c["bytes"])["v"] if code == 200 else code
def save(v):
    store["v"] = v; P._invalidate_state_cache()

got = {}
a = threading.Thread(target=lambda: got.update(first=ask())); a.start(); inside.wait(10)
b = threading.Thread(target=lambda: got.update(waiting=ask())); b.start(); time.sleep(0.2)
save("new"); go.set(); a.join(10); b.join(10)
check("[1] the next one who asks after the save gets the new value", ask() == "new", got)
check("[1] one who was waiting for that build too", got.get("waiting") == "new", got)
P._invalidate_state_cache(); n = builds[0]; r = [ask() for _ in range(5)]
check("[2] one build for everybody within the TTL", builds[0] == n + 1 and r == ["new"] * 5, (builds[0] - n, r))
store["v"] = "later"; time.sleep(1.1)
check("[2] after the TTL a new one", ask() == "later" and builds[0] == n + 2, (builds[0] - n,))
save("again")
check("[3] a save between two builds", ask() == "again")
store["code"] = 500; P._invalidate_state_cache(); bad = ask(); store["code"] = 200; store["v"] = "well"
check("[3] a failed build is told and not kept", bad == 500 and ask() == "well", bad)

P.STATE_CACHE_TTL = 60.0; inside.clear(); go.clear(); P._invalidate_state_cache(); n = builds[0]      # twenty tabs ask while one build is under way
r = []; ts = [threading.Thread(target=lambda: r.append(ask())) for _ in range(20)]
for t in ts: t.start()
inside.wait(10); time.sleep(0.3); save("during"); go.set()
for t in ts: t.join(20)
check("[4] a save during a build that twenty wait for: that build and one more", builds[0] - n == 2 and r.count("during") >= 19, (builds[0] - n, r))
def slow(method, path, q, body, deps):
    builds[0] += 1; v = store["v"]; time.sleep(0.01); return 200, {"v": v}
P.api = slow; end = [False]; n = builds[0]
def tab():
    while not end[0]: ask()
ts = [threading.Thread(target=tab) for _ in range(12)]
for t in ts: t.start()
for i in range(40): save("s%d" % i); time.sleep(0.005 * (i % 5))
time.sleep(0.2); end[0] = True
for t in ts: t.join(20)
check("[4] twelve tabs asking without a pause, forty saves: no more builds than saves", 1 <= builds[0] - n <= 41, builds[0] - n)
check("[4] ...and then everybody has the last value", [ask() for _ in range(3)] == ["s39"] * 3)

P.api = lambda *a: (200, {"v": store["v"]})
inside.clear(); go.clear(); sent = {}
def compress(b, level):
    if b"early" in b: inside.set(); go.wait(10)                      # the first tab's compression is slow
    return gzip.compress(b, level)
P.gzip = types.SimpleNamespace(compress=compress)
H = next(k for k in vars(P).values() if isinstance(k, type) and "_send_state_bytes" in vars(k))
def tab_gz(name):
    h = types.SimpleNamespace(headers={"Accept-Encoding": "gzip"}, deps={}, _send_bytes=lambda code, b, encoding="": sent.__setitem__(name, json.loads(gzip.decompress(b))["v"]))
    h._send_state_bytes = lambda c: H._send_state_bytes(h, c); H._send_state(h)
save("early"); a = threading.Thread(target=lambda: tab_gz("first")); a.start(); inside.wait(10)
save("late"); P.state_memo({}); go.set(); a.join(10); tab_gz("next"); tab_gz("third")
check("[5] the first tab gets the build it asked for, every later one the values after the save", sent == {"first": "early", "next": "late", "third": "late"}, sent)

if MODE:
    hit = [f for f in FAILS if f.startswith(PLANTS[MODE][0])]
    print("\nPERTURB %s (%s)" % ("OK" if hit else "FAILED", MODE)); sys.exit(0 if hit else 1)
print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d" % len(FAILS)))
sys.exit(1 if FAILS else 0)
