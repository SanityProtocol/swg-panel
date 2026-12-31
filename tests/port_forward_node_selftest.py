#!/usr/bin/env python3
"""Self-test — a port of the server that leads to a device, or to an address in a network behind it (1.8.14): the node's half.

The panel sends rows {port, proto, ip, to_port, src}; swg-noded opens them with one table of its own, `ip swg_portfwd`, one
conntrack mark bit and one ip rule. A node without rows has none of the three and asks nothing.

  [1] _portfwd_take — a row's address is a device's own on a client interface of this reply, or inside a network this node routes
      for one; a mesh link's peer, a network not carried or refused, nobody allowed, an interface that is down, a port named twice:
      not loaded, reported with the reason; junk skipped; an address in the tunnel of a csqtt / WDTT server of this node, up or down
  [2] _portfwd_nft — golden text for one row; anyone = no source test; both protocols; no rows = only the drop
  [3] _portfwd_holders — a listener by name, a container's DNAT, a hand-made REDIRECT; loopback, a tunnel's own address, another
      device's and another address's rules are not holders; a read that failed is «not known», never «nobody»
  [4] reconcile_portfwd — never a row: asked once, then not one command; a row: the load, the rule, the report; the same again: no
      load; a table flushed in place is loaded again; the main card's address changed: a table with the new one; a taken port is left out and names its holder; a UDP socket that appears on an
      open port counts from the second pass; the last row gone: cut, cleared, deleted, the ip rule last, and all of it again while
      a record is left; a new process finds what an old one left; a refused load closes every port and says failed; who holds what
      not known: what is open stays, nothing new opens, a closed row closes; bridge-mode Docker: nothing
  [5] net_deps reports the capability except in bridge mode; the snapshot carries the report only while there is one; the reply's
      rows are in the route signature; a pass that did not finish is run again
  [6] net_probe_check takes the device's own address, and not a neighbour's; a csqtt / WDTT device's too
  [7] _ensure_smart_nft and _lan_ruleset — the reply line comes first in its chain, only where a port is open
  [8] the real reconcile on the real kernel (throwaway namespaces, `sudo -n`; SKIPPED without), a device whose interface leaves by
      another exit: the visitor reaches it by TCP and UDP and a computer behind it, which sees the node's address; an address not
      allowed gets nothing; without the ip rule nothing answers. Connections that go on while the rows change: UDP sent before the
      port was open arrives; one of two ports to the same place closed; a port led elsewhere; a source taken off; the last row
      closed — and nothing of ours left in the kernel

Run: python3 tests/port_forward_node_selftest.py     (0 = pass)
     --perturb   plant each defect in turn → every one must go RED (exit 0 when all are caught)
"""
import os, re, subprocess, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p2p_policy_selftest as base   # load: the node, compiled once a source

SRC = base.SRC
PLANTS = {   # name: (old text, planted text)
    "hold-python":   ('    if name.startswith("python") and pid:', '    if False:'),
    "take-mesh":     ("        if not sub or _iface_is_mesh(node_cfg, ifn, sub):\n            continue\n        for p in plist or []:\n            ms = [_net_prefix",
                      "        if not sub:\n            continue\n        for p in plist or []:\n            ms = [_net_prefix"),
    "take-uncarried": (" for m in ms[1:] if m and (m, ifn) in kept and m not in refused]", " for m in ms[1:] if m]"),
    "take-nobody":   ("        if st or not ifn or src == [] or any(", "        if st or not ifn or any("),
    "take-down":     ('"down" if ifn and _dev_link_state(ifn) != "up" else ""', '""'),
    "take-noroute":  ('        st = "no_route" if not ifn and any(ip in n for n in off) else', '        st ='),
    "take-twice":    (" or any((x, port) in seen for x in protos):     # nobody", ":     # nobody"),
    "nft-anyaddr":   ('_PORTFWD["here"] = here = _portfwd_here(wan) or', '_PORTFWD["here"] = here = [a for _d, a in _node_addrs()] or'),
    "here-frozen":   ('here = _portfwd_here(wan) or _PORTFWD["here"]', 'here = _PORTFWD["here"] or _portfwd_here(wan)'),
    "here-lost":     ('here = _portfwd_here(wan) or _PORTFWD["here"]', 'here = _portfwd_here(wan)'),
    "here-skips":    ('    return [ip for dev, ip in _portfwd_addrs() if dev == wan]', '    return [ip for dev, ip in _node_addrs() if dev.split("@")[0] == wan]'),
    "miss-lo":       ('ip for dev, ip in _portfwd_addrs() if dev != wan and ip not in here', 'ip for dev, ip in _node_addrs() if dev != wan and ip not in here'),
    "miss-main":     (' if dev != wan and ip not in here and not dev.startswith(_NODE_ADDR_SKIP)', ' if not dev.startswith(_NODE_ADDR_SKIP)'),
    "miss-both":     (' if dev != wan and ip not in here and', ' if dev != wan and'),
    "miss-tunnel":   (' and not dev.startswith(_NODE_ADDR_SKIP)\n', '\n'),
    "miss-private":  ('                              and ipaddress.ip_address(ip).is_global))[:8]', '                              ))[:8]'),
    "miss-nat":      ('    if not _portfwd_public(here):\n        return []\n', ''),
    "at-first":      ('        at = _portfwd_public(here) or next(', '        at = next('),
    "miss-unsent":   ('**({"miss": miss} if miss else {})', '**{}'),
    "asks-once":     ('    _PORTFWD["table"] = _PORTFWD["table"] or None\n', ''),
    "mute-unsaid":   ('        if mute and mute != _PORTFWD["said"]:', '        if False:'),
    "mute-loud":     ('        if mute and mute != _PORTFWD["said"]:', '        if mute:'),
    "nft-noclamp":   ('        L += ["  chain n%d {" % i] + [clamp] * ("tcp" in r["protos"])', '        L += ["  chain n%d {" % i]'),
    "nft-srcopen":   ('% (x, who and "ct original " + who, r["ip"], r["to_port"])', '% (x, "", r["ip"], r["to_port"])'),
    "nft-oldtarget": ('ct reply ip saddr %s ct reply proto-src %d accept" % (x, who and "ct original " + who, r["ip"], r["to_port"])', 'accept" % (x, who and "ct original " + who)'),
    "nft-nodrop":    ('    L += ["    counter drop", "  }", "  chain pre {"', '    L += ["  }", "  chain pre {"'),
    "nft-nomasq":    ('ct status dnat masquerade" % PORTFWD_BIT', 'ct status dnat accept" % PORTFWD_BIT'),
    "nft-noreply":   ('        L += [clamp, "    ct direction reply meta mark set %#x" % PORTFWD_BIT]', '        L += [clamp]'),
    "hold-loop":     (' and h in ("0.0.0.0", "*", "::", *here):', ' and h:'),
    "hold-nodocker": ('    for ln in (nat.stdout or "").splitlines():', "    for ln in ():"),
    "hold-proxy":    ('out.get((f[0], int(q))) or (_portfwd_name', '(_portfwd_name'),
    "hold-unread":   ("    if nat.returncode == 124 or socks.returncode != 0 or not here:", "    if False:"),
    "hold-otheraddr": (" or (to and not any(\n                    ipaddress.ip_address(a) in ipaddress.ip_network(to.group(1), strict=False) for a in here)):", ":"),
    "asks-always":   ('    if NODE_NET == "bridge" or not fwd and _PORTFWD["table"] == "":', '    if NODE_NET == "bridge":'),
    "bridge-opens":  ('    if NODE_NET == "bridge" or not fwd and _PORTFWD["table"] == "":', '    if not fwd and _PORTFWD["table"] == "":'),
    "no-rule":       ("            _portfwd_rule(True, res)                                      # after the load: a refused rule never keeps a closed port open\n", ""),
    "sig-only":      ('        if have.returncode == 0 and "jump old" in', '        if True or "jump old" in'),
    "no-sig":        ('    if _PORTFWD["table"] == sig:', "    if False:"),
    "taken-opens":   ('            if st == "open":\n                keep.append(r)\n', "            keep.append(r)\n"),
    "udp-atonce":    ('and (k[0] == "tcp" or k not in _PORTFWD["open"] or k in _PORTFWD["held"])), None)', '), None)'),
    "unread-closes": ('                st = "open" if _PORTFWD["open"].issuperset(ks) else "failed"', '                st = "failed"'),
    "off-unforgot":  ("    left = not _portfwd_forget([])\n", "    left = False\n"),
    "off-ruleleft":  ("    _portfwd_rule(False, res)\n", ""),
    "off-restart":   ('_PORTFWD["table"] = "" if there is False else "?"', '_PORTFWD["table"] = ""'),
    "off-lateload":  ('        _PORTFWD["table"] = _PORTFWD["table"] or "?"                      #', '        pass                      #'),
    "quiet-loud":    ('            if there is None and not fwd:', '            if False:'),
    "count-stale":   (' + ("|fwd" if spare_fwd else "")', ''),
    "owed-dropped":  ('_PORTFWD["owed"] and not _portfwd_forget(keep)', "False"),
    "again-never":   ("                    if _PORTFWD[\"again\"]:                     #", "                    if False:                     #"),
    "forget-udp":    ("        for ours in (True, False)[:2 if any(", "        for ours in (True, False)[:1 if any("),
    "forget-none":   ("            errs = [err] + [_ct_talk(s, 2, 0x5, g)[1] for g in gone]", "            errs = [err]"),
    "fail-open":     ('        elif _PORTFWD["table"] != "":\n            _portfwd_off(res)\n', ""),
    "fail-says-open": ('                x["st"] = "failed" if x["st"] == "open" else x["st"]\n', '                pass\n'),
    "caps-bridge":   ('**({} if NODE_NET == "bridge" else {"fwd": 1})', '"fwd": 1'),
    "sig-unread":    ('_NET["keyless"], reply.get("fwd"),', '_NET["keyless"],'),
    "take-nogw":     ("if ip in net and ip not in (own, net.network_address, net.broadcast_address)), None)", "if ip in net), None)"),
    "probe-nokey":   ('        if dev:                                      # a csqtt / WDTT device itself', '        if False:                                      # a csqtt / WDTT device itself'),
    "snap-unsent":   ('        snap["fwd"] = _PORTFWD["report"]', '        pass'),
    "probe-any":     ('if (peer and not prefix and str(peer.get("allowed_ips") or "").split(",")[0].strip() == "%s/32" % addr', 'if (peer and not prefix'),
    "probe-norow":   ('and any(isinstance(e, dict) and e.get("ip") == str(addr) for e in (fwd if isinstance(fwd, list) else []))):', 'and True):'),
    "smart-unspared": ('        if spare_fwd:                                          # a reply', '        if False:                                          # a reply'),
    "lan-unspared":  ("    if ports:\n        L.append(", "    if False:\n        L.append("),
    "lan-always":    ("    if ports:\n        L.append(", "    if True:\n        L.append("),
    "smart-always":  ('        if spare_fwd:                                          # a reply', '        if True:                                          # a reply'),
}

ADDR = "2: eth0    inet 169.254.7.7/16 scope link eth0\n2: eth0    inet 192.0.2.1/24 scope global eth0\n3: eth1    inet 203.0.113.5/24 scope global eth1\n"
CONF = "[Interface]\nPrivateKey = x\nAddress = %s\n"


class Box:
    """The reads reconcile_portfwd makes, and what it ran."""
    def __init__(self):
        self.cmds, self.table, self.rules, self.refuse, self.ss, self.nat = [], None, [], False, "", ""
        self.ss_rc, self.links, self.forgot, self.clear = 0, {}, [], True
        self.addr = ADDR
        self.late, self.mute = False, False                  # a load that goes in and runs out of time · an nft that answers no list

    def run(self, args, input_text=None, timeout=20):
        a = list(args); self.cmds.append((a, input_text)); out, rc, err = "", 0, ""
        if a == ["nft", "-f", "-"]:
            if self.refuse and "dnat to" in input_text:
                rc, err = 1, "Error: refused"
            else:
                self.table = input_text
                rc = 124 if self.late and "dnat to" in input_text else 0
        elif a[0] == "nft" and self.mute:
            rc, err = 1, "Error: cache initialization failed: Invalid argument"
        elif a[0] == "nft" and ("list" in a or "delete" in a):
            out, rc, err = (self.table, 0, "") if self.table else ("", 1, "Error: No such file or directory")
            if "delete" in a:
                self.table = None
        elif a[:3] == ["ip", "rule", "show"]:
            out = "0:\tfrom all lookup local\n" + "".join(r + "\n" for r in self.rules)
        elif a[:3] == ["ip", "rule", "add"]:
            self.rules.append("%s:\tfrom all fwmark %s lookup %s" % (a[-1], a[4], a[6]))
        elif a[:3] == ["ip", "rule", "del"]:
            self.rules = [r for r in self.rules if not r.startswith(a[-1] + ":")]
        elif a[:4] == ["ip", "route", "show", "default"]:
            out = "default via 192.0.2.254 dev eth0 proto static\n"
        elif a[:4] == ["ip", "-4", "-o", "addr"]:
            out = self.addr
        elif a[0] == "ss":
            out, rc = self.ss, self.ss_rc
        elif a[0] == "iptables-save":
            out = self.nat
        return types.SimpleNamespace(returncode=rc, stdout=out, stderr=err)


def confs(m, d):
    """A client interface wg0, a mesh link wg9 and a network behind 10.9.0.2 → node_cfg."""
    cfg = {"interfaces": {}}
    for ifn, a in (("wg0", "10.9.0.1/24"), ("wg9", "10.254.0.0/31")):
        with open("%s/%s.conf" % (d, ifn), "w") as f:
            f.write(CONF % a)
        cfg["interfaces"][ifn] = {"conf": "%s/%s.conf" % (d, ifn)}
    m.NODE_NET = "host"
    m._NET.update(kept=[("192.168.10.0/24", "wg0")], refused={})
    return cfg


def node(src):
    """(module, its box, node_cfg) — the kernel's side, its connection records included, played by the box."""
    m = base.load(src); b = Box(); d = tempfile.mkdtemp()
    m.run, m.GEO_DIR = b.run, d + "/geo"
    m._dev_link_state = lambda dev: b.links.get(dev, "up")
    m._portfwd_forget = lambda rows: b.forgot.append([(r["port"], r["proto"]) for r in rows]) or b.clear
    return m, b, confs(m, d)


DESIRED = {"wg0": [{"public_key": "K2", "allowed_ips": "10.9.0.2/32, 192.168.10.0/24, 192.168.77.0/24"}, {"public_key": "K3", "allowed_ips": "10.9.0.3/32"}],
           "wg9": [{"public_key": "M", "allowed_ips": "10.254.0.1/32"}]}
row = lambda port=8081, proto="tcp", ip="10.9.0.2", to=80, src=("192.0.2.9",): {"port": port, "proto": proto, "ip": ip, "to_port": to, "v": "v%s" % port,
                                                                             "src": src if isinstance(src, str) else list(src)}
GOLD = """table ip swg_portfwd {}
delete table ip swg_portfwd
table ip swg_portfwd {
  chain n0 {
    tcp flags syn tcp option maxseg size set 1240
    ip saddr { 192.0.2.9/32 } ct mark set ct mark or 0x20000000
    ip saddr { 192.0.2.9/32 } ip protocol tcp dnat to 10.9.0.2:80
  }
  chain e0 {
    ct original protocol tcp ct original ip saddr { 192.0.2.9/32 } ct reply ip saddr 10.9.0.2 ct reply proto-src 80 accept
  }
  chain old {
    tcp flags syn tcp option maxseg size set 1240
    ct direction reply meta mark set 0x20000000
    ct original protocol tcp ct original proto-dst vmap { 8081 : jump e0 }
    counter drop
  }
  chain pre {
    type filter hook prerouting priority mangle + 8; policy accept;
    ct mark and 0x20000000 != 0x0 jump old
  }
  chain nat {
    type nat hook prerouting priority dstnat + 5; policy accept;
    iifname "eth0" ip daddr { 169.254.7.7, 192.0.2.1 } ip protocol . th dport vmap { tcp . 8081 : jump n0 }
  }
  chain post {
    type nat hook postrouting priority srcnat - 5; policy accept;
    ct mark and 0x20000000 != 0x0 ct status dnat masquerade
  }
}
"""

WIRE = r'''
set -u
mount -t sysfs sysfs /sys      # the namespace's own interfaces, not the host's
unshare -n sleep 120 & C=$!
unshare -n sleep 120 & X=$!
sleep 0.3
trap 'kill $C $X 2>/dev/null' EXIT
in_(){ local p=$1; shift; nsenter -t $p -n "$@"; }
for p in $$ $C $X; do in_ $p ip link set lo up; for k in all default; do in_ $p sysctl -qw net.ipv4.conf.$k.rp_filter=0 net.ipv4.conf.$k.src_valid_mark=0; done; done
ip link add wg0 type veth peer name vc && ip link set vc netns $C && ip addr add 10.9.0.1/24 dev wg0 && ip link set wg0 up \
 && ip link add eth0 type veth peer name vx && ip link set vx netns $X && ip addr add 192.0.2.1/24 dev eth0 && ip link set eth0 up \
 && ip route add default via 192.0.2.254 dev eth0 \
 && ip link add leg type dummy && ip link set leg up && ip route add default dev leg table 7001 && ip rule add from 10.9.0.0/24 lookup 7001 pref 7001 \
 && ip route add 192.168.10.0/24 via 10.9.0.2 && sysctl -qw net.ipv4.ip_forward=1 \
 && in_ $C ip addr add 10.9.0.2/24 dev vc && in_ $C ip link set vc up && in_ $C ip addr add 192.168.10.12/32 dev lo && in_ $C ip route add default via 10.9.0.1 \
 && in_ $X ip addr add 192.0.2.9/24 dev vx && in_ $X ip addr add 192.0.2.10/24 dev vx && in_ $X ip link set vx up || { echo "@SETUP failed"; exit 0; }
nft 'table ip warm { chain c { type filter hook prerouting priority 0; ct state new counter; }; }' || { echo "@SETUP nft"; exit 0; }   # connections are recorded, as on any node
"$1" -B "$2" --wire "$3" $C $X
'''

FAR = r'''        # the device's namespace: each answers with its own name and the address it sees
import socket, threading
def tcp(name, ip, port):
    s = socket.create_server((ip, port))
    while True:
        c, a = s.accept(); threading.Thread(target=talk, args=(name, c, a), daemon=True).start()
def talk(name, c, a):
    while c.recv(100): c.sendall((name + " " + a[0]).encode())
def udp(name, ip, port):
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind((ip, port))
    while True:
        d, a = u.recvfrom(100); u.sendto((name + " " + a[0]).encode(), a)
T = [threading.Thread(target=f, args=a, daemon=True) for f, a in ((tcp, ("dev", "10.9.0.2", 80)), (tcp, ("pc", "192.168.10.12", 80)),
                                                                  (udp, ("dev", "10.9.0.2", 9000)), (udp, ("pc", "192.168.10.12", 9001)))]
for t in T: t.start()
print("up", flush=True); T[0].join()
'''

VISITOR = r'''    # «new NAME SRC PORT tcp|udp» opens a connection that stays; «say NAME» goes on with it → what answered, or none
import socket, sys
S = {}
for ln in sys.stdin:
    a = ln.split()
    if a[0] == "new":
        s = S[a[1]] = socket.socket(socket.AF_INET, socket.SOCK_DGRAM if a[4] == "udp" else socket.SOCK_STREAM); s.settimeout(1)
        s.bind((a[2], 0))
        try: s.connect(("192.0.2.1", int(a[3])))
        except OSError: pass
    try: S[a[1]].sendall(b"x"); r = S[a[1]].recv(100).decode()
    except OSError: r = ""
    print(r or "none", flush=True)
'''


def wire(src):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(src)
    try:
        r = subprocess.run(["sudo", "-n", "unshare", "-n", "-m", "bash", "-s", sys.executable, os.path.abspath(__file__), f.name],
                           input=WIRE, capture_output=True, text=True, timeout=180)
    finally:
        os.unlink(f.name)
    return dict(ln[1:].split(" ", 1) for ln in r.stdout.splitlines() if ln.startswith("@") and " " in ln), (r.stderr or "")[-400:]


def wire_main(srcf, c, x):
    """In the node's namespace, as root: the node's own passes, and connections that live through them."""
    with open(srcf) as f:
        m = base.load(f.read())
    d = tempfile.mkdtemp(); m.GEO_DIR = d; cfg = confs(m, d)
    at = lambda pid, code, **kw: subprocess.Popen(["nsenter", "-t", pid, "-n", sys.executable, "-c", code], stdout=subprocess.PIPE, text=True, **kw)
    far, vis = at(c, FAR), at(x, VISITOR, stdin=subprocess.PIPE)
    far.stdout.readline()

    def ask(*a):
        vis.stdin.write(" ".join(map(str, a)) + "\n"); vis.stdin.flush()
        return vis.stdout.readline().strip()

    def go(*rows):
        m._LOOP["n"] += 1; res = {"changed": 0, "errors": []}
        m.reconcile_portfwd(cfg, list(rows), DESIRED, res)
        if res["errors"]:
            print("@ERR", res["errors"])
    say = lambda k, v: print("@%s %s" % (k, v), flush=True)
    A, B, U = row(), row(8082, ip="192.168.10.12", src="any"), row(9000, "udp", to=9000)
    try:
        ask("new", "early", "192.0.2.9", 9000, "udp")
        go(A, B, U)
        say("EARLY", ask("say", "early"))
        subprocess.run(["ip", "rule", "del", "pref", "6879"]); say("NORULE", ask("new", "n", "192.0.2.9", 8081, "tcp")); go(A, B, U)
        say("DEV", ask("new", "t1", "192.0.2.9", 8081, "tcp")); say("LAN", ask("new", "t2", "192.0.2.9", 8082, "tcp")); say("UDP", ask("new", "u1", "192.0.2.9", 9000, "udp"))
        say("OTHER", ask("new", "n", "192.0.2.10", 8081, "tcp")); say("ANY", ask("new", "n", "192.0.2.10", 8082, "tcp"))
        go(A, B, U, row(8083)); ask("new", "t3", "192.0.2.9", 8083, "tcp"); go(A, B, U)
        say("TWIN", ask("say", "t3")); say("KEPT", ask("say", "t1"))
        go(A, row(8082, src="any"), row(9000, "udp", ip="192.168.10.12", to=9001))
        say("LED_TCP", ask("say", "t2")); say("LED_UDP", ask("say", "u1")); say("LED_NEW", ask("new", "t4", "192.0.2.9", 8082, "tcp"))
        go(row(src=("192.0.2.10",)), row(8082, src="any"), row(9000, "udp", src=("192.0.2.10",), to=9000))
        say("SRC_TCP", ask("say", "t1")); say("SRC_UDP", ask("say", "u1")); say("SRC_NEW", ask("new", "t5", "192.0.2.10", 8081, "tcp"))
        go()
        say("SHUT", ask("say", "t4") + " " + ask("say", "t5"))
        import socket, struct
        with socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 12) as s:
            s.settimeout(5); bit = struct.pack(">I", m.PORTFWD_BIT)
            left = len(m._ct_talk(s, 1, 0x301, b"".join(struct.pack("=HH", 8, t) + bit for t in (8, 21)), lambda msg: 1)[0])
        q = lambda *a: subprocess.run(a, capture_output=True, text=True).stdout
        say("LEFT", "%d %d %d" % (left, "swg_portfwd" in q("nft", "list", "tables"), "6879:" in q("ip", "rule", "show")))
        go(U); say("REOPEN", ask("say", "u1"))
    finally:
        for p in (far, vis):
            p.kill(); p.wait()
    return 0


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
    m, b, cfg = node(src)
    kept = set(m._NET["kept"])
    take = lambda rows, refused=(): m._portfwd_take(cfg, rows, DESIRED, kept, refused)
    # [1]
    got, bad = take([row(), row(8082, ip="192.168.10.12", src="any"), "junk", {"port": 1}, row(0), row(8083, proto="icmp"), row(True)])
    ok([(r["port"], r["ip"], r["iface"], r["src"]) for r in got] == [(8081, "10.9.0.2", "wg0", ["192.0.2.9/32"]), (8082, "192.168.10.12", "wg0", None)] and bad == [],
       "[1] a device's own address and one behind it are taken, junk skipped (%s | %s)" % (got, bad))
    for r, what, st in ((row(ip="10.254.0.1"), "a mesh link's peer", "failed"), (row(ip="192.168.77.5"), "a network not carried here", "no_route"),
                        (row(ip="10.9.0.9"), "nobody's address", "failed"), (row(src=()), "nobody allowed", "failed"), (row(ip="fd00::1"), "an IPv6 address", "failed")):
        ok(take([r]) == ([], [(8081, "tcp", "v8081", st)]), "[1] %s: not loaded, reported as %s (%s)" % (what, st, take([r])))
    ok(take([row(ip="192.168.10.12")], {"192.168.10.0/24": {}}) == ([], [(8081, "tcp", "v8081", "no_route")]), "[1] a network this node refused: not loaded")
    b.links["wg0"] = "down"
    ok(take([row()]) == ([], [(8081, "tcp", "v8081", "down")]), "[1] an interface that is not up: not loaded, or a visitor would leave by the default route (%s)" % (take([row()]),))
    b.links.clear()
    got, bad = take([row(), row(proto="both", ip="10.9.0.3"), row(proto="udp", ip="10.9.0.3")])
    ok([(r["ip"], r["proto"]) for r in got] == [("10.9.0.2", "tcp"), ("10.9.0.3", "udp")] and bad == [(8081, "both", "v8081", "failed")],
       "[1] a port named twice keeps its first row; the same number on the other protocol is its own (%s | %s)" % (got, bad))
    # [2]
    HERE = ["192.0.2.1", "169.254.7.7"]
    one = m._portfwd_nft(take([row()])[0], "eth0", 1240, HERE)
    squash = lambda t: re.sub(r"\s+", " ", t).strip()
    ok(squash(one) == squash(GOLD), "[2] one row: the table exactly\n%s" % ("" if squash(one) == squash(GOLD) else one))
    two = m._portfwd_nft(take([row(proto="both", src="any"), row(8082, ip="192.168.10.12", src=("192.0.2.0/25", "192.0.2.128/25"))])[0], "eth0", 1240, HERE)
    ok("chain e0 {\n    ct original protocol tcp ct reply ip saddr 10.9.0.2 ct reply proto-src 80 accept\n    ct original protocol udp ct reply" in two
       and "ct original protocol tcp ct original proto-dst vmap { 8081 : jump e0, 8082 : jump e1 }" in two and "ct original protocol udp ct original proto-dst vmap { 8081 : jump e0 }" in two and "tcp . 8081 : jump n0, udp . 8081 : jump n0, tcp . 8082 : jump n1" in two
       and "ct original protocol tcp ct original ip saddr { 192.0.2.0/24 } ct reply ip saddr 192.168.10.12" in two and "ip protocol udp dnat to 10.9.0.2:80" in two,
       "[2] anyone: no source test; both protocols on one row; sources merged")
    none = m._portfwd_nft([], "eth0", 536)
    ok("dnat" not in none and "masquerade" not in none and "jump old" in none and "counter drop" in none, "[2] no rows: only the drop of what is still open")
    # [3]
    b.ss = ('tcp LISTEN 0 511 0.0.0.0:80 0.0.0.0:* users:(("nginx",pid=1,fd=6))\nudp UNCONN 0 0 0.0.0.0:51820 0.0.0.0:*\n'
            'tcp LISTEN 0 5 127.0.0.1:8090 0.0.0.0:* users:(("app",pid=2,fd=3))\nudp UNCONN 0 0 127.0.0.53%lo:53 0.0.0.0:*\ntcp LISTEN 0 5 [::1]:8091 [::]:*\ntcp LISTEN 0 5 *:8443 *:*\n'
            'tcp LISTEN 0 5 10.9.0.1:8092 0.0.0.0:* users:(("tun",pid=3,fd=3))\ntcp LISTEN 0 5 [2001:db8::1]:8093 [::]:*\ntcp LISTEN 0 5 192.0.2.1:8094 0.0.0.0:*\n'
            'tcp LISTEN 0 5 0.0.0.0:8080 0.0.0.0:* users:(("docker-proxy",pid=4,fd=3))\n')
    b.nat = ("-A DOCKER ! -i br-1 -p tcp -m tcp --dport 8080 -j DNAT --to-destination 172.18.0.2:80\n"
             "-A PREROUTING -i eth0 -p udp -m udp --dport 7000:7002 -j REDIRECT --to-ports 7443\n"
             "-A PREROUTING -i eth1 -p tcp -m tcp --dport 7100 -j REDIRECT --to-ports 1\n"
             "-A PREROUTING -d 203.0.113.5/32 -p tcp -m tcp --dport 7200 -j DNAT --to-destination 10.0.0.1\n"
             "-A DOCKER -d 127.0.0.1/32 ! -i br-1 -p tcp -m tcp --dport 7300 -j DNAT --to-destination 172.18.0.3:80\n"
             "-A PREROUTING -d 10.0.0.1/255.0.255.0 -p tcp -m tcp --dport 7500 -j DNAT --to-destination 10.0.0.1\n"
             "-A PREROUTING -d 192.0.2.1/32 -p tcp -m multiport --dports 7400,7401 -j DNAT --to-destination 10.0.0.1\n")
    m._LOOP["n"] += 1
    ok(m._portfwd_here("eth0") == HERE[::-1] and m._portfwd_here("eth9") == [], "[3] the main card's addresses, a second one too, and no other card's (%s)" % m._portfwd_here("eth0"))
    h = m._portfwd_holders("eth0", HERE)
    want = {("tcp", 80): "nginx", ("udp", 51820): "", ("tcp", 8443): "", ("tcp", 8094): "", ("tcp", 8080): "Docker", ("udp", 7000): "iptables", ("udp", 7001): "iptables",
            ("udp", 7002): "iptables", ("tcp", 7400): "iptables", ("tcp", 7401): "iptables"}
    prog = lambda *a: subprocess.Popen([sys.executable, "-c", "import sys, time; print(1, flush=True); time.sleep(60)", *a], stdout=subprocess.PIPE)
    ps_ = [prog("/opt/swg-sub/swg-sub"), prog("/srv/shop.py")]
    try:
        for p_ in ps_:
            p_.stdout.readline()
        names = [m._portfwd_name("python3", str(p_.pid)) for p_ in ps_] + [m._portfwd_name("nginx", "1"), m._portfwd_name("python3", None)]
        b.ss += 'tcp LISTEN 0 5 0.0.0.0:8444 0.0.0.0:* users:(("python3",pid=%d,fd=3))\n' % ps_[0].pid
        m._LOOP["n"] += 1
        ok(names == ["swg-sub", "python3", "nginx", "python3"] and m._portfwd_holders("eth0", HERE).get(("tcp", 8444)) == "swg-sub",
           "[3] a program of ours is named by its file, not «python3» (%s)" % names)
    finally:
        for p_ in ps_:
            p_.kill(); p_.wait()
    ok(h == want, "[3] who holds which port (%s)" % {k: (h.get(k), want.get(k)) for k in set(h) | set(want) if h.get(k) != want.get(k)})
    b.ss_rc = 1; m._LOOP["n"] += 1
    ok(m._portfwd_holders("eth0", HERE) == "ss", "[3] ss did not answer: not known, which is not «nobody»")
    b.ss_rc = 0
    ok(m._portfwd_holders("eth0", []) == "ip addr", "[3] …nor when the card's addresses could not be read")
    # [4]
    def go(rows, desired=DESIRED):
        m._LOOP["n"] += 1; b.cmds.clear(); b.forgot.clear(); res = {"changed": 0, "errors": []}
        m.reconcile_portfwd(cfg, rows, desired, res)
        return res, [i for a, i in b.cmds if a == ["nft", "-f", "-"]]
    states = lambda: {r["port"]: r["st"] for r in (m._PORTFWD["report"] or {}).get("rows") or []}
    b.ss = b.nat = ""
    res, loads = go(None)
    ok(not loads and res["changed"] == 0 and not any({"add", "del", "delete"} & set(a) for a, _i in b.cmds), "[4] never a row: looked once, nothing changed (%s)" % b.cmds)
    go(None)
    ok(not b.cmds, "[4] …and from then on not one command")
    res, loads = go([row()])
    ok(len(loads) == 1 and squash(loads[0]) == squash(GOLD) and b.rules == ["6879:\tfrom all fwmark 0x20000000/0x20000000 lookup main"] and not res["errors"],
       "[4] a row: the table and the rule (%s %s)" % (b.rules, res))
    ok(m._PORTFWD["report"] == {"at": "192.0.2.1", "rows": [{"port": 8081, "proto": "tcp", "v": "v8081", "st": "open"}]}, "[4] …and the report (%s)" % m._PORTFWD["report"])
    ok(b.forgot == [[(8081, "tcp")]], "[4] …and the connections it no longer means are cleared (%s)" % b.forgot)
    res, loads = go([row()])
    ok(not loads and res["changed"] == 0 and not b.forgot, "[4] the same again: nothing loaded, no connection looked at")
    b.table = "table ip swg_portfwd {\n}\n"
    ok(len(go([row()])[1]) == 1, "[4] a table flushed in place is loaded again")
    b.ss = 'tcp LISTEN 0 511 0.0.0.0:8081 0.0.0.0:* users:(("nginx",pid=1,fd=6))\n'
    res, loads = go([row(), row(8082, src="any")])
    ok("8081" not in b.table and "tcp . 8082" in b.table and {"port": 8081, "proto": "tcp", "v": "v8081", "st": "taken", "by": "nginx"} in m._PORTFWD["report"]["rows"],
       "[4] a taken port is left out and names its holder (%s)" % m._PORTFWD["report"])
    b.ss = ""; go([row(9000, "udp")])
    b.ss = "udp UNCONN 0 0 0.0.0.0:9000 0.0.0.0:*\n"
    a1 = go([row(9000, "udp")]) and m._PORTFWD["report"]["rows"][0]["st"]; a2 = go([row(9000, "udp")]) and m._PORTFWD["report"]["rows"][0]["st"]
    ok((a1, a2) == ("open", "taken"), "[4] a UDP socket on an open port counts from the second pass (%s, %s)" % (a1, a2))
    b.ss = ""; go([row(), row(8083)]); b.ss_rc = 1
    go([row(), row(8082)])
    ok(states() == {8081: "open", 8082: "failed"} and "8081" in b.table and "8082" not in b.table and "8083" not in b.table and m._PORTFWD["again"],
       "[4] who holds what not known: the open one stays, nothing new opens, the closed one closes, and it is asked again (%s)" % states())
    said = []; m.log = lambda prio, msg, *a: said.append(msg % a)
    m._PORTFWD["said"] = ""; go([row(), row(8082)]); go([row(), row(8082)])
    ok(len(said) == 1 and "`ss`" in said[0], "[4] …and the log names what did not answer, once (%s)" % said)
    b.ss_rc = 0; go([row()])
    b.addr = ADDR.replace("192.0.2.1/24", "192.0.2.77/24"); res, loads = go([row()])
    ok(len(loads) == 1 and "192.0.2.77" in loads[0] and "192.0.2.1 " not in loads[0] and m._PORTFWD["report"]["at"] == "192.0.2.77", "[4] the server's address changed: the table with the new one, none for the old (%s)" % loads)
    b.addr = ""; res, loads = go([row()])
    ok(not loads and states() == {8081: "open"}, "[4] its addresses not readable for a moment: what is open stays (%s %s)" % (states(), res))
    kept_ = m._PORTFWD["here"]; m._PORTFWD["here"] = []; res, loads = go([row(), row(8082)])
    ok(not any("8082" in t for t in loads) and states()[8082] != "open" and m._PORTFWD["again"], "[4] …never known at all: nothing new opens, asked again (%s)" % states())
    m._PORTFWD["here"] = kept_
    b.addr = "2: wg-lan    inet 192.0.2.1/24 scope global wg-lan\n"
    ok(m._PASS.clear() or m._portfwd_here("wg-lan") == ["192.0.2.1"], "[4] a main card with a tunnel's or a bridge's name counts")
    b.addr = (ADDR + "1: lo    inet 127.0.0.1/8 scope host lo\n1: lo    inet 8.8.4.4/32 scope global lo\n4: dummy0    inet 8.8.8.8/32 scope global dummy0\n4: dummy0    inet 10.1.1.1/32 scope global dummy0\n"
              "2: eth0    inet 1.1.1.1/32 scope global eth0\n4: dummy0    inet 1.1.1.1/32 scope global dummy0\n5: wgx    inet 9.9.9.9/32 scope global wgx\n5: docker0    inet 9.9.9.10/24 scope global docker0\n")
    go([row()])
    ok(m._PORTFWD["report"].get("miss") == ["8.8.4.4", "8.8.8.8"] and m._PORTFWD["report"]["at"] == "1.1.1.1" and "8.8." not in b.table and "1.1.1.1" in b.table,
       "[4] public addresses on the loopback and a dummy device: named, for no port is open there; not a private one, a tunnel's, a bridge's or the main card's, whose public one is what a visitor is given (%s)" % m._PORTFWD["report"])
    b.addr = ADDR + "1: lo    inet 8.8.4.4/32 scope global lo\n"; go([row()])
    ok("miss" not in m._PORTFWD["report"] and m._PORTFWD["report"]["at"] == "192.0.2.1", "[4] …none while the main card has no public address: a provider may translate that very one to it (%s)" % m._PORTFWD["report"])
    b.addr = ADDR; go([row()]); b.clear = False
    res, loads = go(None)
    ok(len(loads) == 1 and "counter drop" in loads[0] and "dnat" not in loads[0] and b.table == loads[0] and b.rules and m._PORTFWD["again"] and m._PORTFWD["report"] is None,
       "[4] the last row gone, a connection's record left: cut by the empty table, which stays, and run again (%s)" % res)
    b.clear = True; go(None); did = [a for a, _i in b.cmds]
    gone, rule = ["nft", "delete", "table", "ip", "swg_portfwd"], ["ip", "rule", "del", "pref", "6879"]
    ok(b.table is None and not b.rules and gone in did and rule in did and did.index(gone) < did.index(rule) and not m._PORTFWD["again"],
       "[4] …cleared: the table goes, the ip rule last (%s)" % did)
    go(None)
    ok(not b.cmds, "[4] …and nothing is asked any more (%s)" % b.cmds)
    go([row()]); m._PORTFWD.update(table=None, open=set()); go(None)
    ok(b.table is None and not b.rules, "[4] a new process takes away what the old one left")
    b.rules = ["6879:\tfrom all fwmark 0x20000000/0x20000000 lookup main"]; m._PORTFWD.update(table=None); go(None)
    ok(not b.rules, "[4] …an ip rule left alone too")
    go([row()]); b.refuse = True
    res, loads = go([row(), row(8082)])
    ok(b.table is None and set(states().values()) == {"failed"} and res["errors"], "[4] a refused load closes every port and says so (%s)" % res)
    b.refuse = False; go([row()])
    ok(states() == {8081: "open"}, "[4] …and opens them once it is taken")
    go(None); b.late = True; go([row()]); b.late = False
    ok(b.table is None and states() == {8081: "failed"}, "[4] a first load that ran out of time and went in all the same is taken away again, not left open (%s)" % states())
    go(None); b.table = "table ip swg_portfwd {\n}\n"; go(None); m._force_reverify(); go(None)
    ok(b.table is None, "[4] a closed table loaded again by hand goes at the half-hourly re-check")
    go(None)
    ok(not b.cmds, "[4] …after which it is not one command again")
    m._PORTFWD.update(table=None); b.mute = True
    res, loads = go(None)
    ok(not res["errors"] and not loads and not m._PORTFWD["again"], "[4] nft does not answer on a node without a port: no error, no pass of its own (%s)" % res)
    b.mute = False
    m2, b2, cfg2 = node(src); m2.NODE_NET = "bridge"
    m2.reconcile_portfwd(cfg2, [row()], DESIRED, {"changed": 0, "errors": []})
    ok(not b2.cmds and m2._PORTFWD["report"] is None, "[4] bridge-mode Docker: nothing")
    # [5]
    m._resolvers = m2._resolvers = lambda: ([], True)
    ok(m.net_deps().get("fwd") == 1 and "fwd" not in m2.net_deps(), "[5] the capability, except in bridge mode")
    ok(re.search(r'    if _PORTFWD\["report"\]:[^\n]*\n        snap\["fwd"\] = _PORTFWD\["report"\]\n', src) is not None, "[5] the snapshot carries the report only while there is one")
    sig = src[src.find("_route_sig = "):]
    ok('reply.get("fwd")' in sig[:sig.find("reconcile_portfwd(")], "[5] the reply's rows are in the route signature, before the pass that reads them")
    ok(0 < src.find("reconcile_portfwd(_ncfg, reply") < src.find("reconcile_cascade(node_cfg, reply"), "[5] …which runs before the cascade")
    again = src.find('if _PORTFWD["again"]:')
    ok(0 < again and "reconcile_portfwd(_ncfg, reply" in src[again:again + 260], "[5] a pass that did not finish is run on the next sync, with the routing unchanged")
    # [6]
    m3, b3, cfg3 = node(src)
    v = lambda a, *to: m3.net_probe_check(cfg3, {"id": "t", "iface": "wg0", "pubkey": "K2", "addr": a, "port": 80}, DESIRED, [{"ip": x} for x in to])
    own, bare, other = v("10.9.0.2", "10.9.0.2"), v("10.9.0.2", "192.168.10.12"), v("10.9.0.3", "10.9.0.3")
    ok(own[0] is None and own[1]["prefix"] == "10.9.0.2/32", "[6] the device's own address, where a port leads to it (%s)" % (own,))
    ok((bare[0] or {}).get("verdict") == "not_carried", "[6] …and not where none does (%s)" % (bare,))
    ok((other[0] or {}).get("verdict") == "not_carried", "[6] …nor a neighbour's (%s)" % (other,))
    ok('_ndes, online_max, reply.get("fwd"))' in src and "net_probe_check(node_cfg, req, desired, fwd)" in src, "[6] the sync loop hands it the reply's ports")
    kcfg = dict(cfg3, interfaces={**cfg3["interfaces"], "csq0": {"keyless": True, "addr": "10.66.1.1/24", "held": {}}})
    kv = lambda a, *to: m3.net_probe_check(kcfg, {"id": "t", "iface": "csq0", "pubkey": "csq0:pw", "addr": a, "port": 80}, DESIRED, [{"ip": x} for x in to])
    got = kv("10.66.1.5", "10.66.1.5")
    ok(got[0] is None and (got[1]["iface"], got[1]["src"], got[1]["prefix"], got[1].get("own")) == ("csq0", "10.66.1.1", "10.66.1.5/32", True), "[6] a csqtt / WDTT device's own (%s)" % (got,))
    ok((kv("10.66.1.6", "10.66.1.5")[0] or {}).get("verdict") == "not_carried", "[6] …only where a port leads")
    rows, bad = m3._portfwd_take(kcfg, [row(ip="10.66.1.5"), row(port=8091, ip="10.66.1.1"), row(port=8092, ip="10.67.1.5")], DESIRED, set(), {})
    ok([(r["ip"], r["iface"]) for r in rows] == [("10.66.1.5", "csq0")] and [b[0] for b in bad] == [8091, 8092], "[1] such a device is opened in its server's tunnel; the server's own address and one outside are not (%s, %s)" % (rows, bad))
    # [7]
    def smart(**kw):
        ms, bs, _ = node(src); out = []
        def rec(args, input_text=None, timeout=20):
            if list(args)[:2] == ["nft", "-f"]:
                out.append(input_text if args[2] == "-" else open(args[2]).read())
            return bs.run(args, input_text, timeout)
        ms.run = rec
        ms._ensure_smart_nft([{"subnet": "10.9.0.0/24", "category": "all", "table": 7001, "action": "exit"}], [], {"changed": 0, "errors": []}, queue=False, **kw)
        return "\n".join(out)
    on, off = smart(spare_fwd=True), smart()
    pre = [ln for ln in on.splitlines() if ln.startswith("add rule inet swg_smart prerouting ")]
    ok(pre and "ct direction reply ct mark and 0x20000000 != 0x0 return" in pre[0], "[7] the reply line is the chain's first (%s)" % pre[:2])
    ok("0x20000000" not in off and off, "[7] no open port: the chain as before")
    lan = lambda *a: [ln.strip() for ln in m._lan_ruleset(["192.168.1.0/24"], ["wg0"], (), *a).splitlines()]
    hook = next((i for i, ln in enumerate(lan(True)) if ln.startswith("type filter hook forward")), -2)
    ok(lan(True)[hook + 1] == "ct direction reply ct mark and 0x20000000 != 0x0 accept" and "0x20000000" not in " ".join(lan()),
       "[7] a closed LAN lets a device answer a visitor from it, only where a port is open (%s)" % lan(True)[hook + 1])
    ok('("|fwd" if spare_fwd else "")).encode()' in src, "[7] …and the counters are rebuilt when the first port opens")
    m._PORTFWD["want"] = True; on_ = m._rbl_uncat(); m._PORTFWD["want"] = False
    ok(on_ == ["and", "0xdfffffff"] and m._rbl_uncat() == [], "[7] the open ports' bit is no category (%s)" % on_)
    # [8]
    if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode != 0:
        print("  SKIPPED [8] the real kernel — no `sudo -n` here")
        return
    w, err = wire(src)
    if "SETUP" in w or "REOPEN" not in w:
        ok(False, "[8] the rig did not come up (%s %s)" % (w, err)); return
    ok("ERR" not in w, "[8] every pass finished (%s)" % w.get("ERR"))
    ok(w["NORULE"] == "none", "[8] control: without the ip rule nothing answers (%s)" % w["NORULE"])
    ok((w["DEV"], w["LAN"], w["UDP"]) == ("dev 10.9.0.1", "pc 10.9.0.1", "dev 10.9.0.1"), "[8] the device, a computer behind it and UDP answer, and see the node's address (%s)" % w)
    ok(w["OTHER"] == "none" and w["ANY"] == "pc 10.9.0.1", "[8] an address not allowed gets nothing; a port open to anyone answers it")
    ok(w["EARLY"] == "dev 10.9.0.1", "[8] a visitor whose UDP was sent before the port was open arrives once it is (%s)" % w["EARLY"])
    ok((w["TWIN"], w["KEPT"]) == ("none", "dev 10.9.0.1"), "[8] one of two ports to the same place closed: its connection ends, the other's goes on (%s, %s)" % (w["TWIN"], w["KEPT"]))
    ok((w["LED_TCP"], w["LED_UDP"], w["LED_NEW"]) == ("none", "pc 10.9.0.1", "dev 10.9.0.1"),
       "[8] led elsewhere: the TCP connection ends, UDP goes on to the new place, new ones too (%s)" % [w[k] for k in ("LED_TCP", "LED_UDP", "LED_NEW")])
    ok((w["SRC_TCP"], w["SRC_UDP"], w["SRC_NEW"]) == ("none", "none", "dev 10.9.0.1"), "[8] a source taken off is cut, the one put in arrives (%s)" % [w[k] for k in ("SRC_TCP", "SRC_UDP", "SRC_NEW")])
    ok(w["SHUT"] == "none none" and w["LEFT"] == "0 0 0", "[8] the last row closed ends what is open; no record, table or ip rule is left (%s | %s)" % (w["SHUT"], w["LEFT"]))
    ok(w["REOPEN"] == "dev 10.9.0.1", "[8] opened again, the same visitor arrives (%s)" % w["REOPEN"])


def main():
    if "--wire" in sys.argv:
        return wire_main(*sys.argv[sys.argv.index("--wire") + 1:])
    if "--perturb" in sys.argv:
        missed, only = [], [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]
        for name, (old, new) in PLANTS.items():
            if only and name not in only:
                continue
            if SRC.count(old) != 1:
                print("PLANT %-14s anchor missing — fix the plant" % name); missed.append(name); continue
            try:
                compile(SRC.replace(old, new), "planted", "exec")
            except SyntaxError as e:
                print("PLANT %-14s does not compile (%s) — fix the plant" % (name, e)); missed.append(name); continue
            f = run_checks(SRC.replace(old, new), stop=True)
            print("PLANT %-14s %s" % (name, ("RED  (" + f[0][:150] + ")") if f else "GREEN — NOT CAUGHT"))
            if not f:
                missed.append(name)
        print("perturb:", "all caught" if not missed else "MISSED " + ", ".join(missed))
        return 1 if missed else 0
    f = run_checks(SRC)
    print("port_forward_node_selftest:", "PASS" if not f else "FAIL (%d)" % len(f))
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main())
