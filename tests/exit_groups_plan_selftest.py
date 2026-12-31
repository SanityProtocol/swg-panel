#!/usr/bin/env python3
"""Self-test for EXIT GROUPS, the panel's half (1.8.14 card 11; docs/EXIT-GROUPS-1814-DESIGN.md).

  [1] the stored reference: the node beside a group is derived, an older tab's save keeps the group, a gone group is a plain forward
  [2] the group's own door: names, members, a delete in use refused, a removed node leaves the lists
  [3] the entry's plan: one table, today's entries, the list beside them, every leg open
  [4] every member gets the whole far side beforehand, and one record for the probe
  [5] a member whose addresses overlap any subnet of the group is left out whole; a member without a link is not planned
  [6] no member at all: Block, or this node's default exit, or its own address
  [7] «as if there were no group» on a node with a default exit
  [8] a default list naming a group, for traffic cascaded in
  [9] the relay: any member's link, one instance named by the group
  [10] on-demand links to every member; the failover node follows; a transfer leaves a plain forward
  [11] what is said: the switch as an event, the card's line
  [12] a fleet without a group in use: the plan it always had
  [14] «as if there were no group» where the default list ends in another server or another group: that comes next
  [13] evenly: a table of its own for each member, after all the others; nothing changes at the members; what is said

Run: python3 tests/exit_groups_plan_selftest.py   (0 = pass)      --plant <name>: one regression, must be caught.
"""
import copy, importlib.machinery, importlib.util, json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.environ.get("SWG_PANEL_SERVER") or os.path.join(HERE, "..", "swg-panel-server")
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else ""
# name: (anchor, replacement, words of a check that must fail)
PLANTS = {
    "oldtab": ('        want = (stored or {}).get("group") if stored and node == stored.get("node") else ""', '        want = ""', "an older tab"),
    "oldpage": (' or (_rv < 4 and r.get("group")))', ')', "may not save over a list"),
    "olddflt": ('elif _routing_v(body) < 4 and any(', 'elif False and any(', "default list the same"),
    "olderpanel": ('        if h.get("egress_mode") != "forward" or (h[gk] in groups and', '        if (False and', "under an older panel"),
    "foltouch": ('        if gk != "egress_group" or (nodes[nid] or {}).get("failover_of"):', '        if gk != "egress_group":', "waits for its primary"),
    "usescopy": ('if h[gk] == gid and not nodes[n].get("failover_of")}', 'if h[gk] == gid}', "no place to choose"),
    "reserve": ('"follow" if g.startswith("then:") else "group", g)', '"follow" if g.startswith("then:") else "forward", g)', "words of its own"),
    "pinleft": (' if (nid, S, Q) in _plain_to else \\\n', ' if True else \\\n', "older rule to a member"),
    "thennode": ('        if not ca or ca.get("action") != "exit":', '        if not ca or ca.get("action") != "exit" or not _gid(ca):', "ends in another server"),
    "thenclash": ('"follow" if g.startswith("then:") else "group", g)', '"group", g)', "the group is not blamed"),
    "thenquiet": ('                _clashes(nid, _nm, S, Q, "follow" if g.startswith("then:") else "group", g)', '                g.startswith("then:") and _bad or _clashes(nid, _nm, S, Q, "group", g)', "the card says so"),
    "thenuses": ('        grp_use.setdefault((nid, g), {}).update({S: name} if S else {})\n', '        for x in (g, _grp_then(nid, g)):\n            x and grp_use.setdefault((nid, x), {}).update({S: name} if S else {})\n', "takes no server from it"),
    "thentakes": ('            if _bad:\n                continue\n        if grp_on', '        if grp_on', "is not sent where it cannot come back"),
    "thenfirst": ('    for nid, _g in _direct:\n        grp_on[(nid, _g)] = _grp_fit(nid, _g, grp_use[(nid, _g)])\n', '    for nid, _g in _direct:\n        grp_on[(nid, _g)] = _grp_fit(nid, _g, grp_use[(nid, _g)])\n        _n = _grp_then(nid, _g)\n        if _n and (nid, _n) not in grp_use:\n            grp_on.setdefault((nid, _n), _grp_fit(nid, _n, grp_use[(nid, _g)]))\n', "another server's clients"),
    "thenaddr": ('            _late.append((nid, grp_next(nid, g), S, g))', '            grp_far(nid, grp_next(nid, g), S, g)', "an address nobody uses"),
    "thenaddrown": ('            arrival_default(Q, S, *slot(Q)["_exit_seen"][k], use', '            arrival_default(Q, S, pin, "", use', "counts as used by what follows"),
    "thenidle": ('        return not (lead in seen and seen[lead][0]) and (', '        return (', "no alarm about a server that only stands by"),
    "thensays": (' or n in groups and seen.get(n, ("?",))[0] == "" and group_blocks(groups[n], rec) else "own"', ' else "own"', "what the card says is what happens"),
    "thensaysfirst": ('n in groups and seen.get(n, ("?",))[0] == "" and', 'n in groups and', "while that one carries"),
    "thensaysplan": ('"block" if group_blocks(groups[grp_end(nid, g)], nodes.get(nid)) else "own", grp_next', '"block" if group_blocks(groups[g], nodes.get(nid)) else "own", grp_next', "cannot take this network"),
    "thenfit": ('_set = {k for k in _direct if grp_use[k] or k[0] in _to}', '_set = set(_direct)', "followed by its servers that fit"),
    "thenarrive": ('if grp_use[k] or k[0] in _to}', 'if grp_use[k]}', "keeps them all"),
    "thengroup": ('            return _gid(ca) if _gid(ca) != g else ""', '            return ""', "ends in another group"),
    "thenself": ('            return _gid(ca) if _gid(ca) != g else ""', '            return _gid(ca)', "ends in the group itself"),
    "thenfar": ('        if grp_next(nid, g):\n            _late', '        if False:\n            _late', "it has the whole far side"),
    "thenpin": (' if g == "then:" + Q else ""', ' if False else ""', "the list's own address"),
    "thenown": ('or grp_next(nid, g) else own_exit(nid, S)', 'else own_exit(nid, S)', "nothing by this server's own way"),
    "thenhere": ('        return g if grp_on.get((nid, g)) else grp_next(nid, g)\n', '        return g if grp_on.get((nid, g)) else ""\n', "no server of the group fits"),
    "thenend": ('        return n if n and not n.startswith("then:") and not grp_next(nid, g) else g', '        return g', "its own answer is the group's"),
    "pinprobe": ('and r.get("node") == Q and not _gid(r) and', 'and', "nor to the probe"),
    "noshut": ('                    if _free:\n', '                    if False:\n', "stays shut across a reboot"),
    "shutnumber": ('if t not in _used), 0)', 'if True), 0)', "under a number that no server"),
    "unusable": ('                    slot(nid).setdefault("_grpnone", []).append(_g)', '                    pass', "names the group for the card"),
    "ownblock": (' or (default_catch_all(rec) or {}).get("action") == "block"', '', "ends in Block"),
    "bandfull": ('            if _on and len(_srt) <= SWG_RT_MAX - SWG_RT_BASE:', '            if _on:', "no number left for the group"),
    "idleexit": ('(r is None or (not r[0] if', '(True or (not r[0] if', "idle while a member carries"),
    "idlesaid": ('(str(_e.get("subnet") or ""), str(_e.get("dev") or "")) in idle_dx', 'False', "no news then"),
    "memberexit": ('nid in (r[2] or [r[0]])', 'False', "while that member carries"),
    "firstgiven": ('group_members(groups[g], nodes, nid) if m in ok]', 'group_members(groups[g], nodes, nid)]\n        ok = {**dict.fromkeys(ms), **ok}', "the first this node was given"),
    "worked": ('and not all(m in works for m in off)', '', "being worked on"),
    "ownchange": (' or any(was.get(m) is not v and (m in was or not v) for m, v in now_.items())', ' or True', "change of the list"),
    "bandend": ('{p: SWG_RT_MAX - i for i, p in enumerate(grp_tab[nid])}', '{p: SWG_RT_BASE + len(_srt) + i for i, p in enumerate(grp_tab[nid])}', "end of the band"),
    "grporder": ('        for _g in groups:                                     #', '        for _g in sorted(groups):                             #', "no number of the first"),
    "derive": ('        if h.get(nk) != first:', '        if False:', "follows the list's new first"),
    "inuse": ('            _u = group_uses(nodes, _gid)', '            _u = []', "in use is refused"),
    "dropnode": ('nodes=[x for x in g["nodes"] if x != nid]', 'nodes=list(g["nodes"])', "leaves the list"),
    "prune": ('if (gone and gone in live) or ov.get("egress_group"):', 'if gone and gone in live:', "keeps its own answer"),
    "farside": ('for Q, _dn, dev_p, base_p in grp_on[(nid, g)]:\n', 'for Q, _dn, dev_p, base_p in grp_on[(nid, g)][:1]:\n', "every member has S's return route"),
    "probe": ('                hop2(nid, Q, dev_p, lk, _far_t(nid, Q), ("m", nid, g, lead))\n', '                pass\n', "record for the probe"),
    "clash": ('            if not _bad:\n                on.append', '            if True:\n                on.append', "left out whole"),
    "noneblock": ('            return ("block",)\n        _r', '            return ("direct",)\n        _r', "Block stops it"),
    "own": ('**({"own": _own["table"]} if _own else {})', '**({})', "names its table"),
    "arrlegs": ('for m in ms)\n                        dxo.extend(', 'for m in ms[:1])\n                        dxo.extend(', "masqueraded down each"),
    "relayany": ('for p in e.get("vias") or [e["via"]] if p in on), None)', 'for p in [e["via"]] if p in on), None)', "ANY member"),
    "relayname": ('                _pr = lg.get("grp") or lg["peer"]', '                _pr = lg["peer"]', "named by the group"),
    "mesh": ('            want(nid, m)\n    for nid, n in nodes.items():', '            pass\n    for nid, n in nodes.items():', "wants every member"),
    "follow": ('                "egress_mode", "egress_node", "egress_group", "exit_id", "routing", "routing_exit_ips")\nFO_IF_FWD',
               '                "egress_mode", "egress_node", "exit_id", "routing", "routing_exit_ips")\nFO_IF_FWD', "failover node follows"),
    "strip": ('    group_derive({"": clean}, {})', '    pass', "transfer"),
    "tableorder": ('                _srt.append("grp:" + _g)', '                _srt.insert(0, "grp:" + _g)', "keep their numbers"),
    "samet": ('        return t[Q] if Q in t and Q not in grp_tab.get(nid, ()) else', '        return', "one record"),
    "sprtable": ('_alone |= {m[0] for m in _on}', 'pass', "a table of its own"),
    "sprfar": ('if Q in t and Q not in grp_tab.get(nid, ()) else', 'if Q in t else', "nothing changes at the members"),
    "fastissue": ('groups[g].get("mode") != "fastest" and via not in ms', 'via not in ms', "no first node"),
    "sprevent": ('by = lambda r: r[2] if r[2] is not None else ', 'by = lambda r: ', "who works now"),
    "sprissue": ('((on is not None or groups[g]', '((groups[g]', "who is out of an even"),
    "madeanew": ('                ov["egress_mode"] = "exit"; ov["exit_id"] = _xid\n                ov.pop("egress_group", None)\n', '                ov["egress_mode"] = "exit"; ov["exit_id"] = _xid\n', "leaves the group"),
    "preview": ('            "exit_groups": sorted({str(', '            "exit_groups": [] and sorted({str(', "names the groups that stay"),
    "wire": ('**({"groups": my_plan["groups"]} if my_plan.get("groups") else {}),', '', "reaches the node"),
    "shutwire": ('**({"shut": my_plan["shut"]} if my_plan.get("shut") else {})', '', "names reaches the node"),
}
src = open(PANEL, encoding="utf-8").read()
if PLANT:
    a, b, _w = PLANTS[PLANT]
    assert src.count(a) == 1, "plant anchor missing or not unique — this run would FALSE-PASS: %r" % a[:80]
    src = src.replace(a, b, 1)
TMP = tempfile.mkdtemp(prefix="grp-plan-")
open(os.path.join(TMP, "panel.py"), "w", encoding="utf-8").write(src)
_l = importlib.machinery.SourceFileLoader("swgpanel_grp", os.path.join(TMP, "panel.py"))
P = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgpanel_grp", _l))
try:
    _l.exec_module(P)
except SystemExit:
    pass

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:500]) if not cond and detail != "" else ""))
    if not cond:
        FAILS.append(name)


CAP = {"mode": "kernel", "src": 1, "arr": 1, "grp": 1}
S1, S2, S9 = "10.8.0.0/24", "10.28.0.0/24", "10.38.0.0/24"
IDS = ("e", "a", "b", "c")
LINK = {(x, y): "10.255.%d.%d" % (min(i, j) * 10 + max(i, j), int(i > j)) for i, x in enumerate(IDS) for j, y in enumerate(IDS) if i != j}
def snaps(**sub):
    s = {"e": {"interfaces": {"wg0": {"meta": {"subnet": S1}}, "wg1": {"meta": {"subnet": S2}}, "wg9": {"meta": {"subnet": S9}}}}}
    for i, n in enumerate(IDS[1:]):
        s[n] = {"interfaces": {"wg0": {"meta": {"subnet": sub.get(n) or "10.%d.0.0/24" % (60 + i)}}}}
    return {n: dict(v, smartroute=CAP, wan_iface="eth0", ether_ifaces=["eth0"]) for n, v in s.items()}
W = {"id": "eeee0009", "label": "W", "device": "wgw0", "enabled": True, "producer": "adopted", "killswitch": False}
G = {"id": "g1", "name": "Europe", "mode": "order", "nodes": ["a", "b", "c"], "none": "block"}
def R(**kw):
    return dict({"enabled": True, "category": "custom", "targets": "203.0.113.80/32", "action": "exit"}, **kw)
def rules(*rs, nid="e", groups=None, prev=(), scope=False):
    cl, err, _d = P._validate_routing(list(rs), fleet(), nid, (), snap={}, prev=list(prev), node_scope=scope, groups=groups or {"g1": G})
    assert err is None, err
    return cl
def fleet(wg0=None, wg1=None, no=(), **kw):
    ns = {n: {"name": n + "-1", "routing_mode": "kernel", "ifaces": {"wg0": {"egress_mode": "direct", "wan_iface": "eth0"}},
              "links": {m: {"iface": "swg_" + m, "peer_address": LINK[(m, n)]} for m in IDS if m != n and (n, m) not in no and (m, n) not in no}} for n in IDS}
    ns["e"]["ifaces"] = {"wg0": copy.deepcopy(wg0 or {}), "wg1": copy.deepcopy(wg1 or {}), "wg9": {"egress_mode": "direct", "wan_iface": "eth0"}}
    for k, v in kw.items():
        ns[k].update(v)
    return ns
FW = {"egress_mode": "forward", "egress_node": "a", "egress_group": "g1"}
def cas(nodes, sn=None, g=None, **kw):
    return P.cascade_plan(nodes, sn or snaps(), groups={"g1": G} if g is None else g, **kw)
def ex(pl, n, subnet):
    return [r for r in (pl.get(n) or {}).get("exit") or [] if r["subnet"] == subnet]

print("[1] the stored reference")
r = rules(R(group="g1", node="zzz"))[0]
check("the node beside a rule's group is derived, never taken from the request", r["group"] == "g1" and r["node"] == "a", r)
check("…and skips the node itself", rules(R(group="g1"), nid="a")[0]["node"] == "b")
check("a rule that names no group has none, also beside the same targets to the group", "group" not in rules(R(node="a"), prev=[r])[0])
_c, e, _d = P._validate_routing([R(group="gX", node="a")], fleet(), "e", (), groups={"g1": G})
check("a group that does not exist is refused", _c is None and "no longer exists" in e, e)
DEPS = {"fleet": {}, "panel_settings": {"exit_groups": [G]}, "node_snaps": snaps(), "nodes_path": os.path.join(TMP, "nodes.json"),
        "roster_path": os.path.join(TMP, "users.json"), "panel_settings_path": os.path.join(TMP, "panel.json")}
def egress(rec, **body):
    rec = dict(rec)
    return P._apply_egress_mode(rec, body, fleet(), "e", DEPS)[0], rec
e, rec = egress({"egress_ip": "198.51.100.7", "wan_iface": "eth1"}, egress_mode="forward", egress_group="g1", egress_node="")
check("a whole interface: the derived node, no address or card of one far node", e is None and rec == FW, (e, rec))
check("…an older tab's save keeps it", egress(FW, egress_mode="forward", egress_node="a")[1] == FW)
_st = {"egress_mode": "smart", "routing": [dict(r)]}
for v in (None, 3):
    e, rec = egress(_st, egress_mode="smart", routing=[R(node="a")], **({} if v is None else {"routing_v": v}))
    check("an older page (%s) may not save over a list with a group" % v, "older than the panel" in str(e) and rec == _st, (e, rec))
check("…this page may, and over a list without one an older page too", egress(_st, egress_mode="smart", routing=[R(node="a")], routing_v=4)[0] is None
      and egress({"egress_mode": "smart", "routing": []}, egress_mode="smart", routing=[R(node="a")], routing_v=3)[0] is None)
def upd(**body):
    n = fleet(e={"default_routing": rules(R(group="g1", category="all", targets=None), scope=True)})
    P.nodes_save(DEPS["nodes_path"], n)
    st, a = P.api("POST", "/api/nodes/update", {}, dict(body, id="e"), DEPS)
    return st, a, P.nodes_load(DEPS["nodes_path"])["e"]["default_routing"]
_dl = [R(node="a", category="all", targets=None)]
_x, _y = upd(default_routing=_dl), upd(default_routing=_dl, routing_v=4)
check("a server's default list the same", _x[0] == 400 and _x[2][0].get("group") == "g1" and _y[0] == 200 and "group" not in _y[2][0], (_x, _y))
def older(nodes, g=None):
    P.nodes_save(DEPS["nodes_path"], nodes)
    P.groups_after_older(DEPS["nodes_path"], {"g1": G} if g is None else g)
    return {k: v["ifaces"]["wg0"] for k, v in P.nodes_load(DEPS["nodes_path"]).items()}["e"]
check("a forward changed under an older panel keeps that change", older(fleet(wg0=dict(FW, egress_node="c"))) == {"egress_mode": "forward", "egress_node": "c"}
      and "egress_group" not in older(fleet(wg0={"egress_mode": "direct", "egress_group": "g1"})))
check("…one it did not touch stays the group's; a failover node's copy waits for its primary", older(fleet(wg0=FW)) == FW
      and older(fleet(wg0=dict(FW, egress_node="c"), e={"failover_of": "b"})) == FW)
check("…another node there: plain", egress(FW, egress_mode="forward", egress_node="b")[1] == {"egress_mode": "forward", "egress_node": "b"})
for m in ({"egress_mode": "direct"}, {"egress_mode": "smart", "routing": []}):
    check("…leaving the mode (%s) drops it" % m["egress_mode"], "egress_group" not in egress(FW, **m)[1])
n = fleet(wg0=FW, wg1={"egress_mode": "smart", "routing": [dict(r)]})
P.group_derive(n, {"g1": dict(G, nodes=["c", "a"])})
check("the node beside every reference follows the list's new first server", n["e"]["ifaces"]["wg0"]["egress_node"] == "c" and n["e"]["ifaces"]["wg1"]["routing"][0]["node"] == "c")
P.group_derive(n, {})
check("a reference to a gone group is the plain forward it shows", n["e"]["ifaces"]["wg0"] == {"egress_mode": "forward", "egress_node": "c"}, n["e"]["ifaces"]["wg0"])

print("[2] the group's own door")
def door(body, ns=None, gs=None):
    P.nodes_save(DEPS["nodes_path"], ns or fleet())
    DEPS["panel_settings"] = {"exit_groups": [copy.deepcopy(g) for g in ([G] if gs is None else gs)], "vk_link": "x"}
    return P.api("POST", "/api/exit-groups", {}, body, DEPS)
st, a = door({"group": {"name": "  New  one ", "mode": "order", "nodes": ["b", "a", "b"], "none": "own"}}, gs=[])
ng = a.get("group") or {}
check("a new group is saved with an id of its own", st == 200 and ng.get("name") == "New one" and ng["nodes"] == ["b", "a"] and ng["id"][0] == "g"
      and P.exit_groups(DEPS["panel_settings"]) == {ng["id"]: ng} and DEPS["panel_settings"]["vk_link"] == "x", (st, a))
for what, g in (("no name", {"name": " "}), ("a name taken", {"name": "europe"}), ("no server", {"nodes": []}), ("an unknown server", {"nodes": ["zz"]}),
                ("an unknown mode", {"mode": "warp"}), ("an unknown id", {"id": "gone"})):
    check("refused: " + what, door({"group": dict({"name": "N", "mode": "order", "nodes": ["a"], "none": "block"}, **g)})[0] == 400)
st, a = door({"delete": "g1"}, ns=fleet(wg0=FW))
check("deleting a group in use is refused, with the places", st == 409 and a.get("uses") == [{"node": "e", "kind": "ifaces", "name": "wg0"}], (st, a))
check("…a failover node's copy is no place to choose", P.group_uses(fleet(wg0=FW, e={"failover_of": "c"}), "g1") == [])
check("…one that is not used goes", door({"delete": "g1"})[0] == 200 and "exit_groups" not in DEPS["panel_settings"])
door({"group": dict(G, nodes=["b", "c"])}, ns=fleet(wg0=FW))
check("an edit rewrites the node beside its uses", P.nodes_load(DEPS["nodes_path"])["e"]["ifaces"]["wg0"]["egress_node"] == "b")
DEPS["panel_settings"] = {"exit_groups": [copy.deepcopy(G)]}
check("a removed node leaves the list", P.exit_groups_drop_node(DEPS, "b") == ["Europe"] and P.exit_groups(DEPS["panel_settings"])["g1"]["nodes"] == ["a", "c"])
n = fleet(wg0=dict(FW, egress_node=""))
check("an interface on an emptied group keeps its own answer", P.prune_node_refs(n) == [] and n["e"]["ifaces"]["wg0"]["egress_mode"] == "forward")
DEPS["panel_settings"] = {"exit_groups": [G]}

print("[3] the entry's plan")
SM = {"egress_mode": "smart", "routing": [r]}
pl = cas(fleet(wg0=FW, wg1=SM)); se = pl["e"]
T = se["groups"][0]["table"] if se.get("groups") else 0
check("the list for the node", se.get("groups") == [{"table": T, "id": "g1", "mode": "order", "none": "block",
      "m": [{"id": x, "dev": "swg_" + x} for x in "abc"]}] and 7000 <= T <= 7099, se.get("groups"))
check("the entries are a plain forward's and a plain rule's, down the first member's leg", se["forward"] == [{"subnet": S1, "via_iface": "swg_a", "table": T}]
      and [(x["subnet"], x["action"], x["via_iface"], x["table"]) for x in se["smart"]] == [(S2, "exit", "swg_a", T)], (se["forward"], se["smart"]))
check("every leg is open to any destination", [se["allowed"].get("swg_" + x) for x in "abc"] == ["0.0.0.0/0"] * 3, se["allowed"])
_p0 = cas(fleet(wg0={"egress_mode": "forward", "egress_node": "b"}, wg1={}), g={})["e"]["forward"]
_p1 = cas(fleet(wg0={"egress_mode": "forward", "egress_node": "b"}, wg1=FW))["e"]["forward"]
check("the tables that exist keep their numbers when a group joins", _p0[0] in _p1 and _p1[1]["table"] > _p0[0]["table"], (_p0, _p1))
check("the interface it names reaches the node", '"shut": my_plan["shut"]' in src and 'plan.get("shut")' in open(os.path.join(HERE, "..", "swg-noded"), encoding="utf-8").read())
check("the group reaches the node", '"groups": my_plan["groups"]' in src and 'plan.get("groups")' in open(os.path.join(HERE, "..", "swg-noded"), encoding="utf-8").read())

print("[4] every member's side")
for S in (S1, S2):
    check("every member has S's return route (%s)" % S, all([(x["via_iface"], x["table"]) for x in ex(pl, m, S)] == [("swg_e", T)] for m in "abc"), {m: ex(pl, m, S) for m in "abc"})
check("…and one record for the probe: the entry's bare link address", all(len(ex(pl, m, LINK[("e", m)])) == 1 for m in "abc"), {m: pl[m]["exit"] for m in "abc"})
check("…which its rights cover", all(LINK[("e", m)] + "/32" in pl[m]["allowed"]["swg_e"] for m in "abc"), pl["a"]["allowed"])
both = cas(fleet(wg0=FW, wg1={"egress_mode": "smart", "routing": rules(R(group="g1"), R(node="b", targets="198.51.100.9/32"))}))
check("a rule to the group beside a rule to one of its servers: one record there", len(ex(both, "b", S2)) == 1, ex(both, "b", S2))

print("[5] who can be used")
pc = cas(fleet(wg0=FW, wg1=SM), snaps(a="10.8.0.0/16"))
check("a server whose addresses overlap one subnet is left out whole", [m["id"] for m in pc["e"]["groups"][0]["m"]] == ["b", "c"] and not ex(pc, "a", S2), pc["e"]["groups"])
check("…and the entry's card names the pair", [(x["subnet"], x["node"]) for x in pc["e"].get("_clash") or []] == [(S1, "a")], pc["e"].get("_clash"))
check("…in words of its own: the group goes on without it", [x["kind"] for x in pc["e"]["_clash"]] == ["group"] and "works without a here" in str([x["error"] for x in
      P._node_issues(fleet()["e"], {}, clash=pc["e"]["_clash"])]) and "Forwarding is off" not in str(P._node_issues(fleet()["e"], {}, clash=pc["e"]["_clash"])))
# b, a later record, sends the same addresses plainly to c; e's group only holds c in reserve
def two():
    ns, sn = fleet(wg0=FW), snaps(b=S1)
    ns["b"]["ifaces"]["wg0"] = {"egress_mode": "forward", "egress_node": "c"}
    return cas(ns, sn, g={"g1": dict(G, nodes=["a", "c"])})
_tw = two()
check("a server in reserve never takes the place of another node's plain forward", _tw["b"]["forward"] and not _tw["b"].get("_clash")
      and [m["id"] for m in _tw["e"]["groups"][0]["m"]] == ["a"], (_tw["b"]["forward"], _tw["b"].get("_clash"), _tw["e"].get("groups")))
_pin = {"egress_mode": "smart", "routing_exit_ips": {"b": "198.51.100.77"}, "routing": rules(R(group="g1"))}
_xip = lambda p: [x["egress_ip"] for x in ex(p, "b", S2)]
check("an address left from an older rule to a member does not apply", _xip(cas(fleet(wg1=_pin))) == [""], ex(cas(fleet(wg1=_pin)), "b", S2))
check("…it does while a rule names that server too", _xip(cas(fleet(wg1=dict(_pin, routing=rules(R(group="g1"), R(node="b", targets="198.51.100.9/32")))))) == ["198.51.100.77"])
_dp = cas(fleet(wg0=FW, e={"default_routing": rules(R(group="g1", category="all", targets=None), scope=True), "default_routing_exit_ips": {"b": "198.51.100.77"}}))
check("…nor to the probe", [x["egress_ip"] for x in ex(_dp, "b", LINK[("e", "b")])] == [""], ex(_dp, "b", LINK[("e", "b")]))
check("a server without a link is not planned yet", [m["id"] for m in cas(fleet(wg0=FW, no=[("e", "a")]))["e"]["groups"][0]["m"]] == ["b", "c"])
check("a failover node is nobody's way out", P.group_members(G, fleet(b={"failover_of": "c"}), "e") == ["a", "c"])

print("[6] no server at all")
NO = [("e", x) for x in "abc"]
z = cas(fleet(wg0=FW, wg1=SM, no=NO))["e"]
check("Block stops it, for the interface and for the rule", not z["forward"] and "groups" not in z
      and [(x["subnet"], x["action"]) for x in z["smart"]] in ([(S2, "block"), (S1, "block")], [(S1, "block"), (S2, "block")]), z)
check("…and names the interface, which stays shut across a reboot; not the rule's", z.get("shut") == [{"subnet": S1, "table": 7099}], z.get("shut"))
z = cas(fleet(wg0=FW, wg1=dict(FW, egress_group="g2"), no=[("e", "c")]), g={"g1": dict(G, nodes=["c"]), "g2": dict(G, id="g2", mode="spread", nodes=["a", "b"])})["e"]
check("……under a number that no server of an even group has: those count down from the same end", [m.get("table") for g in z.get("groups") or [] for m in g["m"]] == [7099, 7098]
      and z.get("shut") == [{"subnet": S1, "table": 7097}], (z.get("shut"), z.get("groups")))
GO = {"g1": dict(G, none="own")}
check("…«as if there were no group»: none", not (cas(fleet(wg0=FW, wg1=SM, no=NO), g=GO).get("e") or {}).get("shut"))
z = cas(fleet(wg0=FW, wg1=SM, no=NO), g=GO).get("e") or {}
check("«as if there were no group»: by this node's address", not z.get("forward") and [(x["subnet"], x["action"]) for x in z.get("smart") or []] == [(S2, "direct")], z)
WD = {"exits": [dict(W)], "default_exit": W["id"]}
z = cas(fleet(wg0=FW, wg1=SM, no=NO, e=WD), g=GO)["e"]
check("…or by its default exit", sorted((d["subnet"], d["dev"], d.get("scope") or "iface") for d in z["devexit"]) == [(S2, "wgw0", "rule"), (S1, "wgw0", "iface")] or
      sorted((d["subnet"], d["dev"], d.get("scope") or "iface") for d in z["devexit"]) == [(S1, "wgw0", "iface"), (S2, "wgw0", "rule")], z["devexit"])

_z = cas(fleet(wg0=FW, wg1=SM, no=NO))["e"]
check("…and the plan names the group for the card", _z.get("_grpnone") == ["g1"] and "_grpnone" not in cas(fleet(wg0=FW))["e"], _z.get("_grpnone"))
_u = [x["error"] for g in ({"g1": G}, GO) for x in P._node_issues(fleet()["e"], {}, grps=P.exit_group_issues({}, g, fleet(), "e", ["g1"]))]
check("…which says what happens to the traffic", len(_u) == 2 and "can be used from this one" in _u[0] and "is stopped" in _u[0] and "as if there were no group" in _u[1], _u)
BL = {"default_routing": [{"enabled": True, "category": "all", "action": "block"}]}
z = cas(fleet(wg0=FW, wg1=SM, no=NO, e=BL), g=GO)["e"]
check("«as if there were no group» beside a default list that ends in Block: stopped as well", {(x["subnet"], x["action"]) for x in z["smart"]} == {(S1, "block"), (S2, "block")}
      and cas(fleet(wg0=FW, e=BL), g=GO)["e"]["groups"][0]["none"] == "block" and cas(fleet(wg0=FW), g=GO)["e"]["groups"][0]["none"] == "own", z["smart"])
_m = P.SWG_RT_MAX
P.SWG_RT_MAX = P.SWG_RT_BASE
z = cas(fleet(wg0={"egress_mode": "forward", "egress_node": "b"}, wg1=FW))["e"]
P.SWG_RT_MAX = _m
check("no number left for the group: what «none works» says, and it is named", [(x["subnet"], x["action"]) for x in z["smart"]] == [(S2, "block")] and z.get("_grpnone") == ["g1"]
      and not z.get("_capped"), z)

print("[7] nobody works later, on a node with a default exit")
z = cas(fleet(wg0=FW, wg1=SM, e=WD), g=GO)["e"]
_t = {d["table"] for d in z["devexit"]}
check("the list names its table, and each subnet has its SNAT there beforehand", len(_t) == 1 and z["groups"][0].get("own") in _t
      and sorted(d["subnet"] for d in z["devexit"]) == [S2, S1] or sorted(d["subnet"] for d in z["devexit"]) == [S1, S2] and z["groups"][0].get("own") in _t, z)
check("…rule-scoped: nothing is sent there now", all(d["scope"] == "rule" for d in z["devexit"]), z["devexit"])

_sp = z.get("_spare")
_rp = lambda via: {"e": {"exit_groups": {"g1": {"via": via, "m": {}}}}}
check("this node's own way is idle while a member carries, used once nobody does, and used where nothing is reported", P.exit_rows_idle(_sp, "e", _rp("a")) == {(S1, "wgw0")}
      and not P.exit_rows_idle(_sp, "e", _rp("")) and not P.exit_rows_idle(_sp, "e", {}), _sp)
_dn = {"devexit": [{"subnet": S1, "dev": "wgw0", "state": "down", "killswitch": False}]}
_dc = dict(fleet(wg0=FW, e=WD)["e"])
check("…its silence is no news then", P._node_issues(_dc, _dn) and not P._node_issues(_dc, _dn, idle_dx=P.exit_rows_idle(_sp, "e", _rp("a"))), P._node_issues(_dc, _dn, idle_dx=P.exit_rows_idle(_sp, "e", _rp("a"))))
_bd = cas(fleet(wg0=FW, b=WD))["b"].get("_spare")
check("a member's default exit is used while that member carries", _bd and not P.exit_rows_idle(_bd, "b", _rp("b")) and len(P.exit_rows_idle(_bd, "b", _rp("a"))) == len(_bd), _bd)
check("…and one an interface leaves by itself is never idle", not (cas(fleet(wg0=FW, wg1=dict(_pin, routing=[]), e=WD), g=GO)["e"].get("_spare") or {}).get((S2, "wgw0")))

print("[8] a default list, for traffic cascaded in")
def mid(g=None, no=(), **kw):
    # e forwards to a; a's own list sends everything on to the group (b, c for a)
    ns = fleet(wg0={"egress_mode": "forward", "egress_node": "a"}, no=no, **kw)
    ns["a"]["default_routing"] = rules(R(group="g1", category="all", targets=None), nid="a", scope=True)
    return cas(ns, g=g)
z = mid(); sa = z["a"]
_ta = sa["groups"][0]["table"] if sa.get("groups") else 0
check("an arrival goes to the group's table", [(x["action"], x.get("table")) for x in (sa.get("arrivals") or {}).get("entries") or []] == [("exit", _ta)]
      and [m["id"] for m in sa["groups"][0]["m"]] == ["b", "c"], sa)
check("…masqueraded down each server's leg", sorted((d["subnet"], d["dev"]) for d in sa["devexit"]) == [(S1, "swg_b"), (S1, "swg_c")], sa["devexit"])
check("…each server holds this node's link address, and never the origin's", all(len(ex(z, m, LINK[("a", m)])) == 1 and not ex(z, m, S1) for m in "bc"), {m: ex(z, m, LINK[("a", m)]) for m in "bc"})
check("nobody to use: blocked", [x["action"] for x in (mid(no=[("a", "b"), ("a", "c")])["a"].get("arrivals") or {}).get("entries") or []] == ["block"])

print("[9] the relay")
def rel(who, **ov):
    ns = fleet(**ov)
    for m in who:
        ns["e"]["links"][m]["relay"] = {"mode": "relay", "cc_up": m}
    return P.relay_plan(ns, {"e": cas(ns)["e"]}, "e", dict(snaps(), e=dict(snaps()["e"], relay={"legs": 1})))
z = rel(["b"], wg0=FW, wg1=SM).get("legs") or []
check("ANY member's link set to relay relays the group", [(x["iface"], x["peer"], x["mark"], x["up_table"], x["cc_up"]) for x in z]
      == [("wg0", "", 0, T, "b"), ("wg1", "g1", T, T, "b")], z)
z = rel(["a"], wg0={}, wg1={"egress_mode": "smart", "routing": rules(R(group="g1"), R(node="a", targets="198.51.100.9/32"))}).get("legs") or []
check("a rule's instance is named by the group, beside a rule to its first server", sorted(x["peer"] for x in z) == ["a", "g1"], z)
check("no member's link: no relay", not rel([], wg0=FW))
_el = P.relay_eligibility(fleet(wg0=FW)["e"], snaps(), "e", cas(fleet(wg0=FW))["e"]["_legs"])
check("the link windows of all its servers can list it", _el["wg0"]["vias"] == ["a", "b", "c"] and _el["wg0"]["via"] == "a", _el)

print("[10] around it")
for what, ov in (("an interface", {"wg0": FW}), ("a rule", {"wg0": SM}), ("the default list", {"e": {"default_routing": rules(R(group="g1", category="all", targets=None), scope=True)}})):
    check("mesh_need wants every member: " + what, {frozenset(("e", m)) for m in "abc"} <= P.mesh_need(fleet(**ov), {"panel_settings": {"exit_groups": [G]}}))
check("the failover node follows it, as a server and as an interface", "egress_group" in P.FO_IF_FOLLOW and "egress_group" in P.FO_TURN_FOLLOW)
cl, _s = P.transfer_strip(dict(fleet(wg0=FW, wg1=SM)["e"], token_sha="x"))
check("a transfer leaves a plain forward", "group" not in json.dumps(cl), cl["ifaces"])
check("…and its preview names the groups that stay", P.transfer_plan(DEPS, fleet(wg0=FW, wg1=SM), "e", snaps(), {}, {"peers": {}, "users": {}})["exit_groups"] == ["Europe"])
for m in ({"egress_mode": "forward", "egress_node": "b"}, {"egress_mode": "smart", "routing": [], "routing_v": 4}, {"egress_mode": "exit", "exit_id": W["id"]}):
    P.nodes_save(DEPS["nodes_path"], fleet(wg0=FW, e={"exits": [dict(W)]}))
    DEPS["node_snaps"] = dict(snaps(), e=dict(snaps()["e"], interfaces={}))
    st, a = P.api("POST", "/api/iface/create", {}, dict(m, node="e", iface="wg0", subnet=S1, tool="wg"), DEPS)
    _n = P.nodes_load(DEPS["nodes_path"])["e"]["ifaces"]["wg0"]
    check("an interface made anew with another way out (%s) leaves the group" % m["egress_mode"], st == 200 and _n["egress_mode"] == m["egress_mode"] and "egress_group" not in _n, (st, a, _n))
DEPS["node_snaps"] = snaps()
check("an entry that runs groups: a member away is not «its exit is offline»", P._exit_nodes(fleet(wg0=FW, wg1=SM)["e"], groups=True) == set()
      and P._exit_nodes(fleet(wg0=FW)["e"]) == {"a"})

print("[14] «as if there were no group» on a default list that ends in another server, or in another group")
def then(end, no=(), gs=None, wg0=FW, wg1=SM, sub=None, **kw):
    gs = gs or {"g1": dict(G, nodes=["a", "b"], none="own")}
    dl = {"default_routing": rules(dict(R(category="all", targets=None), **end), scope=True, groups=gs), **kw}
    return cas(fleet(wg0=wg0, wg1=wg1, no=no, e=dl), snaps(c=sub), g=gs)
of = lambda p, i: next((x for x in p["e"].get("groups") or [] if x["id"] == i), {})
z = then({"node": "c"}); g_, n_ = of(z, "g1"), of(z, "then:c")
check("a list that ends in another server: it follows the group, and holds what it cannot carry", g_.get("next") and g_["next"] == n_.get("table") and g_["none"] == "own"
      and (n_["mode"], n_["none"], [m["id"] for m in n_["m"]]) == ("fixed", "block", ["c"]) and "next" not in n_, z["e"].get("groups"))
check("…the group itself is not given that server", [m["id"] for m in g_.get("m") or []] == ["a", "b"], g_)
check("…it has the whole far side beforehand, and the probe's record", all(len(ex(z, "c", S)) == 1 for S in (S1, S2)) and len(ex(z, "c", LINK[("e", "c")])) == 1
      and z["e"]["allowed"].get("swg_c") == "0.0.0.0/0", (z.get("c"), z["e"]["allowed"]))
check("…with the list's own address there", [x["egress_ip"] for x in ex(then({"node": "c"}, default_routing_exit_ips={"c": "198.51.100.9"}), "c", S1)] == ["198.51.100.9"])
check("…and nothing by this server's own way", not then({"node": "c"}, **WD)["e"].get("devexit") and "own" not in g_, z["e"].get("devexit"))
check("the entries still lead to the group", z["e"]["forward"] == [{"subnet": S1, "via_iface": "swg_a", "table": g_.get("table")}], z["e"]["forward"])
check("Block does not look at the list", "next" not in of(then({"node": "c"}, gs={"g1": G}), "g1") and not of(then({"node": "c"}, gs={"g1": G}), "then:c"))
z = then({"node": "c"}, no=[("e", "a"), ("e", "b")])
check("no server of the group fits here: by the list's server at once, for the interface and for the rule", [x["via_iface"] for x in z["e"]["forward"]] == ["swg_c"]
      and {(x["action"], x.get("via_iface")) for x in z["e"]["smart"]} == {("exit", "swg_c")} and not z["e"].get("shut"), z["e"])
z = then({"node": "c"}, sub="10.8.0.0/16")
check("the list's server cannot tell these addresses apart: it does not follow, and the group is not blamed", "next" not in of(z, "g1") and not of(z, "then:c")
      and not [x for x in z["e"].get("_clash") or [] if x["kind"] == "group"], (z["e"].get("groups"), z["e"].get("_clash")))
_cl = [(x["iface"], x["node"], x["kind"]) for x in z["e"].get("_clash") or []]
check("…the card says so, in the words of the list's own rule", _cl == [("wg0", "c", "rule")] and "Rules toward c" in str(P._node_issues(fleet()["e"], {}, clash=z["e"]["_clash"])), _cl)
z = then({"node": "c"}, no=[("e", "c")])
check("the list's server has no link here: as before", "next" not in of(z, "g1") and of(z, "g1")["none"] == "own" and not of(z, "then:c"), z["e"].get("groups"))
two_ = lambda none, mode="order": {"g1": dict(G, nodes=["a"], none="own"), "g2": dict(G, id="g2", name="Two", nodes=["b", "c"], none=none, mode=mode)}
z = then({"group": "g2"}, gs=two_("block"))
check("a list that ends in another group: that group follows, with its own answer behind it", of(z, "g1").get("next") == of(z, "g2").get("table") and of(z, "g2")["none"] == "block"
      and "next" not in of(z, "g2") and all(len(ex(z, m, S1)) == 1 for m in "bc"), z["e"].get("groups"))
z = then({"group": "g2"}, gs=two_("own"))
check("…no loop: what follows is followed by nothing", "next" not in of(z, "g2") and of(z, "g2")["none"] == "own", z["e"].get("groups"))
z = then({"group": "g2"}, gs=two_("block"), no=[("e", "b"), ("e", "c")])
check("…that group has no server here: its own answer is the group's", (of(z, "g1").get("next"), of(z, "g1").get("none")) == (None, "block"), z["e"].get("groups"))
z = then({"group": "g2"}, gs=two_("block"), no=[("e", "a"), ("e", "b"), ("e", "c")])
check("…neither has one: blocked", not z["e"]["forward"] and {(x["subnet"], x["action"]) for x in z["e"]["smart"]} == {(S1, "block"), (S2, "block")}, z["e"])
z = then({"group": "g1"})
check("a list that ends in the group itself: its own answer, as it always was", "next" not in of(z, "g1") and of(z, "g1")["none"] == "own", z["e"].get("groups"))
def mid2(gs):
    ns = fleet(wg0={"egress_mode": "forward", "egress_node": "a"})
    ns["a"]["default_routing"] = rules(R(group="g1"), R(node="c", category="all", targets=None), nid="a", scope=True, groups=gs)
    return cas(ns, g=gs)["a"]
z = mid2({"g1": dict(G, nodes=["b"], none="own")})
check("traffic cascaded in is masqueraded down that leg too, by the list's own rule", (S1, "swg_c") in [(d["subnet"], d["dev"]) for d in z["devexit"]] and [g.get("next") for g in z["groups"] if g["id"] == "g1"][0], z)

# what only follows changes nothing that is in use
ONE = lambda none="block", **kw: {"g1": dict(G, nodes=["a"], none="own"), "g2": dict({"id": "g2", "name": "Two", "mode": "order", "nodes": ["c"], "none": none}, **kw)}
F2 = {"egress_mode": "forward", "egress_node": "c", "egress_group": "g2"}
z = then({"group": "g2"}, gs=ONE(), wg1=F2, sub="10.8.0.0/16")
check("a network that would only follow a group in use takes no server from it", {x["subnet"]: x["via_iface"] for x in z["e"]["forward"]} == {S1: "swg_a", S2: "swg_c"}
      and not z["e"].get("shut") and not z["e"].get("_grpnone") and not z["e"]["smart"], z["e"])
check("…and is not sent where it cannot come back: that group's own answer is all it gets", (of(z, "g1").get("next"), of(z, "g1")["none"]) == (None, "block") and not ex(z, "c", S1)
      and [(x["iface"], x["node"], x["kind"]) for x in z["e"].get("_clash") or []] == [("wg0", "c", "rule")], (z["e"]["groups"], z["e"].get("_clash")))
def both(end):
    ns = fleet(wg0=FW, wg1=None, e={"default_routing": rules(dict(R(category="all", targets=None), **end), scope=True, groups=ONE())})
    ns["b"]["ifaces"]["wg0"] = dict(F2)
    return cas(ns, snaps(b=S1), g=ONE())
for what, end in (("a server", {"node": "c"}), ("a group", {"group": "g2"})):
    z = both(end)
    check("two servers with the same network, one's default list ends in %s: it takes no way out from another server's clients" % what, [x["via_iface"] for x in z["b"]["forward"]] == ["swg_c"]
          and not z["b"].get("_clash") and not z["b"].get("shut") and "next" not in of(z, "g1"), (z["b"], z["e"].get("groups")))
WL, AD = {"exits": [dict(W, killswitch=True)], "default_exit": W["id"]}, {"default_routing_exit_ips": {"c": "198.51.100.9"}}
z = cas(fleet(wg1={"egress_mode": "smart", "routing": rules(R(group="g1"), R(group="g3", targets="198.51.100.77/32"), R(category="all", targets=None, action="direct"), groups=(_g3 := dict(ONE(), g3=dict(G, id="g3", name="Three", nodes=["c", "b"]))))},
              e=dict(AD, default_routing=rules(R(node="c", category="all", targets=None), scope=True, groups=_g3)), c=WL), g=_g3)
check("an address nobody uses never lets running traffic out past that server's kill switch", [x["egress_ip"] for x in ex(z, "c", S2)] == [""]
      and [(x["dev"], x["killswitch"]) for x in z["c"]["devexit"] if x["subnet"] == S2] == [("wgw0", True)], (ex(z, "c", S2), z["c"].get("devexit")))
check("…which counts as used by what follows too", {u[2:] for u in (z["c"].get("_spare") or {}).get((S2, "wgw0")) or ()} == {("g3", ""), ("then:c", "g1")}, z["c"].get("_spare"))
def spare(end, gs):
    dl = {"default_routing": rules(dict(R(category="all", targets=None), **end), scope=True, groups=gs)}
    return cas(fleet(wg0=FW, wg1={"egress_mode": "direct", "wan_iface": "eth0"}, e=dl, c=WL), g=gs)["c"].get("_spare")
_c, _rg = spare({"node": "c"}, ONE()), lambda **v: {"e": {"exit_groups": {g: {"via": x, "m": {}} for g, x in v.items()}}}
check("its own default exit is ready for what follows, and there is no alarm about a server that only stands by", len(_c or {}) == 2 and len(P.exit_rows_idle(_c, "c", _rg(g1="a"))) == 2
      and not P.exit_rows_idle(_c, "c", _rg(g1="")), _c)
_c = spare({"group": "g2"}, ONE(nodes=["b", "c"]))
check("…the same where the list ends in a group", len(_c or {}) == 2 and len(P.exit_rows_idle(_c, "c", _rg(g1="a", g2="c"))) == 2 and not P.exit_rows_idle(_c, "c", _rg(g1="", g2="c"))
      and len(P.exit_rows_idle(_c, "c", _rg(g1="", g2="b"))) == 2, _c)
_nd = lambda end, **kw: fleet(wg0=FW, e={"default_routing": rules(dict(R(category="all", targets=None), **end), scope=True, groups=ONE(**kw))})
def _no(gs, end, z=None, **v):
    """The card's word and the browser's, which are one: Europe on e, whose list ends so, with the report `v`, as the plan `z` has it."""
    ns, rep = _nd(end, **{k: gs["g2"][k] for k in ("none", "nodes")}), _rg(**v)["e"]
    z = z or cas(ns, g=gs)
    a = [x["none"] for x in P.exit_group_issues(rep, gs, ns, "e", z["e"].get("_grpnone") or (), (), z["e"].get("_grpends")) if x["name"] == "Europe"]
    b = [r["none"] for g, r in (P.exit_groups_said(rep, gs, ns["e"], z["e"].get("_grpends")) if rep["exit_groups"] else {}).items() if g == "g1" and "none" in r]
    return a if a == b or not b and "g1" not in v else (a, b)
check("what the card says is what happens: a group that blocks at the list's end has nobody either", _no(ONE(), {"group": "g2"}, g1="", g2="") == ["block"]
      and _no(ONE(), {"group": "g2"}, then({"group": "g2"}, gs=ONE(), no=[("e", "a"), ("e", "c")])) == ["block"], _no(ONE(), {"group": "g2"}, g1="", g2=""))
check("…while that one carries, or does not block, or a server is there: as if there were no group", _no(ONE(), {"group": "g2"}, g1="", g2="c") == ["own"]
      and _no(ONE("own"), {"group": "g2"}, g1="", g2="") == ["own"] and _no(ONE(), {"node": "c"}, g1="") == ["own"]
      and _no(ONE(), {"group": "g2"}, then({"group": "g2"}, gs=ONE(), no=[("e", "a")]), g2="c") == ["own"])
check("…and while that one carries others but cannot take this network: stopped", _no(ONE(), {"group": "g2"}, then({"group": "g2"}, gs=ONE(), wg1=F2, sub="10.8.0.0/16"), g1="", g2="c") == ["block"],
      _no(ONE(), {"group": "g2"}, then({"group": "g2"}, gs=ONE(), wg1=F2, sub="10.8.0.0/16"), g1="", g2="c"))
_bc = ONE(nodes=["b", "c"])
def _z(**kw):
    ns = _nd({"group": "g2"}, nodes=["b", "c"])
    ns["e"]["ifaces"]["wg1"] = {"egress_mode": "direct", "wan_iface": "eth0"}      # (an Auto one would use the list, and so the group, itself)
    for n, ov in kw.items():
        ns[n]["ifaces"] = {"wg0": ov}
    return cas(ns, snaps(b=S1), g=_bc)
z = _z()
check("a group at the list's end that nothing else uses is followed by its servers that fit", [m["id"] for m in of(z, "g2").get("m") or ()] == ["c"] and of(z, "g1").get("next") == of(z, "g2").get("table") != None
      and ex(z, "c", S1) and not ex(z, "b", S1), (z["e"].get("groups"), z["e"].get("_clash")))
z = _z(a={"egress_mode": "forward", "egress_node": "e"})
check("…and keeps them all where another server's clients come in", [m["id"] for m in of(z, "g2").get("m") or ()] == ["b", "c"] and "next" not in of(z, "g1"), z["e"].get("groups"))

print("[11] what is said")
rp = lambda via, **ok: {"exit_groups": {"g1": {"via": via, "m": {m: ({"ok": v, "since": 1} if v is not None else {}) for m, v in ok.items()}}}}
ev = []
P.ev_append = lambda *a, **k: ev.append(a[3:6])
P.nodes_save(DEPS["nodes_path"], fleet())
P.exit_groups_moved(DEPS, "e", rp("a", a=True), rp("a", a=True)); P.exit_groups_moved(DEPS, "e", {}, rp("b"))
check("no switch, no event; a first report is no switch", ev == [], ev)
P.exit_groups_moved(DEPS, "e", rp("a", a=True, b=True), rp("b", a=True, b=True)); P.exit_groups_moved(DEPS, "e", rp("a", a=True), rp("b", a=True, b=True))
check("the owner's change of the list is no event", ev == [], ev)
P.exit_groups_moved(DEPS, "e", rp("a"), rp("b", a=False)); P.exit_groups_moved(DEPS, "e", rp("b", a=False), rp("", a=False, b=False))
check("a switch is an event, and so is nobody left", ev == [("Exit group switched nodes", "Europe · e-1", "a-1 → b-1"), ("No node of the exit group works", "Europe · e-1")]
      or [x[0] for x in ev] == ["Exit group switched nodes", "No node of the exit group works"] and ev[0][2] == "a-1 → b-1", ev)
iss = lambda s, g=None: P.exit_group_issues(s, g or {"g1": G}, fleet(), "e")
check("on its first server: nothing", iss(rp("a", a=True)) == [] and iss(rp("a")) == [])
check("the first is the first this node was given: one without a link is not in the report", [x["first"] for x in iss(rp("c", b=False, c=True))] == ["b-1"])
check("a server being worked on is no news while another carries, and is when nobody does", P.exit_group_issues(rp("b", a=False, b=True), {"g1": G}, fleet(), "e", (), {"a": "update"}) == []
      and len(P.exit_group_issues(rp("", a=False), {"g1": G}, fleet(), "e", (), {"a": "update"})) == 1)
check("on a spare: who does not answer, and who carries", iss(rp("b", a=False, b=True)) == [{"name": "Europe", "first": "a-1", "via": "b-1", "none": "block", "spread": False}], iss(rp("b", a=False)))
check("nobody: said apart", iss(rp("", a=False))[0]["via"] == "" and P._snap_sanitise({"exit_groups": {"g1": "x"}}) is None and iss({"exit_groups": {"g1": {"via": 3, "m": 5}}}) == [])
_i = [x["error"] for x in P._node_issues(fleet()["e"], {}, grps=iss(rp("b", a=False)) + iss(rp("", a=False)) + iss(rp("", a=False), GO))]
check("the card's three lines", len(_i) == 3 and "goes through b-1" in _i[0] and "is stopped" in _i[1] and "as if there were no group" in _i[2], _i)

print("[13] evenly")
GS = dict(G, mode="spread")
sp = cas(fleet(wg0=FW, wg1=SM), g={"g1": GS}); _g = sp["e"]["groups"][0]
check("each member has a table of its own beside the group's", _g["mode"] == "spread" and len({m.get("table") for m in _g["m"]} | {_g["table"]}) == 4 and all(7000 <= (m.get("table") or 0) <= 7099 for m in _g["m"]), _g)
check("…counted down from the end of the band, so a new target moves none of them", sorted(m.get("table") or 0 for m in _g["m"]) == [7097, 7098, 7099], _g)
_two = lambda *ids: {i: dict(GS, id=i) for i in ids}
_r2 = {"egress_mode": "smart", "routing": rules(R(group="g9"), R(group="g2", targets="198.51.100.9/32"), groups=_two("g9", "g2"))}
_n9 = [next(g["table"] for g in cas(fleet(wg0=dict(FW, egress_group="g9"), wg1=w), g=_two("g9", "g2"))["e"]["groups"] if g["id"] == "g9") for w in ({}, _r2)]
check("a second group moves no number of the first", _n9[0] == _n9[1], _n9)
_strip = lambda p: {k: {x: y for x, y in v.items() if x != "groups"} for k, v in p.items()}
check("made even, a group moves no table and nothing changes at the members", _strip(sp) == _strip(pl) and _g["table"] == T, _g)
_b = cas(fleet(wg0=FW, wg1={"egress_mode": "smart", "routing": rules(R(group="g1"), R(node="b", targets="198.51.100.9/32"))}), g={"g1": GS})
_tb = next(x["table"] for x in _b["e"]["smart"] if x["via_iface"] == "swg_b")
check("a member a rule names too: one table for both", {m["id"]: m.get("table") for m in _b["e"]["groups"][0]["m"]}.get("b") == _tb and len(ex(_b, "b", S2)) == 1, _b["e"]["groups"])
check("one member: nothing to deal", "table" not in cas(fleet(wg0=FW), g={"g1": dict(GS, nodes=["a"])})["e"]["groups"][0]["m"][0])
_m = P.SWG_RT_MAX
P.SWG_RT_MAX = T + 1
_o = cas(fleet(wg0=FW, wg1=SM), g={"g1": GS})
P.SWG_RT_MAX = _m
check("no numbers left: the members beyond go without, and nothing is reported as fallen off",
      [("table" in x) for x in (_o["e"].get("groups") or [{"m": ()}])[0]["m"]] == [True, False, False] and not _o["e"].get("_capped"), _o["e"].get("groups"))
check("the door takes it", P.exit_group_clean({"name": "Even", "mode": "spread", "nodes": ["a", "b"], "none": "own"}, {}, fleet())[1] is None)
on = lambda *w, **ok: {"exit_groups": {"g1": dict(rp(w[0] if w else "", **ok)["exit_groups"]["g1"], on=list(w))}}
del ev[:]
P.exit_groups_moved(DEPS, "e", on("a", "b", "c"), on("a", "b", "c")); P.exit_groups_moved(DEPS, "e", rp("a"), on("a", "b", "c"))
check("the owner's change of mode is no event", ev == [], ev)
P.exit_groups_moved(DEPS, "e", on("a", "b", "c"), on("a", "c", b=False)); P.exit_groups_moved(DEPS, "e", on("a"), on(a=False))
check("an event names who works now", [x[0] for x in ev] == ["Exit group switched nodes", "No node of the exit group works"] and ev[0][2] == "a-1, b-1, c-1 → a-1, c-1", ev)
_gs = {"g1": GS}
check("the card: who is out of an even group, and who has its devices", iss(on("a", "c", a=True, b=False, c=True), _gs) == [{"name": "Europe", "first": "b-1", "via": "a-1, c-1", "none": "block", "spread": True}]
      and iss(on("b", "c", a=True, b=True), _gs) == [], iss(on("a", "c", b=False), _gs))
check("«fastest» has no first node to be missed; nobody at all is said", iss(rp("b", a=False), {"g1": dict(G, mode="fastest")}) == [] and len(iss(rp("", a=False), {"g1": dict(G, mode="fastest")})) == 1
      and P.exit_group_clean({"name": "Fast", "mode": "fastest", "nodes": ["a", "b"], "none": "block"}, {}, fleet())[1] is None)
check("…in words of its own", "its devices go through a-1, c-1" in str([x["error"] for x in P._node_issues(fleet()["e"], {}, grps=iss(on("a", "c", b=False), _gs))]))

print("[12] no group in use")
plain = fleet(wg0={"egress_mode": "forward", "egress_node": "a"}, wg1={"egress_mode": "smart", "routing": rules(R(node="b"))}, e=WD)
js = lambda p: json.dumps(p, sort_keys=True, default=str)
check("the plan does not change by a group nobody uses", js(cas(plain)) == js(P.cascade_plan(plain, snaps())) and '"groups"' not in js(cas(plain)))
gone = fleet(wg0=FW)
check("a reader that knows no groups sees a forward to the first server", js(P.cascade_plan(gone, snaps())) ==
      js(P.cascade_plan(fleet(wg0={"egress_mode": "forward", "egress_node": "a"}), snaps())))

if PLANT:
    hit = [f for f in FAILS if PLANTS[PLANT][2] in f]
    print("PLANT %s: %s" % (PLANT, "CAUGHT — " + hit[0] if hit else "NOT CAUGHT, failed: %s" % FAILS))
    sys.exit(0 if hit else 1)
print("all pass" if not FAILS else "FAILED: %d" % len(FAILS))
sys.exit(1 if FAILS else 0)
