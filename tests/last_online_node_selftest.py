#!/usr/bin/env python3
"""Self-test: swg-noded says WHEN a csqtt or WDTT device was last seen (1.8.14, card csqtt-last-online-1814; the browser's
half: tests/spa_last_online_selftest.mjs). The node knew when a password's bytes last moved (_RAW_SEEN) and what WireGuard
says of a WDTT device's handshake, and sent only the yes/no «online» made from them — so the panel could show «0s» or «—».
Now each password carries seen_age (whole seconds, this node's clock at both ends) and the times outlive a restart.

  1  csqtt: no age before a password's bytes ever moved; 0 while they move; growing once they stop — online for the 180 s
     grace, then offline and still growing; a counter that went back to 0 marks nothing
  1b a server switched to MRTT and back reads another store each time: counters that differ across two stores are not
     traffic, every password keeps its time (review F2)
  2  WDTT: the handshake's age (WireGuard's own time) — fresh, old, never; a RAW instance: the bytes' age, and the fresher of
     the two when a device has both — also while its handshake is still fresh (review F4)
  3  the file (STATE_DIR/raw-seen.json): none while there is nothing to keep; written at most once a minute, 0600, only when
     it differs; only the passwords the node's records hold (a removed device, a server that is gone)
  4  a restart: the times are back — an offline device keeps its age, one seen inside the grace is online at once; the first
     pass marks nothing though the counters moved while the daemon was down; the second does
  5  …a first pass that reads no password does not empty the file; a time later than now is not believed; a file that does
     not parse, or has another shape, is ignored and the snapshot goes on
  6  the snapshot builder saves after both snapshots (the source)
  7  the wire: a real panel takes the snapshot at its sync door and hands each password's seen_age to the browser
     (/api/state) as the node sent it — the panel needs no change, and one that learns to trim a password's entry is caught

Run: python3 tests/last_online_node_selftest.py   (0 = pass)
     --perturb-age-csqtt     csqtt sends no age                                        → RED 1
     --perturb-age-wdtt      WDTT sends no age                                         → RED 2
     --perturb-raw-min       a RAW instance reads the handshake alone                  → RED 2
     --perturb-counterback   a counter that went back counts as traffic                → RED 1
     --perturb-storeswitch   another store's counters are compared with the last one's → RED 1b
     --perturb-raw-everypass a RAW device's bytes are not noted under a fresh handshake → RED 2
     --perturb-everypass     the file is written on every pass                         → RED 3
     --perturb-empty         an empty file is made on a node with nothing to keep      → RED 3
     --perturb-mode          the file is born with the process's default mode          → RED 3
     --perturb-filter        a removed device's password stays in the file             → RED 3
     --perturb-nofile        nothing is kept across a restart                          → RED 4
     --perturb-firstpass     the first pass counts the whole counter as traffic        → RED 4
     --perturb-loadlate      the save does not read the file first                     → RED 5
     --perturb-future        a time later than now is believed                         → RED 5
     --perturb-wired         the snapshot builder never saves                          → RED 6
     --perturb-panel-trim    the panel keeps only the fields it knows of a password    → RED 7
"""
import json, os, stat, sys, tempfile, time, types, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NODED = os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded")
PANEL = os.path.join(ROOT, "swg-panel-server")
sys.path.insert(0, HERE)
from _panel_up import start_panel  # noqa: E402 — a throwaway panel on a free port
for _k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
    os.environ.pop(_k, None)                   # a desktop proxy in the environment answers for 127.0.0.1

PLANTS = {
    "--perturb-age-csqtt": ('                        **({"seen_age": _age} if _age is not None else {}),\n', ''),
    "--perturb-age-wdtt": ('            if _ages:\n                _pe["seen_age"] = min(_ages)\n', ''),
    "--perturb-raw-min": ('                                 _raw_seen_age("wdtt:" + iface, _pw, _nowt) if _rawon else None) if a is not None]',
                          '                                 None) if a is not None]'),
    "--perturb-counterback": ('        rs = int(max(0, up - prev[0]) / dt); ts = int(max(0, dn - prev[1]) / dt)',
                              '        rs = int(abs(up - prev[0]) / dt); ts = int(abs(dn - prev[1]) / dt)'),
    "--perturb-storeswitch": ('        if _CSQTT_LASTSTORE.get(iface) != _sd:\n            _CSQTT_LASTSTORE[iface] = _sd\n            _CSQTT_LASTBYTES.pop(iface, None)\n', ''),
    "--perturb-raw-everypass": ('            if _rawon:\n                _pe["online"] = _raw_online(', '            if _rawon and not _pe["online"]:\n                _pe["online"] = _raw_online('),
    "--perturb-everypass": ('    if now - _RAW_SEEN_IO["saved"] < RAW_SEEN_EVERY:\n        return\n', ''),
    "--perturb-empty": ('        if out or os.path.exists(RAW_SEEN_FILE):\n', '        if True:\n'),
    "--perturb-mode": ('            _replace_if_changed(RAW_SEEN_FILE, json.dumps(out), 0o600)', '            _replace_if_changed(RAW_SEEN_FILE, json.dumps(out))'),
    "--perturb-filter": ('            keep = {pw: t for pw, t in dict(seen).items() if pw in pws}', '            keep = dict(seen)'),
    "--perturb-nofile": ('        if out or os.path.exists(RAW_SEEN_FILE):\n', '        if False:\n'),
    "--perturb-firstpass": ('    prev = cache.get(pw); rs = ts = 0\n    if prev and len(prev) >= 3 and now - prev[2] > 0:',
                            '    prev = cache.get(pw) or (0, 0, now - 5); rs = ts = 0\n    if prev and len(prev) >= 3 and now - prev[2] > 0:'),
    "--perturb-loadlate": ('    a device that was removed, or of a server that is gone, does not stay in the file. Nothing to keep and no file: none is made."""\n    _raw_seen_load()\n',
                           '    a device that was removed, or of a server that is gone, does not stay in the file. Nothing to keep and no file: none is made."""\n'),
    "--perturb-future": ('if type(t) in (int, float) and 0 < t <= now}', 'if type(t) in (int, float) and 0 < t}'),
    "--perturb-wired": ('    _raw_seen_save(int(time.time()))                  # when each csqtt / RAW password was last seen, kept for the next start\n', ''),
}
# …and one in the PANEL (a copy of it is run): its sanitiser trims a password's entry to the fields it knew before this card
PANEL_PLANTS = {
    "--perturb-panel-trim": ('            if e.get("listen") and not isinstance(e["listen"], str):\n',
                             '            for _pe in (e.get("passwords") or {}).values():\n                _pe.pop("seen_age", None)\n'
                             '            if e.get("listen") and not isinstance(e["listen"], str):\n'),
}
MODE = next((a for a in sys.argv[1:] if a in PLANTS or a in PANEL_PLANTS), None)

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)

TMP = tempfile.mkdtemp(prefix="last-online-")
STATE = os.path.join(TMP, "state")
os.environ["SWG_NODED_STATE"] = STATE          # before the load: RAW_SEEN_FILE is made from it
os.umask(0o022)                                # a daemon's usual: the file must be private by its own doing
SRC = open(NODED, encoding="utf-8").read()
if MODE in PLANTS:
    cut, new = PLANTS[MODE]
    # ⚠️ ASSERT THE ANCHOR. A perturbation that matches nothing leaves a clean pass behind.
    assert SRC.count(cut) == 1, "perturbation anchor for %s missing or not unique — would FALSE-PASS" % MODE
    SRC = SRC.replace(cut, new, 1)

CLOCK = [1798000000]
class _Time:                                   # the node's clock, moved by hand; everything else is the real module's
    def __getattr__(self, k): return getattr(time, k)
    def time(self): return CLOCK[0]

# the world a pass reads — the stores, the records, WireGuard's dump — kept OUTSIDE the daemon, as on a real node
CSTORE = {}        # iface (MRTT's own store: iface/mrtt) -> {"passwords": {pw: {up_bytes, down_bytes}}}, or None: unreadable this pass
LINES = {}         # iface -> the line it runs (2.5 when not named)
CREC = {}          # iface -> the record's passwords (a set)
WSTORE = {}        # iface -> passwords.json body
WREC = {}          # iface -> {"raw": bool, "passwords": set}
WGHS = {}          # iface -> {pubkey: last handshake, Unix s}
FILE = os.path.join(STATE, "raw-seen.json")

class _Dump:
    def __init__(self, iface):
        hs = WGHS.get(iface) or {}
        self.returncode = 0
        self.stdout = "priv\tpub\t51820\toff\n" + "".join("%s\t(none)\t(none)\t10.0.0.2/32\t%d\t0\t0\toff\n" % (k, t) for k, t in hs.items())

def boot():
    """A daemon start: the program loaded afresh — nothing in memory — over the same state directory."""
    m = types.ModuleType("n")
    m.__dict__.update({"__name__": "n", "__file__": NODED})
    exec(compile(SRC.split("\nif __name__ ==")[0], os.path.basename(NODED), "exec"), m.__dict__)
    m.time = _Time()
    m.NODE_KIND = "baremetal"
    m._unit_active = lambda svc: "active"
    m._env_listen = lambda p: ""
    m._wdtt_iface_traffic = lambda i: (0, 0, 0, 0)
    m._turn_own_dns = lambda d: m.OWN_DNS_UNKNOWN
    # csqtt
    m._csqtt_load = lambda: {i: {"iface": i, "listen": "0.0.0.0:1", "passwords": {p: {} for p in pws}} for i, pws in CREC.items()}
    m._csqtt_dir = lambda i: os.path.join(TMP, "csqtt", i)
    m._csqtt_running_line = lambda i: LINES.get(i, "2.5")
    m._csqtt_cut_line = lambda i: ""
    m._csqtt_installed_ver = lambda line: ""
    m._csqtt_applied_dns = lambda i, inst: ""
    def _store(sd, line):                      # by the store's own directory, as the daemon asks: <iface> or <iface>/mrtt
        s = CSTORE.get(os.path.relpath(sd, os.path.join(TMP, "csqtt")))
        return {"passwords": {p: dict(e) for p, e in s["passwords"].items()}, "devices": {}} if s else {}
    m._csqtt_read_store = _store
    # WDTT
    m._wdtt_load = lambda: {i: {"iface": i, "fork": "amurcanov", "raw": r["raw"], "passwords": {p: {} for p in r["passwords"]}} for i, r in WREC.items()}
    m._wdtt_dir = lambda i: os.path.join(TMP, "wdtt", i)
    m._wdtt_raw = lambda inst: ("0.0.0.0:2", inst["iface"] + "raw", "10.9.0.1/24") if inst.get("raw") else None
    m._dump_of = lambda argv, iface: _Dump(iface)
    m._wdtt_server_pub = lambda i: ""
    m._wdtt_installed_ver = lambda f: ""
    m._wdtt_applied_dns = lambda i, inst: ""
    return m

def one_pass(m, dt=5):
    """One sync pass, dt seconds after the last: both snapshots, then the save — the builder's own order (checked in 6)."""
    CLOCK[0] += dt
    for i, body in WSTORE.items():
        p = os.path.join(TMP, "wdtt", i, "passwords.json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            json.dump(body, f)
    w = {r["iface"]: r["passwords"] for r in m.wdtt_snapshot()}
    c = {r["iface"]: r["passwords"] for r in m.csqtt_snapshot()}
    getattr(m, "_raw_seen_save", lambda now: None)(int(m.time.time()))   # a tree before this card has none: its checks go red one by one
    return c, w

def kept():
    try:
        with open(FILE) as f:
            return json.load(f)
    except OSError:
        return None

def move(iface, pw, n=1000):
    e = CSTORE[iface]["passwords"][pw]
    e["up_bytes"] += n; e["down_bytes"] += 2 * n

N = boot()

print("3a no file while there is nothing to keep")
for _ in range(15):
    one_pass(N)
check("a node with no csqtt and no RAW server: no file after 75 s", kept() is None and not os.path.exists(FILE), os.listdir(STATE) if os.path.isdir(STATE) else "")

print("1  csqtt")
CSTORE["c1"] = {"passwords": {p: {"up_bytes": 5000, "down_bytes": 9000} for p in ("pA", "pB", "pC")}}
CREC["c1"] = {"pA", "pB", "pC"}
c, _ = one_pass(N)
check("the first sight of a password marks nothing: no age, not online",
      all("seen_age" not in e and e["online"] is False for e in c["c1"].values()), c["c1"])
move("c1", "pA")
c, _ = one_pass(N)
check("bytes moved: online, seen_age 0", c["c1"]["pA"]["online"] is True and c["c1"]["pA"].get("seen_age") == 0, c["c1"]["pA"])
check("…and only for the one that moved", "seen_age" not in c["c1"]["pB"] and "seen_age" not in c["c1"]["pC"], c["c1"])
T_A = CLOCK[0]
c, _ = one_pass(N, 60)
check("60 s after its last byte: still online (the grace), seen_age 60", c["c1"]["pA"]["online"] is True and c["c1"]["pA"].get("seen_age") == 60, c["c1"]["pA"])
c, _ = one_pass(N, 240)
check("5 min after: offline, and the age keeps growing (300)", c["c1"]["pA"]["online"] is False and c["c1"]["pA"].get("seen_age") == 300, c["c1"]["pA"])
CSTORE["c1"]["passwords"]["pB"] = {"up_bytes": 0, "down_bytes": 0}
c, _ = one_pass(N)
check("a counter that went back to 0 marks nothing", "seen_age" not in c["c1"]["pB"] and c["c1"]["pB"]["online"] is False, c["c1"]["pB"])
c, _ = one_pass(N)
check("…nor the pass after it", "seen_age" not in c["c1"]["pB"], c["c1"]["pB"])
move("c1", "pB", 10)
c, _ = one_pass(N)
check("…and real bytes after it do", c["c1"]["pB"].get("seen_age") == 0 and c["c1"]["pB"]["online"] is True, c["c1"]["pB"])
T_B = CLOCK[0]

print("1b a server switched to MRTT and back")
LINES["c1"] = "mrtt"                                    # MRTT keeps a store of its own, its counters from 0
CSTORE[os.path.join("c1", "mrtt")] = {"passwords": {p: {"up_bytes": 0, "down_bytes": 0} for p in ("pA", "pB", "pC")}}
one_pass(N)
c, _ = one_pass(N)
check("on MRTT's store, counters at 0: nothing is marked", c["c1"]["pA"].get("seen_age") == CLOCK[0] - T_A and c["c1"]["pA"]["online"] is False
      and c["c1"]["pA"]["up_bytes"] == 0, c["c1"]["pA"])
LINES["c1"] = "2.5"                                     # back on csqtt's own store: its counters are far above MRTT's
c, _ = one_pass(N)
check("back on csqtt's store: its larger counters are not traffic — an offline device keeps its time", c["c1"]["pA"]["up_bytes"] == 6000
      and c["c1"]["pA"].get("seen_age") == CLOCK[0] - T_A and c["c1"]["pA"]["online"] is False, [c["c1"]["pA"], CLOCK[0] - T_A])
check("…and a password that was never seen stays so", "seen_age" not in c["c1"]["pC"] and c["c1"]["pC"]["online"] is False, c["c1"]["pC"])
c, _ = one_pass(N)
check("…on the pass after it too", c["c1"]["pA"].get("seen_age") == CLOCK[0] - T_A and c["c1"]["pB"].get("seen_age") == CLOCK[0] - T_B, [c["c1"]["pA"], c["c1"]["pB"]])

print("2  WDTT")
WSTORE["wd1"] = {"passwords": {"wFresh": {"device_id": "d1", "up_bytes": 1, "down_bytes": 1}, "wOld": {"device_id": "d2", "up_bytes": 1, "down_bytes": 1},
                               "wNever": {"device_id": "d3", "up_bytes": 0, "down_bytes": 0}, "wUnbound": {"device_id": "", "up_bytes": 0, "down_bytes": 0}},
                 "devices": {"d1": {"ip": "10.66.66.2", "pub_key": "K1"}, "d2": {"ip": "10.66.66.3", "pub_key": "K2"}, "d3": {"ip": "10.66.66.4", "pub_key": "K3"}}}
WREC["wd1"] = {"raw": False, "passwords": {"wFresh", "wOld", "wNever", "wUnbound"}}
WGHS["wd1"] = {"K1": CLOCK[0] + 5 - 40, "K2": CLOCK[0] + 5 - 4000, "K3": 0}
_, w = one_pass(N)
check("a handshake 40 s ago: online, seen_age 40", w["wd1"]["wFresh"]["online"] is True and w["wd1"]["wFresh"].get("seen_age") == 40, w["wd1"]["wFresh"])
check("a handshake 4000 s ago: offline, seen_age 4000", w["wd1"]["wOld"]["online"] is False and w["wd1"]["wOld"].get("seen_age") == 4000, w["wd1"]["wOld"])
check("never a handshake, or no device bound: no age", "seen_age" not in w["wd1"]["wNever"] and "seen_age" not in w["wd1"]["wUnbound"], w["wd1"])
WSTORE["wr1"] = {"passwords": {"rRaw": {"device_id": "r1", "up_bytes": 100, "down_bytes": 100}, "rBoth": {"device_id": "r2", "up_bytes": 100, "down_bytes": 100},
                               "rIdle": {"device_id": "r3", "up_bytes": 0, "down_bytes": 0}, "rHs": {"device_id": "r4", "up_bytes": 100, "down_bytes": 100}},
                 "devices": {"r1": {"ip": "10.66.70.2", "pub_key": "R1", "raw_ip": "10.9.0.2"}, "r2": {"ip": "10.66.70.3", "pub_key": "R2", "raw_ip": "10.9.0.3"},
                             "r3": {"ip": "10.66.70.4", "pub_key": "R3"}, "r4": {"ip": "10.66.70.5", "pub_key": "R4", "raw_ip": "10.9.0.5"}}}
WREC["wr1"] = {"raw": True, "passwords": {"rRaw", "rBoth", "rIdle", "rHs"}}
WGHS["wr1"] = {"R1": 0, "R2": CLOCK[0] - 4000, "R3": 0, "R4": CLOCK[0] - 20}   # R4: a handshake 30 s before the pass its bytes move on
one_pass(N)                                             # the first sight: no delta yet
for p in ("rRaw", "rBoth", "rHs"):
    WSTORE["wr1"]["passwords"][p]["up_bytes"] += 500
_, w = one_pass(N)
check("RAW, no handshake, bytes moved: online, seen_age 0", w["wr1"]["rRaw"]["online"] is True and w["wr1"]["rRaw"].get("seen_age") == 0, w["wr1"]["rRaw"])
check("RAW under a handshake 30 s old, bytes moved: seen_age 0, not 30", w["wr1"]["rHs"]["online"] is True and w["wr1"]["rHs"].get("seen_age") == 0, w["wr1"]["rHs"])
_, w = one_pass(N, 100)
check("RAW, 100 s after its last byte: seen_age 100", w["wr1"]["rRaw"].get("seen_age") == 100, w["wr1"]["rRaw"])
check("…and under the handshake, now 130 s old: the bytes' 100, still online", w["wr1"]["rHs"].get("seen_age") == 100 and w["wr1"]["rHs"]["online"] is True, w["wr1"]["rHs"])
check("RAW with an older handshake too: the fresher of the two (100, not 4110)", w["wr1"]["rBoth"].get("seen_age") == 100, w["wr1"]["rBoth"])
check("RAW, never seen: no age", "seen_age" not in w["wr1"]["rIdle"], w["wr1"]["rIdle"])
T_R = CLOCK[0] - 100

print("3  the file")
k = kept()
check("the file holds the times bytes last moved, per server", isinstance(k, dict) and (k.get("csqtt:c1") or {}).get("pA") == T_A
      and (k.get("csqtt:c1") or {}).get("pB") == T_B and (k.get("wdtt:wr1") or {}).get("rRaw") == T_R, k)
check("…and WireGuard's handshake times are not in it (wd1 runs no RAW)", isinstance(k, dict) and "wdtt:wd1" not in k, k)
check("it is 0600", os.path.exists(FILE) and stat.S_IMODE(os.stat(FILE).st_mode) == 0o600, oct(stat.S_IMODE(os.stat(FILE).st_mode)) if os.path.exists(FILE) else "no file")
writes, last = 0, open(FILE).read() if os.path.exists(FILE) else ""
getattr(N, "_RAW_SEEN_IO", {})["saved"] = CLOCK[0]     # a save just happened
for _ in range(24):                                     # 2 min of passes, a device moving bytes on every one
    move("c1", "pC")
    one_pass(N)
    now = open(FILE).read() if os.path.exists(FILE) else ""
    writes, last = writes + (now != last), now
check("a device active for 2 min of 5-s passes: the file is written twice, not 24 times", writes == 2, writes)
def inode():
    return os.stat(FILE).st_ino if os.path.exists(FILE) else None
for _ in range(13):
    one_pass(N)                                         # the last move is saved
ino = inode()
for _ in range(15):
    one_pass(N)                                         # 75 s, nothing moves
check("nothing moved for 75 s: the file is not written again (the same inode)", ino is not None and inode() == ino, [ino, inode()])
move("c1", "pC"); one_pass(N); T_C = CLOCK[0]
for _ in range(13):
    one_pass(N)
check("…and it is, once something moved", (kept() or {}).get("csqtt:c1", {}).get("pC") == T_C and inode() != ino, [kept(), ino, inode()])
CREC["c1"].discard("pB"); CREC["c1"].add("pD")         # a device's password is made anew on the panel: pB goes, pD comes…
del CSTORE["c1"]["passwords"]["pB"]                     # …in ONE pass, so the server holds as many as before and the daemon's
CSTORE["c1"]["passwords"]["pD"] = {"up_bytes": 0, "down_bytes": 0}   # own count-based prune (_raw_online) does not drop pB from memory
CSTORE["c2"] = {"passwords": {"pZ": {"up_bytes": 1, "down_bytes": 1}}}
CREC["c2"] = {"pZ"}
one_pass(N); move("c2", "pZ"); one_pass(N)
for _ in range(13):
    one_pass(N)
check("a second server's password is kept under its own name", (kept() or {}).get("csqtt:c2", {}).get("pZ") is not None, kept())
check("a password that was replaced does not stay in the file (memory still holds it)", "pB" in getattr(N, "_RAW_SEEN", {}).get("csqtt:c1", {})
      and "pB" not in ((kept() or {}).get("csqtt:c1") or {"pB": 1}), [getattr(N, "_RAW_SEEN", {}).get("csqtt:c1"), kept()])
del CREC["c2"], CSTORE["c2"]                            # the server is deleted
for _ in range(13):
    one_pass(N)
check("a server that is gone leaves the file", kept() is not None and "csqtt:c2" not in kept(), kept())

print("4  a restart")
for _ in range(13):
    one_pass(N)                                         # the file is current
move("c1", "pC"); one_pass(N); T_C = CLOCK[0]
for _ in range(12):
    one_pass(N)                                         # 60 s later: saved, pC seen 60 s ago
move("c1", "pA", 77777)                                 # bytes that move while the daemon is down
N = boot()
c, w = one_pass(N, 20)
check("after a restart an offline device keeps its age", c["c1"]["pA"].get("seen_age") == CLOCK[0] - T_A and c["c1"]["pA"]["online"] is False,
      [c["c1"]["pA"], CLOCK[0] - T_A])
check("the first pass marks nothing, though the counters moved while the daemon was down", c["c1"]["pA"].get("seen_age", 0) > 600, c["c1"]["pA"])
check("a device seen 80 s before is online at once (inside the grace)", c["c1"]["pC"]["online"] is True and c["c1"]["pC"].get("seen_age") == 80 == CLOCK[0] - T_C, c["c1"]["pC"])
check("a RAW device's time is back too", w["wr1"]["rRaw"].get("seen_age") == CLOCK[0] - T_R, w["wr1"]["rRaw"])
check("WDTT's handshake age needs no file: WireGuard kept it", w["wd1"]["wOld"].get("seen_age") is not None and w["wd1"]["wOld"]["seen_age"] > 4000, w["wd1"]["wOld"])
move("c1", "pA")
c, _ = one_pass(N)
check("the second pass sees bytes move again: seen_age 0", c["c1"]["pA"].get("seen_age") == 0 and c["c1"]["pA"]["online"] is True, c["c1"]["pA"])
T_A = CLOCK[0]

print("5  what a start must survive")
for _ in range(13):
    one_pass(N)                                         # pA's new time is in the file
store, CSTORE["c1"] = CSTORE["c1"], None                # the store cannot be read on the first pass…
wrec, wsto = WREC.pop("wr1"), WSTORE.pop("wr1")         # …and the node has no RAW server, whose pass would read the file first
N = boot()
c, _ = one_pass(N)
check("a first pass that reads no password leaves the file as it was", (kept() or {}).get("csqtt:c1", {}).get("pA") == T_A, kept())
CSTORE["c1"] = store
WREC["wr1"], WSTORE["wr1"] = wrec, wsto
c, _ = one_pass(N)
check("…and the times are there once the store reads again", c["c1"]["pA"].get("seen_age") == CLOCK[0] - T_A, c["c1"]["pA"])
body = kept() or {}
body.setdefault("csqtt:c1", {})["pC"] = CLOCK[0] + 5000   # the clock was ahead when this was written, and was set back
os.makedirs(STATE, exist_ok=True)
with open(FILE, "w") as f:
    json.dump(body, f)
N = boot()
c, _ = one_pass(N)
check("a time later than now is not believed: no age, not online", "seen_age" not in c["c1"]["pC"] and c["c1"]["pC"]["online"] is False, c["c1"]["pC"])
check("…and the others in the file still are", c["c1"]["pA"].get("seen_age") == CLOCK[0] - T_A, c["c1"]["pA"])
for bad in ('{"csqtt:c1": {"pA": 17', '[1, 2]', '{"csqtt:c1": [1], "wdtt:wr1": {"rRaw": "yesterday", "rBoth": true, "rIdle": -4}}', ''):
    with open(FILE, "w") as f:
        f.write(bad)
    N = boot()
    try:
        c, w = one_pass(N)
        ok = all("seen_age" not in e for e in c["c1"].values()) and all("seen_age" not in w["wr1"][p] for p in ("rRaw", "rIdle"))
        check("a file that reads %r: ignored, the snapshot goes on" % bad[:24], ok, [c["c1"], w["wr1"]])
    except Exception as ex:
        check("a file that reads %r: ignored, the snapshot goes on" % bad[:24], False, repr(ex))

print("6  the builder")
i_w, i_c, i_s = (SRC.find(s) for s in ('    snap["wdtt"] = wdtt_snapshot()', '    snap["csqtt"] = csqtt_snapshot()', '    _raw_seen_save(int(time.time()))'))
check("the snapshot builder saves after both snapshots", 0 < i_w < i_c < i_s and SRC.count("_raw_seen_save(int(time.time()))") == 1, [i_w, i_c, i_s])

print("7  the wire")
panel = PANEL
if MODE in PANEL_PLANTS:
    cut, new = PANEL_PLANTS[MODE]
    psrc = open(PANEL, encoding="utf-8").read()
    assert psrc.count(cut) == 1, "perturbation anchor for %s missing or not unique — would FALSE-PASS" % MODE
    panel = os.path.join(TMP, "swg-panel-server")
    with open(panel, "w", encoding="utf-8") as f:
        f.write(psrc.replace(cut, new, 1))
N = boot()
one_pass(N)                                             # the first sight
move("c1", "pA"); move("c1", "pC")
WSTORE["wr1"]["passwords"]["rRaw"]["up_bytes"] += 9
WGHS["wd1"]["K2"] = CLOCK[0] - 4000
one_pass(N)                                             # pA, pC and the RAW device seen now
move("c1", "pA")
c, w = one_pass(N, 100)                                 # 100 s on: pA still moving, the others quiet
row = lambda i, pws: {"iface": i, "active": "active", "listen": "0.0.0.0:1", "passwords": pws, "devices": {}}
sent_c = [row("c1", c["c1"])]
sent_w = [row("wd1", w["wd1"]), row("wr1", w["wr1"])]
pst = os.path.join(TMP, "panel"); os.makedirs(os.path.join(pst, "stats"))
json.dump({"n1": {"id": "n1", "name": "n1"}}, open(os.path.join(pst, "nodes.json"), "w"))
open(os.path.join(pst, "users.json"), "w").write("{}\n")
json.dump({"nodes_path": os.path.join(pst, "nodes.json"), "roster_path": os.path.join(pst, "users.json"), "stats_dir": os.path.join(pst, "stats")},
          open(os.path.join(pst, "fleet.json"), "w"))
proc = None
def req(port, path, data=None, token=None):
    r = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=json.dumps(data).encode() if data is not None else None,
                               headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, {}
try:
    proc, port = start_panel(panel, {**os.environ, "SWG_PANEL_FLEET": os.path.join(pst, "fleet.json"), "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
                                     "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0"},
                             os.path.join(TMP, "panel.log"))
    tok = req(port, "/api/nodes/rotate", {"id": "n1"})[1]["data"]["token"]
    code, rep = req(port, "/api/node/sync", {"snapshot": {"hostname": "n1", "generated_at": int(time.time()), "noded_version": "t", "node_ips": ["192.0.2.1"],
                                                          "interfaces": {}, "csqtt": sent_c, "wdtt": sent_w}}, tok)
    check("the panel takes the snapshot: 200 with its desired state", code == 200 and "desired" in (rep.get("data") or rep), [code, list(rep)[:6]])
    code, st = req(port, "/api/state")
    got = ((st.get("data") or st).get("snapshots") or {}).get("n1") or {}
    gc = {r["iface"]: r.get("passwords") or {} for r in got.get("csqtt") or []}
    gw = {r["iface"]: r.get("passwords") or {} for r in got.get("wdtt") or []}
    want = {p: e.get("seen_age") for p, e in sent_c[0]["passwords"].items()}
    check("the node sent ages worth carrying (one fresh, one old, one none)", want == {"pA": 0, "pC": 100, "pD": None}, want)
    check("/api/state: each csqtt password's seen_age as the node sent it, none where it sent none",
          {p: e.get("seen_age") for p, e in gc.get("c1", {}).items()} == want and "seen_age" not in gc.get("c1", {}).get("pD", {"seen_age": 0}), [gc.get("c1"), want])
    sw = {r["iface"]: r["passwords"] for r in sent_w}
    check("/api/state: WDTT's too — a handshake's and a RAW device's",
          sw["wd1"]["wOld"].get("seen_age") == 4105 == gw.get("wd1", {}).get("wOld", {}).get("seen_age")
          and sw["wr1"]["rRaw"].get("seen_age") == 100 == gw.get("wr1", {}).get("rRaw", {}).get("seen_age"),
          [{p: e.get("seen_age") for p, e in sw["wd1"].items()}, {p: e.get("seen_age") for p, e in sw["wr1"].items()}, gw])
except Exception as ex:
    check("the wire: a real panel", False, repr(ex) + " — " + (open(os.path.join(TMP, "panel.log")).read()[-600:] if os.path.exists(os.path.join(TMP, "panel.log")) else ""))
finally:
    if proc is not None:
        proc.kill()
        proc.wait(10)

print("")
if MODE:
    print(("PERTURB OK (%s) — %d checks went red" % (MODE, len(FAILS))) if FAILS else "PERTURB FAILED — the fix was removed and every check still passed")
    sys.exit(0 if FAILS else 1)
print("FAIL: " + ", ".join(FAILS) if FAILS else "ALL PASS")
sys.exit(1 if FAILS else 0)
