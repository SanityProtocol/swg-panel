#!/usr/bin/env python3
"""Self-test for EXIT TUNNEL HEALTH — a tunnel that carries nothing is a FAILED exit, and the kill-switch decides.

What shipped before this: the node decided whether a device exit could carry traffic from `_dev_link_state`
alone — is the device there and up. The device of an IMPORTED exit (a WARP account, a pasted profile) stays
up when the far side dies. Measured in the field on 2026-09-15: a Cloudflare outage left both `wgx-*`
devices up, the kill-switch was OFF on both, and every client of four interfaces sat in a tunnel that
answered nobody until the operator disabled the exits by hand. "Kill-switch off ⇒ fall back to direct"
(decision 1) was unreachable for the one failure WARP actually has.

So the node now judges the TUNNEL (`_exit_judge`) and every reader that decides whether an exit device may
carry traffic asks `_devexit_state`, which reads `dead` for an up device whose tunnel is judged dead:

  [1] the verdict — the trace proves it cheaply; only when it fails is a second, non-Cloudflare probe
      asked, and only both failing counts; an unaskable probe moves nothing; hysteresis both ways.
  [2] `_devexit_state` — dead only for an UP device with a verdict; an adopted device reads as before.
  [3] the datapath through the real `reconcile_cascade` — dead is routed exactly like down: kill-switch
      OFF falls through to direct, ON installs the `prohibit` AND the rule that makes it reachable; a
      rule-scoped exit withholds its route but keeps its fwmark rule.
  [4] the drift signature moves the same pass the verdict does (no 60 s wait).
  [5] `reconcile_exits` reports `no_traffic` and a rebuilt tunnel starts unjudged.
  [6] the panel says what happened to the traffic, in words that differ by kill-switch.
  [7] a pass with several failing exits pays ONE device's timeouts: every live device is probed at once (measured on
      swgt 2026-09-18: one after another, four WARP exits in an outage stretched every pass 5 s → ~55 s, past the
      panel's 30 s offline threshold); a probe that raises or outlasts the bound is no evidence; verdicts stay in the
      calling thread.
  [8] a tunnel carrying nothing whose endpoint is a NAME is re-pointed when the name moves (a home router on a DDNS
      name changes IP on every reboot — reported 2026-10-08: the exit went dead and never came back, because
      WireGuard resolves the name once, at bring-up). Only a name, only on a move, rate-limited, never a carrying one;
      the lookup in the probe thread, the `wg set` in the calling thread and only for a peer the device has (`set`
      ADDS a peer it does not find); any family counts as current, a move keeps the family it was dialling or falls
      back to v4 (never into v6); both CLIs are tried (an amneziawg-go device is a plain `tun` to `ip -d link`); an
      answer that arrives after the probe bound is acted on the next pass; a rebuilt tunnel starts with no history.
  [9] ADOPTED devices (SOCKS5-EXIT-PLAN §5 — a TUN the operator runs, their own tun2socks or sing-box) are judged in
      the same batch: dead after 30 s / 3 probes, routed by their kill-switch like WARP; never a network card, a mesh
      link or an interface the node manages; probed every 60 s while carrying and every pass while failing or dead; a
      verdict goes with its device (and the imported reap drops a removed exit's history); the snapshot carries
      `no_traffic` per devexit entry and the panel joins it by device. Reach needs a completed TLS handshake (T1): a
      userspace stack answers the connect itself, so a connect through a dead proxy proves nothing — run for real on
      `lo` against a local accept-and-close server and a local TLS server.
  [10] (1.8.12 item 11) a v6 underlay that gets no answer moves to v4: `wg` resolves a name once and takes the AAAA on
      any box with a v6 route, whether or not that v6 goes anywhere (a user's node, 2026-11-09; msk-main since 2026-11-01).
      A tunnel dialling v6 with no session (never handshaken, or not for 180 s) in a pass that carried nothing is moved to
      the name's v4 (only while the name still lists that v6), and back to it if v4 is silent too (review F1/F2); a v4
      tunnel this node never moved is never moved into v6; one with a live session is never touched; the row carries
      `underlay` only while it matters, and says v4 failed too only once v4 has had a pass of its own.

Hermetic: `run()` is stubbed and argv inspected; the probes are injected; nothing touches the network.

Run: python3 tests/exit_failover_selftest.py            (0 = pass)
     --perturb             `_devexit_state` ignores the verdict — the shipped behaviour — expects RED
     --perturb-hysteresis  the 30 s window is dropped, so three quick failures fail over — expects RED in [1]
     --perturb-reach       the trace alone decides — a Cloudflare-only problem fails the tunnel — RED in [1]
     --perturb-serial      the exit probes run one device after another again — RED in [7]
     --perturb-bound       a probe that never answers holds the pass — RED in [7]
     --perturb-icmp        a ping takes any echo reply carrying its ident, whoever sent it — RED in [7]
     --perturb-finally     a later exit whose setup raises leaves the earlier ones unjudged — RED in [7]
     --perturb-evidence    a ping that overruns the bound takes the trace + reach evidence with it — RED in [7]
     --perturb-redial      a dead tunnel never re-resolves its endpoint's name — the shipped behaviour — RED in [5]
     --perturb-redial-rr   only the name's FIRST address counts as current, so a round-robin name flaps — RED in [8]
     --perturb-ghost       a device without the peer gets `wg set … peer K endpoint` anyway (which ADDS it) — RED in [8]
     --perturb-thread      the probe thread re-points the device itself — RED in [5]
     --perturb-v6          a v4 tunnel whose name answers AAAA alone is moved into v6 — RED in [8]
     --perturb-clis        only the first CLI is asked (an amneziawg-go device never re-pointed) — RED in [8]
     --perturb-late        the lookup's answer is not parked for the caller (a late one is lost) — RED in [8]
     --perturb-rebuild     a rebuilt tunnel inherits the old one's lookup history — RED in [5]
     --perturb-backin      a dead tunnel carrying again reports no `back_in` (the row keeps blaming it) — RED in [5]
     --perturb-off6        a v6 tunnel with no session is never moved to v4 — the shipped behaviour — RED in [10]
     --perturb-off6-any    a v4 tunnel with no session is "moved" off v6 too (re-set to v4, not back to v6) — RED in [10]
     --perturb-off6-inips  the move off v6 even when the name no longer lists the dialled v6 (a rotated AAAA goes to
                           a dead v4 instead of the new v6 — review F2) — RED in [10]
     --perturb-back        a moved tunnel whose v4 is silent too stays on v4 for ever (review F1) — RED in [10]
     --perturb-ul-both     the row forgets v4 was silent in an earlier round: "trying v4" each cycle — RED in [10]
     --perturb-ul-over     a tunnel back on v6 that answered keeps its "moved" note — RED in [10]
     --perturb-back-inips  a moved tunnel whose A record CHANGED goes back to the dead v6, not to the new v4 (verify F6)
     --perturb-rec-follow  a same-family re-point leaves the record's family behind (row says v6, dials v4 — F8)
     --perturb-v4-reset    v4 answering does not end the "v4 silent once" mark: a later incident is never logged (F7)
     --perturb-stale       only a NEVER-handshaken tunnel moves (msk-main's 17-day-dead exit stays dead) — RED in [10]
     --perturb-stale-live  a tunnel with a live session is moved as well (a working v6 exit touched) — RED in [10]
     --perturb-ul-always   every exit row carries `underlay` (a healthy row no longer byte-identical) — RED in [10]
     --perturb-ul-early    v4 called silent in the move's own pass (the row says "neither" before v4 was tried) — RED in [10]
     --perturb-ul-slack    no rounding slack: a v4 handshake just after the move reads as v4 silent — RED in [10]
     --perturb-ul-rebuild  a rebuilt tunnel keeps the old one's "moved off v6" note — RED in [10]
"""
import importlib.machinery, importlib.util, os, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NODED = os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded")
PANEL = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")

# Each perturbation rewrites the SOURCE (a flag nothing reads would change nothing), anchored on an expression
# that must occur exactly once — a missing or duplicated anchor aborts rather than running a false green.
PLANTS = {
    "--perturb": ('return "dead" if s == "up" and (_EXIT_HEALTH.get(str(dev or "")) or {}).get("dead") else s',
                  "return s"),
    "--perturb-hysteresis": ('and now - st["fail_since"] >= EXIT_DEAD_AFTER_S):', "):"),
    "--perturb-reach": ('carried = True if (tr or {}).get("ip") else (reach or _exit_reach)(dev)',
                        'carried = bool((tr or {}).get("ip"))'),
    "--perturb-serial": ("    for t in ths:\n        t.start()\n", "    for t in ths:\n        t.start(); t.join()\n"),
    "--perturb-bound": ("        t.join(max(0.0, end - time.monotonic()))\n", "        t.join()\n"),
    "--perturb-icmp": ("if typ == 0 and rid == ident and frm[0] == ip:", "if typ == 0 and rid == ident:"),
    "--perturb-finally": ("    finally:\n        # ⚠️ IN A `finally`: a later exit",
                          "    except BaseException:\n        raise\n    if True:\n        # ⚠️ IN A `finally`: a later exit"),
    "--perturb-evidence": ("        res[dev] = (tr, rch, None)", "        pass"),
    "--perturb-redial": ("            _exit_resolve(dev, rec)              # nothing crossed", "            pass  #"),
    "--perturb-backin": ('if st.get("ok_since") is not None else {}))', 'if False else {}))'),
    "--perturb-redial-rr": ("    elif live_ip in ips:", "    elif live_ip in ips[:1]:"),
    "--perturb-ghost": ("    if live is None:\n        return None", "    if live is None:\n        live = \"\""),
    "--perturb-thread": ("            _exit_resolve(dev, rec)              # nothing crossed",
                         "            _exit_redial(dev, rec, _exit_resolve(dev, rec))  #"),
    "--perturb-v6": ("        or next((a for a in ips if not _v6(a)), None)", "        or ips[0]"),
    "--perturb-clis": ("    for c in _exit_clis(rec, dev):\n        r = run(c + [\"show\", dev, \"endpoints\"])",
                       "    for c in _exit_clis(rec, dev)[:1]:\n        r = run(c + [\"show\", dev, \"endpoints\"])"),
    "--perturb-late": ("    _EXIT_RESOLVED[dev] = (time.time(), (host, port, ips))\n", ""),
    "--perturb-rebuild": ("                _EXIT_REDIAL_AT.pop(dev, None); _EXIT_RESOLVED.pop(dev, None)\n", ""),
    # [10] — 1.8.12 item 11
    "--perturb-off6": ("    off6 = bool(stale) and fam is True", "    off6 = False"),
    "--perturb-off6-any": ("    off6 = bool(stale) and fam is True", "    off6 = bool(stale) and fam is not None"),
    "--perturb-stale": ("stale=_hs is not None and (_hs == 0 or _hs > EXIT_SESSION_DEAD_S))", "stale=_hs == 0)"),
    "--perturb-stale-live": ("stale=_hs is not None and (_hs == 0 or _hs > EXIT_SESSION_DEAD_S))", "stale=True)"),
    "--perturb-ul-always": ("    if hs != 0:\n        return None\n", ""),
    "--perturb-ul-early": ("    v4dead = silent and (moved[4] or _LOOP[\"n\"] > moved[2])", "    v4dead = silent"),
    "--perturb-ul-both": ("    v4dead = silent and (moved[4] or _LOOP[\"n\"] > moved[2])", "    v4dead = silent and _LOOP[\"n\"] > moved[2]"),
    "--perturb-ul-over": ("                _EXIT_OFF_V6.pop(dev, None)\n            return None\n", "                pass\n            return None\n"),
    "--perturb-off6-inips": ("fam is True and live_ip in ips", "fam is True"),
    "--perturb-back": ("    back = bool(stale) and fam is False and moved is not None", "    back = False"),
    "--perturb-back-inips": ("fam is False and moved is not None and live_ip in ips", "fam is False and moved is not None"),
    "--perturb-rec-follow": ("            _EXIT_OFF_V6[dev] = moved[:3] + (_v6(ip), moved[4])", "            pass"),
    "--perturb-v4-reset": ("            _EXIT_OFF_V6[dev] = moved = moved[:4] + (False,)", "            pass"),
    "--perturb-ul-slack": ("(hs == 0 or hs > time.time() - moved[1] + 2)", "(hs == 0 or hs > time.time() - moved[1])"),
    "--perturb-ul-rebuild": ("                _EXIT_OFF_V6.pop(dev, None)            # what", "                pass  #"),
    # [9] — Part A
    "--perturb-adopted-nic": ("        if _dev_is_ether(dev):\n            continue\n", ""),
    "--perturb-adopted-mesh": ('or dev in mine or dev in managed or dev.startswith("swg_"):', 'or dev in mine:'),
    "--perturb-adopted-idle": ("or now - _EXIT_PROBED_AT.get(dev, now - EXIT_PROBE_IDLE_S) >= EXIT_PROBE_IDLE_S)", "or True)"),
    "--perturb-adopted-pop": ("            _EXIT_HEALTH.pop(k, None); _EXIT_PROBED_AT.pop(k, None)", "            pass"),
    "--perturb-reap-pop": ("                _mqx_forget(od, _EXIT_HEALTH, _EXIT_REDIAL_AT, _EXIT_RESOLVED, _EXIT_PROBED_AT, _EXIT_OFF_V6)",
                           "                pass"),   # the reap's pops moved into _mqx_forget (1fe053e8)
    "--perturb-adopted-snap": ("        out.append(dict(e, no_traffic=nt) if nt else e)", "        out.append(e)"),
    "--perturb-adopted-batch": ("+ [(d, {}) for d, due in _ad if due])", ")"),
    "--perturb-reach-tls": ("            t.do_handshake()\n            return True", "            return True"),
    "--perturb-blip": ("            out.append((dev, None))\n            continue", "            continue"),                    # F1
    "--perturb-window": ('                    _exit_judge(dev, {"err": "the device is not up"}, reach=lambda _d: False)\n', "                    pass\n"),   # verify F8
    "--perturb-unseen": ("                if dev in _EXIT_HEALTH:\n                    _exit_judge(dev, {\"err\": \"the device is not up\"}",
                         "                if True:\n                    _exit_judge(dev, {\"err\": \"the device is not up\"}"),   # review F5
    # s10-p2-f8 F5/F6: a pass on which the device is not up counts as a failure — the old way only aged the window
    "--perturb-blipfails": ('                    _exit_judge(dev, {"err": "the device is not up"}, reach=lambda _d: False)\n',
                            '                    _EXIT_HEALTH.get(dev, {}).update(ok_since=None)\n'),
    "--perturb-nostamp": ('                if dev in _pr and _exit_probe_answered(tr, _rch):   # an unanswered', '                if True:   #'),  # F3
    "--perturb-snapall": ("        nt = None if d in mine or d in said else _exit_no_traffic(", "        nt = _exit_no_traffic("),  # F5
}
# …and the panel's half of [9] (`devexit_live`), planted in the PANEL source
PANEL_PLANTS = {
    "--perturb-adopted-live": ('**({"no_traffic": e["no_traffic"]} if isinstance(e.get("no_traffic"), dict) else {}))', "**{})"),
}
MODE = next((a for a in sys.argv[1:] if a in PLANTS or a in PANEL_PLANTS), None)

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)

def _load(path, name):
    l = importlib.machinery.SourceFileLoader(name, path)
    mod = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, l))
    try:
        l.exec_module(mod)
    except SystemExit:
        pass
    return mod

if MODE in PLANTS:
    _src = open(NODED, encoding="utf-8").read()
    _cut, _new = PLANTS[MODE]
    assert _src.count(_cut) == 1, "perturbation anchor for %s is missing or not unique — would FALSE-PASS" % MODE
    _tmp = os.path.join(HERE, ".perturbed-noded-failover-%d.py" % os.getpid())
    open(_tmp, "w", encoding="utf-8").write(_src.replace(_cut, _new, 1))
    N = _load(_tmp, "swgnoded")
    os.unlink(_tmp)
else:
    N = _load(NODED, "swgnoded")
if MODE in PANEL_PLANTS:
    _src = open(PANEL, encoding="utf-8").read()
    _cut, _new = PANEL_PLANTS[MODE]
    assert _src.count(_cut) == 1, "perturbation anchor for %s is missing or not unique — would FALSE-PASS" % MODE
    _tmp = os.path.join(HERE, ".perturbed-panel-failover-%d.py" % os.getpid())
    open(_tmp, "w", encoding="utf-8").write(_src.replace(_cut, _new, 1))
    P = _load(_tmp, "swgpanel")
    os.unlink(_tmp)
else:
    P = _load(PANEL, "swgpanel")
_REAL_PING = N._exit_ping          # the real one, before any section stubs it
_REAL_REACH = N._exit_reach        # likewise — [9] runs it for real on `lo`
_REAL_RESOLVE, _REAL_REDIAL = N._exit_resolve, N._exit_redial   # likewise — [5] and [7] record the calls instead
_redialled, _redial_main = [], []                                 # (the real ones would ask a real resolver)
FOUND = ("h", "1", ["192.0.2.1"])
def _resolve_stub(dev, rec, *a, **k):          # the real one's contract: the answer is parked for the caller
    _redialled.append(dev); N._EXIT_RESOLVED[dev] = (__import__("time").time(), FOUND); return FOUND
N._exit_resolve = _resolve_stub
_redial_stale = []                                                # the `stale` the caller asked with ([10])
N._exit_redial = lambda dev, rec, found, *a, **k: (_redial_stale.append(k.get("stale")), _redial_main.append(
    (dev, found, threading.current_thread() is threading.main_thread())))[1]

class _R:
    def __init__(s, out="", rc=0): s.stdout, s.stderr, s.returncode = out, "", rc

D = "wgx-aabbccdd"
OK = {"ip": "104.28.222.16", "warp": "on", "loc": "FI"}
BAD = {"err": "TimeoutError: timed out"}
_asked = []
def reach(v):
    def f(dev):
        _asked.append(dev)
        return v
    return f
def judge(tr, now, r):
    return N._exit_judge(D, tr, now=now, reach=reach(r))

# ── 1. the verdict ────────────────────────────────────────────────────────────────────────────────
N._EXIT_HEALTH.clear(); _asked.clear()
st = judge(OK, 1000, False)
check("a trace that crossed the tunnel is enough — the second probe is never asked", not _asked and not st["dead"],
      (_asked, st))

N._EXIT_HEALTH.clear()
for t in (0, 10, 20):
    st = judge(BAD, t, False)
check("three failed passes inside 20 s do NOT fail the exit over — a blip must not publish the node's IP",
      not st["dead"], st)
st = judge(BAD, 30, False)
check("…the next one, 30 s after the first failure, does", st["dead"], st)
check("…and the reason given is the trace's own words", st["why"] == "TimeoutError: timed out", st)

N._EXIT_HEALTH.clear()
judge(BAD, 0, False)
st = judge(BAD, 45, False)
check("45 s of failure seen by only TWO passes is not enough evidence — a stalled loop is not a dead tunnel",
      not st["dead"], st)

N._EXIT_HEALTH.clear()
for t in range(0, 120, 10):
    st = judge(BAD, t, True)
check("the trace failing while another network answers THROUGH the tunnel is not a dead tunnel "
      "(www.cloudflare.com alone, or the node's resolver, being down)", not st["dead"], st)

N._EXIT_HEALTH.clear()
for t in (0, 10, 20):
    judge(BAD, t, False)
for t in (30, 60, 90):
    st = judge(BAD, t, None)
check("a probe that could not be made moves nothing — being unable to ask is not a failure",
      not st["dead"] and st["fails"] == 3, st)

N._EXIT_HEALTH.clear()
for t in (0, 10, 20, 30):
    judge(BAD, t, False)
st = judge(OK, 40, False)
check("one good pass does not move traffic back into a tunnel that just failed", st["dead"], st)
judge(BAD, 70, False)
judge(OK, 80, False)
st = judge(OK, 130, False)
check("a failure in between restarts the recovery clock", st["dead"], st)
st = judge(OK, 140, False)
check("60 s of carrying traffic again moves it back, and clears the reason", not st["dead"] and st["why"] == "", st)

# ── 2. _devexit_state ─────────────────────────────────────────────────────────────────────────────
_REAL_LINK = N._dev_link_state
N._EXIT_HEALTH.clear()
N._EXIT_HEALTH[D] = {"dead": True, "fail_since": 0, "fails": 9, "ok_since": None, "since": 0, "why": "x"}
N._dev_link_state = lambda d: "up"
check("an UP device whose tunnel is judged dead reads dead", N._devexit_state(D) == "dead", N._devexit_state(D))
check("a device with no verdict — an adopted one — reads exactly its link state", N._devexit_state("eth9") == "up")
N._dev_link_state = lambda d: "absent"
check("a device that is gone reads absent, whatever verdict it last had", N._devexit_state(D) == "absent")

# ── 3. the datapath ───────────────────────────────────────────────────────────────────────────────
ROUTE = "ip route replace default dev wgcf table 7000"
RULE = "ip rule add from 10.17.0.0/24 lookup 7000 priority 7000"
FWM = "ip rule add fwmark 7000 lookup 7000 priority 7000"
GUARD = "ip route replace prohibit default metric %d table 7000" % N.DEVEXIT_GUARD_METRIC

def lower(dead, ks, scope=None):
    calls = []
    N.run = lambda argv, **kw: (calls.append(argv if isinstance(argv, list) else [str(argv)]), _R(""))[1]
    N._dev_link_state = lambda d: "up"
    N._EXIT_HEALTH.clear()
    if dead:
        N._EXIT_HEALTH["wgcf"] = {"dead": True, "fail_since": 0, "fails": 9, "ok_since": None, "since": 0, "why": "x"}
    N._DEVEXIT["list"] = []
    ent = {"subnet": "10.17.0.0/24", "dev": "wgcf", "table": 7000, "killswitch": ks}
    smart = None
    if scope:
        ent["scope"] = scope
        smart = {"entries": [{"subnet": "10.17.0.0/24", "category": "netflix", "action": "exit",
                              "via_iface": "wgcf", "table": 7000}], "categories": ["netflix"]}
    N.reconcile_cascade({"interfaces": {}}, {"devexit": [ent]}, smart, "")
    return [" ".join(map(str, c)) for c in calls if c and c[0] == "ip"], list(N._DEVEXIT["list"])

c, rep = lower(False, False)
check("control: a live tunnel keeps its route (nothing about a healthy exit changes)", ROUTE in c and RULE in c, c)
c, rep = lower(True, False)
check("DEAD tunnel, kill-switch OFF: no route into it", ROUTE not in c, c)
check("DEAD tunnel, kill-switch OFF: no prohibit either — traffic falls through to direct", GUARD not in c, c)
check("…and the node reports the state as dead", [e.get("state") for e in rep] == ["dead"], rep)
c, rep = lower(True, True)
check("DEAD tunnel, kill-switch ON: the prohibit backstop is installed", GUARD in c, c)
check("DEAD tunnel, kill-switch ON: …with the from-rule that makes it reachable", RULE in c, c)
check("DEAD tunnel, kill-switch ON: no route into the dead tunnel", ROUTE not in c, c)
c, rep = lower(False, True, scope="rule")
check("control: a rule-scoped live tunnel keeps its route", ROUTE in c and FWM in c, c)
c, rep = lower(True, True, scope="rule")
check("rule-scoped DEAD tunnel: its route is withheld (an UP device would otherwise take it)", ROUTE not in c, c)
check("rule-scoped DEAD tunnel: …the fwmark rule stays, so the kill-switch is still reachable", FWM in c, c)
check("rule-scoped DEAD tunnel: …and still no from-rule dragging the whole subnet in", RULE not in c, c)
_ent = {"subnet": "10.17.0.0/24", "category": "netflix", "action": "exit", "via_iface": "wgcf", "table": 7000}
check("the signature does not sign the withheld route (else the band rebuilds every sync)",
      "T|7000|default|wgcf|" not in N._cascade_want_sig([], [], [dict(_ent, _noroute=True)]))

# ── 4. the drift signature ────────────────────────────────────────────────────────────────────────
_CAS = {"devexit": [{"subnet": "10.17.0.0/24", "dev": "wgcf", "table": 7000, "killswitch": False}]}
N._dev_link_state = lambda d: "up"
N._dev_gateway = lambda d, *a, **k: ""
N._EXIT_HEALTH.clear()
_alive = N._devexit_sig(_CAS)
N._EXIT_HEALTH["wgcf"] = {"dead": True, "fail_since": 0, "fails": 9, "ok_since": None, "since": 0, "why": "x"}
_dead = N._devexit_sig(_CAS)
check("a tunnel judged dead changes the routing signature, so the same sync acts on it", _alive != _dead,
      (_alive, _dead))

# ── 5. reconcile_exits reports it ─────────────────────────────────────────────────────────────────
WARP = {"priv": "cHJpdmF0ZS1rZXktcHJpdmF0ZS1rZXktcHJpdmF0ZS0=", "pub": "cHVia2V5LXB1YmtleS1wdWJrZXktcHVia2V5LXB1Yms=",
        "address": "172.16.0.2", "peer_key": "bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo=",
        "endpoint": "engage.cloudflareclient.com:2408", "account_id": "acc", "token": "tok", "account_type": "free"}
N.EXIT_DIR = tempfile.mkdtemp()
_calls = []
N.run = lambda a, **k: (_calls.append(" ".join(map(str, a))), _R(""))[1]
N._dev_link_state = lambda d: "up" if any(" up " in x for x in _calls) else "absent"
N._warp_register = lambda: (dict(WARP), "")
N._exit_trace = lambda d: dict(BAD)
N._exit_reach = lambda d, *a, **k: False
N._exit_handshake = lambda rec, dev: 0
N._exit_ping = lambda ep, *a, **k: None
N.EXIT_DEAD_AFTER_S, N.EXIT_DEAD_MIN_PROBES = 0, 2
N._EXIT_HEALTH.clear()
_want = [{"id": "aabbccdd", "device": D, "provider": "warp"}]
N.reconcile_exits(_want, {"changed": 0, "errors": []})
_r1 = next(x for x in N._EXITS["list"] if x["id"] == "aabbccdd")
check("first failed pass: not reported yet (hysteresis)", _r1.get("no_traffic") is None, _r1)
N.reconcile_exits(_want, {"changed": 0, "errors": []})
_r2 = next(x for x in N._EXITS["list"] if x["id"] == "aabbccdd")
check("once judged dead, the exit's report carries no_traffic with the reason",
      isinstance(_r2.get("no_traffic"), dict) and _r2["no_traffic"].get("why") == BAD["err"], _r2)
check("…and the routing reads the same verdict", N._devexit_state(D) == "dead", N._devexit_state(D))
check("a tunnel carrying nothing asks whether its endpoint's name has moved", _redialled == [D, D], _redialled)
check("…and the answer is acted on in the CALLING thread, never by a probe that may outlive its pass",
      _redial_main == [(D, FOUND, True)] * 2, _redial_main)
# (S9d) carrying again, still dead until EXIT_ALIVE_AFTER_S: the report says how long until traffic moves back
N._exit_trace = lambda d: dict(OK)
N.reconcile_exits(_want, {"changed": 0, "errors": []})
_r3 = next(x for x in N._EXITS["list"] if x["id"] == "aabbccdd")
check("a dead tunnel carrying again still reports no_traffic, with back_in — the seconds before traffic moves back",
      isinstance(_r3.get("no_traffic"), dict) and 0 < (_r3["no_traffic"].get("back_in") or 0) <= N.EXIT_ALIVE_AFTER_S, _r3)
check("…and only then: a tunnel still failing reports none", "back_in" not in _r2["no_traffic"], _r2)
_calls.clear()
N._dev_link_state = lambda d: "up" if any(" up " in x for x in _calls) else "absent"
N._exit_trace = lambda d: dict(OK)
_redialled.clear(); _redial_main.clear()
N._EXIT_REDIAL_AT[D] = 10 ** 10; N._EXIT_RESOLVED[D] = (__import__("time").time(), FOUND)
N.reconcile_exits(_want, {"changed": 0, "errors": []})
check("…a carrying one never does (no lookup, no `wg set`)", _redialled == [] and _redial_main == [], (_redialled, _redial_main))
check("…and a rebuilt tunnel starts with no lookup history (no rate-limit stamp, no parked answer of the old one)",
      D not in N._EXIT_REDIAL_AT and D not in N._EXIT_RESOLVED, (N._EXIT_REDIAL_AT, N._EXIT_RESOLVED))
check("a tunnel rebuilt this pass is judged from scratch, not dead by inheritance",
      N._devexit_state(D) == "up" and next(x for x in N._EXITS["list"] if x["id"] == "aabbccdd").get("no_traffic")
      is None, N._EXIT_HEALTH.get(D))

# ── 7. several failing exits cost one device's timeouts, not the sum ─────────────────────────────────────
import threading, time as _t
_calls.clear()
N.EXIT_DIR = tempfile.mkdtemp()
N._dev_link_state = lambda d: "up" if any((" up " in x and d in x) for x in _calls) else "absent"
_SLOW = {"trace": 0.8, "reach": 0.3, "ping": 0.2}          # 1.3 s a device: four in a row = 5.2 s, together ≈ 1.3 s
_raise, _stall, _judged_in = set(), set(), set()
_let_go = threading.Event()                                  # a stalled probe is out until the test lets it go (≤ 10 s)
def _trace7(d):
    if d in _raise:
        raise OSError("probe blew up")
    if d in _stall:
        _let_go.wait(10); return dict(BAD)
    _t.sleep(_SLOW["trace"]); return dict(BAD)
N._exit_trace = _trace7
N._exit_reach = lambda d, *a, **k: (_t.sleep(_SLOW["reach"]), False)[1]
N._exit_ping = lambda ep, *a, **k: (_t.sleep(_SLOW["ping"]), None)[1]
_real_judge = N._exit_judge
def _judge7(*a, **k):
    _judged_in.add(threading.current_thread() is threading.main_thread())
    return _real_judge(*a, **k)
N._exit_judge = _judge7
N.EXIT_DEAD_AFTER_S, N.EXIT_DEAD_MIN_PROBES = 0, 2
N._EXIT_HEALTH.clear()
_w7 = [{"id": "a%07d" % i, "device": "wgx-a%07d" % i, "provider": "warp"} for i in range(1, 5)]
N.reconcile_exits(_w7, {"changed": 0, "errors": []})         # pass 1 builds the four tunnels (their probes included)
_t0 = _t.time(); N.reconcile_exits(_w7, {"changed": 0, "errors": []}); _dt = _t.time() - _t0
_rows = {x["id"]: x for x in N._EXITS["list"]}
# (one after another is 5.2 s of sleeps at least, so the line sits well below it: 2.6 s was crossed under load)
check("four failing exits: the pass pays one device's timeouts (%.1f s; one after another would be 5.2 s)" % _dt,
      _dt < 4.5, _dt)
check("…every one of them is still reported and judged (dead after its second failing pass)",
      all((_rows.get(x["id"]) or {}).get("no_traffic") for x in _w7) and [x["id"] for x in N._EXITS["list"]] == [x["id"] for x in _w7],
      [(k, v.get("no_traffic")) for k, v in _rows.items()])
check("…and every verdict was taken in the calling thread (_EXIT_HEALTH is never touched by a probe thread)",
      _judged_in == {True}, _judged_in)
N._EXIT_HEALTH.clear(); _raise.add("wgx-a0000002"); _stall.add("wgx-a0000003"); N.EXIT_PROBE_BOUND_S = 1.5
# ⚠️ THE STALLED PROBE IS OUT UNTIL THE PASS HAS RETURNED (10 s at most), not 3 s: the pass had to end within 2.2 s, and
# under load it took 2.33 (1.8.9 qualification: a three-run stress of the suite). A pass that waits for it waits 10 s.
_let_go.clear()
_t0 = _t.time(); N.reconcile_exits(_w7, {"changed": 0, "errors": []}); _dt = _t.time() - _t0
_let_go.set()
_rows = {x["id"]: x for x in N._EXITS["list"]}
check("a probe that raises and one that outlasts the bound cost the pass no more than the bound (%.1f s)" % _dt, _dt < 8, _dt)
check("…each is no evidence: reported, trace empty, its verdict untouched — the others judged as usual",
      _rows["a0000002"]["trace"] == {} and _rows["a0000003"]["trace"] == {}
      and all(not (N._EXIT_HEALTH.get(d) or {}).get("fails") and not (N._EXIT_HEALTH.get(d) or {}).get("dead")
              for d in ("wgx-a0000002", "wgx-a0000003"))
      and N._EXIT_HEALTH["wgx-a0000001"]["fails"] == 1 and N._EXIT_HEALTH["wgx-a0000004"]["fails"] == 1,
      ({k: v["trace"] for k, v in _rows.items()}, {k: v.get("fails") for k, v in N._EXIT_HEALTH.items()}))
# a ping that overruns the bound loses only itself: the trace + reach evidence is already recorded
N._EXIT_HEALTH.clear(); _raise.clear(); _stall.clear(); N.EXIT_PROBE_BOUND_S = 1.5
N._exit_ping = lambda ep, *a, **k: (_t.sleep(4.0), None)[1]
N.reconcile_exits(_w7, {"changed": 0, "errors": []})
check("a ping that overruns the bound does not cost the verdict its evidence (every device counted its failure)",
      all((N._EXIT_HEALTH.get(x["device"]) or {}).get("fails") == 1 for x in _w7),
      {k: v.get("fails") for k, v in N._EXIT_HEALTH.items()})
# a later exit whose setup raises: the exits before it are still judged that pass (and the exception still propagates)
N._EXIT_HEALTH.clear(); N.EXIT_PROBE_BOUND_S = 40
N._exit_ping = lambda ep, *a, **k: None
_real_link = N._dev_link_state
def _link_boom(d):
    if d == "wgx-a0000003":
        raise ValueError("a malformed exit state")
    return _real_link(d)
N._dev_link_state = _link_boom
_boom = None
try:
    N.reconcile_exits(_w7, {"changed": 0, "errors": []})
except Exception as e:
    _boom = e
check("a later exit whose setup raises: the ones before it are still judged, and the exception still propagates",
      isinstance(_boom, ValueError) and all((N._EXIT_HEALTH.get(d) or {}).get("fails") == 1 for d in ("wgx-a0000001", "wgx-a0000002")),
      (_boom, {k: v.get("fails") for k, v in N._EXIT_HEALTH.items()}))
N._dev_link_state = _real_link
N._exit_judge = _real_judge

# concurrent pings: every raw ICMP socket gets EVERY echo reply, so a probe must take only its own, from its own server
import types
_real_sock_mod, _real_sel_mod = N.socket, N.select
class _FakeIcmp:
    def __init__(s, *a): s.q, s.t0 = [], None
    def settimeout(s, t): pass
    def sendto(s, pkt, addr):
        s.ident = int.from_bytes(pkt[4:6], "big"); s.t0 = _t.monotonic()
        ihdr = bytes([0x45]) + bytes(19)                  # a 20-byte IPv4 header, as a raw socket hands it over
        rep = lambda rid: ihdr + bytes([0, 0, 0, 0]) + rid.to_bytes(2, "big") + (1).to_bytes(2, "big")
        s.q = [(0.0, rep(s.ident), ("198.51.100.9", 0)),          # ANOTHER exit's server answering first, same ident
               (0.0, rep((s.ident + 1) & 0xFFFF), (addr[0], 0)),  # our server, someone else's ident
               (0.06, rep(s.ident), (addr[0], 0))]               # ours: 60 ms
    def recvfrom(s, n):
        at, d, frm = s.q.pop(0)
        _t.sleep(max(0.0, s.t0 + at - _t.monotonic())); return d, frm
    def close(s): pass
N.socket = types.SimpleNamespace(socket=_FakeIcmp, AF_INET=2, SOCK_RAW=3, IPPROTO_ICMP=1, gethostbyname=lambda h: h)
N.select = types.SimpleNamespace(select=lambda r, w, x, t: (r, [], []))
try:
    _ms = _REAL_PING("203.0.113.7:2408")
finally:
    N.socket, N.select = _real_sock_mod, _real_sel_mod
check("a ping takes only ITS echo reply, from the server it pinged — not another exit's (%s ms)" % _ms,
      _ms is not None and _ms >= 55, _ms)

# ── 8. a dead tunnel follows its endpoint's NAME ──────────────────────────────────────────────────────────
KP = "a2V5LWtleS1rZXkta2V5LWtleS1rZXkta2V5LWtleS0="
_dns, _runs8 = {"ips": ["198.51.100.20"]}, []
_live8 = {"ep": "198.51.100.10:51820", "key": KP}
def _gai(host, port, fam, typ):
    _dns.setdefault("asked", []).append((host, fam))
    if _dns["ips"] is None:
        raise OSError("Name or service not known")
    return [(10 if ":" in ip else 2, typ, 17, "", (ip, port)) for ip in _dns["ips"]]
def _run8(a, **k):
    _runs8.append(" ".join(map(str, a)))
    if a[1:2] == ["show"]:
        return _R("%s\t%s\n" % (_live8["key"], _live8["ep"]))
    if a[1:2] == ["set"]:
        _live8["ep"] = a[-1]
    return _R("")
def _cycle(dev, rec, now):
    return _REAL_REDIAL(dev, rec, _REAL_RESOLVE(dev, rec, now=now))
_sets = lambda: [x for x in _runs8 if " set " in x]
_real_run8, _real_kind8 = N.run, N._link_kind
N.socket = types.SimpleNamespace(getaddrinfo=_gai, AF_INET=2, SOCK_DGRAM=2)
N.run, N._link_kind = _run8, (lambda d: "awg")
N._EXIT_REDIAL_AT.clear()
_rec8 = {"peer_key": KP, "endpoint": "home.keenetic.pro:51820"}
try:
    _f1 = _cycle("wgx-home", _rec8, 1000)
    check("the router's name moved: the live peer is re-pointed at the new address, on the live device (awg, no bounce)",
          _f1 == "198.51.100.20:51820" and _sets() == ["awg set wgx-home peer %s endpoint 198.51.100.20:51820" % KP]
          and not any((" down " in x or " up " in x) for x in _runs8), (_f1, _runs8))
    check("…looked up in both families (the underlay may be v6 though the tunnel is v4-only)",
          _dns["asked"] == [("home.keenetic.pro", 0)], _dns["asked"])
    _runs8.clear(); _dns["asked"] = []
    check("…asked again 10 s later: no lookup at all (at most every EXIT_REDIAL_EVERY_S)",
          _REAL_RESOLVE("wgx-home", _rec8, now=1010) is None and not _dns["asked"], _dns["asked"])
    _f3 = _cycle("wgx-home", _rec8, 1040)
    check("…30 s later the name still says where it dials: looked up, peer untouched (the far side is just down)",
          len(_dns["asked"]) == 1 and _f3 is None and not _sets(), (_dns, _runs8))
    _runs8.clear(); _dns["ips"] = ["203.0.113.5", "198.51.100.20"]
    _f4 = _cycle("wgx-home", _rec8, 1080)
    check("…a round-robin name that still lists the dialled address: untouched (no flapping between its addresses)",
          _f4 is None and not _sets(), (_f4, _runs8))
    _runs8.clear(); _dns["ips"] = None
    _f5 = _cycle("wgx-home", _rec8, 1120)
    check("…a name that does not resolve just now: the device keeps what it has", _f5 is None and not _runs8, (_f5, _runs8))
    _runs8.clear(); _dns["ips"] = ["198.51.100.77"]; _live8["key"] = "b3RoZXItb3RoZXItb3RoZXItb3RoZXItb3RoZXItb3Q="
    _f5b = _cycle("wgx-home", _rec8, 1160)
    check("a device that does not have this peer is never `set` — `wg set … peer K endpoint` would ADD it",
          _f5b is None and not _sets(), (_f5b, _runs8))
    _live8["key"] = KP
    _runs8.clear(); _dns["asked"] = []; _dns["ips"] = ["198.51.100.99"]
    check("an IP-literal endpoint is never looked up — there is no newer answer to get",
          _REAL_RESOLVE("wgx-lit", {"peer_key": KP, "endpoint": "198.51.100.10:51820"}, now=2000) is None
          and not _dns["asked"], _dns)
    _runs8.clear(); _live8["ep"] = "[2001:db8::1]:51820"; _dns["ips"] = ["198.51.100.30", "2001:db8::1"]
    _f8 = _cycle("wgx-v6", _rec8, 2100)
    check("a v6 underlay the name still lists is current — not 'moved' to the v4 address beside it",
          _f8 is None and not _sets(), (_f8, _runs8))
    _runs8.clear(); _dns["ips"] = ["198.51.100.31", "2001:db8::2"]
    _f9 = _cycle("wgx-v6", _rec8, 2200)
    check("…and when it does move, it keeps the family it was dialling ([v6]:port)",
          _f9 == "[2001:db8::2]:51820", (_f9, _runs8))
    N._link_kind = lambda d: "wg"; _runs8.clear(); _live8["ep"] = "198.51.100.10:2408"; _dns["ips"] = ["198.51.100.99"]
    _f7 = _cycle("wgx-wg", {"peer_key": KP, "endpoint": "engage.cloudflareclient.com:2408"}, 3000)
    check("a WireGuard device is re-pointed with its own tool", _f7 == "198.51.100.99:2408"
          and _sets() == ["%s set wgx-wg peer %s endpoint 198.51.100.99:2408" % (N._wgcmd(["wg"])[0], KP)], _runs8)
    # the lookup's answer is parked for the caller, so one that lands after the probe bound is still acted on
    N._EXIT_RESOLVED.clear(); N._EXIT_REDIAL_AT.clear(); _dns["ips"] = ["198.51.100.40"]
    _REAL_RESOLVE("wgx-late", _rec8, now=4000)
    check("a lookup's answer is parked for the calling thread (a late one is acted on the next pass, not lost)",
          (N._EXIT_RESOLVED.get("wgx-late") or (0, None))[1] == ("home.keenetic.pro", "51820", ["198.51.100.40"]),
          N._EXIT_RESOLVED)
    # family: never INTO v6; a v6 tunnel whose name lost its AAAA falls back to v4
    _runs8.clear(); _live8["ep"] = "198.51.100.10:51820"; _dns["ips"] = ["2001:db8::7"]
    _f10 = _cycle("wgx-fam", _rec8, 5000)
    check("a v4 tunnel whose name answers AAAA alone (a DDNS update half done) is NOT moved into v6",
          _f10 is None and not _sets(), (_f10, _runs8))
    _runs8.clear(); _live8["ep"] = "[2001:db8::1]:51820"; _dns["ips"] = ["198.51.100.41"]
    _f11 = _cycle("wgx-fam2", _rec8, 5000)
    check("…a v6 tunnel whose name lost its AAAA falls back to v4, the family every node has",
          _f11 == "198.51.100.41:51820", (_f11, _runs8))
    # an AmneziaWG exit on userspace amneziawg-go: `ip -d link` says `tun`, `wg show` cannot reach it
    _real_run_inner = _run8
    def _run_us(a, **k):
        if a[0] != "awg" and a[1:2] in (["show"], ["set"]):
            _runs8.append(" ".join(map(str, a))); return _R("", rc=1)
        return _real_run_inner(a, **k)
    N.run, N._link_kind = _run_us, (lambda d: "")
    _runs8.clear(); _live8["ep"] = "198.51.100.10:51820"; _dns["ips"] = ["198.51.100.42"]
    _f12 = _cycle("wgx-us", {"peer_key": KP, "endpoint": "home.keenetic.pro:51820"}, 6000)
    check("an amneziawg-go device the kernel cannot name, on a record with no AWG keys: `wg` fails, `awg` re-points it",
          _f12 == "198.51.100.42:51820" and _sets() == ["awg set wgx-us peer %s endpoint 198.51.100.42:51820" % KP]
          if N._HAVE_WG else _f12 == "198.51.100.42:51820", _runs8)
finally:
    N.socket, N.run, N._link_kind = _real_sock_mod, _real_run8, _real_kind8

# ── 10. a v6 underlay that gets no answer moves to v4 (1.8.12 item 11) ───────────────────────────────────────
V6, V4 = "2606:4700:d0::a29f:c001", "162.159.192.1"
_recW = {"peer_key": KP, "endpoint": "engage.cloudflareclient.com:2408"}
N.socket = types.SimpleNamespace(getaddrinfo=_gai, AF_INET=2, SOCK_DGRAM=2)
N.run, N._link_kind = _run8, (lambda d: "wg")
_live8["key"] = KP
_WGC = N._wgcmd(["wg"])[0]
try:
    for _m in (N._EXIT_REDIAL_AT, N._EXIT_OFF_V6):
        _m.clear()
    _dns["ips"] = [V4, V6]
    _g10 = _REAL_RESOLVE("wgx-v6ok", _recW, now=7000)
    _runs8.clear(); _live8["ep"] = "[%s]:2408" % V6
    _a10 = _REAL_REDIAL("wgx-v6ok", _recW, _g10, stale=False)
    check("[10] a v6 tunnel with a live session whose name lists both families is never moved (a working v6 exit is untouched)",
          _a10 is None and not _sets() and "wgx-v6ok" not in N._EXIT_OFF_V6, _runs8)
    _runs8.clear()
    _b10 = _REAL_REDIAL("wgx-v6dead", _recW, _g10, stale=True)
    check("[10] a v6 tunnel with no session: re-pointed to the name's v4 address on the live device (`wg set`, no bounce)",
          _b10 == V4 + ":2408" and _sets() == ["%s set wgx-v6dead peer %s endpoint %s:2408" % (_WGC, KP, V4)]
          and not any((" up " in x or " down " in x) for x in _runs8), (_b10, _runs8))
    check("[10] …noted as moved off v6 (with the v6 endpoint it left), and the latency column asks that v4 address",
          (N._EXIT_OFF_V6.get("wgx-v6dead") or ("",))[0] == "[%s]:2408" % V6
          and (N._EXIT_EP_IP.get("engage.cloudflareclient.com") or (0, ""))[1] == V4, (N._EXIT_OFF_V6, N._EXIT_EP_IP))
    _runs8.clear()
    _c10 = _REAL_REDIAL("wgx-v6dead", _recW, _g10, stale=True)
    check("[10] …and silent on v4 too: back to the v6 it left (a network that blocks WARP over v4 only — review F1)",
          _c10 == "[%s]:2408" % V6 and _sets() == ["%s set wgx-v6dead peer %s endpoint [%s]:2408" % (_WGC, KP, V6)]
          and (N._EXIT_OFF_V6.get("wgx-v6dead") or ())[3:] == (True, True), (_c10, _runs8, N._EXIT_OFF_V6))
    _runs8.clear()
    _c10b = _REAL_REDIAL("wgx-v6dead", _recW, _g10, stale=True)
    check("[10] …silent there again: to v4 again, the record remembering v4 was silent once (they alternate)",
          _c10b == V4 + ":2408" and (N._EXIT_OFF_V6.get("wgx-v6dead") or ())[3:] == (False, True), (_c10b, N._EXIT_OFF_V6))
    _runs8.clear(); _live8["ep"] = "198.51.100.10:2408"
    N._EXIT_OFF_V6["wgx-a-moved"] = ("[%s]:2408" % V6, 0, 0, False, True)
    _c10e = _REAL_REDIAL("wgx-a-moved", _recW, ("home.example", "2408", ["198.51.100.42", V6]), stale=True)
    check("[10] a tunnel moved off v6 whose A record CHANGED goes to the new v4, not back to the dead v6 (verify F6)",
          _c10e == "198.51.100.42:2408" and (N._EXIT_OFF_V6.get("wgx-a-moved") or ())[3:] == (False, True),
          (_c10e, _runs8, N._EXIT_OFF_V6))
    _runs8.clear(); _live8["ep"] = "[%s]:2408" % V6
    N._EXIT_OFF_V6["wgx-aaaa-gone"] = ("[%s]:2408" % V6, 0, 0, True, True)
    _c10f = _REAL_REDIAL("wgx-aaaa-gone", _recW, ("home.example", "2408", ["198.51.100.42"]), stale=True)
    check("[10] back on v6 when the name loses its AAAA: to v4, and the record says v4 now (the row follows — verify F8)",
          _c10f == "198.51.100.42:2408" and (N._EXIT_OFF_V6.get("wgx-aaaa-gone") or ())[3] is False,
          (_c10f, N._EXIT_OFF_V6))
    _runs8.clear(); _live8["ep"] = "%s:2408" % V4
    _c10c = _REAL_REDIAL("wgx-v4own", _recW, _g10, stale=True)
    check("[10] a v4 tunnel this node never moved off v6 is never moved into v6 (a node with no v6 underlay)",
          _c10c is None and not _sets() and "wgx-v4own" not in N._EXIT_OFF_V6, (_c10c, _runs8))
    _runs8.clear(); _live8["ep"] = "[2001:db8:5::1]:2408"
    _c10d = _REAL_REDIAL("wgx-ddns6", _recW, ("home.example", "2408", ["198.51.100.66", "2001:db8:6::1"]), stale=True)
    check("[10] a v6 tunnel with no session whose name's AAAA CHANGED goes to the new v6, not to v4 (review F2)",
          _c10d == "[2001:db8:6::1]:2408" and "wgx-ddns6" not in N._EXIT_OFF_V6, (_c10d, _runs8, N._EXIT_OFF_V6))
    _runs8.clear(); _live8["ep"] = "[%s]:2408" % V6
    _d10 = _REAL_REDIAL("wgx-v6only", _recW, ("engage.cloudflareclient.com", "2408", [V6]), stale=True)
    check("[10] a v6 tunnel whose name has no v4 address keeps what it has (nothing to move to)",
          _d10 is None and not _sets() and "wgx-v6only" not in N._EXIT_OFF_V6, (_d10, _runs8))
finally:
    N.socket, N.run, N._link_kind = _real_sock_mod, _real_run8, _real_kind8

# the caller: which handshake readings ask for the move (the pass carried nothing, the name's answer is in)
N.EXIT_DIR = tempfile.mkdtemp(); _calls.clear()
N._dev_link_state = lambda d: "up" if any((" up " in x and d in x) for x in _calls) else "absent"
N._exit_trace = lambda d: dict(BAD)
N._exit_reach = lambda d, *a, **k: False
N._exit_ping = lambda ep, *a, **k: None
_w10 = [{"id": "c0ffee10", "device": "wgx-c0ffee10", "provider": "warp"}]
N._EXIT_OFF_V6["wgx-c0ffee10"] = ("[%s]:2408" % V6, 0, 0, False, False)   # left over from the device this pass rebuilds
_stale10, _real_hs10 = {}, N._exit_handshake
for _hv in (0, 100, N.EXIT_SESSION_DEAD_S + 1, None):
    N._exit_handshake = lambda rec, dev, _h=_hv: _h
    _redial_stale.clear()
    N.reconcile_exits(_w10, {"changed": 0, "errors": []})
    _stale10[_hv] = list(_redial_stale)
    if _hv == 0:
        check("[10] a rebuilt tunnel starts with no \"moved off v6\" note (what `wg` dials is picked afresh at `up`)",
              "wgx-c0ffee10" not in N._EXIT_OFF_V6, N._EXIT_OFF_V6)
N._exit_handshake = _real_hs10
check("[10] the caller asks for the move when the peer never answered or its session is gone (> 180 s) — not for a live"
      " session, nor when the handshake cannot be read", _stale10 == {0: [True], 100: [False], N.EXIT_SESSION_DEAD_S + 1: [True],
                                                                   None: [False]}, _stale10)

# the row: `underlay` only while it matters, so a healthy row is byte-identical
N._EXIT_OFF_V6.clear()
_ep10 = {"ep": "[%s]:2408" % V6}
_real_lep10 = N._exit_learned_ep
N._exit_learned_ep = lambda rec, dev: _ep10["ep"]
check("[10] never answered, dialling v6: the row says so ({via: v6}, from the pass's dump)",
      N._exit_underlay(_recW, "wgx-u", 0) == {"via": "v6"}, N._exit_underlay(_recW, "wgx-u", 0))
_asked10 = []
N._exit_learned_ep = lambda rec, dev: (_asked10.append(dev), _ep10["ep"])[1]
check("[10] a peer that has answered and was never moved: no `underlay`, and the dump is not even read",
      N._exit_underlay(_recW, "wgx-u", 42) is None and not _asked10, _asked10)
_ep10["ep"] = ""
check("[10] an endpoint the dump did not give: nothing said", N._exit_underlay(_recW, "wgx-u", 0) is None)
_now10 = __import__("time").time()
N._EXIT_OFF_V6["wgx-u"] = ("[%s]:2408" % V6, _now10 - 30, N._LOOP["n"], False, False)
check("[10] moved off v6 THIS pass: {via: v4, failed: [v6]} — v4 has not had its turn, so it is not called silent yet",
      N._exit_underlay(_recW, "wgx-u", 0) == {"via": "v4", "failed": ["v6"]}, N._exit_underlay(_recW, "wgx-u", 0))
N._LOOP["n"] += 1
check("[10] a pass later, handshaken since the move: still only v6 failed",
      N._exit_underlay(_recW, "wgx-u", 12) == {"via": "v4", "failed": ["v6"]}, N._exit_underlay(_recW, "wgx-u", 12))
N._EXIT_OFF_V6["wgx-u"] = ("[%s]:2408" % V6, __import__("time").time() - 0.8, N._LOOP["n"] - 1, False, False)
check("[10] …even 0.8 s after the move, when the floored age (1 s) reads older than the move (rig 2026-11-19)",
      N._exit_underlay(_recW, "wgx-u", 1) == {"via": "v4", "failed": ["v6"]}, N._exit_underlay(_recW, "wgx-u", 1))
N._EXIT_OFF_V6["wgx-u"] = ("[%s]:2408" % V6, _now10 - 30, N._LOOP["n"] - 1, False, False)
check("[10] a pass later and never answered — or its last handshake older than the move: v4 failed too",
      N._exit_underlay(_recW, "wgx-u", 0) == N._exit_underlay(_recW, "wgx-u", 400) == {"via": "v4", "failed": ["v6", "v4"]},
      (N._exit_underlay(_recW, "wgx-u", 0), N._exit_underlay(_recW, "wgx-u", 400)))
N._EXIT_OFF_V6["wgx-u"] = ("[%s]:2408" % V6, _now10 - 30, N._LOOP["n"], False, True)
check("[10] moved to v4 again after v4 was silent once: both failed from the move's own pass (no \"trying v4\" each cycle)",
      N._exit_underlay(_recW, "wgx-u", 400) == {"via": "v4", "failed": ["v6", "v4"]}, N._exit_underlay(_recW, "wgx-u", 400))
N._EXIT_OFF_V6["wgx-u"] = ("[%s]:2408" % V6, _now10 - 30, N._LOOP["n"] - 1, False, True)
check("[10] on v4 after an alternation, and v4 answers: only v6 failed, and the \"v4 silent once\" mark ends (a later"
      " incident is logged again — verify F7)", N._exit_underlay(_recW, "wgx-u", 12) == {"via": "v4", "failed": ["v6"]}
      and N._EXIT_OFF_V6["wgx-u"][4] is False, N._EXIT_OFF_V6)
N._EXIT_OFF_V6["wgx-u"] = ("[%s]:2408" % V6, _now10 - 30, N._LOOP["n"], True, True)
check("[10] back on v6, no answer since: {via: v6, failed: [v6, v4]}",
      N._exit_underlay(_recW, "wgx-u", 400) == {"via": "v6", "failed": ["v6", "v4"]}, N._exit_underlay(_recW, "wgx-u", 400))
check("[10] …and once v6 answers: nothing said, and the move is over (no stale note when v6 later dies again)",
      N._exit_underlay(_recW, "wgx-u", 12) is None and "wgx-u" not in N._EXIT_OFF_V6, N._EXIT_OFF_V6)
N._EXIT_OFF_V6.clear()
N._exit_learned_ep = lambda rec, dev: "[%s]:2408" % V6
N._exit_trace = lambda d: dict(OK)
N._exit_handshake = lambda rec, dev: 42
N.reconcile_exits(_w10, {"changed": 0, "errors": []})
_row10 = next(x for x in N._EXITS["list"] if x["id"] == "c0ffee10")
check("[10] a healthy exit's row carries no `underlay` (byte-identical to before)", "underlay" not in _row10, _row10)
N._exit_trace = lambda d: dict(BAD)
N._exit_handshake = lambda rec, dev: 0
N.reconcile_exits(_w10, {"changed": 0, "errors": []})
_row10 = next(x for x in N._EXITS["list"] if x["id"] == "c0ffee10")
check("[10] a never-answered one dialling v6 carries {via: v6}, read from the pass's dump",
      _row10.get("underlay") == {"via": "v6"}, _row10)
N._exit_learned_ep, N._exit_handshake = _real_lep10, _real_hs10

# ── 6. the panel ──────────────────────────────────────────────────────────────────────────────────
def issues(ks):
    node = {"name": "n1",
            "exits": [{"id": "aabbccdd", "label": "WARP", "device": "wgcf", "enabled": True, "killswitch": ks}],
            "ifaces": {"awg0": {"egress_mode": "exit", "exit_id": "aabbccdd"}}}
    snap = {"devexit": [{"dev": "wgcf", "subnet": "10.17.0.0/24", "state": "dead", "killswitch": ks}]}
    return [i["error"] for i in P._node_issues(node, snap)]
_off = issues(False)
check("dead, kill-switch OFF: one line saying the traffic is going out through the node's own IP",
      len(_off) == 1 and "stopped carrying traffic" in _off[0] and "node's own IP" in _off[0], _off)
check("…and never the down-device advice to 'bring it up' (the device is fine)",
      _off and "Bring" not in _off[0] and "is down" not in _off[0], _off)
_on = issues(True)
check("dead, kill-switch ON: says the kill-switch is holding it, never that it went direct",
      len(_on) == 1 and "kill-switch is holding" in _on[0] and "own IP" not in _on[0], _on)

# ── 9. ADOPTED devices are judged too (SOCKS5-EXIT-PLAN §5) ───────────────────────────────────────────
import socket as _so, ssl as _ssl, subprocess as _sp
_real_time9, _real_ether9, _real_run9 = N.time, N._dev_is_ether, N.run
_clk = [1000.0]
N.time = types.SimpleNamespace(time=lambda: _clk[0], monotonic=lambda: _clk[0], sleep=_t.sleep)
N.EXIT_DEAD_AFTER_S, N.EXIT_DEAD_MIN_PROBES, N.EXIT_PROBE_BOUND_S = 30, 3, 40
N.EXIT_DIR = tempfile.mkdtemp()
_up9, _ether9 = {"tun9", "eth7", "swg_q", "awg0"}, {"eth7"}
N._dev_link_state = lambda d: "up" if d in _up9 else "absent"
N._dev_is_ether = lambda d: d in _ether9
_tr9, _probed9 = {"v": dict(BAD)}, []
N._exit_trace = lambda d: (_probed9.append(d), dict(_tr9["v"]))[1]
N._exit_reach = lambda d, *a, **k: False
N._exit_ping = lambda ep, *a, **k: None
N._exit_judge = _real_judge
# the onward hop's mesh leg (swg_q), a managed interface (awg0), a network card (eth7), a device that is not there (gone0)
_DX9 = [{"subnet": "10.17.0.0/24", "dev": d, "table": 7000, "killswitch": False} for d in ("tun9", "eth7", "swg_q", "awg0", "gone0")]
def pass9(dx=_DX9, want=()):
    N.reconcile_exits(list(want), {"changed": 0, "errors": []}, devexit=dx, managed={"awg0"})
    _clk[0] += 5
try:
    N._EXIT_HEALTH.clear(); N._EXIT_PROBED_AT.clear()
    pass9()
    check("[9] an adopted point-to-point device the routing names is probed (in the pass's one batch)", _probed9 == ["tun9"], _probed9)
    check("[9] …a network card never enters _EXIT_HEALTH (T5: a probe pinned to it lies)", "eth7" not in N._EXIT_HEALTH, N._EXIT_HEALTH)
    check("[9] …nor a mesh link or an interface the node manages (the onward hop's leg has its own health)",
          not ({"swg_q", "awg0"} & set(N._EXIT_HEALTH)), sorted(N._EXIT_HEALTH))
    for _i in range(5):                      # 1005 … 1025: failing, probed every pass, not dead before 30 s
        pass9()
    check("[9] failing, it is probed EVERY pass (not the 60 s idle cadence)", _probed9 == ["tun9"] * 6, _probed9)
    check("[9] …and 25 s of failure is not dead (the same hysteresis as WARP)", N._devexit_state("tun9") == "up", N._EXIT_HEALTH.get("tun9"))
    pass9()                                  # 1030
    check("[9] 30 s / 3+ probes carrying nothing: the adopted device is judged dead", N._devexit_state("tun9") == "dead",
          N._EXIT_HEALTH.get("tun9"))
    def lower9(ks):
        calls = []
        N.run = lambda argv, **kw: (calls.append(argv if isinstance(argv, list) else [str(argv)]), _R(""))[1]
        N._DEVEXIT["list"] = []
        N.reconcile_cascade({"interfaces": {}}, {"devexit": [{"subnet": "10.17.0.0/24", "dev": "tun9", "table": 7000,
                                                              "killswitch": ks}]}, None, "")
        return [" ".join(map(str, c)) for c in calls if c and c[0] == "ip"]
    _R9 = "ip route replace default dev tun9 table 7000"
    _c = lower9(False)
    check("[9] dead adopted device, kill-switch OFF: no route into it and no prohibit — traffic goes direct",
          _R9 not in _c and GUARD not in _c, _c)
    _c = lower9(True)
    check("[9] dead adopted device, kill-switch ON: the prohibit holds it, with the from-rule that reaches it",
          _R9 not in _c and GUARD in _c and RULE in _c, _c)
    _rep9 = [e for e in N._devexit_report() if e.get("dev") == "tun9"]
    check("[9] the snapshot's devexit entry says it is dead and why (`no_traffic`) — how the panel learns it",
          _rep9 and _rep9[0].get("state") == "dead" and (_rep9[0].get("no_traffic") or {}).get("why") == BAD["err"], _rep9)
    # F5: once per device, and never for an imported exit's device (its row carries it)
    N._DEVEXIT["list"] = [{"dev": "tun9", "subnet": "10.17.0.0/24", "state": "dead"}, {"dev": "tun9", "subnet": "10.18.0.0/24", "state": "dead"},
                          {"dev": "wgx-imp", "subnet": "10.19.0.0/24", "state": "dead"}]
    N._EXIT_HEALTH["wgx-imp"] = dict(N._EXIT_HEALTH["tun9"]); _xl = N._EXITS["list"]
    N._EXITS["list"] = [{"id": "imp", "device": "wgx-imp"}]
    _rp = N._devexit_report()
    check("[9] …once per device (the panel reads one), and not for an imported exit's device (its row has it) — F5",
          [bool(e.get("no_traffic")) for e in _rp] == [True, False, False], _rp)
    N._EXITS["list"] = _xl; N._EXIT_HEALTH.pop("wgx-imp", None)
    # F1: the device blips (its service recreated it) for a pass while the routing still names it — the verdict stays
    _up9.discard("tun9"); pass9(); _up9.add("tun9")
    check("[9] a dead device that blips down for a pass keeps its verdict: back up, it is still dead (kill-switch holds) — F1",
          N._devexit_state("tun9") == "dead", N._EXIT_HEALTH.get("tun9"))
    # verify F8: …and its windows restart, so one probe after the blip cannot flip it: a dead one that had begun carrying
    # (ok_since set long ago) needs EXIT_ALIVE_AFTER_S again, not one good probe
    if "tun9" in N._EXIT_HEALTH:                        # (gone already when F1's plant is in: the check below then fails)
        N._EXIT_HEALTH["tun9"]["ok_since"] = _clk[0] - 600
    _up9.discard("tun9"); pass9(); _up9.add("tun9")
    _tr9["v"] = dict(OK); pass9(); _tr9["v"] = dict(BAD)
    check("[9] …and its windows restart across the blip: one good probe after it does not bring a dead device back — F8",
          N._devexit_state("tun9") == "dead" and (N._EXIT_HEALTH.get("tun9") or {}).get("ok_since") is not None
          and _clk[0] - N._EXIT_HEALTH["tun9"]["ok_since"] < N.EXIT_ALIVE_AFTER_S, N._EXIT_HEALTH.get("tun9"))
    _up9.discard("tun9"); pass9(); _up9.add("tun9")          # (a blip again: the recovery below is timed from scratch)
    # F8 card F1/F2: a FAILING (not yet dead) device that blips keeps its failure count and is probed again the moment it is back
    _saved9 = dict(N._EXIT_HEALTH["tun9"]) if "tun9" in N._EXIT_HEALTH else None
    N._EXIT_HEALTH["tun9"] = {"dead": False, "fail_since": _clk[0] - 25, "fails": 2, "ok_since": None, "since": 0, "why": ""}
    N._EXIT_PROBED_AT["tun9"] = _clk[0]
    _up9.discard("tun9"); pass9(); _up9.add("tun9"); _probed9.clear()
    pass9()
    check("[9] a failing device that blips is probed again the moment it is back — F8 card F1", _probed9 == ["tun9"], _probed9)
    check("[9] …and its failures kept counting across the blip, so it is judged dead (a flapping TUN cannot dodge the judge) — F8 card F2",
          N._devexit_state("tun9") == "dead", N._EXIT_HEALTH.get("tun9"))
    # …and so is a HEALTHY one: a TUN its service recreated is checked at once, not when its idle minute runs out
    N._EXIT_HEALTH["tun9"] = {"dead": False, "fail_since": None, "fails": 0, "ok_since": _clk[0] - 100, "since": 0, "why": ""}
    N._EXIT_PROBED_AT["tun9"] = _clk[0]
    _tr9["v"] = dict(OK)
    _up9.discard("tun9"); pass9(); _up9.add("tun9"); _probed9.clear()
    pass9()
    check("[9] a healthy device that blips is probed the moment it is back, not when its idle minute ends — F8 card F1",
          _probed9 == ["tun9"], _probed9)
    # s10-p2-f8 F5/F6: a device that STAYS down is judged by its downtime alone — it carries nothing, so "30 s over 3+ passes"
    # holds of it too — and no probe is spent on a device that is not there
    # review F5: …but only once it has been judged at all — a TUN named before it is first created is not "dead" when it appears
    N._EXIT_HEALTH.pop("tun9", None); N._EXIT_PROBED_AT.pop("tun9", None)
    _up9.discard("tun9"); _probed9.clear()
    for _i in range(7):                      # +0 … +30 s, never up yet
        pass9()
    check("[9] a device not yet created is not judged by its absence: no verdict, no probe — review F5",
          "tun9" not in N._EXIT_HEALTH and _probed9 == [], (N._EXIT_HEALTH.get("tun9"), _probed9))
    _up9.add("tun9"); _tr9["v"] = dict(OK); pass9()                                   # seen once, carrying
    _up9.discard("tun9"); _probed9.clear()
    for _i in range(7):                      # +0 … +30 s down
        pass9()
    _st9 = dict(N._EXIT_HEALTH.get("tun9") or {})
    _up9.add("tun9")
    check("[9] a device seen before and down for 30 s over 3+ passes is judged dead with no probe at all, and says why — F5/F6",
          _st9.get("dead") is True and _st9.get("why") == "the device is not up" and _probed9 == [], (_st9, _probed9))
    _tr9["v"] = dict(BAD)
    if _saved9 is not None:
        N._EXIT_HEALTH["tun9"] = _saved9
    _up9.discard("tun9"); pass9(); _up9.add("tun9")
    _probed9.clear(); _tr9["v"] = dict(OK)
    _n = 0
    while N._devexit_state("tun9") == "dead" and _n < 20:
        pass9(); _n += 1
    check("[9] dead, it is probed every pass, and carrying again for 60 s brings it back",
          N._devexit_state("tun9") == "up" and _probed9 == ["tun9"] * _n and _n == 13, (_n, _probed9))
    _probed9.clear()
    for _i in range(11):                     # +5 … +55 after the recovery probe
        pass9()
    check("[9] carrying, it is probed at most every 60 s (a metered proxy is not billed for a probe every 5 s)",
          _probed9 == [], _probed9)
    pass9()
    check("[9] …and again once the minute is up", _probed9 == ["tun9"], _probed9)
    # F3: a probe that answered nothing does not start the idle minute
    _tr_save, _rch_save = N._exit_trace, N._exit_reach
    N._exit_trace = lambda d: (_probed9.append(d), {})[1]; N._exit_reach = lambda d, *a, **k: None
    N._EXIT_PROBED_AT.pop("tun9", None); _probed9.clear()
    pass9(); pass9()
    check("[9] a probe that answered nothing (no trace, reach unaskable) is asked again next pass, not in a minute — F3",
          _probed9 == ["tun9", "tun9"], _probed9)
    N._exit_trace, N._exit_reach = _tr_save, _rch_save
    pass9(dx=[])
    check("[9] a device the routing no longer names loses its verdict and its probe clock (T9)",
          "tun9" not in N._EXIT_HEALTH and "tun9" not in N._EXIT_PROBED_AT, (N._EXIT_HEALTH, N._EXIT_PROBED_AT))
    # the imported reap: a removed exit's verdict and lookup history go with it
    json_ = __import__("json")
    json_.dump({"device": "wgx-deadbeef"}, open(os.path.join(N.EXIT_DIR, "deadbeef.json"), "w"))
    N._EXIT_REDIAL_AT["wgx-deadbeef"] = 1; N._EXIT_RESOLVED["wgx-deadbeef"] = (0, FOUND)
    pass9(dx=[])
    check("[9] the reap of a removed exit drops its redial clock and parked lookup (T9, §12.2 item 8)",
          "wgx-deadbeef" not in N._EXIT_REDIAL_AT and "wgx-deadbeef" not in N._EXIT_RESOLVED,
          (N._EXIT_REDIAL_AT, N._EXIT_RESOLVED))
finally:
    N.time, N._dev_is_ether, N.run = _real_time9, _real_ether9, _real_run9

# T1 — the reach probe for real, pinned to `lo`: a server that accepts and closes is a userspace stack with a dead proxy
_cd = tempfile.mkdtemp()
_crt, _key = os.path.join(_cd, "c.pem"), os.path.join(_cd, "k.pem")
_sp.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-subj", "/CN=reach", "-days", "1",
         "-keyout", _key, "-out", _crt], capture_output=True, check=True)
def _srv(tls):
    ls = _so.socket(); ls.bind(("127.0.0.1", 0)); ls.listen(8)
    ctx = None
    if tls:
        ctx = _ssl.SSLContext(_ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(_crt, _key)
    def loop():
        while True:
            try:
                c, _ = ls.accept()
            except OSError:
                return
            try:
                if ctx:
                    c = ctx.wrap_socket(c, server_side=True)
            except Exception:
                pass
            with contextlib.suppress(Exception):
                c.close()
    threading.Thread(target=loop, daemon=True).start()
    return ls, ls.getsockname()[1]
import contextlib
_ls1, _p1 = _srv(False)
_ls2, _p2 = _srv(True)
_r_close = _REAL_REACH("lo", targets=(("127.0.0.1", _p1),), timeout=2)
_r_tls = _REAL_REACH("lo", targets=(("127.0.0.1", _p1), ("127.0.0.1", _p2)), timeout=2)
_ls1.close(); _ls2.close()
check("[9] T1: a connect the far end closes without a TLS answer is NOT reach (a dead proxy behind a TUN)", _r_close is False, _r_close)
check("[9] T1: …a completed TLS handshake is (any target, all at once)", _r_tls is True, _r_tls)

# the panel joins the verdict by DEVICE for an adopted exit's `live` (an adopted device has no `snap.exits` row)
_dl = P.devexit_live({"devexit": [{"dev": "tun9", "subnet": "10.17.0.0/24", "state": "dead",
                                   "no_traffic": {"since": 1, "why": "x"}},
                                  {"dev": "tun9", "subnet": "10.18.0.0/24", "state": "dead"},
                                  {"dev": "wgx-a", "state": "up"}, "junk"]})
check("[9] panel: an adopted device's live = its state and verdict, one per device",
      _dl == {"tun9": {"state": "dead", "no_traffic": {"since": 1, "why": "x"}}, "wgx-a": {"state": "up"}}, _dl)

N._dev_link_state = _REAL_LINK

if MODE:
    if FAILS:
        print("\nperturbed (%s): CAUGHT (%d red)" % (MODE, len(FAILS)))
        sys.exit(0)
    print("\nperturbed (%s): NOTHING FAILED — this gate does not test what it claims" % MODE)
    sys.exit(1)
print(("\nFAILED: " + ", ".join(FAILS)) if FAILS else "\nAll checks passed.")
sys.exit(1 if FAILS else 0)
