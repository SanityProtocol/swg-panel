#!/usr/bin/env python3
"""Self-test: swg-noded reads each server's live streams (1.8.13 card 7, docs/ONLINE-STREAMS-PLAN.md §2–§3).

  1  streams.json (our WDTT builds, csqtt 2.6): {password: live streams} while the server is active and the file is under
     90 s old; a missing, stale, unparsable file or a stopped server says nothing (None, never 0); bad values are dropped
  2  …stat once a pass, parsed again only when the file changed; a half-written file is read again next pass
  3  MRTT's server.log: its `active` total while its timestamp is under 30 s old and the server runs
  4  wdtt_snapshot: a listed password gets its count, the instance the sum — the owner's password (not in the store) leaves
     the node only inside that sum; no file → no `streams` key anywhere
  5  csqtt_snapshot: a 2.6 server as WDTT; MRTT the total alone, from <cfgdir>/mrtt/server.log; 2.5 (no file) nothing
  6  hackdiaz (its journal, read by a thread of its own): a run read whole on its first sight, then followed from the
     cursor; ups − downs per device address, an id not ours as "other"; a down with no up ignored
  7  …a run read whole beside a follow is not counted twice (the watermark)
  8  …the start-line rule: a run whose «Listening on» line was not read is not reported; nor a proxy that is not running
     (the row's `running`)
  9  …a restart (a new invocation) starts over; a stopped unit drops out; another proxy's restart loses no line (--cursor,
     not --after-cursor: journalctl before v255); a failed follow reports nothing and the next goes on after its last line
     (no run read whole again); a failed whole read waits HD_RETRY_AFTER; the snapshot never reads the journal; logging Off
     reports nothing and drops what was read, and an answer read before it is never shown; not on Docker, nor another fork
  10 the journal reader itself: streamed JSON, ordered by the monotonic time (the wall clock steps back), a message
     journald printed as bytes, a non-zero exit is a failure; a unit's run from systemd's invocation link

Run: python3 tests/online_streams_node_selftest.py   (0 = pass)
     --perturb-owner      a password the store does not list rides out with its count  → RED 4
     --perturb-stale      a streams.json of any age is believed                         → RED 1
     --perturb-inactive   a stopped server's file is believed                           → RED 1
     --perturb-mrtt       MRTT's stale timestamp is believed                            → RED 3
     --perturb-startline  a hackdiaz run is reported without its start line             → RED 8
     --perturb-running    a hackdiaz proxy that is not running is reported              → RED 8
     --perturb-watermark  the whole read's tail is counted again by the follow          → RED 7
     --perturb-newrun     a restarted hackdiaz keeps its last run's counts              → RED 9
     --perturb-key        a client id is reported as sent, not as an address or "other" → RED 6
     --perturb-aftercursor  the follow seeks with --after-cursor                        → RED 9
     --perturb-keepfollow   a failed follow throws away every run's state               → RED 9
     --perturb-retry        a failed whole read is tried again every pass               → RED 9
     --perturb-off          logging Off still reports                                   → RED 9
     --perturb-gen          an answer read before a drop is shown after it              → RED 9
     --perturb-realtime     a run's lines ordered by the wall clock                     → RED 10
"""
import json, os, sys, tempfile, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NODED = os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded")

PLANTS = {
    "--perturb-owner": ('            if _pw in pwds:\n                pwds[_pw]["streams"] = _n\n        srvpub',
                        '            pwds.setdefault(_pw, {})["streams"] = _n\n        srvpub'),
    "--perturb-stale": ('    if mt is None or d is None or now - mt > STREAMS_FRESH:\n',
                        '    if mt is None or d is None:\n'),
    "--perturb-inactive": ('    if active != "active":\n        return None\n    mt, d = _json_if_changed(cache, path, _streams_shape)\n',
                           '    mt, d = _json_if_changed(cache, path, _streams_shape)\n'),
    "--perturb-mrtt": ('    if d is None or now - d[1] > MRTT_STATS_FRESH:\n', '    if d is None:\n'),
    "--perturb-startline": ('    return {k: dict(s["n"]) for k, s in u.items() if s["up"]}\n',
                            '    return {k: dict(s["n"]) for k, s in u.items()}\n'),
    "--perturb-running": ('for k, m in out.items() if hd.get(k)} if g', 'for k, m in out.items() if k in hd} if g'),
    "--perturb-watermark": ('                    if mono < wm[0] or (mono == wm[0] and cur in wm[1]):\n                        continue\n',
                            ''),
    "--perturb-newrun": ('    for k in [k for k in u if u[k]["inv"] != runs.get(k)]:\n', '    for k in [k for k in u if not runs.get(k)]:\n'),
    "--perturb-aftercursor": ('_hd_journal(["--cursor=" + st["cur"]]', '_hd_journal(["--after-cursor=" + st["cur"]]'),
    "--perturb-keepfollow": ('            st["cur"] = last or st["cur"]            # every line up to `last` is counted',
                             '            st.update(cur=None)\n            u.clear()                                # every line up to `last` is counted'),
    "--perturb-retry": ('and k not in u and inv not in st["retry"]}', 'and k not in u}'),
    "--perturb-off": ('        if TURN_DOCKER or not hd or log_level() == LOG_OFF:\n', '        if TURN_DOCKER or not hd:\n'),
    "--perturb-gen": ('if hd.get(k)} if g == _HD["gen"] else {}\n', 'if hd.get(k)}\n'),
    "--perturb-realtime": ('int(e.get("__MONOTONIC_TIMESTAMP") or 0)', 'int(e.get("__REALTIME_TIMESTAMP") or 0)'),
    "--perturb-key": ('    return "other"\n\n\ndef _hd_apply', '    return cid\n\n\ndef _hd_apply'),
}
MODE = next((a for a in sys.argv[1:] if a in PLANTS), None)

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)

def load(path, name):
    src = open(path, encoding="utf-8").read()
    if MODE:
        cut, new = PLANTS[MODE]
        # ⚠️ ASSERT THE ANCHOR. A perturbation that matches nothing leaves a clean pass behind.
        assert src.count(cut) == 1, "perturbation anchor for %s missing or not unique — would FALSE-PASS" % MODE
        src = src.replace(cut, new, 1)
    m = types.ModuleType(name)
    m.__dict__.update({"__name__": name, "__file__": path})
    exec(compile(src.split("\nif __name__ ==")[0], os.path.basename(path), "exec"), m.__dict__)
    return m

N = load(NODED, "n")
TMP = tempfile.mkdtemp(prefix="online-streams-")
NOW = int(time.time())

def put(path, obj, age=0):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj))
    os.utime(path, (NOW - age, NOW - age))

print("1  streams.json")
C = {}
p1 = os.path.join(TMP, "w1", "streams.json")
put(p1, {"pwA": 3, "pwB": 1, "owner": 5})
check("fresh, active: the map", N._streams_by_password(C, p1, "active", NOW) == {"pwA": 3, "pwB": 1, "owner": 5})
check("the server not active: None", N._streams_by_password(C, p1, "inactive", NOW) is None)
put(p1, {"pwA": 3}, age=91)
check("older than 90 s: None (a hung server, a rollback)", N._streams_by_password(C, p1, "active", NOW) is None)
put(p1, {"pwA": 3}, age=89)
check("…89 s: still believed (the writer's heartbeat is 60 s)", N._streams_by_password(C, p1, "active", NOW) == {"pwA": 3})
check("no file: None", N._streams_by_password(C, os.path.join(TMP, "nope", "streams.json"), "active", NOW) is None)
put(p1, "[1, 2]")
check("not an object: None", N._streams_by_password(C, p1, "active", NOW) is None)
put(p1, {"a": "3", "b": -1, "c": 2.5, "d": True, "e": 0, "f": 7})
check("only positive ints kept", N._streams_by_password(C, p1, "active", NOW) == {"f": 7},
      N._streams_by_password(C, p1, "active", NOW))
put(p1, {})
check("nobody on: {} (known, zero)", N._streams_by_password(C, p1, "active", NOW) == {})

print("2  parsed only when changed")
C2, loads = {}, []
_jl = N.json.load
N.json.load = lambda f, **k: loads.append(1) or _jl(f, **k)
try:
    put(p1, {"pwA": 2})
    for _ in range(3):
        N._streams_by_password(C2, p1, "active", NOW)
    check("three passes, one parse", len(loads) == 1, len(loads))
    put(p1, {"pwA": 2, "pwB": 9}, age=1)
    check("a rewritten file is parsed again", N._streams_by_password(C2, p1, "active", NOW) == {"pwA": 2, "pwB": 9} and len(loads) == 2)
    put(p1, '{"pwA": 2, "pw')
    check("caught mid-write: nothing this pass", N._streams_by_password(C2, p1, "active", NOW) is None)
    os.utime(p1, (NOW, NOW))
    with open(p1, "w") as f:
        f.write('{"pwA": 4}')
    os.utime(p1, (NOW, NOW))
    check("…and read again on the next", N._streams_by_password(C2, p1, "active", NOW) == {"pwA": 4})
finally:
    N.json.load = _jl
N._streams_prune(C2, set())
check("pruned to the pass's files", C2 == {})

print("3  MRTT server.log")
pm = os.path.join(TMP, "m1", "mrtt", "server.log")
put(pm, {"active": 14, "total": 99, "timestamp": NOW - 5})
check("fresh: its total", N._mrtt_streams(C, pm, "active", NOW) == 14)
check("not active: None", N._mrtt_streams(C, pm, "inactive", NOW) is None)
put(pm, {"active": 14, "total": 99, "timestamp": NOW - 31}, age=1)
check("a timestamp over 30 s old: None", N._mrtt_streams(C, pm, "active", NOW) is None)
put(pm, {"active": "14", "timestamp": NOW}, age=2)
check("a non-int total: None", N._mrtt_streams(C, pm, "active", NOW) is None)
put(pm, '{"active": 3, "tim', age=3)
check("a partial file: None", N._mrtt_streams(C, pm, "active", NOW) is None)

print("4  wdtt_snapshot")
WROOT = os.path.join(TMP, "wdtt")
put(os.path.join(WROOT, "wd1", "passwords.json"), {"passwords": {"pwA": {"device_id": ""}, "pwB": {"device_id": ""}}, "devices": {}})
put(os.path.join(WROOT, "wd1", "streams.json"), {"pwA": 3, "owner": 5})
put(os.path.join(WROOT, "wd2", "passwords.json"), {"passwords": {"pwC": {"device_id": ""}}, "devices": {}})
class _R:
    returncode, stdout = 1, ""
N._wdtt_load = lambda: {"wd1": {"iface": "wd1", "fork": "amurcanov"}, "wd2": {"iface": "wd2", "fork": "amurcanov"}}
N._wdtt_dir = lambda i: os.path.join(WROOT, i)
N._unit_active = lambda svc: "active"
N._dump_of = lambda *a, **k: _R()
N._wdtt_server_pub = lambda i: ""
N._wdtt_iface_traffic = lambda i: (0, 0, 0, 0)
N._wdtt_installed_ver = lambda f: ""
N._wdtt_applied_dns = lambda i, inst: ""
N._wdtt_raw = lambda inst: None
N._env_listen = lambda p: ""
N.NODE_KIND = "baremetal"
try:
    ws = {r["iface"]: r for r in N.wdtt_snapshot()}
except Exception as ex:
    ws = {}
    check("wdtt_snapshot runs", False, repr(ex))
w1 = ws.get("wd1", {})
check("the instance's total: every password, the owner's included", w1.get("streams") == 8, w1.get("streams"))
check("a listed password: its count", (w1.get("passwords") or {}).get("pwA", {}).get("streams") == 3, w1.get("passwords"))
check("a listed password with no stream: no key", "streams" not in (w1.get("passwords") or {}).get("pwB", {"streams": 0}))
check("the owner's password never leaves the node", "owner" not in (w1.get("passwords") or {}), list((w1.get("passwords") or {})))
w2 = ws.get("wd2", {})
check("no streams.json: no `streams` key, on the instance or a password",
      "streams" not in w2 and all("streams" not in e for e in (w2.get("passwords") or {}).values()), w2)

print("5  csqtt_snapshot")
CROOT = os.path.join(TMP, "csqtt")
lines = {"c26": "2.5", "c25": "2.5", "cm": "mrtt"}
put(os.path.join(CROOT, "c26", "streams.json"), {"pwX": 2, "pwY": 1, "owner": 4})
put(os.path.join(CROOT, "cm", "mrtt", "server.log"), {"active": 6, "timestamp": NOW})
put(os.path.join(CROOT, "cm", "server.log"), {"active": 99, "timestamp": NOW})   # Docker's supervisor log: never read
N._csqtt_load = lambda: {i: {"iface": i, "listen": "0.0.0.0:1"} for i in lines}
N._csqtt_dir = lambda i: os.path.join(CROOT, i)
N._csqtt_running_line = lambda i: lines[i]
N._csqtt_cut_line = lambda i: ""
N._csqtt_installed_ver = lambda line: ""
N._turn_own_dns = lambda d: N.OWN_DNS_UNKNOWN
N._csqtt_applied_dns = lambda i, inst: ""
N._csqtt_read_store = lambda sd, line: {"passwords": {"pwX": {}, "pwY": {}, "pwZ": {}}, "devices": {}}
try:
    cs = {r["iface"]: r for r in N.csqtt_snapshot()}
except Exception as ex:
    cs = {}
    check("csqtt_snapshot runs", False, repr(ex))
c26, c25, cm = cs.get("c26", {}), cs.get("c25", {}), cs.get("cm", {})
check("2.6: the total and each listed password's count",
      c26.get("streams") == 7 and c26["passwords"]["pwX"].get("streams") == 2 and c26["passwords"]["pwY"].get("streams") == 1
      and "streams" not in c26["passwords"]["pwZ"] and "owner" not in c26["passwords"], c26)
check("2.5 (no file): nothing", "streams" not in c25 and all("streams" not in e for e in c25.get("passwords", {}).values()), c25)
check("MRTT: its server.log's total, from <cfgdir>/mrtt", cm.get("streams") == 6, cm.get("streams"))
check("MRTT: no password gets a count", all("streams" not in e for e in cm.get("passwords", {}).values()), cm.get("passwords"))
lines.pop("c26")
N.csqtt_snapshot()
check("an instance gone: its file leaves the cache", not any("/c26/" in p for p in N._CSQTT_STREAMS), list(N._CSQTT_STREAMS))

print("6–9  hackdiaz from its journal (a fake journal: the reader's logic; the real journald was checked live)")
J, RUNS, CALLS, HOOK = [], {}, [], []
FAILJ = [None]                                 # "now": the call fails at once · "mid": after its first entry · "whole": only a whole read
def jadd(inv, msg):
    J.append((inv, "2026/12/16 03:00:00 " + msg, 1000 + len(J), "c%d" % len(J)))
def fake_journal(args):
    """journalctl as on Debian 12 (systemd 252): seek to the cursor, then step 1 (--cursor) or 2 (--after-cursor) MATCHING
    entries — so --after-cursor loses the first matching entry whenever the cursor's own entry is not matched."""
    CALLS.append(list(args))
    whole = not any(a.startswith(("--cursor=", "--after-cursor=")) for a in args)
    if FAILJ[0] == "now" or (FAILJ[0] == "whole" and whole):
        raise OSError("journalctl exited 1")
    invs = {a.split("=", 1)[1] for a in args if a.startswith("_SYSTEMD_INVOCATION_ID=")}
    seek = next(((a.split("=c", 1)[0], int(a.split("=c", 1)[1])) for a in args if a.startswith(("--cursor=", "--after-cursor="))), None)
    out = [e for i, e in enumerate(J) if i >= (seek[1] if seek else 0) and e[0] in invs]
    if seek and seek[0] == "--after-cursor":
        out = out[1:]
    for n, e in enumerate(out):
        if FAILJ[0] == "mid" and n == 1:
            raise OSError("journalctl killed")
        yield e
    if HOOK:
        HOOK.pop(0)()
N._hd_journal = fake_journal
N._hd_inv = lambda unit: RUNS.get(unit, ("inactive", ""))[1]
N.TURN_DOCKER = False
N._HD["thread"] = "test"                       # no thread here: each tick runs the thread's one pass itself
A, B, X = "vk-turn-proxy-samosvalishe-56009", "vk-turn-proxy-samosvalishe-56010", "vk-turn-proxy-WINGS-N-56000"
TPS = [{"service": A}, {"service": X}]
def rows():                                    # the pass's proxy rows: `running` as _attach_turn_running reads it
    return [dict(t, running=RUNS.get(t["service"], ("", ""))[0] == "active") for t in TPS]
def tick(tps=None):
    r = rows() if tps is None else tps
    N.turn_streams(r)                          # a snapshot: which units it wants read
    N._hd_pass()                               # the thread's read
    return N.turn_streams(r)                   # the next snapshot: the thread's answer
def whole_reads(since):
    return [c for c in CALLS[since:] if not any(a.startswith(("--cursor=", "--after-cursor=")) for a in c)]

RUNS[A] = ("active", "r1")
jadd("r1", "[INFO] Starting server listen=:56009")
jadd("r1", "[INFO] Listening on :56009")
jadd("r1", "[INFO] Session up: client=swg-10-8-0-5 from=87.240.1.1:3478")
jadd("r1", "[INFO] Session up: client=swg-10-8-0-5 from=87.240.1.1:3479")
jadd("r1", "[INFO] Session up: client=freeturn-cli-ab12 from=87.240.1.1:3480")
jadd("r1", "[INFO] Session down: client=swg-10-8-0-77 from=87.240.1.1:3481")    # its up was before what was read
g = tick()
check("6 first sight: the run read whole — ups per address, an id not ours as other", g == {A: {"10.8.0.5": 2, "other": 1}}, g)
check("6 …another fork's proxy is not read", X not in g)
check("6 …a down with no up is ignored", "10.8.0.77" not in g.get(A, {}), g)
before = len(CALLS)
jadd("r1", "[INFO] Session down: client=swg-10-8-0-5 from=87.240.1.1:3478")
jadd("r1", "[INFO] Session up: client=swg-010-8-0-11 from=87.240.1.1:3490")
g = tick()
check("6 then followed from the cursor: a down and a new up (the id's numbers normalised)",
      g == {A: {"10.8.0.5": 1, "10.8.0.11": 1, "other": 1}}, g)
check("6 …one journal read, from the cursor (--cursor, its own entry skipped)",
      len(CALLS) - before == 1 and any(a.startswith("--cursor=") for a in CALLS[-1]), CALLS[before:])
check("6 key: not an address → other", N._hd_key("swg-300-1-1-1") == "other" and N._hd_key("swg-10-8-0-5-x") == "other"
      and N._hd_key("swg-10-8-0-5") == "10.8.0.5" and N._hd_key("") == "other")

# 7: B appears; its whole read runs AFTER the follow, and a line it logs between the two is read by both
RUNS[B] = ("active", "rb")
jadd("rb", "[INFO] Listening on :56010")
jadd("rb", "[INFO] Session up: client=swg-10-9-0-2 from=87.240.1.1:1")
HOOK.append(lambda: jadd("rb", "[INFO] Session up: client=swg-10-9-0-2 from=87.240.1.1:2"))   # after the follow, before B's read
TPS.append({"service": B})
g = tick()
check("7 a new proxy read whole beside the follow", g.get(B) == {"10.9.0.2": 2}, g)
g = tick()
check("7 …the line both reads saw is counted once", g.get(B) == {"10.9.0.2": 2}, g)
jadd("rb", "[INFO] Session down: client=swg-10-9-0-2 from=87.240.1.1:1")
g = tick()
check("7 …and later lines still count", g.get(B) == {"10.9.0.2": 1}, g)

# 8: the start-line rule
C3 = "vk-turn-proxy-samosvalishe-56011"
RUNS[C3] = ("active", "rc")
jadd("rc", "[INFO] Session up: client=swg-10-7-0-2 from=87.240.1.1:1")     # its start line capped (LogLevelMax) or rotated out
TPS.append({"service": C3})
g = tick()
check("8 a run whose «Listening on» line was not read: not reported", C3 not in g and A in g, g)
RUNS[A] = ("activating", "r1")
g = tick()
check("8 a proxy that is not running: not reported", A not in g, g)
RUNS[A] = ("active", "r1")
g = tick()
check("8 …back when it is", g.get(A) == {"10.8.0.5": 1, "10.8.0.11": 1, "other": 1}, g)

# 9
RUNS[A] = ("active", "r2")
jadd("r2", "[INFO] Listening on :56009")
jadd("r2", "[INFO] Session up: client=swg-10-8-0-9 from=87.240.1.1:1")
g = tick()
check("9 a restart (a new invocation): only the new run", g.get(A) == {"10.8.0.9": 1}, g)
RUNS[A] = ("inactive", "")
g = tick()
check("9 stopped: dropped", A not in g, g)
RUNS[A] = ("active", "r2")
g = tick()
check("9 …back: its run read whole again", g.get(A) == {"10.8.0.9": 1} and g.get(B) == {"10.9.0.2": 1}, g)
# A proxy restarts while the last line read is its own: the next follow's cursor entry is not among the runs matched
jadd("r2", "[INFO] Session up: client=swg-10-8-0-10 from=87.240.1.1:2")
g = tick()
check("9 (setup) the last line read is A's", g.get(A) == {"10.8.0.9": 1, "10.8.0.10": 1}, g)
RUNS[A] = ("active", "r3")
jadd("r3", "[INFO] Listening on :56009")
jadd("rb", "[INFO] Session down: client=swg-10-9-0-2 from=87.240.1.1:2")
g = tick()
check("9 another proxy's restart loses none of B's lines (journalctl before v255 and --after-cursor did)",
      g.get(B) == {} and g.get(A) == {}, g)
# a follow that fails half-way: what it counted stands, the next read goes on after it, nothing is read whole again
jadd("rb", "[INFO] Session up: client=swg-10-9-0-3 from=87.240.1.1:3")
jadd("rb", "[INFO] Session up: client=swg-10-9-0-4 from=87.240.1.1:4")
FAILJ[0] = "mid"
g = tick()
check("9 a failed journal read: nothing reported", g == {}, g)
FAILJ[0] = None
for i, e in enumerate(J):
    if e[0] == "rb" and "Listening on" in e[1]:
        J[i] = (e[0], "2026/12/16 03:00:00 [INFO] (the size cap dropped this line)", e[2], e[3])
n0 = len(CALLS)
g = tick()
check("9 …the next read goes on after the last line counted: each line once, no run read whole again (B's start line is "
      "gone by now)", g.get(B) == {"10.9.0.3": 1, "10.9.0.4": 1} and not whole_reads(n0), (g, CALLS[n0:]))
# a whole read that fails is not tried again every pass
D = "vk-turn-proxy-samosvalishe-56012"
RUNS[D] = ("active", "rd")
jadd("rd", "[INFO] Listening on :56012")
jadd("rd", "[INFO] Session up: client=swg-10-6-0-2 from=87.240.1.1:1")
TPS.append({"service": D})
FAILJ[0] = "whole"
g = tick()
check("9 a whole read that fails: that proxy not reported, the others are", D not in g and B in g, g)
FAILJ[0] = None
n0 = len(CALLS)
g = tick()
check("9 …and not read again on the next pass (HD_RETRY_AFTER)", D not in g and not whole_reads(n0), CALLS[n0:])
N._HD_ST["retry"] = {i: 0.0 for i in N._HD_ST["retry"]}
g = tick()
check("9 …but once its time is up", g.get(D) == {"10.6.0.2": 1}, g)
# logging Off: the swg-node journal keeps nothing more, while the proxies run on
n0 = len(CALLS)
g = N.turn_streams(rows())
check("9 the snapshot never reads the journal itself: the thread's last answer", len(CALLS) == n0 and g.get(D) == {"10.6.0.2": 1}, (CALLS[n0:], g))
real_level = N.log_level
N.log_level = lambda: N.LOG_OFF
check("9 logging Off: nothing", N.turn_streams(rows()) == {})
N.log_level = real_level
check("9 …and back on before the thread's next read: the answer read before Off is never shown", N.turn_streams(rows()) == {})
N.log_level = lambda: N.LOG_OFF
g = tick()
check("9 …Off: what was read is dropped", g == {} and N._HD_ST["u"] == {} and N._HD_ST["cur"] is None, (g, N._HD_ST["u"]))
N.log_level = real_level
N.TURN_DOCKER = True
check("9 Docker: nothing (its proxies log to Docker)", tick() == {})
N.TURN_DOCKER = False
r9 = rows()
before = [dict(t) for t in r9]
tick(r9)
check("9 the proxy records are not changed", r9 == before)

print("10 the journal reader")
FAKE = os.path.join(TMP, "journalctl")
def fake_cli(lines, rc=0):
    with open(FAKE + ".out", "w") as f:
        f.write("\n".join(lines) + "\n")
    with open(FAKE, "w") as f:
        f.write("#!/bin/sh\ncat %s\nexit %d\n" % (FAKE + ".out", rc))
    os.chmod(FAKE, 0o755)
J2 = load(NODED, "n2")
J2.journal_cmd = lambda: FAKE
fake_cli([json.dumps({"MESSAGE": "[INFO] Listening on :1", "_SYSTEMD_INVOCATION_ID": "i1", "__REALTIME_TIMESTAMP": "1700000005000000",
                      "__MONOTONIC_TIMESTAMP": "500", "__CURSOR": "c1"}),
          "not json",
          json.dumps({"MESSAGE": list(b"[INFO] Session up: client=swg-\xff from=1"), "_SYSTEMD_INVOCATION_ID": "i1",
                      "__REALTIME_TIMESTAMP": "1700000001000000", "__MONOTONIC_TIMESTAMP": "501", "__CURSOR": "c2"})])
got = list(J2._hd_journal(["_SYSTEMD_INVOCATION_ID=i1"]))
check("entries streamed: (invocation, message, MONOTONIC time, cursor) — the wall clock stepped back between the two; "
      "a non-JSON line skipped", len(got) == 2 and got[0] == ("i1", "[INFO] Listening on :1", 500, "c1") and got[1][2] == 501, got)
check("a message journald printed as bytes is read as text", len(got) == 2 and got[1][1].startswith("[INFO] Session up: client=swg-"), got)
fake_cli([json.dumps({"MESSAGE": "x", "__CURSOR": "c1"})], rc=1)
try:
    list(J2._hd_journal([]))
    check("a non-zero exit is a failure", False)
except OSError:
    check("a non-zero exit is a failure", True)

INV = os.path.join(TMP, "units")
os.makedirs(INV)
os.symlink("1e33ba95ea36443981bd752647ff16df", os.path.join(INV, "invocation:vk-turn-proxy-samosvalishe-1.service"))
os.symlink("../etc/passwd", os.path.join(INV, "invocation:vk-turn-proxy-samosvalishe-2.service"))
J2.HD_INV_DIR = INV
check("a unit's run: systemd's invocation link; none, or not an id: \"\"",
      J2._hd_inv("vk-turn-proxy-samosvalishe-1") == "1e33ba95ea36443981bd752647ff16df"
      and J2._hd_inv("vk-turn-proxy-samosvalishe-2") == "" and J2._hd_inv("vk-turn-proxy-samosvalishe-3") == "")

print()
if MODE:
    print("PERTURB OK (%s) — %d checks went red" % (MODE, len(FAILS)) if FAILS else "PERTURB FAILED — %s: every check still passed" % MODE)
    sys.exit(0 if FAILS else 1)
print("FAIL: %d" % len(FAILS) if FAILS else "all pass")
sys.exit(1 if FAILS else 0)
