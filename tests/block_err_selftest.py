#!/usr/bin/env python3
"""Self-test: blocking a node could not load is reported, and only then (card protection-status-1814).

nft refused the whole swg_mech table on Ubuntu 24.04 with a newer kernel (card mech-old-nft): SMTP, QUIC and port scans went
through while the panel showed them as blocked, and only the node's log knew. The node now reports the families it could not
load (snap["block_err"]), the panel says it in the node's issues and hands the record to the Overview.

  [1] a first refusal is remembered, not reported; one that a retry at least BLOCK_ERR_AFTER_S later repeats is
  [2] …it stands over passes that skip the routing, and goes with the load, with the table found in force, or with nothing wanted
  [3] two refusals one sync apart (a start) are not yet a report
  [4] `kept` only where the earlier load blocks all that is wanted; what it does not block is named, alone, as not working;
      a table flushed in place blocks nothing; the record outlives the process
  [5] DoH: the strict tier reports; Force DNS's observe tier, which blocks nothing, never does; a refused removal is `kept`
  [6] torrents: the refused swg_p2p table reports, and smartroute.p2p says "error" as before; a policy that blocks nothing
      (direct) is not a missing block
  [7] block lists in swg_smart: refused with a block list among the rules → reported; with routing rules alone → not; lists that
      cut by name are `kept` too, and so is a list whose removal was refused
  [8] a full disk (the script cannot be written) is a refusal like any other
  [9] build_snapshot carries the field only while something is reported
  [10] the panel: one line per family in the node's issues, `kept` in its own words, RU for all; torrents one line, never two:
      their own, or the `kept` one in its place
  [11] the panel: a malformed report is no report and never raises

Hermetic: swg-noded and swg-panel-server imported, `run` stubbed. Run: python3 tests/block_err_selftest.py
  --plant <x>  plant one defect and expect RED on its own check (exit 0 when caught):
     flash        the first refusal is reported at once                                       [1]
     count        two refusals are enough, whatever their age                                 [3]
     sticky       a load does not clear the report                                            [2]
     notwanted    switching the blocking off does not clear the report                        [2]
     keptalways   every refusal over a table that cuts reads as `kept`                        [4]
     allnamed     what the earlier load still blocks is named as not working too              [4]
     cutsalways   the record is believed though the table no longer cuts                      [4]
     forgets      the record is not read back by the next process                             [4]
     observe      the observe tier's refusal is reported                                      [5]
     dohgone      a refused removal of the DoH block is not reported                          [5]
     p2psilent    the torrent table's refusal is not reported                                 [6]
     direct       a refused Direct policy reads as torrents not blocked                       [6]
     listsall     routing rules alone report block lists                                      [7]
     byname       a table that cuts by name alone reads as cutting nothing                    [7]
     always       the snapshot carries the field when it is empty                             [9]
     twice        the panel adds a second torrent line                                        [10]
     torrkept     the panel says «not in force» of torrents the earlier rules still cut       [10]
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
            _block_loaded("ports", ports_w)
''', '''        if r.returncode == 0:
''', "[2]"),
    "notwanted": ('''never touches others)
            _block_loaded("ports")
''', '''never touches others)
''', "[2]"),
    "keptalways": ("    off = {k for k in want if ", "    off = set() if on else {k for k in want if ", "[4]"),
    "allnamed": ("for k in off or on}", "for k in (want if off else on)}", "[4]"),
    "cutsalways": ('set(_block_on().get(fam) or ()) if cuts else set()', 'set(_block_on().get(fam) or ())', "[4]"),
    "forgets": ('open(os.path.join(GEO_DIR, ".block-on.json"))', 'open("/nonexistent")', "[4]"),
    "observe": ('{s + " doh" for s in strict}', '{s + " doh" for s in [*strict, *observe]}', "[5]"),
    "dohgone": ("    if not off and not on:  ", "    if not want:  ", "[5]"),
    "direct": ('{"* torrents"} if mode == "block" else', '{"* torrents"} if mode in ("block", "direct") else', "[6]"),
    "byname": ("c_bk\"?[^\\n]* drop|%#010x[^\\n]* reject' % SNI_BLOCK_MARK", "c_bk\"?[^\\n]* drop'", "[7]"),
    "p2psilent": ('''            refused(_nft_why(r))
            res["errors"].append("p2p nft load failed''', '''            res["errors"].append("p2p nft load failed''', "[6]"),
    "listsall": ('for w in want if w[2] == "block" and str(w[1]).startswith("blku")}   # the subnets', "for w in want}   # the subnets", "[7]"),
    "always": ('''    if _be:
        snap["block_err"] = _be''', '''    snap["block_err"] = _be''', "[9]"),
}
PANEL_PLANTS = {
    "twice": ('''        if _fam == "torrents" and not _be.get("kept"):
            continue
''', "", "[10]"),
    "torrkept": ('if not (_bes.get("torrents") or {}).get("kept"):', "if True:", "[10]"),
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
    N._BLOCK_ERR.clear(); N._BLOCK_ON.clear(); nft.tables.clear(); nft.refuse = False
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
def twice(m):
    N._ensure_mech_block(m, res()); CLOCK["t"] += 60; N._ensure_mech_block(m, res()); CLOCK["t"] += 60
less = {"10.8.0.0/24": ["smtp"], "10.9.0.0/24": ["portscan"]}
nft.refuse = True
twice(less)
check("[4] QUIC switched off, refused: `kept`, and what is still cut is named",
      wire() == {"ports": {"ids": ["portscan", "quic", "smtp"], "why": WHY, "kept": 1}}, wire())
twice(dict(MECH, **{"10.10.0.0/24": ["smtp"]}))
check("[4] SMTP on one more interface, refused: SMTP alone, not working", wire() == {"ports": {"ids": ["smtp"], "why": WHY}}, wire())
twice({"10.8.0.0/24": ["smtp", "quic", "portscan"], "10.9.0.0/24": ["portscan"]})
check("[4] port scans on one more interface, refused: port scans alone", wire() == {"ports": {"ids": ["portscan"], "why": WHY}}, wire())
N._BLOCK_ERR.clear(); N._BLOCK_ON.clear()                       # a noded restarted while the change is still refused
twice(less)
check("[4] …the next process still knows what the table blocks", wire().get("ports", {}).get("kept") == 1, wire())
nft.tables["swg_mech"] = "\n".join(l for l in nft.tables["swg_mech"].splitlines() if " drop" not in l)
twice(less)
check("[4] the same table flushed in place cuts nothing: not `kept`", wire() == {"ports": {"ids": ["portscan", "smtp"], "why": WHY}}, wire())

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
fresh(); N._ensure_doh_block([], ["10.9.0.0/24"], res()); nft.refuse = True
for _ in range(2):
    N._ensure_doh_block(["10.8.0.0/24"], [], res()); CLOCK["t"] += 60
check("[5] …switched off over a table that still refuses the lookups: `kept`", wire() == {"doh": {"ids": ["doh"], "why": WHY, "kept": 1}}, wire())
nft.refuse = False; N._ensure_doh_block(["10.8.0.0/24"], [], res())
check("[5] …and gone once that load lands", wire() == {}, wire())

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
nft.refuse = True
for _ in range(2):
    N._ensure_p2p({"action": "direct"}, {}, {}, res()); CLOCK["t"] += 60
check("[6] Block → Direct refused: the earlier block still cuts, `kept`", wire().get("torrents", {}).get("kept") == 1, wire())
fresh(); nft.refuse = True
for _ in range(2):
    N._ensure_p2p({"action": "direct"}, {}, {}, res()); CLOCK["t"] += 60
check("[6] Direct refused, nothing loaded before: no block is missing", wire() == {}, wire())
check("[6] …and smartroute.p2p still says error", N._P2P["state"] == "error", N._P2P)

print("[7] block lists")
blk = [{"subnet": "10.8.0.0/24", "category": "blku:ip:abc", "action": "block"}]
rt = [{"subnet": "10.8.0.0/24", "category": "google", "action": "direct"}]
def smart(entries):
    N._LOOP["n"] += 1                                          # one pass: the table is read once in each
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
def loaded(rule):                                              # the table a landed list stands in, as nft lists it
    nft.tables["swg_smart"] = "table inet swg_smart {\n  chain forward {\n    " + rule + "\n  }\n}\n"
ADDR = 'ip saddr 10.8.0.0/24 ip daddr @cat_x counter name "c_bk" drop'
NAME = "tcp dport 443 meta mark & 0x0000ffff == 0x00009998 counter packets 3 bytes 180 reject with tcp reset"
for what, rule in (("by address", ADDR), ("by name alone", NAME)):
    N._BLOCK_ERR.clear(); loaded(rule); nft.refuse = True
    smart(blk + rt); CLOCK["t"] += 60; r = smart(blk + rt); CLOCK["t"] += 60
    check("[7] a refused rule beside a list that cuts %s: `kept`" % what, wire() == {"lists": {"ids": ["lists"], "why": WHY, "kept": 1}}, (wire(), r))
smart(rt); CLOCK["t"] += 60; r = smart(rt)
check("[7] the list switched off, that batch refused too: still said, it still cuts", wire().get("lists", {}).get("kept") == 1, (wire(), r))
blk2 = blk + [dict(blk[0], subnet="10.9.0.0/24")]
r = smart(blk2)
check("[7] a list on one more interface, refused: not working there", wire() == {"lists": {"ids": ["lists"], "why": WHY}}, (wire(), r))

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
kept = [i for i in lines({"torrents": {"ids": ["torrents"], "why": WHY, "kept": 1}})]
ks = [i["error"] for i in kept if "orrent" in i["error"]]
check("[10] torrents the earlier rules still cut: that line in place of «not in force»", len(ks) == 1 and ks[0].startswith("Torrents: the last change did not load"), ks)
new += [i for i in kept if i not in none]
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
