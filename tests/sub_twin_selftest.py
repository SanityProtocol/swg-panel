#!/usr/bin/env python3
"""Self-test — swg-sub's `twin` mark on a deployment (1.8.12 card1-screens, review F1 F4).

A device's two WireGuard / AmneziaWG configs on one node share the octet (it is the device's on every interface), so by the
15-character rule (js/peer-ui.js wgTunnelName) both would save as "<node>-<octet>.conf" — the browser then saves the second
as "q-node-2 (1).conf", which no WireGuard app takes. The panel tags such twins with their port (wgTwinTag, counting every
deployment in the roster); the subscription page tags a file whose deployment swg-sub marks `"twin": true` (sub.js tunTag).
swg-sub must count over the same set the panel does — every deployment of the device, the kinds its subscription hides
included — or one config reaches the device under two names (review F4).

  [1] read_data: a device with awg0 and wg0 on one node — both marked; a device with one config on the node — not; a twin on
      another node — not; a device whose subscription hides AmneziaWG — its published wg0 still marked (its hidden awg0
      counts, as on the panel); a WDTT or csqtt server never counts, and never carries the mark
  [2] the octet is read as the panel reads it (js/peer-ui.js ipOctet): the last group, letters and digits, a prefix length
      dropped, IPv6 too

Hermetic. Run: python3 tests/sub_twin_selftest.py            (0 = pass)
     --perturb          the twins are counted over the published deployments only (after the hidden ones are dropped) → RED on [1]
     --perturb-node     a twin on another node counts → RED on [1]
"""
import hashlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SUB = os.environ.get("SWG_SUB") or os.path.join(ROOT, "swg-sub")
P_PUB = "--perturb" in sys.argv
P_NODE = "--perturb-node" in sys.argv
PERTURB = P_PUB or P_NODE
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)


src = open(SUB).read()


def plant(old, new, what):
    global src
    if src.count(old) != 1:
        print("PERTURB FAILED — %s: its anchor is not in swg-sub exactly once (%d)" % (what, src.count(old)))
        sys.exit(1)
    src = src.replace(old, new)


if P_PUB:   # the count over the published deployments only: a hidden kind no longer counts
    plant('if isinstance(x, dict) and (x.get("type") or "wg") not in ("wdtt", "csqtt")]',
          'if isinstance(x, dict) and (x.get("type") or "wg") not in ("wdtt", "csqtt") and (x.get("type") or "wg") not in _hide]',
          "the count over every deployment")
if P_NODE:
    plant('**({"twin": True} if _wgo.count((t.get("node"), _ip_octet(t.get("ip")))) > 1 else {}),',
          '**({"twin": True} if [o for _, o in _wgo].count(_ip_octet(t.get("ip"))) > 1 else {}),', "the node in the count")

import types
S = types.ModuleType("swg_sub_twin")
S.__dict__["__file__"] = SUB
code = compile(src, SUB, "exec")
try:
    exec(code, S.__dict__)
except SystemExit:
    pass

# ── [1] read_data ──────────────────────────────────────────────────────────────────────────────────────────────────────────
print("[1] read_data")
TOKEN = "tok-twin"
USERS = {"u1": {"enabled": True, "token_sha": hashlib.sha256(TOKEN.encode()).hexdigest()}}
AWG = {"Jc": 4, "Jmin": 40, "Jmax": 70, "S1": 0, "S2": 0, "H1": 1, "H2": 2, "H3": 3, "H4": 4}
ROSTER = {"users": {"u1": {"name": "Anna"}},
          "peers": {"lap": {"id": "lap", "user_id": "u1", "title": "laptop",
                            "targets": [{"node": "n1", "iface": "awg0", "type": "awg", "ip": "10.8.0.2/32"},
                                        {"node": "n1", "iface": "wg0", "type": "wg", "ip": "10.7.0.2/32"},
                                        {"node": "n1", "iface": "w2", "type": "wdtt", "ip": "10.66.0.2/32"},
                                        {"node": "n1", "iface": "c1", "type": "csqtt"}]},
                    "pho": {"id": "pho", "user_id": "u1", "title": "phone",
                            "targets": [{"node": "n1", "iface": "wg0", "type": "wg", "ip": "10.7.0.5/32"}]},
                    "far": {"id": "far", "user_id": "u1", "title": "far",
                            "targets": [{"node": "n1", "iface": "awg0", "type": "awg", "ip": "10.8.0.9/32"},
                                        {"node": "n2", "iface": "wg0", "type": "wg", "ip": "10.7.0.9/32"}]},
                    "tab": {"id": "tab", "user_id": "u1", "title": "tablet", "sub_hide": ["awg"],
                            "targets": [{"node": "n1", "iface": "awg0", "type": "awg", "ip": "10.8.0.6/32"},
                                        {"node": "n1", "iface": "wg0", "type": "wg", "ip": "10.7.0.6/32"}]}}}
DESC = {"n1": {"ifaces": {"awg0": {"subnet": "10.8.0.0/24", "listen_port": 51820, "endpoint": "203.0.113.7:51820", "awg_params": AWG},
                          "wg0": {"subnet": "10.7.0.0/24", "listen_port": 51830, "endpoint": "203.0.113.7:51830"}},
               "turn": [], "pub_host": "203.0.113.7", "tver": {}, "tline": {}, "net_carried": []},
        "n2": {"ifaces": {"wg0": {"subnet": "10.7.0.0/24", "listen_port": 51830, "endpoint": "198.51.100.1:51830"}},
               "turn": [], "pub_host": "198.51.100.1", "tver": {}, "tline": {}, "net_carried": []}}
NODES = {"n1": {"name": "q-node"}, "n2": {"name": "q-node2"}}


class State:
    def enabled(self): return True
    def subscriptions(self): return {"enabled": True}
    def sub_blobs(self, uid): return {}


S._shared_read = lambda st: (ROSTER, DESC, USERS, NODES)
d = S.read_data(State(), TOKEN) or {}
got = {po["title"]: {"%s@%s" % (tg.get("iface"), tg.get("node")): bool(tg.get("twin")) for tg in po.get("targets") or []}
       for po in d.get("peers") or []}
check("fixture: every device read (laptop, phone, far, tablet)", set(got) == {"laptop", "phone", "far", "tablet"}, sorted(got))
check("a device's awg0 and wg0 on one node: both marked twin", got.get("laptop", {}).get("awg0@n1") is True
      and got.get("laptop", {}).get("wg0@n1") is True, got.get("laptop"))
check("…its WDTT and csqtt servers never carry the mark (a WDTT server with an address of the same octet included)",
      got.get("laptop", {}).get("w2@n1") is False and got.get("laptop", {}).get("c1@n1") is False, got.get("laptop"))
check("a device with one config on the node: no mark", got.get("phone") == {"wg0@n1": False}, got.get("phone"))
check("a device's configs on two nodes: no mark", got.get("far") == {"awg0@n1": False, "wg0@n2": False}, got.get("far"))
check("a device whose subscription hides AmneziaWG: its published wg0 still marked — its hidden awg0 counts, as on the panel (review F4)",
      got.get("tablet") == {"wg0@n1": True}, got.get("tablet"))

# ── [2] the octet ──────────────────────────────────────────────────────────────────────────────────────────────────────────
print("[2] the octet, as js/peer-ui.js ipOctet reads it")
O = S._ip_octet
check("10.21.0.143/32 → 143 · 10.21.0.3 → 3 · fd00::7/128 → 7 · fd00::a1 → a1 · none → empty",
      [O("10.21.0.143/32"), O("10.21.0.3"), O("fd00::7/128"), O("fd00::a1"), O(None), O("")] == ["143", "3", "7", "a1", "", ""],
      [O("10.21.0.143/32"), O("10.21.0.3"), O("fd00::7/128"), O("fd00::a1"), O(None), O("")])

print()
if PERTURB:
    ok = bool(FAILS)
    print(("PERTURB OK — %d check(s) went red" % len(FAILS)) if ok else "PERTURB FAILED — the plant was served and every check still passed")
    sys.exit(0 if ok else 1)
print("ALL PASS" if not FAILS else "%d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)
