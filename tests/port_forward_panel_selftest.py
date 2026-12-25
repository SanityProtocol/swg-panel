#!/usr/bin/env python3
"""Self-test — a port of the server that leads to a device, or to an address in a network behind it (1.8.14): the panel's half.

  [1] the door, POST /api/peers/update {forward}: every refusal names its field; a row is added, changed, closed one at a time;
      a stale window changes nothing, one that has the row as it was before another's edit included; an address that stopped being
      carried may stay through an edit; the same port on the other protocol, node or after a change is no clash with itself
  [2] peer_set keeps the rows through a save that says nothing of them; a row goes with the device's last keyed deployment on its
      node and does not come back with it
  [3] the sync reply: the row as the node takes it; nothing for a node that cannot (old, bridge) or has none; a blocked device,
      a network no longer carried and a port two devices name are held back, the older device keeping it; a device with two
      connections there: the port leads to the one the row names, or to the first
  [4] what the window shows, POST /api/peers/forwards: the node's own word on this very row, the panel's reason before it, and
      «not syncing» before both; a failover node beside it, where it differs; it changes nothing, /api/state's cache included
  [5] a UDP row is a claim in _node_ports, a TCP row is not
  [6] a take-over moves the rows with the device; a Node Transfer carries that node's rows and no other's
  [7] the connection test takes the device's own address only where a port leads to it

Hermetic. Run: python3 tests/port_forward_panel_selftest.py     (0 = pass)
     --perturb   plant each defect in turn → every one must go RED (exit 0 when all are caught)
"""
import json, os, sys, tempfile, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PANEL = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")
SRC = open(PANEL, encoding="utf-8").read()

PLANTS = {   # name: (old text, planted text)
    "keep-none":    ('    _fw = forward_rows({"forwards": fields.get("forwards", p.get("forwards"))})\n    if _fw:\n        _on',
                     '    _fw = forward_rows({"forwards": fields.get("forwards")})\n    if _fw:\n        _on'),
    "keep-back":    ('_on = set(_fwd_nodes(rec)) if "forwards" in fields else set(_fwd_nodes(rec)) & set(_fwd_nodes(p))\n        _fw = [r for r in _fw if r["node"] in _on]',
                     '_on = set()\n        _fw = list(_fw)'),
    "net-unchecked": ("        if not net:\n            return no(\"to\", perr(\"{v1} isn't an IPv4", "        net = net or \"192.168.0.0/16\"\n        if False:\n            return no(\"to\", perr(\"{v1} isn't an IPv4"),
    "src-empty":    ('        if not isinstance(src, list) or not src:\n', '        if not isinstance(src, list):\n'),
    "src-world":    ('        src = "any" if nets == ["0.0.0.0/0"] else nets\n', '        src = nets\n'),
    "dns-open":     ("    if port == 53:\n        return no(", "    if False:\n        return no("),
    "clash-blind":  ('        if r["port"] == port and mine & set(_fwd_protos(r["proto"])) and not', '        if False and not'),
    "clash-self":   (' and not (qid == pid and r == was):\n            return no("port", perr("Port', ':\n            return no("port", perr("Port'),
    "own-save":     ('    if _h:\n        return no("port", perr("Port {v1} on {v2} is used by', '    if False:\n        return no("port", perr("Port {v1} on {v2} is used by'),
    "own-udp":      ('    out = {("udp", p): who for p, who in _node_ports(deps, nodes, nid, skip=FWD_ROWS).items()}', '    out = {}'),
    "own-page":     ('        tcp.append((*page, perr("the subscription page")))', '        pass'),
    "own-loop":     (' and not _is_loopback(str(host or "")):      # on loopback', ':      # on loopback'),
    "own-away":     ('    if not _snap_local(snap):\n        return out\n', ''),
    "own-wire":     ('        if not why and _fwd_holder(own, r):\n            why = "own"\n', ''),
    "own-self":     ('(() if skip == FWD_ROWS else _fwd_claims(deps, nodes, nid).items())', '_fwd_claims(deps, nodes, nid).items()'),
    "own-mirror":   ('(said(b, judged[b][i][3]) or {})', '(said(b, judged[nid][i][3]) or {})'),
    "own-sameip":   ('    return IN_DOCKER or not ips or any(map(mine, ips))', '    return True'),
    "own-http":     ('in ("", "letsencrypt", "letsencrypt-ip"):', '!= "-":'),
    "own-chosen":   ('        elif r["to"] in {e[0].split("/")[0] for e in ents.values()}:', '        elif False:'),
    "to-chosen":    ('    if to and not (to in _fwd_own_ips(p, nid) or', '    if to and not ('),
    "to-kept":      (' or was and (was["node"], was.get("to")) == (nid, to)):', '):'),
    "old-taken":    ("    why = forward_node_why(snap)\n    if why:\n        return no(", "    why = forward_node_why(snap)\n    if False:\n        return no("),
    "stale-adds":   ('        if old is None or raw is not None and any(', '        if old is not None and raw is not None and any('),
    "stale-over":   ('any(k in was and was[k] != old.get(k) for k in ("to", "to_port", "src"))', 'False'),
    "save-left":    ('    rows = [r for r in forward_rows(p) if r["node"] in _fwd_nodes(p)]\n', '    rows = forward_rows(p)\n'),
    "no-cap":       ("    if old is None and len(rows) >= FWD_CAP:", "    if False:"),
    "wire-old":     ('    if not isinstance(nd, dict) or not nd.get("fwd"):\n        return []\n', ''),
    "wire-dup":     ('            if hit:\n                why = "dup:" + hit\n            else:', '            if False:\n                why = "dup:" + hit\n            else:'),
    "wire-cut":     ('        if not first:\n            why = "cut"\n', '        if not first:\n            ip = "10.9.0.2"\n'),
    "wire-unsent":  ('**({"fwd": _fwds} if (_fwds := forwards_for_node(roster, _rid, desired, snap, _fown)) else {}),', ''),
    "view-stale":   ('            elif not fresh(nid):\n                e["st"] = "offline"\n', ''),
    "view-late":    ('            elif not fresh(nid):\n                e["st"] = "offline"\n', '            elif not held and not fresh(nid):\n                e["st"] = "offline"\n'),
    "view-oldword": ('all(x.get(k) == w[k] for k in ("port", "proto", "v"))', 'all(x.get(k) == w[k] for k in ("port", "proto"))'),
    "view-mirror":  ('                e["mirror"] = [b for b in mirrors if b not in on]\n', '                pass\n'),
    "view-mirror-open": ('                e["mirror_open"] = on\n', '                pass\n'),
    "read-drops":   ('_READ_POST = frozenset({"/api/peers/forwards"})', '_READ_POST = frozenset()'),
    "claim-none":   ('    for p, who in (() if skip == FWD_ROWS else _fwd_claims(deps, nodes, nid).items()):   # a port', '    for p, who in ():   # a port'),
    "claim-tcp":    ('            if "udp" in _fwd_protos(r["proto"])}', '            }'),
    "over-left":    ('                    r["node"] = bid\n        ys = _p2p_yields(p)', '                    pass\n        ys = _p2p_yields(p)'),
    "over-other":   ('if at.get(r.get("to"), next(iter(at.values()), "")) in went and not _have', 'if not _have'),
    "xfer-all":     ('        moved.pop("forwards", None)     # …and only this node\'s open ports\n', ''),
    "xfer-none":    ('            moved["forwards"] = forward_rows(p, nid)\n', '            pass\n'),
    "probe-always": ('    if any(not r.get("to") or r["to"] == str(a) for r in forward_rows(p, nid)):             # the device', '    if True:             # the device'),
}

_CODE = [None, None]


def load(src):
    if _CODE[0] != src:
        _CODE[:] = [src, compile(src, PANEL, "exec")]
    m = types.ModuleType("panel_fwd"); m.__file__ = PANEL
    try:
        exec(_CODE[1], m.__dict__)
    except SystemExit:
        pass
    return m


K = lambda c: c * 43 + "="
TG = lambda ip, node="n1", iface="wg0", kind="wg": {"node": node, "iface": iface, "ip": ip, "type": kind}


def snap(sub="10.9.0", **deps):
    return {"interfaces": {"wg0": {"meta": {"subnet": sub + ".0/24", "address": sub + ".1/24", "listen_port": 51820}, "peers": []}},
            "node_ips": ["192.0.2.1"], "net_deps": dict({"panel": "", "resolvers": [], "resolvers_known": True, "fwd": 1}, **deps)}


def world(P):
    """Two servers; laptop p1 on both with a network behind it, p2 on n1, p3 a WDTT device on n1 — (deps, roster path)."""
    d = tempfile.mkdtemp(); rp, np_ = d + "/users.json", d + "/nodes.json"
    P.roster_save(rp, {"users": {"u1": {"name": "Alice"}}, "peers": {
        "p1": {"id": "p1", "user_id": "u1", "pubkey": K("A"), "created_at": 1, "title": "laptop", "targets": [TG("10.9.0.2"), TG("10.7.0.2", "n2")],
               "routes": ["192.168.10.0/24"]},
        "p2": {"id": "p2", "user_id": "u1", "pubkey": K("B"), "created_at": 2, "title": "phone", "targets": [TG("10.9.0.3")]},
        "p3": {"id": "p3", "user_id": "u1", "created_at": 3, "title": "tv", "wdtt_password": "x", "targets": [TG("", iface="wdtt0", kind="wdtt")]}}})
    P.nodes_save(np_, {"n1": {"id": "n1", "name": "n1", "ifaces": {}}, "n2": {"id": "n2", "name": "n2", "ifaces": {}}})
    now = int(time.time())
    return {"fleet": {}, "roster_path": rp, "nodes_path": np_, "node_snaps": {"n1": snap(), "n2": snap("10.7.0")}, "node_seen": {"n1": now, "n2": now},
            "panel_settings": {}}, rp


ROW = {"node": "n1", "port": 8081, "proto": "tcp", "to": "", "to_port": 80, "src": ["192.0.2.9"]}
WAS = {"node": "n1", "port": 8081, "proto": "tcp"}


def run_checks(src, stop=False):
    fails = []

    class Caught(Exception):
        pass

    def ok(cond, what):
        print(("  PASS " if cond else "  FAIL ") + what)
        if not cond:
            fails.append(what)
            if stop:
                raise Caught()
    try:
        checks(src, ok)
    except Caught:
        pass
    return fails


def checks(src, ok):
    P = load(src)
    D, RP = world(P)
    put = lambda row, was=None, pid="p1": P.api("POST", "/api/peers/update", {}, {"peer_id": pid, "forward": {"was": was, "row": row}}, D)
    R = lambda: P.roster_load(RP)
    rows = lambda pid="p1": R()["peers"][pid].get("forwards") or []
    # [1]
    for ch, field in (({"node": "n9"}, "node"), ({"port": 0}, "port"), ({"port": "80a"}, "port"), ({"port": 70000}, "port"), ({"to_port": ""}, "to_port"),
                      ({"proto": "sctp"}, "proto"), ({"to": "192.168.77.5"}, "to"), ({"to": "10.9.0.3"}, "to"), ({"to": "10.7.0.2"}, "to"), ({"to": "192.168.10.0"}, "to"), ({"to": "192.168.10.255"}, "to"),
                      ({"to": "nas"}, "to"), ({"src": []}, "src"), ({"src": None}, "src"), ({"src": ["fd00::1"]}, "src"), ({"src": ["office"]}, "src"),
                      ({"port": 53}, "port"), ({"port": 51820, "proto": "udp"}, "port"),
                      ({"src": ["10.%d.0.0/24" % (2 * i) for i in range(P.FWD_SRC_CAP + 1)]}, "src")):
        st, b = put(dict(ROW, **ch))
        ok(st == 400 and b.get("field") == field and b.get("error") and not rows(), "[1] refused at %s: %s (%s)" % (field, json.dumps(ch)[:60], b.get("error")))
    ok(put(ROW, pid="p3")[0] == 400 and not rows("p3"), "[1] a device without a WireGuard / AmneziaWG connection has no server to open on")
    for ch, word in (({"net_deps": {}}, "older version"), ({"net_mode": "bridge", "net_deps": {}}, "Docker"), (None, "hasn't reported")):
        keep = D["node_snaps"]["n1"]; D["node_snaps"]["n1"] = dict(keep, **ch) if ch else {}
        st, b = put(ROW); D["node_snaps"]["n1"] = keep
        ok(st == 400 and b["field"] == "node" and word in b["error"], "[1] a server that cannot: %s" % b.get("error"))
    st, b = put(dict(ROW, port="8081", src=["192.0.2.9/32", "198.51.100.0/25", "198.51.100.128/25"]))
    want = dict(ROW, src=["192.0.2.9", "198.51.100.0/24"])
    ok(st == 200 and rows() == [want] and b["data"].get("forwards") == [want], "[1] opened: cleaned, stored, and in the answer (%s)" % rows())
    ok(put(dict(ROW, port=8082, to="192.168.10.12", src=["0.0.0.0/0"]))[0] == 200 and rows()[1]["src"] == "any", "[1] an address behind it; the whole internet is «any»")
    ok(put(dict(ROW, port=8085, to="10.9.0.2"))[0] == 200 and rows()[2]["to"] == "10.9.0.2" and put(None, dict(WAS, port=8085))[0] == 200 and len(rows()) == 2,
       "[1] one of the device's own addresses on that server, chosen by name")
    st, b = put(ROW, pid="p2")
    ok(st == 400 and b["field"] == "port" and "laptop" in b["error"], "[1] another device's port on that server is refused by its name (%s)" % b.get("error"))
    ok(put(dict(ROW, proto="udp"))[0] == 200 and put(dict(ROW, node="n2"))[0] == 200 and len(rows()) == 4, "[1] the other protocol and the other server are no clash")
    ok(put(dict(ROW, to_port=8080), WAS)[0] == 200 and [r["to_port"] for r in rows()] == [8080, 80, 80, 80], "[1] a change replaces its own row, in its place")
    st, b = put(dict(ROW, to_port=9), dict(WAS, to="", to_port=80, src=["192.0.2.9/32"]))
    ok(st == 400 and b["code"] == "stale" and rows()[0]["to_port"] == 8080, "[1] a window that has the row as it was before another's edit writes nothing (%s)" % b.get("error"))
    st, b = put(ROW, dict(WAS, port=9999))
    ok(st == 400 and b["code"] == "stale" and len(rows()) == 4, "[1] a row closed meanwhile: nothing is written (%s)" % b.get("error"))
    ok(put(None, dict(WAS, proto="udp"))[0] == 200 and len(rows()) == 3, "[1] closed: that row only")
    for i in range(P.FWD_CAP - 3):
        put(dict(ROW, port=9100 + i))
    st, b = put(dict(ROW, port=9200))
    ok(st == 400 and len(rows()) == P.FWD_CAP, "[1] at most %d on a device (%s)" % (P.FWD_CAP, b.get("error")))
    r = R(); r["peers"]["p1"]["forwards"] = [dict(ROW, node="n9"), ROW]
    got, err = P.forward_save(r, P.nodes_load(D["nodes_path"]), D, "p1", None, dict(ROW, port=8083))
    ok(not err and [(x["node"], x["port"]) for x in got] == [("n1", 8081), ("n1", 8083)], "[1] forward_save itself leaves out a row of a server the device has left, before the cap counts (%s)" % (err or got))
    log = open(P.events_path(RP)).read()
    ok(all(w in log for w in ("Opened a port", "Changed an open port", "Closed a port")), "[1] each is in the activity log")
    # [2]
    r = R(); r["peers"]["p1"]["routes"] = []; P.roster_save(RP, r)
    w82 = next(x for x in rows() if x["port"] == 8082)
    ok(put(dict(w82, src=["192.0.2.77"]), w82)[0] == 200 and put(dict(w82, port=8099))[0] == 400, "[1] an address no longer carried may stay through an edit, and not be entered anew")
    r = R(); r["peers"]["p1"]["routes"] = ["192.168.10.0/24"]; r["peers"]["p1"]["forwards"].append(dict(ROW, node="n8")); P.roster_save(RP, r)
    ok(put(None, dict(WAS, port=9100))[0] == 200 and "n8" not in {x["node"] for x in rows()}, "[1] a row of a server the device has left goes with the next save")
    n = len(rows())
    P.api("POST", "/api/peers/update", {}, {"peer_id": "p1", "title": "laptop 2"}, D)
    ok(len(rows()) == n, "[2] a rename keeps them")
    r = R(); P.peer_set(r, "p1", {"targets": [TG("10.9.0.2")]}, 5)
    ok({x["node"] for x in r["peers"]["p1"]["forwards"]} == {"n1"}, "[2] off a server: its rows go")
    P.peer_set(r, "p1", {"targets": [TG("10.9.0.2"), TG("10.7.0.2", "n2")]}, 6)
    ok({x["node"] for x in r["peers"]["p1"]["forwards"]} == {"n1"}, "[2] …and do not come back with it")
    r["peers"]["p1"]["forwards"].append(dict(ROW, node="n2", port=7))
    P.peer_set(r, "p1", {"targets": [TG("10.9.0.2"), TG("10.7.0.2", "n2")]}, 7)
    ok({x["node"] for x in r["peers"]["p1"]["forwards"]} == {"n1", "n2"}, "[2] a save that keeps both servers keeps both")
    # [3]
    r = R(); r["peers"]["p1"]["forwards"] = [dict(ROW), dict(ROW, port=8082, to="192.168.10.12", src="any"), dict(ROW, node="n2")]
    s1 = D["node_snaps"]["n1"]
    full = lambda rr, s=s1: P.forwards_for_node(rr, "n1", P.desired_for_node(rr, "n1", s), s)
    wire = lambda rr, s=s1: [{k: v for k, v in x.items() if k != "v"} for x in full(rr, s)]
    ok(wire(r) == [{"port": 8081, "proto": "tcp", "ip": "10.9.0.2", "to_port": 80, "src": ["192.0.2.9"]},
                   {"port": 8082, "proto": "tcp", "ip": "192.168.10.12", "to_port": 80, "src": "any"}], "[3] this node's rows, as it takes them (%s)" % wire(r))
    r2 = json.loads(json.dumps(r)); r2["peers"]["p1"]["forwards"][0]["src"] = ["192.0.2.10"]
    ok(full(r)[0]["v"] != full(r2)[0]["v"] and full(r)[1]["v"] == full(r2)[1]["v"], "[3] a row's name changes with what it says, and only then")
    s2 = snap(); s2["interfaces"]["wg1"] = {"meta": {"subnet": "10.8.0.0/24", "address": "10.8.0.1/24", "listen_port": 51821}, "peers": []}
    r2["peers"]["p1"].update(targets=[TG("10.9.0.2"), TG("10.8.0.2", iface="wg1")], forwards=[dict(ROW), dict(ROW, port=8085, to="10.8.0.2")])
    ok([x["ip"] for x in wire(r2, s2)] == ["10.9.0.2", "10.8.0.2"], "[3] two connections: the row's own address, or the first (%s)" % wire(r2, s2))
    ok(wire(r, dict(s1, net_deps={"panel": ""})) == [], "[3] nothing for a node that cannot")
    judged = lambda rr: [(p, x["port"], w) for p, x, w, _ in P.forwards_judged(rr, "n1", P.desired_for_node(rr, "n1", s1))]
    r["peers"]["p2"]["forwards"] = [dict(ROW)]
    ok(judged(r) == [("p1", 8081, ""), ("p1", 8082, ""), ("p2", 8081, "dup:p1")] and len(wire(r)) == 2, "[3] two devices on one port: the older keeps it (%s)" % judged(r))
    r["peers"]["p1"]["disabled"] = True
    ok(judged(r) == [("p1", 8081, "cut"), ("p1", 8082, "cut"), ("p2", 8081, "")], "[3] a blocked device's ports close, and hold nothing (%s)" % judged(r))
    r["peers"]["p1"].pop("disabled"); r["peers"]["p1"]["routes"] = []
    ok(("p1", 8082, "not_carried") in judged(r) and len(wire(r)) == 1, "[3] an address no longer behind it closes (%s)" % judged(r))
    call = '**({"fwd": _fwds} if (_fwds := forwards_for_node(roster, _rid, desired, snap, _fown)) else {}),'
    ok(src.count(call) == 1, "[3] the key is in the sync reply only while there is a row")
    # [4]
    D, RP = world(P)
    put(ROW)
    view = lambda: P.api("POST", "/api/peers/forwards", {}, {"peer_id": "p1"}, D)[1]["data"]
    before = open(RP).read(); v = view()
    ok([x["node"] for x in v["nodes"]] == ["n1", "n2"] and v["nodes"][0]["nets"] == ["192.168.10.0/24"] and v["nodes"][0]["ip"] == "10.9.0.2" and v["nodes"][0]["sub"] == "10.9.0.0/24"
       and v["rows"][0]["st"] == "opening" and open(RP).read() == before, "[4] the servers and their networks; «opening» until the node answers; read-only (%s)" % v)
    name = lambda n="n1": next(w["v"] for _p, x, _h, w in P.forwards_judged(R(), "n1", P.desired_for_node(R(), "n1", D["node_snaps"][n])) if x["port"] == 8081)
    said = lambda st, **kw: D["node_snaps"]["n1"].update(fwd={"at": "198.51.100.7", "rows": [dict({"port": 8081, "proto": "tcp", "v": name(), "st": st}, **kw)]})
    said("taken", by="nginx")
    ok((view()["rows"][0]["st"], view()["rows"][0].get("by")) == ("taken", "nginx"), "[4] the node's own word, and who holds the port")
    said("open")
    ok(view()["rows"][0]["st"] == "open", "[4] open")
    for st in ("down", "no_route", "failed"):
        said(st)
        ok(view()["rows"][0]["st"] == st, "[4] …and «%s»" % st)
    said("open", v="0" * 12)
    ok(view()["rows"][0]["st"] == "opening", "[4] a word on the row before an edit is not one on this row")
    said("open")
    ok("/api/peers/forwards" in P._READ_POST and "/api/peers/forwards" in P._LOCKLESS_POST and "path not in _READ_POST:\n            _invalidate_state_cache()" in src,
       "[4] asked every few seconds, it takes no lock and leaves /api/state's cache")
    D["node_seen"]["n1"] -= 3600
    ok(view()["rows"][0]["st"] == "offline", "[4] a node not syncing: unknown, not «open»")
    r = R(); r["peers"]["p1"]["disabled"] = True; P.roster_save(RP, r)
    ok(view()["rows"][0]["st"] == "offline", "[4] …and not «closed» for a device blocked since: the node has not heard of it")
    D["node_seen"]["n1"] += 3600
    ok(view()["rows"][0]["st"] == "cut", "[4] …which it is once the node syncs")
    r = R(); r["peers"]["p1"].pop("disabled"); P.roster_save(RP, r)
    D["node_snaps"]["n1"]["fwd"] = {"rows": "junk"}
    ok(view()["rows"][0]["st"] == "opening", "[4] a malformed report breaks nothing")
    said("open"); nodes = P.nodes_load(D["nodes_path"]); nodes["n3"] = {"id": "n3", "name": "n3", "ifaces": {}, "failover_of": "n1"}; P.nodes_save(D["nodes_path"], nodes)
    D["node_snaps"]["n3"] = dict(snap(), fwd={"rows": [{"port": 8081, "proto": "tcp", "v": name(), "st": "taken"}]}); D["node_seen"]["n3"] = int(time.time())
    ok(view()["rows"][0].get("mirror") == ["n3"] and view()["rows"][0]["st"] == "open", "[4] a failover node that could not open it is named beside the row (%s)" % view()["rows"])
    D["node_snaps"]["n3"]["fwd"]["rows"][0]["st"] = "open"
    ok("mirror" not in view()["rows"][0], "[4] …and not once it has (%s)" % view()["rows"])
    said("taken")
    ok(view()["rows"][0].get("mirror_open") == ["n3"] and "mirror" not in view()["rows"][0], "[4] open on the failover node alone: said (%s)" % view()["rows"])
    # [5]
    D, RP = world(P)
    put(ROW); put(dict(ROW, port=9000, proto="udp"))
    ports = P._node_ports(D, P.nodes_load(D["nodes_path"]), "n1")
    ok(9000 in ports and 8081 not in ports, "[5] a UDP row is a claim on the port, a TCP one is not (%s)" % sorted(ports))
    # [6]
    nn = P.nodes_load(D["nodes_path"])
    put(dict(ROW, node="n2", port=7001)); r = R()
    P.load_sub_escrow = P.load_sub_users = lambda deps: {}
    P.load_sub_blobs = lambda deps, uid: {}
    plan = P.transfer_plan({"now": lambda: 0}, nn, "n1", {}, {}, r)
    ok([x["port"] for x in plan["peers"]["p1"].get("forwards") or []] == [8081, 9000] and len(r["peers"]["p1"]["forwards"]) == 3,
       "[6] a Node Transfer carries that node's rows and leaves ours alone (%s)" % plan["peers"]["p1"].get("forwards"))
    r["peers"]["p1"]["forwards"] = [x for x in r["peers"]["p1"]["forwards"] if x["node"] == "n1"]
    plan = P.transfer_plan({"now": lambda: 0}, nn, "n2", {}, {}, r)
    ok("forwards" not in plan["peers"]["p1"], "[6] …and a node with none of its rows carries none (%s)" % plan["peers"]["p1"].get("forwards"))
    p = {"targets": [TG("10.9.0.2", "na")], "forwards": [dict(ROW, node="na"), dict(ROW, node="na", port=8082)], "id": "x", "pubkey": K("A")}
    pair = lambda: {"na": {"id": "na", "name": "na", "ifaces": {"wg0": {}}}, "nb": {"id": "nb", "name": "nb", "ifaces": {"wg0": {}}, "failover_of": "na"}}   # a take-over empties it
    try:
        P.failover_takeover(pair(), {"users": {}, "peers": {"x": p}}, "na", "nb", (["wg0"], [], [], []), {})
    except Exception as e:
        ok(False, "[6] take-over raised %r" % e)
    ok({x["node"] for x in p["forwards"]} == {"nb"}, "[6] a take-over moves the rows with the device (%s)" % p["forwards"])
    p = {"targets": [TG("10.9.0.2", "na"), TG("10.8.0.2", "na", "wg1")], "id": "x", "pubkey": K("A"),
         "forwards": [dict(ROW, node="na"), dict(ROW, node="na", port=8085, to="10.8.0.2")]}
    P.failover_takeover(pair(), {"users": {}, "peers": {"x": p}}, "na", "nb", (["wg0"], [], [], []), {})
    ok({x["port"]: x["node"] for x in p["forwards"]} == {8081: "nb", 8085: "na"}, "[6] …each with the connection it leads to (%s)" % p["forwards"])
    # [7]
    r = R(); now = 1e6
    probe = lambda pid, a, rr: P.net_probe_refusal(rr, pid, "n1", a, 80, D["node_snaps"]["n1"], 1, 30)
    ok(probe("p1", "10.9.0.2", r)[0] is None and probe("p1", "10.9.0.3", r)[0] == "not_carried", "[7] the device's own address, not a neighbour's (%s)" % (probe("p1", "10.9.0.2", r),))
    r["peers"]["p1"].pop("forwards")
    ok(probe("p1", "10.9.0.2", r)[0] == "not_carried", "[7] …and not where no port leads to it")

    # [8]
    D, RP = world(P)
    P.panel_service_health = lambda ttl=20: {}
    here = os.uname().nodename
    D["panel_settings"] = {"access": {"panel": {"host": "0.0.0.0", "port": 2053}, "sub": {"host": "0.0.0.0", "port": 8444}}}
    nn = lambda: P.nodes_load(D["nodes_path"])
    tcp = lambda: {p: w["error"] for (x, p), w in P._fwd_own(D, nn(), "n1").items() if x == "tcp"}
    ok(tcp() == {}, "[8] a node elsewhere has none of the panel's own ports (%s)" % tcp())
    ok(put(dict(ROW, port=8444))[0] == 200, "[8] …so the page's port can be opened there")
    D["node_snaps"]["n1"]["hostname"] = here
    ok(tcp() == {}, "[8] …nor has one that only shares the panel's host name (%s)" % tcp())
    D["node_snaps"]["n1"]["node_ips"] = ["127.0.0.1"]        # an address this machine has
    ok(tcp() == {80: "the panel", 2053: "the panel", 8444: "the subscription page"}, "[8] the panel's own server: its port, the page's, 80 — listening or not (%s)" % tcp())
    D["panel_settings"]["access"]["tls"] = {"mode": "custom"}
    ok(80 not in tcp(), "[8] a certificate that is not renewed through port 80 leaves it free")
    D["panel_settings"]["access"].pop("tls")
    v = view()["rows"][0]
    ok(v["st"] == "own" and v["by"].get("error_key") == "the subscription page", "[8] a row already there closes, and says whose port it is (%s)" % v)
    sent = lambda: P.forwards_for_node(R(), "n1", P.desired_for_node(R(), "n1", D["node_snaps"]["n1"]), D["node_snaps"]["n1"], lambda: P._fwd_own(D, nn(), "n1"))
    ok(sent() == [], "[8] …and the node is not told to open it (%s)" % sent())
    for port, who in ((8444, "the subscription page"), (2053, "the panel")):
        st, b = put(dict(ROW, port=port), pid="p2")
        ok(st == 400 and b["field"] == "port" and who in b["error"] and not rows("p2"), "[8] refused at the save (%s)" % b.get("error"))
    ok(put(dict(ROW, port=8444, proto="udp"))[0] == 200 and [x["proto"] for x in sent()] == ["udp"], "[8] the same number on UDP is free (%s)" % sent())
    ok(put(dict(ROW, port=8444, proto="udp", to_port=81), {"node": "n1", "port": 8444, "proto": "udp"})[0] == 200, "[8] a UDP row is not in its own way")
    D["panel_settings"]["access"]["sub"]["host"] = "127.0.0.1"
    ok(8444 not in tcp(), "[8] behind a proxy, on loopback: not the page's port (%s)" % tcp())
    D["panel_settings"]["access"]["sub"]["host"] = "0.0.0.0"
    P.panel_service_health = lambda ttl=20: {"sub": {"present": False}}
    ok(8444 not in tcp(), "[8] no subscription page installed: its port is free (%s)" % tcp())
    P.panel_service_health = lambda ttl=20: {}
    put(dict(ROW, port=9001, proto="udp")); D["node_snaps"]["n1"]["interfaces"]["wg7"] = {"meta": {"listen_port": 9001}, "peers": []}
    v = next(x for x in view()["rows"] if x["port"] == 9001)
    ok((v["st"], v["by"]) == ("own", "wg7") and 9001 not in [x["port"] for x in sent()], "[8] an interface that came later has its port (%s)" % v)
    D["node_snaps"]["n1"]["hostname"] = "elsewhere"
    nodes = nn(); nodes["n3"] = {"id": "n3", "name": "n3", "ifaces": {}, "failover_of": "n1"}; P.nodes_save(D["nodes_path"], nodes)
    v3 = next(w["v"] for _p, x, _h, w in P.forwards_judged(R(), "n1", P.desired_for_node(R(), "n1", snap())) if (x["port"], x["proto"]) == (8444, "tcp"))
    D["node_snaps"]["n3"] = dict(snap(), hostname=here, node_ips=["127.0.0.1"], fwd={"rows": [{"port": 8444, "proto": "tcp", "v": v3, "st": "open"}]}); D["node_seen"]["n3"] = int(time.time())
    v = next(x for x in view()["rows"] if (x["port"], x["proto"]) == (8444, "tcp"))
    ok(v["st"] == "opening" and v.get("mirror") == ["n3"], "[8] the page is on the failover node: open here, named there (%s)" % v)


def main():
    if "--perturb" in sys.argv:
        missed, only = [], [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]
        for name, (old, new) in PLANTS.items():
            if only and name not in only:
                continue
            if SRC.count(old) != 1:
                print("PLANT %-14s anchor missing — fix the plant" % name); missed.append(name); continue
            try:
                f = run_checks(SRC.replace(old, new), stop=True)
            except Exception as e:                       # a plant that breaks the code shows nothing about the check
                print("PLANT %-14s raised %r — fix the plant" % (name, e)); missed.append(name); continue
            print("PLANT %-14s %s" % (name, ("RED  (" + f[0][:150] + ")") if f else "GREEN — NOT CAUGHT"))
            if not f:
                missed.append(name)
        print("perturb:", "all caught" if not missed else "MISSED " + ", ".join(missed))
        return 1 if missed else 0
    f = run_checks(SRC)
    print("port_forward_panel_selftest:", "PASS" if not f else "FAIL (%d)" % len(f))
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main())
