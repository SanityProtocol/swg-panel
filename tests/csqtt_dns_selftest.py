#!/usr/bin/env python3
"""Self-test — a csqtt server's calls through DNS (1.8.14): the switch in the panel, the way on the node.

A phone whose network lets only DNS through asks a csqtt server for its call by a name of the server's own zone. The node knows such
a name by its form and leads it to an inner port, where the server listens; port 53 stays whose it is.

  [1] ways      whose questions go where: the dialled address, the tunnel's own, the ones the panel knows; only public ones a phone
                would ask for; nothing without the panel's word, on another line, or on a wrong type; servers that share a place
                carry each other's zones; a name not looked up yet keeps what was
  [2] table     every form resolvers ask a name in, letters in any case; loaded once; loaded again when it was flushed or changed;
                refused = said, tried again; the last server gone = the table and the rule are taken away, once
  [3] check     arrives / does not / sslip.io down / no DNS at all / another csqtt server on 53 / ours does not answer; asked when the
                way opens and when the panel asks, never by the clock
  [4] desired   desired.json says where only on line 2.5, only the node's own word; a taken-over store that is off says so
  [5] panel     sent only to a node and a build that can, never the record's own mark; asked until the node answered; the view's
                words; on is stored as nothing; a wrong type refused; the failover copy follows, take-over keeps it off; the port is kept
  [6] the real kernel (a throwaway namespace, sudo -n; SKIPPED without): from another machine every form reaches the csqtt server
      through a firewall that is shut, any other question goes to the program on port 53, and the inner port itself stays shut;
      switched off, all of them go to that program and nothing of ours is left

Run: python3 tests/csqtt_dns_selftest.py     (0 = pass)
     --perturb [--only=NAME]   plant each defect in turn → every one must go RED (exit 0 when all are caught)
"""
import contextlib, json, os, re, subprocess, sys, tempfile, time, types

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
os.environ["SWG_NO_REEXEC"] = os.environ["SWG_NFT_CLI_ONLY"] = "1"
SRC = {"noded": open(os.path.join(ROOT, "swg-noded"), encoding="utf-8").read(), "panel": open(os.path.join(ROOT, "swg-panel-server"), encoding="utf-8").read()}
PLANTS = {   # name: (file, old text, planted text)
    "way-noword":   ("noded", '    if not isinstance(ips, list) or _csqtt_line_of(inst) != CSQTT_GUARD_LINE:\n        return None\n', '    ips = ips if isinstance(ips, list) else []\n'),
    "way-line":     ("noded", ' or _csqtt_line_of(inst) != CSQTT_GUARD_LINE:\n        return None\n    host, _p', ':\n        return None\n    host, _p'),
    "way-private":  ("noded", 'and ipaddress.IPv4Address(a).is_global:', 'and ipaddress.IPv4Address(a):'),
    "way-union":    ("noded", 'for x in (w, *out.values()) if x["at"] == w["at"] for z', 'for x in (w,) if x["at"] == w["at"] for z'),
    "way-unlooked": ("noded", '            return prev["net_dns_at"]\n', '            pass\n'),
    "tab-case":     ("noded", 'bytes(0xdf if 97 <= c <= 122 else 0xff for c in raw)', 'bytes(0xff for c in raw)'),
    "tab-bare":     ("noded", '[(12, None)] + [(13 + n, n)', '[] + [(13 + n, n)'),
    "tab-second":   ("noded", ' + [(114, None)]:', ':'),
    "tab-cut":      ("noded", '(1, *range(37, 64))', '(1, *range(37, 63))'),
    "tab-again":    ("noded", 'if have is None or have.returncode != 0 or (', 'if True or ('),
    "tab-flushed":  ("noded", ' or (have.stdout or "").count("dnat to ") != text.count("dnat to "):', ':'),
    "tab-stays":    ("noded", '                r = run(["nft", "delete", "table", "ip", NETDNS_TABLE])', '                r = run(["true"])'),
    "rule-stays":   ("noded", '                    _netdns_rule(False, res)\n', ''),
    "rule-open":    ("noded", '"-m", "conntrack", "--ctstate", "DNAT",\n             "-m", "comment", "--comment", NETDNS_TAG', '"-m", "comment", "--comment", NETDNS_TAG'),
    "off-calls":    ("noded", ' or inst.get("vk_calls") != "server":\n                continue\n            w =', ':\n                continue\n            w ='),
    "off-stopped":  ("noded", ' or inst.get("stopped") or inst.get("vk_calls") != "server":\n                continue\n            w', ' or inst.get("vk_calls") != "server":\n                continue\n            w'),
    "other-taken":  ("noded", '            if not _netdns_other(w["at"].rsplit(":", 1)[0]):\n', '            if True:\n'),
    "tab-own":      ("noded", '        for n in (1, NETDNS_ZONES): ', '        for n in (NETDNS_ZONES,): '),
    "chk-other":    ("noded", '        return {"s": "bad", "k": "other"}', '        pass'),
    "chk-any":      ("noded", 'if any(t == 16 and v == "-" for', 'if any(t == 16 for'),
    "chk-clock":    ("noded", 'for i in ways if i not in _NETDNS["found"] or _NETDNS["asked"]', 'for i in ways if True or _NETDNS["asked"]'),
    "chk-unasked":  ("noded", ' or _NETDNS["asked"].get(i, "") != _NETDNS["done"].get(i, "")}', '}'),
    "chk-noaddr":   ("noded", '                    none[iface] = _NETDNS["asked"].get(iface, "")\n', '                    pass\n'),
    "des-line":     ("noded", '        if isinstance(inst.get("net_dns_at"), dict):  #', '        if False:  #'),
    "des-panel":    ("noded", '            inst.pop("net_dns_at", None)                   #', '            pass                   #'),
    "meta-off":     ("noded", '        out["net_dns"] = False\n', '        pass\n'),
    "meta-kept":    ("noded", '"client_set", "net_dns", "devices") if k in meta', '"client_set", "devices") if k in meta'),
    "way-wild":     ("noded", '        host = next((x for x in ips if isinstance(x, str)), "")', '        pass'),
    "way-wait":     ("noded", '            _NETDNS["wait"].add(inst["iface"])\n        dialled = []\n', '            _NETDNS["wait"].add(inst["iface"])\n        return None\n'),
    "chk-wait":     ("noded", '                if iface not in _NETDNS["wait"]:\n', '                if True:\n'),
    "chk-failed":   ("noded", '        if (_NETDNS["names"].get(host) or (0, True))[1]: ', '        if True: '),
    "chk-near":     ("noded", '                look = next((z for z in w["zones"] if z in near), look)', '                pass'),
    "chk-far":      ("noded", '            if inst.get("net_dns_own"): ', '            if True: '),
    "p-own":        ("panel", '{"net_dns_own": True} if (node or {}).get("failover_of") else {}', '{}'),
    "p-name":       ("panel", '("" if ":" in host else host, node_public_ip(snap))', '(host if _ip_literal(host) else "", node_public_ip(snap))'),
    "p-word":       ("panel", 'if st.get("s") == "bad" and isinstance(st.get("k"), str) else None', 'if st.get("s") == "bad" else None'),
    "p-node":       ("panel", '    if not isinstance((snap or {}).get("csqtt_dns"), dict):\n        return perr(', '    if False:\n        return perr('),
    "p-build":      ("panel", ' or not _csqtt_owner_build(row.get("version"))):\n        return perr("This server takes', '):\n        return perr("This server takes'),
    "p-off":        ("panel", '    if inst.get("net_dns_off") or not _csqtt_row(', '    if not _csqtt_row('),
    "p-raw":        ("panel", '        merged.pop("net_dns_off", None) ', '        pass '),
    "p-forever":    ("panel", '        _CSQTT_DNS_CHECK.pop((node_id, iface), None); ask = None', '        pass'),
    "p-type":       ("panel", '            if type(body["net_dns"]) is not bool:', '            if False:'),
    "p-stored":     ("panel", '                inst["net_dns_off"] = True\n        if "client_set"', '                pass\n        if "client_set"'),
    "p-keep":       ("panel", '        inst["net_dns_off"] = True\n    _cs =', '        pass\n    _cs ='),
    "p-follow":     ("panel", '"client_set", "net_dns_off",   # 2.6.1', '"client_set",   # 2.6.1'),
    "p-port":       ("panel", '        add(CSQTT_DNS_PORT, ', '        (lambda *a: None)(CSQTT_DNS_PORT, '),
    "p-still":      ("panel", '        if not why and (inst.get("stopped") or not _csqtt_row(snap, iface)):', '        if False:'),
    "p-view":       ("panel", 'inst.get("vk_calls") != "server" or inst.get("net_dns_off") or str(', 'inst.get("vk_calls") != "server" or str('),
}

IP = "1.2.3.4"            # public by its form, and only ever a dummy interface's here
WORD = b"csqtt here"


def load(kind, src):
    m = types.ModuleType("swg_" + kind); m.__file__ = os.path.join(ROOT, "swg-noded" if kind == "noded" else "swg-panel-server")
    with contextlib.suppress(SystemExit):
        exec(compile(src, m.__file__, "exec"), m.__dict__)
    return m


class Box:
    """nft and iptables as the node's pass uses them, and what it ran."""
    def __init__(self):
        self.cmds, self.table, self.rules, self.refuse = [], None, [], False

    def run(self, args, input_text=None, timeout=20, **_k):
        a = list(args); self.cmds.append(a); out, rc, err = "", 0, ""
        if a[:2] == ["nft", "-f"]:
            if self.refuse:
                rc, err = 1, "Error: refused"
            else:
                self.table = input_text
        elif a[0] == "nft":
            out, rc, err = (self.table, 0, "") if self.table else ("", 1, "Error: No such file or directory")
            if a[1] == "delete":
                self.table = None
        elif a[:2] == ["iptables", "-S"]:
            out = self.rules[int(a[3]) - 1] + "\n" if len(a) > 3 else "-P INPUT ACCEPT\n" + "".join(r + "\n" for r in self.rules)
        elif "-I" in a:
            self.rules.insert(0, " ".join(["-A", "INPUT"] + a[a.index("INPUT") + 1:]))
        elif "-D" in a:
            self.rules.pop(int(a[-1]) - 1)
        return types.SimpleNamespace(returncode=rc, stdout=out, stderr=err)


def question(name):
    return b"\x12\x34\x01\x00\0\1\0\0\0\0\0\0" + b"".join(bytes([len(x)]) + x.encode() for x in name.split(".")) + b"\0\0\x10\0\x01"


ZONE = "_acme-challenge.%s.sslip.io" % IP.replace(".", "-")
FORMS = {"bare": ZONE, "star": "_." + ZONE, "cut37": "a" * 37 + "." + ZONE, "cut63": "b" * 63 + "." + ZONE, "whole": "a" * 37 + "." + "b" * 63 + "." + ZONE,
         "whole2": "a" * 50 + "." + "b" * 50 + "." + ZONE, "case": ("a" * 50 + "." + "b" * 50 + "." + ZONE).swapcase()}
OTHERS = {"plain": "example.com", "zone": "%s.sslip.io" % IP.replace(".", "-"), "else": "_acme-challenge.1-2-3-5.sslip.io", "longer": "_acme-challenge.1-2-3-45.sslip.io"}

WIRE = r'''
set -u
mount -t sysfs sysfs /sys
unshare -n sleep 60 & X=$!
sleep 0.3
trap 'kill $X 2>/dev/null' EXIT
ip link set lo up; nsenter -t $X -n ip link set lo up
ip link add eth0 type veth peer name vx && ip link set vx netns $X && ip addr add 1.2.3.4/24 dev eth0 && ip link set eth0 up \
 && nsenter -t $X -n ip addr add 1.2.3.9/24 dev vx && nsenter -t $X -n ip link set vx up \
 && iptables -P INPUT DROP && iptables -A INPUT -m conntrack --ctstate ESTABLISHED -j ACCEPT && iptables -A INPUT -p udp --dport 53 -j ACCEPT || { echo "@SETUP failed"; exit 0; }
"$1" -B "$2" --wire "$3" $X
'''
VISITOR = r'''
import socket, sys
for ln in sys.stdin:
    port, hx = ln.split()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(0.5)
    try: s.sendto(bytes.fromhex(hx), ("1.2.3.4", int(port))); r = s.recv(99).decode()
    except OSError: r = "none"
    print(r, flush=True)
'''


def wire_main(srcf, x):
    import socket, threading
    m = load("noded", open(srcf, encoding="utf-8").read()); m._netdns_look = lambda *_a: None
    def serve(who, ip, port):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind((ip, port))
        while True:
            d, a = s.recvfrom(999)
            if who == "other" and d.startswith(WORD):
                continue
            s.sendto(WORD if d.startswith(WORD) else who.encode(), a)
    for a in (("ours", IP, 5453), ("other", "0.0.0.0", 53)):
        threading.Thread(target=serve, args=a, daemon=True).start()
    time.sleep(0.3)
    vis = subprocess.Popen(["nsenter", "-t", x, "-n", sys.executable, "-c", VISITOR], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    def ask(port, name):
        vis.stdin.write("%d %s\n" % (port, question(name).hex())); vis.stdin.flush()
        return vis.stdout.readline().strip()
    inst = {"c1": {"iface": "c1", "line": "2.5", "vk_calls": "server", "net_dns": [IP], "net_dns_at": {"at": IP + ":5453", "zones": [IP]}}}
    res = {"changed": 0, "errors": []}
    m._netdns_apply(inst, res)
    out = {"ON": {k: ask(53, v) for k, v in {**FORMS, **OTHERS}.items()}, "DIRECT": ask(5453, ZONE), "ERR": res["errors"]}
    res2 = {"changed": 0, "errors": []}; m._netdns_apply(inst, res2); out["AGAIN"] = res2["changed"]
    m._netdns_apply({}, res)
    out["OFF"] = {k: ask(53, v) for k, v in FORMS.items()}
    sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
    out["LEFT"] = sh("nft list tables | grep -c swg_dns; iptables -S INPUT | grep -c swg-dns").split()
    vis.kill()
    print("@" + json.dumps(out), flush=True)


def wire(src):
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(src)
    try:
        r = subprocess.run(["sudo", "-n", "unshare", "-n", "-m", "bash", "-s", sys.executable, os.path.abspath(__file__), f.name], input=WIRE, capture_output=True, text=True, timeout=120)
    finally:
        os.unlink(f.name)
    got = [ln[1:] for ln in r.stdout.splitlines() if ln.startswith("@")]
    return (json.loads(got[-1]) if got and got[-1].startswith("{") else {}), (r.stdout + r.stderr)[-400:]


class Stop(Exception):
    pass


def run_checks(src, stop=False, only=None):
    fails = []
    def ok(cond, name):
        if not stop:
            print(("PASS " if cond else "FAIL ") + name, flush=True)
        if not cond:
            fails.append(name)
            if stop:
                raise Stop()
    try:
        if only != "panel":
            node_checks(src["noded"], ok)
        if only != "noded":
            panel_checks(src["panel"], ok)
    except Stop:
        pass
    except Exception as e:
        fails.append("raised: %r" % e)
        if not stop:
            raise
    return fails


def node_checks(src, ok):
    m = load("noded", src); d = tempfile.mkdtemp(); b = Box(); m.run = b.run
    m.CSQTT_ROOT, m.CSQTT_RECORD = d + "/csqtt", d + "/csqtt.json"
    m._local_v4 = lambda: {IP, "10.0.0.5"}
    m.NODE_KIND = "docker"
    base = {"line": "2.5", "vk_calls": "server", "listen": IP + ":56000", "net_dns": []}
    W = lambda have=None, **k: m._netdns_ways({i: dict(base, **v) for i, v in k.items()}, have or {})

    ok(W(a={}) == {"a": {"at": IP + ":5453", "zones": [IP]}}, "[1] the address its clients dial, on this box (%s)" % W(a={}))
    ok(W(a={"net_dns": None}) == {} == W(a={"net_dns": "x"}) and W(a={"line": "mrtt"}) == {}, "[1] without the panel's word, or on another line: none")
    got = W(a={"listen": "8.8.4.4:56000", "bind_ip": "10.0.0.5", "net_dns": ["9.9.9.9", 7, "10.0.0.5", "junk"]})
    ok(got == {"a": {"at": "10.0.0.5:5453", "zones": ["8.8.4.4", "9.9.9.9"]}}, "[1] behind NAT: asked by the public ones, led to the tunnel's own (%s)" % got)
    got = W(a={}, b={"net_dns": ["9.9.9.9"]})
    ok(got["a"]["at"] == got["b"]["at"] and set(got["a"]["zones"]) == set(got["b"]["zones"]) == {IP, "9.9.9.9"}, "[1] two servers in one place carry each other's zones (%s)" % got)
    ok(W(a={"listen": "10.0.0.5:56000"}) == {}, "[1] no public address: none")
    class Out:                                     # the address this box dials out from: the network a gate runs in may have no way out
        __init__ = connect = lambda self, *a: None
        __enter__ = lambda self: self
        __exit__ = lambda self, *a: False
        getsockname = lambda self: ("10.0.0.5", 0)
    real = m.socket; m.socket = types.SimpleNamespace(**dict(vars(real), socket=Out))
    m._netdns_names = lambda h: None
    was = {"at": IP + ":5453", "zones": [IP]}
    ok(W(have={"a": {"net_dns_at": was}}, a={"listen": "x.example:56000", "net_dns": ["9.9.9.9"]}) == {"a": was}, "[1] a name not looked up yet: as it was")
    got = [W(a={"listen": x, "net_dns": ["x.example", IP]}).get("a", {}).get("zones") for x in ("0.0.0.0:56000", "x.example:56000")]
    ok(got == [[IP], [IP]], "[1] …else by what its node is known by, a server on every address too (%s)" % got)
    got = []
    for hit in (None, (0, ["8.8.4.4"]), (0, None)):         # being looked up · found this very moment · looked up, and it leads nowhere
        m._NETDNS["names"] = {"x.example": hit} if hit else {}; way = W(a={"listen": "x.example:56000"}).get("a")
        m._netdns_apply({"a": dict(base, iface="a", listen="x.example:56000", net_dns_at=way)}, {"changed": 0, "errors": []}); got.append((m.netdns_snapshot().get("a") or {}).get("k"))
    ok(got == [None, None, "addr"], "[3] no address is said once the name was looked up, not before (%s)" % got); m._NETDNS["names"] = {}
    m._netdns_names = lambda h: ["8.8.4.4"]
    ok(W(a={"listen": "x.example:56000"})["a"]["zones"][0] == "8.8.4.4", "[1] a name's own address")
    got = [W(a={"listen": "0.0.0.0:56000", "net_dns": n}) for n in (["x.example", IP], [IP])]
    ok([g["a"]["zones"][0] for g in got] == ["8.8.4.4", IP], "[1] a server on every address: the one its node is known by, a name too (%s)" % got)
    m.socket = real

    looks = []
    m._netdns_look = lambda due, ways: (looks.append(dict(due)), m._NETDNS["found"].update({i: {"s": "ok", "at": 1} for i in due}), m._NETDNS["done"].update(due), m._NETDNS.update(busy=False))
    other = [False]; m._netdns_other = lambda ip: other[0]
    inst = lambda **k: dict(base, iface="a", net_dns_at={"at": IP + ":5453", "zones": [IP]}, **k)
    def go(*insts):
        b.cmds = []; res = {"changed": 0, "errors": []}
        m._netdns_apply({i.get("iface") or "a": i for i in insts}, res); time.sleep(0.05)
        return res
    res = go(inst())
    t = b.table or ""
    ok(t.count("dnat to %s:5453" % IP) == 30 and "ip daddr { %s } udp dport 53 jump asked" % IP in t and not res["errors"], "[2] a name's thirty forms, for this box's address (%s)" % res)
    ok(len(b.rules) == 1 and "--dport 5453" in b.rules[0] and "--ctstate DNAT" in b.rules[0], "[2] one rule, only for what the table led there (%s)" % b.rules)
    go(inst()); ok(not any(c[:2] == ["nft", "-f"] for c in b.cmds) and len(b.rules) == 1, "[2] the same again: not loaded (%s)" % b.cmds)
    b.table = "table ip swg_dns {\n}\n"; go(inst()); ok("dnat to" in b.table, "[2] flushed in place: loaded again")
    got = []
    for own in ({"net_dns_own": True}, {}):
        go(dict(inst(), net_dns=["9.9.9.9"], net_dns_at={"at": "10.0.0.5:5453", "zones": ["8.8.4.4", "9.9.9.9"]}, **own)); got.append(m._NETDNS["ways"]["a"][0])
    ok(got == ["9.9.9.9", "8.8.4.4"], "[2] a failover copy is looked at by its own address, any other server by the one its clients dial (%s)" % got)
    b.refuse = True; res = go(dict(inst(), net_dns_at={"at": IP + ":5453", "zones": [IP, "8.8.4.4"]}))
    ok(res["errors"] and m._netdns_check(IP, IP + ":5453") == {"s": "bad", "k": "nft", "v": "Error: refused"}, "[2] refused: said (%s)" % res)
    b.refuse = False; go(dict(inst(), net_dns_at={"at": IP + ":5453", "zones": [IP, "8.8.4.4"]})); ok((b.table or "").count("dnat to") == 60, "[2] …and tried again")
    for what, i in (("stopped", inst(stopped=True)), ("its calls go another way", dict(inst(), vk_calls="own")), ("switched off", {k: v for k, v in inst().items() if k != "net_dns"})):
        go(inst()); go(i); ok(b.table is None and not b.rules, "[2] %s: nothing of ours is left" % what)
        go(i); ok(not b.cmds, "[2] …and nothing is asked any more (%s)" % b.cmds)
    m._NETDNS["table"] = None; b.table, b.rules = "x", ["-A INPUT -m comment --comment swg-dns -j ACCEPT"]; go()
    ok(b.table is None and not b.rules, "[2] a new process takes away what the old one left")
    two = (dict(base, iface="a", net_dns_at={"at": "10.0.0.5:5453", "zones": ["8.8.4.4", IP]}), dict(base, iface="b", net_dns_at={"at": IP + ":5453", "zones": [IP, "8.8.4.4"]}))
    go(*two); led = {ip: {ln.rsplit(" ", 1)[1] for ln in (b.table or "").splitlines() if "dnat to" in ln and m._netdns_nft({ip: "x"}, {IP}).splitlines()[4].split(" dnat")[0].split("== ")[-1] in ln} for ip in (IP, "8.8.4.4")}
    ok(led == {IP: {IP + ":5453"}, "8.8.4.4": {"10.0.0.5:5453"}}, "[2] two servers on two addresses: each is asked by the one its own clients dial (%s)" % led); go()
    other[0] = True; go(inst()); ok(b.table is None, "[2] another csqtt server has port 53: its questions stay its"); other[0] = False

    go(); looks.clear(); m._NETDNS["found"].clear(); go(inst()); go(inst()); go(inst())
    ok(len(looks) == 1, "[3] asked when the way opens, not every pass (%s)" % looks)
    m._NETDNS["asked"]["a"] = "q1"; go(inst()); go(inst()); ok(looks[1:] == [{"a": "q1"}] and m.netdns_snapshot()["a"].get("check") == "q1", "[3] …and once when the panel asks (%s)" % looks)
    m._NETDNS["asked"]["a"] = "q2"; go(dict(base, iface="a")); got = m.netdns_snapshot().get("a") or {}
    ok(got.get("k") == "addr" and got.get("check") == "q2", "[3] no address a phone would ask for: said, the panel answered (%s)" % got)
    m2 = load("noded", src); m2.time = types.SimpleNamespace(**{**vars(time), "sleep": lambda s: None}); m2._netdns_here = lambda at: True; m2._netdns_other = lambda ip: False
    ans = {}
    m2._dns_ask = lambda r, name, t, **k: ans.get("req" if "_acme" in name else "zone")
    C = lambda **k: (ans.clear(), ans.update(k), m2._netdns_check(IP, IP + ":5453"))[2]
    zone, dash, txt = (0, [(1, "x", 1, IP)], False), (0, [(1, "x", 16, "-")], True), (0, [(1, "x", 16, "other")], True)
    ok(C(req=dash) == {"s": "ok"}, "[3] our server's own answer: works")
    ok([C(req=None, zone=zone)["k"], C(req=txt, zone=zone)["k"], C(zone=(3, [], False))["k"], C()["k"]] == ["arrive", "arrive", "zone", "mute"], "[3] does not arrive / sslip.io / no DNS here")
    m2._netdns_other = lambda ip: True; ok(C(req=dash)["k"] == "other", "[3] another csqtt server takes them")
    m2._netdns_other = lambda ip: False; m2._netdns_here = lambda at: False; ok(C(req=dash)["k"] == "server", "[3] ours does not answer")

    at = {"at": IP + ":5453", "zones": [IP]}
    D = lambda **k: json.loads(m._csqtt_desired_body(dict({"iface": "a", "line": "2.5", "passwords": {}, "net_dns_at": at}, **k)))
    ok(D().get("net_dns") == at and "net_dns" not in D(line="mrtt") and "net_dns" not in D(net_dns_at=None), "[4] desired.json says where, on line 2.5 only")
    seen = {}
    m3 = load("noded", src); m3.CSQTT_ROOT, m3.CSQTT_RECORD, m3.run = d + "/c3", d + "/c3.json", b.run
    m3._netdns_apply = lambda insts, res: seen.update(insts); m3._netdns_ways = lambda w, h: {}
    m3._csqtt_load = lambda: {}; m3._csqtt_save = lambda h: seen.update(h) or True
    with contextlib.suppress(Exception):
        m3.reconcile_csqtt({"a": {"line": "2.5", "stopped": True, "net_dns_at": {"at": "9.9.9.9:1", "zones": []}, "net_dns_check": "q7"}})
    ok(m3._NETDNS["asked"].get("a") == "q7" and "a" in seen and "net_dns_at" not in seen["a"] and "net_dns_check" not in seen["a"], "[4] the place is the node's own word, the question never kept (%s)" % seen)
    import sqlite3
    c = sqlite3.connect(":memory:"); c.execute("CREATE TABLE meta (key TEXT, value TEXT)"); on = m._csqtt_store_meta(c) or {}
    c.execute("INSERT INTO meta VALUES ('net_dns', '0')"); off = m._csqtt_store_meta(c) or {}
    ok("net_dns" not in on and off.get("net_dns") is False, "[4] a store that is switched off says so (%s, %s)" % (on, off))
    ok("net_dns" not in m._csqtt_kept_settings(on) and m._csqtt_kept_settings(off).get("net_dns") is False, "[4] …and so does a server found here for a take-over (%s)" % m._csqtt_kept_settings(off))

    if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode != 0:
        print("SKIPPED [6] the real kernel: no sudo -n"); return
    w, tail = wire(src)
    ok(bool(w) and not w["ERR"], "[6] the namespace came up (%s)" % (w.get("ERR") or tail))
    ok({w["ON"][k] for k in FORMS} == {"ours"}, "[6] every form reaches the csqtt server through a shut firewall (%s)" % w["ON"])
    ok({w["ON"][k] for k in OTHERS} == {"other"}, "[6] any other question goes to the program on port 53 (%s)" % w["ON"])
    ok(w["AGAIN"] == 0, "[6] the next pass finds the table as it loaded it (%s)" % w["AGAIN"])
    ok(w["DIRECT"] == "none", "[6] the inner port itself is shut (%s)" % w["DIRECT"])
    ok(set(w["OFF"].values()) == {"other"} and w["LEFT"] == ["0", "0"], "[6] switched off: that program gets all, nothing of ours is left (%s %s)" % (w["OFF"], w["LEFT"]))


def panel_checks(src, ok):
    P = load("panel", src); d = tempfile.mkdtemp()
    snap = lambda ver="2.6.1", **k: dict({"csqtt_dns": {}, "csqtt": [{"iface": "c1", "line": "2.5", "version": ver}], "csqtt_owner": 1}, **k)
    P.node_public_ip = lambda s: IP
    node = {"endpoint_host": "9.9.9.9", "csqtt": {"c1": {"line": "2.5", "vk_calls": "server", "fork": "csqtt"}}}
    R = lambda inst=None, s=None: P._csqtt_dns_reply("n", node, "c1", inst or {}, s or snap())
    ok(R() == {"net_dns": ["9.9.9.9", IP]}, "[5] on unless switched off: the addresses the panel knows (%s)" % R())
    got = []
    for h in ("vpn.example.com", "2001:db8::1", ""):
        node["endpoint_host"] = h; got.append(R().get("net_dns"))
    node["endpoint_host"] = "9.9.9.9"
    ok(got == [["vpn.example.com", IP], [IP], [IP]], "[5] a node known by a name: the name too; IPv6 is no address for it (%s)" % got)
    ok(P._csqtt_dns_reply("n", dict(node, failover_of="a"), "c1", {}, snap()).get("net_dns_own") is True and "net_dns_own" not in R(), "[5] a failover copy is told that it is one")
    old = snap(); old.pop("csqtt_dns")
    ok(R({"net_dns_off": True}) == {} == R(s=old) == R(s=snap("2.6.0")) == R(s=snap(csqtt=[])), "[5] nothing to an old node, an old build, a server not reported, or one switched off")
    ok(P._csqtt_dns_why(old, "c1") and P._csqtt_dns_why(snap("2.6.0"), "c1") and P._csqtt_dns_why(snap(), "c1") is None, "[5] and why")
    rep = P._csqtt_reply({"users": {}, "peers": {}, "groups": {}}, {"n": {"id": "n", "csqtt": {"c1": dict(node["csqtt"]["c1"], net_dns_off=True)}}}, "n", "", snap(), "n", {})
    ok("c1" in rep and not {"net_dns", "net_dns_off"} & set(rep["c1"]), "[5] the record's mark never travels (%s)" % rep)
    P._CSQTT_DNS_CHECK[("n", "c1")] = "q1"
    a, b_, c = R(), R(s=snap(csqtt_dns={"c1": {"s": "ok", "at": 5, "check": "q0"}})), R(s=snap(csqtt_dns={"c1": {"s": "ok", "at": 5, "check": "q1"}}))
    ok(a.get("net_dns_check") == b_.get("net_dns_check") == "q1" and "net_dns_check" not in c and "net_dns_check" not in R(), "[5] the window's question goes until the node answered it (%s)" % [a, b_, c])
    V = lambda s, **k: P._csqtt_dns_view("n", {"csqtt": {"c1": dict(node["csqtt"]["c1"], **k)}}, s).get("c1")
    say = lambda k, **x: (V(snap(csqtt_dns={"c1": {"s": "bad", "k": k, "v": "e", "at": 7}}, **x)).get("why") or {}).get("error")
    ok(V(snap(csqtt_dns={"c1": {"s": "ok", "at": 7}})) == {"ok": True, "at": 7, "checking": False} and V(snap()) == {"at": 0, "checking": False} and V(old).get("can") is False,
       "[5] works / not checked yet / cannot")
    ok(say("arrive") == "Requests do not arrive: open port 53 (UDP) at the hosting provider" and "53:53/udp" in say("arrive", kind="docker", net_mode="bridge")
       and all(say(k) for k in ("zone", "mute", "addr", "other", "server", "nft")), "[5] each fault has its words (%s)" % say("arrive"))
    ok(V(snap(csqtt_dns={"c1": {"s": "bad", "k": ["x"]}})) == {"at": 0, "checking": False}, "[5] a word that is no word breaks nothing")
    ok(V(snap(), net_dns_off=True) is None is V(snap(), vk_calls="own"), "[5] switched off, or its calls go another way: no line")
    ok(V(snap(), stopped=True) is None is V(snap(csqtt=[])), "[5] stopped, or not reported yet: no line, for nobody looks")
    ok("net_dns_off" in P.FO_CSQTT_FOLLOW and "/api/csqtt/dns-check" in P._FO_RO_DOORS, "[5] the failover copy follows, and is asked itself")
    got = [{}, {}]
    P._csqtt_keep_store(got[0], {"net_dns": False}); P._csqtt_keep_store(got[1], {})
    ok(got[0].get("net_dns_off") is True and "net_dns_off" not in got[1], "[5] a server taken over switched off stays off (%s)" % got)
    ports = P._node_ports({"node_snaps": {}}, {"n": {"id": "n", "csqtt": {"c1": {"line": "2.5", "listen": IP + ":56000"}}}}, "n")
    ok(5453 in ports, "[5] nothing else on the node may take the inner port (%s)" % sorted(ports))

    # the doors, in a real panel
    sys.path.insert(0, HERE)
    from _panel_up import start_panel
    st = os.path.join(d, "state"); os.makedirs(st); os.makedirs(d + "/stats"); NODES = st + "/nodes.json"
    json.dump({"n": {"id": "n", "name": "n", "endpoint_host": "9.9.9.9", "links": {}, "ifaces": {}, "csqtt": {"c1": {"line": "2.5", "vk_calls": "server", "fork": "csqtt", "listen": IP + ":56000", "tun_addr": "10.66.71.1/24", "max_passwords": 500, "passwords": {}}}}}, open(NODES, "w"))
    open(st + "/users.json", "w").write("{}\n")
    json.dump({"nodes_path": NODES, "roster_path": st + "/users.json", "stats_dir": d + "/stats"}, open(d + "/fleet.json", "w"))
    f = d + "/swg-panel-server"; open(f, "w", encoding="utf-8").write(src)
    proc, port = start_panel(f, {**os.environ, "SWG_PANEL_FLEET": d + "/fleet.json", "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1", "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0"}, d + "/log")
    import urllib.error, urllib.request
    def req(path, data):
        r = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=30) as x:
                return x.status
        except urllib.error.HTTPError as e:
            return e.code
    rec = lambda: json.load(open(NODES))["n"]["csqtt"]["c1"]
    try:
        S = lambda v: req("/api/csqtt/set", {"node": "n", "iface": "c1", "net_dns": v})
        a = (S(False), rec().get("net_dns_off")); bad = [S(x) for x in (0, "false", None)]; mid = rec().get("net_dns_off"); z = (S(True), "net_dns_off" in rec())
        ok(a == (200, True) and bad == [400] * 3 and mid is True and z == (200, False), "[5] off is stored, on is stored as nothing, a wrong type is refused (%s)" % [a, bad, mid, z])
        ok([req("/api/csqtt/dns-check", {"node": "n", "iface": i}) for i in ("c1", "zz")] == [200, 404], "[5] the window's question")
    finally:
        proc.terminate(); proc.wait(10)


def main():
    if "--wire" in sys.argv:
        return wire_main(*sys.argv[sys.argv.index("--wire") + 1:])
    if "--perturb" in sys.argv:
        missed, only = [], [a.split("=", 1)[1] for a in sys.argv if a.startswith("--only=")]
        for name, (kind, old, new) in PLANTS.items():
            if only and name not in only:
                continue
            if SRC[kind].count(old) != 1:
                print("PLANT %-14s anchor found %d times — fix the plant" % (name, SRC[kind].count(old))); missed.append(name); continue
            f = run_checks({**SRC, kind: SRC[kind].replace(old, new)}, stop=True, only=kind)
            print("PLANT %-14s %s" % (name, ("RED  (" + f[0][:150] + ")") if f else "GREEN — NOT CAUGHT"), flush=True)
            if not f:
                missed.append(name)
        print("perturb:", "all caught" if not missed else "MISSED " + ", ".join(missed))
        return 1 if missed else 0
    f = run_checks(SRC)
    print("csqtt_dns_selftest:", "PASS" if not f else "FAIL (%d)" % len(f))
    return 1 if f else 0


if __name__ == "__main__":
    sys.exit(main())
