#!/usr/bin/env python3
"""Self-test for the networks behind a csqtt or WDTT device on the node (docs/NETWORKS-KEYLESS-1814-DESIGN.md): such a device is handed to
the networks code of wg/awg as a peer of its server's tunnel, and what its server HOLDS (networks.json) stands in the ACL's place.

  [1] a node without such a server gets the very objects it gave, and a server without networks adds no peer and no key to desired.json.
  [2] the order: named → in desired.json → held by the server → routed. Never routed before it is held.
  [3] a refused network reaches no server; its neighbour does. A restricted one whose table will not load reaches none either.
  [4] the server lets go, the password is blocked, the last network goes: the route goes, in one pass, and nothing else's.
  [5] the server begins anew: a new tunnel opens a routing pass by itself; its router offline does not, and the route stays.
  [6] no networks.json: this program cannot carry networks. Said in the snapshot, not routed. The file goes with the server that stops.
  [7] qWDTT: the route follows the device from the WireGuard tunnel to the RAW one, and stays on the last known while it is away.
  [8] the connection test: from the node's address in that tunnel; nobody carries it → the gateway is offline.
  [9] a server stopped in this very pass is no failure to back off from; a tunnel whose address is not the record's keeps its own route;
      a port that leads into a tunnel opens once the server that began anew has it up.
  [10] a restriction outlives its provider until the route has gone.

Hermetic: /proc/net/route is a fixture, `run()` a recorder, the guard stubbed.

Run: python3 tests/networks_keyless_selftest.py            (0 = pass)
     --perturb held   routes what the server does not hold     → RED on [2]
     --perturb give   sends a refused network to the server    → RED on [3]
     --perturb tun    a new tunnel opens no routing pass       → RED on [5]
     --perturb stop   leaves networks.json behind              → RED on [6]
     --perturb link   a server stopped in this pass still counts as holding → RED on [9]
     --perturb own    the route of a tunnel's own subnet is reaped           → RED on [9]
     --perturb ports  a port's tunnel that began anew opens no pass          → RED on [9]
     --perturb leave  a restriction goes before the route it guards          → RED on [10]
     --perturb owner  a password the panel never gave leaves the node        → RED on [6]
     --perturb overlap  a leaving restriction beside one it overlaps          → RED on [10]
     --perturb rest   …and it leaves the addresses the other doesn't cover    → RED on [10]
     --perturb parts  …which open when the pass did not reach the routes      → RED on [10]
"""
import importlib.machinery, importlib.util, ipaddress, json, os, sys, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NODED = os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded")
FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)) if detail and not cond else ""))
    cond or FAILS.append(name)

PLANTS = {
    "held": ('carried = (ic["held"] if _dev_link_state(iface) == "up" else {}) if ic.get("keyless")', 'carried = set(nets) if ic.get("keyless")'),
    "link": ('(ic["held"] if _dev_link_state(iface) == "up" else {})', 'ic["held"]'),
    "own": ('    keep = set(kept) | {(str(n), d) for d, _a, n in deps["local"]}', '    keep = set(kept)'),
    "ports": ('            if reply.get("fwd"):', '            if False:'),
    "leave": ('    plan = sorted(plan + leaving)\n', '    leaving = []\n'),
    "owner": (' and pw in (given or {})', ''),
    "parts": ('any(ipaddress.ip_network(n).subnet_of(r) for r in routed)', 'n in [str(r) for r in routed]'),
    "overlap": ('        for n in new:\n', '        for n in ():\n'),
    "rest": ('for q in (x.address_exclude(n) if n.subnet_of(x) else (x,))', 'for q in (() if n.subnet_of(x) else (x,))'),
    "give": ("                net_keyless_give(_nacl, _nown)\n", "                net_keyless_give(_ndes, _nown)\n"),
    "tun": ("sig.append((dev, ix, have))", "sig.append((dev, 1, have))"),
    "stop": ('        os.remove(cfgdir + "/networks.json")', "        pass"),
}
TMP = tempfile.mkdtemp(prefix="netkeyless-")
SRC = open(NODED, encoding="utf-8").read()
_p = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
if _p:
    assert SRC.count(PLANTS[_p][0]) == 1, "perturbation anchor missing — this run would FALSE-PASS"
    SRC = SRC.replace(*PLANTS[_p])
    NODED = os.path.join(TMP, "swg-noded")
    open(NODED, "w", encoding="utf-8").write(SRC)
_l = importlib.machinery.SourceFileLoader("swgnoded", NODED)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgnoded", _l))
try:
    _l.exec_module(N)
except SystemExit:
    pass

CONF = os.path.join(TMP, "wg0.conf")
open(CONF, "w").write("[Interface]\nAddress = 10.8.0.1/24\nListenPort = 51820\n")
CFG = {"interfaces": {"wg0": {"cmd": ["wg"], "conf": CONF}}}
DEPS = {"local": [("eth0", "203.0.113.5", "203.0.113.0/24"), ("wg0", "10.8.0.1", "10.8.0.0/24"), ("csqtt0", "10.66.67.1", "10.66.67.0/24")],
        "gateways": ["203.0.113.1"], "panel": ["198.51.100.10"], "resolvers": ["198.51.100.53"], "resolvers_known": True}
CP = N.subprocess.CompletedProcess
RUN, TUN, ROUTES = [], {}, set()                       # what was run · {tunnel: ifindex} · {(prefix, dev)} in `main`
def run(a, input_text=None, timeout=20):
    RUN.append(list(a))
    if a[:3] == ["ip", "route", "del"]:
        ROUTES.discard((a[3], a[5]))
    return CP(a, 0, "", "")
def install(prefix, dev, table="", **k):
    ROUTES.add((prefix, dev))
    return True, None, ""
N.run, N.net_route_install, N._net_guard_deps = run, install, lambda: DEPS
N.current_allowed = lambda cfg, iface, dump=None: {"w": "10.8.0.2/32"}
N._dev_ifindex = lambda d: TUN.get(d, 0)
DOWN = set()
N._dev_link_state = lambda d: "absent" if not TUN.get(d) or d in DOWN else "up"
N._wdtt_dir = lambda i: os.path.join(TMP, "wdtt-" + i)
N._csqtt_dir = lambda i: os.path.join(TMP, "csqtt-" + i)
N._wdtt_load, N._csqtt_load = (lambda: {}), (lambda: {})
for d in (N._csqtt_dir("csqtt0"), N._wdtt_dir("wdtt0")):
    os.mkdir(d)

def proc():
    le = lambda ip: "%02X%02X%02X%02X" % tuple(reversed([int(x) for x in ip.split(".")]))
    rows = [("wg0", "10.8.0.0/24"), ("csqtt0", "10.66.67.0/24")] + [(d, p) for p, d in sorted(ROUTES)]
    p = os.path.join(TMP, "route")
    with open(p, "w") as f:
        f.write("Iface\tDestination\tGateway\tFlags\tRefCnt\tUse\tMetric\tMask\tMTU\tWindow\tIRTT\n")
        for dev, pre in rows:
            n = ipaddress.ip_network(pre)
            f.write("%s\t%s\t00000000\t0001\t0\t0\t0\t%s\t0\t0\t0\n" % (dev, le(str(n.network_address)), le(str(n.netmask))))
    return p
_at = [0]
def holds(d, what):
    f = os.path.join(d, "networks.json")
    if what is None:
        os.path.exists(f) and os.remove(f)
        return
    with open(f, "w") as h:
        json.dump(what, h)
    _at[0] += 1
    os.utime(f, ns=(_at[0] * 10**9,) * 2)               # every write another time, whatever the clock's grain
def csqtt(**pw):
    return {"csqtt0": {"iface": "csqtt0", "listen": "0.0.0.0:1", "tun_addr": "10.66.67.1/24", "line": "2.5", "passwords": pw}}
def rec(*nets, **kw):
    return dict({"expires_at": 0, "vk_hash": "", "name": ""}, **({"nets": list(nets)} if nets else {}), **kw)
# the pass as main() has it: its own lines, cut out of the source, so an edit there is an edit here
_a = SRC.index("                _ncfg, _ndes, _nown = net_keyless_view(node_cfg, reply)")
_b = SRC.index("                wd = reconcile_wdtt(", _a)
TAKE = compile("if 1:\n" + SRC[_a:_b], "take", "exec")
def sync(reply, share=None):
    """→ (the body csqtt0's server gets, the signature a routing pass is opened by)"""
    reply = dict({"desired": {"wg0": [{"public_key": "w", "allowed_ips": "10.8.0.2/32"}]}, "net_share": share}, **reply)
    env = dict(vars(N), node_cfg=CFG, reply=reply)
    exec(TAKE, env)
    sig = json.dumps([N._NET["sig"], sorted(N._NET["refused"]), N._NET["keyless"]])
    res = {"changed": 0, "errors": []}
    kept = N.reconcile_net_routes(env["_ncfg"], env["_ndes"], res, _proc=proc())
    env.update(sig=sig, kept=kept, res=res)
    return env
def body(env, pw):
    b = json.loads(N._csqtt_desired_body(env["reply"]["csqtt"]["csqtt0"]))
    return next(p for p in b["passwords"] if p["password"] == pw)
def fresh():
    N._NET.update(refused={}, seen=set(), sig=[], kept=[], keyless=[])
    N._NET_HELD.clear(); N._NET_RAW.clear(); N._OP_BACKOFF.clear()
    ROUTES.clear(); RUN.clear(); TUN.clear(); TUN.update(csqtt0=7)
    for d in (N._csqtt_dir("csqtt0"), N._wdtt_dir("wdtt0")):
        holds(d, None)
HOME = "192.168.1.0/24"
on = lambda *nets, by="10.66.67.5": {"p": {"held": list(nets), "by": by}}
C = N._csqtt_dir("csqtt0")

print("[1] nothing to do")
fresh()
r = {"desired": {"wg0": []}}
cfg, des, own = N.net_keyless_view(CFG, r)
check("no such server: the same objects", cfg is CFG and des is r["desired"] and own == {})
sync({}); fresh()                                     # a process's first pass looks for an old table
e = sync({"csqtt": csqtt(p=rec())})
check("a server without networks: no peer, no signature, nothing run", e["_ndes"] == e["reply"]["desired"] and N._NET["keyless"] == [] and RUN == [], RUN)
check("…and no key in desired.json", "nets" not in body(e, "p"), body(e, "p"))
check("the node says it can", N.net_deps().get("keyless") == 1)

print("[2] held first, routed second")
fresh(); holds(C, {})
e = sync({"csqtt": csqtt(p=rec(HOME), q=rec())})
check("the server is told", body(e, "p").get("nets") == [HOME] and "nets" not in body(e, "q"), body(e, "p"))
check("not routed before it holds it", not ROUTES and e["kept"] == [], ROUTES)
s0 = e["sig"]
holds(C, on(HOME))
e = sync({"csqtt": csqtt(p=rec(HOME), q=rec())})
check("held: a routing pass is due", e["sig"] != s0)
check("held: routed into its tunnel", ROUTES == {(HOME, "csqtt0")} and e["kept"] == [(HOME, "csqtt0")], ROUTES)
s1 = e["sig"]; RUN.clear()
e = sync({"csqtt": csqtt(p=rec(HOME), q=rec())})
check("the next pass changes nothing", e["sig"] == s1 and RUN == [] and e["res"]["changed"] == 0, RUN)
check("other interfaces' clients are translated on it", list(N._net_snat_rules(e["_ncfg"], e["kept"]).values()) == [("csqtt0", HOME, "10.66.67.0/24")])
check("wg's own peers reach reconcile alone", "csqtt0" not in e["reply"]["desired"])

print("[3] refused, restricted")
fresh(); holds(C, on(HOME))
e = sync({"csqtt": csqtt(p=rec(HOME, "203.0.113.0/24"))})
check("the node's own network reaches no server, the other does", body(e, "p").get("nets") == [HOME], body(e, "p"))
check("…and is said, with why", N._NET["refused"].get("203.0.113.0/24", {}).get("why") == "node_lan", N._NET["refused"])
e = sync({"csqtt": csqtt(p=rec("203.0.113.0/24"))})
check("refused alone: no key at all", "nets" not in body(e, "p"), body(e, "p"))
fresh(); holds(C, on(HOME))
was = N._gtable_load
N._gtable_load = lambda *a: (CP([], 1, "", "nft says no"), {"map": "m", "chains": [], "sets": [], "lines": []}, False)
e = sync({"csqtt": csqtt(p=rec(HOME))}, share=[{"peer": "csqtt0:p", "from": [["wg0", "10.8.0.2/32", 0]]}])
check("a restriction that will not load: the server does not get the network", "nets" not in body(e, "p"), body(e, "p"))
N._gtable_load = was

print("[4] it goes")
for name, reply, held in (("the server let go", csqtt(p=rec(HOME)), {}), ("the password is blocked", csqtt(p=rec(HOME, is_deactivated=True)), on(HOME)),
                          ("the last network was taken away", csqtt(p=rec()), on(HOME)), ("the password is gone", csqtt(), on(HOME))):
    fresh(); holds(C, on(HOME)); sync({"csqtt": csqtt(p=rec(HOME))})
    assert ROUTES == {(HOME, "csqtt0")}
    s0 = json.dumps([N._NET["sig"], sorted(N._NET["refused"]), N._NET["keyless"]])
    holds(C, held); e = sync({"csqtt": reply})
    check(name + ": the route goes, by a pass of its own", not ROUTES and e["sig"] != s0, ROUTES)
fresh(); holds(C, on(HOME)); sync({"csqtt": csqtt(p=rec(HOME))})
N._csqtt_load = lambda: csqtt(p=rec(HOME))
e = sync({})
check("a reply that says nothing of csqtt: as last said", ROUTES == {(HOME, "csqtt0")}, ROUTES)
N._csqtt_load = lambda: {}

print("[5] the server begins anew, the router is away")
fresh(); holds(C, on(HOME)); s0 = sync({"csqtt": csqtt(p=rec(HOME))})["sig"]
holds(C, on(HOME, by=""))
e = sync({"csqtt": csqtt(p=rec(HOME))})
check("offline: no pass, and the route stays", e["sig"] == s0 and ROUTES == {(HOME, "csqtt0")}, ROUTES)
TUN.clear(); ROUTES.clear()
e = sync({"csqtt": csqtt(p=rec(HOME))})
check("no tunnel: nothing is tried, whatever the file says", not ROUTES and not e["res"]["errors"], e["res"])
TUN["csqtt0"] = 9
e = sync({"csqtt": csqtt(p=rec(HOME))})
check("a new tunnel: a pass is due, the route is back", e["sig"] != s0 and ROUTES == {(HOME, "csqtt0")}, ROUTES)

print("[6] a program that cannot")
fresh()
e = sync({"csqtt": csqtt(p=rec(HOME))})
check("no file: not routed, no error", not ROUTES and not e["res"]["errors"], ROUTES)
check("no file: no key in the snapshot", N._net_held_snap(C, "active", {"p": {}}) == {})
holds(C, {"p": {"held": [HOME], "by": ""}, "x": {"held": []}, "owner": {"held": [], "dev": "wg"}})
_hs = N._net_held_snap(C, "active", {"p": {}, "x": {}})
check("held: said, with who; a password the panel did not give stays on the node", _hs == {"nets": {"p": {"held": [HOME], "by": ""}}}, _hs)
check("…no record of the panel's: none is said", N._net_held_snap(C, "active", None) == {"nets": {}})
check("not running: not said", N._net_held_snap(C, "inactive", {"p": {}}) == {})
for bad in ([], {"p": 1}, {"p": {"held": "x"}}, {"p": {"held": [1, "x", "fd00::/64"]}}):
    holds(C, bad)
    check("nonsense is nobody's network: %s" % json.dumps(bad), not (N._net_held(C) or {}).get("p", {}).get("held"))
for what, stop in (("csqtt", N._csqtt_stop_one), ("wdtt", N._wdtt_stop_one)):
    d = getattr(N, "_%s_dir" % what)(what + "0"); order = []
    holds(d, {})
    N.host_sh = lambda c, **k: order.append(os.path.exists(d + "/networks.json")) or CP(c, 0, "", "")
    stop(what + "0")
    check(what + ": the file goes after the stop", order == [True] and not os.path.exists(d + "/networks.json"), order)

print("[7] qWDTT's two tunnels")
W = N._wdtt_dir("wdtt0")
def q(**pw):
    return {"wdtt": {"wdtt0": {"iface": "wdtt0", "listen": "0.0.0.0:56000", "wg_addr": "10.77.0.1/24", "fork": "qwdtt", "raw_port": "56010",
                              "raw_iface": "wdraw0", "raw_addr": "10.78.0.1/24", "passwords": pw}}}
assert N._wdtt_raw(q()["wdtt"]["wdtt0"]), "the fixture has no RAW listener"
fresh(); TUN.update(wdtt0=3, wdraw0=4); holds(W, {"p": {"held": [HOME], "dev": "wg"}})
e = sync(q(p=rec(HOME)))
check("on WireGuard", ROUTES == {(HOME, "wdtt0")}, ROUTES)
check("desired.json names it", json.loads(N._wdtt_desired_body(e["reply"]["wdtt"]["wdtt0"]["passwords"]))["passwords"]["p"]["nets"] == [HOME])
s0 = e["sig"]; holds(W, {"p": {"held": [HOME], "dev": "raw"}}); e = sync(q(p=rec(HOME)))
check("on RAW: one pass, one route", ROUTES == {(HOME, "wdraw0")} and e["sig"] != s0, ROUTES)
s0 = e["sig"]; holds(W, {"p": {"held": [HOME]}}); e = sync(q(p=rec(HOME)))
check("away: where it was last", ROUTES == {(HOME, "wdraw0")} and e["sig"] == s0, ROUTES)
check("a password without networks adds no key", "nets" not in N._wdtt_desired_body({"p": rec()}))

print("[8] the connection test")
fresh(); holds(C, on(HOME)); e = sync({"csqtt": csqtt(p=rec(HOME))})
req = {"id": "abcdefgh1", "iface": "csqtt0", "pubkey": "csqtt0:p", "addr": "192.168.1.10"}
ref, ctx = N.net_probe_check(e["_ncfg"], req, e["_ndes"])
check("asked from the node's own address there", ref is None and ctx["src"] == "10.66.67.1", (ref, ctx))
N._net_route_dev = lambda a, s: "csqtt0"
go = lambda env, got: N.net_probe_run(env["_ncfg"], ctx, _icmp=lambda a, s: got)["verdict"]
check("answered", go(e, ("answered", 5)) == "answered")
check("nobody answers", go(e, ("no_answer",)) == "no_answer")
holds(C, on(HOME, by="")); e = sync({"csqtt": csqtt(p=rec(HOME))})
check("nobody carries it: the gateway is offline", go(e, ("no_answer",)) == "gateway_offline")
holds(C, {}); e = sync({"csqtt": csqtt(p=rec(HOME))})
check("not held", go(e, ("no_answer",)) == "no_acl")
check("another password's network is not carried", N.net_probe_check(e["_ncfg"], dict(req, pubkey="csqtt0:q"), e["_ndes"])[0]["verdict"] == "not_carried")

print("[9] stopped, begun anew, not the record's address")
fresh(); holds(C, on(HOME)); DOWN.add("csqtt0")
e = sync({"csqtt": csqtt(p=rec(HOME))})
check("stopped in this pass: not routed, not refused, nothing to wait out", not ROUTES and not N._NET["refused"] and not N._OP_BACKOFF and not e["res"]["errors"], (N._NET["refused"], e["res"]))
DOWN.clear(); sync({"csqtt": csqtt(p=rec(HOME))})
check("…started: routed at once", ROUTES == {(HOME, "csqtt0")}, ROUTES)
fresh(); r = csqtt(p=rec()); r["csqtt0"]["tun_addr"] = "10.70.0.1/24"; ROUTES.add(("192.168.44.0/24", "csqtt0"))
sync({"csqtt": r}); dels = [a[3] for a in RUN if a[:3] == ["ip", "route", "del"]]
check("another server still runs in the tunnel: its own subnet stays, a network nobody wants goes", dels == ["192.168.44.0/24"], dels)
fresh(); s0 = sync({"csqtt": csqtt(p=rec()), "fwd": [{"port": 1}]})["sig"]; TUN["csqtt0"] = 8
check("a port's tunnel began anew: a pass is due", sync({"csqtt": csqtt(p=rec()), "fwd": [{"port": 1}]})["sig"] != s0)
fresh(); s0 = sync({"csqtt": csqtt(p=rec())})["sig"]; TUN["csqtt0"] = 8
check("…and none on a node without ports", sync({"csqtt": csqtt(p=rec())})["sig"] == s0)

print("[10] the restriction goes last")
was, LOADS = N._gtable_load, []
N._gtable_load = lambda swap, declare: (LOADS.append(1), (CP([], 0, "", ""), {"map": "nets_a", "chains": [], "sets": [], "lines": []}, False))[1]
who = [{"peer": "csqtt0:p", "from": [["wg0", "10.8.0.2/32", 0]]}]
fresh(); N._SHARE.update(probed=True, installed=False, declared=False, sig=None, plan=None, status=None); holds(C, on(HOME))
sync({"csqtt": csqtt(p=rec(HOME))}, share=who)
check("carried and restricted", ROUTES == {(HOME, "csqtt0")} and [x[0] for x in N._SHARE["plan"]] == ["csqtt0:p"], N._SHARE["plan"])
_in = []; _r = N.reconcile_net_routes
N.reconcile_net_routes = lambda *a, **k: (_in.append(list(N._SHARE["plan"] or [])), _r(*a, **k))[1]
sync({"csqtt": csqtt()}, share=[])
check("the device is gone: its rule stands while the route does", _in and [(x[0], x[1]) for x in _in[0]] == [("csqtt0:p", [HOME])] and not ROUTES, (_in, ROUTES))
check("…and is not named as one in force", N._SHARE["status"] == {"ok": True, "peers": []}, N._SHARE["status"])
sync({"csqtt": csqtt()}, share=[])
check("…and it goes in the next pass", not N._SHARE["plan"] and not N._SHARE["installed"], N._SHARE)
fresh(); N._SHARE.update(probed=True, installed=False, sig=None, plan=None); holds(C, on(HOME)); sync({"csqtt": csqtt(p=rec(HOME))}, share=who)
sync({"csqtt": csqtt(p=rec(HOME))}, share=[])
check("a restriction lifted from a device that stays goes at once", not N._SHARE["plan"], N._SHARE["plan"])
WIDE, PART = "192.168.0.0/16", "192.168.1.0/25"
who2 = [{"peer": "csqtt0:q", "from": [["wg0", "10.8.0.3/32", 0]]}]
for what, net, share, want in (("wider and restricted: its rule covers the route that is still there, no overlap in the table", WIDE, who2, [("csqtt0:q", [WIDE])]),
                               ("wider and open to all: the restriction stays until the route has gone", WIDE, [], [("csqtt0:p", [HOME])]),
                               ("narrower and restricted: the rest stays shut", PART, who2, [("csqtt0:p", ["192.168.1.128/25"]), ("csqtt0:q", [PART])])):
    fresh(); N._SHARE.update(probed=True, installed=False, declared=False, sig=None, plan=None, status=None); holds(C, on(HOME)); sync({"csqtt": csqtt(p=rec(HOME))}, share=who)
    del _in[:]; holds(C, {"q": {"held": [net], "by": "10.66.67.6"}}); sync({"csqtt": csqtt(q=rec(net))}, share=share)
    check("a network of another device takes its place, " + what, _in and [(x[0], x[1]) for x in _in[0]] == want, _in)
# the same, and the pass ends before the routes: the old one stands, and so does the rest of its rule, in the next pass too
fresh(); N._SHARE.update(probed=True, installed=False, declared=False, sig=None, plan=None, status=None); holds(C, on(HOME)); sync({"csqtt": csqtt(p=rec(HOME))}, share=who)
N.reconcile_net_routes = lambda *a, **k: None
holds(C, {"q": {"held": [PART], "by": "10.66.67.6"}}); _seen = []
for _ in range(3):
    sync({"csqtt": csqtt(q=rec(PART))}, share=who2); _seen.append([(x[0], x[1]) for x in N._SHARE["plan"] or []])
check("the route is still there: the rest stays shut, pass after pass", _seen == [[("csqtt0:p", ["192.168.1.128/25"]), ("csqtt0:q", [PART])]] * 3, _seen)
N._gtable_load, N.reconcile_net_routes = was, _r

print("\n%d FAIL" % len(FAILS), FAILS or "")
sys.exit(bool(FAILS))
