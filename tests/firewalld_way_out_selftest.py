#!/usr/bin/env python3
"""Self-test: the devices keep their way out on a server with firewalld (card firewalld-way-out-1814).

firewalld's own nft table refuses what this node forwards whenever the server's card is in no zone. swg-noded gives firewalld one
policy for its subnets and puts its unassigned devices into the default zone, and it must do that without losing anything of the
owner's. The node's shell lines are RUN here, against a firewall-cmd that keeps the saved and the running rules apart, drops the
running ones at a reload, and answers as 1.1–2.5 do. Hermetic: no nft, no firewalld, nothing outside a temp dir.

  [1] no firewalld table (stopped, not installed, the iptables backend): nothing is started, nothing is reported
  [2] the first look: policy saved, one reload, the devices in no zone added to the default one; the routing pass is asked for
  [3] in force: a look starts nothing, and a quiet ruleset is not judged again
  [4] an interface in the owner's zone is never moved, and stands there again after our reload
  [5] an unsaved port, policy, direct rule or ipset entry, or a stranger's iptables rule: no reload, the reason is said; the policy
      is on disk; asked again after FW_RETRY_S; Docker's and our own iptables rules hold nothing back
  [6] a subnet comes and goes: running and saved rules follow without a reload
  [7] after the owner's reload the device is added again, and the routing pass is asked for
  [8] nothing wider than a /8 gets in, whoever sends it
  [9] firewalld before 0.9, no way to the host, a firewall-cmd that refuses: said by its own code, cleared when cured
  [10] the relay is not armed while firewalld is there
  [11] the panel: one line per code, its Russian, silent during work on the server; a malformed report is no report
  [12] uninstall: the running rules go, then the file, no reload; the owner's stay

Run: python3 tests/firewalld_way_out_selftest.py [--plant <x>]   (a planted defect must turn its own check red; exit 0 when caught)
"""
import importlib.machinery, importlib.util, json, os, re, subprocess, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else None
NODE_PLANTS = {
    "unsaved": ("    held = _fw_unsaved(parts + [r.stdout]) or _fw_foreign_ipt(parts[7:], devs)", "    held = _fw_foreign_ipt(parts[7:], devs)", "[5]"),
    "foreign": ("    held = _fw_unsaved(parts + [r.stdout]) or _fw_foreign_ipt(parts[7:], devs)", "    held = _fw_unsaved(parts + [r.stdout])", "[5]"),
    "docker": (' or _FW_DOCKER.match(ln)', "", "[5]"),
    "mention": ('or _FW_DOCKER.match(ln)', 'or re.search("docker|br-", ln)', "[5]"),
    "ourdev": ('ln.startswith("-A FORWARD ") and ln.endswith(" -j ACCEPT") and any(', "any(", "[5]"),
    "moving": ("    for _z, i in sorted(ip - ir):", "    for _z, i in ():", "[5]"),
    "keptset": ('    r = run(["nft", "-s", "list", "table", "inet", "firewalld"])     # read now', '    r = _nft_kept(["nft", "-s", "list", "table", "inet", "firewalld"])     # read now', "[5]"),
    "expire": ('        if "elements = " in body and', "        if False and", "[5]"),
    "deaf": ('"(%s) || exit 91\\necho; echo %s\\n"', '"(%s)\\necho; echo %s\\n"', "[5]"),
    "failback": ('firewall-cmd --reload; rc=$?\\n"', 'firewall-cmd --reload || exit 1; rc=0\\n"', "[4]"),
    "nmback": ("&& o=add || o=change", "&& o=add || o=add", "[4]"),
    "nmdefault": ("&& o=add || o=change", "&& o=change || o=change", "[4]"),
    "failquiet": ('        if _FW["err"]:\n            return True\n', "", "[9]"),
    "spent": ('    if have is None and _FW["spent"] == want:', "    if False:", "[9]"),
    "blind": ("        if _nft_absent(r):\n            _FW.update(on=False", "        if True:\n            _FW.update(on=False", "[9]"),
    "slowly": ("if same else FW_SOON_S)", "if same else FW_RETRY_S)", "[7]"),
    "hammer": ("wait=min(FW_RETRY_S, 2 * _FW[\"wait\"]) if same else FW_SOON_S)", "wait=FW_SOON_S)", "[7]"),
    "forget": ('    if not _NET["judged"]:  ', "    if False:  ", "[6]"),
    "judge1": ('        _NET["kept"] = []\n        _NET["judged"] = True\n', '        _NET["kept"] = []\n', "[6]"),
    "judge2": ('    _NET["kept"] = kept\n    _NET["judged"] = True  ', '    _NET["kept"] = kept\n    pass  ', "[6]"),
    "path": ("    return host_sh(_HOST_PATH_PREFIX + cmd, **k)", "    return host_sh(cmd, **k)", "[9]"),
    "loguard": (' ! -i lo -p (\\w+)', ' ! -i nolo -p (\\w+)', "[5]"),
    "lofree": ("            if m and re.search(", "            if m or m and re.search(", "[5]"),
    "dkuser": ('r"DOCKER(?!-USER )', 'r"DOCKER', "[5]"),
    "noretry": ('and time.monotonic() - _FW["t"] < _FW["wait"]', "", "[5]"),
    "never": ('time.monotonic() - _FW["t"] < _FW["wait"]', "True", "[5]"),
    "moved": ("devs - zoned if", "devs if", "[4]"),
    "wild": ("if not d.startswith(wild) and", "if", "[4]"),
    "churn": ("have and (todo, sorted(have))", "r.stdout", "[5]"),
    "notback": ("for z, i in back)", "for z, i in ())", "[4]"),
    "nosave": ("        sh = [_fw_save_sh(want)]\n", '        sh = [":"]\n', "[6]"),
    "stale": ('(("add", want - have), ("remove", have - want))', '(("add", want - have),)', "[6]"),
    "quiet": ('    _FW["err"] = None\n    return True\n', '    _FW["err"] = None\n    return False\n', "[7]"),
    "wide": ("if not wide(n))", ")", "[8]"),
    "old": ("< (0, 9):", "< (0, 1):", "[9]"),
    "early": ('priority="100" target', 'priority="-100" target', "[2]"),
    "relay": ('        if ok and _FW["on"]:\n', "        if False:\n", "[10]"),
}
PANEL_PLANTS = {"work": ("        runs(perr(\"firewalld {v1} on this server", "        issues.append(perr(\"firewalld {v1} on this server", "[11]"),
                "trust": ('if isinstance(_fe, dict) and _fe.get("k") in ("old", "host", "held", "refused"):', "if _fe:", "[11]")}
UN_PLANTS = {"unreload": ('    rmrf "$FW_POLICY_FILE"\n', '    rmrf "$FW_POLICY_FILE"; firewall-cmd --reload\n', "[12]"),
             "unlive": ("--remove-rich-rule=\"$l\" </dev/null", "--query-rich-rule=\"$l\" </dev/null", "[12]")}
FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:600]) if detail != "" and not ok else ""))
    if not ok:
        FAILS.append(name)


def planted(src, plants):
    if PLANT in plants:
        a, b, _t = plants[PLANT]
        assert src.count(a) == 1, "plant anchor %r: %d" % (PLANT, src.count(a))
        src = src.replace(a, b)
    return src


TMP = tempfile.mkdtemp(prefix="fwout-")


def load(name, path, plants):
    p = os.path.join(TMP, name + ".py")
    open(p, "w", encoding="utf-8").write(planted(open(path, encoding="utf-8").read(), plants))
    ld = importlib.machinery.SourceFileLoader(name, p)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    try:
        ld.exec_module(m)
    except SystemExit:
        pass
    return m


assert PLANT is None or PLANT in {**NODE_PLANTS, **PANEL_PLANTS, **UN_PLANTS}, "unknown plant"
os.environ["SWG_NODED_STATE"] = tempfile.mkdtemp(prefix="fwout-st-")
N = load("noded_fw", os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded"), NODE_PLANTS)

# ── the stand-in firewalld ────────────────────────────────────────────────────────────────────────────────────────────
STATE, POLDIR, BIN = os.path.join(TMP, "fw.json"), os.path.join(TMP, "policies"), os.path.join(TMP, "bin")
os.makedirs(BIN); N.FW_DIR = POLDIR
FAKE = r'''#!PY
import json, os, re, sys
P, D = "STATE", "POLDIR"
s = json.load(open(P)); a = sys.argv[1:]; s["log"].append(" ".join(a))
def out(x): json.dump(s, open(P, "w")); print(x) if x != "" else None; sys.exit(0)
def die(x): json.dump(s, open(P, "w")); sys.stderr.write("Error: " + x + "\n"); sys.exit(1)
def saved_pol():
    r = {}
    for f in (sorted(os.listdir(D)) if os.path.isdir(D) else []):
        if f.endswith(".xml"):
            r[f[:-4]] = [("source" if k == "source" else "destination", n) for k, n in re.findall(r"<(source|destination) address=\"([^\"]+)\"", open(os.path.join(D, f)).read())]
    return r
def arg(k): return [x.split("=", 1)[1] for x in a if x.startswith(k + "=")]
rich = lambda k, n: 'rule family="ipv4" %s address="%s" accept' % (k, n)
if s.get("broken"): die("FirewallD is not running")
if s.get("fail") and s["fail"] in " ".join(a): die("DBUS_ERROR: no reply")
if "--version" in a: out(s["version"])
perm = "--permanent" in a; side = s["saved" if perm else "running"]
if "--reload" in a:
    s["reloads"] += 1; s["running"] = json.loads(json.dumps(s["saved"])); s["running"]["pol"] = {**saved_pol(), **s["saved"]["pol"]}; s["direct"] = []
    if s.get("ignore"): s["running"]["pol"].pop("swg-fwd", None)
    s["default"] = s.get("newdefault") or s["default"]
    for i in s.get("nm", []): s["running"]["zones"][s["default"]]["ifs"].append(i)       # as firewalld does for the cards of NetworkManager
    die("DBUS_ERROR: no reply") if s.get("badreload") else out("success")
if "--get-default-zone" in a: out(s["default"])
if "--get-policies" in a: out(" ".join(sorted(side["pol"])))
if "--list-all-zones" in a:
    act = lambda z: "" if perm or not z["ifs"] else " (active)"
    out("\n\n".join("%s%s\n  target: default\n  interfaces: %s\n  ports: %s\n  rich rules: " % (n, act(z), " ".join(z["ifs"]), " ".join(z["ports"])) for n, z in sorted(side["zones"].items())))
if "--list-all-policies" in a:
    pol = {**saved_pol(), **side["pol"]} if perm else side["pol"]
    out("\n\n".join("%s\n  priority: 1\n  rich rules: \n%s" % (n, "\n".join("\t" + rich(*r) for r in rs)) for n, rs in sorted(pol.items())))
if "--direct" in a: out("\n".join(s["direct"]) if "--get-all-rules" in a else "")
if "--get-ipsets" in a: out(" ".join(side["ipsets"]))
if arg("--info-ipset"): out("%s\n  type: hash:ip\n  options: \n  entries: %s" % (arg("--info-ipset")[0], " ".join(side["ipsets"][arg("--info-ipset")[0]])))
if arg("--policy"):
    n = arg("--policy")[0]
    if n not in side["pol"]: die("INVALID_POLICY: " + n)
    if "--list-rich-rules" in a: out("\n".join(rich(*r) for r in side["pol"][n]))
    for v, k in (("add", "--add-rich-rule"), ("rm", "--remove-rich-rule")):
        for t in arg(k):
            r = list(re.search(r'(source|destination) address="([^"]+)"', t).groups())
            side["pol"][n] = [x for x in side["pol"][n] if list(x) != r] + ([r] if v == "add" else [])
    out("")
if arg("--change-interface"):
    for n, x in side["zones"].items():
        x["ifs"] = [i for i in x["ifs"] if i not in arg("--change-interface")] + (arg("--change-interface") if n == arg("--zone")[0] else [])
    out("")
if arg("--add-interface"):
    z = (arg("--zone") or [s["default"]])[0]
    for i in arg("--add-interface"):
        w = [n for n, x in side["zones"].items() if i in x["ifs"]]
        if w and w != [z]: die("ZONE_CONFLICT: '%s' already bound" % i)
        if not w: side["zones"][z]["ifs"].append(i)
    out("")
die("unrecognized " + " ".join(a))
'''.replace("PY", sys.executable, 1).replace("STATE", STATE).replace("POLDIR", POLDIR)
open(os.path.join(BIN, "firewall-cmd"), "w").write(FAKE); os.chmod(os.path.join(BIN, "firewall-cmd"), 0o755)
IPT = os.path.join(TMP, "ipt")
for _p, _c in (("iptables-save", "[ ! -e %s.bad ] || { echo cannot >&2; exit 4; }; cat %s" % (IPT, IPT)), ("ip6tables-save", ":")):
    open(os.path.join(BIN, _p), "w").write("#!/bin/sh\n%s\n" % _c); os.chmod(os.path.join(BIN, _p), 0o755)


def st(**kw):
    s = json.load(open(STATE)); s.update(kw); json.dump(s, open(STATE, "w")); return s


def fresh(version="2.1.1"):
    side = lambda: {"zones": {"public": {"ifs": [], "ports": ["22/tcp"]}, "home": {"ifs": [], "ports": []}}, "pol": {}, "ipsets": {}}
    json.dump({"version": version, "saved": side(), "running": side(), "direct": [], "default": "public", "reloads": 0, "log": []}, open(STATE, "w"))
    subprocess.run(["rm", "-rf", POLDIR]); N._FW.update(on=False, err=None, key=None, t=0.0, wait=0, spent=None); W.update(table=True, host=True, ipt="", nft=None, sets=""); N._NET.update(judged=True, kept=[])
    if _ex(IPT + ".bad"): os.remove(IPT + ".bad")
    CLOCK["t"] += 10000


def both(f):
    s = json.load(open(STATE)); f(s["saved"]); f(s["running"]); st(**s)


W, CLOCK, CMDS = {"table": True, "host": True, "ipt": "", "nft": None, "sets": ""}, {"t": 1000.0}, []
R = lambda rc=0, out="", err="": types.SimpleNamespace(returncode=rc, stdout=out, stderr=err)


def table():
    s = json.load(open(STATE))["running"]; L = ["table inet firewalld {", "\tchain filter_INPUT_ZONES {"]
    L += ['\t\tiifname "%s" goto filter_IN_%s' % (i.replace("+", "*"), n) for n, z in s["zones"].items() for i in z["ifs"]] + ["\t}"]
    for n, rs in s["pol"].items():
        L += ["\tchain filter_FWD_policy_%s_allow {" % n] + ["\t\tip %s %s accept" % ("saddr" if k == "source" else "daddr", x) for k, x in rs] + ["\t}", ""]
    return "\n".join(L[:1] + ([W["sets"]] if W["sets"] else []) + L[1:] + ["}"])


def run(args, *a, **k):
    if args[0] == "nft":
        return W["nft"] or (R(0, table()) if W["table"] else R(1, "", "Error: No such file or directory"))
    return R()


def host_sh(cmd, *a, **k):
    if not W["host"]:
        return R(126, "", "host_sh unavailable: no docker socket mounted")
    CMDS.append(cmd); open(IPT, "w").write(W["ipt"])
    r = subprocess.run(["sh", "-c", cmd], capture_output=True, text=True, env={"PATH": BIN + ":" + os.environ["PATH"]})
    return R(r.returncode, r.stdout, r.stderr)


N.run, N.host_sh, N._nft_genid = run, host_sh, lambda: W.get("gen")
N.time = types.SimpleNamespace(**{k: getattr(N.time, k) for k in dir(N.time) if not k.startswith("__")})
N.time.monotonic = lambda: CLOCK["t"]
_ex = os.path.exists
N.os = types.SimpleNamespace(**{k: getattr(os, k) for k in dir(os) if not k.startswith("__")})
N.os.path = types.SimpleNamespace(**{k: getattr(os.path, k) for k in dir(os.path) if not k.startswith("__")})
N.os.path.exists = lambda p: p[15:] in ("wg0", "awg0", "csqtt1") if str(p).startswith("/sys/class/net/") else _ex(p)
SUB = {"wg0": "10.8.0.0/24", "awg0": "10.9.0.0/24"}
N._iface_subnet = lambda c, i: SUB.get(i, "")
N._wdtt_load = lambda: {}
N._csqtt_load = lambda: {"csqtt1": {"tun_addr": "10.70.0.1/24"}}
CFG = {"interfaces": {"wg0": {}, "awg0": {}}}
look = lambda reply=None: N.reconcile_firewalld(CFG, reply or {})
state = lambda: json.load(open(STATE))
pol = lambda: sorted({n for _k, n in state()["running"]["pol"].get("swg-fwd", [])})
xml = lambda: open(os.path.join(POLDIR, "swg-fwd.xml")).read() if _ex(os.path.join(POLDIR, "swg-fwd.xml")) else ""
THREE = ["10.70.0.0/24", "10.8.0.0/24", "10.9.0.0/24"]

print("[1] no table of firewalld's")
fresh(); W["table"] = False
check("[1] nothing asked for, nothing started, nothing said", look() is False and not state()["log"] and N._FW["err"] is None and not N._FW["on"], state()["log"])

print("[2] the first look")
fresh(); got = look(); s = state()
check("[2] every kind of tunnel is let through, both ways", pol() == THREE and len(s["running"]["pol"]["swg-fwd"]) == 6, s["running"]["pol"])
check("[2] one reload", s["reloads"] == 1, s["reloads"])
check("[2] our devices are in the default zone, at runtime only", sorted(s["running"]["zones"]["public"]["ifs"]) == ["awg0", "csqtt1", "wg0"] and not s["saved"]["zones"]["public"]["ifs"], s)
check("[2] after the owner's own policies: priority 100, any side to any side, no verdict of its own",
      'priority="100" target="CONTINUE"' in xml() and '<ingress-zone name="ANY"/>' in xml() and '<egress-zone name="ANY"/>' in xml(), xml())
check("[2] the routing pass is asked for", got is True, got)

print("[3] in force")
st(log=[])
check("[3] the next looks start nothing", look() is False and look() is False and not state()["log"], state()["log"])

print("[4] the owner's zones")
fresh(); s = state(); s["running"]["zones"]["home"]["ifs"] = ["wg0", "lan0"]; st(**s); look(); s = state()
check("[4] put into home by the owner, at runtime: there again after our reload", sorted(s["running"]["zones"]["home"]["ifs"]) == ["lan0", "wg0"], s["running"]["zones"])
check("[4] …and only the others went to the default zone", sorted(s["running"]["zones"]["public"]["ifs"]) == ["awg0", "csqtt1"], s["running"]["zones"])
check("[4] …which nobody was asked to move", not any("add-interface=wg0" in x and "--zone=home" not in x for x in s["log"]) and N._FW["err"] is None, s["log"])

fresh(); both(lambda x: x["zones"]["home"].update(ifs=["wg+"])); look(); s = state()
check("[4] the owner's «wg+» covers wg0: not moved", s["running"]["zones"]["home"]["ifs"] == ["wg+"] and "wg0" not in s["running"]["zones"]["public"]["ifs"], s["running"]["zones"])

fresh(); s = state(); s["running"]["zones"]["home"]["ifs"] = ["lan0"]; s["badreload"] = 1; st(**s); got = look(); s = state()
check("[4] a reload that says it failed: the owner's interface is put back, the routing pass asked for, the line said",
      got is True and s["reloads"] == 1 and "lan0" in s["running"]["zones"]["home"]["ifs"] and (N._FW["err"] or {}).get("k") == "refused", (got, s, N._FW))

fresh(); s = state(); s["running"]["zones"]["home"]["ifs"] = ["lan0"]; s["nm"] = ["lan0"]; st(**s); look(); z = state()["running"]["zones"]
check("[4] a card of NetworkManager's that the owner had put into home, unsaved: there again, though the reload gave it to the default zone",
      state()["reloads"] == 1 and "lan0" in z["home"]["ifs"] and "lan0" not in z["public"]["ifs"], z)
fresh(); s = state(); s["running"]["zones"]["public"]["ifs"] = ["lan0"]; s["nm"] = ["lan0"]; s["newdefault"] = "home"; st(**s); look(); z = state()["running"]["zones"]
check("[4] …one that only follows the default zone goes with a new default", state()["reloads"] == 1 and "lan0" in z["home"]["ifs"] and "lan0" not in z["public"]["ifs"], z)

print("[5] what a reload would drop")
def held(f, ipt=""):
    fresh(); s = state(); f(s); st(**s); W["ipt"] = ipt.replace("^", "*filter\n-A ") + "\n"
    return look() is False and state()["reloads"] == 0 and (N._FW["err"] or {}).get("k") == "held" and bool(N._FW["err"]["why"])
check("[5] an unsaved port", held(lambda s: s["running"]["zones"]["public"]["ports"].append("9999/tcp")), N._FW)
check("[5] …the policy waits on disk", "10.8.0.0/24" in xml(), xml())
n = len(state()["log"]); CLOCK["t"] += 60; look()
check("[5] …a minute later nothing is asked", len(state()["log"]) == n, state()["log"][n:])
s = state(); s["running"]["pol"]["ban"] = [["source", "203.0.113.7/32"]]; st(**s); look()
check("[5] …nor when something else in firewalld's table moved (a ban)", len(state()["log"]) == n, state()["log"][n:])
s = state(); del s["running"]["pol"]["ban"]; st(**s)
both(lambda x: x["zones"]["public"].update(ports=["22/tcp", "9999/tcp"])); CLOCK["t"] += N.FW_RETRY_S
check("[5] …saved since: loaded at the next try, the line goes", look() is True and pol() == THREE and N._FW["err"] is None, N._FW)
check("[5] a policy of the owner's, not saved", held(lambda s: s["running"]["pol"].update(own=[["source", "10.1.0.0/16"]])), N._FW)
check("[5] a direct rule", held(lambda s: s["direct"].append("ipv4 filter INPUT 0 -s 203.0.113.1 -j ACCEPT")), N._FW)
def ips(s):
    s["saved"]["ipsets"]["ban"] = []; s["running"]["ipsets"]["ban"] = ["203.0.113.9"]
check("[5] an ipset entry", held(ips), N._FW)
check("[5] a stranger's iptables rule", held(lambda s: None, "*nat\n-A POSTROUTING -s 192.168.5.0/24 -j MASQUERADE\n"), N._FW)
fresh(); W["ipt"] = ("*nat\n-A POSTROUTING -s 172.17.0.0/16 ! -o docker0 -j MASQUERADE\n-A POSTROUTING -s 172.18.0.2/32 -d 172.18.0.2/32 -p tcp -m tcp --dport 80 -j MASQUERADE\n"
                     "-A POSTROUTING -s 10.8.0.0/24 -o ens3 -m comment --comment swg-nat:wg0 -j MASQUERADE\n*filter\n-A FORWARD -i awg0 -j ACCEPT\n-A FORWARD -j DOCKER-USER\n")
check("[5] Docker's rules and our own hold nothing back", look() is True and state()["reloads"] == 1, N._FW)
LO = "*raw\n-A PREROUTING -d 172.18.0.2/32 ! -i br-86a3245a0080 -j DROP\n-A PREROUTING -d 127.0.0.1/32 ! -i lo -p tcp -m tcp --dport 8088 -j DROP\n"
DNAT = "*nat\n-A DOCKER -d 127.0.0.1/32 ! -i br-86a3245a0080 -p tcp -m tcp --dport %s -j DNAT --to-destination 172.18.0.2:8088\n"
fresh(); W["ipt"] = LO + DNAT % 8088 + "*filter\n-A DOCKER-USER -j RETURN\n"
check("[5] …nor does its guard for a port published on 127.0.0.1 (our own panel's), nor its RETURN in DOCKER-USER", look() is True and state()["reloads"] == 1, N._FW)
check("[5] the same guard for a port that Docker does not publish is somebody's", held(lambda s: None, LO + DNAT % 9088), N._FW)
check("[5] the owner's rule in DOCKER-USER: Docker would not bring it back", held(lambda s: None, "*filter\n-A DOCKER-USER -s 203.0.113.7/32 -j DROP\n"), N._FW)
for rule in ("INPUT -i docker0 -p tcp -m tcp --dport 5432 -j DROP", "FORWARD -i docker0 -j DROP", "INPUT -i br-86a3245a0080 -j ACCEPT",
             "INPUT -i wg0 -p tcp -m tcp --dport 22 -j DROP", "FORWARD -i wg0 -d 10.0.0.0/8 -j DROP", "INPUT -i wg0 -j ACCEPT"):
    check("[5] the owner's, though it names Docker's device or ours: " + rule, held(lambda s: None, "^" + rule), N._FW)
# every rule of three Docker versions as iptables-save printed or documents them: 29 (Alma 9 and Ubuntu, 12-25), 28, 20 to 27
DK = """-A PREROUTING -d 172.18.0.2/32 ! -i br-86a3245a0080 -j DROP
-A PREROUTING -d 172.17.0.2/32 ! -i docker0 -p tcp -m tcp --dport 80 -j DROP
-A PREROUTING -m addrtype --dst-type LOCAL -j DOCKER
-A OUTPUT ! -d 127.0.0.0/8 -m addrtype --dst-type LOCAL -j DOCKER
-A POSTROUTING -s 172.18.0.0/16 ! -o br-86a3245a0080 -j MASQUERADE
-A POSTROUTING -s 172.17.0.2/32 -d 172.17.0.2/32 -p tcp -m tcp --dport 80 -j MASQUERADE
-A DOCKER ! -i br-86a3245a0080 -p tcp -m tcp --dport 2087 -j DNAT --to-destination 172.18.0.2:8443
-A FORWARD -j DOCKER-USER
-A FORWARD -j DOCKER-FORWARD
-A DOCKER -d 172.18.0.3/32 ! -i br-86a3245a0080 -o br-86a3245a0080 -p tcp -m tcp --dport 8444 -j ACCEPT
-A DOCKER-CT -o docker0 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
-A DOCKER-FORWARD -i docker0 -j ACCEPT
-A FORWARD -m set --match-set docker-ext-bridges-v4 dst -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
-A FORWARD -m set --match-set docker-ext-bridges-v4 dst -j DOCKER
-A FORWARD -i docker0 -j ACCEPT
-A FORWARD -j DOCKER-ISOLATION-STAGE-1
-A FORWARD -o docker0 -m conntrack --ctstate RELATED,ESTABLISHED -j ACCEPT
-A FORWARD -o docker0 -j DOCKER
-A FORWARD -i docker0 ! -o docker0 -j ACCEPT
-A FORWARD -i docker0 -o docker0 -j ACCEPT
-A DOCKER-ISOLATION-STAGE-2 -o docker0 -j DROP
-A DOCKER-USER -j RETURN
-A FORWARD -i eth0 -o wg0 -m state --state RELATED,ESTABLISHED -j ACCEPT
-A FORWARD -i wg0 -o eth0 -j ACCEPT
"""
fresh(); W["ipt"] = DK; look()
check("[5] Docker's own rules, whole, and our hooks' accepts hold nothing back", state()["reloads"] == 1 and N._FW["err"] is None, N._FW)
check("[5] an interface saved in one zone and moved to another: not moved back by us", held(lambda s: (s["saved"]["zones"]["home"].update(ifs=["eth1"]), s["running"]["zones"]["public"].update(ifs=["eth1"]))), N._FW)
fresh(); W["sets"] = "\tset banned {\n\t\ttype ipv4_addr\n\t\tflags interval,timeout\n\t\ttimeout 1h\n\t\telements = { 203.0.113.9 }\n\t}\n"; look()
check("[5] bans that expire, which firewalld never lists", state()["reloads"] == 0 and (N._FW["err"] or {}).get("k") == "held" and "banned" in N._FW["err"]["why"], N._FW)
W["gen"] = 7; look(); W["sets"] = ""; CLOCK["t"] += N.FW_RETRY_S + 1; look(); W["gen"] = None
check("[5] …they expire, which no generation id tells: seen at the next try", state()["reloads"] == 1 and N._FW["err"] is None, N._FW)
fresh(); W["sets"] = "\tset banned {\n\t\ttype ipv4_addr\n\t\tflags interval,timeout\n\t\ttimeout 1h\n\t}\n"; look()
check("[5] …an empty one holds nothing back", state()["reloads"] == 1 and N._FW["err"] is None, N._FW)
for q in ("--list-all-zones", "--permanent --list-all-zones", "--list-all-policies", "--permanent --list-all-policies", "--get-all-chains", "--get-all-rules",
          "--get-ipsets", "--info-ipset"):
    fresh(); both(lambda s: s["ipsets"].update(own=["203.0.113.9"])); st(fail=q); look()
    check("[5] a question that fails is no answer: " + q, state()["reloads"] == 0 and (N._FW["err"] or {}).get("k") == "refused", N._FW)
fresh(); open(IPT + ".bad", "w").close(); look()
check("[5] …iptables-save too", state()["reloads"] == 0 and (N._FW["err"] or {}).get("k") == "refused", N._FW)

print("[6] a subnet comes and goes")
fresh(); look(); st(log=[])
got = look({"cascade": {"exit": [{"subnet": "10.44.0.0/24"}]}, "smart": {"arrivals": {"subnets": ["10.44.1.0/24"]}}})
check("[6] what other nodes send through this one is let through, running and saved", got is True and pol() == sorted(THREE + ["10.44.0.0/23"]) and "10.44.0.0/23" in xml(), (pol(), xml()))
look()
check("[6] …and goes with it", pol() == THREE and "10.44" not in xml(), pol())
check("[6] …without a reload", state()["reloads"] == 1, state()["reloads"])

fresh(); N._NET["kept"] = [("192.168.50.0/24", "wg0")]; look(); FOUR = pol(); N._NET.update(kept=[], judged=False); look()
check("[6] a restarted node does not know its networks yet: none is taken out", "192.168.50.0/24" in FOUR and pol() == FOUR and "192.168.50.0/24" in xml(), (FOUR, pol()))
N._NET["judged"] = True; look()
check("[6] …once it knows, one that is gone goes", pol() == THREE and "192.168.50" not in xml(), pol())
_nm, _nl, _nd = N._net_members, N._net_live_main, N._net_guard_deps
for live in ({}, {"wg0": []}):
    N._NET["judged"] = False; N._net_members, N._net_live_main, N._net_guard_deps = lambda *a: {}, lambda *a: live, lambda *a: {"local": []}
    N.reconcile_net_routes(CFG, {}, {"changed": 0, "errors": []})
    check("[6] …which the pass over the networks says (%s)" % ("routes to look at" if live else "none at all"), N._NET["judged"] is True, N._NET)
N._net_members, N._net_live_main, N._net_guard_deps = _nm, _nl, _nd

print("[7] the owner reloads")
subprocess.run([os.path.join(BIN, "firewall-cmd"), "--reload"], stdout=subprocess.DEVNULL)
check("[7] (fixture) our devices are out of the zone, the policy stands", not state()["running"]["zones"]["public"]["ifs"] and pol() == THREE)
check("[7] added again, and the routing pass is asked for", look() is True and "wg0" in state()["running"]["zones"]["public"]["ifs"], state()["running"]["zones"])

look(); s = state(); s["running"]["zones"]["public"]["ifs"] = []; s.update(fail="--add-interface", log=[]); st(**s); look(); st(fail=""); CLOCK["t"] += N.FW_SOON_S - 1; look()
check("[7] one command fails: not asked again at once", not state()["running"]["zones"]["public"]["ifs"] and (N._FW["err"] or {}).get("k") == "refused", N._FW)
CLOCK["t"] += 1; look()
check("[7] …but half a minute later, not ten", "wg0" in state()["running"]["zones"]["public"]["ifs"] and N._FW["err"] is None, (N._FW, state()["log"]))
look(); s = state(); s["running"]["zones"]["public"]["ifs"] = []; s.update(fail="--add-interface", log=[]); st(**s)
for _ in range(720): look(); CLOCK["t"] += 5
check("[7] …one that keeps failing is asked ever more rarely (an hour: under a dozen times)", 5 <= len([x for x in state()["log"] if "add-interface=wg0" in x]) <= 12, len(state()["log"]))

print("[8] too wide")
fresh(); look({"cascade": {"exit": [{"subnet": "0.0.0.0/0"}, {"subnet": "10.44.0.0/24"}, {"subnet": "64.0.0.0/2"}, {"subnet": "10.0.0.0/x"}, {"subnet": None}]}})
check("[8] left out, the others stay", pol() == sorted(THREE + ["10.44.0.0/24"]), pol())

print("[9] it cannot be done")
for ver, k in (("0.8.2", "old"),):
    fresh(ver); look(); check("[9] firewalld 0.8.2: too old, nothing written", N._FW["err"] == {"k": "old", "why": "0.8.2"} and not xml(), N._FW)
fresh(); W["host"] = False; look()
check("[9] a container without a way to the host", (N._FW["err"] or {}).get("k") == "host", N._FW)
fresh(); st(broken=1); look()
check("[9] firewall-cmd refuses: its own word", N._FW["err"] == {"k": "refused", "why": "Error: FirewallD is not running"}, N._FW)
st(broken=0); CLOCK["t"] += N.FW_RETRY_S; look()
check("[9] …cured: the line goes", N._FW["err"] is None and pol() == THREE, N._FW)
fresh("0.8.2"); look(); W["table"] = False; look()
check("[9] firewalld stopped: nothing to say", N._FW["err"] is None, N._FW)

fresh(); st(ignore=1); look(); got = (N._FW["err"] or {}).get("k"); CLOCK["t"] += N.FW_RETRY_S * 3; look(); look()
check("[9] a reload that did not bring the policy in: said, and not repeated", got == "refused" and state()["reloads"] == 1 and (N._FW["err"] or {}).get("k") == "refused", (state()["reloads"], N._FW))
fresh(); look(); W["nft"] = R(124, "", "timeout"); look()
check("[9] a table that cannot be read is not a table that is gone", N._FW["on"] is True and (N._FW["err"] or {}).get("k") == "refused", N._FW)
W["nft"] = None; look(); check("[9] …read again: nothing to say", N._FW["err"] is None, N._FW)
check("[9] every command finds the host's own programs, NixOS too", CMDS and all(c.startswith(N._HOST_PATH_PREFIX) for c in CMDS), [c[:60] for c in CMDS if not c.startswith(N._HOST_PATH_PREFIX)][:2])

print("[10] the relay")
armed = []
N._relay_capable = lambda: (True, ""); N._iface_addr = lambda i: "10.8.0.1"; N._relay_port = lambda i, p: 20001; N._relay_mss = lambda *a: 1300
N._relay_supervise = lambda *a, **k: None; N._relay_unroutable = lambda *a: {}; N._relay_diverted = lambda: {}
N._relay_probe = lambda *a: (True, "", {}); N._relay_table_live = lambda: True; N._relay_any_table = lambda: True
N._relay_disarm = lambda *a: armed.append("off"); N._relay_arm = lambda *a, **k: armed.append("ARM") or True
PLAN = {"legs": [{"iface": "wg0", "subnet": "10.8.0.0/24", "peer": "n2"}]}
def relay(on):
    armed.clear(); N._RELAY.clear(); N._RELAY_ARM["sig"] = None; N._FW["on"] = on
    N.reconcile_relay(PLAN, {"changed": 0, "errors": []}, True, ("swgm0",)); return list(armed), [v.get("why") for v in N._RELAY.values()]
a, w = relay(False); check("[10] control: armed without firewalld", "ARM" in a, (a, w))
a, w = relay(True); check("[10] not armed with it, and it says why", "ARM" not in a and any("firewalld" in (x or "") for x in w), (a, w))

print("[11] the panel")
os.environ.setdefault("SWG_PANEL_WEB", ROOT)
P = load("panel_fw", os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server"), PANEL_PLANTS)
def issues(fe, **kw):
    try:
        return [i for i in P._node_issues({}, {"fw_err": fe} if fe is not None else {}, **kw) if "firewalld" in i["error_key"]]
    except Exception as e:
        return "RAISED " + repr(e)
per = {k: issues({"k": k, "why": "zone public is not saved"}) for k in ("old", "host", "held", "refused")}
check("[11] one line per code, each its own", all(len(v) == 1 for v in per.values()) and len({v[0]["error_key"] for v in per.values()}) == 4, per)
ru = open(os.path.join(ROOT, "js/lang/ru.js"), encoding="utf-8").read()
check("[11] every line has its Russian", not [v[0]["error_key"] for v in per.values() if isinstance(v, list) and v and json.dumps(v[0]["error_key"], ensure_ascii=False) + ":" not in ru])
check("[11] nothing while the server is being worked on", not any(issues({"k": k, "why": "x"}, work={"kind": "update"}) for k in ("old", "held")), "")
bad = [issues(b) for b in ("x", [], 5, {}, {"k": "zz"}, {"k": None, "why": {}})]
check("[11] a malformed report is no report", all(b == [] for b in bad), bad)
check("[11] no report, no line", issues(None) == [])

print("[12] uninstall")
fresh(); look(); s = state(); s["running"]["zones"]["public"]["ports"].append("9999/tcp"); s["running"]["pol"]["own"] = [["source", "10.1.0.0/16"]]; st(log=[], reloads=0, **{k: s[k] for k in ("running",)})
U = planted(open(os.path.join(ROOT, "uninstall.sh"), encoding="utf-8").read(), UN_PLANTS)
m = re.search(r"  # firewalld's policy for the devices' way out.*?\n  fi\n", U, re.S); assert m, "uninstall block not found"
sh = ("DRYRUN=false\nrun(){ \"$@\"; }\nrmrf(){ rm -rf \"$@\"; }\nFW_POLICY_FILE=%s\nset -eu -o pipefail\nf(){ local l\n%s}\nf\n" % (os.path.join(POLDIR, "swg-fwd.xml"), m.group(0)))
r = subprocess.run(["bash", "-c", sh], capture_output=True, text=True, env={"PATH": BIN + ":" + os.environ["PATH"]}); s = state()
check("[12] it runs", r.returncode == 0, r.stderr)
check("[12] our rules are out of the running firewall, the file is gone", s["running"]["pol"].get("swg-fwd") == [] and not xml(), s["running"]["pol"])
check("[12] no reload: the owner's unsaved port and policy stay", s["reloads"] == 0 and "9999/tcp" in s["running"]["zones"]["public"]["ports"] and s["running"]["pol"].get("own"), s)
check("[12] a box an earlier uninstall left it on is still offered the clean-up", '_has_leftovers(){ [ -e "$FW_POLICY_FILE" ]' in U)

subprocess.run(["rm", "-rf", TMP])
print()
if PLANT:
    tag = {**NODE_PLANTS, **PANEL_PLANTS, **UN_PLANTS}[PLANT][2]
    ok = any(f.startswith(tag) for f in FAILS)
    print(("PERTURB OK (%s) — %d check(s) went red" % (PLANT, len(FAILS))) if ok else "PERTURB FAILED — %s did not go red: %s" % (tag, FAILS))
    sys.exit(0 if ok else 1)
print("ALL PASS" if not FAILS else "%d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)