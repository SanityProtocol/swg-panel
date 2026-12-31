#!/usr/bin/env python3
"""Self-test for THE WAY BACK on an exit node — swg-noded `_exit_back` and what `reconcile_cascade` does around it.

A node others exit through sends every packet for a client subnet S down S's leg, and refuses one that came OVER that leg for S: the
entry node routed it here instead of delivering it, and sent back it bounced between the two until its TTL ran out (measured on two
real nodes, .campaign/rigs/device-access-p0-cascade.sh: 3 pings forwarded 96 times). Up to 1.8.13 that was two `ip rule`s a subnet
inside the band; every packet read them all. Now: one rule a leg (its table holds the refusals) and one for all routes, before the band.

The kernel here is a model that ROUTES: after every single command it is asked where three packets go, so the order of the commands is
what is tested, not only where they end.
  [1] a fresh exit: legs + 1 rules whatever the subnets, nothing in the band, a second pass writes nothing and forks two route reads
  [2] a node of 1.8.13 with its pairs, its own forwarded clients beside them: changed over in place — no answer lost, no packet sent
      back, the own clients' rule never away; the same when the exit's table number is also one of the node's own
  [3] S' → S arrives by S's leg wherever the table numbers fall
  [4] a leg comes or goes: the others keep their numbers and their rules
  [5] a failover pair: the member that returns by link only has the refusal and no route; a change-over is one replace
  [6] a leg that is down has its refusal and no route, and nothing drifts; two legs for one S: the lower table that is up
  [7] the new form cannot go in: the old pairs stay and answer
  [8] nobody exits here any more: all of it goes; nobody ever did: no command at all
  [9] a rule of the owner's own at our numbers stays: the kernel puts one that is added without a number right there · a link that is
      away for a moment ("[detached]") · one of ours that stands there twice
  [10] an exit node's rp_filter and forwarding are put right although the band itself never drifts

Hermetic: `run()` is the model; the rest of `reconcile_cascade` is stopped at its iptables step.
Run: python3 tests/cascade_reflect_backstop_selftest.py            (0 = pass)
     --plant <name>   one fault in the shipped code; expects RED:
        backwards the routes before the refusals · blind the old pairs go although the new form does not stand ·
        blindfix …after any other repair of the band · renumber a leg's
        number by its place in the list · linkonly a `to: false` record gets a route · down a withheld route is wanted ·
        rebuild an old pair rebuilds the band · nosysctl forwarding only when the band drifts · perleg one route read a leg ·
        leftover the common rule stays when nobody exits · bynumber the owner's rule at 6996 is taken for ours · detached, detachedread
        a rule whose link is away is not known again · twice a second rule of ours stays
"""
import importlib.machinery, importlib.util, ipaddress, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NODED = os.environ.get("SWG_NODED") or os.path.join(HERE, "..", "swg-noded")
PLANTS = {
    "backwards": ("    for a in todo:\n        run(a)\n", "    for a in todo[::-1]:\n        run(a)\n"),
    "blind": ("        if _backed:\n            return sig\n", "        if True:\n            return sig\n"),
    "blindfix": ("        _fixed = _live() == want_sig", "        _fixed = _cascade_live_sig(_ltables) == want_sig"),
    "renumber": ("    legs, odd, one = _back_live()\n    if not exit_ and",
                 "    legs, odd, one = _back_live()\n    legs = {d: BACK_STOP_RT + i for i, d in enumerate(sorted({e['via_iface'] for e in exit_}))}\n    if not exit_ and"),
    "linkonly": ('if e.get("to") is not False and not e.get("_noroute"):   # withheld', 'if not e.get("_noroute"):   # withheld'),
    "down": ('if e.get("to") is not False and not e.get("_noroute"):   # withheld', 'if e.get("to") is not False:   # withheld'),
    "rebuild": (" or _ox(m) for m in _miss + _xtra)", " for m in _miss + _xtra)"),
    "nosysctl": ("    if (_drift or _bwrote) and (fwd", "    if _drift and (fwd"),
    "perleg": ("    return back, stop\n", "    for _n in {n for n, _S in stop}:\n        run([\"ip\", \"route\", \"show\", \"table\", str(_n)])\n    return back, stop\n"),
    "bynumber": ('re.search(r"from all iif \\S+(?: \\[detached\\])? lookup 7[4-9]\\d\\d\\s*$", line) or (', 'True or ('),
    "detached": ('m = re.fullmatch(r"\\s*from all iif (\\S+)(?: \\[detached\\])? lookup', 'm = re.fullmatch(r"\\s*from all iif (\\S+) lookup'),
    "detachedread": ('from all iif \\S+(?: \\[detached\\])? lookup 7[4-9]', 'from all iif \\S+ lookup 7[4-9]'),
    "twice": ('    todo += [["ip", "rule", "del"] + w for w in odd]\n', ''),
    "leftover": ("    if one and not exit_:\n", "    if False:\n"),
}
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else None
if PLANT:
    a, b = PLANTS[PLANT]
    src = open(NODED, encoding="utf-8").read()
    assert src.count(a) == 1, "plant anchor not unique/absent — this run would measure nothing: " + PLANT
    NODED = os.path.join(tempfile.mkdtemp(prefix="wayback-"), "swg-noded")
    open(NODED, "w", encoding="utf-8").write(src.replace(a, b))

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:600]) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)

os.environ.update(SWG_NO_REEXEC="1")
sys.dont_write_bytecode = True
_l = importlib.machinery.SourceFileLoader("swgnoded", NODED)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgnoded", _l))
try:
    _l.exec_module(N)
except SystemExit:
    pass
CP = N.subprocess.CompletedProcess


class Kernel:
    """Rules by priority, those of one priority in the order they were added; routes by table. It answers what the node asks and
    ROUTES a packet: rules in order, the longest prefix of the table each leads to, the next rule when that has none."""

    def __init__(self, rules=(), tables=None, refuse=None):
        self.rules = [dict(r) for r in rules]
        self.t = {k: dict(v) for k, v in (tables or {}).items()}
        self.writes, self.shows, self.refuse, self.watch, self.away = [], 0, refuse, None, ()

    @staticmethod
    def parse(a):
        r, i = {"pri": None, "from": None, "to": None, "iif": None, "mark": None, "act": None}, 0
        while i < len(a):
            if a[i] == "prohibit":
                r["act"] = "prohibit"; i += 1; continue
            k = {"priority": "pri", "pref": "pri", "from": "from", "to": "to", "iif": "iif", "fwmark": "mark", "lookup": "act"}[a[i]]
            r[k] = int(a[i + 1]) if k == "pri" else a[i + 1]; i += 2
        return r

    def line(self, r):
        s = "%d:\tfrom %s" % (r["pri"], r["from"] or "all")
        for k, w in (("to", "to"), ("mark", "fwmark"), ("iif", "iif")):
            if r[k]:
                s += " %s %s" % (w, hex(int(r[k], 0)) if k == "mark" else r[k]) + (" [detached]" if k == "iif" and r[k] in self.away else "")
        return s + (" prohibit" if r["act"] == "prohibit" else " lookup %s" % r["act"])

    def __call__(self, a, input_text=None, timeout=20):
        a = [x for x in a if x != "-4"]
        if a[:3] == ["ip", "rule", "show"]:
            return CP(a, 0, "0:\tfrom all lookup local\n" + "".join(self.line(r) + "\n" for r in self.rules) + "32766:\tfrom all lookup main\n", "")
        if a[:4] == ["ip", "route", "show", "table"]:
            self.shows += 1
            if a[4] == "all":
                return CP(a, 0, "".join("prohibit %s table %s \n" % (p, t) for t, rs in sorted(self.t.items()) for p, d in rs.items() if d == "prohibit"), "")
            return CP(a, 0, "".join("prohibit %s \n" % p if d == "prohibit" else "%s dev %s scope link \n" % (p, d)
                                    for p, d in self.t.get(a[4], {}).items()), "")
        if a[0] != "ip" or a[1] not in ("rule", "route"):
            return CP(a, 0, "", "")
        self.writes.append(a[1:])
        rc = 2 if self.refuse and self.refuse(a) else self.write(a)
        if self.watch:
            self.watch(a)
        return CP(a, rc, "", "" if rc == 0 else "RTNETLINK answers: no")

    def write(self, a):
        if a[:3] == ["ip", "rule", "add"]:
            r = self.parse(a[3:])
            if r in self.rules:
                return 2
            self.rules.insert(max([k + 1 for k, q in enumerate(self.rules) if q["pri"] <= r["pri"]] or [0]), r)
            return 0
        if a[:3] == ["ip", "rule", "del"]:
            w = {k: v for k, v in self.parse(a[3:]).items() if v is not None}
            for k, r in enumerate(self.rules):
                if all(r[x] == v for x, v in w.items()):
                    del self.rules[k]
                    return 0
            return 2
        t = self.t.setdefault(a[a.index("table") + 1], {})
        if a[2] == "flush":
            t.clear()
            return 0
        p = a[4] if a[3] == "prohibit" else a[3]
        d = "prohibit" if a[3] == "prohibit" else a[a.index("dev") + 1]
        if a[2] == "replace":
            t[p] = d
        elif t.get(p) == d:
            del t[p]
        else:
            return 2
        return 0

    def route(self, dst, src="93.184.216.34", iif="eth0"):
        inn = lambda ip, p: p in (None, "all") or ipaddress.ip_address(ip) in ipaddress.ip_network("0.0.0.0/0" if p == "default" else p)
        for r in self.rules:
            if r["mark"] or not inn(dst, r["to"]) or not inn(src, r["from"]) or r["iif"] not in (None, iif):
                continue
            if r["act"] == "prohibit":
                return "refused"
            hit = [p for p in self.t.get(r["act"], {}) if inn(dst, p)]
            if hit:
                d = self.t[r["act"]][max(hit, key=lambda p: -1 if p == "default" else ipaddress.ip_network(p).prefixlen)]
                return "refused" if d == "prohibit" else d
        return "main"


class Stop(Exception):
    pass
def _stop(*a, **k):
    raise Stop()
SYS, UP, LOCAL = [], {}, []
for name, fn in (("_apply_routing_reset", lambda *a, **k: None), ("_panel_list_refresh", lambda *a, **k: None),
                 ("_rp_filter_val", lambda *a, **k: 2), ("_rp_effective", lambda *a, **k: 2), ("_detect_wan", lambda *a, **k: "eth0"),
                 ("_sysctl_ensure", lambda k, v, **kw: SYS.append(k) or 2), ("_ensure_fwd_iptables", _stop), ("log", lambda *a, **k: None),
                 ("_cascade_local_routes", lambda *a, **k: list(LOCAL)), ("_dev_link_state", lambda d, *a, **k: UP.get(d, "up")), ("_dev_is_ether", lambda *a, **k: False)):
    setattr(N, name, fn)


def ex(S, leg, T, **k):
    return dict({"subnet": S, "via_iface": leg, "table": T}, **k)


def go(K, exits, forward=()):
    """One pass on kernel K → how many commands it wrote."""
    N.run, K.writes, K.shows = K, [], 0
    del SYS[:]
    try:
        N.reconcile_cascade({"interfaces": {}}, {"forward": list(forward), "exit": [dict(e) for e in exits], "devexit": []}, None, "", nets=())
    except Stop:
        pass
    return len(K.writes)


def old(exits, own=()):
    """The kernel of a 1.8.13 node: each exit's pair at its table's number, the node's own `from S'` rules beside them."""
    K = Kernel()
    for e in sorted(list(exits) + list(own), key=lambda e: e["table"]):
        T = str(e["table"])
        for c in ([["ip", "route", "replace", "default", "dev", e["via_iface"], "table", T], ["ip", "rule", "add", "from", e["subnet"], "lookup", T, "priority", T],
                   ["ip", "rule", "add", "fwmark", str(N._up_mark(e["table"])), "lookup", T, "priority", str(N._up_mark(e["table"]))]]
                  if e in own else
                  [["ip", "route", "replace", e["subnet"], "dev", e["via_iface"], "table", T],
                   ["ip", "rule", "add", "iif", e["via_iface"], "to", e["subnet"], "prohibit", "priority", T], ["ip", "rule", "add", "to", e["subnet"], "lookup", T, "priority", T]]):
            K.write(c)
    return K


STOP, COMMON, RT = N.BACK_STOP_PRI, N.BACK_PRI, str(N.BACK_RT)
host = lambda S, n=9: str(ipaddress.ip_network(S)[n])
at = lambda K, p: [r for r in K.rules if r["pri"] == p]
nums = lambda K: {r["iif"]: r["act"] for r in at(K, STOP)}


def answers(K, exits):
    """Every subnet's three packets → [] or what is wrong."""
    bad = []
    for e in exits:
        S, leg = e["subnet"], e["via_iface"]
        if K.route(host(S)) != leg:
            bad.append("an answer to %s goes to %s" % (S, K.route(host(S))))
        if K.route(host(S), host(S, 5), leg) != "refused":
            bad.append("a packet of %s from its own leg goes to %s" % (S, K.route(host(S), host(S, 5), leg)))
    return bad


A = [ex("10.%d.0.0/24" % (60 + k), "swg_a" if k % 2 else "swg_b", 7000 + k % 3) for k in range(8)]
print("\n[1] a fresh exit")
K, back = Kernel(), []
K.watch = lambda a: back.extend(w for w in answers(K, A) if "from its own leg" in w and not w.endswith("goes to main"))
go(K, A)
check("nothing is sent back at any single command", not back, back[:3])
K.watch = None
check("two rules for the two legs and one for all, for eight subnets", (len(at(K, STOP)), len(at(K, COMMON)), len(K.rules)) == (2, 1, 3), [K.line(r) for r in K.rules])
check("every answer goes down its leg, every reflection is refused", not answers(K, A), answers(K, A))
check("…and from another leg S is reached", K.route(host(A[0]["subnet"]), host(A[1]["subnet"]), "swg_a") == "swg_b")
check("what is no client subnet goes on to the next rule", K.route("1.1.1.1") == "main")
check("the second pass writes nothing", go(K, A) == 0, K.writes)
many = [ex("10.%d.%d.0/24" % (70 + k // 200, k % 200), "swg_%d" % (k % 12), 7000) for k in range(300)]
K = Kernel()
go(K, many); n = go(K, many)
check("300 subnets over 12 legs: 13 rules", len(K.rules) == 13, len(K.rules))
check("…a quiet pass writes nothing and reads two tables", (n, K.shows) == (0, 2), (n, K.shows))

print("\n[2] a node of 1.8.13 changes over in place")
OWN = [ex("10.9.0.0/24", "swg_x", 7001)]
for what, own in (("its own clients on a table of their own", [ex("10.9.0.0/24", "swg_x", 7005)]), ("…on the very number an exit has", OWN)):
    K = old(A, own)
    check(what + ": the model of 1.8.13 answers right", not answers(K, A), answers(K, A))
    wrong = []
    def watch(a):
        wrong.extend("%s, after %s" % (w, " ".join(a[1:])) for w in answers(K, A))
        if K.route("1.1.1.1", "10.9.0.5", "wg0") != "swg_x":
            wrong.append("the own clients leave by %s, after %s" % (K.route("1.1.1.1", "10.9.0.5", "wg0"), " ".join(a[1:])))
    K.watch = watch
    go(K, A, own)
    check(what + ": nothing lost, sent back or let out at any single command", not wrong, wrong[:4])
    check("…nothing of the old form left", not [r for r in K.rules if r["to"]] and not any(d.startswith("10.6") for T, t in K.t.items() if 7000 <= int(T) <= 7099 for d in t),
          [K.line(r) for r in K.rules])
    K.watch = None
    check("…and the next pass writes nothing", go(K, A, own) == 0, K.writes)

print("\n[3] the node's own client to a client behind another node")
for T in (7000, 7050):
    K = Kernel()
    go(K, [ex("10.8.0.0/24", "swg_a", 7020)], [ex("10.9.0.0/24", "swg_x", T)])
    check("own table %d, theirs 7020: down their leg" % T, K.route("10.8.0.7", "10.9.0.5", "wg0") == "swg_a", K.route("10.8.0.7", "10.9.0.5", "wg0"))
    check("…its internet by its own way", K.route("1.1.1.1", "10.9.0.5", "wg0") == "swg_x")

print("\n[4] a leg comes, a leg goes")
two = [ex("10.61.0.0/24", "swg_b", 7000), ex("10.62.0.0/24", "swg_d", 7000)]
K = Kernel()
go(K, two); was = nums(K)
wrong = []
K.watch = lambda a: wrong.extend(answers(K, two))
three = two + [ex("10.63.0.0/24", "swg_a", 7000), ex("10.64.0.0/24", "swg_c", 7000)]
go(K, three)
check("the two that were there keep their numbers", {d: nums(K).get(d) for d in was} == was and len(nums(K)) == 4, (was, nums(K)))
check("…and never stopped working", not wrong, wrong[:3])
K.watch = None
check("the new ones work", not answers(K, three), answers(K, three))
go(K, two[1:])
check("three go: their rules, routes and refusals too", nums(K) == {"swg_d": was["swg_d"]} and list(K.t[RT]) == ["10.62.0.0/24"]
      and sum(d == "prohibit" for t in K.t.values() for d in t.values()) == 1, (nums(K), K.t))
check("…quiet after it", go(K, two[1:]) == 0, K.writes)

print("\n[5] a failover pair")
S = "10.8.0.0/24"
pair = lambda a: [ex(S, "swg_a", 7000, ret=5, to=a), ex(S, "swg_b", 7000, ret=7, to=not a)]
N._rbl_ok = lambda: True
K = Kernel()
go(K, pair(True))
check("both refuse, one has the route", (K.route(host(S)), K.route(host(S), host(S, 5), "swg_a"), K.route(host(S), host(S, 5), "swg_b")) == ("swg_a", "refused", "refused"))
go(K, pair(False))
check("the change-over is one replace", [w for w in K.writes if "10.8.0.0/24" in w] == [["route", "replace", S, "dev", "swg_b", "table", RT]], K.writes)

print("\n[6] a leg that is down; two legs for one subnet")
UP["swg_a"] = "down"
K = Kernel()
go(K, [ex(S, "swg_a", 7000), ex("10.61.0.0/24", "swg_b", 7001)])
check("its refusal stands, its route does not", K.route(host(S), host(S, 5), "swg_a") == "refused" and S not in K.t[RT], K.t)
check("…and nothing drifts", go(K, [ex(S, "swg_a", 7000), ex("10.61.0.0/24", "swg_b", 7001)]) == 0, K.writes)
dup = [ex(S, "swg_b", 7009), ex(S, "swg_a", 7000)]
go(K, dup)
check("two legs for one subnet: the one that is up", K.route(host(S)) == "swg_b", K.t)
UP.clear()
go(K, dup)
check("…both up: the lower table's", K.route(host(S)) == "swg_a", K.t)
check("…and quiet", go(K, dup) == 0, K.writes)

print("\n[7] the new form cannot go in")
K = old(A, OWN)
K.refuse = lambda a: a[:3] == ["ip", "rule", "add"] and a[-1] in (str(STOP), str(COMMON))
wrong, LOCAL[:] = [], [("172.17.0.0/16", "docker0")]            # …and the band has something else to put right
K.watch = lambda a: wrong.extend(answers(K, A))
go(K, A, OWN); go(K, A, OWN)
check("the band's own repair goes in", K.t["7001"].get("172.17.0.0/16") == "docker0", K.t)
check("the old pairs stay and answer", not answers(K, A) and not wrong and len([r for r in K.rules if r["to"]]) == 16, (wrong[:2], len(K.rules)))
K.refuse = None
go(K, A, OWN)
check("…until it can", not answers(K, A) and not wrong and not [r for r in K.rules if r["to"]], wrong[:2])

print("\n[8] nobody exits here")
back = []
K.watch = lambda a: back.extend(w for w in answers(K, A) if "from its own leg" in w and not w.endswith("goes to main"))
go(K, [], OWN)
check("nothing is sent back while it goes", not back, back[:3])
check("no rule and no route of it left", not at(K, STOP) and not at(K, COMMON) and not K.t[RT] and not [d for t in K.t.values() for d in t.values() if d == "prohibit"], K.t)
check("…the own clients untouched", K.route("1.1.1.1", "10.9.0.5", "wg0") == "swg_x")
K = Kernel()
check("a node nobody ever exited through: no command, no read", (go(K, []), K.shows) == (0, 0), (K.writes, K.shows))

print("\n[9] the owner's own rules at our numbers; a link away; one of ours twice")
K = Kernel()
for n, p in enumerate((N.RBL_PRI, STOP, COMMON)):
    K.write(["ip", "rule", "add", "from", "203.0.113.%d" % n, "lookup", "77", "priority", str(p)])
theirs = [r for r in K.rules]
go(K, A)
check("they stay while others exit here", [r for r in K.rules if r in theirs] == theirs and len(K.rules) == 6 and not answers(K, A), [K.line(r) for r in K.rules])
check("…and nothing is written about them", go(K, A) == 0, K.writes)
K.away = ("swg_a",)
check("a link that is away for a moment: its rule is known again", go(K, A) == 0, K.writes)
K.write(["ip", "rule", "add", "iif", "swg_a", "lookup", "7444", "priority", str(STOP)])
go(K, A)
check("one of ours that stands there twice: the second goes", len(K.rules) == 6 and not answers(K, A), [K.line(r) for r in K.rules])
K.away = ()
go(K, [])
check("…and when nobody exits here any more, theirs are left", K.rules == theirs, [K.line(r) for r in K.rules])

print("\n[10] what an exit node needs beside the rules")
K = Kernel()
go(K, A)
check("forwarding and the loose reverse-path check are put right", "net.ipv4.ip_forward" in SYS and any("swg_a.rp_filter" in s for s in SYS), SYS)
go(K, A)
check("…and not on a quiet pass", not SYS, SYS)

print("\n" + ("ALL PASS" if not FAILS else "FAILED: " + ", ".join(FAILS)))
sys.exit(1 if FAILS else 0)
