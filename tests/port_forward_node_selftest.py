#!/usr/bin/env python3
"""Self-test — a port of the server that leads to a device, or to an address in a network behind it (1.8.14): the node's half.

The panel sends rows {port, proto, ip, to_port, src}; swg-noded opens them with one table of its own, `ip swg_portfwd`, one
conntrack mark bit and one ip rule. A node without rows has none of the three and asks nothing.

  [1] _portfwd_take — a row's address is a device's own on a client interface of this reply, or inside a network this node routes
      for one; a mesh link's peer, a network not carried or refused, nobody allowed, a port named twice: not loaded, reported;
      junk skipped
  [2] _portfwd_nft — golden text for one row; anyone = no source set; both protocols; no rows = only the drop
  [3] _portfwd_holders — a listener by name, a container's DNAT, a hand-made REDIRECT; loopback, another device's and another
      address's rules are not holders
  [4] reconcile_portfwd — never a row: no command at all; a row: the rule, the load, the report; the same again: no load; a table
      flushed in place is loaded again; a taken port is left out and names its holder; a UDP socket that appears on an open port
      counts from the second pass; the last row gone: the empty table stays, and after a restart nothing does; a refused load
      closes every port and says failed; bridge-mode Docker: nothing
  [5] net_deps reports the capability except in bridge mode; the snapshot carries the report only while there is one; the reply's
      rows are in the route signature
  [6] net_probe_check takes the device's own address, and not a neighbour's
  [7] _ensure_smart_nft — the reply line comes first in its chain, only where a port is open
  [8] on the real kernel (throwaway namespaces, `sudo -n`; SKIPPED without): a device whose interface leaves by another exit; the
      visitor reaches it by TCP and UDP and a computer behind it, which sees the node's address; an address not allowed gets
      nothing; without the ip rule nothing answers; the row closed ends the connection already open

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
    "take-nobody":   ("        if not ifn or src == [] or any(", "        if not ifn or any("),
    "take-twice":    (" or any((x, port) in seen for x in protos):     # nobody", ":     # nobody"),
    "nft-anyaddr":   ("fib daddr type local ip protocol . th dport vmap", "ip protocol . th dport vmap"),
    "nft-noclamp":   ('        L += ["  chain n%d {" % i] + [clamp] * ("tcp" in r["protos"])', '        L += ["  chain n%d {" % i]'),
    "nft-srcopen":   ('        L += ["  }", "  chain e%d {" % i, "    %saccept" % w, "  }"]', '        L += ["  }", "  chain e%d {" % i, "    accept", "  }"]'),
    "nft-nodrop":    ('    L += ["    counter drop", "  }", "  chain pre {"', '    L += ["  }", "  chain pre {"'),
    "nft-nomasq":    ('ct status dnat masquerade" % PORTFWD_BIT', 'ct status dnat accept" % PORTFWD_BIT'),
    "nft-noicmp":    ('        L += [clamp, "    ip protocol icmp meta mark set %#x accept" % PORTFWD_BIT,', '        L += [clamp,'),
    "hold-loop":     ('not h.startswith(("127.", "::ffff:127.")) and h != "::1"', 'True'),
    "hold-nodocker": ("    for ln in (run([\"iptables-save\", \"-t\", \"nat\"]).stdout or \"\").splitlines():", "    for ln in ():"),
    "hold-otheraddr": (" or (to and not any(\n                ipaddress.ip_address(a) in ipaddress.ip_network(to.group(1), strict=False) for a in here)):", ":"),
    "asks-always":   ('    if NODE_NET == "bridge" or not (fwd or _portfwd_on()):', '    if NODE_NET == "bridge":'),
    "bridge-opens":  ('    if NODE_NET == "bridge" or not (fwd or _portfwd_on()):', '    if not (fwd or _portfwd_on()):'),
    "no-rule":       ("        _portfwd_rule(True, res)\n", ""),
    "sig-only":      ('        if have.returncode == 0 and "jump old" in', '        if True or "jump old" in'),
    "no-sig":        ("    if cur == sig:\n        have = run([\"nft\", \"-t\", \"list\", \"table\", \"ip\", PORTFWD_TABLE])", "    if False:\n        have = run([\"nft\", \"-t\", \"list\", \"table\", \"ip\", PORTFWD_TABLE])"),
    "taken-opens":   ("            if by is None:\n                keep.append(r)\n", "            keep.append(r)\n"),
    "udp-atonce":    ('and (k[0] == "tcp" or k not in _PORTFWD["open"] or k in _PORTFWD["udp"])), None)', '), None)'),
    "last-deletes":  ('        if not rows and run(["nft", "list", "table", "ip", PORTFWD_TABLE]).returncode != 0 and not fwd:', '        if not rows and not fwd:'),
    "fail-open":     ("            _portfwd_load(_portfwd_nft([], wan, 536), 0)\n", ""),
    "fail-says-open": ('                x["st"] = "failed" if x["st"] == "open" else x["st"]\n', '                pass\n'),
    "caps-bridge":   ('**({} if NODE_NET == "bridge" else {"fwd": 1})', '"fwd": 1'),
    "sig-unread":    ('sorted(_NET["refused"]), reply.get("fwd"),', 'sorted(_NET["refused"]),'),
    "snap-unsent":   ('        snap["fwd"] = _PORTFWD["report"]', '        pass'),
    "probe-any":     ('if (peer and not prefix and str(peer.get("allowed_ips") or "").split(",")[0].strip() == "%s/32" % addr', 'if (peer and not prefix'),
    "probe-norow":   ('and any(isinstance(e, dict) and e.get("ip") == str(addr) for e in (fwd if isinstance(fwd, list) else []))):', 'and True):'),
    "smart-unspared": ('        if spare_fwd:                                          # a reply', '        if False:                                          # a reply'),
    "smart-always":  ('        if spare_fwd:                                          # a reply', '        if True:                                          # a reply'),
}

ADDR = "2: eth0    inet 169.254.7.7/16 scope link eth0\n2: eth0    inet 192.0.2.1/24 scope global eth0\n3: eth1    inet 203.0.113.5/24 scope global eth1\n"
CONF = "[Interface]\nPrivateKey = x\nAddress = %s\n"


class Box:
    """The reads reconcile_portfwd makes, and what it ran."""
    def __init__(self):
        self.cmds, self.table, self.rules, self.refuse, self.ss, self.nat = [], None, [], False, "", ""

    def run(self, args, input_text=None, timeout=20):
        a = list(args); self.cmds.append((a, input_text)); out, rc = "", 0
        if a == ["nft", "-f", "-"]:
            if self.refuse and "dnat to" in input_text:
                rc = 1
            else:
                self.table = input_text
        elif a[0] == "nft" and "list" in a:
            out, rc = (self.table, 0) if self.table else ("", 1)
        elif a[:3] == ["ip", "rule", "show"]:
            out = "0:\tfrom all lookup local\n" + "".join(r + "\n" for r in self.rules)
        elif a[:3] == ["ip", "rule", "add"]:
            self.rules.append("%s:\tfrom all fwmark %s lookup %s" % (a[-1], a[4], a[6]))
        elif a[:3] == ["ip", "rule", "del"]:
            self.rules = [r for r in self.rules if not r.startswith(a[-1] + ":")]
        elif a[:4] == ["ip", "route", "show", "default"]:
            out = "default via 192.0.2.254 dev eth0 proto static\n"
        elif a[:4] == ["ip", "-4", "-o", "addr"]:
            out = ADDR
        elif a[0] == "ss":
            out = self.ss
        elif a[0] == "iptables-save":
            out = self.nat
        return types.SimpleNamespace(returncode=rc, stdout=out, stderr="Error: refused" if rc else "")


def node(src):
    """A node with a client interface wg0, a mesh link wg9 and a network behind 10.9.0.2 — (module, its box, node_cfg)."""
    m = base.load(src); b = Box(); d = tempfile.mkdtemp()
    m.run, m.GEO_DIR, m.NODE_NET = b.run, d + "/geo", "host"
    cfg = {"interfaces": {}}
    for ifn, a in (("wg0", "10.9.0.1/24"), ("wg9", "10.254.0.0/31")):
        with open("%s/%s.conf" % (d, ifn), "w") as f:
            f.write(CONF % a)
        cfg["interfaces"][ifn] = {"conf": "%s/%s.conf" % (d, ifn)}
    m._NET.update(kept=[("192.168.10.0/24", "wg0")], refused={})
    return m, b, cfg


DESIRED = {"wg0": [{"public_key": "K2", "allowed_ips": "10.9.0.2/32, 192.168.10.0/24, 192.168.77.0/24"}, {"public_key": "K3", "allowed_ips": "10.9.0.3/32"}],
           "wg9": [{"public_key": "M", "allowed_ips": "10.254.0.1/32"}]}
row = lambda port=8081, proto="tcp", ip="10.9.0.2", to=80, src=("192.0.2.9",): {"port": port, "proto": proto, "ip": ip, "to_port": to,
                                                                             "src": src if isinstance(src, str) else list(src)}
GOLD = """table ip swg_portfwd {}
delete table ip swg_portfwd
table ip swg_portfwd {
  set back { type ipv4_addr . inet_proto . inet_service; elements = { 10.9.0.2 . tcp . 80 } }
  set s0 { typeof ip saddr; flags interval; elements = { 192.0.2.9/32 } }
  chain n0 {
    tcp flags syn tcp option maxseg size set 1240
    ip saddr @s0 ct mark set ct mark or 0x20000000
    ip saddr @s0 ip protocol tcp dnat to 10.9.0.2:80
  }
  chain e0 {
    ip saddr @s0 accept
  }
  chain old {
    tcp flags syn tcp option maxseg size set 1240
    ip protocol icmp meta mark set 0x20000000 accept
    ct direction reply ip saddr . ip protocol . th sport @back meta mark set 0x20000000 accept
    ct direction original ip protocol . th dport vmap { tcp . 8081 : jump e0 }
    counter drop
  }
  chain pre {
    type filter hook prerouting priority mangle + 8; policy accept;
    ct mark and 0x20000000 != 0x0 jump old
  }
  chain nat {
    type nat hook prerouting priority dstnat + 5; policy accept;
    iifname "eth0" fib daddr type local ip protocol . th dport vmap { tcp . 8081 : jump n0 }
  }
  chain post {
    type nat hook postrouting priority srcnat - 5; policy accept;
    ct mark and 0x20000000 != 0x0 ct status dnat masquerade
  }
}
"""

WIRE = r'''
set -u
unshare -n sleep 60 & C=$!
unshare -n sleep 60 & X=$!
sleep 0.3
V=$(mktemp)       # root's own: it may not write into a file of ours in /tmp
trap 'rm -f "$V"; kill $C $X 2>/dev/null; kill $(jobs -p) 2>/dev/null' EXIT
in_(){ local p=$1; shift; nsenter -t $p -n "$@"; }
for p in $$ $C $X; do in_ $p ip link set lo up; for k in all default; do in_ $p sysctl -qw net.ipv4.conf.$k.rp_filter=0 net.ipv4.conf.$k.src_valid_mark=0; done; done
ip link add wg0 type veth peer name vc && ip link set vc netns $C && ip addr add 10.9.0.1/24 dev wg0 && ip link set wg0 up \
 && ip link add eth0 type veth peer name vx && ip link set vx netns $X && ip addr add 192.0.2.1/24 dev eth0 && ip link set eth0 up \
 && ip link add leg type dummy && ip link set leg up && ip route add default dev leg table 7001 && ip rule add from 10.9.0.0/24 lookup 7001 pref 7001 \
 && ip route add 192.168.10.0/24 via 10.9.0.2 && sysctl -qw net.ipv4.ip_forward=1 \
 && in_ $C ip addr add 10.9.0.2/24 dev vc && in_ $C ip link set vc up && in_ $C ip addr add 192.168.10.12/32 dev lo && in_ $C ip route add default via 10.9.0.1 \
 && in_ $X ip addr add 192.0.2.9/24 dev vx && in_ $X ip addr add 192.0.2.10/24 dev vx && in_ $X ip link set vx up || { echo SETUP failed; exit 0; }
nft -f "$1" || { echo SETUP nft; exit 0; }
nsenter -t $C -n python3 -c '
import socket, threading
def tcp(ip, port):
    s = socket.create_server((ip, port))
    while True:
        c, a = s.accept(); threading.Thread(target=talk, args=(c, a), daemon=True).start()
def talk(c, a):
    while c.recv(100): c.sendall(a[0].encode())
def udp():
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind(("10.9.0.2", 9000))
    while True:
        d, a = u.recvfrom(100); u.sendto(a[0].encode(), a)
threading.Thread(target=tcp, args=("10.9.0.2", 80), daemon=True).start()
threading.Thread(target=tcp, args=("192.168.10.12", 80), daemon=True).start()
udp()
' > /dev/null 2>&1 &       # not through in_: the trap would end the subshell only, and the server would hold our output open
sleep 0.6
cat > "$V" <<'PY'
import socket, sys
def ask(src, port, udp=False):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM if udp else socket.SOCK_STREAM); s.settimeout(1.5)
    try:
        s.bind((src, 0)); s.connect(("192.0.2.1", port)); s.sendall(b"x"); return s, s.recv(100).decode()
    except OSError:
        return s, "none"
if sys.argv[1] == "norule":
    print("NORULE", ask("192.0.2.9", 8081)[1]); sys.exit()
print("DEV", ask("192.0.2.9", 8081)[1]); print("LAN", ask("192.0.2.9", 8082)[1]); print("UDP", ask("192.0.2.9", 9000, True)[1])
print("OTHER", ask("192.0.2.10", 8081)[1]); print("ANY", ask("192.0.2.10", 8082)[1])
s, _ = ask("192.0.2.9", 8081)
print("READY", flush=True); sys.stdin.readline()
try:
    s.sendall(b"x"); print("AFTER", s.recv(100).decode())
except OSError:
    print("AFTER none")
PY
in_ $X python3 "$V" norule
ip rule add fwmark 0x20000000/0x20000000 lookup main priority 6879
coproc P { in_ $X python3 "$V" run; }
while read -r l <&"\${P[0]}"; do echo "$l"; case "$l" in READY) nft -f "$2" || echo SETUP swap; echo >&"\${P[1]}";; AFTER*) break;; esac; done
'''.replace("\\$", "$")


def wire(m, full, closed):
    fs = []
    for t in (full, closed):
        with tempfile.NamedTemporaryFile("w", suffix=".nft", delete=False) as f:
            f.write(t)
        fs.append(f.name)
    try:
        r = subprocess.run(["sudo", "-n", "unshare", "-n", "bash", "-s"] + fs, input=WIRE, capture_output=True, text=True, timeout=60)
    finally:
        for f in fs:
            os.unlink(f)
    return dict(ln.split(" ", 1) for ln in r.stdout.splitlines() if " " in ln), (r.stderr or "")[-300:]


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
    for r, what in ((row(ip="10.254.0.1"), "a mesh link's peer"), (row(ip="192.168.77.5"), "a network not carried here"),
                    (row(ip="10.9.0.9"), "nobody's address"), (row(src=()), "nobody allowed"), (row(ip="fd00::1"), "an IPv6 address")):
        ok(take([r]) == ([], [(8081, "tcp")]), "[1] %s: not loaded, reported (%s)" % (what, take([r])))
    ok(take([row(ip="192.168.10.12")], {"192.168.10.0/24": {}})[0] == [], "[1] a network this node refused: not loaded")
    got, bad = take([row(), row(proto="both", ip="10.9.0.3"), row(proto="udp", ip="10.9.0.3")])
    ok([(r["ip"], r["proto"]) for r in got] == [("10.9.0.2", "tcp"), ("10.9.0.3", "udp")] and bad == [(8081, "both")],
       "[1] a port named twice keeps its first row; the same number on the other protocol is its own (%s | %s)" % (got, bad))
    # [2]
    one = m._portfwd_nft(take([row()])[0], "eth0", 1240)
    squash = lambda t: re.sub(r"\s+", " ", t).strip()
    ok(squash(one) == squash(GOLD), "[2] one row: the table exactly\n%s" % ("" if squash(one) == squash(GOLD) else one))
    two = m._portfwd_nft(take([row(proto="both", src="any"), row(8082, ip="192.168.10.12", src=("192.0.2.0/25", "192.0.2.128/25"))])[0], "eth0", 1240)
    ok("set s0" not in two and "tcp . 8081 : jump n0, udp . 8081 : jump n0, tcp . 8082 : jump n1" in two
       and "elements = { 192.0.2.0/24 }" in two and "10.9.0.2 . udp . 80" in two,
       "[2] anyone: no source set; both protocols on one row; sources merged")
    none = m._portfwd_nft([], "eth0", 536)
    ok("dnat" not in none and "masquerade" not in none and "jump old" in none and "counter drop" in none, "[2] no rows: only the drop of what is still open")
    # [3]
    b.ss = ('tcp LISTEN 0 511 0.0.0.0:80 0.0.0.0:* users:(("nginx",pid=1,fd=6))\nudp UNCONN 0 0 0.0.0.0:51820 0.0.0.0:*\n'
            'tcp LISTEN 0 5 127.0.0.1:8090 0.0.0.0:* users:(("app",pid=2,fd=3))\nudp UNCONN 0 0 127.0.0.53%lo:53 0.0.0.0:*\ntcp LISTEN 0 5 [::1]:8091 [::]:*\ntcp LISTEN 0 5 *:8443 *:*\n')
    b.nat = ("-A DOCKER ! -i br-1 -p tcp -m tcp --dport 8080 -j DNAT --to-destination 172.18.0.2:80\n"
             "-A PREROUTING -i eth0 -p udp -m udp --dport 7000:7002 -j REDIRECT --to-ports 7443\n"
             "-A PREROUTING -i eth1 -p tcp -m tcp --dport 7100 -j REDIRECT --to-ports 1\n"
             "-A PREROUTING -d 203.0.113.5/32 -p tcp -m tcp --dport 7200 -j DNAT --to-destination 10.0.0.1\n"
             "-A DOCKER -d 127.0.0.1/32 ! -i br-1 -p tcp -m tcp --dport 7300 -j DNAT --to-destination 172.18.0.3:80\n"
             "-A PREROUTING -d 192.0.2.1/32 -p tcp -m multiport --dports 7400,7401 -j DNAT --to-destination 10.0.0.1\n")
    m._LOOP["n"] += 1
    h = m._portfwd_holders("eth0")
    want = {("tcp", 80): "nginx", ("udp", 51820): "", ("tcp", 8443): "", ("tcp", 8080): "Docker", ("udp", 7000): "iptables", ("udp", 7001): "iptables",
            ("udp", 7002): "iptables", ("tcp", 7400): "iptables", ("tcp", 7401): "iptables"}
    prog = lambda *a: subprocess.Popen([sys.executable, "-c", "import sys, time; print(1, flush=True); time.sleep(60)", *a], stdout=subprocess.PIPE)
    ps_ = [prog("/opt/swg-sub/swg-sub"), prog("/srv/shop.py")]
    try:
        for p_ in ps_:
            p_.stdout.readline()
        names = [m._portfwd_name("python3", str(p_.pid)) for p_ in ps_] + [m._portfwd_name("nginx", "1"), m._portfwd_name("python3", None)]
        b.ss += 'tcp LISTEN 0 5 0.0.0.0:8444 0.0.0.0:* users:(("python3",pid=%d,fd=3))\n' % ps_[0].pid
        m._LOOP["n"] += 1
        ok(names == ["swg-sub", "python3", "nginx", "python3"] and m._portfwd_holders("eth0").get(("tcp", 8444)) == "swg-sub",
           "[3] a program of ours is named by its file, not «python3» (%s)" % names)
    finally:
        for p_ in ps_:
            p_.kill(); p_.wait()
    ok(h == want, "[3] who holds which port (%s)" % {k: (h.get(k), want.get(k)) for k in set(h) | set(want) if h.get(k) != want.get(k)})
    # [4]
    def go(rows, desired=DESIRED):
        m._LOOP["n"] += 1; b.cmds.clear(); res = {"changed": 0, "errors": []}
        m.reconcile_portfwd(cfg, rows, desired, res)
        return res, [i for a, i in b.cmds if a == ["nft", "-f", "-"]]
    b.ss = b.nat = ""
    res, loads = go(None)
    ok(not b.cmds and res["changed"] == 0, "[4] never a row: not one command")
    res, loads = go([row()])
    ok(len(loads) == 1 and squash(loads[0]) == squash(GOLD) and b.rules == ["6879:\tfrom all fwmark 0x20000000/0x20000000 lookup main"] and not res["errors"],
       "[4] a row: the table and the rule (%s %s)" % (b.rules, res))
    ok(m._PORTFWD["report"] == {"at": "192.0.2.1", "rows": [{"port": 8081, "proto": "tcp", "st": "open"}]}, "[4] …and the report (%s)" % m._PORTFWD["report"])
    res, loads = go([row()])
    ok(not loads and res["changed"] == 0, "[4] the same again: nothing loaded")
    b.table = "table ip swg_portfwd {\n}\n"
    ok(len(go([row()])[1]) == 1, "[4] a table flushed in place is loaded again")
    b.ss = 'tcp LISTEN 0 511 0.0.0.0:8081 0.0.0.0:* users:(("nginx",pid=1,fd=6))\n'
    res, loads = go([row(), row(8082, src="any")])
    ok("8081" not in b.table and "tcp . 8082" in b.table and {"port": 8081, "proto": "tcp", "st": "taken", "by": "nginx"} in m._PORTFWD["report"]["rows"],
       "[4] a taken port is left out and names its holder (%s)" % m._PORTFWD["report"])
    b.ss = ""; go([row(9000, "udp")])
    b.ss = "udp UNCONN 0 0 0.0.0.0:9000 0.0.0.0:*\n"
    a1 = go([row(9000, "udp")]) and m._PORTFWD["report"]["rows"][0]["st"]; a2 = go([row(9000, "udp")]) and m._PORTFWD["report"]["rows"][0]["st"]
    ok((a1, a2) == ("open", "taken"), "[4] a UDP socket on an open port counts from the second pass (%s, %s)" % (a1, a2))
    b.ss = ""; go([row()]); res, loads = go(None)
    ok(len(loads) == 1 and "counter drop" in loads[0] and "dnat" not in loads[0] and m._PORTFWD["report"] is None and b.rules,
       "[4] the last row gone: the empty table stays to cut what is open, nothing is reported")
    ok(not go(None)[1], "[4] …and is not loaded again")
    b.table = None; go(None); left = list(b.rules); go(None)
    ok(not left and not b.cmds and not os.path.exists(m.GEO_DIR + "/.portfwd.sig"), "[4] after a restart nothing is left, and nothing is asked (%s)" % b.cmds)
    go([row()]); b.refuse = True
    res, loads = go([row(), row(8082)])
    ok("dnat" not in b.table and {r["st"] for r in m._PORTFWD["report"]["rows"]} == {"failed"} and res["errors"], "[4] a refused load closes every port and says so (%s)" % res)
    m2, b2, cfg2 = node(src); m2.NODE_NET = "bridge"
    m2.reconcile_portfwd(cfg2, [row()], DESIRED, {"changed": 0, "errors": []})
    ok(not b2.cmds and m2._PORTFWD["report"] is None, "[4] bridge-mode Docker: nothing")
    # [5]
    m._resolvers = m2._resolvers = lambda: ([], True)
    ok(m.net_deps().get("fwd") == 1 and "fwd" not in m2.net_deps(), "[5] the capability, except in bridge mode")
    ok(re.search(r'    if _PORTFWD\["report"\]:[^\n]*\n        snap\["fwd"\] = _PORTFWD\["report"\]\n', src) is not None, "[5] the snapshot carries the report only while there is one")
    sig = src[src.find("_route_sig = "):]
    ok('reply.get("fwd")' in sig[:sig.find("reconcile_portfwd(")], "[5] the reply's rows are in the route signature, before the pass that reads them")
    ok(0 < src.find("reconcile_portfwd(node_cfg, reply") < src.find("reconcile_cascade(node_cfg, reply"), "[5] …which runs before the cascade")
    # [6]
    m3, b3, cfg3 = node(src)
    v = lambda a, *to: m3.net_probe_check(cfg3, {"id": "t", "iface": "wg0", "pubkey": "K2", "addr": a, "port": 80}, DESIRED, [{"ip": x} for x in to])
    own, bare, other = v("10.9.0.2", "10.9.0.2"), v("10.9.0.2", "192.168.10.12"), v("10.9.0.3", "10.9.0.3")
    ok(own[0] is None and own[1]["prefix"] == "10.9.0.2/32", "[6] the device's own address, where a port leads to it (%s)" % (own,))
    ok((bare[0] or {}).get("verdict") == "not_carried", "[6] …and not where none does (%s)" % (bare,))
    ok((other[0] or {}).get("verdict") == "not_carried", "[6] …nor a neighbour's (%s)" % (other,))
    ok('reply["desired"], online_max, reply.get("fwd"))' in src and "net_probe_check(node_cfg, req, desired, fwd)" in src, "[6] the sync loop hands it the reply's ports")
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
    # [8]
    if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode != 0:
        print("  SKIPPED [8] the real kernel — no `sudo -n` here")
        return
    full = m._portfwd_nft(take([row(), row(8082, ip="192.168.10.12", src="any"), row(9000, "udp", to=9000)])[0], "eth0", 1240)
    w, err = wire(m, full, m._portfwd_nft([], "eth0", 536))
    if "SETUP" in w or "DEV" not in w:
        ok(False, "[8] the rig did not come up (%s %s)" % (w, err)); return
    ok(w["NORULE"] == "none", "[8] control: without the ip rule nothing answers (%s)" % w["NORULE"])
    ok((w["DEV"], w["LAN"], w["UDP"]) == ("10.9.0.1",) * 3, "[8] the device, a computer behind it and UDP answer, and see the node's address (%s)" % w)
    ok(w["OTHER"] == "none" and w["ANY"] == "10.9.0.1", "[8] an address not allowed gets nothing; a port open to anyone answers it")
    ok(w["AFTER"] == "none", "[8] the row closed ends the connection already open (%s)" % w["AFTER"])


def main():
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
