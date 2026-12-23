#!/usr/bin/env python3
"""Self-test: blocking a node could not load is reported, and only then (card protection-status-1814).

nft refused the whole swg_mech table on Ubuntu 24.04 with a newer kernel (card mech-old-nft): SMTP, QUIC and port scans went
through while the panel showed them as blocked, and only the node's log knew. The node now reports the families it could not
load (snap["block_err"]), the panel says it in the node's issues and hands the record to the Overview.

  [1] a first refusal is remembered, not reported; one that a retry at least BLOCK_ERR_AFTER_S later repeats is
  [2] …it stands over passes that skip the routing, and goes with the load, with the table found in force, or with nothing wanted
  [3] two refusals one sync apart (a start) are not yet a report
  [4] the earlier table still loaded and still cutting → `kept`; a flushed one is not
  [5] DoH: the strict tier reports; Force DNS's observe tier, which blocks nothing, never does
  [6] torrents: the refused swg_p2p table reports, and smartroute.p2p says "error" as before
  [7] block lists in swg_smart: refused with a block list among the rules → reported; with routing rules alone → not
  [8] a full disk (the script cannot be written) is a refusal like any other
  [9] build_snapshot carries the field only while something is reported
  [10] the panel: one line per family in the node's issues, none for torrents (their own line), `kept` in its own words, RU for all
  [11] the panel: a malformed report is no report and never raises

Hermetic: swg-noded and swg-panel-server imported, `run` stubbed. Run: python3 tests/block_err_selftest.py
  --plant <x>  plant one defect and expect RED on its own check (exit 0 when caught):
     flash        the first refusal is reported at once                                       [1]
     count        two refusals are enough, whatever their age                                 [3]
     sticky       a load does not clear the report                                            [2]
     notwanted    switching the blocking off does not clear the report                        [2]
     keptalways   every refusal reads as `kept`                                               [4]
     observe      the observe tier's refusal is reported                                      [5]
     p2psilent    the torrent table's refusal is not reported                                 [6]
     listsall     routing rules alone report block lists                                      [7]
     always       the snapshot carries the field when it is empty                             [9]
     twice        the panel adds a second torrent line                                        [10]
     trust        the panel takes the report as it comes                                      [11]
"""
import importlib.machinery, importlib.util, inspect, os, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else None
NODE_PLANTS = {
    "flash": ('out=e["out"] or now - e["t"] >= BLOCK_ERR_AFTER_S)', "out=True)", "[1]"),
    "count": ('_BLOCK_ERR.setdefault(fam, {"t": now, "out": False})',
              '_BLOCK_ERR.setdefault(fam, {"t": now, "out": False}); e["t"] = e["t"] if e["t"] == now else -1e9', "[3]"),
    "sticky": ('''        if r.returncode == 0:
            _block_loaded("ports")
''', '''        if r.returncode == 0:
''', "[2]"),
    "notwanted": ('''never touches others)
            _block_loaded("ports")
''', '''never touches others)
''', "[2]"),
    "keptalways": ("kept=bool(kept)", "kept=True", "[4]"),
    "observe": ('''    if not strict: ''', '''    if False: ''', "[5]"),
    "p2psilent": ('''            refused(_nft_why(r))
            res["errors"].append("p2p nft load failed''', '''            res["errors"].append("p2p nft load failed''', "[6]"),
    "listsall": ("    if bk and not _landed:", "    if not _landed:", "[7]"),
    "always": ('''    if _be:
        snap["block_err"] = _be''', '''    snap["block_err"] = _be''', "[9]"),
}
PANEL_PLANTS = {
    "twice": ('''        if _fam == "torrents":
            continue
''', "", "[10]"),
    "trust": ("[i for i in known if i in ids] if isinstance(ids, list) else []", "ids or []", "[11]"),
}
if PLANT and PLANT not in NODE_PLANTS and PLANT not in PANEL_PLANTS:
    sys.exit("unknown plant " + PLANT)

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail != "" and not cond else ""))
    if not cond:
        FAILS.append(name)

def load(name, path, plants):
    src = open(path, encoding="utf-8").read()
    if PLANT in plants:
        old, new, _ = plants[PLANT]
        if src.count(old) != 1:
            print("PLANT ANCHOR MISSING (%d) — this run would measure nothing" % src.count(old)); sys.exit(1)
        src = src.replace(old, new)
    p = os.path.join(tempfile.mkdtemp(), os.path.basename(path))
    open(p, "w", encoding="utf-8").write(src)
    ld = importlib.machinery.SourceFileLoader(name, p)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    try:
        ld.exec_module(m)
    except SystemExit:
        pass
    return m, src

os.environ["SWG_NODED_STATE"] = tempfile.mkdtemp(prefix="blockerr-")
N, NSRC = load("noded_be", os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded"), NODE_PLANTS)
N.GEO_DIR = tempfile.mkdtemp(prefix="blockerr-geo-")

CLOCK = {"t": 1000.0}
N.time = types.SimpleNamespace(**{k: getattr(N.time, k) for k in dir(N.time) if not k.startswith("__")})
N.time.monotonic = lambda: CLOCK["t"]

ERR = "/x/.mech.nft:12:3-40: Error: Could not process rule: Invalid argument\n  meta l4proto . th dport @x drop\n"
WHY = "Error: Could not process rule: Invalid argument"

class Nft:
    """nft that holds each table's text and refuses every load while `refuse` is on."""
    def __init__(self):
        self.tables, self.refuse = {}, False
    def run(self, args, input_text=None, timeout=20, **kw):
        R = lambda rc=0, out="", err="": types.SimpleNamespace(returncode=rc, stdout=out, stderr=err)
        if args[0] != "nft":
            return R()
        if "list" in args:
            t = args[-1]
            return R(0, self.tables[t]) if t in self.tables else R(1, "", "Error: No such file or directory")
        if args[1:3] == ["delete", "table"]:
            self.tables.pop(args[-1], None); return R()
        if "-f" in args:
            text = input_text if input_text is not None else open(args[-1]).read()
            if "probe" in text:
                return R()
            if self.refuse:
                return R(1, "", ERR)
            if "-c" not in args:
                for t in ("swg_mech", "swg_doh", "swg_p2p"):
                    if "table inet %s {" % t in text:
                        self.tables[t] = "table inet %s {" % t + text.split("table inet %s {" % t, 1)[1]
        return R()
nft = Nft()
N.run = nft.run
wire = N._block_err_wire
res = lambda: {"changed": 0, "errors": []}
def fresh():
    N._BLOCK_ERR.clear(); nft.tables.clear(); nft.refuse = False
    for f in os.listdir(N.GEO_DIR):
        os.unlink(os.path.join(N.GEO_DIR, f))

MECH = {"10.8.0.0/24": ["smtp", "quic", "torrents"], "10.9.0.0/24": ["portscan", "doh"]}
print("[1] a refusal is reported once a retry has repeated it")
nft.refuse = True
r = res(); N._ensure_mech_block(MECH, r)
check("[1] the first refusal is not reported yet", wire() == {}, wire())
check("[1] …but logged, with nft's own word", any(WHY in e for e in r["errors"]), r)
CLOCK["t"] += 60
N._ensure_mech_block(MECH, res())
check("[1] the retry a minute later is: the family, its mechanisms, nft's first line without its position",
      wire() == {"ports": {"ids": ["portscan", "quic", "smtp"], "why": WHY}}, wire())

print("[2] it stands until it is cured")
CLOCK["t"] += 300                                              # passes that skip the routing call nothing here
check("[2] five minutes of skipped passes change nothing", "ports" in wire(), wire())
nft.refuse = False
N._ensure_mech_block(MECH, res())
check("[2] the load clears it", wire() == {} and not N._BLOCK_ERR, N._BLOCK_ERR)
def report():
    nft.tables.clear(); nft.refuse = True
    N._ensure_mech_block(MECH, res()); CLOCK["t"] += 60; N._ensure_mech_block(MECH, res()); nft.refuse = False
report()
check("[2] (fixture) reported again", "ports" in wire(), wire())
N._ensure_mech_block({}, res())
check("[2] nothing wanted any more clears it", wire() == {} and not N._BLOCK_ERR, N._BLOCK_ERR)
fresh(); N._ensure_mech_block(MECH, res())
N._BLOCK_ERR["ports"] = {"t": 0, "out": True, "ids": ["smtp"], "why": "x", "kept": False}
N._ensure_mech_block(MECH, res())
check("[2] the table found in force clears it", wire() == {}, wire())

print("[3] a start")
fresh(); nft.refuse = True
N._ensure_mech_block(MECH, res()); CLOCK["t"] += 5; N._ensure_mech_block(MECH, res())
check("[3] refused twice in 5 s: not reported", wire() == {}, wire())
CLOCK["t"] += 60; N._ensure_mech_block(MECH, res())
check("[3] …refused at the next pass too: reported", "ports" in wire(), wire())

print("[4] the earlier rules stay")
fresh(); N._ensure_mech_block(MECH, res())
more = dict(MECH, **{"10.10.0.0/24": ["smtp"]})
nft.refuse = True
N._ensure_mech_block(more, res()); CLOCK["t"] += 60; N._ensure_mech_block(more, res())
check("[4] a refused change over a loaded table is `kept`", wire().get("ports", {}).get("kept") == 1, wire())
nft.tables["swg_mech"] = "\n".join(l for l in nft.tables["swg_mech"].splitlines() if " drop" not in l)
CLOCK["t"] += 60; N._ensure_mech_block(more, res())
check("[4] the same table flushed in place cuts nothing: not `kept`", "ports" in wire() and "kept" not in wire()["ports"], wire())

print("[5] DoH")
fresh(); nft.refuse = True
for _ in range(2):
    N._ensure_doh_block(["10.8.0.0/24"], [], res()); CLOCK["t"] += 60
check("[5] the observe tier refused: nothing is reported", wire() == {}, wire())
for _ in range(2):
    N._ensure_doh_block(["10.8.0.0/24"], ["10.9.0.0/24"], res()); CLOCK["t"] += 60
check("[5] the strict tier refused: reported", wire() == {"doh": {"ids": ["doh"], "why": WHY}}, wire())
N._ensure_doh_block(["10.8.0.0/24"], [], res())
check("[5] the block switched off, the observe table still refused: cleared", wire() == {}, wire())

print("[6] torrents")
fresh(); nft.refuse = True
r = res()
for _ in range(2):
    N._ensure_p2p({"action": "block"}, {}, {}, r); CLOCK["t"] += 60
check("[6] reported", wire() == {"torrents": {"ids": ["torrents"], "why": WHY}}, (wire(), r))
check("[6] …and smartroute.p2p says error, as before", N._P2P["state"] == "error" and N._P2P["detail"] == WHY, N._P2P)
nft.refuse = False
r = res(); N._ensure_p2p({"action": "block"}, {}, {}, r)
check("[6] the load clears both", wire() == {} and N._P2P["state"] in ("ok", "degraded"), (wire(), N._P2P, r))

print("[7] block lists")
blk = [{"subnet": "10.8.0.0/24", "category": "blku:ip:abc", "action": "block"}]
rt = [{"subnet": "10.8.0.0/24", "category": "google", "action": "direct"}]
def smart(entries):
    N._smart_table_reset() if hasattr(N, "_smart_table_reset") else None
    r = res()
    try:
        N._ensure_smart_nft(entries, [e["category"] for e in entries], r, queue=False)
    except Exception as e:
        r["errors"].append("RAISED " + repr(e))
    return r
fresh(); nft.refuse = True
r = smart(rt); CLOCK["t"] += 60; r = smart(rt)
check("[7] (fixture) the routing batch was refused", any("smart nft" in e for e in r["errors"]), r)
check("[7] routing rules alone: not blocking, not reported", wire() == {}, wire())
r = smart(blk); CLOCK["t"] += 60; r = smart(blk)
check("[7] a block list among them: reported", wire() == {"lists": {"ids": ["lists"], "why": WHY}}, (wire(), r))
nft.refuse = False
r = smart(blk)
check("[7] the batch landing clears it", wire() == {}, (wire(), r))

print("[8] a full disk")
fresh()
geo, N.GEO_DIR = N.GEO_DIR, "/proc/nowhere"
for _ in range(2):
    N._ensure_mech_block(MECH, res()); CLOCK["t"] += 60
N.GEO_DIR = geo
check("[8] the script could not be written: reported, with the reason", wire().get("ports", {}).get("why", "") != "", wire())

print("[9] the snapshot")
i = NSRC.index("    _be = _block_err_wire()")
block = NSRC[i:NSRC.index('    if _LIMITS["err"]:', i)]
check("[9] (fixture) the block is build_snapshot's", "snap[" in block and block in inspect.getsource(N.build_snapshot), block)
def snapkeys():
    ns = {"_block_err_wire": N._block_err_wire, "snap": {}}
    exec("if 1:\n" + block, ns); return ns["snap"]
fresh()
check("[9] a healthy node's snapshot has no such key", snapkeys() == {}, snapkeys())
report()
check("[9] …a refused family is there", list(snapkeys()) == ["block_err"], snapkeys())

print("[10] the panel's sentences")
os.environ.setdefault("SWG_PANEL_FLEET", os.path.join(tempfile.mkdtemp(), "fleet.json"))
P, _ = load("panel_be", os.path.join(ROOT, "swg-panel-server"), PANEL_PLANTS)
c = {"id": "n1", "name": "n1", "ifaces": {}, "p2p": {"action": "block"}}
base = {"smartroute": {"p2p": {"state": "error", "mode": "block", "detail": "x"}, "allow": 1, "portok_none": 1, "p2pi": 1}}
def lines(be):
    return P._node_issues(c, dict(base, block_err=be) if be is not None else base)
none = lines(None)
got = lines({"ports": {"ids": ["quic", "smtp", "portscan"], "why": WHY}, "doh": {"ids": ["doh"], "why": WHY, "kept": 1},
             "torrents": {"ids": ["torrents"], "why": WHY}, "lists": {"ids": ["lists"], "why": WHY}})
new = [i for i in got if i not in none]
check("[10] three lines more: ports, DoH, lists — the torrents keep the one they have", len(new) == 3, [i["error"] for i in new])
eng = [i["error"] for i in new]
check("[10] the ports line names what does not work", any(e.startswith("Spam / SMTP, QUIC, Port scans: this blocking is not working") and WHY in e for e in eng), eng)
check("[10] …the kept one says the earlier rules stay", any(e.startswith("DoH: the last change did not load") for e in eng), eng)
ru = open(os.path.join(ROOT, "js", "lang", "ru.js"), encoding="utf-8").read()
def allkeys(i):
    yield i["error_key"]
    for v in i["error_vars"].values():
        if isinstance(v, dict):
            yield from allkeys(v)
missing = sorted({k for i in new for k in allkeys(i) if '"%s":' % k not in ru})
check("[10] every sentence and name has its Russian", not missing, missing)

print("[11] a malformed report")
bad = ["x", [], 5, {"ports": "x"}, {"ports": {"ids": "smtp"}}, {"ports": {"ids": [{}, None, "rm"]}}, {"ports": None, "zz": {"ids": ["smtp"]}},
       {"ports": {"why": "x"}}]
def quiet(b):
    try:
        return P.block_err_of({"block_err": b})
    except Exception as e:
        return "RAISED " + repr(e)
out = [quiet(b) for b in bad]
check("[11] none of them reads as a report", all(o == {} for o in out), out)
check("[11] no snapshot at all is no report", P.block_err_of(None) == {} and P.block_err_of({}) == {})
check("[11] a long text is cut, an unknown mechanism dropped",
      P.block_err_of({"block_err": {"ports": {"ids": ["smtp", "rm"], "why": "w" * 999}}}) == {"ports": {"ids": ["smtp"], "why": "w" * 160}})

print()
if PLANT:
    tag = (NODE_PLANTS.get(PLANT) or PANEL_PLANTS.get(PLANT))[2]
    ok = any(f.startswith(tag) for f in FAILS)
    print(("PERTURB OK (%s) — %d check(s) went red" % (PLANT, len(FAILS))) if ok else "PERTURB FAILED — %s did not go red: %s" % (tag, FAILS))
    sys.exit(0 if ok else 1)
print("ALL PASS" if not FAILS else "%d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)
