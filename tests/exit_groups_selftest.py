#!/usr/bin/env python3
"""Self-test for EXIT GROUPS, the node's half (1.8.14 card 11; docs/EXIT-GROUPS-1814-DESIGN.md).

A group is a list of nodes the owner put together. On an entry node it is one table whose default goes down the mesh leg of the
member that carries now; the node alone decides who that is, from probes that go the way the traffic goes.

Node (the real reconcile_cascade and judge; `run()` answered by a fake kernel, probes by a script; no network, no root):
  [1] the first member carries; «block» puts the kill switch's `prohibit` under the leg; every member's leg is accepted and
      clamped beforehand; settles
  [2] the judge's clock: dead after 30 s of misses over 3 rounds, not before; back after 5 minutes of answers, not before
  [3] one silent address is not a miss: only a round in which every target is silent counts
  [4] a move is a routing pass's, at once: it wakes the main loop, and changes one route — no rule, no flush — and settles
  [5] nobody works: «block» leaves the prohibit alone, «own» leaves nothing and forgets the un-NATed connections, and on the way
      back the NATed ones, asked again while some are refused; the first to answer twice carries at once
  [6] this node's own internet out: nothing moves for 5 minutes, and misses before it do not count; after that the members are out,
      by a guess: back with the second answer
  [7] a restart keeps the member the kernel has, until every member had two rounds
  [8] a leg that is down: its route is withheld, the prohibit stays; one that is gone is a member that does not work, and one that
      never answered carries only when nobody else does
  [9] a table that gets another number keeps its carrier; a group taken off the plan leaves nothing behind
  [10] a plan without groups: not one command, report key or signature more
  [11] malformed groups are dropped (a device name reaches argv)
  [12] the lock is free while a probe is out
  [13] the relay's segment size: the smallest over the members
  [19] nobody works, «own», on a node whose default list ends in another node or group: the traffic goes there, unasked, and is held
       where that way is gone; never back where it came from; a restart and a reboot too
  [18] fastest: a clearly better link carries after 10 minutes in a row, half an hour apart; loss weighs more than delay; a dead
       carrier is left for the best at once; an unmeasured link is not compared
  [17] spread: one look-up deals the devices over the members, evenly; only a dead member's devices move; every member has a table
       of its own, behind it the group's, and the relay's marks a rule; private addresses stay out; refused, lost or left behind it
       is «in order»; a restart keeps who was out; it goes before the rules its marks need, and another group's stays

Run: python3 tests/exit_groups_selftest.py   (0 = pass)
     --perturb-<name> plants one regression (PLANTS below), RED.
"""
import importlib.machinery, importlib.util, json, os, re, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
NODED = os.environ.get("SWG_NODED") or os.path.join(HERE, "..", "swg-noded")

# (anchor, replacement) — each must match exactly once, or the run would FALSE-PASS
PLANTS = {
    "--perturb-order": ('else next(iter(live), "")', 'else next(iter(reversed(live)), "")'),
    "--perturb-soon": ('st["fails"] >= GRP_DEAD_ROUNDS and now - st["fail_since"] >= GRP_DEAD_AFTER_S', 'st["fails"] >= GRP_DEAD_ROUNDS'),
    "--perturb-rounds": ('st["fails"] >= GRP_DEAD_ROUNDS and ', ''),
    "--perturb-backsoon": ('now - st["ok_since"] >= GRP_ALIVE_AFTER_S', 'now - st["ok_since"] >= 0'),
    "--perturb-oneaddress": ('        if ok is not False:\n            return ok\n    return _exit_reach(dev, GRP_REACH_TARGETS)', '        return ok\n    return _exit_reach(dev, GRP_REACH_TARGETS)'),
    "--perturb-nolink": ('    if _dev_link_state(dev) != "up":\n        return False\n    if not full:', '    if not full:'),
    "--perturb-unseen": ('    return [m for m in ms if sts[m]["seen"]] or ms', '    return ms'),
    "--perturb-guess": ('st["guess"] and st["oks"] >= 2 or ', ''),
    "--perturb-restartguess": ('update(dead=True, guess=True)', 'update(dead=True)'),
    "--perturb-confirmed": ('            st["guess"] = st["guess"] and guess\n', ''),
    "--perturb-noguard": ('    return g["none"] == "block" or bool(g["own"])', '    return bool(g["own"])'),
    "--perturb-legs": ('**({"legs": _gdevs} if _gdevs else {}))', ')'),
    "--perturb-ownout": ('    excused = mute and now - _GRP["mute"] < GRP_OWN_OUT_S', '    excused = False'),
    "--perturb-ownoutever": ('    excused = mute and now - _GRP["mute"] < GRP_OWN_OUT_S', '    excused = mute'),
    "--perturb-ownoutcounts": ('.update(fails=0, fail_since=None)', '.update()'),
    "--perturb-restart": ('    if any(s["rounds"] < 2 for s in sts.values()):\n        return cur if cur in ids else next(iter(_grp_working(g)), "")\n', ''),
    "--perturb-kernel": ('    cur = next((i for i, d in g["m"] if d == at), None)', '    cur = None'),
    "--perturb-nopass": ('[["grp", sorted(_GRP["pick"].items()), sorted(_GRP["live"].items()), ', '[["grp", '),
    "--perturb-nowake": ('            _WAKE.set()\n', '            pass\n'),
    "--perturb-forget": ('                _GRP["owed"][T] = (not was, 0)\n', '                pass\n'),
    "--perturb-next": ('        _gnow.update(_gnext)\n', '        pass\n'),
    "--perturb-nextshut": ('    g = _grp_end(g, groups)\n    return g["none"]', '    return g["none"]'),
    "--perturb-nextasked": ('    if not ids or g["mode"] == "fixed": ', '    if not ids: '),
    "--perturb-nextforget": ('bool(now[T] or now.get(g["next"]))', 'bool(now[T])'),
    "--perturb-nextrule": ('        _gts = sorted({int(e["table"]) for e in fwd + smart_exit + arr_exit} & set(_GRP["want"]))', '        _gts = sorted(set(_GRP["want"]))'),
    "--perturb-nextback": ('| ({_gnext[T]} if T in _gnext else set())', '| set()'),
    "--perturb-nextown": ('for T, g in ((T, _grp_end(g, _GRP["want"])) for T, g in _GRP["want"].items()) if', 'for T, g in _GRP["want"].items() if'),
    "--perturb-nextstep": ('out[g["next"]] is g or out[g["next"]]["next"]', 'False'),
    "--perturb-nextmss": (' + (_GRP["want"].get(g.get("next")) or {}).get("m", [])', ''),
    "--perturb-nextsaid": (' and g["mode"] != "fixed" and T not in idle}', ' and T not in idle}'),
    "--perturb-forgetback": ('_GRP["owed"][T] = (not was, 0)', '_GRP["owed"].update({T: (False, 0)} if was else {})'),
    "--perturb-forgetonce": ('if done or n >= 12 else', 'if True else'),
    "--perturb-first": ('            if sts[m]["oks"] >= 2:', '            if False:'),
    "--perturb-renumber": ('pick[g["id"]] if g["id"] in pick else _grp_before(T, g)', '_grp_before(T, g)'),
    "--perturb-own": ('_noroute=not d or _withheld(d))', '_noroute=_withheld(d or e["via_iface"]))'),
    "--perturb-ownpass": ('            if own:\n                return dict(e, via_iface=own["dev"]', '            if False:\n                return dict(e, via_iface=own["dev"]'),
    "--perturb-ownks": ('e.get("table") == g["own"] and e.get("killswitch") for', 'False for'),
    "--perturb-bootguess": ('    elif cur is None and not set(uses) & set(_KS["shut"]):', '    elif cur is None:'),
    "--perturb-restartmiss": ('["seen"] = i == cur or any(', '["seen"] = False and any('),
    "--perturb-ownsocks": ('(_dxs if _via else devexit) + _gs5x', '(_dxs if _via else devexit)'),
    "--perturb-owndialin": ('_cut = _dialin_cut(fwd + smart_exit + arr_exit,', '_cut = _dialin_cut([e for e in fwd + smart_exit + arr_exit if e["table"] not in _GRP["want"]],'),
    "--perturb-arrguard": ('arr_e = [dict(e, legs=_glegs[e["table"]]) if e.get("table") in _glegs else e for e in arr_e]', 'arr_e = list(arr_e)'),
    "--perturb-even": ('        left, i = list(ms), b\n', '        left, i = list(ms), b * len(ms) // 256\n'),
    "--perturb-stay": ('        left, i = list(ms), b\n', '        left, i = list(live), b\n'),
    "--perturb-standin": ('            i, k = divmod(i, len(left))\n', '            i, k = 0, i % len(left)\n'),
    "--perturb-members": ('                smart_exit = smart_exit + [{"table": g["mt"][m]', '                [{"table": g["mt"][m]'),
    "--perturb-legseen": ('        _ROUTED["pending"] = {d: v for d, v in _lst.items() if d}   # …and the legs just judged\n', ''),
    "--perturb-relayrule": ('            run(["ip", "rule", "add"] + _up_rule(_grp_mark(_t), _t))\n', '            pass\n'),
    "--perturb-dealrule": ('            run(["ip", "rule", "add"] + _up_rule(_grp_dealt(_t, _mt), _mt))\n', '            pass\n'),
    "--perturb-behind": ('            run(["ip", "rule", "add"] + _fr(_grp_dealt(_t), _t))\n', '            pass\n'),
    "--perturb-signed": ('    for T in groups:                                   #', '    for T in ():                                   #'),
    "--perturb-signeddeal": ('    for T, mt in deals:                                #', '    for T, mt in ():                                #'),
    "--perturb-byplace": ('                run(["ip", "rule", "del"] + _up_rule(m[2], m[3])) ', '                run(["ip", "rule", "del", "pref", m[2]]) '),
    "--perturb-private": ('         "    ip daddr { %s, 127.0.0.0/8, 224.0.0.0/3 } return" % ", ".join(EXIT_PRIVATE_CUT),\n', ''),
    "--perturb-namedmaps": ('"    meta mark vmap @bymark"', '"    meta mark vmap { %s }" % ", ".join(by_mark)'),
    "--perturb-refused": ('nft rc %d" % r.returncode)\n            text = ""\n', 'nft rc %d" % r.returncode)\n            return\n'),
    "--perturb-lost": ('text == _GRP["look"] and there and run(', 'text == _GRP["look"] and False and run('),
    "--perturb-lookfirst": ('or any(T not in _glive for T in _GRP["dealt"]):', 'or False:'),
    "--perturb-lookothers": ('        _grp_look({T: _glive[T] for T in _GRP["dealt"] if T in _glive})\n', '        _grp_look({})\n'),
    "--perturb-leftover": ('    if (_GRP["look"] is None and not _glive) or ', '    if '),
    "--perturb-restartout": ('        out = [i for d, i in mine.items() if d not in had]\n', '        pass\n'),
    "--perturb-restartnobody": ('            out = ids\n', '            pass\n'),
    "--perturb-restartfollow": ('        if x["next"] == T and not at:\n', '        if False:\n'),
    "--perturb-restartdead": ('                at, uses = d, uses + [t]\n', '                at = d\n'),
    "--perturb-standby": ('and g["mode"] != "fixed" and T not in idle}', 'and g["mode"] != "fixed"}'),
    "--perturb-standbyused": (' if all(by) and T not in _GRP["used"]}', ' if all(by)}'),
    "--perturb-standbynow": (' if all(by) and T not in _GRP["used"]}', ' if T not in _GRP["used"]}'),
    "--perturb-restartalways": ('    if _GRP["look"] is not None:                             # not this', '    if False:                             # not this'),
    "--perturb-inplacemark": ('len(m) == 4 and m[:2] == ["R", "fwmark"]', 'False'),
    "--perturb-inplaceblock": ('m[0] == "T" and m[2:] == ["prohibit", "", ""]', 'False'),
    "--perturb-relaymark": ('            e["up"] = _grp_mark(e["up_table"])\n', '            pass\n'),
    "--perturb-relayguard": ('            if not any("fwmark %#x/0xffffff00 " % T in l for l in rules):', '            if True:'),
    "--perturb-fastflap": ('if now - f["better"].get(m, now) >= GRP_FAST_HOLD_S]', 'if m in f["better"]]'),
    "--perturb-fastanew": ('m: f["better"].get(m, now) for m in live if', 'm: f["better"].get(m, now) for m in live if m in f["better"] or'),
    "--perturb-fastrest": (' < GRP_FAST_REST_S):', ' < 0):'),
    "--perturb-fastloss": ('GRP_FAST_LOSS_MS * 100.0 * lost / sent if sent and lost > 1', 'GRP_FAST_LOSS_MS * 0.0 * lost / sent if sent and lost > 1'),
    "--perturb-fastone": ('if sent and lost > 1 else 0', 'if sent and lost > 0 else 0'),
    "--perturb-fastclear": (' and sc[m] <= sc[cur] - GRP_FAST_MS}', '}'),
    "--perturb-fastratio": ('sc[m] <= sc[cur] * GRP_FAST_RATIO and ', ''),
    "--perturb-fastdead": ('        return best(live)\n', '        return live[0]\n'),
    "--perturb-faststart": ('moved=now if cur else None)', 'moved=now)'),
    "--perturb-fastblind": ('and None not in (sc[m], sc[cur])\n', 'and sc[m] is not None and (sc[cur] is not None or sc.update({cur: 1e9}) is None)\n'),
    "--perturb-mss": ('return min(out) if out else 0', 'return max(out) if out else 0'),
}
PLANT = next((a for a in sys.argv[1:] if a.startswith("--perturb-")), None)
src = open(NODED, encoding="utf-8").read()
if PLANT:
    a, b = PLANTS[PLANT]
    assert src.count(a) == 1, "perturbation anchor (%s) missing or not unique — this run would FALSE-PASS" % PLANT
    src = src.replace(a, b, 1)
_p = os.path.join(tempfile.mkdtemp(prefix="grp-"), "noded.py")
open(_p, "w", encoding="utf-8").write(src)


def _load():
    l = importlib.machinery.SourceFileLoader("swgnoded_grp", _p)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgnoded_grp", l))
    try:
        l.exec_module(m)
    except SystemExit:
        pass
    _r = os.path.join(os.path.dirname(_p), "route")
    open(_r, "w").write("Iface\tDestination\tGateway\tFlags\tRefCnt\tUse\tMetric\tMask\tMTU\tWindow\tIRTT\n")
    clr = m._cascade_local_routes
    m._cascade_local_routes = lambda cfg, _proc=None: clr(cfg, _proc=_r)
    m._detect_wan = lambda *a, **k: "eth0"
    m._sysctl_ensure = lambda *a, **k: 2
    m._rp_filter_val = lambda *a, **k: 2
    m._GRP["thread"] = "the test turns the judge by hand"
    return m


FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:500]) if detail != "" and not cond else ""))
    if not cond:
        FAILS.append(name)


class _R:
    def __init__(s, out="", rc=0):
        s.stdout, s.stderr, s.returncode = out, "", rc


class Kernel:
    """Enough `ip` to settle a pass: `ip route replace` takes the table's default over in one step; a route through a device that
    is not up is refused."""
    def __init__(k, up=("m1", "m2", "m3")):
        k.live, k.rules, k.tables, k.log = set(up), [], {}, []
        k.look, k.refuse = None, False                       # the spread look-up's text as loaded; an nft that refuses it

    def __call__(k, argv, **kw):
        a = [str(x) for x in argv]
        k.log.append(" ".join(a))
        if a[0] == "nft" and "table ip swg_grp" in (kw.get("input_text") or ""):
            k.log[-1] = "load swg_grp"
            if k.refuse:
                return _R("", 1)
            k.look = kw["input_text"]
            return _R()
        if a[0] == "nft" and "swg_grp" in a:
            r = _R("", 0 if k.look else 1)
            r.stderr = "" if k.look else "Error: No such file or directory"
            if a[1] == "delete":
                k.look = None
            elif a[2] == "map" and k.look:
                r.stdout = "elements = { " + ", ".join("%s : 0x%08x" % (b, int(m)) for b, m in re.findall(r"(0\.0\.0\.\d+) : (\d+)", [
                    ln for ln in k.look.splitlines() if ln.startswith("  map %s " % a[-1])][0])) + " }"
            return r
        if a[:3] == ["ip", "rule", "show"]:
            return _R("\n".join("%d:\tfrom %s lookup %d" % (p, x, T) if kind == "from" else "%d:\tfrom all fwmark %#x lookup %d" % (p, x, T)
                                for p, kind, x, T in k.rules).replace("fwmark 0x1", "fwmark 0x1").replace("00 lookup", "00/0xffffff00 lookup") + "\n")
        if a[:3] == ["ip", "rule", "add"]:
            p, T = int(a[a.index("priority") + 1]), int(a[a.index("lookup") + 1])
            k.rules.append((p, "fwmark", int(a[a.index("fwmark") + 1].split("/")[0], 0), T) if "fwmark" in a else (p, "from", a[a.index("from") + 1], T))
            return _R()
        if a[:3] == ["ip", "rule", "del"]:
            w = {x: a[a.index(x) + 1].split("/")[0] for x in ("pref", "priority", "fwmark", "lookup") if x in a}
            hit = [r for r in k.rules if r[0] == int(w.get("pref") or w["priority"]) and ("fwmark" not in w or r[1] == "fwmark" and r[2] == int(w["fwmark"], 0))
                   and ("lookup" not in w or r[3] == int(w["lookup"])) and ("from" not in a or r[1:3] == ("from", a[a.index("from") + 1]))]
            if hit:
                k.rules.remove(hit[0])
            return _R("", 0 if hit else 2)
        if a[:2] == ["ip", "route"] and "table" in a:
            T = a[a.index("table") + 1]
            rt = k.tables.setdefault(T, [])
            if a[2] == "show":
                return _R("".join(r + "\n" for r in rt))
            if a[2] == "flush":
                k.tables.pop(T)
            elif a[2] == "replace" and a[3] == "prohibit":
                ln = " ".join(a[3:a.index("table")])
                rt[:] = [r for r in rt if r != ln and (ln != "prohibit default" or r.split()[0] != "default")] + [ln]
            elif a[2] == "replace":
                dev = a[a.index("dev") + 1]
                if dev not in k.live:
                    return _R("", 2)
                rt[:] = [r for r in rt if r.split()[0] != a[3] and r != "prohibit " + a[3]] + ["%s dev %s scope link" % (a[3], dev)]
            elif a[2] == "del" and a[3] == "prohibit":
                rt[:] = [r for r in rt if r != " ".join(a[3:a.index("table")])]
            elif a[2] == "del":
                rt[:] = [r for r in rt if not (r.split()[0] == a[3] and " dev %s " % a[a.index("dev") + 1] in r)]
            return _R()
        return _R()


S, T, GUARD = "10.17.0.0/24", 7003, None
MS = [{"id": "n1", "dev": "m1"}, {"id": "n2", "dev": "m2"}, {"id": "n3", "dev": "m3"}]


def plan(none="block", ms=MS, t=T, smart=False):
    p = {"groups": [{"table": t, "id": "eu", "mode": "order", "none": none, "m": ms}]}
    ent = {"subnet": S, "via_iface": "m1", "table": t}
    return (p, {"entries": [dict(ent, category="all", action="exit")]}) if smart else (dict(p, forward=[ent]), None)


class Node:
    def __init__(s, kern=None):
        s.N, s.K, s.now, s.ans = _load(), kern or Kernel(), 1000.0, {}
        N = s.N
        N.run = s.K
        N._dev_link_state = lambda d: "up" if d in s.K.live else "down"
        N.time = type("T", (), {"time": staticmethod(lambda: s.now), "monotonic": staticmethod(lambda: s.now), "sleep": staticmethod(lambda x: None),
                                "__getattr__": lambda _s, n: getattr(__import__("time"), n)})()
        s.asked, s.fwd_ipt, s.forgot = [], [], []
        def reach(dev, targets=None, timeout=6):
            s.asked.append((dev, len(targets)))
            if dev != "eth0" and dev not in s.K.live:
                return None                                  # as the real one: no such device to bind to
            a = s.ans.get(dev, True)
            return any(a(h) for h, _p in targets) if callable(a) else a
        N._exit_reach = reach
        ipt = N._ensure_fwd_iptables
        N._ensure_fwd_iptables = lambda *a, **k: s.fwd_ipt.append(k)
        s.held = 0                                           # so many times the kernel refuses to forget all of them
        def forget(subs, back=False):
            s.forgot.append((sorted(subs), back))
            s.held -= 1
            return s.held < 0
        N._grp_forget = forget
        s.p = s.sig = None

    def turn(s):
        """One routing pass, and what the main loop notes beside it."""
        sig = s.N._devexit_sig(s.p[0])
        s.res = s.N.reconcile_cascade({"interfaces": {}}, s.p[0], s.p[1], "")
        s.sig, s.N._ROUTED["judged"] = sig, s.N._ROUTED["pending"]

    def pas(s, p):
        s.K.log, s.p = [], p
        s.turn()
        return s.did()

    def did(s):
        return [x for x in s.K.log if x.startswith(("ip route replace", "ip route del", "ip route flush", "ip rule add", "ip rule del"))]

    def run(s, secs):
        """Time goes on by `secs`, the judge looking once a second; a pass whenever the main loop would make one."""
        for _ in range(int(secs)):
            s.now += 1
            s.N._grp_round(s.now)
            if s.N._devexit_sig(s.p[0]) != s.sig or s.N._routed_devs_moved():
                s.turn()

    def via(s, t=T):
        return s.N._GRP["via"].get(t)

    def table(s, t=T):
        return s.K.tables.get(str(t), [])


leg = lambda d: "default dev %s scope link" % d

print("[1] the first member carries")
n = Node(); GUARD = "prohibit default metric %d" % n.N.DEVEXIT_GUARD_METRIC
n.pas(plan())
check("the table defaults down the first member's leg, the prohibit under it", sorted(n.table()) == sorted([leg("m1"), GUARD]), n.table())
check("the subnet's rule leads there", (T, "from", S, T) in n.K.rules, n.K.rules)
check("…and the relay's own mark", (6893, "fwmark", 6893, T) in n.K.rules, n.K.rules)
check("every member's leg is accepted and clamped beforehand", (n.fwd_ipt[-1:] or [{}])[0].get("legs") == ["m1", "m2", "m3"], n.fwd_ipt)
check("settles: a second pass changes nothing", n.pas(plan()) == [] and not n.res["errors"], (n.K.log, n.res))
o = Node(); o.pas(plan("own"))
check("«own»: no prohibit", o.table() == [leg("m1")], o.table())
r = Node(); r.pas(plan(smart=True))
check("a rule: the table is reached by its mark, no rule for the subnet, the prohibit there",
      (T, "fwmark", T, T) in r.K.rules and not [x for x in r.K.rules if x[1] == "from"] and sorted(r.table()) == sorted([leg("m1"), GUARD]), (r.K.rules, r.table()))
check("…settles too", r.pas(plan(smart=True)) == [], r.K.log)

print("[2] the clock")
n.run(40)
check("all answer: the first goes on carrying", n.via() == "n1", n.via())
n.ans["m1"] = False
t0 = n.now
while n.via() == "n1" and n.now < t0 + 200:
    n.run(1)
check("a dead first member: moved 30 to 65 s after it went silent", 30 <= n.now - t0 <= 65 and n.via() == "n2", (n.now - t0, n.via()))
check("the table followed", leg("m2") in n.table() and leg("m1") not in n.table(), n.table())
n.ans["m1"] = True; t0 = n.now
while n.via() == "n2" and n.now < t0 + 900:
    n.run(1)
check("back 5 minutes after it answers again, not sooner", 300 <= n.now - t0 <= 335 and n.via() == "n1", (n.now - t0, n.via()))
n.ans["m1"] = False; n.run(20); n.ans["m1"] = True; n.run(60)
check("20 s of silence move nobody", n.via() == "n1", n.via())

J, st = n.N._grp_judge, dict(n.N._grp_state("x", "y"))
for t in (100, 105, 110, 125):
    J(st, False, t)
check("four misses in 25 s are not death", not st["dead"], st)
J(st, False, 130)
check("…30 s of them are", st["dead"], st)
s2 = dict(n.N._grp_state("x", "z")); J(s2, False, 100); J(s2, False, 140)
check("two misses far apart are not", not s2["dead"], s2)
n.N._GRP["st"].pop(("x", "y")); n.N._GRP["st"].pop(("x", "z"))

print("[3] one silent address")
n.ans["m1"] = lambda h: h != "9.9.9.9"
n.run(400)
check("an address that never answers costs its member nothing", n.via() == "n1" and not n.N._grp_state("eu", "n1")["dead"] and n.N._grp_state("eu", "n1")["fails"] == 0, n.N._GRP["st"])
check("…a member that answers is asked one address at a time", ("m2", 1) in n.asked, n.asked[-5:])
n.ans["m1"] = True

print("[4] a move")
n.N._WAKE.clear(); n.ans["m1"] = False; n.K.log = []; n.run(70)
check("one route, and nothing else changed", n.did() == ["ip route replace default dev m2 table %d" % T], n.did())
check("…at once: the main loop's wait ends", n.N._WAKE.is_set())
check("the next pass finds nothing to put right", n.pas(plan()) == [], n.K.log)

print("[5] nobody works")
for d in ("m1", "m2", "m3"):
    n.ans[d] = False
n.ans["eth0"] = True
n.run(80)
check("block: the prohibit alone", n.via() == "" and n.table() == [GUARD], (n.via(), n.table()))
check("…and the pass leaves it so", n.pas(plan()) == [] and n.table() == [GUARD], n.K.log)
check("…nothing forgotten: refused is refused", n.forgot == [], n.forgot)
n.ans["m3"] = True; n.run(12)
check("the first to answer twice carries, without the 5 minutes", n.via() == "n3" and leg("m3") in n.table(), (n.via(), n.table()))
o.ans.update(m1=False, m2=False, m3=False, eth0=True); o.run(120)
check("own: nothing left in the table", o.via() == "" and o.table() == [], (o.via(), o.table()))
check("…and the group's old connections are forgotten, once", o.forgot == [([S], False)], o.forgot)
o.held = 2; o.ans["m1"] = True; o.run(30)
check("a member again: those with this node's own address, asked again until the kernel let them all go", o.via() == "n1" and o.forgot[1:] == [([S], True)] * 3, (o.via(), o.forgot))
o.run(60)
check("…and then no more, nor a pass", len(o.forgot) == 4 and o.N._devexit_sig(o.p[0]) == o.sig, o.forgot)
o = Node(); o.pas(plan("own", smart=True)); o.ans.update(m1=False, m2=False, m3=False); o.run(120); o.ans["m1"] = True; o.run(30)
check("a rule's: only the un-NATed ones — the others may be anybody's of that subnet", o.forgot == [([S], False), ([], True)], o.forgot)

print("[6] this node's own internet out")
q = Node(); q.pas(plan()); q.run(40)
q.ans.update(m1=False, m2=False, m3=False, eth0=False); q.run(290)
check("nothing moves and nobody is dead", q.via() == "n1" and not any(s["dead"] for s in q.N._GRP["st"].values()), (q.via(), q.N._GRP["st"]))
q.ans.update(m2=True, m3=True, eth0=True); q.run(25)
check("…nor do its misses count when it returns", q.via() == "n1", q.via())
q.run(60)
check("……a member that stays silent is out as ever", q.via() == "n2", q.via())
q2 = Node(); q2.pas(plan()); q2.run(40); q2.ans["m1"] = False
while not q2.N._grp_state("eu", "n1")["fails"]:
    q2.run(1)
q2.run(12); q2.ans.update(m2=False, m3=False, eth0=False)
for d in ("m2", "m3"):
    q2.N._GRP["probe"][d]["next"] = 0                          # …asked now, not in up to 30 s
q2.run(100)
q2.ans.update(m2=True, m3=True, eth0=True); q2.run(12)
check("…nor those from before it: a member's 30 seconds begin anew", q2.via() == "n1", (q2.via(), q2.N._GRP["st"]))
q.ans.update(m1=False, m2=False, m3=False, eth0=False); q.run(400)
check("for longer than 5 minutes: they are out", q.via() == "", (q.via(), q.N._GRP["st"]))
q.ans.update(m1=True, m2=True, m3=True, eth0=True); q.run(12)
check("…and all of them back with the second answer, but the one that was out before", q.via() == "n2" and [s["dead"] for s in q.N._GRP["st"].values()] == [True, False, False], (q.via(), q.N._GRP["st"]))

print("[7] a restart")
k = Kernel(); a = Node(k); a.pas(plan()); a.ans["m1"] = False; a.run(120)
b = Node(k); b.ans["m1"] = False
check("the new process moves nobody", b.pas(plan()) == [] and b.via() == "n2", (b.K.log, b.via()))
b.run(3)
check("…not after one round either: a dead first member is not taken for a working one", b.via() == "n2", b.via())
b.run(10)
check("…nor once every member had its two rounds: who was out before the restart is out after it", b.via() == "n2", (b.via(), b.N._GRP["st"]))
b.run(40); b.ans["m1"] = True; b.run(290)
check("…and, seen to fail by this process too, comes back after 5 minutes of answers", b.via() == "n2", b.via())
b.run(30)
check("……then it carries again", b.via() == "n1", b.via())
k = Kernel(); a = Node(k); a.pas(plan()); a.ans["m1"] = False; a.run(120)
b = Node(k); b.pas(plan()); b.run(12)
check("one that works after the restart is back with its second answer: that it was out is only what the kernel shows", b.via() == "n1", b.via())
for none in ("block", "own"):
    k = Kernel(); a = Node(k); a.pas(plan(none)); a.ans.update(m1=False, m2=False, m3=False, eth0=True); a.run(120)
    b = Node(k); b.ans.update(m1=False, m2=False, m3=False, eth0=True); b.pas(plan(none)); s0 = b.via(); b.run(20)
    check("%s: nobody worked before the restart, so nobody is given the traffic after it" % none, a.via() == "" and s0 == "" and b.via() == "", (a.via(), s0, b.via()))
    b.ans["m3"] = True; b.run(12)
    check("%s: …the first to answer twice is" % none, b.via() == "n3", b.via())
g2 = Node(); g2.pas(({"forward": [{"subnet": S, "via_iface": "m2", "table": T}]}, None)); g2.pas(plan()); g2.run(20)
check("a group made on a running node where a plain forward went by its second member: the first carries at once", g2.via() == "n1", g2.via())
g3 = Node(Kernel(("m1", "m2", "m3", "m9"))); g3.pas(({"forward": [{"subnet": S, "via_iface": "m9", "table": T}]}, None)); g3.pas(plan())
check("…or where that number led to another node: likewise, and nobody waits for an answer", g3.via() == "n1" and leg("m1") in g3.table(), (g3.via(), g3.table()))
c = Node(); c.ans["m1"] = False; c.pas(plan()); c.run(2); c1 = c.via(); c.ans["m1"] = True; c.run(20)
check("a fresh one starts with the first member, and one missed round at the start moves nobody", c1 == c.via() == "n1" and len([x for x in c.K.log if " default dev " in x]) == 1, (c1, c.via(), c.K.log))

k = Kernel(); b = Node(k); b.N.KS_NETS = os.path.join(os.path.dirname(_p), "ks.json"); json.dump([[S, T]], open(b.N.KS_NETS, "w"))
b.N._ks_shut({"interfaces": {}}); shut = b.table() == [GUARD] and (T, "from", S, T) in k.rules
b.pas(plan())
check("a reboot: the rule the start itself put there says nothing about anybody, the first member carries at once", shut and b.via() == "n1" and leg("m1") in b.table()
      and not any(s["dead"] for s in b.N._GRP["st"].values()), (shut, b.via(), b.N._GRP["st"]))

print("[8] a leg that is down")
d = Node(); d.pas(plan()); d.K.live.discard("m1"); d.K.tables[str(T)] = [GUARD]
check("its route is withheld, the prohibit holds, no rebuild at every pass", d.pas(plan()) == [] and d.table() == [GUARD], (d.K.log, d.table()))

d = Node(); d.pas(plan()); d.run(40); d.K.live.discard("m1"); d.K.tables[str(T)] = [GUARD]; d.run(70)
check("a link that is gone is a member that does not work: the next one carries", d.via() == "n2" and leg("m2") in d.table(), (d.via(), d.table()))
d = Node(Kernel(("m2", "m3"))); d.ans["m2"] = False; d.pas(plan()); d.run(12)
check("one that never answered does not carry while another does", d.via() == "n3", (d.via(), d.N._GRP["st"]))
d = Node(); d.pas(plan()); d.ans.update(m1=None, m2=None, m3=None); d.run(60)
check("…nobody could be asked: the owner's order", d.via() == "n1", d.via())

print("[9] the plan moves")
e = Node(); e.pas(plan()); e.ans["m1"] = False; e.run(120)
e.K.live.add("m4"); e.ans["m4"] = True
e.pas(plan(t=7005, ms=MS + [{"id": "n4", "dev": "m4"}]))
check("another table number and a member nobody judged yet: the carrier stays, not the dead first one", e.via(7005) == "n2" and leg("m2") in e.table(7005), (e.via(7005), e.table(7005)))
e.run(20); e.pas(plan(t=7005))
check("another table number: the same carrier", e.via(7005) == "n2" and leg("m2") in e.table(7005), (e.via(7005), e.table(7005)))
e.pas(plan(t=7005, ms=MS[:1] + MS[2:]))
check("the carrier taken off the list: a member of the list carries", e.via(7005) in ("n1", "n3"), e.via(7005))
e.pas(({}, None))
check("the group gone: no table, no rule, no verdict", not e.K.tables.get("7005") and not e.K.rules and not e.N._GRP["st"] and not e.N._GRP["via"], (e.K.tables, e.K.rules, e.N._GRP))

print("[10] without groups")
f = Node(); fp = {"forward": [{"subnet": S, "via_iface": "m1", "table": T}]}
f.pas((fp, None))
check("no legs, no prohibit", f.fwd_ipt[-1:] and "legs" not in f.fwd_ipt[-1] and f.table() == [leg("m1")], (f.fwd_ipt, f.table()))
check("the trigger's signature is today's", f.N._devexit_sig(fp) == [], f.N._devexit_sig(fp))

print("[11] malformed groups")
bad = [None, 5, {}, {"table": T, "id": "", "m": []}, {"table": 9, "id": "x", "m": []}, {"table": True, "id": "x", "m": []}, {"table": T, "id": "x", "m": "n1"}]
check("dropped", f.N._grp_take(bad) == {} and f.N._grp_take("x") == {}, f.N._grp_take(bad))
check("a member with a device name no interface has is left out",
      f.N._grp_take([{"table": T, "id": "g", "m": [{"id": "n1", "dev": "m1; reboot"}, {"id": "n2", "dev": "m2"}, 7]}])[T]["m"] == [("n2", "m2")])
check("what is not «own» is block", f.N._grp_take([{"table": T, "id": "g", "m": [], "none": "?"}])[T]["none"] == "block")

print("[12] the lock")
def free():
    ok = []
    t = threading.Thread(target=lambda: ok.append(g.N._GRP_LOCK.acquire(timeout=0.2) and (g.N._GRP_LOCK.release() or True)))
    t.start(); t.join()
    return ok == [True]
g2 = g = Node(); g2.pas(plan()); seen = []
def reach2(dev, targets=None, timeout=6):
    seen.append(free())
    return True
g2.N._exit_reach = reach2; g2.run(1)
check("free while a probe is out", seen and all(seen), seen)

print("[13] the relay's segment size")
h = Node(); h.pas(plan())
_open = open
mtu = {"m1": 1420, "m2": 1280, "m3": 1400}
h.N.open = lambda p, *a, **k: __import__("io").StringIO(str(mtu[p.split("/")[4]])) if str(p).startswith("/sys/class/net/m") else _open(p, *a, **k)
check("the smallest over the members, whichever carries", h.N._grp_mss(T) == 1280 - h.N.RELAY_MSS_HEADROOM, h.N._grp_mss(T))
check("0 for a table that is no group's", h.N._grp_mss(7050) == 0 and h.N._grp_mss(0) == 0)

print("[14] the report")
rep = n.N._grp_report()
check("who carries, and each member as this node sees it", rep["eu"]["via"] == "n3" and rep["eu"]["m"]["n1"]["ok"] is False and rep["eu"]["m"]["n3"]["ok"] is True, rep)
x = Node(); x.ans["m2"] = False; x.pas(plan()); x.run(12)
check("…nor for one that is silent since the start, before its 30 seconds are over", x.N._grp_report()["eu"]["m"]["n2"] == {} and x.N._grp_report()["eu"]["m"]["n1"]["ok"], x.N._grp_report())
check("no `ok` for a member not judged yet", Node().N._grp_report() == {} and h.N._grp_report()["eu"]["m"]["n1"] == {}, h.N._grp_report())

print("[15] nobody works, «own», on a node with a default exit")
DX = {"subnet": S, "dev": "wx0", "table": 7001, "killswitch": False, "scope": "rule", "egress_ip": "", "gw": ""}
def oplan(ks=False):
    p = plan("own")[0]
    p["groups"][0]["own"] = 7001
    return (dict(p, devexit=[dict(DX, killswitch=ks)]), None)
u = Node(Kernel(("m1", "m2", "m3", "wx0"))); u.pas(oplan())
check("the group's table does not show it while a member works", u.table() == [leg("m1")], u.table())
u.ans.update(m1=False, m2=False, m3=False, eth0=True); u.run(120)
check("they leave by the default exit, not by the node's own address", u.via() == "" and u.table() == [leg("wx0")], (u.via(), u.table()))
check("the next pass finds nothing to put right", u.pas(oplan()) == [], u.K.log)
u.K.live.discard("wx0"); u.K.tables[str(T)] = []
check("the exit down too: its own answer, nothing — by this node's address", u.pas(oplan()) == [] and u.table() == [], (u.K.log, u.table()))
u.ans.update(m2=True); u.run(12)
check("a member answers again: it carries", u.via() == "n2" and u.table() == [leg("m2")], (u.via(), u.table()))
u = Node(Kernel(("m1", "m2", "m3", "wx0"))); s5 = []
u.N._s5x_rules = lambda dx, nets, res: s5.append([(e["dev"], e["table"], e["subnet"], e["scope"]) for e in dx if e["table"] == T])
u.N._EXITS["dialin"] = ["wx0"]; u.pas(oplan())
check("what a SOCKS or a dial-in exit needs is not asked for while a member works", s5[-1] == [] and u.table() == [leg("m1")], (s5, u.table()))
u.ans.update(m1=False, m2=False, m3=False, eth0=True); u.K.log = []; u.run(120)
check("a SOCKS exit's rules reach the group's table: its whole interfaces, and what is marked for it", s5[-1] == [("wx0", T, S, "iface"), ("wx0", T, "", "rule")], s5[-1])
cuts = ["ip route replace prohibit %s table %d" % (c, T) for c in u.N.EXIT_PRIVATE_CUT]
check("a dial-in exit: the private ranges are refused before the default leads there", u.did()[-len(cuts) - 1:] == sorted(cuts) + ["ip route replace default dev wx0 table %d" % T] and u.pas(oplan()) == [], u.K.log)
v = Node(Kernel(("m1", "m2", "m3"))); v.pas(oplan(True))
check("…with that exit's kill switch on: the prohibit stands in the group's table too", sorted(v.table()) == sorted([leg("m1"), GUARD]), v.table())

print("[16] traffic cascaded in: never back to any member")
w = Node(); w.N._detect_wan = lambda *a, **k: "eth0"
seen = {}
w.N._ensure_smart_nft = lambda *a, **k: seen.update(arr=k.get("arrivals")) or {}
ar = {"subnets": ["10.44.0.0/24"], "entries": [{"category": "all", "action": "exit", "via_iface": "m1", "table": T}]}
w.pas((plan()[0], {"entries": [], "arrivals": ar}))
check("the entry names every member's leg", (seen.get("arr") or {}).get("entries", [{}])[0].get("legs") == ["m1", "m2", "m3"], seen)
check("the guard refuses each of them, in one match", w.N._arr_guard(["m2", "m1"]) == ["iifname", "!=", '{ "m1", "m2" }'])
check("…and for one leg is the match it always was", w.N._arr_guard("m1") == ["iifname", "!=", '"m1"'] and w.N._arr_guard("") == [])
seen.clear(); w.pas(({"forward": []}, {"entries": [], "arrivals": ar}))
check("no group: the entry as it was", "legs" not in (seen.get("arr") or {}).get("entries", [{"legs": 1}])[0], seen)

print("[19] nobody works, «own», on a default list that ends in another node or another group")
N2, ALL = 7004, ("m1", "m2", "m3", "x1", "x2")
def nplan(end="fixed", none="block", smart=False, **kw):
    p = plan("own", smart=smart)
    p[0]["groups"][0]["next"] = N2
    p[0]["groups"].append(dict({"table": N2, "id": "end", "mode": end, "none": none, "m": [{"id": "x%d" % i, "dev": "x%d" % i} for i in ((1,) if end == "fixed" else (1, 2))]}, **kw))
    return p
dead = lambda n, *ds: n.ans.update({d: False for d in ("m1", "m2", "m3") + ds}, eth0=True)
u = Node(Kernel(ALL)); u.pas(nplan())
check("while a member works: down its leg, held under it, no rule for what only follows", sorted(u.table()) == sorted([leg("m1"), GUARD]) and not u.K.tables.get(str(N2))
      and not [x for x in u.K.rules if x[3] == N2 or x[0] == 6894], (u.table(), u.K.rules))
check("its leg is accepted and clamped beforehand", (u.fwd_ipt[-1:] or [{}])[0].get("legs") == ["m1", "m2", "m3", "x1"], u.fwd_ipt[-1:])
dead(u, "x1"); u.K.log = []; u.run(120)
check("nobody works: that node carries, asked or not", u.via() == "" and sorted(u.table()) == sorted([leg("x1"), GUARD]), (u.via(), u.table()))
check("…with one route changed and nothing to put right after it", [x for x in u.did() if " m2 " not in x and " m3 " not in x] == ["ip route replace default dev x1 table %d" % T] and u.pas(nplan()) == [], u.K.log)
check("…nothing forgotten: it goes down a leg, as before", u.forgot == [], u.forgot)
check("…it is not probed, and nothing is said about it", not [x for x in u.asked if x[0] == "x1"] and list(u.N._grp_report()) == ["eu"], u.N._grp_report())
b = Node(u.K); dead(b, "x1"); r0 = b.pas(nplan()); b.run(20)
check("a restart then: nothing moves", r0 == [] and b.via() == "" and leg("x1") in b.table(), (r0, b.via(), b.table()))
u.K.live.discard("x1"); u.K.tables[str(T)] = [GUARD]
check("its link gone too: held, never by this node's own address", u.pas(nplan()) == [] and u.table() == [GUARD], (u.K.log, u.table()))
u.ans["m2"] = True; u.run(12)
check("a member answers again: it carries", u.via() == "n2" and leg("m2") in u.table(), (u.via(), u.table()))
check("a reboot with the panel away: such a network is shut at the start", u.N._ks_nets(nplan()[0]) == [(S, T)] and u.N._ks_nets(plan("own")[0]) == [], u.N._ks_nets(nplan()[0]))
r = Node(Kernel(ALL)); r.K.rules.append((N2, "from", "10.99.0.0/24", N2)); r.pas(nplan()); dead(r); r.run(120)
check("a number that led elsewhere before says nothing about it", leg("x1") in r.table(), r.table())
r = Node(Kernel(ALL)); r.pas(nplan(smart=True)); dead(r); r.run(120)
check("a rule's traffic the same", sorted(r.table()) == sorted([leg("x1"), GUARD]), r.table())
h = Node(Kernel(ALL)); h.pas(nplan("order")); dead(h, "x1"); h.run(120)
check("another group: by whoever carries that one", h.via(N2) == "x2" and sorted(h.table()) == sorted([leg("x2"), GUARD]), (h.via(N2), h.table()))
check("…it is reported while it carries", sorted(h.N._grp_report()) == ["end", "eu"], h.N._grp_report())
b = Node(h.K); dead(b, "x1"); r0 = b.pas(nplan("order")); b.run(3)
check("…a restart then moves nobody: it goes on with who carried", r0 == [] and b.via(N2) == "x2" and leg("x2") in b.table(), (r0, b.via(N2), b.table()))
h.ans["x2"] = False; h.run(120)
check("…nobody there either, and it blocks: held", h.via(N2) == "" and h.table() == [GUARD], (h.via(N2), h.table()))
b = Node(h.K); dead(b, "x1", "x2"); r0 = b.pas(nplan("order")); b.run(3)
check("…a restart then: nobody is sent down a dead link", r0 == [] and b.via(N2) == "" and b.table() == [GUARD], (r0, b.via(N2), b.table()))
h = Node(Kernel(ALL)); h.pas(nplan("order")); h.run(70)
check("while a member of the first one works, the group that only stands by is not reported", list(h.N._grp_report()) == ["eu"], h.N._grp_report())
_two = nplan("order"); _two[0]["forward"].append({"subnet": "10.99.0.0/24", "via_iface": "x1", "table": N2})
h.pas(_two)
check("…one that something else uses is", sorted(h.N._grp_report()) == ["end", "eu"], h.N._grp_report())
h = Node(Kernel(ALL)); h.pas(nplan("order", "own")); dead(h, "x1", "x2"); h.run(120)
check("…it does not block: this node's own way, and the connections of before are forgotten", h.table() == [] and h.forgot == [([S], False)] and h.N._ks_nets(nplan("order", "own")[0]) == [], (h.table(), h.forgot))
xp = nplan("order", "own", own=7001); xp = (dict(xp[0], devexit=[dict(DX)]), None)
h = Node(Kernel(ALL + ("wx0",))); h.pas(xp); dead(h, "x1", "x2"); h.run(120)
check("…or its default exit", h.table() == [leg("wx0")], h.table())
w = Node(Kernel(ALL)); w.N._detect_wan = lambda *a, **k: "eth0"; seen = {}
w.N._ensure_smart_nft = lambda *a, **k: seen.update(arr=k.get("arrivals")) or {}
ap = (nplan()[0], {"entries": [], "arrivals": ar}); w.pas(ap); l0 = seen["arr"]["entries"][0].get("legs"); dead(w); w.run(120)
check("traffic cascaded in never goes back to that node, only while it carries", l0 == ["m1", "m2", "m3"] and seen["arr"]["entries"][0].get("legs") == ["m1", "m2", "m3", "x1"], (l0, seen))
_g3 = [{"table": 7010 + i, "id": "g%d" % i, "none": "own", "m": MS, "next": 7010 + (i + 1) % 3} for i in range(3)]
check("one step, whatever arrives", all(not v["next"] or not f.N._grp_take(_g3)[v["next"]]["next"] for v in f.N._grp_take(_g3).values())
      and f.N._grp_take([dict(_g3[0], next=7010)])[7010]["next"] == 0 and f.N._grp_take([dict(_g3[0], next=7099)])[7010]["next"] == 0, f.N._grp_take(_g3))
h = Node(Kernel(ALL)); h.pas(nplan()); mtu["x1"] = 1300
h.N.open = lambda p, *a, **k: __import__("io").StringIO(str(dict(mtu, m2=1400).get(p.split("/")[4]))) if str(p).startswith("/sys/class/net/") else _open(p, *a, **k)
check("the relay's segment size counts that leg", h.N._grp_mss(T) == 1300 - h.N.RELAY_MSS_HEADROOM, h.N._grp_mss(T))

print("[17] spread")
SM = [dict(m, table=7000 + i) for i, m in enumerate(MS)]
def splan(none="block", ms=SM, smart=False, mode="spread"):
    p = plan(none, ms, smart=smart)
    p[0]["groups"][0]["mode"] = mode
    return p
def dealt(text, name="d%d" % T):
    ln = [x for x in (text or "").splitlines() if x.startswith("  map %s " % name)]
    return {k: int(v) for k, v in re.findall(r"([0-9a-fx.]+) : (\d+)", ln[0])} if ln else {}
on = lambda x: ["0.0.0.%d" % i for i in x]
D0 = 0x08000000 | 3 << 8
D = [D0 | i for i in range(3)]                                # a device of the group with table 7003, dealt to the member with table 7000 + i
s = Node()
s.pas(splan())
d1 = dealt(s.K.look)
check("neighbouring devices go to different members, every last number has one", len(d1) == 256 and [d1.get(k) for k in on(range(2, 8))] == [D[2], D[0], D[1]] * 2, d1)
check("…and few devices split evenly", all(sorted([d1.get(k) for k in on(range(a, a + 6))].count(v) for v in D) == [2, 2, 2] for a in (1, 2, 50)), d1)
check("each member has a table of its own, and what is dealt to it leads there", all(s.K.tables.get(str(7000 + i)) == [leg("m%d" % (i + 1))] and (6890 + i, "fwmark", D[i], 7000 + i) in s.K.rules for i in range(3)), (s.K.tables, s.K.rules))
check("…and behind that to the group's own, whichever member it was", (T, "fwmark", D0, T) in s.K.rules and [x for x in s.K.log if "/0xffffff00" in x and "lookup %d priority %d" % (T, T) in x] == ["ip rule add fwmark %d/0xffffff00 lookup %d priority %d" % (D0, T, T)], s.K.log)
RB = 0x10000000 | 3 << 8
check("the relay's marks lead to the group's table", (6893, "fwmark", RB, T) in s.K.rules, s.K.rules)
check("…and its own look-up says what the devices' says", {("0.0.0.%d" % (int(k, 16) & 255)): v for k, v in dealt(s.K.look, "up").items()} == d1 and all(int(k, 16) >> 8 == RB >> 8 for k in dealt(s.K.look, "up")))
check("the group's table still leads to one member, the prohibit under it", sorted(s.table()) == sorted([leg("m1"), GUARD]), s.table())
lk = s.K.look or ""
check("a whole interface: its unmarked packets", "meta mark 0 ip saddr vmap @bysrc" in lk and "elements = { %s : goto g%d }" % (S, T) in lk, lk)
check("…every map is named: in a rule, a mark's map crashes Debian 12's nft when a newer one wrote it", "vmap {" not in lk and " map {" not in lk and "{ type " not in lk.replace("{ type filter", ""), lk)
check("private addresses go as they did", lk.find("ip daddr { 10.0.0.0/8, ") > 0 and lk.find("ip daddr { 10.0.0.0/8, ") < lk.find("meta mark vmap"), lk)
check("settles: a second pass changes and loads nothing", s.pas(splan()) == [] and "load swg_grp" not in s.K.log and not s.res["errors"], (s.K.log, s.res))
check("the report names whom the devices are dealt to", s.N._grp_report()["eu"].get("on") == ["n1", "n2", "n3"], s.N._grp_report())
s.run(40); s.ans["m2"] = False; s.K.log = []; s.run(70)
d2 = dealt(s.K.look)
check("a dead member's devices are spread over the living, nobody else moves",
      all((d2[k] == d1[k]) if d1[k] != D[1] else d2[k] in (D[0], D[2]) for k in d1) and abs([d2[k] for k in d1 if d1[k] == D[1]].count(D[0]) - 43) <= 1, d2)
check("…with one load and no route touched", s.K.log.count("load swg_grp") == 1 and not s.did(), s.K.log)
five = Node().N._grp_deal(list("abcde"), ("b", "c", "d", "e")); four = Node().N._grp_deal(list("abcde"), ("c", "d", "e"))
check("two of five out: every one of the others gets its share, and nobody else moved", max(map(four.count, "cde")) - min(map(four.count, "cde")) <= 6 and all(y == x for x, y in zip(five, four) if x != "b"), [four.count(x) for x in "cde"])
check("…and the report says so", s.N._grp_report()["eu"].get("on") == ["n1", "n3"], s.N._grp_report())
b = Node(s.K); b.ans["m2"] = False
check("a restart keeps who was out", b.pas(splan()) == [] and dealt(b.K.look) == d2, (b.K.log, b.N._GRP["live"]))
check("…and knows it as out, not as one nobody asked yet", [b.N._grp_state("eu", m)["dead"] for m in ("n1", "n2", "n3")] == [False, True, False], b.N._GRP["st"])
r1 = Node(Kernel()); r1.pas(splan()); r1.run(40); r2 = Node(r1.K); r2.ans["m2"] = False; r2.pas(splan()); seen2 = set()
for _ in range(12):
    r2.run(1); seen2.add(r2.K.look)
    r2.ans["m2"] = r2.ans["m2"] or r2.N._grp_state("eu", "n2")["fails"] > 0
check("a restart and one missed look: nobody's devices are moved", seen2 == {r1.K.look} and r2.N._grp_state("eu", "n2")["rounds"] >= 2, (len(seen2), r2.N._GRP["st"]))
r2 = Node(r1.K); r2.ans["m2"] = False; r2.pas(splan()); r2.run(70)
check("…one that stays silent is out as ever", D[1] not in dealt(r2.K.look).values(), r2.N._GRP["st"])
g4 = Node(Kernel()); g4.K.look, g4.K.rules, g4.K.tables = b.K.look, list(b.K.rules), {t: list(r) for t, r in b.K.tables.items()}
g4.pas(splan()); out4 = dealt(g4.K.look) == d2; g4.run(12)
check("…that works by now: dealt to again with its second answer", out4 and dealt(g4.K.look) == d1, dealt(g4.K.look))
b.run(40); b.ans.pop("m2"); b.run(250)
check("…until it answered for 5 minutes", dealt(b.K.look) == d2)
b.run(100)
check("…then everyone is where they were", dealt(b.K.look) == d1)
b.K.live.discard("m3"); b.K.tables["7002"] = []; b.run(1); b.K.live.add("m3"); b.K.log = []; b.run(1)
check("a member's link made again under its name: its table is filled at once, whoever carries", b.K.tables["7002"] == [leg("m3")] and b.via() == "n1", (b.K.tables, b.K.log))
s.ans.update(m1=False, m3=False); s.run(70)
check("nobody works, «block»: nothing dealt, the prohibit alone", dealt(s.K.look) == {} and s.K.look and s.table() == [GUARD], (s.K.look, s.table()))
o = Node(); o.pas(splan("own"))
o.run(40); order = []
o.N._grp_forget = lambda subs, back: order.append(dealt(o.K.look) == {} and o.table() == []) or True
o.ans.update(m1=False, m2=False, m3=False); o.run(70)
check("…the old connections are forgotten once nothing leads to a member any more", order == [True], order)
s = Node(); s.pas(splan(smart=True))
class Once(Kernel):
    """…that says yes to the first rule of a client network and does not add it."""
    lied = False
    def __call__(k, argv, **kw):
        a = [str(x) for x in argv]
        if a[:4] == ["ip", "rule", "add", "from"] and not k.lied:
            k.lied = True
            return _R()
        return super().__call__(argv, **kw)
r1 = Node(Kernel()); r1.pas(splan()); r2 = Node(Once()); r2.pas(splan())
check("a repair that did not take: the band is rebuilt in the same pass, with every rule of a group", "ip rule del pref 7003" in r2.K.log and "ip rule del pref 7003" not in r1.K.log
      and sorted(map(str, r1.K.rules)) == sorted(map(str, r2.K.rules)) and r2.pas(splan()) == [], (r1.K.rules, r2.K.rules))
check("a rule: by its mark, no subnet", "elements = { %d : goto g%d }" % (T, T) in (s.K.look or "") and "ip saddr vmap" not in s.K.look, s.K.look)
s.K.look = None; s.pas(splan(smart=True))
check("lost from the kernel: loaded again", s.K.look and s.K.log.count("load swg_grp") == 1, s.K.log)
s.run(40); s.K.refuse, s.ans["m2"] = True, False; s.run(70)
check("refused: none at all, so everyone goes by the first that works", s.K.look is None and s.N._GRP["look"] == "" and "on" not in s.N._grp_report()["eu"], (s.K.look, s.N._grp_report()))
s.K.refuse = False; s.pas(splan(smart=True))
check("…and it comes back with the next pass", dealt(s.K.look) != {}, s.K.log)
s.pas(splan(smart=True, ms=SM[:2]))
check("a member taken off: the others' devices stay dealt, its own go by the group's table until the new look-up is in",
      "nft delete table ip swg_grp" not in s.K.log and s.K.log.count("load swg_grp") == 1 and set(dealt(s.K.look).values()) == {D[0]}, s.K.log)      # n2 is still out
s.pas(splan(smart=True, mode="order", ms=MS))
gone = [i for i, x in enumerate(s.K.log) if x == "nft delete table ip swg_grp"]
check("«in order» from now on: the look-up goes before the rules its marks need", gone and gone[0] < min([i for i, x in enumerate(s.K.log) if x.startswith(("ip rule del", "ip route del", "ip route flush"))] or [0]), s.K.log)
check("«in order» again: no look-up, no member tables; the relay's mark still leads to the group, so nothing it has open goes elsewhere",
      s.K.look is None and not s.K.tables.get("7000") and (6893, "fwmark", RB, T) in s.K.rules, (s.K.look, s.K.tables, s.K.rules))
tg = Node(Kernel(("m1", "m2", "m3")))                       # two groups, both dealt; then one is not
def two(mode2):
    p = splan(smart=True)
    p[0]["groups"].append(dict(p[0]["groups"][0], id="us", table=7004, mode=mode2))
    p[1]["entries"].append({"subnet": "10.18.0.0/24", "via_iface": "m1", "table": 7004, "category": "all", "action": "exit"})
    return p
tg.pas(two("spread")); before = dealt(tg.K.look); looks = []
_run = tg.N.run
tg.N.run = lambda a, **k: (lambda r: (looks.append(tg.K.look), r)[1])(_run(a, **k))
tg.pas(two("order"))
check("one of two groups dealt no more: the other's devices are dealt as before, at every moment", before and all(dealt(x) == before for x in looks) and not dealt(looks[-1], "d7004"), [len(dealt(x)) for x in looks])
k = Kernel(); k.look = "table ip swg_grp {"
f = Node(k); f.pas((dict(forward=[{"subnet": S, "via_iface": "m1", "table": T}]), None))
check("one left behind by the process before, no group now: gone", k.look is None, k.log)
f.pas((dict(forward=[{"subnet": S, "via_iface": "m1", "table": T}]), None))
check("…asked once", not [x for x in k.log if "swg_grp" in x], k.log)
one = Node(); one.pas(splan(ms=SM[:1]))
check("one member: nothing to deal", one.K.look is None and one.table() and "on" not in one.N._grp_report()["eu"], one.K.look)
r = Node(); r.pas(splan())
up = []
r.N._relay_capable = lambda: (True, "")
r.N._iface_addr = lambda i: "10.17.0.1"
r.N._relay_port = lambda i, p: 5600
r.N._relay_supervise = lambda want, q, res: up.append({i: e["up"] for i, e in want.items()}) or set(want)
r.N._relay_probe = lambda i, now, div: (True, "", {})
r.N._relay_arm = lambda entries, *a, **k: up.append(sorted(e["iid"] for e in entries)) or True
r.N._relay_disarm = lambda *a, **k: None
r.N._relay_table_live = lambda: True
r.N._relay_diverted = lambda: {}
r.N.reconcile_relay({"legs": [{"iface": "wg0", "peer": "eu", "subnet": S, "mark": T, "up_table": T}]}, {"changed": 0, "errors": []}, True, ("m1", "m2", "m3"))
check("the relay marks its connections with the group, and is armed", up == [{"wg0.eu": RB}, ["wg0.eu"]], up)
io = Node(); io.pas(plan())
for f in ("_relay_capable", "_iface_addr", "_relay_port", "_relay_supervise", "_relay_probe", "_relay_arm", "_relay_disarm", "_relay_table_live", "_relay_diverted"):
    setattr(io.N, f, getattr(r.N, f))
del up[:]
io.N.reconcile_relay({"legs": [{"iface": "wg0", "peer": "eu", "subnet": S, "mark": T, "up_table": T}, {"iface": "wg1", "peer": "n9", "subnet": "10.44.0.0/24", "mark": 7001, "up_table": 7001}]}, {"changed": 0, "errors": []}, True, ("m1",))
check("the same mark «in order»: a changed mode restarts no relay; a plain leg keeps its own", up[:1] == [{"wg0.eu": RB, "wg1.n9": 6891}], up)
check("…refused while that rule is missing", r.N._relay_unroutable([{"iid": "x", "subnet": S, "mark": RB}], ["6893:\tfrom all fwmark 0x1aed lookup 7003"]).get("x"))

ar = {"subnets": ["10.44.0.0/24"], "entries": [{"category": "all", "action": "exit", "via_iface": "m1", "table": T}]}
z = Node(); z.N._ensure_smart_nft = lambda *a, **k: {}
z.pas((plan(smart=True)[0], {"entries": [], "arrivals": ar})); z.pas((plan(smart=True)[0], dict(plan(smart=True)[1], arrivals=ar)))
off = z.pas((plan(smart=True)[0], {"entries": [], "arrivals": ar}))
check("the last rule of this node that names the group goes: its mark rule alone, not the relay's at the same number", off == ["ip rule del fwmark 6893 lookup %d priority 6893" % T], off)

print("[17b] another mode, list or «none works» while devices are on it: the rules that hold them never go away")
def ends(p):                                                  # what a fresh node makes of the plan: rules and tables, without order
    x = Node(); x.pas(p); return sorted(map(str, x.K.rules)), {t: sorted(r) for t, r in x.K.tables.items() if r}
two = [dict(m) for m in SM[:2]]
for smart in (False, True):
    for name, p1, p2 in (("evenly to in order", splan(smart=smart), splan(smart=smart, mode="order")),
                         ("in order to evenly", splan(smart=smart, mode="order"), splan(smart=smart)),
                         ("evenly, a member taken off", splan(smart=smart), splan(smart=smart, ms=two)),
                         ("evenly, a member added", splan(smart=smart, ms=two), splan(smart=smart)),
                         ("block to own", plan(smart=smart), plan("own", smart=smart)), ("own to block", plan("own", smart=smart), plan(smart=smart))):
        x = Node(); x.pas(p1); hold = [r for r in x.K.rules if r[3] == T and r[2] != D0]    # (a dealt packet's goes with the look-up that dealt it)
        live = x.K; gaps = []
        def watch(argv, _k=live, _h=hold, **kw):
            r = _k(argv, **kw)
            if any(h not in _k.rules for h in _h) or not any(ln.startswith(("default", "prohibit default")) for ln in _k.tables.get(str(T), [])):
                gaps.append(" ".join(map(str, argv)))
            return r
        x.N.run = watch; x.pas(p2); x.N.run = live
        got = (sorted(map(str, x.K.rules)), {t: sorted(r) for t, r in x.K.tables.items() if r})
        check("%s%s: no moment without the group's rule and its table's answer" % (name, " (a rule)" if smart else ""), hold and not gaps, (hold, gaps[:3]))
        check("…and what stands is what a fresh start makes", got == ends(p2) and x.pas(p2) == [], (got, ends(p2)))

print("[18] fastest")
class Fast(Node):
    """The mesh probe's figures as they come: one a minute, the loss over its last 30."""
    def __init__(s, **ms):
        super().__init__()
        s.ms, s.lost, s.moves = ms, {}, []
        p = plan(ms=MS); p[0]["groups"][0]["mode"] = "fastest"
        s.pas(p)
    def run(s, secs):
        for _ in range(int(secs)):
            if int(s.now) % 60 == 0:
                for d, r in s.ms.items():
                    s.N._MESH_HEALTH[d] = {"at": int(s.now), "rtt_ms": r, "window_sent": 600, "window_lost": s.lost.get(d, 0)}
            was = s.via()
            super().run(1)
            if s.via() != was:
                s.moves.append((s.now, was, s.via()))
f = Fast(m1=60.0, m2=30.0, m3=55.0); t0 = f.now; f.run(500)
check("a better link does not carry at once", f.via() == "n1", f.moves)
f.run(400)
check("…it does after 10 minutes in a row", f.moves and f.moves[0][1:] == ("n1", "n2") and 600 <= f.moves[0][0] - t0 <= 700, (t0, f.moves))
check("…and the route followed", leg("m2") in f.table() and leg("m1") not in f.table(), f.table())
f.ms.update(m1=10.0); f.run(1500)
check("no second change within half an hour", len(f.moves) == 1, f.moves)
f.run(900)
check("…one after it", len(f.moves) == 2 and f.via() == "n1" and f.moves[1][0] - f.moves[0][0] >= 1800, f.moves)
c = Fast(m1=30.0, m2=22.0, m3=90.0); c.run(3000)
check("8 ms better is not worth breaking everyone's connections", c.moves == [], c.moves)
p5 = plan(t=7005); p5[0]["groups"][0]["mode"] = "fastest"; c.pas(p5)
check("…nor is it when the table gets another number: the carrier stays", c.via(7005) == "n1" and leg("m1") in c.table(7005), (c.via(7005), c.table(7005)))
c = Fast(m1=100.0, m2=85.0, m3=90.0); c.run(3000)
check("…nor is 15 of 100", c.moves == [], c.moves)
c = Fast(m1=36.7, m2=60.0, m3=90.0); c.lost["m1"] = 3; c.run(1500)
check("0.5 % lost costs more than 23 ms", c.via() == "n2", (c.moves, c.N._grp_score("m1")))
c = Fast(m1=30.0, m2=25.0, m3=90.0); c.lost["m1"] = 1; c.run(3000)
check("one lost packet is chance", c.moves == [], (c.moves, c.N._grp_score("m1")))
c = Fast(m1=40.0, m2=38.0, m3=20.0); c.run(120); c.ans["m1"] = False; c.run(70)
check("the carrier dead: the best at once, not the next in the list", c.via() == "n3", c.moves)
c.ans["m1"] = True; c.ms["m1"] = 1.0; c.run(1000)
check("…and a returned one waits its half hour too", c.via() == "n3", c.moves)
c.ans.update(m1=False, m2=False, m3=False); c.run(70)
check("nobody works: the prohibit alone", c.via() == "" and c.table() == [GUARD], c.table())
c.ans.update(m2=True); c.run(20)
check("…the first to answer carries", c.via() == "n2", c.moves)
c.ans.update(m1=True, m3=True); c.run(1200)
check("……and is no choice of the fastest: a better one needs its 10 minutes, not the half hour", c.via() == "n1", c.moves)
c = Fast(m2=20.0); c.run(3000)
check("a link nobody measured is not left for one that is: no comparison", c.via() == "n1", c.moves)
c = Fast(m1=60.0, m2=30.0); c.run(400); c.ms["m2"] = 90.0; c.run(120); c.ms["m2"] = 30.0; c.run(120)
check("two bad minutes among ten: the average decides, not one reading", [m[1:] for m in c.moves] == [("n1", "n2")], c.moves)
c = Fast(m1=60.0, m2=30.0); c.run(400); c.ms["m2"] = 200.0; c.run(120); c.ms["m2"] = 30.0; c.run(600)
check("…a spell that makes the average worse starts the 10 minutes anew", c.moves == [], c.moves)

print(("FAILED: %d" % len(FAILS)) if FAILS else "all pass")
sys.exit(1 if FAILS else 0)
