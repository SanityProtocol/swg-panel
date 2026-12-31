#!/usr/bin/env python3
"""Self-test for EXITS WHILE THE PANEL IS AWAY (1.8.14).

The exits were judged on a sync the panel answered, and on nothing else: with the panel away a dead exit kept its traffic, its
backup did not take over, and an exit that came back was not used again. Now the node goes on by the last plan it carried out —
the exits and their routing, never the peers. And the client networks of an exit with its kill switch on are shut at the node's
start until the panel answers: a reboot took the rules, and those clients left by the node's own address.

  [1] who is away: anything but the panel's 200 and its 401, a wrong pin and a bad certificate — a proxy's 502 or 404, a cut
      connection, a page that is not ours, in any character set
  [2] the exit's far side dies, the panel is away: its table goes to the backup after 30 s, and back 60 s after it carries again
  [3] no backup: kill switch off → direct, on → the prohibit alone
  [4] nothing changed → a routing pass a minute, as with the panel; no list is pulled from it; one that failed is said and
      tried again; only networks whose device is up; what waits for the panel keeps its reason
  [5] the node's own internet silent → no step at all; there → the exits count; a sync that was answered asks nothing: a dead
      exit is dead, whatever the node's own way out says
  [6] no account is touched: no registration, switch, restore, licence or new key — and the exits stay as they are
  [7] the loop: the plan is held once its routing is carried out, dropped by a 401, not brought back by a silence after it;
      from the second sync without an answer on; the peers only on a 200, and that one routes anew what a held step moved
  [8] a panel that hangs: held steps run while the sync waits; without a silence before it the sync runs in the loop's thread
  [9] the kill switch across a reboot: what is kept, what is shut, and a restart of the program alone changes nothing

Run: python3 tests/exit_away_selftest.py   (0 = pass) · each --perturb-… below plants one regression, RED.
"""
import http.client, importlib.machinery, importlib.util, json, os, random, re, ssl, sys, tempfile, threading, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
NODED = os.environ.get("SWG_NODED") or os.path.join(HERE, "..", "swg-noded")
for _v in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
    os.environ.pop(_v, None)

PLANTS = {   # (anchor, replacement): each must match exactly once, or the run would FALSE-PASS
    "--perturb-nostep": ("                _held_step(node_cfg)\n            if status != 200", "                pass\n            if status != 200"),
    "--perturb-401": ("else status not in (200, 401)", "else status != 200"),
    "--perturb-no404": ("else status not in (200, 401)", "else status >= 500"),
    "--perturb-anyzero": ("(reply or {}).get(\"away\") is True if status == 0", "True if status == 0"),
    "--perturb-sslaway": ("        tls = isinstance(e, ssl.SSLError) and", "        tls = False and"),
    "--perturb-tlscut": (" and not isinstance(e, (ssl.SSLEOFError, ssl.SSLZeroReturnError))\n", "\n"),
    "--perturb-page": ("errors=\"replace\" if resp.status >= 400 else \"strict\"", "errors=\"strict\""),
    "--perturb-cutpage": ("            if resp.status < 400:\n                raise", "            raise"),
    "--perturb-keepplan": ("                _HELD.update(reply=None, said=False)", "                _HELD.update(said=False)"),
    "--perturb-first": ("            elif _HELD[\"away\"] > 1 and", "            elif _HELD[\"away\"] and"),
    "--perturb-twice": (" and not _HELD[\"waited\"]:", ":"),
    "--perturb-moved": ("                if status == 200 and _HELD[\"moved\"]:", "                if False:"),
    "--perturb-ownnet": ("    own = _exit_reach(_detect_wan(), WAN_TARGETS) is True\n", "    own = True\n"),
    "--perturb-wantargets": ("WAN_TARGETS = EXIT_REACH_TARGETS +", "WAN_TARGETS = () and"),
    "--perturb-register": ("                if held:                                 # no account yet", "                if False:                                 # no account yet"),
    "--perturb-switch": ("                    and not held:                        # (held: the record's", "                    and True:                        # (held: the record's"),
    "--perturb-restore": ("d[\"key_blob\"].get(\"ct\") and not held:", "d[\"key_blob\"].get(\"ct\"):"),
    "--perturb-reason": ("            if why and not x.get(\"restore_error\"):", "            if False:"),
    "--perturb-olderror": ("                x[\"restore_error\"] = why\n", "                x[\"restore_error\"] = why\n                x[\"error\"] = was[x[\"id\"]].get(\"error\")\n"),
    "--perturb-reenrol": ("                if not held and not _keyed and", "                if not _keyed and"),
    "--perturb-licence": ("and not rec.get(\"refused\") and not held:", "and not rec.get(\"refused\"):"),
    "--perturb-lists": ("panel_conn=None, panel_cfg=rep.get(\"panel\")", "panel_conn=_TURN_PANEL, panel_cfg=rep.get(\"panel\")"),
    "--perturb-always": ("        if dx != _HELD[\"dx\"] or _routed_devs_moved() or", "        if True or"),
    "--perturb-nodx": ("        if dx != _HELD[\"dx\"] or _routed_devs_moved() or", "        if _routed_devs_moved() or"),
    "--perturb-nodevs": ("        if dx != _HELD[\"dx\"] or _routed_devs_moved() or", "        if dx != _HELD[\"dx\"] or"),
    "--perturb-nominute": (" or time.time() - _HELD[\"at\"] >= ROUTING_RECONCILE_EVERY_S:\n            live", ":\n            live"),
    "--perturb-silent": ("            cr = reconcile_cascade(node_cfg, cas, rep.get(\"smart\"),", "            reconcile_cascade(node_cfg, cas, rep.get(\"smart\"),"),
    "--perturb-raised": ("            _HELD.update(dx=None, moved=True)", "            _HELD.update(moved=True)"),
    "--perturb-netsold": ("nets=[(p, i) for p, i in _HELD[\"nets\"] if p in live.get(i, ())]", "nets=_HELD[\"nets\"]"),
    "--perturb-keyless": ("_net_live_main(_HELD[\"cfg\"] or node_cfg)", "_net_live_main(node_cfg)"),
    "--perturb-nonets": ("nets=[(p, i) for p, i in _HELD[\"nets\"] if p in live.get(i, ())]", "nets=()"),
    "--perturb-nosmart": ("reconcile_cascade(node_cfg, cas, rep.get(\"smart\"),", "reconcile_cascade(node_cfg, cas, None,"),
    "--perturb-nodevexit": ("xr, devexit=dxl, managed=", "xr, devexit=None, managed="),
    "--perturb-inet": ("                reconcile_inet_chain(node_cfg, {e.get(\"dev\") for e in dxl or ()}", "                (lambda *a: 0)(node_cfg, {e.get(\"dev\") for e in dxl or ()}"),
    "--perturb-nogroup": ('if _grp_shuts(g, cas.get("devexit"), gs)}', 'if False}'),
    "--perturb-groupks": ('if _grp_shuts(g, cas.get("devexit"), gs)}', 'if _grp_shuts(g, None, gs)}'),
    "--perturb-rebuilds": (" or _sm(m) or _gp(m) or _ox(m) for m in", " or _gp(m) or _ox(m) for m in"),
    "--perturb-oldfirst": ("        _took = {(m[1], m[2]) for m in _miss if _rt(m)}\n", "        _took = {(m[1], m[2]) for m in _miss if _rt(m)}\n        for m in filter(_sm, _xtra):\n            run([\"ip\", \"rule\", \"del\", \"pref\", m[3], \"from\", m[2], \"lookup\", m[3]])\n"),
    "--perturb-hands": ("        _hands = (_ru(_miss) & _df(_xtra)) | (_ru(_xtra) & _df(_miss))\n", "        _hands = set()\n"),
    "--perturb-handsnew": ("        _hands = (_ru(_miss) & _df(_xtra)) | (_ru(_xtra) & _df(_miss))\n", "        _hands = _ru(_xtra) & _df(_miss)\n"),
    "--perturb-handsold": ("        _hands = (_ru(_miss) & _df(_xtra)) | (_ru(_xtra) & _df(_miss))\n", "        _hands = _ru(_miss) & _df(_xtra)\n"),
    "--perturb-handsall": ("        _hands = (_ru(_miss) & _df(_xtra)) | (_ru(_xtra) & _df(_miss))\n", "        _hands = _df(_xtra) | _df(_miss)\n"),
    "--perturb-handsleft": ("        for T in sorted(_hands - {m[1] for m in _late}):\n", "        for T in ():\n"),
    "--perturb-eight": ("            for _ in range(4096):\n                if run([\"ip\", \"rule\", \"del\", \"pref\", str(pri)])", "            for _ in range(8):\n                if run([\"ip\", \"rule\", \"del\", \"pref\", str(pri)])"),
    "--perturb-lastgroup": ('                run(["ip", "rule", "del"] + _up_rule(m[2], m[3])) ', '                run(["ip", "rule", "del", "pref", m[2]]) '),
    "--perturb-shutgap": ('for e in plan.get("shut") or ()]', 'for e in ()]'),
    "--perturb-noshut": ('for e in cas.get("shut") or () if', 'for e in () if'),
    "--perturb-groupwan": ('    if not own and _grp_sig() == [', '    if not own or False == ['),
    "--perturb-groupjudged": ("            if own:\n                reconcile_exits(", "            if True:\n                reconcile_exits("),
    "--perturb-nonote": ("                        _ks_note(reply.get(\"cascade\"))", "                        pass"),
    "--perturb-nowait": ("    if not _HELD[\"away\"] or _HELD[\"reply\"] is None:\n        return post()", "    if True:\n        return post()"),
    "--perturb-threadalways": ("    if not _HELD[\"away\"] or _HELD[\"reply\"] is None:\n        return post()", "    if False:\n        return post()"),
    "--perturb-ksrule": ("if e.get(\"killswitch\") and e.get(\"scope\") != \"rule\" and", "if e.get(\"killswitch\") and"),
    "--perturb-ksall": ("if e.get(\"killswitch\") and e.get(\"scope\")", "if e.get(\"scope\")"),
    "--perturb-ksrestart": ("    new = [(s, t) for s, t in kept if _net_kernel_dst(s) not in ruled]", "    new = kept"),
    "--perturb-ksbare": ("if _net_kernel_dst(s) not in ruled]", "if s not in ruled]"),
    "--perturb-ksfirst": ("    new = [(s, t) for s, t in kept if", "    new = [(s, t) for s, t in kept[:1] if"),
    "--perturb-kssays": ("str(t), \"priority\", str(t)]).returncode or t in bad]", "str(t), \"priority\", str(t)]) is None]"),
    "--perturb-ksstart": ("        _ks_shut(node_cfg)                          # first", "        pass                          # first"),
    "--perturb-ksown": ("    for t in _KS[\"tables\"]:\n        for p, dev in _cascade_local_routes(node_cfg):", "    for t in _KS[\"tables\"]:\n        for p, dev in ():"),
    "--perturb-ksoffice": ("    for t in _KS[\"tables\"]:\n        for p, dev in _cascade_local_routes(node_cfg):", "    for t in _KS[\"tables\"]:\n        for p, dev in _cascade_local_routes(node_cfg) + [(p, i) for i, ps in _net_live_main(node_cfg).items() for p in ps]:"),
    "--perturb-kslate": ("                _ks_local(node_cfg)\n", "                pass\n"),
}
PLANT = next((a for a in sys.argv[1:] if a in PLANTS), None)
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:500]) if detail != "" and not cond else ""))
    if not cond:
        FAILS.append(name)


D = tempfile.mkdtemp(prefix="exit-away-")
SRC = open(NODED, encoding="utf-8").read()
if PLANT:
    a, b = PLANTS[PLANT]
    assert SRC.count(a) == 1, "perturbation anchor (%s) missing or not unique — this run would FALSE-PASS" % PLANT
    SRC = SRC.replace(a, b, 1)
_p = os.path.join(D, "noded.py")
open(_p, "w", encoding="utf-8").write(SRC)
_l = importlib.machinery.SourceFileLoader("swgnoded_away", _p)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgnoded_away", _l))
_l.exec_module(N)
sys.excepthook, threading.excepthook = sys.__excepthook__, threading.__excepthook__   # the node's own would log a fault of this file away
if not hasattr(N, "_held_step"):
    print("  FAIL this node does nothing about its exits while the panel is away (1.8.13 and older)")
    sys.exit(1)


class Clock:
    """The node's clock: moved by hand, everything else of the module as it is."""
    t = 1000000.0
    def time(s): return s.t
    def monotonic(s): return s.t
    def __getattr__(s, k): return getattr(time, k)


CLK = N.time = Clock()
N.EXIT_DIR = os.path.join(D, "exits")
os.makedirs(N.EXIT_DIR)
N.KS_NETS = os.path.join(D, "ks.json")
LOG = []
N.log = lambda lvl, msg, *a: LOG.append(msg % a if a else msg)


class R:
    def __init__(s, out="", rc=0): s.stdout, s.stderr, s.returncode = out, "", rc


class Kernel:
    """Rules and tables, as far as the routing pass reads them back; a route by a device that is not up is refused."""
    def __init__(k): k.rules, k.tables, k.log = [], {}, []
    def __call__(k, argv, **kw):
        a = [str(x) for x in argv]
        k.log.append(" ".join(a))
        if a[:3] == ["ip", "rule", "show"]:
            return R("".join("%d:\tfrom %s lookup %d\n" % r for r in k.rules))
        if a[:3] == ["ip", "rule", "add"]:
            fw = (a[a.index("fwmark") + 1] if "fwmark" in a else "0").split("/")
            what = a[a.index("from") + 1] if "from" in a else "all fwmark " + "/".join(["%#x" % int(fw[0], 0)] + fw[1:])
            k.rules.append((int(a[a.index("priority") + 1]), what, int(a[a.index("lookup") + 1])))
        elif a[:3] == ["ip", "rule", "del"]:
            hit = [r for r in k.rules if r[0] == int(a[a.index("pref" if "pref" in a else "priority") + 1]) and ("from" not in a or r[1] == a[a.index("from") + 1])
                   and ("fwmark" not in a or r[1].split("/")[0] == "all fwmark %#x" % int(a[a.index("fwmark") + 1].split("/")[0], 0))
                   and ("lookup" not in a or r[2] == int(a[a.index("lookup") + 1]))]
            if not hit:
                return R("", 2)
            k.rules.remove(hit[0])
        elif a[:2] == ["ip", "route"] and "table" in a:
            T = a[a.index("table") + 1]
            rt = k.tables.setdefault(T, [])
            if a[2] == "show":
                return R("".join(x + "\n" for x in rt))
            if a[2] == "flush":
                k.tables.pop(T)
            elif a[2] == "add":
                if any(x.split()[0] == a[3] for x in rt):
                    return R("", 2)
                rt.append(" ".join(a[3:a.index("table")]))
            elif a[2] == "replace":
                body = " ".join(a[3:a.index("table")])
                if "dev" in a and DEV.get(a[a.index("dev") + 1]) == "absent":
                    return R("", 2)
                own = lambda x: x.split()[0] if x.split()[0] != "prohibit" else x.split()[1] + x.partition("metric")[2]      # one default without a metric
                rt[:] = [x for x in rt if own(x) != own(body)] + [body]
            elif a[2] == "del":
                rt[:] = [x for x in rt if x != " ".join(a[3:a.index("table")])] if a[3] == "prohibit" else \
                    [x for x in rt if not x.startswith(a[3] + " dev " + a[a.index("dev") + 1])]
        return R()
    def moved(k): return [x for x in k.log if x.startswith(("ip route replace", "ip route add", "ip route del", "ip rule add", "ip rule del", "ip route flush"))]


S, T = "10.17.0.0/24", 7003
A, B = "aaaa0001", "bbbb0002"
DA, DB = "wgx-" + A, "wgx-" + B
DEV, OWN, ASKED, API = {}, {"net": True}, [], []           # device → works | silent | absent · the node's own internet · who was asked · account calls
GUARD = "prohibit default metric %d" % N.DEVEXIT_GUARD_METRIC
_local = N._cascade_local_routes
N._cascade_local_routes = lambda cfg, _proc=None: list(LOCAL)
LOCAL = []
N._detect_wan = lambda *a, **k: "eth0"
N._sysctl_ensure = N._rp_filter_val = lambda *a, **k: 2
N._dev_link_state = lambda d: "absent" if DEV.get(d, "absent") == "absent" else "up"
N._dev_ifindex = lambda d: 7
N._dev_is_ether = lambda d: False
N._link_kind = lambda d: "wg"
N._exit_trace = lambda d, *a, **k: {"ip": "203.0.113.9"} if DEV.get(d) == "works" else {"err": "timed out"}
def _reach(dev, targets=(), timeout=0):
    ASKED.append(dev)
    return OWN["net"] and len(targets) == 3 if dev == "eth0" else DEV.get(dev) == "works"
N._exit_reach = _reach
NETLIVE = {}
N._net_live_main = lambda cfg, _proc=None: {k: set(v) for k, v in NETLIVE.items() if k.startswith("wg") or k in cfg["interfaces"]}
N._exit_ping = lambda *a, **k: None
N._exit_resolve = lambda *a, **k: None
N._exit_handshake = lambda *a, **k: 0
N._exit_underlay = lambda *a, **k: None
N.usq_binary = lambda: ("/usque", "")
N._mqx_up = lambda *a, **k: ("", "")
N._mqx_kick = lambda *a, **k: False
N._warp_call = lambda *a, **k: (API.append(a[0]), (0, {}, "connect"))[1]
N._warp_keyed = lambda xid, dev, prov, rec, sp, res: (API.append("key"), (rec, "refused", 60))[1]
N._exit_restore = lambda xid, dev, prov, rec, *a: (API.append("restore"), (rec, ""))[1]
N._warp_apply_licence = lambda *a: (API.append("licence"), ("free", "no"))[1]
N._warp_reenrol = lambda xid, rec: (API.append("reenrol"), rec)[1]
N._scoped_up = lambda *a, **k: R()
N.ivk_unseal = lambda *a: json.dumps({"priv": "k"}).encode()
N.transport_priv = lambda: b""


def prof(xid):
    return {"id": xid, "device": "wgx-" + xid, "provider": "profile", "profile":
            {"private_key": "k" + xid, "address": "10.0.0.2", "peer_key": "p", "endpoint": "198.51.100.7:51820"}}


def reply(ks=False, backup=True, exits=None):
    cas = {"devexit": [{"subnet": S, "dev": DA, "table": T, "killswitch": ks, "egress_ip": "", "gw": ""}]}
    if backup:
        cas["xbackup"] = [{"table": T, "id": A, "b": [{"id": B, "dev": DB}]}]
    return {"desired": {}, "exits": [prof(A), prof(B)] if exits is None else exits, "cascade": cas}


CFG = {"interfaces": {}}


def carried_out(rep, dev):
    """A node that has just carried out rep, with its exits judged once."""
    global K
    K = N.run = Kernel()
    DEV.clear(); DEV.update(dev); OWN["net"] = True
    for m in (N._EXIT_HEALTH, N._EXIT_PROBED_AT):
        m.clear()
    N._EXITS["list"] = []
    res = {"changed": 0, "errors": []}
    N.reconcile_exits(rep["exits"], res, devexit=rep["cascade"]["devexit"])
    N.reconcile_cascade(CFG, rep["cascade"], None, "")
    N._ROUTED["judged"] = N._ROUTED["pending"]
    N._HELD.update(reply=rep, nets=(), dx=N._devexit_sig(rep["cascade"]), at=CLK.t, away=2, said=False, moved=False)
    del K.log[:], ASKED[:], API[:], LOG[:]


def steps(seconds, every=5):
    for _ in range(int(seconds / every)):
        CLK.t += every
        N._held_step(CFG)


table = lambda: K.tables.get(str(T), [])
by = lambda d: ["default dev " + d]

print("[1] who is away")
aw = N._panel_away
check("nobody answered", aw(0, {"error": "x", "away": True}))
check("…a proxy whose panel is stopped, whatever it says; a busy panel", all(aw(s, {}) for s in (301, 400, 403, 404, 429, 502, 503, 521)))
check("not the panel's refusal, not its 200", not aw(200, {}) and not aw(401, {"error": "invalid node token"}))
check("not a wrong pin (no mark)", not aw(0, {"error": "tls fingerprint mismatch"}))


def post(exc):
    class C:
        def __init__(s, *a, **k): pass
        def request(s, *a, **k): raise exc
        def close(s): pass
    old, http.client.HTTPConnection = http.client.HTTPConnection, C
    try:
        return N.post_json("http://p/api", "t", {}, {})
    finally:
        http.client.HTTPConnection = old
for e, want in ((ConnectionRefusedError("r"), True), (TimeoutError("t"), True), (OSError(113, "no route"), True),
                (__import__("socket").gaierror(-2, "name"), True), (http.client.RemoteDisconnected("gone"), True),
                (ssl.SSLCertVerificationError("self-signed"), False), (ssl.SSLError("alert"), False), (ValueError("not json"), True),
                (ssl.SSLEOFError(8, "EOF"), True), (ssl.SSLZeroReturnError(6, "closed"), True), (http.client.IncompleteRead(b"x"), True)):
    check("post_json: %s → %s" % (type(e).__name__, "away" if want else "an answer"), aw(*post(e)) is want, post(e))

def page(status, body, cut=False):
    class A:
        def read(s):
            if cut: raise http.client.IncompleteRead(body)
            return body
    A.status = status
    class C:
        def __init__(s, *a, **k): pass
        def request(s, *a, **k): pass
        def getresponse(s): return A()
        def close(s): pass
    old, http.client.HTTPConnection = http.client.HTTPConnection, C
    try:
        return N.post_json("http://p/api", "t", {}, {})
    finally:
        http.client.HTTPConnection = old
check("a 502 in another character set keeps its status", page(502, "<title>Шлюз</title>".encode("cp1251"))[0] == 502, page(502, b"\xd8"))
check("…a 502 cut short too", page(502, b"<title>Bad", cut=True)[0] == 502)
check("a 401 cut short is still a refusal", not aw(*page(401, b"{", cut=True)))
check("a 200 that is a proxy's own page, or cut short: no word from the panel", aw(*page(200, b"<html>hello")) and aw(*page(200, b"{", cut=True)))

print("[2] the far side dies while the panel is away")
carried_out(reply(), {DA: "works", DB: "works"})
check("before: by the exit", table() == by(DA), table())
DEV[DA] = "silent"
steps(25)
check("not on a blink (25 s)", table() == by(DA), table())
steps(15)
check("then its table leaves by the backup", table() == by(DB), table())
check("…in one replace, no rule touched", K.moved() == ["ip route replace default dev %s table %d" % (DB, T)], K.moved())
check("…and the report says who carries, for the panel's return", N._EXIT_VIA["m"] == {A: B}, N._EXIT_VIA["m"])
DEV[DA] = "works"
steps(50)
check("the exit carries again: not before 60 s", table() == by(DB), table())
steps(20)
check("…then the traffic is back in it", table() == by(DA) and N._EXIT_VIA["m"] == {}, table())

print("[3] no backup: the kill switch decides")
for ks, want in ((False, []), (True, [GUARD])):
    carried_out(reply(ks=ks, backup=False), {DA: "works", DB: "works"})
    DEV[DA] = "silent"
    steps(45)
    check("kill switch %s → %s" % ("on" if ks else "off", "shut" if ks else "direct"), table() == want, table())

print("[4] a quiet outage costs the probes alone")
seen = []
_cas = N.reconcile_cascade
N.reconcile_cascade = lambda *a, **k: (seen.append(k), _cas(*a, **k))[1]
carried_out(reply(), {DA: "works", DB: "works"})
del seen[:]
steps(300)
check("nothing to move for 5 minutes: a routing pass a minute, and it moves nothing", 4 <= len(seen) <= 6 and not K.moved(), (len(seen), K.moved()))
del seen[:]
N._TURN_PANEL = {"url": "https://p", "token": "t"}
DEV[DA] = "silent"
steps(40)
check("one when the exit dies, and it is given no panel to pull lists from", len(seen) in (1, 2) and seen[-1].get("panel_conn") is None, seen)
carried_out(reply(), {DA: "works", DB: "works"})
N._HELD["nets"] = [("192.168.50.0/24", "wg7"), ("192.168.60.0/24", "wg8")]; NETLIVE["wg8"] = {"192.168.60.0/24"}
del seen[:]
steps(60)
check("a network goes along while its device holds its route", seen and seen[-1]["nets"] == [("192.168.60.0/24", "wg8")], seen)
NETLIVE.clear()
carried_out(reply(), {DA: "works", DB: "works"}); del seen[:]
_rm, N._routed_devs_moved = N._routed_devs_moved, lambda: True
steps(5); N._routed_devs_moved = _rm
check("a device that went and came back meanwhile: at once", len(seen) == 1, len(seen))
def fails(*a, **k): seen.append(k); return {"changed": 0, "errors": ["iptables: another app holds the lock"]}
carried_out(reply(), {DA: "works", DB: "works"}); N.reconcile_cascade = fails; del seen[:]
steps(120)
check("a pass that failed is said, and tried again after a minute", len(seen) == 2 and len([x for x in LOG if "holds the lock" in x]) == 2, (len(seen), LOG))
def dies(*a, **k): seen.append(k); raise OSError(11, "EAGAIN")
carried_out(reply(), {DA: "works", DB: "works"}); N.reconcile_cascade = dies; del seen[:]
N._HELD["at"] = CLK.t - 60
steps(5); N._HELD["at"] = CLK.t; steps(10)
check("one that raised: by the next step already", len(seen) == 3 and any("EAGAIN" in x for x in LOG), (len(seen), LOG))
N.reconcile_cascade = _cas
N._HELD["reply"] = None
del ASKED[:]
N._held_step(CFG)
check("no plan held → nothing at all", not ASKED)

print("[5] the node's own internet")
carried_out(reply(), {DA: "works", DB: "works"})
DEV.update({DA: "silent", DB: "silent"}); OWN["net"] = False
steps(300)
check("gone for 5 minutes: nothing moves, nobody is dead", table() == by(DA) and not K.moved()
      and not any(h["dead"] for h in N._EXIT_HEALTH.values()), (table(), N._EXIT_HEALTH))
check("…no exit is even asked, and the log does not say they are judged", set(ASKED) == {"eth0"} and not LOG, (ASKED[:9], LOG))
DEV.update({DA: "works", DB: "works"}); OWN["net"] = True
steps(10)
check("…and back: the traffic is where it was", table() == by(DA) and not K.moved(), table())
DEV.update({DA: "silent", DB: "silent"})
steps(45)
check("there, and every exit silent: they are dead", table() == [] and N._EXIT_VIA["m"] == {A: ""}, table())
carried_out(reply(), {DA: "silent", DB: "silent"}); OWN["net"] = False
for _ in range(9):
    CLK.t += 5; N.reconcile_exits(reply()["exits"], {"changed": 0, "errors": []}, devexit=reply()["cascade"]["devexit"])
check("a panel that answers, on this box or elsewhere: a dead exit is dead, and the own way out is not asked",
      all(N._EXIT_HEALTH[d]["dead"] for d in (DA, DB)) and "eth0" not in ASKED, (ASKED, N._EXIT_HEALTH))

MG = [{"id": "n1", "dev": "m1"}, {"id": "n2", "dev": "m2"}]
GR = {"desired": {}, "exits": [prof(A)], "cascade": {"devexit": [], "forward": [{"subnet": S, "via_iface": "m1", "table": T}],
      "groups": [{"table": T, "id": "eu", "mode": "order", "none": "block", "m": MG}]}}
N._GRP["thread"] = "the test turns the judge by hand"
carried_out(GR, {"m1": "works", "m2": "works", DA: "works"}); was = list(table()); OWN["net"] = False
steps(20); quiet = not K.moved()
_re, judged = N.reconcile_exits, []
N.reconcile_exits = lambda *a, **k: judged.append(1)
N._GRP["pick"][T] = "n2"; steps(5)
check("an exit group's judge has its own answer to that: what it chose is carried out", "default dev m1" in " ".join(was) and quiet and "default dev m2" in " ".join(table()), (was, quiet, table()))
del K.log[:]; steps(20); N.reconcile_exits = _re
check("…once, by the routing alone: no exit is asked or judged", not judged and not K.moved() and set(ASKED) == {"eth0"} and not [x for x in LOG if "judged" in x], (K.moved(), ASKED[:9], LOG))
N.reconcile_cascade(CFG, {}, None, ""); OWN["net"] = True

print("[6] no account is touched")
W, WD = "cccc0003", "wgx-cccc0003"
def warp(rec, **d):
    p = os.path.join(N.EXIT_DIR, W + ".json")
    if rec is None:
        if os.path.exists(p): os.unlink(p)
    else:
        json.dump(rec, open(p, "w"))
    N._EXITS["list"] = [{"id": W, "device": WD, "up": False, "error": "registering"}]
    N._EXIT_HEALTH.clear(); N._WARP_REENROL["at"] = 0; OWN["net"] = True
    N._EXIT_HEALTH[WD] = {"dead": True, "fail_since": 0, "fails": 9, "ok_since": None, "since": CLK.t - 5000, "why": "x"}
    DEV.update({WD: "silent"})
    N._HELD.update(reply={"exits": [dict({"id": W, "device": WD, "provider": "warp"}, **d)], "cascade": {}}, dx=None)
    del API[:]
    N._held_step(CFG)
    return list(API)
REC = {"provider": "warp", "priv": "k", "address": "172.16.0.2", "peer_key": "p", "endpoint": "162.159.192.1:2408", "account_id": "a", "token": "t"}
check("no key yet: not registered, its last row stands", warp(None) == [] and N._EXITS["list"][0].get("error") == "registering", (API, N._EXITS["list"]))
check("a switch of kind waits", warp(dict(REC, reenrol_next=9e12), provider="warp-masque", transport="h2") == [], API)
check("…and the exit goes on as the kind it is", N._EXITS["list"][0].get("provider") == "warp" and N._EXITS["list"][0].get("up") is True, N._EXITS["list"])
check("a restore waits", warp(dict(REC, reenrol_next=9e12), key_blob={"ct": "x"}) == [], API)
N._EXITS["list"] = [{"id": W, "device": WD, "up": True, "error": "wg-quick up failed", "restore_error": "refused by Cloudflare"}]
N._held_step(CFG); N._held_step(CFG)
check("an error that is over goes from the row", not N._EXITS["list"][0].get("error"), N._EXITS["list"])
check("…and one that was refused keeps its reason: without it the panel takes it as done", N._EXITS["list"][0].get("restore_error") == "refused by Cloudflare", N._EXITS["list"])
check("a licence waits", warp(dict(REC, reenrol_next=9e12), licence="l-1") == [], API)
check("dead for an hour: no new key", warp(dict(REC)) == [], API)
_h = os.path.join(N.EXIT_DIR, W + ".json")
check("…and its record is still there", os.path.exists(_h) and json.load(open(_h)).get("priv") == "k")

print("[7] the loop")
M = SRC[SRC.index("\ndef main():"):SRC.index('\nif __name__ == "__main__":')]
KEEP = {"main", "_panel_away", "_detect_wan", "_held_step", "_sync_wait", "_panel_busy", "log", "run", "log_level"}
class Res(dict):
    def __missing__(s, k): return 0 if k in ("changed", "done") else []
CALLS, HIST, SIG = [], [], [0]                                # …HIST: everything called, with what · SIG: the exits' verdict
real = {}
def stub(n):
    def f(*a, **k):
        CALLS.append((n, k)); HIST.append((n, a, k))
        return [] if n in ("reconcile_net_routes", "orphan_mesh_links") else False if n == "_routed_devs_moved" else None if n.startswith(("_failover", "_heal", "_promote", "apply_panel")) else Res()
    return f
for n in sorted(set(x or y for x, y in re.findall(r"\b([A-Za-z_]\w+)\(|target=(\w+)", M))):
    if n not in KEEP and callable(getattr(N, n, None)) and getattr(getattr(N, n), "__module__", "") in (N.__name__, __name__) and not isinstance(getattr(N, n), type):
        real[n] = getattr(N, n)
        setattr(N, n, stub(n))
json.dump({"panel": {"url": "https://p.example", "token": "t"}, "node": {}, "interfaces": {}}, open(os.path.join(D, "c.json"), "w"))
N.CONFIG_PATH, N.STATE_DIR = os.path.join(D, "c.json"), D
N._devexit_sig = lambda c: list(SIG)
N._log_docker_caps = real.get("_log_docker_caps", N._log_docker_caps)
N.net_keyless_view = lambda cfg, rep: (dict(cfg, interfaces={"csq0": {"keyless": True}}), rep["desired"], {})   # a csqtt server with a home network
class Stop(BaseException): pass


def loop(answers, before=None):
    """The real main() over answers, one a pass → per pass, what ran: 'peers', 'exits', 'held', 'post in <thread>'."""
    N._HELD.update(reply=None, nets=(), cfg=None, dx=None, at=CLK.t, away=0, said=False, waited=False, moved=False)
    SIG[:] = [0]; OWN["net"] = True
    del CALLS[:], LOG[:], HIST[:]
    out, it = [], iter(answers)
    def sp(*a):
        try:
            x = next(it)
        except StopIteration:
            raise Stop()
        if callable(x): x = x()
        if isinstance(x, Exception): raise x
        CALLS.append(("post", {"main": threading.current_thread() is threading.main_thread()}))
        return x[0], x[1], ""
    N._sync_post = sp
    def nap(s):
        if threading.current_thread() is not threading.main_thread(): return time.sleep(s)
        out.append([("held" if k.get("held") else "exits") if n == "reconcile_exits" else "peers" if n == "reconcile" else n
                    for n, k in CALLS if n in ("reconcile_exits", "reconcile", "reconcile_cascade")])
        out[-1].append("main" if [k for n, k in CALLS if n == "post" and k["main"]] else "thread")
        del CALLS[:]
        if len(out) == len(answers): raise Stop()
    CLK.sleep = nap
    N._WAKE = types.SimpleNamespace(wait=nap, clear=lambda: None, set=lambda: None)      # the loop's wait, which an exit group's judge can end
    try:
        N.main()
    except Stop:
        pass
    return out
OK_ = (200, {"desired": {}, "exits": [], "cascade": {}})
AWAY, BAD, DOWN = (0, {"error": "refused", "away": True}), (401, {"error": "invalid node token"}), (502, {"error": "bad gateway"})
o = loop([OK_])
check("a 200: the peers, the exits, the routing, nothing held", o == [["exits", "peers", "reconcile_cascade", "main"]], (o, LOG))
check("…and its plan is held from there", N._HELD["reply"] is OK_[1] and not N._HELD["away"])
STEP = ["held", "thread"]
o = loop([OK_, DOWN, OK_])
check("one 502 alone, a proxy's: nothing runs, nothing is said", o[1] == ["main"] and not [x for x in LOG if "by its last plan" in x], (o, LOG))
o = loop([OK_, AWAY, DOWN, (503, {"code": "busy"}), (404, {"error": "404 page not found"}), (403, {})])
check("from the second on: a held step each, never the peers", o[1] == ["main"] and o[2:] == [STEP] * 4, o)
check("…said once in the log", len([x for x in LOG if "by its last plan" in x]) == 1, LOG)
o = loop([OK_, BAD, AWAY, AWAY])
check("a 401: nothing runs, and the silence after it brings nothing back", o[1:] == [["main"]] * 3, o)
for what, x in (("a wrong pin", (0, {"error": "tls fingerprint mismatch"})), ("a 200 without a plan", (200, {"hello": 1}))):
    o = loop([OK_, x, AWAY, AWAY])
    check("%s: the same" % what, o[1:] == [["main"]] * 3, o)
def dead(): SIG[:] = [1]; return AWAY
def well(): SIG[:] = [0]; return OK_
o = loop([OK_, OK_, AWAY, dead, well])
check("what a held step moved is routed anew by the next 200, though its plan is the old one", "reconcile_cascade" not in o[1]
      and o[3][:2] == ["held", "reconcile_cascade"] and "reconcile_cascade" in o[4], o)
FULL = (200, {"desired": {}, "exits": [{"id": A}], "smart": {"s": 1}, "node_egress": {"default_egress_ip": "198.51.100.4"},
              "cascade": {"devexit": [{"dev": DA, "table": T, "subnet": S}]}})
_rn = N.reconcile_net_routes
N.reconcile_net_routes = lambda *a, **k: [("192.168.60.0/24", "wg8"), ("192.168.70.0/24", "csq0")]; NETLIVE.update(wg8={"192.168.60.0/24"}, csq0={"192.168.70.0/24"})
loop([FULL, AWAY, dead])
N.reconcile_net_routes = _rn; NETLIVE.clear()
got = {n: (a, k) for n, a, k in HIST}
hx, hc = got["reconcile_exits"], got["reconcile_cascade"]
check("a held step gets the whole plan: exits, their tables, rules, own address, networks", hx[0][0] == [{"id": A}] and hx[1].get("held") is True
      and hx[1]["devexit"] == FULL[1]["cascade"]["devexit"] and "managed" in hx[1] and hc[0][1:4] == (FULL[1]["cascade"], {"s": 1}, "198.51.100.4")
      and ("192.168.60.0/24", "wg8") in hc[1]["nets"], (hx, hc))
check("…and a network behind a csqtt / WDTT device, whose tunnel is no interface of the node's own config, goes along too",
      ("192.168.70.0/24", "csq0") in hc[1]["nets"], hc[1]["nets"])
check("…and the internet lane follows it", [n for n, a, k in HIST].count("reconcile_inet_chain") == 2 and got["reconcile_inet_chain"][0][1] == {DA}, got["reconcile_inet_chain"])
check("the kill switch's networks are noted from the plan carried out", [a[0] for n, a, k in HIST if n == "_ks_note"] == [FULL[1]["cascade"]])
loop([OK_, AWAY, AWAY]); one = [n for n, a, k in HIST].count("_ks_local")
loop([AWAY, AWAY])
check("no plan: the shut networks are looked after on every pass; with one they are not", one == 0 and [n for n, a, k in HIST].count("_ks_local") == 2, one)
check("no plan yet (a node just started): a silence runs nothing", loop([AWAY, AWAY]) == [["main"]] * 2)
_rc, new = N.reconcile_cascade, (200, {"desired": {}, "exits": [], "cascade": {"devexit": []}, "smart": {"mode": "kernel"}})
def boom(*a, **k): raise RuntimeError("nft")
def half():
    N.reconcile_cascade = boom
    return new
o = loop([OK_, AWAY, half, AWAY, AWAY])
check("a new plan that was not carried out to its end: neither it nor the old one is acted on", not any("held" in x for x in o[3:]), o)
N.reconcile_cascade = _rc
o = loop([OK_, AWAY, new, AWAY, AWAY])
check("the panel back with another plan: that one is held", N._HELD["reply"] is new[1] and "held" in o[4], o)

print("[8] a panel that hangs")
HUNG = [0]
def hang():
    end = time.monotonic() + 15
    while len([1 for n, k in CALLS if k.get("held")]) < 2 and time.monotonic() < end:
        time.sleep(0.05)
    HUNG[:] = [len([1 for n, k in CALLS if k.get("held")])]
    return AWAY
_ok1 = (200, dict(OK_[1], interval=1))
o = loop([_ok1, AWAY, hang])
check("held steps run while the sync waits, in a thread of its own, and none on top after it", o[2].count("held") == HUNG[0] >= 2 and o[2][-1] == "thread", (o, HUNG))
check("the panel answering: the sync runs in the loop's own thread", o[0][-1] == "main" and o[1][-1] == "main", o)
o = loop([OK_, AWAY, RuntimeError("boom"), AWAY])
check("an error in that thread reaches the loop's log, and the plan stays", any("boom" in x for x in LOG) and "held" in o[3], (LOG, o))
_order = []
N._ks_shut = lambda *a: _order.append("shut")
N.build_snapshot = lambda *a: _order.append("sync")
loop([OK_])
check("the kill-switch networks are shut before the first sync", _order == ["shut", "sync"], _order)
for n, f in real.items():
    setattr(N, n, f)

print("[9] the kill switch across a reboot")
N._ks_note({"devexit": [{"subnet": S, "table": T, "killswitch": True}, {"subnet": "10.18.0.0/24", "table": T},
                        {"subnet": "10.19.0.0/24", "table": 7004, "killswitch": True, "scope": "rule"}]})
kept = json.load(open(N.KS_NETS)) if os.path.exists(N.KS_NETS) else None
check("kept: the interface with the switch on, not the one without, not a rule's", kept == [[S, T]], kept)
N._ks_note({"forward": [{"subnet": S, "table": 7010, "via_iface": "swgm1"}, {"subnet": "10.18.0.0/24", "table": 7011, "via_iface": "swgm1"},
                        {"subnet": "10.19.0.0/24", "table": 7012, "via_iface": "swgm1"}],
            "groups": [{"table": 7010, "id": "g1", "mode": "order", "none": "block", "m": []}, {"table": 7011, "id": "g2", "mode": "order", "none": "own", "m": []}]})
kept = json.load(open(N.KS_NETS))
check("kept too: an interface on an exit group that blocks; not one on a group that does not, nor a plain forward", kept == [[S, 7010]], kept)
OWNG = lambda ks: {"forward": [{"subnet": S, "table": 7010, "via_iface": "swgm1"}], "devexit": [{"subnet": S, "dev": DA, "table": 7001, "killswitch": ks, "scope": "rule"}],
                   "groups": [{"table": 7010, "id": "g1", "mode": "order", "none": "own", "own": 7001, "m": []}]}
got = []
for ks in (True, False):
    N._ks_note(OWNG(ks)); got.append(json.load(open(N.KS_NETS)))
check("…one on a group that is «as if there were no group», where the default exit has its kill switch on: the switch wins", got == [[[S, 7010]], []], got)
SH = {"shut": [{"subnet": S, "table": 7098}]}
N._ks_note(SH); kept = json.load(open(N.KS_NETS))
check("…and one on a group with no usable node at all, which blocks: under the number the panel found free", kept == [[S, 7098]], kept)
check("…readable by root alone", os.stat(N.KS_NETS).st_mode & 0o777 == 0o600)
json.dump([[S, T]], open(N.KS_NETS, "w"))
LOCAL = [("10.17.0.0/24", "wg0"), ("10.18.0.0/24", "wg1")]
K = N.run = Kernel()
N._ks_shut(CFG)
check("a rebooted box: shut", K.rules == [(T, S, T)] and GUARD in table(), (K.rules, table()))
check("…to the internet, not to this server and its own networks", [x for x in table() if " dev " in x] == ["10.17.0.0/24 dev wg0", "10.18.0.0/24 dev wg1"], table())
LATE, LOCAL = LOCAL, []
K = N.run = Kernel()
N._ks_shut(CFG); LOCAL = LATE; NETLIVE["wg0"] = {"192.168.50.0/24"}; N._ks_local(CFG); N._ks_local(CFG)
own = ["10.17.0.0/24 dev wg0", "10.18.0.0/24 dev wg1"]
check("an interface that comes up after the program: its network is added by the next pass", [x for x in table() if x in own] == own, table())
check("⚠️ a network behind a device, shared with one user: another client stays shut out (what limits it comes with the panel's answer)",
      not any("192.168.50.0/24" in x for x in table()) and GUARD in table(), table())
K.tables[str(T)].remove(own[0]); N._ks_local(CFG)
check("the interface started again by hand, its route gone with it: back on the next pass", own[0] in table(), table())
check("…and what is there is not written twice", len(table()) == 3, table())
NETLIVE.clear()
json.dump([[S, T], ["10.20.0.0/24", 7005]], open(N.KS_NETS, "w")); K = N.run = Kernel(); N._ks_shut(CFG)
i = [x.split(" ")[1:3] for x in K.moved()]
check("two networks: both shut before any other route is written", [r[1] for r in K.rules] == [S, "10.20.0.0/24"] and i.index(["route", "add"]) > max(j for j, x in enumerate(i) if x == ["rule", "add"]), K.log)
K = Kernel(); N.run = lambda a, **k: R("", 2) if a[:3] == ["ip", "rule", "add"] else K(a, **k); del LOG[:]; N._ks_shut(CFG)
check("one that could not be shut is not said to be", not [x for x in LOG if "kept shut" in x] and any("could not be shut" in x for x in LOG), LOG)
json.dump([["203.0.113.7/32", T]], open(N.KS_NETS, "w")); K = N.run = Kernel(); K.rules = [(T, "203.0.113.7", T)]; del LOG[:]; N._ks_shut(CFG)
check("a bare address that has its rule is known as such", len(K.rules) == 1 and not LOG, (K.rules, LOG))
json.dump([[S, T]], open(N.KS_NETS, "w")); K = N.run = Kernel(); N._ks_shut(CFG)
DEV.clear(); DEV.update({DA: "works", DB: "works", "wg0": "works", "wg1": "works"})
N._EXIT_HEALTH.clear()
del K.log[:]
N.reconcile_cascade(CFG, reply(ks=True)["cascade"], None, "")
check("the panel's first answer puts the route in beside it, the network's rule untouched",
      sorted(table()) == sorted(["default dev " + DA, GUARD, "10.17.0.0/24 dev wg0", "10.18.0.0/24 dev wg1"]) and not [x for x in K.moved() if "rule del" in x or "flush" in x], (table(), K.moved()))
del K.log[:]
N._ks_shut(CFG)
check("the program started again, no reboot: nothing is touched but what may be missing", all(x.startswith("ip route add") for x in K.moved()), K.moved())
json.dump([[S, 7098]], open(N.KS_NETS, "w")); K = N.run = Kernel(); N._ks_shut(CFG); was = (list(K.rules), sorted(K.tables["7098"])); del K.log[:]
SM = {"entries": [{"subnet": S, "category": "all", "action": "block"}]}
N.reconcile_cascade(CFG, SH, SM, "")
check("a group with no usable node that blocks: the panel's first answer leaves its rule alone, there is no moment without one",
      was[0] == [(7098, S, 7098)] and not K.moved() and (K.rules, sorted(K.tables["7098"])) == was, (was, K.rules, K.moved()))
N.reconcile_cascade(CFG, {}, None, "")
check("…and it goes with the group", not K.rules and not K.tables.get("7098"), (K.rules, K.tables))
class Watched(Kernel):
    """…that notes every command after which network S had no rule of its own."""
    bare = ()
    def __call__(k, argv, **kw):
        r = Kernel.__call__(k, argv, **kw)
        if not any(x[1] == S for x in k.rules):
            k.bare = k.bare + (" ".join(map(str, argv)),)
        return r
OTHER = {"entries": [{"subnet": "10.18.0.0/24", "category": "x", "action": "exit", "via_iface": DB, "table": 7005}]}
KSX = reply(ks=True)["cascade"]
for what, first in (("a plain exit", KSX), ("a group with no usable node", SH), ("the same exit under another number", {"devexit": [dict(KSX["devexit"][0], table=7001)]})):
    json.dump([[S, 7098 if first is SH else T]], open(N.KS_NETS, "w")); K = N.run = Watched(); DEV.update({DA: "works", DB: "works"}); N._ks_shut(CFG); K.bare = ()
    N.reconcile_cascade(CFG, first, OTHER, "")
    check("the first answer brings another interface's rule too, %s: the shut network has a rule at every step" % what, not K.bare
          and any(x[2] == 7005 for x in K.rules) and len([x for x in K.rules if x[1] == S]) == 1 and not [x for x in K.moved() if "flush" in x], (K.bare, K.rules))
    N.reconcile_cascade(CFG, {}, None, "")

class Asked(Kernel):
    """…that says after every command where each client network goes: a device, "refused", or "main", this node's own address."""
    seen = None
    def goes(k, net):
        for _p, what, t in sorted(k.rules, key=lambda r: r[0]):
            ds = [x.split() for x in k.tables.get(str(t), ()) if x.startswith(("default ", "prohibit default"))] if what == net else []
            if ds:
                d = min(ds, key=lambda x: int(x[x.index("metric") + 1]) if "metric" in x else 0)
                return "refused" if d[0] == "prohibit" else d[d.index("dev") + 1]
        return "main"
    def __call__(k, argv, **kw):
        r = Kernel.__call__(k, argv, **kw)
        if k.seen is not None and argv[2] not in ("show",):
            k.seen.append((" ".join(map(str, argv)), {n: k.goes(n) for n in NETS}))
        return r
NETS = ["10.%d.0.0/24" % i for i in (31, 32, 33, 34)]
WAYS = {"a": "swga", "c": "swgc", "e": "swge", "exit:1": DA, "exit:2": DB, "grp:1": "swga", "": ""}       # …"" by this node's own address
def numbered(way, dead):
    """A plan: each network's target, numbered in the order of their names as the panel does it."""
    num = {t: 7000 + i for i, t in enumerate(sorted({w for w in way if w}))}
    p = {"forward": [], "devexit": [], "groups": []}
    for n, w in zip(NETS, way):
        if w.startswith("exit"):
            p["devexit"].append({"subnet": n, "dev": WAYS[w], "table": num[w], "killswitch": w == "exit:1"})
        elif w:
            p["forward"].append({"subnet": n, "via_iface": WAYS[w], "table": num[w]})
    if "grp:1" in num:
        p["groups"] = [{"table": num["grp:1"], "id": "1", "mode": "order", "none": "block", "m": [{"id": "a", "dev": "swga"}, {"id": "c", "dev": "swgc"}]}]
    DEV.update({d: "works" for d in WAYS.values() if d}); DEV.update({dead: "absent"} if dead else {})
    return p
def settle(way, dead):
    p = numbered(way, dead)
    for _ in range(3):
        N.reconcile_cascade(CFG, p, None, "")
wrong, unsettled, astray, n, dice = [], [], [], 0, random.Random(1814)
N._GRP["thread"] = "no judge here"
for turn, dead in enumerate((DA, "swge", *("", DA, "swge", DB) * 30)):
    way = [dice.choice(list(WAYS)) for _ in NETS]
    new = list(way); new[dice.randrange(len(NETS))] = dice.choice(list(WAYS))
    if turn < 2:                                             # an exit, or a node whose link is down, takes over a working one's number
        way, new = ["a", "c", "", ""], [("exit:1", "e")[turn], "c", "", ""]
    K = N.run = Asked(); settle(way, dead); was = {x: K.goes(x) for x in NETS}
    K.seen = []; N.reconcile_cascade(CFG, numbered(new, dead), None, ""); seen, K.seen = K.seen, None
    end, n = {x: K.goes(x) for x in NETS}, n + (new != way)
    wrong += [(way, new, x, at[x], cmd) for cmd, at in seen for x in NETS if at[x] not in (was[x], end[x], "refused")]
    del K.log[:]; settle(new, dead); unsettled += [(way, new, K.moved())] if K.moved() else []
    F = N.run = Asked(); settle(new, dead); astray += [(way, new, end)] if end != {x: F.goes(x) for x in NETS} else []
    N.reconcile_cascade(CFG, {}, None, "")
check("one interface changed, 122 times: no network leaves by a neighbour's exit or by this node's own address at any command", not wrong and n > 80, (n, len(wrong), wrong[:2]))
check("…and every network ends where a fresh start sends it, with nothing left to do", not astray and not unsettled, (astray[:1], unsettled[:1]))
K = N.run = Asked(); settle(["exit:2", "c", "", ""], ""); del K.log[:]; settle(["exit:2", "c", "", ""], DB); settle(["exit:2", "c", "", ""], "")
check("an exit that goes down and comes back changes hands with nobody: nothing is refused for it", K.moved() and not [x for x in K.moved() if "prohibit" in x], K.moved())
N.reconcile_cascade(CFG, {}, None, ""); N._GRP["thread"] = None
many = {"forward": [{"subnet": "10.40.%d.0/24" % i, "via_iface": "swgc", "table": 7001} for i in range(20)]}
K = N.run = Kernel(); N.reconcile_cascade(CFG, many, None, ""); K.tables["7001"].append("blackhole 192.0.2.0/24")      # nothing the repair knows
N.reconcile_cascade(CFG, many, None, "")
check("a rebuild with twenty rules at one number leaves none of them behind", len([x for x in K.rules if x[0] == 7001 and "fwmark" not in x[1]]) == 20
      and not [x for x in K.tables["7001"] if "blackhole" in x], (len(K.rules), K.tables["7001"]))
N.reconcile_cascade(CFG, {}, None, "")

N._ks_note({"devexit": [{"subnet": S, "table": T, "killswitch": False}]})
check("the switch turned off: forgotten", json.load(open(N.KS_NETS)) == [])
os.unlink(N.KS_NETS)
N._ks_note({"devexit": []})
check("a node that never had one gets no file", not os.path.exists(N.KS_NETS))
K = N.run = Kernel()
N._ks_shut(CFG)
check("…and no file: nothing", not K.log, K.log)

print("\n%s" % ("FAIL: %d check(s) red%s" % (len(FAILS), " (%s)" % PLANT if PLANT else "") if FAILS
                else "OK — the exits hold while the panel is away" + (" (%s NOT caught)" % PLANT if PLANT else "")))
sys.exit(1 if FAILS else 0)
