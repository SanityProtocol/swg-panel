#!/usr/bin/env python3
"""Self-test: «Auto» as a turn server's host (1.8.14 card 6). The mark is the panel's (`host_auto` on a WDTT / csqtt record,
`turn_auto` on the node for vk-turn-proxies); the server's `listen` always holds the resolved host, so every reader and every
node, an older one included, reads an ordinary address.

  [1] the doors: Auto takes the node's ingress address (a name too), the port is the body's; a node with only LAN addresses gives
      its LAN one; none at all, or a bridge node's container addresses, is refused; the mark never reaches the node
  [2] an ingress address set or edited later: every marked server moves at the next sync, port and pin kept, one event; a server
      with its own host does not
  [3] no ingress address: a marked server moves only when its address is gone, INGRESS_FOLLOW_SYNCS syncs in a row; a flap or an
      empty report moves nothing
  [4] a sheet left open: Auto sent with the old host keeps the new one; another host with no key, or Auto off, pins
  [5] vk-turn-proxies: asked once with the new host, never on a failover node; Auto alone switched on restarts nothing; a delete
      forgets the mark
  [6] RAW: a server arriving on an address where another has RAW gives its own up, the other keeps it
  [7] a store with no mark is byte-identical after the same syncs, edits and address changes as on the base (SWG_AUTO_BASE = a
      swg-panel-server of the release before; unset: the store is compared with itself across syncs)
  [9] a node whose address nobody typed is on Auto from its first public one, and follows the box; one with an address in the
      store stays fixed
  [8] the CSQTT app: the node's own address becomes Auto, another host stays as sent

Run: python3 tests/turn_auto_host_selftest.py      (0 = pass)
     --perturb-<name>  one regression planted, expects RED on its section (PLANTS)
"""
import importlib.machinery, importlib.util, json, os, sys, tempfile, time
os.environ["SWG_NFT_CLI_ONLY"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
PANEL = os.path.join(HERE, "..", "swg-panel-server")
PLANTS = {   # name: (section, anchor, replacement)
    "refuse": ("[1]", "        if not host:\n            return perr(\"this node has no address yet", "        if False:\n            return perr(\"this node has no address yet"),
    "bridge": ("[1]", '    if snap.get("kind") == "docker" and (snap.get("net_mode") or "host") == "bridge":\n        return ""\n    ips', '    ips'),
    "v6": ("[1]", '("[%s]:%s" if ":" in host else "%s:%s")', '"%s:%s"'),
    "wire": ("[1]", '        merged.pop("host_auto", None)  # the panel follows', '        # the panel follows'),
    "follow": ("[2]", "        inst[\"listen\"] = _auto_listen(host, p)\n        if kind", "        if kind"),
    "count": ("[3]", "    return bool(ips) and n >= INGRESS_FOLLOW_SYNCS", "    return bool(ips)"),
    "onegap": ("[3]", "if seen and seen[0] == ips else 1", "if seen else 1"),
    "brackets": ("[1]", '.strip().strip("[]")   # an IPv6 one', '.strip()   # an IPv6 one'),
    "again": ("[5]", "                if _nd.get(\"turn_auto\") and _nd[\"endpoint_host\"] != _eh_was:", "                if False:"),
    "pinloop": ("[5]", "if svc in auto and not (mv_l or mv_pin):", "if svc in auto and not mv_l:"),
    "rawsave": ("[6]", "        if _raw_lost:\n            _raw_want = False", "        if False:\n            _raw_want = False"),
    "fill": ("[9]", '                    node["endpoint_host_auto"] = True    # a 100.64/10', '                    pass    # a 100.64/10'),
    "rebuilt": ("[9]", '        ("residue.endpoint_host_auto", "any",', '        ("residue.endpoint_host_autx", "any",'),
    "cgnat": ("[9]", "                if _pub == _ingress_ip(snap):", "                if True:"),
    "stay": ("[3]", "    return cur if cur and cur in ips else (", "    return ("),
    "stale": ("[4]", '        if p:\n            inst["listen"] = _auto_listen(host, p)\n        inst["host_auto"] = True', '        inst["host_auto"] = True'),
    "pin": ("[4]", '    elif "host_auto" in body or h != wh:', '    elif "host_auto" in body:'),
    "mirror": ("[5]", 'if settled and not node.get("failover_of") else set()', "if settled else set()"),
    "quiet": ("[5]", '            if _row and _tauto != (svc in', '            if False and _tauto != (svc in'),
    "forget": ("[5]", '"action": "delete", "at": now()}; verb = "Deleting turn-proxy"\n            _tauto = False', '"action": "delete", "at": now()}; verb = "Deleting turn-proxy"'),
    "raw": ("[6]", 'if kind == "wdtt" and inst.get("raw_port") and _wdtt_raw_holder(', 'if False and _wdtt_raw_holder('),
    "app": ("[8]", '            "host_auto": host == _auto_host(', '            "host_auto": False and _auto_host('),
}
PLANT = next((a[len("--perturb-"):] for a in sys.argv if a.startswith("--perturb-")), "")
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:600]) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


def load(path, name, plant=""):
    s = open(path, encoding="utf-8").read()
    if plant:
        _, a, b = PLANTS[plant]
        assert s.count(a) == 1, "perturbation anchor (%s) matched %d times — this run would FALSE-PASS" % (plant, s.count(a))
        s = s.replace(a, b, 1)
    p = os.path.join(tempfile.mkdtemp(prefix="autoh-"), name + ".py")
    open(p, "w", encoding="utf-8").write(s)
    l = importlib.machinery.SourceFileLoader(name, p)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, l))
    try:
        l.exec_module(m)
    except SystemExit:
        pass
    return m


P = load(PANEL, "swgpanel_autoh", PLANT)
TMP = tempfile.mkdtemp(prefix="autoh-fx-")
X = "n1"
A1, A2, LAN1, LAN2 = "45.10.20.1", "45.10.20.2", "192.168.5.4", "192.168.5.9"
SVC = "vk-turn-proxy-samosvalishe-56100"
WD = {"iface": "wdtt1", "wg_addr": "10.66.70.1/24", "fork": "amurcanov", "wg_port": 56001, "max_passwords": 200}
CS = {"iface": "csqtt1", "tun_addr": "10.66.80.1/24", "fork": "csqtt", "line": "2.5", "max_passwords": 500}


def fixture(tag, ips=(A1, "10.0.0.5"), **rec):
    d = os.path.join(TMP, tag); os.makedirs(os.path.join(d, "stats"))
    np_, rp = os.path.join(d, "nodes.json"), os.path.join(d, "users.json")
    json.dump({X: dict({"id": X, "name": "forge", "token_hash": "x", "token_sha": "x", "stats_file": "stats-n1.json", "ifaces": {}}, **rec)}, open(np_, "w"))
    json.dump({"version": 1, "users": {}, "peers": {}}, open(rp, "w"))
    return {"fleet": {"nodes_path": np_, "roster_path": rp, "stats_dir": d + "/stats"}, "roster_path": rp, "nodes_path": np_, "stats_dir": d + "/stats",
            "panel_settings_path": d + "/panel-settings.json", "panel_settings": {}, "node_snaps": {X: snap(ips)}, "node_seen": {X: int(time.time())},
            "live_samples": {}, "now": lambda: int(time.time())}


def snap(ips, **kw):
    return dict({"node_ips": list(ips), "interfaces": {}, "turn_manage": True, "csqtt_lines": ["2.1", "2.5"], "turn_proxies": []}, **kw)


def mod_for(deps, m=None):
    m = m or P
    m.Handler.deps = deps
    for d in ("_INGRESS_SEEN", "_INGRESS_TP_TRIED", "_AUTO_SEEN"):
        getattr(m, d, {}).clear()
    return m


class _Sync:
    headers = {}


def sync(deps, ips, m=None, n=1, **kw):
    m, out = m or P, None
    for _ in range(n):
        s = snap(ips, **kw); deps["node_snaps"][X] = s
        nodes = json.load(open(deps["nodes_path"]))
        out = m.Handler._node_sync_apply(_Sync(), X, nodes[X], nodes, s, None)
    return out[1]


def rec(deps):
    return json.load(open(deps["nodes_path"]))[X]


def events(deps, verb):
    p = os.path.join(os.path.dirname(deps["roster_path"]), "events.jsonl")
    return [e for e in ([json.loads(l) for l in open(p)] if os.path.exists(p) else []) if e.get("verb") == verb]


def post(deps, path, body, m=None):
    return (m or P).api("POST", path, {}, dict({"node": X}, **body), deps)


MOVED = "Servers on Auto moved to the node's address"
N = P.INGRESS_FOLLOW_SYNCS

print("[1] the doors")
d = fixture("t1", endpoint_host="vpn.example.com"); mod_for(d)
r = post(d, "/api/csqtt/set", dict(CS, listen="1.2.3.4:46000", host_auto=True))
c = (rec(d).get("csqtt") or {}).get("csqtt1") or {}
check("[1] csqtt: Auto takes the node's address, a name too, and the port of the body", r[0] == 200 and c.get("listen") == "vpn.example.com:46000" and c.get("host_auto") is True, (r, c))
rep = sync(d, [A1])
check("[1] the mark never reaches the node", (rep.get("csqtt") or {}).get("csqtt1", {}).get("listen") == "vpn.example.com:46000" and "host_auto" not in json.dumps(rep), rep.get("csqtt"))
d = fixture("t1b", ips=[LAN1], wdtt={"wdtt1": dict(WD, listen=LAN1 + ":56000")}); mod_for(d)
r = post(d, "/api/wdtt/set", {"iface": "wdtt1", "listen": "0.0.0.0:56000", "host_auto": True})
w = rec(d)["wdtt"]["wdtt1"]
check("[1] WDTT: a node with only LAN addresses gives its LAN one", r[0] == 200 and w["listen"] == LAN1 + ":56000" and w.get("host_auto") is True, (r, w))
rep = sync(d, [LAN1])
check("[1] …and the mark is not in the WDTT reply", "wdtt1" in (rep.get("wdtt") or {}) and "host_auto" not in json.dumps(rep), rep.get("wdtt"))
d = fixture("t1v6", ips=["2001:db8::1"], endpoint_host="2001:db8::1"); mod_for(d)
r = post(d, "/api/csqtt/set", dict(CS, listen="[2001:db8::1]:46000", host_auto=True))
check("[1] an IPv6 ingress address is written in brackets, the port kept", r[0] == 200 and ((rec(d).get("csqtt") or {}).get("csqtt1") or {}).get("listen") == "[2001:db8::1]:46000", (r, rec(d).get("csqtt")))
for tag, ips, kw in (("none", [], {}), ("bridge", ["172.17.0.2"], {"kind": "docker", "net_mode": "bridge"})):
    d = fixture("t1" + tag); mod_for(d); d["node_snaps"][X] = snap(ips, **kw)
    r = post(d, "/api/csqtt/set", dict(CS, listen="0.0.0.0:46000", host_auto=True))
    check("[1] refused where there is no address to give (%s)" % tag, r[0] == 400 and not rec(d).get("csqtt"), r)

d = fixture("t1v", endpoint_host="[2001:db8::1]"); mod_for(d); r = post(d, "/api/csqtt/set", dict(CS, listen="[2001:db8::1]:46000", host_auto=True))
check("[1] …one typed in brackets too", r[0] == 200 and rec(d)["csqtt"]["csqtt1"]["listen"] == "[2001:db8::1]:46000", (r, rec(d).get("csqtt")))

print("[2] an ingress address set or edited later")
d = fixture("t2", ips=[LAN1], csqtt={"csqtt1": dict(CS, listen=LAN1 + ":46000", host_auto=True, bind_ip=LAN1), "csqtt2": dict(CS, iface="csqtt2", listen=LAN1 + ":46010")},
            wdtt={"wdtt1": dict(WD, listen=LAN1 + ":56000", host_auto=True)}); mod_for(d)
sync(d, [LAN1], n=N + 2)
b = rec(d)
check("[2] nothing moves while the address stands", b["csqtt"]["csqtt1"]["listen"] == LAN1 + ":46000" and not events(d, MOVED), b["csqtt"])
P.api("POST", "/api/nodes/update", {}, {"id": X, "endpoint_host": "vpn.example.com"}, d)
sync(d, [LAN1]); b = rec(d)
check("[2] the marked ones move at the next sync, port and pin kept", [b["csqtt"]["csqtt1"]["listen"], b["wdtt"]["wdtt1"]["listen"], b["csqtt"]["csqtt1"].get("bind_ip")]
      == ["vpn.example.com:46000", "vpn.example.com:56000", LAN1], b)
check("[2] a server with its own host does not", b["csqtt"]["csqtt2"]["listen"] == LAN1 + ":46010", b["csqtt"])
e = events(d, MOVED); sync(d, [LAN1], n=3)
check("[2] one event, naming them, and no more", len(events(d, MOVED)) == 1 and "csqtt1" in str(e) and "wdtt1" in str(e) and "csqtt2" not in str(e), e)

print("[3] no ingress address")
d = fixture("t3", ips=[LAN1], csqtt={"csqtt1": dict(CS, listen=LAN1 + ":46000", host_auto=True)}); mod_for(d)
L = lambda: rec(d)["csqtt"]["csqtt1"]["listen"]
sync(d, [LAN1]); sync(d, [LAN2], n=N - 1); a = L(); sync(d, [LAN1], n=2); sync(d, [], n=N + 2); f = L()
check("[3] a flap and an empty report move nothing", a == f == LAN1 + ":46000", (a, f))
sync(d, [LAN2, LAN1], n=N + 2); a = L()
check("[3] another address listed first leaves a working one alone", a == LAN1 + ":46000", a)
sync(d, [LAN1]); sync(d, [LAN2], n=N); a = L()
check("[3] gone for %d syncs in a row: moved" % N, a == LAN2 + ":46000", a)

sync(d, [LAN1, LAN2], n=N + 2); sync(d, [LAN1]); b = L(); sync(d, [LAN1], n=N); a = L()
check("[3] with another address listed first all along, one report without the server's own moves nothing; %d do" % N, b == LAN2 + ":46000" and a == LAN1 + ":46000", (b, a))

print("[4] a sheet left open, and pinning")
d = fixture("t4", endpoint_host=A2, csqtt={"csqtt1": dict(CS, listen=A2 + ":46000", host_auto=True)}); mod_for(d); d["node_snaps"][X] = snap([A2])
post(d, "/api/csqtt/set", {"iface": "csqtt1", "listen": A1 + ":46005", "host_auto": True}); c = rec(d)["csqtt"]["csqtt1"]
check("[4] Auto sent with the old host: the new one stays, the port is taken", c["listen"] == A2 + ":46005" and c.get("host_auto") is True, c)
post(d, "/api/csqtt/set", {"iface": "csqtt1", "title": "x"}); post(d, "/api/csqtt/set", {"iface": "csqtt1", "listen": A2 + ":46005"}); c = rec(d)["csqtt"]["csqtt1"]
check("[4] a save without the key, same host or none: still Auto", c.get("host_auto") is True, c)
post(d, "/api/csqtt/set", {"iface": "csqtt1", "listen": "other.example.com:46005"}); c = rec(d)["csqtt"]["csqtt1"]
check("[4] another host without the key pins it", c["listen"] == "other.example.com:46005" and "host_auto" not in c, c)
post(d, "/api/csqtt/set", {"iface": "csqtt1", "listen": A2 + ":46005", "host_auto": True}); post(d, "/api/csqtt/set", {"iface": "csqtt1", "listen": A2 + ":46005", "host_auto": False}); c = rec(d)["csqtt"]["csqtt1"]
check("[4] Auto off with the same host pins it", c["listen"] == A2 + ":46005" and "host_auto" not in c, c)

print("[5] vk-turn-proxies")
tp = lambda host, **kw: [dict({"service": SVC, "listen": host + ":56100", "connect": "127.0.0.1:51820", "params": "", "title": ""}, **kw)]
d = fixture("t5", endpoint_host=A1); mod_for(d); d["node_snaps"][X] = snap([A1], turn_proxies=tp(A1))
r = post(d, "/api/turn/manage", {"service": SVC, "listen": A1 + ":56100", "host_auto": True, "connect": "127.0.0.1:51820", "params": "", "title": ""}); b = rec(d)
check("[5] Auto alone switched on: the mark, and no request to the node", r[0] == 200 and b.get("turn_auto") == [SVC] and not b.get("turn"), (r, b))
P.api("POST", "/api/nodes/update", {}, {"id": X, "endpoint_host": "vpn.example.com"}, d)
sync(d, [A1], turn_proxies=tp(A1)); b = rec(d)
check("[5] the address changed: asked to move, the port kept", ((b.get("turn") or {}).get(SVC) or {}).get("listen") == "vpn.example.com:56100", b.get("turn"))
b = json.load(open(d["nodes_path"])); b[X].pop("turn"); json.dump(b, open(d["nodes_path"], "w"))      # the node did it (its ack is the sync's caller's)
sync(d, [A1], turn_proxies=tp("vpn.example.com"), n=3); b = rec(d)
check("[5] moved: not asked again", not b.get("turn") and not P._INGRESS_TP_TRIED, (b.get("turn"), P._INGRESS_TP_TRIED))
r = post(d, "/api/turn/delete", {"service": SVC}); b = rec(d)
check("[5] a delete forgets the mark", r[0] == 200 and "turn_auto" not in b, (r, b))
d = fixture("t5r", endpoint_host=A1, turn_auto=[SVC]); mod_for(d); d["node_snaps"][X] = snap([A1], turn_proxies=tp(A1))
P.api("POST", "/api/nodes/update", {}, {"id": X, "endpoint_host": "203.0.113.99"}, d); sync(d, [A1], turn_proxies=tp(A1)); asked = (rec(d).get("turn") or {}).get(SVC)
b = json.load(open(d["nodes_path"])); b[X].pop("turn", None); json.dump(b, open(d["nodes_path"], "w"))
P.api("POST", "/api/nodes/update", {}, {"id": X, "endpoint_host": ""}, d); sync(d, [A1], turn_proxies=tp("203.0.113.99")); b = rec(d)
check("[5] a mistyped address put right with Auto: asked again at once, not after the retry wait", (asked or {}).get("listen") == "203.0.113.99:56100"
      and ((b.get("turn") or {}).get(SVC) or {}).get("listen") == A1 + ":56100", (asked, b.get("turn")))
d = fixture("t5p", endpoint_host=A2, endpoint_host_auto=True, endpoint_host_prev=[A1], turn_auto=[SVC]); mod_for(d); node, asks = rec(d), []
for _ in range(6):                                    # the host is right, the Listen on cannot be moved: the node's edit fails each time
    asks += P._ingress_proxies(X, node, snap([A2], turn_proxies=tp(A2, bind_ip=A1)), True)[0]; node.pop("turn", None)
check("[5] a Listen on that will not move is asked once in the retry window, not every sync", asks == [SVC], asks)
d = fixture("t5m", endpoint_host=A2, turn_auto=[SVC], failover_of="gone"); mod_for(d)
got = P._ingress_proxies(X, dict(rec(d)), snap([A2], turn_proxies=tp(A1)), True)
check("[5] never on a failover node", got[0] == [], got)

print("[6] RAW")
raw = {"raw_port": P.WDTT_RAW_PORT, "raw_iface": "wraw1", "raw_addr": "10.70.1.1/24", "fork": "qwdtt"}
d = fixture("t6", endpoint_host=A1, wdtt={"wdtt1": dict(WD, listen=A1 + ":56000", host_auto=True, **raw),
            "wdtt2": dict(WD, iface="wdtt2", wg_addr="10.66.71.1/24", listen=A2 + ":56010", wg_port=56011, **dict(raw, raw_iface="wraw2", raw_addr="10.70.2.1/24"))}); mod_for(d)
P.api("POST", "/api/nodes/update", {}, {"id": X, "endpoint_host": A2}, d); sync(d, [A1, A2]); w = rec(d)["wdtt"]
check("[6] the arriving one gives RAW up, the other keeps it", w["wdtt1"]["listen"] == A2 + ":56000" and "raw_port" not in w["wdtt1"] and w["wdtt2"].get("raw_port"), w)

d = fixture("t6b", endpoint_host=A1, wdtt={"wdtt1": dict(WD, listen=A1 + ":56000", host_auto=True, **raw),
            "wdtt2": dict(WD, iface="wdtt2", wg_addr="10.66.71.1/24", listen=A2 + ":56010", wg_port=56011, **dict(raw, raw_iface="wraw2", raw_addr="10.70.2.1/24"))}); mod_for(d); d["node_snaps"][X] = snap([A1, A2])
P.api("POST", "/api/nodes/update", {}, {"id": X, "endpoint_host": A2}, d); r = post(d, "/api/wdtt/set", {"iface": "wdtt1", "listen": A1 + ":56000", "host_auto": True, "title": "x", "raw": True}); w = rec(d)["wdtt"]
check("[6] …the same when a title edit gets there before the sync, with an event", r[0] == 200 and w["wdtt1"]["listen"] == A2 + ":56000" and "raw_port" not in w["wdtt1"] and w["wdtt2"].get("raw_port")
      and len(events(d, "RAW-IP turned off: another server has it on this address")) == 1, (r, w))
r = post(d, "/api/wdtt/set", {"iface": "wdtt1", "listen": A2 + ":56000", "host_auto": True, "raw": True}); w = rec(d)["wdtt"]
check("[6] CONTROL: RAW turned on by hand is taken over, as before", r[0] == 200 and w["wdtt1"].get("raw_port") and "raw_port" not in w["wdtt2"], (r, w))

print("[7] a store with no mark")
base = os.environ.get("SWG_AUTO_BASE")
def walk(m, tag):
    d = fixture(tag, endpoint_host=A1, endpoint_host_auto=True, csqtt={"csqtt1": dict(CS, listen=A1 + ":46000")}, wdtt={"wdtt1": dict(WD, listen="0.0.0.0:56000")})
    mod_for(d, m); out = []
    out.append(sync(d, [A1], m, turn_proxies=tp(A1))); sync(d, [A2], m, n=N + 1, turn_proxies=tp(A1))
    m.api("POST", "/api/nodes/update", {}, {"id": X, "endpoint_host": "vpn.example.com"}, d); out.append(sync(d, [A2], m, n=2, turn_proxies=tp(A1)))
    r_ = rec(d)
    for q in (r_.get("turn") or {}).values(): q.pop("at", None)
    return json.dumps([r_, [o.get(k) for o in out for k in ("csqtt", "wdtt")]], sort_keys=True)
one = walk(P, "t7a"); two = walk(load(base, "swgpanel_base") if base else P, "t7b")
check("[7] the same store and reply%s" % (" as the base" if base else " twice (no base given)"), one == two and "host_auto" not in one and "turn_auto" not in one, (one[:300], two[:300]))

print("[9] a node whose address nobody typed is on Auto from its first public one")
def born(tag, *reports, **kw):
    d_ = fixture(tag, ips=(), csqtt={"csqtt1": dict(CS, listen=LAN1 + ":46000", host_auto=True)}, **kw); mod_for(d_)
    for ips, n in reports: sync(d_, ips, n=n)
    r_ = rec(d_); return r_.get("endpoint_host") or "", r_.get("endpoint_host_auto"), r_["csqtt"]["csqtt1"]["listen"].rsplit(":", 1)[0]
A3 = "45.10.20.3"
for name, want, got in (
        ("filled in, the server on it", (A1, True, A1), born("t9a", ([A1], 1))),
        ("the hoster changes the IP: the node and the server follow", (A2, True, A2), born("t9b", ([A1], 1), ([A2], N))),
        ("not before %d syncs in a row" % N, (A1, True, A1), born("t9c", ([A1], 1), ([A2], N - 1))),
        ("several public addresses: the first, and a reorder or a lost other one moves nothing", (A1, True, A1), born("t9d", ([A1, A3], 2), ([A3, A1], N + 2), ([A1], N + 2))),
        ("an address gone for a moment, over and over: nothing moves", (A1, True, A1), born("t9e", ([A1, A3], 1), *[([A3], 2), ([A1, A3], 1)] * N)),
        ("no report of addresses moves nothing", (A1, True, A1), born("t9f", ([A1], 1), ([], N + 2))),
        ("behind NAT: nothing to fill in, no flag, the server on the LAN address", ("", None, LAN1), born("t9g", ([LAN1], N + 2))),
        ("a carrier-NAT or Tailscale address (100.64/10) first: filled in as before, not on Auto", ("100.101.1.5", None, "100.101.1.5"), born("t9j", ([LAN1, "100.101.1.5"], 1), ([LAN1, "100.101.1.5", A1], N + 2))),
        ("a failover node: its own address, the same way", (A2, True, A2), born("t9h", ([A1], 1), ([A2], N), failover_of="gone")),
        ("an address given at install, or already in the store (an update, a restored backup): fixed, as it was", (A1, None, A1), born("t9i", ([A1], 1), ([A2], N + 2), endpoint_host=A1))):
    check("[9] " + name, got == want, (got, want))

d = fixture("t9r", ips=(A1,), endpoint_host=A1, csqtt={"csqtt1": dict(CS, listen=A1 + ":46000", host_auto=True)}); mod_for(d); mv = {"before_ips": [A1], "after_ips": [A2]}
print_ = lambda ips: P.node_fingerprint(d, {X: rec(d)}, X, {"version": 1, "users": {}, "peers": {}}, {X: snap(ips)}, with_trees=True)
was = print_([A1]); b = json.load(open(d["nodes_path"])); b[X] = P.fp_transform(b[X], "rebuild", mv)[0]; json.dump(b, open(d["nodes_path"], "w"))
sync(d, [A2]); r = rec(d); df = P.fp_diff(was, print_([A2]), "rebuild", mv)
check("[9] rebuilt on a box with another IP: the node on Auto there, its server moved with it", r.get("endpoint_host") == A2 and r.get("endpoint_host_auto") is True and r["csqtt"]["csqtt1"]["listen"] == A2 + ":46000", r)
check("[9] …and the check after it finds nothing wrong", not df["blocks"], df["blocks"])

print("[8] the CSQTT app")
d = fixture("t8", endpoint_host=A1); mod_for(d)
b1, b2 = (P._app_csqtt_body(d, X, "csqtt1", h, 46000, "10.66.80.0/24") for h in (A1, "other.example.com"))
check("[8] the node's own address is Auto, another host stays as sent", b1.get("host_auto") is True and b2.get("host_auto") is False and b2["listen"] == "other.example.com:46000", (b1.get("host_auto"), b2.get("host_auto")))

if PLANT:
    hit = [f for f in FAILS if f.startswith(PLANTS[PLANT][0])]
    print("\nPERTURB %s (%s)" % ("OK" if hit else "FAILED", PLANT)); sys.exit(1 if hit else 0)
print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d" % len(FAILS)))
sys.exit(1 if FAILS else 0)
