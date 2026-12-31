#!/usr/bin/env python3
"""Self-test: one damaged date in users.json never stops a node's sync (_node_sync_apply, the real one, over a roster file).

A node's answer reads every device on it. `created_at` settles which of two devices keeps a network or a port, `expiry` who is cut;
each was read with a bare int(), so a value that is no number in ONE device's record answered 500 to every sync of its nodes.

  [1] `created_at` of a device with networks and an open port: the sync goes on, every other device is sent as before, the device keeps
      its own networks and its port, and in a dispute over one it stands last
  [2] `expiry` of a device or of a user, on WireGuard, csqtt and WDTT: the sync goes on; no end date is known, as the panel shows it
  [3] an end date that has passed still cuts the device, a number written as text included

Run: python3 tests/damaged_date_sync_selftest.py     (0 = pass)
     --perturb   undoes each guard in turn and expects RED each time
"""
import copy, json, os, sys, tempfile, time, types

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PANEL = os.environ.get("SWG_PANEL") or os.path.join(ROOT, "swg-panel-server")
SRC = open(PANEL, encoding="utf-8").read()
PLANTS = {
    "guard":   ("    except (TypeError, ValueError, OverflowError):\n        if (str(rec", "    except ZeroDivisionError:\n        if (str(rec"),
    "network": ('provs.append(((_is_self_contained_target(tg), stored_int(p, "created_at", float("inf"))),', 'provs.append(((_is_self_contained_target(tg), int(p.get("created_at") or 0)),'),
    "port":    ('got = [(stored_int(p, "created_at", float("inf")),', 'got = [(int(p.get("created_at") or 0),'),
    "last":    ('provs.append(((_is_self_contained_target(tg), stored_int(p, "created_at", float("inf"))),', 'provs.append(((_is_self_contained_target(tg), stored_int(p, "created_at")),'),
    "expired": ('    exp = stored_int(rec, "expiry") ', '    exp = int((rec or {}).get("expiry") or 0) '),
    "nocut":   ('    return bool(exp) and nowv >= exp\n', '    return False\n'),
}
JUNK = ("soon", [], ["x"], {"a": 1}, float("nan"), float("inf"))
K = lambda c: c * 43 + "="
WG = lambda ip: {"node": "n1", "iface": "wg0", "ip": ip, "type": "wg"}
PORT = lambda n: {"node": "n1", "port": n, "proto": "tcp", "iface": "", "to": "", "to_port": 80, "src": "any"}
NOW = int(time.time())


def load(src):
    m = types.ModuleType("panel_dates"); m.__file__ = PANEL
    try:
        exec(compile(src, PANEL, "exec"), m.__dict__)
    except SystemExit:
        pass
    return m


def roster():
    p = lambda i, c, **kw: dict({"id": i, "user_id": "u1", "pubkey": K(c), "created_at": 5, "title": i}, **kw)
    return {"users": {"u1": {"id": "u1", "name": "Alice"}, "u2": {"id": "u2", "name": "Boris"}}, "peers": {
        "p1": p("p1", "A", created_at=1, targets=[WG("10.9.0.2")], routes=["192.168.10.0/24", "192.168.20.0/24"], forwards=[PORT(8081), PORT(8083)]),
        "p2": p("p2", "B", created_at=2, targets=[WG("10.9.0.3")], routes=["192.168.20.0/24"], forwards=[PORT(8082), PORT(8083)]),
        "p3": p("p3", "C", user_id="u2", targets=[WG("10.9.0.4"), {"node": "n1", "iface": "csqtt0", "type": "csqtt"}, {"node": "n1", "iface": "wdtt0", "type": "wdtt"}],
                csqtt_password="cpw", wdtt_password="qpw")}}


def checks(src, ok):
    P = load(src)
    d = tempfile.mkdtemp(prefix="dates-"); rp, np_ = d + "/users.json", d + "/nodes.json"
    P.nodes_save(np_, {"n1": {"id": "n1", "name": "n1", "ifaces": {}, "csqtt": {"csqtt0": {"listen": "0.0.0.0:56000", "line": "2.5"}},
                              "wdtt": {"wdtt0": {"listen": "0.0.0.0:56010", "wg_port": 56011, "fork": "qwdtt"}}}})
    snap = {"interfaces": {"wg0": {"meta": {"subnet": "10.9.0.0/24", "address": "10.9.0.1/24", "listen_port": 51820}, "peers": []}}, "node_ips": ["192.0.2.1"],
            "net_deps": {"panel": "198.51.100.10", "resolvers": [], "resolvers_known": True, "fwd": 1, "share": 1, "keyless": 1}}
    D = {"fleet": {}, "roster_path": rp, "nodes_path": np_, "node_snaps": {"n1": snap}, "node_seen": {"n1": NOW}, "panel_settings": {}}

    class H:
        headers = {}

    def sync(change):
        r = roster(); change(r)
        with open(rp, "w") as f:
            json.dump(r, f)                                    # as a hand would have left it, no door in between
        P._ROSTER_SAVES[0] += 1
        P.Handler.deps = D; ns = P.nodes_load(np_)
        try:
            st, b = P.Handler._node_sync_apply(H(), "n1", ns["n1"], ns, copy.deepcopy(snap), None)
        except Exception as e:
            return "raised %r" % e, {}, {}, {}
        nets = {q["public_key"][0]: q["allowed_ips"] for q in b["desired"].get("wg0") or []}
        return st, nets, {x["port"]: x["ip"] for x in b.get("fwd") or []}, b
    exp = lambda b: (b["csqtt"]["csqtt0"]["passwords"]["cpw"]["expires_at"], b["wdtt"]["wdtt0"]["passwords"]["qpw"]["expires_at"])
    st, nets, ports, b = sync(lambda r: None)
    ok(st == 200 and nets == {"A": "10.9.0.2/32,192.168.10.0/24,192.168.20.0/24", "B": "10.9.0.3/32", "C": "10.9.0.4/32"}
       and ports == {8081: "10.9.0.2", 8082: "10.9.0.3", 8083: "10.9.0.2"} and exp(b) == (0, 0), "[0] nothing damaged: the older device keeps the network and the port (%s %s %s)" % (st, nets, ports))
    for bad in JUNK:
        st, nets, ports, _b = sync(lambda r: r["peers"]["p1"].update(created_at=bad))
        if not bad:                                            # an empty one is no date at all, as before
            ok(st == 200 and "192.168.20.0/24" in nets["A"], "[1] created_at %r: the same as none (%s %s)" % (bad, st, nets))
            continue
        ok(st == 200 and nets == {"A": "10.9.0.2/32,192.168.10.0/24", "B": "10.9.0.3/32,192.168.20.0/24", "C": "10.9.0.4/32"},
           "[1] created_at %r: every device is sent, its own network too; the disputed one is the other's (%s %s)" % (bad, st, nets))
        ok(ports == {8081: "10.9.0.2", 8082: "10.9.0.3", 8083: "10.9.0.3"}, "[1] …and the ports likewise (%s)" % ports)
    for bad in JUNK:
        for what, change in (("device", lambda r: r["peers"]["p3"].update(expiry=bad)), ("user", lambda r: r["users"]["u2"].update(expiry=bad))):
            st, nets, ports, b = sync(change)
            ok(st == 200 and set(nets) == {"A", "B", "C"} and len(ports) == 3 and exp(b) == (0, 0), "[2] a %s's end date %r: the sync goes on, everybody stays (%s %s)" % (what, bad, st, nets))
    for v in (NOW - 60, str(NOW - 60)):
        st, nets, ports, b = sync(lambda r: r["peers"]["p3"].update(expiry=v))
        ok(st == 200 and set(nets) == {"A", "B"} and exp(b) == (NOW - 60,) * 2, "[3] passed (%r): cut (%s %s)" % (v, st, nets))


def run(src, stop=False):
    fails = []

    class Stop(Exception):
        pass

    def ok(cond, what):
        if not stop or not cond:
            print(("  PASS " if cond else "  FAIL ") + what)
        if not cond:
            fails.append(what)
            if stop:
                raise Stop()
    try:
        checks(src, ok)
    except Stop:
        pass
    return fails


if "--perturb" in sys.argv:
    missed = []
    for name, (old, new) in PLANTS.items():
        n = SRC.count(old)
        red = n == 1 and bool(run(SRC.replace(old, new), True))
        print("PLANT %-8s %s" % (name, "RED" if red else "anchor found %d times" % n if n != 1 else "NOT CAUGHT"))
        red or missed.append(name)
    print("perturb: %s" % ("all caught" if not missed else "MISSED " + ", ".join(missed)))
    sys.exit(bool(missed))
_f = run(SRC)
print("damaged_date_sync_selftest: %s" % ("PASS" if not _f else "%d FAIL" % len(_f)))
sys.exit(bool(_f))
