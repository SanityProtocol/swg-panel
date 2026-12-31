#!/usr/bin/env python3
"""Self-test for the panel's half of the networks behind a csqtt or WDTT device (docs/NETWORKS-KEYLESS-1814-DESIGN.md §7).

  [1] which servers can: the server's own word (`nets` in its row), then the node's, then the kind; every refusal has its reason.
  [2] the plan: the same rules as for wg/awg, the tunnel devices and the name the node knows the device by; a keyed deployment first.
  [3] the reply: the networks stand beside the password, only of a device that is on; a fleet without them gets what it got.
  [4] what counts a device's addresses counts its networks: limits, sharing, device access, the connection test.
  [5] the save door: refused where no update helps, and where another node's tunnel holds the subnet; saved where one does.
  [6] the Networks window: what the server says of the router.

Run: python3 tests/networks_keyless_panel_selftest.py     (0 = pass)
     --perturb old     an old node is sent networks            → RED on [1]
     --perturb blocked a cut-off device keeps them             → RED on [3]
     --perturb limits  a limit counts the device's own address → RED on [4]
     --perturb raw     a share forgets the RAW tunnel          → RED on [4]
     --perturb fleet   another node's subnet is taken          → RED on [5]
     --perturb first   age alone decides between WireGuard and csqtt / WDTT → RED on [2]
     --perturb door    a server that waits for an update takes a network over → RED on [5]
     --perturb updated a new connection is judged by today's servers alone → RED on [5]
     --perturb idle    a router that moves nothing is offline  → RED on [6]
     --perturb gwrow   a csqtt device gets a WireGuard one's row, and with it the note on its router's NAT → RED on [6]
"""
import importlib.machinery, importlib.util, json, os, sys, tempfile, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PANEL = os.environ.get("SWG_PANEL") or os.path.join(ROOT, "swg-panel-server")
FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)) if detail and not cond else ""))
    cond or FAILS.append(name)

PLANTS = {
    "old": ('    if not (isinstance(nd, dict) and nd.get("keyless")):\n        return "node_keyless_old", ""\n', ""),
    "blocked": ("                if rec is not None and not rec.get(\"is_deactivated\"):", "                if rec is not None:"),
    "limits": ('                            pairs[dev] += ent["nets"]', "                            pass"),
    "raw": ('"devs": [ifn] + ([raw] if raw else [])', '"devs": [ifn]'),
    "gwrow": ('            entry["server"] = srv\n        else:\n', '            entry["server"] = srv\n        if True:\n'),
    "first": ('provs.append(((_is_self_contained_target(tg), stored_int(', 'provs.append(((False, stored_int('),
    "door": ('            if why and why not in _NETWORK_NOT_A_VERDICT:\n', '            if why in _NETWORK_NOT_A_VERDICT:\n                continue\n            if why:\n'),
    "updated": ('    for upd in (False, True):', '    for upd in (False,):'),
    "idle": ('bool(pe.get("online") or h.get("by") or h.get("dev"))', 'bool(pe.get("online"))'),
    "fleet": ("    for pre in out if targets else ():\n        hit =", "    for pre in ():\n        hit ="),
}
TMP = tempfile.mkdtemp(prefix="netkeylessp-")
_p = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
if _p:
    _s = open(PANEL, encoding="utf-8").read()
    assert _s.count(PLANTS[_p][0]) == 1, "perturbation anchor missing — this run would FALSE-PASS"
    PANEL = os.path.join(TMP, "swg-panel-server")
    open(PANEL, "w", encoding="utf-8").write(_s.replace(*PLANTS[_p]))
_l = importlib.machinery.SourceFileLoader("swgpanel", PANEL)
P = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgpanel", _l))
try:
    _l.exec_module(P)
except SystemExit:
    pass

HOME, NOW = "192.168.1.0/24", int(time.time())
CT = {"node": "n1", "iface": "csqtt0", "type": "csqtt"}
QT = {"node": "n1", "iface": "wdtt0", "type": "wdtt"}
WT = {"node": "n1", "iface": "wg0", "ip": "10.8.0.9", "type": "wg"}
def csqtt(**kw):
    return dict({"iface": "csqtt0", "line": "2.5", "fork": "csqtt", "version": "2.6.1", "active": "active", "tun_addr": "10.66.67.1/24",
                 "passwords": {"cpw": {"ip": "10.66.67.5", "online": True}}, "nets": {}}, **kw)
def wdtt(**kw):
    return dict({"iface": "wdtt0", "raw_iface": "wdraw0", "fork": "qwdtt", "version": "9.9.9", "active": "active", "wg_addr": "10.77.0.1/24",
                 "passwords": {"qpw": {"ip": "10.77.0.5", "raw_ip": "10.78.0.5", "online": True}}, "nets": {}}, **kw)
def snap(c=None, w=None, deps=None):
    return {"node_ips": ["203.0.113.5"], "interfaces": {"wg0": {"meta": {"subnet": "10.8.0.0/24", "address": "10.8.0.1/24"}, "peers": []}},
            "net_deps": dict({"panel": "198.51.100.10", "resolvers": ["198.51.100.53"], "resolvers_known": True, "share": 1, "keyless": 1}, **(deps or {})),
            "csqtt": [c or csqtt()], "wdtt": [w or wdtt()]}
def roster(**kw):
    r = {"users": {"anna": {"id": "anna", "name": "Anna"}, "boris": {"id": "boris", "name": "Boris"}}, "peers": {
        "rc": {"id": "rc", "user_id": "anna", "csqtt_password": "cpw", "targets": [CT], "routes": [HOME], "created_at": 1},
        "rq": {"id": "rq", "user_id": "boris", "wdtt_password": "qpw", "targets": [QT], "routes": ["192.168.7.0/24"], "created_at": 2},
        "ph": {"id": "ph", "user_id": "anna", "pubkey": "K" * 43 + "=", "targets": [dict(WT, ip="10.8.0.3")], "created_at": 3}}}
    for k, v in kw.items():
        r["peers"][k].update(v)
    return r
NODES = {"n1": {"name": "one", "csqtt": {"csqtt0": {"line": "2.5", "listen": "0.0.0.0:46000", "tun_addr": "10.66.67.1/24"}},
                "wdtt": {"wdtt0": {"fork": "qwdtt", "listen": "0.0.0.0:56000", "wg_port": 56001, "wg_addr": "10.77.0.1/24", "raw_port": 56003,
                                   "raw_iface": "wdraw0", "raw_addr": "10.78.0.1/24"}}},
         "n2": {"name": "two", "csqtt": {"csqtt0": {"line": "2.5", "listen": "0.0.0.0:46000", "tun_addr": "10.99.0.1/24"}}}}

print("[1] which servers can")
no = lambda c: {k: v for k, v in c.items() if k != "nets"}
for what, t, s, want in (
        ("a server that says so", CT, snap(), None), ("it has none: still can", CT, snap(csqtt(nets={})), None),
        ("an older csqtt", CT, snap(no(csqtt(version="2.6.0"))), ("server_too_old", "2.6.0")),
        ("one that does not run: nothing is held against it", CT, snap(no(csqtt(active="failed"))), None),
        ("one the node has not reported", dict(CT, iface="csqtt9"), snap(), None),
        ("MRTT", CT, snap(no(csqtt(line="mrtt", version="2.7"))), ("self_contained", "mrtt")),
        ("MRTT that has learnt it", CT, snap(csqtt(line="mrtt", version="2.8")), None),
        ("amurcanov", QT, snap(w=no(wdtt(fork="amurcanov"))), ("self_contained", "amurcanov")),
        ("an older qWDTT", QT, snap(w=no(wdtt())), ("server_too_old", "9.9.9")),
        ("an older node", CT, snap(deps={"keyless": 0}), ("node_keyless_old", "")),
        ("an older node and an unreported server", dict(CT, iface="csqtt9"), snap(deps={"keyless": 0}), ("node_keyless_old", ""))):
    got = P.network_subnet_refusal(HOME, s, t)
    check(what, got == (want or (None, "")), got)
check("the subnet's own fault is said first", P.network_subnet_refusal("10.8.0.0/24", snap(no(csqtt())), CT)[0] == "iface_subnet")

print("[2] the plan")
pl = P.node_networks(roster(), "n1", snap())
check("csqtt: its tunnel, its name on the node", pl["carry"].get("rc") == {"iface": "csqtt0", "devs": ["csqtt0"], "pk": "csqtt0:cpw", "pw": "cpw", "nets": [HOME]}, pl)
check("qWDTT: both tunnels", (pl["carry"].get("rq") or {}).get("devs") == ["wdtt0", "wdraw0"], pl)
pl = P.node_networks(roster(rq={"routes": [HOME]}), "n1", snap())
check("two devices, one network: the older has it", "rq" not in pl["carry"] and pl["inert"]["rq"][HOME]["why"] == "taken", pl)
pl = P.node_networks(roster(rc={"created_at": 9, "id": "zz"}, rq={"routes": [HOME]}), "n1", snap())
check("…by age, not by id", "rq" in pl["carry"] and "zz" not in pl["carry"], pl)
for what, s in (("carries", snap()), ("waits for an update", snap(no(csqtt()))), ("is stopped", snap(no(csqtt(active="inactive", stopped=True))))):
    pl = P.node_networks(roster(ph={"routes": [HOME]}), "n1", s)
    check("a WireGuard device keeps its network, though an older csqtt one lists it and its server " + what,
          pl["carry"].get("ph", {}).get("nets") == [HOME] and "rc" not in pl["carry"], pl)
pl = P.node_networks(roster(rc={"targets": [QT, CT], "wdtt_password": "x"}), "n1", snap(w=no(wdtt())))
check("one server waits for an update, the other can: the other", pl["carry"].get("rc", {}).get("iface") == "csqtt0", pl)
pl = P.node_networks(roster(rc={"targets": [CT, WT], "pubkey": "R" * 43 + "="}), "n1", snap())
check("a keyed deployment carries before a keyless one", pl["carry"]["rc"]["iface"] == "wg0" and pl["carry"]["rc"]["pk"][0] == "R" and "pw" not in pl["carry"]["rc"], pl)
am = snap(w=no(wdtt(fork="amurcanov")))
pl = P.node_networks(roster(rc={"targets": [QT, CT], "wdtt_password": "x"}), "n1", am)
check("the first whose server can", pl["carry"].get("rc", {}).get("iface") == "csqtt0", pl)

print("[3] the reply")
def reply(r, s, nodes=NODES):
    w, c = P._wdtt_reply(r, nodes, "n1", "", "n1", s), P._csqtt_reply(r, nodes, "n1", "", s, "n1", {"n1": s})
    P.keyless_networks_give(P.node_networks(r, "n1", s)["carry"], w, c)
    return w, c
w, c = reply(roster(), snap())
check("beside the password", c["csqtt0"]["passwords"]["cpw"].get("nets") == [HOME] and w["wdtt0"]["passwords"]["qpw"].get("nets") == ["192.168.7.0/24"], (w, c))
for what, kw in (("blocked", {"disabled": True}), ("expired", {"expiry": NOW - 5}), ("without networks", {"routes": []})):
    _w, c = reply(roster(rc=kw), snap())
    check(what + ": none", "nets" not in c["csqtt0"]["passwords"]["cpw"], c)
r = roster(); r["users"]["anna"]["disabled"] = True
check("its user blocked: none", "nets" not in reply(r, snap())[1]["csqtt0"]["passwords"]["cpw"])
rec = {"is_deactivated": True}
P.keyless_networks_give({"rc": {"iface": "csqtt0", "pw": "cpw", "nets": [HOME]}}, {}, {"csqtt0": {"passwords": {"cpw": rec}}})
check("over its volume: none", "nets" not in rec, rec)
check("an old node is told nothing", "nets" not in reply(roster(), snap(deps={"keyless": 0}))[1]["csqtt0"]["passwords"]["cpw"])
bare = roster(rc={"routes": []}, rq={"routes": []})
check("no networks: the reply is byte for byte what it was", json.dumps(reply(bare, snap())) == json.dumps(
    (P._wdtt_reply(bare, NODES, "n1", "", "n1", snap()), P._csqtt_reply(bare, NODES, "n1", "", snap(), "n1", {"n1": snap()}))))

print("[4] what counts a device's addresses")
P.keyless_share_capable = lambda *a: True
lim = P.limits_for_node(roster(rc={"limits": {"d": 10}}), "n1", {}, snap())
check("a speed limit counts the home with the router", [x[:2] for x in lim] == [["csqtt0", ["10.66.67.5/32", HOME]]], lim)
R4 = roster(rc={"share": {"users": {}}}, rq={"share": {"users": {"anna": 0}}})
s4 = snap(); ca = P.node_networks(R4, "n1", s4)["carry"]
sh = {x["peer"]: x["from"] for x in P.net_share_for_node(R4, "n1", ca, s4)}
check("a restricted network is named as the node knows its device", sorted(sh) == ["csqtt0:cpw", "wdtt0:qpw"], sh)
src = {(x[0], x[1]) for x in sh["wdtt0:qpw"]}
check("who may enter: the owner's networks by both tunnels, the guest's phone and home", {("wdtt0", "192.168.7.0/24"), ("wdraw0", "192.168.7.0/24"),
      ("wg0", "10.8.0.3/32"), ("csqtt0", HOME)} <= src, src)
src = {(x[0], x[1]) for x in sh["csqtt0:cpw"]}
check("…and nobody else", not any(x[0] in ("wdtt0", "wdraw0") for x in src), src)
why, d = P.net_probe_refusal(roster(), "rc", "n1", "192.168.1.10", None, snap(), 1, 60)
check("the connection test goes by the same name", why is None and d == {"iface": "csqtt0", "pubkey": "csqtt0:cpw", "prefix": HOME}, (why, d))

print("[5] the save door")
fleet = P._fleet_user_networks({"node_snaps": {"n1": snap()}}, NODES)
def door(routes, s=None, p="rc", **kw):
    r = roster(**{p: dict(kw, routes=kw.pop("stored", []))})
    return P.network_routes_clean(r, r["peers"][p], routes, {"n1": s or snap()}, fleet)[1]
check("saved", door(["10.44.0.0/24"]) == [], door(["10.44.0.0/24"]))
check("an old server, an old node: saved, and waits", door(["10.44.0.0/24"], snap(no(csqtt()))) == [] and door(["10.44.0.0/24"], snap(deps={"keyless": 0})) == [])
x = door(["10.44.0.0/24"], snap(no(csqtt(line="mrtt"))))
check("MRTT: refused, by name", [(q["why"], q["addr"]) for q in x] == [("self_contained", "mrtt")], x)
x = door(["10.99.0.0/24"])
check("another node's tunnel: refused, naming the node", [(q["why"], q["node"], q["addr"]) for q in x] == [("fleet_subnet", "n2", "10.99.0.0/24")], x)
check("…but not one stored before", door(["10.99.0.0/24"], stored=["10.99.0.0/24"]) == [])
check("this node's own: as before", [q["why"] for q in door(["10.66.67.0/24"])] == ["iface_subnet"], door(["10.66.67.0/24"]))

for what, s in (("can", snap(w=no(wdtt()))), ("waits for an update", snap(no(csqtt()), no(wdtt())))):
    r = roster(rc={"routes": []}, ph={"routes": [HOME]})
    x = P.network_routes_clean(r, r["peers"]["rc"], [HOME], {"n1": s}, fleet)[1]
    check("a network another device carries: refused, whether this one's server %s or not" % what, [q["why"] for q in x] == ["taken"], x)
took = lambda s, r, pid, t: [(q["prefix"], q["by"]) for q in P.network_takeover(r, pid, r["peers"][pid], [t], "n1", {"n1": s})]
r = roster(rc={"targets": [dict(CT, node="n2")]}, rq={"routes": [HOME]})
check("a new connection would take it over: said", took(snap(), r, "rc", CT) == [(HOME, "rq")], took(snap(), r, "rc", CT))
check("…also where it would only once its server is updated", took(snap(no(csqtt())), r, "rc", CT) == [(HOME, "rq")], took(snap(no(csqtt())), r, "rc", CT))
r = roster(rc={"targets": [dict(CT, node="n2")]}, ph={"routes": [HOME]})
check("…never from a WireGuard device", took(snap(), r, "rc", CT) == [] and took(snap(no(csqtt())), r, "rc", CT) == [])

print("[6] the Networks window")
def rep(s, **kw):
    return P.network_report(roster(rc=kw), "rc", {"n1": s})["targets"][0]
t = rep(snap(csqtt(nets={"cpw": {"held": [HOME], "by": "10.66.67.5"}}), deps={"carried": 1}) | {"net_carried": [HOME]})
check("carried, and by whom", t["networks"][0]["state"] == "active" and t["server"]["can"] and t["server"]["by"] == "10.66.67.5" and t["server"]["online"], t)
check("the far side's subnet and address", (t["subnet"], t["address"]) == ("10.66.67.0/24", "10.66.67.5") and "gateway" not in t, t)
t = rep(snap(csqtt(nets={"cpw": {"held": [HOME], "by": ""}})))
check("held, and no router: said", t["server"]["by"] == "" and t["address"] == "10.66.67.5", t["server"])
idle = {"cpw": {"ip": "10.66.67.5", "online": False}}
t = rep(snap(csqtt(passwords=idle, nets={"cpw": {"held": [HOME], "by": "10.66.67.5"}})))
check("a router nobody uses is there all the same", t["server"]["online"] and not t["server"]["off"], t["server"])
check("a server that is stopped: said", rep(snap(no(csqtt(active="inactive", stopped=True))))["server"]["off"])
t = P._keyless_addr({"csqtt_password": "cpw"}, CT, snap(csqtt(passwords={"cpw": {"ip": "10.66.67.5'; reboot; '"}})))
check("an address that is none goes into no command", t == ("", "no_addr"), t)
check("ildarmaga with RAW: its limit is said, qWDTT has none", [P._net_server({"wdtt_password": "qpw"}, QT, snap(w=wdtt(fork=f))).get("raw_out") for f in ("ildarmaga", "qwdtt")] == [True, None])
t = rep(snap(no(csqtt(version="2.6.0"))))
check("an old server: not carried, why and which", t["networks"][0] == {"prefix": HOME, "state": "inert", "why": "server_too_old", "addr": "2.6.0"} and not t["server"]["can"], t)
check("no password reaches the browser", "cpw" not in json.dumps(t) and "cpw" not in json.dumps(rep(snap())), t)
t = rep(snap() | {"net_share": {"ok": True, "peers": ["csqtt0:cpw", "wdtt0:qpw"]}}, share={"users": {}})
check("…nor in what the node says of a restricted one", t["share"]["node"] == {"ok": True} and "pw" not in json.dumps(t), t["share"])

print("\n%d FAIL" % len(FAILS), FAILS or "")
sys.exit(bool(FAILS))
