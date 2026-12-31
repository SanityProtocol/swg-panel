#!/usr/bin/env python3
"""Self-test — a port of the server that leads to a device, or to an address in a network behind it (1.8.14): the panel's half.

  [1] the door, POST /api/peers/update {forward}: every refusal names its field; a row is added, changed, closed one at a time;
      a stale window changes nothing, one that has the row as it was before another's edit included; an address that stopped being
      carried may stay through an edit; the same port on the other protocol, node or after a change is no clash with itself
  [2] peer_set keeps the rows through a save that says nothing of them; a row goes with the device's last deployment on its
      node and does not come back with it
  [3] the sync reply: the row as the node takes it; nothing for a node that cannot (old, bridge) or has none; a blocked device,
      a network no longer carried and a port two devices name are held back, the older device keeping it; a device with two
      connections there: the port leads to the one the row names, or to the first
  [4] what the window shows, POST /api/peers/forwards: the node's own word on this very row, the panel's reason before it, and
      «not syncing» before both; a failover node beside it, where it differs; it changes nothing, /api/state's cache included
  [5] a UDP row is a claim in _node_ports, a TCP row is not
  [6] a take-over moves the rows with the device; a Node Transfer carries that node's rows and no other's
  [7] the connection test takes the device's own address only where a port leads to it
  [8] ports of our own programs are never opened: the panel's, the page's, 80 but for the three kinds of certificate that need nothing there
  [9] a port names the connection it leads to: it follows a new address, and closes and says so when that connection is removed; a
      device with one connection names none, and its port goes with it to another interface
  [10] a row that can't be read is left out alone: the node's sync answers 200 with its peers and the other ports, whatever is stored
  [11] a save sent again because its answer was lost is done, not refused, and written once
  [12] a connection added back opens the port that names it, and Activity says so, at each of the three doors that add one
  [13] a csqtt / WDTT device: the address its server reports, on the tunnel it is on; none yet, blocked, over its volume, a server that
      can't say which: closed; beside a WireGuard connection each row keeps to its own; a failover node it isn't on is not named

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
    "own-mirror":   ('                it = said(b, judged[b][i][3]) or {}\n', '                it = said(b, judged[nid][i][3]) or {}\n'),
    "own-mirror-says": ('!= "no_addr" and (judged[b][i][2] or it.get("st")):', '!= "no_addr" and it.get("st"):'),
    "own-sameip":   ('    return IN_DOCKER or not ips or any(map(mine, ips))', '    return True'),
    "own-http":     ('not in ("cf15", "selfsigned"):', '!= "-":'),
    "own-skip":     ('not in ("cf15", "selfsigned"):', 'in ("", "letsencrypt", "letsencrypt-ip"):'),
    "own-dns":      ('not in ("cf15", "selfsigned"):', 'not in ("cf15", "selfsigned", "cloudflare"):'),
    "own-why":      ('port == 80 and _h == perr("the panel"):', 'port == 80 and _h:'),
    "own-chosen":   ('        return (conns[via], "") if conns[via] else', '        return (next(iter(conns.values())), "") if conns[via] else'),
    "to-chosen":    ('    if to and to in conns.values():              # its own', '    if False:              # its own'),
    "to-kept":      ('    if to and not (was and (was["node"], was.get("to")) == (nid, to)):', '    if to:'),
    "conn-one":     ('    if len(conns) < 2:                           # only', '    if False:                           # only'),
    "conn-late":    ('    if to:\n        via = ""\n    if via and via not in conns:', '    if to or len(conns) < 2:\n        via = ""\n    if via and via not in conns:'),
    "back-add":     ("                  f\"{target['node']}/{target['iface']}\")\n        _fwd_back_log(roster_path, roster, pid, p)\n", "                  f\"{target['node']}/{target['iface']}\")\n"),
    "back-window":  ("f\"{t['node']}/{t['iface']}\")\n        _fwd_back_log(roster_path, roster, pid, p)\n", "f\"{t['node']}/{t['iface']}\")\n"),
    "back-adopt":   ('            _fwd_back_log(roster_path, roster, pid, existing)\n', '            pass\n'),
    "back-any":     (' and via not in _fwd_conns(was, r["node"]):', ':'),
    "miss-unsaid":  ('"at": at, "miss": miss, ', '"at": at, "miss": [], '),
    "card-blind":   ('    if main and cards.get(at, wan) != wan:\n', '    if False:\n'),
    "card-any":     ('    if main and cards.get(at, wan) != wan:\n', '    if main and at not in main:\n'),
    "card-nomain":  ('    if main and cards.get(at, wan) != wan:\n        return node_public_ip({"node_ips": main}) or main[0], [at]\n',
                     '    if cards.get(at, wan) != wan:\n        return node_public_ip({"node_ips": main}) or (main or [""])[0], [at]\n'),
    "card-first":   ('        return node_public_ip({"node_ips": main}) or main[0], [at]\n', '        return main[0], [at]\n'),
    "card-unnamed": ('        return node_public_ip({"node_ips": main}) or main[0], [at]\n', '        return node_public_ip({"node_ips": main}) or main[0], []\n'),
    "miss-junk":    ('    return [a for a in got if isinstance(a, str)][:8] if isinstance(got, list) else []\n', '    return got[:8] if got else []\n'),
    "conn-gone":    ('    if via and via not in conns:\n        return "", "no_conn"\n', '    if via not in conns:\n        via = ""\n'),
    "conn-any":     ('    if via and via not in conns:                 # before the next line: with one connection left, the port would lead to that one\n        return no("to", _FWD_STALE)\n', ''),
    "conn-blank":   ('        elif isinstance(t.get("ip"), str) and t["ip"]:\n', '        elif True:\n            t = dict(t, ip=t.get("ip") or "-")\n'),
    "conn-last":    ('            out.setdefault(t["iface"], t["ip"].split("/")[0])', '            out[t["iface"]] = t["ip"].split("/")[0]'),
    "row-stops":    ('        except Exception as e:\n            ip, why = "", "bad"\n', '        except ZeroDivisionError as e:\n            ip, why = "", "bad"\n'),
    "row-range":    ('    if not (1 <= r["port"] <= 65535 and 1 <= r["to_port"] <= 65535 and', '    if not ('),
    "all-stops":    ('    except Exception as e:                       # the open ports are left out', '    except KeyError as e:                       # the open ports are left out'),
    "again-stale":  ('    if isinstance(raw, dict) and (old is None or stale):', '    if False:'),
    "again-logged": ('        if "forwards" in changed and _fw != forward_rows(p):', '        if "forwards" in changed:'),
    "old-taken":    ("    why = forward_node_why(snap)\n    if why:\n        return no(", "    why = forward_node_why(snap)\n    if False:\n        return no("),
    "stale-adds":   ('        if old is None or raw is not None and any(', '        if old is not None and raw is not None and any('),
    "stale-over":   ('any(k in was and was[k] != (old.get(k) or "") for k in ("iface", "to", "to_port", "src"))', 'False'),
    "save-left":    ('    rows = [r for r in forward_rows(p) if r["node"] in _fwd_nodes(p)]\n', '    rows = forward_rows(p)\n'),
    "no-cap":       ("    if old is None and len(rows) >= FWD_CAP:", "    if False:"),
    "wire-old":     ('    if not isinstance(nd, dict) or not nd.get("fwd"):\n        return []\n', ''),
    "wire-dup":     ('            if hit:\n                why = "dup:" + hit\n            else:', '            if False:\n                why = "dup:" + hit\n            else:'),
    "wire-cut":     ('        return "", "cut"\n', '        return "10.9.0.2", ""\n'),
    "wire-unsent":  ('**({"fwd": _fwds} if (_fwds := forwards_for_node(roster, _rid, desired, snap, _fown)) else {}),', ''),
    "view-stale":   ('            elif not fresh(nid):\n                e["st"] = "offline"\n', ''),
    "view-late":    ('            elif not fresh(nid):\n                e["st"] = "offline"\n', '            elif not held and not fresh(nid):\n                e["st"] = "offline"\n'),
    "view-oldword": ('all(x.get(k) == w[k] for k in ("port", "proto", "v"))', 'all(x.get(k) == w[k] for k in ("port", "proto"))'),
    "view-mirror":  ('                e["mirror"] = shut\n', '                pass\n'),
    "view-mirror-off": ('                elif not fresh(b):\n', '                elif False:\n'),
    "view-mirror-quiet": ('                elif judged[b][i][2] != "no_addr" and (judged[b][i][2] or it.get("st")):', '                elif judged[b][i][2] != "no_addr":'),
    "view-mirror-open": ('                e["mirror_open"] = on\n', '                pass\n'),
    "read-drops":   ('_READ_POST = frozenset({"/api/peers/forwards"})', '_READ_POST = frozenset()'),
    "claim-none":   ('    for p, who in (() if skip == FWD_ROWS else _fwd_claims(deps, nodes, nid).items()):   # a port', '    for p, who in ():   # a port'),
    "claim-tcp":    ('            if "udp" in _fwd_protos(r["proto"])}', '            }'),
    "over-left":    ('                    r["node"] = bid\n        ys = _p2p_yields(p)', '                    pass\n        ys = _p2p_yields(p)'),
    "over-other":   ('if (r.get("iface") or first) in went and not _have', 'if not _have'),
    "xfer-all":     ('        moved.pop("forwards", None)     # …and only this node\'s open ports\n', ''),
    "xfer-none":    ('            moved["forwards"] = forward_rows(p, nid)\n', '            pass\n'),
    "keyless-any":  ('        if "nets" not in row:\n            return "", "two_tunnels" if _keyless_runs(row) else "no_addr"\n', ''),
    "keyless-off":  ('"two_tunnels" if _keyless_runs(row) else "no_addr"', '"two_tunnels"'),
    "keyless-many": ('    a = "" if h.get("by") == "" and pe.get("extra_ips") else by or ip or raw\n', '    a = by or ip or raw\n'),
    "keyless-wg":   ('        return (raw if h.get("dev") == "raw" else ip), ""\n', '        return ip, ""\n'),
    "keyless-cut":  ('            if not access_cut(p, u, now_):      # csqtt', '            if True:      # csqtt'),
    "keyless-jump": ('            keyless.setdefault(t["iface"], _keyless_addr(p, t, snap or {})[0])\n', '            if _keyless_addr(p, t, snap or {})[0]:\n                keyless.setdefault(t["iface"], _keyless_addr(p, t, snap or {})[0])\n'),
    "keyless-order": ('    return {**out, **{i: a for i, a in keyless.items() if i not in out}}\n', '    return {**keyless, **out}\n'),
    "keyless-named": ('        via = first                              # csqtt', '        pass                              # csqtt'),
    "keyless-nets": ('                    ents[t["iface"]] = [""] + (ent["nets"] if ent.get("iface") == t["iface"] else [])', '                    ents[t["iface"]] = [""]'),
    "keyless-mirror": ('elif judged[b][i][2] != "no_addr" and (', 'elif ('),
    "keyless-snap": ('        return [w for _pid, _r, _why, w in forwards_judged(roster, nid, desired, own, snap) if w]', '        return [w for _pid, _r, _why, w in forwards_judged(roster, nid, desired, own) if w]'),
    "keyless-typed": ('    if to and to in conns.values():', '    if to in conns.values():'),
    "keyless-via":  ('"via": ent.get("iface") or ""', '"via": ""'),
    "probe-always": ('    if any(not r.get("to") for r in forward_rows(p, nid)):             # the device', '    if True:             # the device'),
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


ROW = {"node": "n1", "port": 8081, "proto": "tcp", "iface": "", "to": "", "to_port": 80, "src": ["192.0.2.9"]}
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
    ok(put(dict(ROW, node="n2"), pid="p2")[0] == 400 and not rows("p2"), "[1] a server the device is not on")
    for ch, word in (({"net_deps": {}}, "older version"), ({"net_mode": "bridge", "net_deps": {}}, "Docker"), (None, "hasn't reported")):
        keep = D["node_snaps"]["n1"]; D["node_snaps"]["n1"] = dict(keep, **ch) if ch else {}
        st, b = put(ROW); D["node_snaps"]["n1"] = keep
        ok(st == 400 and b["field"] == "node" and word in b["error"], "[1] a server that cannot: %s" % b.get("error"))
    st, b = put(dict(ROW, port="8081", src=["192.0.2.9/32", "198.51.100.0/25", "198.51.100.128/25"]))
    want = dict(ROW, src=["192.0.2.9", "198.51.100.0/24"])
    ok(st == 200 and rows() == [want] and b["data"].get("forwards") == [want], "[1] opened: cleaned, stored, and in the answer (%s)" % rows())
    ok(put(dict(ROW, port=8082, to="192.168.10.12", src=["0.0.0.0/0"]))[0] == 200 and rows()[1]["src"] == "any", "[1] an address behind it; the whole internet is «any»")
    ok(put(dict(ROW, port=8085, to="10.9.0.2"))[0] == 200 and (rows()[2]["to"], rows()[2]["iface"]) == ("", "") and put(None, dict(WAS, port=8085))[0] == 200 and len(rows()) == 2,
       "[1] the device's own address typed in is the device itself")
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
    r2["peers"]["p1"].update(targets=[TG("10.9.0.2"), TG("10.8.0.2", iface="wg1")], forwards=[dict(ROW), dict(ROW, port=8085, iface="wg1")])
    ok([x["ip"] for x in wire(r2, s2)] == ["10.9.0.2", "10.8.0.2"], "[3] two connections: the one the row names, or the first (%s)" % wire(r2, s2))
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
    ok([x["node"] for x in v["nodes"]] == ["n1", "n2"] and v["nodes"][0]["nets"] == ["192.168.10.0/24"] and v["nodes"][0]["conns"] == [["wg0", "10.9.0.2", "10.9.0.0/24"]]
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
    at = lambda: (view()["nodes"][0]["at"], view()["nodes"][0]["miss"])
    D["node_snaps"]["n1"].update(node_ips=["10.0.0.2", "8.8.4.4"], fwd={"at": "10.0.0.2", "rows": []})
    ok(at() == ("8.8.4.4", []), "[4] behind a provider's NAT: the public address, nothing to say (%s)" % (at(),))
    D["node_snaps"]["n1"]["fwd"].update(at="1.1.1.1", miss=["8.8.4.4"])
    ok(at() == ("1.1.1.1", ["8.8.4.4"]), "[4] a public address the main card doesn't have: named as one that doesn't answer, never given to a visitor (%s)" % (at(),))
    for junk in ("8.8.4.4", 7, [7, None], {"a": 1}):
        D["node_snaps"]["n1"]["fwd"]["miss"] = junk
        ok(at() == ("1.1.1.1", []), "[4] …a malformed one breaks nothing (%r)" % (junk,))
    N1, was = D["node_snaps"]["n1"], P.nodes_load(D["nodes_path"])
    def cards(at, *pairs, wan="eth0", fwd=None):               # clients dial `at`; the node has the pairs (device, address); fwd None = no port yet
        n = P.nodes_load(D["nodes_path"]); n["n1"]["endpoint_host"] = at; P.nodes_save(D["nodes_path"], n)
        N1.update(node_ips=[a for _d, a in pairs], node_ip_ifaces=[{"ip": a, "iface": d} for d, a in pairs], wan_iface=wan, fwd=fwd)
        v = view()["nodes"][0]
        return v["at"], v["miss"]
    own = {"at": "10.0.0.2", "rows": []}
    for fwd in (own, None):
        ok(cards("192.168.77.9", ("eth0", "10.0.0.2"), ("eth1", "192.168.77.9"), fwd=fwd) == ("10.0.0.2", ["192.168.77.9"]), "[4] clients dial the second card: the main card's address is given, that one is named, before the first port too")
        ok(cards("8.8.4.4", ("eth0", "10.0.0.2"), ("eth1", "8.8.4.4"), fwd=fwd) == ("10.0.0.2", ["8.8.4.4"]), "[4] …a public address on it too")
    ok(cards("192.168.77.9", ("eth0", "10.0.0.2"), ("eth0", "8.8.4.4"), ("eth1", "192.168.77.9")) == ("8.8.4.4", ["192.168.77.9"]), "[4] …the main card's public address before its private one")
    ok(cards("8.8.4.4", ("eth0", "10.0.0.2"), fwd=own) == ("8.8.4.4", []), "[4] an address no card has is the provider's: given as it is")
    ok(cards("10.0.0.3", ("eth0", "10.0.0.2"), ("eth0", "10.0.0.3"), fwd=own) == ("10.0.0.3", []), "[4] a second address of the main card is one of its ports'")
    ok(cards("n1.example.org", ("eth0", "10.0.0.2"), ("eth1", "192.168.77.9"), fwd=own) == ("n1.example.org", []), "[4] a host name is given as it is")
    ok(cards("192.168.77.9", ("eth1", "192.168.77.9")) == ("192.168.77.9", []), "[4] a main card with no address of its own: nothing better to give")
    for junk in ("x", 7, [7, None, {"ip": 7}, {}], {"a": 1}):
        N1["node_ip_ifaces"] = junk
        ok(at() == ("192.168.77.9", []), "[4] …a malformed list breaks nothing (%r)" % (junk,))
    P.nodes_save(D["nodes_path"], was); [N1.pop(k) for k in ("node_ip_ifaces", "wan_iface")]
    D["node_snaps"]["n1"]["node_ips"] = ["192.0.2.1"]
    said("open"); nodes = P.nodes_load(D["nodes_path"]); nodes["n3"] = {"id": "n3", "name": "n3", "ifaces": {}, "failover_of": "n1"}; P.nodes_save(D["nodes_path"], nodes)
    D["node_snaps"]["n3"] = dict(snap(), fwd={"rows": [{"port": 8081, "proto": "tcp", "v": name(), "st": "taken"}]}); D["node_seen"]["n3"] = int(time.time())
    ok(view()["rows"][0].get("mirror") == ["n3"] and view()["rows"][0]["st"] == "open", "[4] a failover node that could not open it is named beside the row (%s)" % view()["rows"])
    D["node_snaps"]["n3"]["fwd"]["rows"][0]["st"] = "open"
    ok("mirror" not in view()["rows"][0], "[4] …and not once it has (%s)" % view()["rows"])
    D["node_snaps"]["n3"]["fwd"]["rows"][0]["v"] = "0" * 12
    ok("mirror" not in view()["rows"][0] and "mirror_off" not in view()["rows"][0], "[4] …nor before it has answered for this very row (%s)" % view()["rows"])
    D["node_snaps"]["n3"]["fwd"]["rows"][0].update(v=name(), st="taken"); D["node_seen"]["n3"] -= 3600
    ok(view()["rows"][0].get("mirror_off") == ["n3"] and "mirror" not in view()["rows"][0], "[4] one that isn't syncing: not known, whatever it said last (%s)" % view()["rows"])
    D["node_seen"]["n3"] += 3600; D["node_snaps"]["n3"]["fwd"]["rows"][0]["st"] = "open"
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
         "forwards": [dict(ROW, node="na"), dict(ROW, node="na", port=8085, iface="wg1")]}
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
    for mode in P.TLS_MODES:
        D["panel_settings"]["access"]["tls"] = {"mode": mode}
        ok((80 in tcp()) == (mode not in ("cf15", "selfsigned")), "[8] port 80 with the certificate mode «%s» (%s)" % (mode, tcp()))
    st, b = put(dict(ROW, port=80)); D["panel_settings"]["access"]["tls"] = {"mode": ""}; st2, b2 = put(dict(ROW, port=80))
    ok(st2 == 400 and "certificates" in b2["error"], "[8] …kept for the certificates it says so (%s)" % b2.get("error"))
    if st == 200:
        put(None, dict(WAS, port=80))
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
    D["node_snaps"]["n1"]["interfaces"]["wg7"]["meta"]["listen_port"] = 80; D["panel_settings"]["access"]["tls"] = {"mode": "cf15"}
    b80 = put(dict(ROW, port=80, proto="both"))[1]
    ok("wg7" in b80.get("error", "") and "certificates" not in b80["error"], "[8] port 80 held by an interface: its name, not the certificates (%s)" % b80.get("error"))
    D["node_snaps"]["n1"]["interfaces"]["wg7"]["meta"]["listen_port"] = 9001; D["panel_settings"]["access"].pop("tls")
    ok((v["st"], v["by"]) == ("own", "wg7") and 9001 not in [x["port"] for x in sent()], "[8] an interface that came later has its port (%s)" % v)
    D["node_snaps"]["n1"]["hostname"] = "elsewhere"
    nodes = nn(); nodes["n3"] = {"id": "n3", "name": "n3", "ifaces": {}, "failover_of": "n1"}; P.nodes_save(D["nodes_path"], nodes)
    v3 = next(w["v"] for _p, x, _h, w in P.forwards_judged(R(), "n1", P.desired_for_node(R(), "n1", snap())) if (x["port"], x["proto"]) == (8444, "tcp"))
    D["node_snaps"]["n3"] = dict(snap(), hostname=here, node_ips=["127.0.0.1"], fwd={"rows": [{"port": 8444, "proto": "tcp", "v": v3, "st": "open"}]}); D["node_seen"]["n3"] = int(time.time())
    v = next(x for x in view()["rows"] if (x["port"], x["proto"]) == (8444, "tcp"))
    ok(v["st"] == "opening" and v.get("mirror") == ["n3"], "[8] the page is on the failover node: open here, named there (%s)" % v)

    # [9]
    D, RP = world(P)
    two = snap(); two["interfaces"]["wg1"] = {"meta": {"subnet": "10.8.0.0/24", "address": "10.8.0.1/24", "listen_port": 51821}, "peers": []}
    D["node_snaps"]["n1"] = two
    def targets(*t):
        r = R(); P.peer_set(r, "p1", {"targets": list(t)}, 9); P.roster_save(RP, r)
    A0, A1 = TG("10.9.0.2"), TG("10.8.0.2", iface="wg1")
    leads = lambda: [(x["port"], x["ip"]) for x in P.forwards_for_node(R(), "n1", P.desired_for_node(R(), "n1", two), two)]
    sts = lambda: {x["port"]: x["st"] for x in view()["rows"]}
    ok(put(dict(ROW, iface="wg0"))[0] == 200 and rows()[0]["iface"] == "", "[9] one connection: the port names none (%s)" % rows())
    targets(A1)
    ok(leads() == [(8081, "10.8.0.2")], "[9] …so the device moved to another interface keeps it (%s)" % leads())
    targets(A0, A1); put(None, WAS)
    ok(put(dict(ROW, iface="wg1"))[0] == 200 and rows()[0]["iface"] == "wg1" and leads() == [(8081, "10.8.0.2")], "[9] two: the chosen one is named (%s)" % rows())
    ok(put(dict(ROW, port=8085, to="10.8.0.2"))[0] == 200 and rows()[1]["iface"] == "wg1" and rows()[1]["to"] == "", "[9] …typed as an address, too (%s)" % rows())
    ok(put(None, dict(WAS, port=8085))[0] == 200 and put(dict(ROW, port=8086, iface="wg5"))[0] == 400, "[9] one the device doesn't have is refused")
    targets(A0, TG("10.8.0.77", iface="wg1"))
    ok(leads() == [(8081, "10.8.0.77")], "[9] its address changes: the port follows (%s)" % leads())
    targets(A0)
    ok(leads() == [] and sts() == {8081: "no_conn"}, "[9] the connection it names removed: closed, and said (%s %s)" % (leads(), sts()))
    old = rows()[0]; kept = open(RP).read()
    st, b = put(dict(old, src=["192.0.2.10"]), old)
    ok(st == 400 and b.get("error") == P._FWD_STALE and open(RP).read() == kept, "[9] saved from a window that still shows it: refused, nothing written, not led to the connection that is left (%s %s)" % (b, rows()))
    ok(put(dict(old, port=8087))[1].get("error") == P._FWD_STALE and len(rows()) == 1, "[9] …nor opened anew on it")
    ok(put(dict(old, iface="", src=["192.0.2.10"]), old)[0] == 200 and leads() == [(8081, "10.9.0.2")], "[9] …until the operator chooses that one (%s)" % leads())
    r = R(); r["peers"]["p1"]["targets"] = [A0, A1, TG("10.8.0.3", iface="wg1")]
    ok(P._fwd_conns(r["peers"]["p1"], "n1") == {"wg0": "10.9.0.2", "wg1": "10.8.0.2"}, "[9] two on one interface (no save stores that): the first counts")
    r["peers"]["p1"]["targets"] = [TG(""), A1]; r["peers"]["p1"]["forwards"] = [dict(ROW), dict(ROW, port=8082, to="192.168.10.12", src="any")]; P.roster_save(RP, r)
    ok(leads()[:1] == [(8081, "10.8.0.2")] and sts() == {8081: "opening", 8082: "not_carried"}, "[9] a connection without an address is none a port can lead to (%s %s)" % (leads(), sts()))
    ok([c[0] for c in view()["nodes"][0]["conns"]] == ["wg1"], "[9] …and the window doesn't offer it (%s)" % view()["nodes"])
    # [10]
    class Sync:
        headers = {}
    def sync():
        P.Handler.deps = D; ns = P.nodes_load(D["nodes_path"])
        return P.Handler._node_sync_apply(Sync(), "n1", ns["n1"], ns, D["node_snaps"]["n1"], None)
    good = dict(ROW, port=8090)
    for what, bad, seen_ in (("no address", {"to": None, "to_port": None}, None), ("no such interface", {"iface": "wg9"}, "no_conn"), ("an interface of a wrong type", {"iface": ["wg0"]}, "bad"),
                             ("an address of a wrong type", {"to": 7}, "not_carried"), ("a list of a wrong type", {"src": 5}, "bad"), ("a port out of range", {"port": 70000}, "bad"), ("the device's port out of range", {"to_port": 0}, "bad"),
                             ("a server nobody knows", {"node": "zz"}, None), ("not a row", None, None)):
        D, RP = world(P); r = R()
        r["peers"]["p1"]["forwards"] = [dict(ROW, **bad) if bad else "junk", good]; r["peers"]["gone"] = {"forwards": [dict(ROW)]}; P.roster_save(RP, r)
        try:
            st, b = sync()
        except Exception as e:
            st, b = 500, {"error": repr(e)}
        ok(st == 200 and len(b["desired"]["wg0"]) == 2 and [x["port"] for x in b.get("fwd") or []] == [8090], "[10] %s: the sync goes on, with the other port (%s %s)" % (what, st, b.get("fwd") or b.get("error")))
        got = [x["st"] for x in view()["rows"] if x["port"] != 8090]
        ok(got == ([seen_] if seen_ else []), "[10] …and the window says so (%s)" % got)
    D, RP = world(P); put(ROW); keep, P.forwards_judged = P.forwards_judged, lambda *a, **k: 1 / 0
    try:
        st, b = sync()
    except Exception as e:
        st, b = 500, {}
    P.forwards_judged = keep
    ok(st == 200 and len(b["desired"]["wg0"]) == 2 and "fwd" not in b, "[10] an error around all of them leaves out the open ports, not the sync (%s)" % st)
    # [11]
    D, RP = world(P); n = lambda: open(P.events_path(RP)).read().count("open port") + open(P.events_path(RP)).read().count("Opened a port")
    ok(put(ROW)[0] == 200 and put(ROW)[0] == 200 and len(rows()) == 1 and n() == 1, "[11] opened twice, the first answer lost: one row, one line in Activity (%s)" % n())
    was = rows()[0]; new = dict(ROW, src=["192.0.2.10"])
    ok(put(new, was)[0] == 200 and put(new, was)[0] == 200 and rows()[0]["src"] == ["192.0.2.10"] and n() == 2, "[11] saved twice: done, not «changed meanwhile» (%s)" % n())
    ok(put(dict(new, to_port=9), was)[1].get("code") == "stale", "[11] another change on the old row still is")
    # [12]
    D, RP = world(P); two = snap(); two["interfaces"]["wg1"] = {"meta": {"subnet": "10.8.0.0/24", "address": "10.8.0.1/24", "listen_port": 51821}, "peers": []}; D["node_snaps"]["n1"] = two
    api = lambda door, **kw: P.api("POST", "/api/peers/" + door, {}, dict({"peer_id": "p1"}, **kw), D)
    log = lambda: [e["detail"] for e in map(json.loads, open(P.events_path(RP))) if e["verb"] == "Opened a port"]
    W1 = {"node": "n1", "iface": "wg1", "ip": "10.8.0.9", "type": "wg"}; cut = lambda: api("remove-target", node="n1", iface="wg1")
    api("add-target", target=dict(W1)); put(dict(ROW, iface="wg1", proto="both")); put(dict(ROW, port=8082, iface="wg0")); put(dict(ROW, port=8083, to="192.168.10.12"))
    n = len(log()); ok(n == 3 and cut()[0] == 200 and sts()[8081] == "no_conn", "[12] three ports, the connection one of them names removed (%s %s)" % (log(), sts()))
    for what, door in (("one connection added", lambda: api("add-target", target=dict(W1))), ("the connections window", lambda: api("targets", base=[{"node": t["node"], "iface": t["iface"]} for t in R()["peers"]["p1"]["targets"]], add=[dict(W1)])),
                       ("a key taken over from the node", lambda: api("adopt", pubkey=K("A"), target=dict(W1)))):
        st, b = door()
        ok(st == 200 and sts()[8081] == "opening" and log()[n:] == ["n1/8081 TCP + UDP"], "[12] %s: open again, one line, for that port alone (%s %s %s)" % (what, st, b.get("error"), log()[n:]))
        n = len(log()); ok(cut()[0] == 200 and len(log()) == n, "[12] …none when it is removed")
    r = R(); r["peers"]["p1"]["forwards"][0]["iface"] = ["wg1"]; P.roster_save(RP, r)
    ok(api("add-target", target=dict(W1))[0] == 200 and len(log()) == n, "[12] a row that can't be read stops no connection being added")
    # [13]
    D, RP = world(P)
    pe = {}
    inst = {"iface": "wdtt0", "fork": "qwdtt", "active": "active", "wg_addr": "10.66.1.1/24", "raw_iface": "wdttraw0", "raw_addr": "10.70.1.1/24", "passwords": {"x": pe}}
    s1 = D["node_snaps"]["n1"]; s1["wdtt"] = [inst]; s1["net_deps"]["keyless"] = 1
    ok(put(ROW, pid="p3")[0] == 200 and rows("p3") == [dict(ROW, iface="wdtt0")], "[13] a WDTT device's port is saved, and names its connection (%s)" % rows("p3"))
    ok(put(ROW, pid="p3")[0] == 200 and len(rows("p3")) == 1, "[13] …sent again, it is done")
    look = lambda r=None: [(x["port"], w, (y or {}).get("ip")) for p_, x, w, y in P.forwards_judged(r or R(), "n1", P.desired_for_node(r or R(), "n1", s1), dict, s1)]
    v3 = lambda: P.forward_view(R(), P.nodes_load(D["nodes_path"]), D, "p3")
    ok(look() == [(8081, "no_addr", None)] and [x["st"] for x in v3()["rows"]] == ["no_addr"] and P.forwards_for_node(R(), "n1", {}, s1) == [],
       "[13] not connected yet: closed, and it says so (%s)" % look())
    pe["ip"] = "10.66.1.5"
    ok(look() == [(8081, "", "10.66.1.5")] and [x["ip"] for x in P.forwards_for_node(R(), "n1", {}, s1)] == ["10.66.1.5"], "[13] the address its server gave it (%s)" % look())
    pe["raw_ip"] = "10.70.1.5"
    ok(look() == [(8081, "two_tunnels", None)], "[13] one in each tunnel, and the server can't say which: closed (%s)" % look())
    inst["active"] = "inactive"
    ok(look() == [(8081, "no_addr", None)], "[13] a server that is stopped is not one to update (%s)" % look()); inst["active"] = "active"
    # one csqtt link on a phone and a router: the port follows the router, and never leads to the phone while it is away
    cs = {"iface": "csqtt0", "active": "active", "tun_addr": "10.66.9.1/24", "passwords": {"c": {"ip": "10.66.9.3", "extra_ips": ["10.66.9.4"]}}, "nets": {"c": {"held": [], "by": "10.66.9.4"}}}
    at = lambda: P._keyless_addr({"csqtt_password": "c"}, {"node": "n1", "iface": "csqtt0", "type": "csqtt"}, {"csqtt": [cs]})
    ok(at() == ("10.66.9.4", ""), "[13] a link on several devices: the one that carries its networks (%s)" % (at(),))
    cs["nets"]["c"]["by"] = ""
    ok(at() == ("", "no_addr"), "[13] …which is away: closed, not the other device (%s)" % (at(),))
    cs["passwords"]["c"].pop("extra_ips")
    ok(at() == ("10.66.9.3", ""), "[13] …the link's only device keeps its address (%s)" % (at(),))
    inst["nets"] = {"x": {"held": [], "dev": "raw"}}
    ok(look() == [(8081, "", "10.70.1.5")], "[13] the tunnel it is on (%s)" % look())
    c = v3()["nodes"][0]["conns"][0]
    ok(c[:3] == ["wdtt0", "10.70.1.5", "10.70.1.0/24"] and c[3]["kind"] == "wdtt" and c[3]["many"] is False, "[13] the window shows that address and that tunnel (%s)" % c)
    ok(put(dict(ROW, port=8085, to="10.70.1.5"), pid="p3")[0] == 200 and (rows("p3")[1]["to"], rows("p3")[1]["iface"]) == ("", "wdtt0") and put(None, dict(WAS, port=8085), pid="p3")[0] == 200, "[13] …typed in, it is the device itself")
    probe = lambda a: P.net_probe_refusal(R(), "p3", "n1", a, 80, s1, 1, 30)
    ok(probe("10.70.1.5") == (None, {"iface": "wdtt0", "pubkey": "wdtt0:x", "prefix": "10.70.1.5/32"}) and probe("10.66.1.5")[0] == "not_carried", "[13] and the test goes there (%s)" % (probe("10.70.1.5"),))
    r = R(); r["peers"]["p3"].update(routes=["192.168.30.0/24"]); r["peers"]["p3"]["forwards"][0]["to"] = "192.168.30.7"
    ok(look(r) == [(8081, "", "192.168.30.7")], "[13] a computer in a network behind it (%s)" % look(r))
    r["peers"]["p3"]["disabled"] = True
    ok(look(r) == [(8081, "cut", None)], "[13] blocked: closed (%s)" % look(r))
    r["peers"]["p3"].pop("disabled"); keep, P._VOL_STATE = P._VOL_STATE, {"p3": "cut"}
    ok(look(r) == [(8081, "cut", None)], "[13] over its volume: closed (%s)" % look(r))
    P._VOL_STATE = keep
    # …beside a WireGuard connection on the same server, added later or listed after it
    pe.clear(); inst["nets"] = {}
    r = R(); r["peers"]["p3"].update(pubkey=K("C"), targets=[TG("", iface="wdtt0", kind="wdtt"), TG("10.9.0.30")]); P.roster_save(RP, r)
    ok(look() == [(8081, "no_addr", None)], "[13] without an address the port stays its own, and doesn't jump to the other connection (%s)" % look())
    was3 = rows("p3")[0]; old = {k: v for k, v in was3.items() if k != "iface"}
    for name_, row_ in (("an empty name", dict(old, iface="")), ("no name at all, as an older panel saved it", old)):
        r["peers"]["p3"]["forwards"] = [row_]; P.roster_save(RP, r)
        ok(look() == [(8081, "", "10.9.0.30")] and v3()["rows"][0]["iface"] == "", "[13] %s: the WireGuard connection, whichever is listed first (%s)" % (name_, look()))
        ok(put(dict(row_, src=["192.0.2.10"]), row_, pid="p3")[0] == 200 and rows("p3")[0]["iface"] == "", "[13] …through an edit too (%s)" % rows("p3"))
    r["peers"]["p3"]["forwards"] = [dict(ROW, iface="wg0"), dict(ROW, port=8082, iface="wdtt0"), dict(ROW, port=8083, to="192.168.30.7")]; r["peers"]["p3"]["routes"] = ["192.168.30.0/24"]; P.roster_save(RP, r)
    pe["ip"] = "10.66.1.5"
    ok(look() == [(8081, "", "10.9.0.30"), (8082, "", "10.66.1.5"), (8083, "", "192.168.30.7")], "[13] each row leads where it says; a network, through whichever carries it (%s)" % look())
    n1 = v3()["nodes"][0]
    ok(n1["via"] == "wg0" and [x[0] for x in n1["conns"]] == ["wg0", "wdtt0"], "[13] the window knows which that is (%s)" % n1)
    # …and a failover node, where it has not connected
    pe["ip"] = "10.66.1.5"; r["peers"]["p3"].update(targets=[TG("", iface="wdtt0", kind="wdtt")], forwards=[dict(ROW)], routes=[]); P.roster_save(RP, r)
    nodes = P.nodes_load(D["nodes_path"]); nodes["n3"] = {"id": "n3", "name": "n3", "ifaces": {}, "failover_of": "n1"}; P.nodes_save(D["nodes_path"], nodes)
    D["node_snaps"]["n3"] = dict(snap(), wdtt=[dict(inst, passwords={"x": {}})]); D["node_seen"]["n3"] = int(time.time())
    e = v3()["rows"][0]
    ok(e["st"] == "opening" and not any(k.startswith("mirror") for k in e), "[13] a failover node it has not connected to is not named (%s)" % e)
    # …a server's report that can't be read stops no sync
    for junk in ({"ip": 7}, {"ip": ["10.66.1.5"]}, 5, {"ip": "10.66.1.5", "extra_ips": "x"}):
        inst["passwords"] = {"x": junk}
        try:
            st, b = sync()
        except Exception as ex:
            st, b = 500, {"error": repr(ex)}
        ok(st == 200 and len(b["desired"]["wg0"]) == 2, "[13] its report damaged (%s): the sync goes on (%s %s)" % (junk, st, b.get("error")))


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
