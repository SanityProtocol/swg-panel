"""Self-test — MRTT calls from the server, the panel's half (1.8.14, docs/STATE.md mrtt_srv / mrtt_calls). A throwaway panel over
HTTP, a node that syncs to it, swg-sub's functions in-process, the link builders in node.

  [1] twin     the shared block is the same text in swg-panel-server and swg-sub
  [2] who      a device's entry beats its user's, a user's a group's, the upper group wins, else the server's default; one grant a
               device a node; the device sheet's switch: one entry a value, out of any other, "" back to the server's answer
  [3] setup    refused: no MRTT server, an older swg-noded, a name too short or one the MRTT app does not take, the name of a server, of
               the subscription page or above them, another node's domain. A mistyped name is corrected. Made: a key, a certificate
               openssl reads, sent to its node only; /api/state holds neither key nor certificate
  [4] links    nothing in a link before the first green report; then the same sa in the state view and in swg-sub, its pin the
               certificate's; a later red check leaves the links alone, and the name is fixed; what is only under way is no alarm
  [5] ask      a save that moves devices is refused with the count and names until confirmed: the server's, its address, a device's, a
               group's members, a group's removal, the setup's removal; one that moves nobody is not asked
  [5b] Auto    an MRTT server whose host is «Auto» (card 6): the node's address changed by a save asks, once; confirmed, the grants
               name the new one from the next sync; moved by itself (nothing to ask), one event names who needs the new link
  [6] grants   every working password with the address its link names, whatever the device was given; blocked and expired ones without
  [7] account  relayed until the node reports its id, in memory only
  [8] builders the MRTT link and Rawline's profile with sa; without it byte for byte as before
  [9] failover the failover node follows the setup, never the account; its grants name the primary's address
  [10] away    removal tells the node once more and only while it reports a setup, and puts every server back to own calls
  [11] no MRTT  the last MRTT server deleted or switched: the node takes everything away, not while it still runs one; the links are
               good again when a server comes back; the name is free for another node

Run: python3 tests/mrtt_calls_panel_selftest.py    (0 = pass)
     --perturb <name>   plant one defect (PLANTS) → its section must go RED; --perturb all runs each in turn.
"""
import base64, hashlib, importlib.machinery, importlib.util, json, os, re, shutil, ssl, subprocess, sys, tempfile, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FILES = {"panel": os.path.join(ROOT, "swg-panel-server"), "sub": os.path.join(ROOT, "swg-sub"), "js": os.path.join(ROOT, "turn-artifacts.js")}
BOTH = ("panel", "sub")

# name: (section that must go red, file(s), anchor, replacement)
PLANTS = {
    "twin": ("[1]", "sub", '                by_uid.setdefault(m, [c, "group", g])', '                by_uid[m] = [c, "group", g]'),
    "user-under-group": ("[2]", BOTH, "        for uid in ids(w.get(\"users\")):\n            by_uid.setdefault(uid, [c, \"user\", \"\"])\n", ""),
    "device-under-user": ("[2]", BOTH, "by_pid.get(pid) or by_uid.get(p.get(\"user_id\") if isinstance(p.get(\"user_id\"), str) else None) or dflt",
                          "by_uid.get(p.get(\"user_id\") if isinstance(p.get(\"user_id\"), str) else None) or by_pid.get(pid) or dflt"),
    "pick-first": ("[2]", BOTH, 'next((i for i, v in out.items() if v[0] == "server"), next(iter(out), ""))', 'next(iter(out), "")'),
    "switch-piles": ("[2]", "panel", '    if calls:\n        own = next((e for e in es if set(e["who"]) == {"peers"} and e["calls"] == calls), None)',
                     '    if calls:\n        own = None'),
    "own-name": ("[3]", "panel", '            if any(h == dom or h.endswith("." + dom) for h in _eh if h):', "            if False:"),
    "one-domain": ("[3]", "panel", '            if _n != nid and failover_rid(nodes, _n) == _n and dom in', '            if False and dom in'),
    "old-noded": ("[3]", "panel", '        if _mcalls_report((deps.get("node_snaps") or {}).get(nid)) is None:', "        if False:"),
    "key-in-state": ("[3]", "panel", '            "sa": mcalls_sa(node), "peers":', '            "sa": mcalls_sa(node), "key": rec.get("key"), "peers":'),
    "live-at-once": ("[4]", "panel", '    if rec.get("live") == dom or not _mcalls_green(rec, st):', '    if rec.get("live") == dom:'),
    "green-half": ("[4]", "panel", 'for k in ("arr", "vk")))\n\n\ndef _mcalls_absorb', 'for k in ("arr",)))\n\n\ndef _mcalls_absorb'),
    "pin-key": ("[4]", BOTH, "hashlib.sha256(ssl.PEM_cert_to_DER_cert(rec[\"cert\"])).digest()", "hashlib.sha256(rec[\"cert\"].encode()).digest()"),
    "tld": ("[3]", "panel", "[a-z0-9])?\\.){2,}[a-z]{2,63}\\Z\")      # the app's own rule", "[a-z0-9])?\\.){2,}[a-z0-9-]{2,63}\\Z\")      # the app's own rule"),
    "typo-kept": ("[3]", "panel", "            rec = dict(cur, domains=[dom])", "            rec = dict(cur, domains=[dom] + cur[\"domains\"])"),
    "sub-name": ("[3]", "panel", '            if _h and (_h == dom or _h.endswith("." + dom)):', "            if False:"),
    "listen-name": ("[3]", "panel", ' for k in ("csqtt", "wdtt") for s in (_c.get(k) or {}).values() if isinstance(s, dict)]]', " for k in () for s in ()]]"),
    "name-changes": ("[4]", "panel", '        if cur and cur.get("live") and dom != cur["live"]:', "        if False:"),
    "note-alarms": ("[4]", "panel", '    if st.get("given_err") and not (st.get("acct") and vk.get("s") == "ok"): ', '    if st.get("given_err"): '),
    "wait-alarms": ("[4]", "panel", "    if _mcalls_wait(rec, st):\n        return {}\n", ""),
    "no-such-domain": ("[4]", "panel", '    elif arr.get("s") == "bad" and rec_.get("s") != "ok":', "    elif False:"),
    "alias-forgotten": ("[4]", "panel", ' or r.get("alias") is True)', ")"),
    "ask-address": ("[5]", "panel", '("mrtt_calls" in body or "listen" in body) and mcalls_sa(nodes[nid])', '("mrtt_calls" in body) and mcalls_sa(nodes[nid])'),
    "ask-host": ("[5]", "panel", "            if _mcr:   ", "            if False:   "),
    "auto-unasked": ("[5b]", "panel", "    _auto_follow(nodes, nid, nd, snap, True)\n    return dict(nodes", "    return dict(nodes"),
    "auto-asks-twice": ("[5b]", "panel", "_mcalls_linked(_mcr, _auto_rehearse(nodes, nid, _sn), nid), ", "_mcalls_linked(_mcr, nodes, nid), "),
    "auto-silent": ("[5b]", "panel", "                if _mca and (_mcn := ", "                if False and (_mcn := "),
    "port-free": ("[3]", "panel", '        add(53, perr("MRTT calls from the server")) ', "        pass "),
    "ask-account": ("[9]", "panel", '        if give.get("remove") and body.get("confirm_calls") is not True: ', "        if False: "),
    "old-line-keeps": ("[11]", "panel", '        if inst.get("line") != "mrtt":\n            inst.pop("mrtt_calls", None) ', '        if inst.get("line") not in ("mrtt", "2.1", "", None):\n            inst.pop("mrtt_calls", None) '),
    "running-no-grants": ("[11]", "panel", "    for _pid, p, _by, pick in _mcalls_devices(roster, dict(nodes, **{rid: src}), rid):\n", "    for _pid, p, _by, pick in _mcalls_devices(roster, nodes, rid):\n"),
    "give-outlives": ("[11]", "panel", "        _csqtt_gives_drop(nid, _MCALLS_GIVE)        # a sign-in not taken", "        pass        # a sign-in not taken"),
    "ask-server": ("[5]", "panel", 'mcalls_sa(nodes[nid]) and body.get("confirm_calls") is not True:\n                _mro', "False:\n                _mro"),
    "ask-group": ("[5]", "panel", '        _mcb = _mcalls_linked(roster, nodes) if "users" in fields and body.get("confirm_calls") is not True else None', "        _mcb = None"),
    "ask-groupdel": ("[5]", "panel", '        _mcb = _mcalls_linked(roster, nodes) if body.get("confirm_calls") is not True else None\n        name =', '        _mcb = None\n        name ='),
    "ask-remove": ("[5]", "panel", '            _mvd = _mcalls_moved(_mro, _mcalls_linked(_mro, nodes, nid), {}) if body.get("confirm_calls") is not True else None', "            _mvd = None"),
    "ask-nobody": ("[5]", "panel", "    if not to and not off and not cut:\n        return None\n", ""),
    "grant-chosen-only": ("[6]", "panel", "    for _pid, p, _by, pick in _mcalls_devices(roster, dict(nodes, **{rid: src}), rid):\n",
                          "    for _pid, p, _by, pick in _mcalls_devices(roster, dict(nodes, **{rid: src}), rid):\n        if _by[pick][0] != \"server\":\n            continue\n"),
    "grant-expired": ("[6]", "panel", " or (exp and exp <= now_))\n", ")\n"),
    "who-to-node": ("[6]", "panel", '        merged.pop("mrtt_calls", None) ', '        pass '),
    "grant-host": ("[6]", "panel", '    host = _fp_bind_host(listen) or (node or {}).get("endpoint_host") or node_public_ip(snap)\n    port = listen.rsplit',
                   '    host = node_public_ip(snap)\n    port = listen.rsplit'),
    "count-cut": ("[4]", "panel", 'if by[pick][0] == "server" and not _mcalls_cut(', 'if by[pick][0] == "server" and bool('),
    "one-reason": ("[4]", "panel", '    if failover or arr.get("s") == "ok" or "port" in out or "node" in out:', '    if failover or out or arr.get("s") == "ok":'),
    "vk-net-as-signin": ("[4]", "panel", '    if k == "net":\n        return perr("this node cannot reach VK")\n', ""),
    "cname-record": ("[4]", "panel", "    if host and not _ip_literal(host) and not own_name:", "    if host and not _ip_literal(host):"),
    "give-kept": ("[7]", "panel", '        if g and st.get("given") == g["id"]:', "        if False:"),
    "js-sa": ("[8]", "js", '(sa ? "&sa=" + csqttUrlEnc(sa) : "")', '""'),
    "js-rawline": ("[8]", "js", "        if (sa) { prof.server_access = sa; prof.use_server = true; }", ""),
    "js-csqtt": ("[8]", "js", 'var sa = line === "mrtt" ? String(c.sa || "") : "";', 'var sa = "x";'),
    "fo-nofollow": ("[9]", "panel", '                  "mrtt_srv",                    # its domain', '                  # its domain'),
    "fo-own-peer": ("[9]", "panel", "            at[pick] = _mcalls_peer(src, pick, rsnap)", "            at[pick] = _mcalls_peer(node, pick, snap)"),
    "remove-forever": ("[10]", "panel", '        return {"remove": 1} if st else None', '        return {"remove": 1}'),
    "runs-on": ("[11]", "panel", "    if not isinstance(rec, dict) or not (_mcalls_here(src) or any(", "    if not isinstance(rec, dict) or not (True or any("),
    "gone-too-soon": ("[11]", "panel", ' for r in snap.get("csqtt") or [])):\n        # No setup', ' for r in ())):\n        # No setup'),
    "name-held": ("[11]", "panel", "                if not _mcalls_here(_c): ", "                if False: "),
    "remove-keeps-who": ("[10]", "panel", "                    _i.pop(\"mrtt_calls\", None)\n            _csqtt_gives_drop", "                    pass\n            _csqtt_gives_drop"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv[:-1] else ""
if MODE == "all":
    bad = []
    for name, (sec, *_r) in PLANTS.items():
        pr = subprocess.run([sys.executable, os.path.abspath(__file__), "--perturb", name], capture_output=True, text=True, timeout=600)
        ok = pr.returncode == 0 and "PERTURB OK" in pr.stdout
        print(("  RED   " if ok else "  MISS  ") + name + " → " + sec + ("" if ok else "  (got: %s)" % (pr.stdout + pr.stderr)[-400:]), flush=True)
        if not ok:
            bad.append(name)
    print("ALL PLANTS RED" if not bad else "PLANTS NOT CAUGHT: " + ", ".join(bad))
    sys.exit(1 if bad else 0)

FAILS, SECTION = [], [""]


def section(s):
    SECTION[0] = s; print(s, flush=True)


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))


TMP = tempfile.mkdtemp(prefix="mcalls-")


def source(kind):
    src = open(FILES[kind], encoding="utf-8").read()
    if MODE and (PLANTS[MODE][1] == kind or kind in PLANTS[MODE][1] and isinstance(PLANTS[MODE][1], tuple)):
        _s, _k, old, new = PLANTS[MODE]
        assert src.count(old) == 1, "plant anchor for %s matched %d times in %s — this run would measure nothing" % (MODE, src.count(old), kind)
        src = src.replace(old, new)
    path = os.path.join(TMP, os.path.basename(FILES[kind]))
    open(path, "w", encoding="utf-8").write(src)
    return path


def load(name, path):
    ld = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    try:
        ld.exec_module(m)
    except SystemExit:
        pass
    return m


os.environ["SWG_NO_REEXEC"] = "1"
SRV, SUBF, JS = source("panel"), source("sub"), source("js")
P, SUB = load("swgpanel_mcalls", SRV), load("swgsub_mcalls", SUBF)

state = os.path.join(TMP, "state"); os.makedirs(state); stats = os.path.join(TMP, "stats"); os.makedirs(stats)
NODES, USERS = os.path.join(state, "nodes.json"), os.path.join(state, "users.json")
TOK = {n: "tok-" + n + "x" * 30 for n in ("a", "b", "old", "plain", "two")}


def nrec(n, **k):
    return dict({"id": n, "name": "node-" + n, "links": {}, "ifaces": {}, "token_sha": hashlib.sha256(TOK[n].encode()).hexdigest(),
                 "endpoint_host": n + ".example.com"}, **k)


mrtt = lambda port, **k: dict({"iface": "", "listen": "0.0.0.0:%d" % port, "line": "mrtt", "fork": "mrtt", "tun_addr": "10.%d.67.1/24" % (port % 200)}, **k)
json.dump({"a": nrec("a", csqtt={"csqtt1": mrtt(46001), "csqtt2": mrtt(46002)}), "b": nrec("b", failover_of="a"),
           "old": nrec("old", csqtt={"csqtt1": mrtt(46003, listen="vpn.old.example.net:46003")}), "plain": nrec("plain"), "two": nrec("two", csqtt={"csqtt1": mrtt(46004)})}, open(NODES, "w"))
peer = lambda uid, pw, ifs=("csqtt1",), node="a", **k: dict({"user_id": uid, "title": "phone " + pw, "csqtt_password": pw, "public_key": "",
                                                             "targets": [{"node": node, "iface": i, "type": "csqtt", "ip": ""} for i in ifs]}, **k)
json.dump({"version": 1, "users": {"u1": {"name": "Ann"}, "u2": {"name": "Bob"}, "u3": {"name": "Cid", "disabled": True}},
           "groups": {"g1": {"name": "Family", "users": ["u1"]}, "g2": {"name": "Work", "users": ["u1", "u2"]}},
           "peers": {"p1": peer("u1", "pw-one"), "p2": peer("u2", "pw-two"), "p3": peer("u3", "pw-three"), "p4": peer("u2", "pw-four", expiry=1000),
                     "p5": peer("u2", "pw-five", ("csqtt1", "csqtt2")), "p9": peer("u2", "pw-nine", node="two")}}, open(USERS, "w"))
fleet = os.path.join(TMP, "fleet.json")
json.dump({"access": {"sub": {"url": "https://page.subs.example.net:8444"}}}, open(os.path.join(state, "panel-settings.json"), "w"))
json.dump({"nodes_path": NODES, "roster_path": USERS, "stats_dir": stats, "panel_settings_path": os.path.join(state, "panel-settings.json")}, open(fleet, "w"))
sys.path.insert(0, HERE)
from _panel_up import start_panel  # noqa: E402
try:
    proc, PORT = start_panel(SRV, {**os.environ, "SWG_PANEL_FLEET": fleet, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
                                   "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "",
                                   "SWG_PANEL_STATE_TTL": "0"}, os.path.join(TMP, "panel.log"))
except RuntimeError:
    shutil.rmtree(TMP, ignore_errors=True)
    raise


def req(path, data=None, token=None):
    r = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, path), data=json.dumps(data).encode() if data is not None else None,
                               headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            raw, code = resp.read(), resp.status
    except urllib.error.HTTPError as e:
        raw, code = e.read(), e.code
    try:
        return code, json.loads(raw or b"{}")
    except Exception:
        return code, {"raw": raw[:300]}


REPLY = {}                                                         # each node's last whole reply
REP = {"a": {}, "b": {}, "two": {}, "plain": {}, "old": None}      # each node's own report (None: a noded that cannot)


def sync(n, runs=None, ips=None):
    nd = json.load(open(NODES)).get(n) or {}
    snap = {"generated_at": int(time.time()), "kind": "docker", "node_ips": ips or ["203.0.113.%d" % (sorted(REP).index(n) + 1)], "interfaces": {},
            "csqtt_lines": ["2.1", "2.5", "mrtt"], "csqtt_gives": True,
            "csqtt": [{"iface": i, "line": runs or c.get("line"), "listen": c.get("listen"), "version": "2.6"} for i, c in (nd.get("csqtt") or {}).items()]}
    if REP[n] is not None:
        snap["mrtt_calls"] = REP[n]
    code, r = req("/api/node/sync", {"snapshot": snap}, TOK[n])
    REPLY[n] = r.get("data") or r
    return (r.get("data") or r).get("mrtt_calls") if code == 200 else ("HTTP", code, r)


def view(n):
    st_ = req("/api/state")[1]
    return next((x for x in ((st_.get("data") or {}).get("nodes") or []) if x.get("id") == n), {})


store = lambda: json.load(open(NODES))
roster = lambda: json.load(open(USERS))
key = lambda r: r[1].get("code")
OKS = {"s": "ok"}
green = lambda dom, **k: dict({"on": True, "domain": dom, "bind": "203.0.113.1", "acct": True, "up": {"helper": True, "dns": True},
                               "rec": OKS, "arr": OKS, "vk": OKS, "at": 1}, **k)


def sub_sa(pid, ifn="csqtt1", nid="a"):
    """What swg-sub puts into this device's link, by its own code path."""
    nd, ro = store()[nid], roster()
    sa = SUB.mcalls_sa(nd)
    by, pick = SUB.mcalls_of(ro, nd, nid, pid, ro["peers"][pid])
    return sa if sa and pick == ifn and by[pick][0] == "server" else ""


def panel_sa(pid, ifn="csqtt1", nid="a"):
    m = view(nid).get("mrtt_srv") or {}
    o = (m.get("out") or {}).get(pid) or {}
    return m.get("sa") if m.get("sa") and o.get("") == ifn and o[ifn][0] == "server" else ""


try:
    section("[1] the twin block")
    cut = lambda f: re.search(r"(?s)# ── MRTT calls from the server: who has them.*?# ── end of the shared block ──", open(f, encoding="utf-8").read()).group(0)
    check("the same text in swg-panel-server and swg-sub", cut(SRV) == cut(SUBF) and "def mcalls_sa" in cut(SRV))

    section("[2] who")
    ro = roster()
    dev = lambda mc, pid="p1", m=P: m.mcalls_of(ro, {"csqtt": {"csqtt1": dict(mrtt(1), mrtt_calls=mc), "csqtt2": mrtt(2)}}, "a", pid, ro["peers"][pid])
    ex = lambda *e: {"def": "own", "except": [{"who": w, "calls": c} for w, c in e]}
    for nm, m in (("panel", P), ("swg-sub", SUB)):
        got = [dev(None, m=m)[0]["csqtt1"], dev({"def": "server"}, m=m)[0]["csqtt1"],
               dev(ex(({"groups": ["g2"]}, "server"), ({"groups": ["g1"]}, "own")), m=m)[0]["csqtt1"],
               dev(ex(({"groups": ["g1"]}, "server"), ({"users": ["u1"]}, "own")), m=m)[0]["csqtt1"],
               dev(ex(({"users": ["u1"]}, "own"), ({"peers": ["p1"]}, "server")), m=m)[0]["csqtt1"]]
        check(nm + ": none → own; the default; the upper group; the user over the group; the device over the user", got == [
            ["own", "default", ""], ["server", "default", ""], ["server", "group", "g2"], ["own", "user", ""], ["server", "device", ""]], got)
        d5 = lambda c1, c2: m.mcalls_of(ro, {"csqtt": {"csqtt1": dict(mrtt(1), mrtt_calls=c1), "csqtt2": dict(mrtt(2), mrtt_calls=c2)}}, "a", "p5", ro["peers"]["p5"])[1]
        check(nm + ": a device on two MRTT servers has its one grant for the one that gives calls, else the first",
              [d5(None, None), d5(None, {"def": "server"}), d5({"def": "server"}, {"def": "server"})] == ["csqtt1", "csqtt2", "csqtt1"])
        bad = [m.mcalls_of(r_, n_, "a", "p1", p_)[1] for r_, n_, p_ in (
            ({}, {}, {}), ({"groups": []}, {"csqtt": {"csqtt1": dict(mrtt(1), mrtt_calls=[1])}}, ro["peers"]["p1"]),
            (ro, {"csqtt": {"csqtt1": dict(mrtt(1), mrtt_calls={"except": [1, {"who": 5}, {"who": {"groups": ["g1", 7], "peers": "x"}}]})}}, dict(ro["peers"]["p1"], targets=[3, {"node": "a", "iface": ["x"]}, {"node": "a", "iface": "csqtt1"}])))]
        check(nm + ": a hand-edited record names nobody and raises nothing", bad == ["", "csqtt1", "csqtt1"], bad)
    mc = None
    for pid in ("p1", "p2", "p4"):
        mc = P._mcalls_set_device(mc, pid, "server")
    mc = P._mcalls_set_device(mc, "p2", "own")
    check("the device's switch: one entry a value, a device in one of them only", mc == ex(({"peers": ["p1", "p4"]}, "server"), ({"peers": ["p2"]}, "own")), mc)
    check("…back to the server's answer: out of its entry, an emptied entry gone, nothing left = no setting",
          P._mcalls_set_device(mc, "p2", "") == ex(({"peers": ["p1", "p4"]}, "server"))
          and P._mcalls_set_device(ex(({"peers": ["p1"]}, "server")), "p1", "") is None)
    check("…an entry that names a user too keeps the user", P._mcalls_set_device(ex(({"peers": ["p1"], "users": ["u2"]}, "server")), "p1", "own")
          == ex(({"users": ["u2"]}, "server"), ({"peers": ["p1"]}, "own")))

    section("[3] the setup")
    for n in REP:
        sync(n)
    D = "t.calls.example"
    r = [req("/api/mrtt/calls", {"node": n, "domain": d}) for n, d in (("nope", D), ("plain", D), ("old", D), ("a", "example.com"), ("a", "a.b.example.com/x"),
                                                                      ("a", "a.example.com"), ("a", "sub_x.example.com"), ("a", "t.xn--e1afmkfd.xn--p1ai"))]
    check("refused: an unknown node, no MRTT server, an older swg-noded, a short name, junk, a server's own name, a bad label, a .рф name",
          [(c, x.get("code")) for c, x in r] == [(404, "not_found"), (400, "bad_request"), (409, "node_update")] + [(400, "bad_request")] * 5, r)
    r = [req("/api/mrtt/calls", {"node": "a", "domain": d}) for d in ("subs.example.net", "page.subs.example.net", "old.example.net")]
    check("…and the name above the subscription page's, or above the one a server's links carry", [c for c, _x in r] == [400] * 3
          and "subscription page" in str(r[0][1]) and "node-old" in str(r[2][1]), r)
    ev = view("two").get("mrtt_srv")
    check("before a setup: the state says only that the node can; one with no MRTT server says nothing; no reply key",
          ev == {"can": True} and "mrtt_srv" not in view("plain") and view("old").get("mrtt_srv") == {"can": False} and sync("a") is None, (ev, view("old").get("mrtt_srv")))
    nk = req("/api/csqtt/set", {"node": "a", "iface": "csqtt1", "mrtt_calls": {"def": "server"}})
    check("«from the server» is refused while nothing is set up", nk[0] == 400 and "Set up" in str(nk[1]), nk)
    req("/api/mrtt/calls", {"node": "a", "domain": "t.cals.example"}); dk0 = (store()["a"].get("mrtt_srv") or {}).get("dk")
    code, r = req("/api/mrtt/calls", {"node": "a", "domain": " T.Calls.Example. "})
    rec = store()["a"].get("mrtt_srv") or {}
    x = subprocess.run(["openssl", "x509", "-noout", "-checkend", str(3600 * 24 * 3600)], input=rec.get("cert") or "", capture_output=True, text=True)
    check("a mistyped name is corrected before it works: not kept, the same key", rec.get("domains") == [D] and rec.get("dk") == dk0, rec.get("domains"))
    check("made: the name in one form, a 32-digit key, a certificate good for ten years, no links yet", code == 200 and rec.get("domains") == [D]
          and re.fullmatch("[0-9a-f]{32}", rec.get("dk") or "") and x.returncode == 0 and rec.get("live") == "", (code, r, x.stderr))
    check("port 53 of that node is spoken for", [bool(P._node_ports({"node_snaps": {}}, store(), n).get(53)) for n in ("a", "two")] == [True, False])
    other = req("/api/mrtt/calls", {"node": "two", "domain": D})
    check("one domain, one node", other[0] == 400 and "already used" in str(other[1]), other)
    want = sync("a") or {}
    check("the node gets it whole", all(want.get(k) == rec.get(k) for k in ("domains", "dk", "cert", "key")) and want.get("host") == "a.example.com"
          and want.get("ready") is False, {k: str(v)[:40] for k, v in want.items()})
    check("another node gets nothing", sync("two") is None)
    raw = json.dumps(req("/api/state")[1])
    check("the state holds neither the key, nor the certificate, nor (before the links do) the tunnel's key",
          "PRIVATE KEY" not in raw and "BEGIN CERT" not in raw and rec["dk"] not in raw and rec["key"][30:60] not in raw)

    section("[4] the links")
    req("/api/csqtt/set", {"node": "two", "iface": "csqtt1", "title": "x"})
    check("no link has it yet", panel_sa("p1") == sub_sa("p1") == "" and not view("a")["mrtt_srv"]["sa"])
    for part in ({"vk": {"s": "bad", "k": "noacct"}}, {"arr": {"s": "bad", "k": "silent"}}, {"up": {"helper": True, "dns": False}}, {"err": {"k": "port", "v": "named"}}, {"domain": "x.y.zz"}):
        REP["a"] = green(D, **part); sync("a")
    check("not while one check is red, a program is down, or the report is of another name", store()["a"]["mrtt_srv"]["live"] == "", store()["a"]["mrtt_srv"]["live"])
    REP["a"] = green(D, err={"k": "port", "v": "named"}); sync("a")
    check("the reason in plain words: port 53, and who holds it", "port 53 is taken by named" in ((view("a")["mrtt_srv"].get("why") or {}).get("port") or {}).get("error", ""), view("a")["mrtt_srv"].get("why"))
    REP["a"] = green(D, acct=False, vk={"s": "bad", "k": "noacct"}, rec={"s": "bad", "k": "none"}, arr={"s": "bad", "k": "silent"}); sync("a")
    v = view("a")["mrtt_srv"]
    check("a new setup names every missing thing at once: the record and the account", sorted(v.get("why") or {}) == ["dns", "vk"] and v["ok"] == {"port": True, "arr": False, "vk": False}, v)
    check("…and the record to add: one, to the node's own name", v["records"] == [[D, "NS", "a.example.com"]], v["records"])
    REP["a"] = green(D, rec={"s": "bad", "k": "cname", "v": "a.example.com"}, arr={"s": "bad", "k": "silent"}); sync("a")
    r_ = view("a")["mrtt_srv"]["records"]
    check("…a node whose name is an alias gets a name of its own for it too", [x[1] for x in r_] == ["A", "NS"] and r_[0][0] == r_[1][2] and r_[0][2] == "", r_)
    check("…with its public address when the panel knows it", P._mcalls_records({"endpoint_host": "a.example.com"}, D, {"node_ips": ["10.0.0.5", "8.8.4.4"]}, True)[0][2] == "8.8.4.4"
          and P._mcalls_records({"endpoint_host": "8.8.4.4"}, D, {})[0] == ["ns-" + D, "A", "8.8.4.4"])
    REP["a"] = green(D, rec=dict(OKS, alias=True), arr={"s": "bad", "k": "silent"}); sync("a")
    v = view("a")["mrtt_srv"]
    check("…and keeps it once that pair of records works", v["records"] == r_ and "open port 53" in v["why"]["dns"]["error"], v)
    REP["a"] = green(D, rec={"s": "?", "k": "parent"}, arr={"s": "bad", "k": "silent"}); sync("a")
    check("a domain that does not exist is not called a right record", "does not exist" in view("a")["mrtt_srv"]["why"]["dns"]["error"], view("a")["mrtt_srv"].get("why"))
    REP["a"] = green(D); sync("a")
    v = view("a")["mrtt_srv"]
    pin = "sha256/" + base64.b64encode(hashlib.sha256(ssl.PEM_cert_to_DER_cert(rec["cert"])).digest()).decode()
    check("all green together: the links may take it; the pin is the certificate's; the order pin, dns, dk", v["live"] == D
          and v["sa"] == '{"pin":"%s","dns":"%s","dk":"%s"}' % (pin, D, rec["dk"]) and "why" not in v, v)
    check("…and still nobody has it: own calls for everybody is the start", v["n"] == 0 and panel_sa("p1") == "" and sub_sa("p1") == "")
    q = req("/api/csqtt/set", {"node": "a", "iface": "csqtt1", "mrtt_calls": ex(({"groups": ["g1"]}, "server"))["except"] and {"def": "own", "except": [{"who": {"groups": ["g1"]}, "calls": "server"}]}, "confirm_calls": True})
    check("given to a group: its member's device has it in both link makers, nobody else", q[0] == 200 and panel_sa("p1") == sub_sa("p1") == v["sa"]
          and panel_sa("p2") == sub_sa("p2") == "", (q, panel_sa("p1"), sub_sa("p1")))
    was = sub_sa("p1")
    q = req("/api/csqtt/set", {"node": "a", "iface": "csqtt1", "mrtt_calls": {"def": "own", "except": [{"who": {"groups": ["g1"], "peers": ["p3", "p4"]}, "calls": "server"}]}, "confirm_calls": True})
    check("a blocked user's and an expired device are not counted as cut", q[0] == 200 and view("a")["mrtt_srv"]["n"] == 1, (q, view("a")["mrtt_srv"]["n"]))
    req("/api/csqtt/set", {"node": "a", "iface": "csqtt1", "mrtt_calls": {"def": "own", "except": [{"who": {"groups": ["g1"]}, "calls": "server"}]}, "confirm_calls": True})
    REP["a"] = green(D, vk={"s": "bad", "k": "vk", "v": "session"}); sync("a")
    n_ = view("a")
    check("a later red check: the link stays, the Overview names the reason and how many devices", sub_sa("p1") == panel_sa("p1") == was
          and any("VK does not take this sign-in any more" in str(i) and "cannot connect: 1" in str(i) for i in n_.get("issues") or []), n_.get("issues"))
    REP["a"] = green(D, vk={"s": "bad", "k": "net"}); sync("a")
    check("…a node that cannot reach VK is not told to sign in again", any("cannot reach VK" in str(i) and "sign in" not in str(i) for i in view("a").get("issues") or []), view("a").get("issues"))
    REP["a"] = green(D); sync("a")
    check("…and green again: no issue", not any("MRTT" in str(i) for i in view("a").get("issues") or []))
    a1 = req("/api/mrtt/calls", {"node": "a", "domain": "n.calls.example", "confirm_calls": True}); a2 = req("/api/mrtt/calls", {"node": "a", "domain": D})
    check("the name links carry is fixed; the same one again is no change", key(a1) == "name_fixed" and a2[0] == 200 and store()["a"]["mrtt_srv"]["domains"] == [D], (a1, a2))
    REP["a"] = green(D, given="g", given_err="import"); sync("a"); v = view("a")["mrtt_srv"]
    check("a new sign-in refused beside an account that works: said there, no alarm", "goes on working" in (v.get("note") or {}).get("error", "") and "why" not in v, v)
    REP["a"] = green(D, given="g", given_err="import", acct=False, vk={"s": "bad", "k": "noacct"}); sync("a"); v = view("a")["mrtt_srv"]
    check("…with none that works it is the reason", "did not take" in ((v.get("why") or {}).get("vk") or {}).get("error", "") and "note" not in v, v)
    for part, word in (({"err": {"k": "fetching", "v": "x"}}, "downloading"), ({"on": False}, "waiting")):
        REP["a"] = green(D, **part); sync("a"); v = view("a")["mrtt_srv"]
        check("under way, not broken: " + word, word in (v.get("wait") or {}).get("error", "") and "why" not in v and not any("MRTT" in str(i) for i in view("a").get("issues") or []), v)
    REP["a"] = green(D); sync("a")

    section("[5] asked first")
    S = lambda **k: req("/api/csqtt/set", dict({"node": "a", "iface": "csqtt1"}, **k))
    m1 = S(mrtt_calls={"def": "server"})
    check("the server's default: refused with the count and the names, nothing saved", m1[0] == 409 and key(m1) == "mrtt_calls_move" and m1[1]["data"]["to"] == 4
          and m1[1]["data"]["off"] == 0 and "Bob · phone pw-two" in m1[1]["data"]["names"] and store()["a"]["csqtt"]["csqtt1"]["mrtt_calls"]["def"] == "own", m1)
    m2 = S(mrtt_calls={"def": "own", "except": [{"who": {"users": ["u1"]}, "calls": "server"}]})
    check("the same device by another road moves nobody: saved without a question", m2[0] == 200, m2)
    m4 = S(listen="vpn2.example.com:46001"); m5 = S(listen="0.0.0.0:46001")
    check("the server's address changed: asked, for MRTT refuses the old link's; nothing saved. The same address: not asked", key(m4) == "mrtt_calls_move"
          and [m4[1]["data"].get(k) for k in ("to", "off", "cut")] == [0, 0, 1] and m5[0] == 200 and store()["a"]["csqtt"]["csqtt1"]["listen"] == "0.0.0.0:46001", (m4, m5))
    h1, h2 = (req("/api/nodes/update", {"id": "a", "endpoint_host": h}) for h in ("other.example.com", "a.example.com"))
    check("…and the node's own, which a server with none of its own is dialled by", key(h1) == "mrtt_calls_move" and h1[1]["data"]["cut"] == 1 and h2[0] == 200
          and store()["a"]["endpoint_host"] == "a.example.com", (h1, h2))
    m3 = S(title="renamed")
    check("a save about something else is never asked", m3[0] == 200 and store()["a"]["csqtt"]["csqtt1"].get("mrtt_calls"), m3)
    Dv = lambda pid, calls, **k: req("/api/mrtt/calls/device", dict({"node": "a", "iface": "csqtt1", "peer": pid, "calls": calls}, **k))
    d1, d2, d3 = Dv("p2", "server"), Dv("p2", "server", confirm_calls=True), Dv("p1", "own")
    check("a device's own switch: asked, then its own", key(d1) == "mrtt_calls_move" and d2[0] == 200 and sub_sa("p2") == panel_sa("p2") != "" and key(d3) == "mrtt_calls_move"
          and d3[1]["data"]["off"] == 1 and view("a")["mrtt_srv"]["out"]["p2"]["csqtt1"] == ["server", "device", ""], (d1, d2, d3))
    check("…a device that is not on this server is refused, and junk", Dv("p9", "server")[0] == 404 and Dv("p2", "maybe")[0] == 400)
    S(mrtt_calls={"def": "own", "except": [{"who": {"groups": ["g1"]}, "calls": "server"}]}, confirm_calls=True)
    g1 = req("/api/groups/update", {"id": "g1", "add": ["u2"]})
    check("a group's new member: refused with the count, not a member yet", key(g1) == "mrtt_calls_move" and g1[1]["data"]["to"] == 3 and roster()["groups"]["g1"]["users"] == ["u1"], g1)
    g2 = req("/api/groups/update", {"id": "g2", "remove": ["u2"]}); g3 = req("/api/groups/update", {"id": "g1", "name": "Home"})
    check("…a group no server names, or a new name: not asked", g2[0] == 200 and g3[0] == 200, (g2, g3))
    g4 = req("/api/groups/delete", {"id": "g1"})
    check("a group's removal: refused, still there", key(g4) == "mrtt_calls_move" and g4[1]["data"]["off"] == 1 and "g1" in roster()["groups"], g4)
    g5 = req("/api/groups/update", {"id": "g1", "add": ["u2"], "confirm_calls": True})
    check("confirmed: done, and the devices moved", g5[0] == 200 and sub_sa("p2") != "", g5)
    rm = req("/api/mrtt/calls", {"node": "a", "remove": True})
    check("the setup's removal: refused, still there", key(rm) == "mrtt_calls_move" and rm[1]["data"]["off"] == 4 and "mrtt_srv" in store()["a"], rm)

    section("[5b] a host on Auto")
    S(mrtt_calls={"def": "own", "except": [{"who": {"peers": ["p1"]}, "calls": "server"}]}, confirm_calls=True)
    NEED = "Calls from the server: these devices need the new MRTT link"
    evs = lambda: [e for e in (json.loads(x) for x in open(os.path.join(state, "events.jsonl"))) if e.get("verb") == NEED]
    at = lambda: store()["a"]["csqtt"]["csqtt1"]["listen"]
    gr = lambda r: (((r or {}).get("grants") or {}).get("pw-one") or {}).get("peer")
    a1 = S(listen="0.0.0.0:46001", host_auto=True)
    check("Auto picked, the address its links carry stays: not asked", a1[0] == 200 and at() == "a.example.com:46001" and store()["a"]["csqtt"]["csqtt1"].get("host_auto") is True, (a1, at()))
    Ad = lambda h, **k: req("/api/nodes/update", dict({"id": "a", "endpoint_host": h}, **k))
    a2 = Ad("other.example.com")
    check("the node's address changed in Settings: asked with the one device it cuts, nothing saved", key(a2) == "mrtt_calls_move"
          and [a2[1]["data"].get(k) for k in ("to", "off", "cut")] == [0, 0, 1] and store()["a"]["endpoint_host"] == "a.example.com", a2)
    a3 = Ad("other.example.com", confirm_calls=True); a4 = Ad("other.example.com")
    check("confirmed: saved; the same address once more before the node's next sync: not asked again", a3[0] == a4[0] == 200, (a3, a4))
    was = sub_sa("p1"); w = sync("a")
    check("the next sync: the record and the grant name the new address together, the link's sa is the same", at() == "other.example.com:46001"
          and gr(w) == "other.example.com:46001" and was == sub_sa("p1") != "", (at(), gr(w)))
    e1 = evs(); sync("a")
    check("…one event names the device, and no more", len(e1) == len(evs()) == 1 and "Ann · phone pw-one" in str(e1) and "pw-two" not in str(e1), e1)
    s_ = store(); s_["a"].update(endpoint_host="8.8.8.8", endpoint_host_auto=True); s_["a"]["csqtt"]["csqtt1"]["listen"] = "8.8.8.8:46001"; json.dump(s_, open(NODES, "w"))
    w0 = [gr(sync("a", ips=["8.8.8.8"])), len(evs())]
    for _i in range(P.INGRESS_FOLLOW_SYNCS):
        w = sync("a", ips=["8.8.4.4"])
    check("the box's address moved by itself: the grant follows, and the event says who needs the new link", w0 == ["8.8.8.8:46001", 1] and gr(w) == at() == "8.8.4.4:46001"
          and len(evs()) == 2 and "Ann · phone pw-one" in str(evs()[-1]), (w0, gr(w), at(), evs()))
    Ad("a.example.com", confirm_calls=True); S(listen="0.0.0.0:46001", host_auto=False, confirm_calls=True); sync("a")
    check("Auto off again: its own host", at() == "0.0.0.0:46001" and "host_auto" not in store()["a"]["csqtt"]["csqtt1"], at())

    section("[6] the grants")
    S(mrtt_calls=None, confirm_calls=True)
    g = (sync("a") or {}).get("grants") or {}
    check("every working password, though every device is on its own calls; a blocked user's and an expired device's have none",
          sorted(g) == ["pw-five", "pw-one", "pw-two"], sorted(g))
    check("…each for the address its link names", g.get("pw-one") == {"peer": "a.example.com:46001", "exp": 0} and view("a")["mrtt_srv"]["peers"]["csqtt1"] == "a.example.com:46001", g)
    nd = store()["a"]; nd["csqtt"]["csqtt1"]["listen"] = "198.51.100.7:46009"
    check("…a server that listens on one address: that one, as swg-sub's link", P._mcalls_peer(nd, "csqtt1", {}) == "198.51.100.7:46009" == "%s:%s" % (
        SUB._bind_ip_of(nd["csqtt"]["csqtt1"]["listen"]), 46009))
    S(mrtt_calls={"def": "server"}, confirm_calls=True); sync("a")
    c1 = (REPLY["a"].get("csqtt") or {}).get("csqtt1") or {}
    check("…and who chose what stays on the panel", "passwords" in c1 and "mrtt_calls" not in c1 and "mrtt_calls" in store()["a"]["csqtt"]["csqtt1"], sorted(c1))
    S(mrtt_calls=None, confirm_calls=True)

    section("[7] the VK account")
    A = lambda **k: req("/api/mrtt/calls/account", dict({"node": "a"}, **k))
    check("junk is refused; a node with no setup too", A(cookies="nope")[0] == 400 and A(token="x")[0] == 400 and req("/api/mrtt/calls/account", {"node": "two", "cookies": "remixsid=1"})[0] == 404)
    code, r = A(cookies="remixsid=SECRETCOOKIE")
    gv = (sync("a") or {}).get("give") or {}
    check("given: in the node's reply, again until it is taken", code == 200 and gv.get("cookies") == "remixsid=SECRETCOOKIE" and ((sync("a") or {}).get("give") or {}).get("id") == gv.get("id"), (code, r))
    files = "".join(open(os.path.join(d, f), errors="replace").read() for d, _s, fs in os.walk(TMP) for f in fs if not f.startswith("swg-") and f != "turn-artifacts.js")
    check("…in no file, no state, no log", "SECRETCOOKIE" not in files and "SECRETCOOKIE" not in json.dumps(req("/api/state")[1]))
    REP["a"] = green(D, given=gv.get("id")); w = sync("a") or {}
    check("…taken: gone", "give" not in w and "give" not in (sync("a") or {}), w.get("give"))

    section("[8] the link builders")
    js = ("global.window=global;require(%s);const T=global.SWGTurn||window.SWGTurn;const c={host:'1.2.3.4',port:'46000',password:'p',name:'N'};const sa=%s;"
          "const l=(x,e,n,i)=>{const a=T.csqttArtifact(Object.assign({},c,x),e,n,i);return a.src||a.text};"
          "console.log(JSON.stringify({m0:l({},'csqtt','mrtt'),m1:l({sa},'csqtt','mrtt'),r0:l({},'rawline','mrtt'),r1:l({sa},'rawline','mrtt'),c0:l({},'csqtt','2.5','csqttapp'),c1:l({sa},'csqtt','2.5','csqttapp')}))"
          % (json.dumps(JS), json.dumps(v["sa"])))
    pr = subprocess.run(["node", "-e", js], capture_output=True, text=True, timeout=60)
    o = json.loads(pr.stdout) if pr.returncode == 0 else {}
    un = lambda t: json.loads(base64.urlsafe_b64decode(t.split("/add/")[1] + "==="))
    from urllib.parse import parse_qs
    check("MRTT: the same link with the sa before the name; without it, as before", o.get("m0") == "mrtt:connect?v=2&host=1.2.3.4&peer=46000&password=p&name=N"
          and parse_qs(o["m1"].split("?")[1]).get("sa") == [v["sa"]] and re.sub(r"&sa=[^&]*", "", o["m1"]) == o["m0"], (pr.stderr[-300:], o.get("m0"), o.get("m1")))
    r0, r1 = un(o["r0"]), un(o["r1"])
    check("Rawline: provider vk, the server's access, used; without it VK Teams, as before", r0 == {"type": "mrtt", "tag": "N", "server": "1.2.3.4", "server_port": 46000, "password": "p", "provider": "teams"}
          and r1 == dict(r0, provider="vk", server_access=v["sa"], use_server=True), (r0, r1))
    check("a csqtt link never carries one", o["c0"] == o["c1"], (o["c0"], o["c1"]))

    section("[9] a failover node")
    S(mrtt_calls={"def": "server"}, confirm_calls=True)
    am = A(remove=True)
    check("the account's removal cuts these devices: asked first", key(am) == "mrtt_calls_move" and am[1]["data"]["off"] == 5 and "give" not in (sync("a") or {}), am)
    A(token="vk1.a." + "z" * 40)
    REP["b"] = {"on": True, "domain": D, "acct": False, "up": {"helper": True, "dns": True}, "at": 1}
    sync("b"); wb = sync("b") or {}
    sb = store()["b"].get("mrtt_srv")
    check("it follows the setup whole", sb == store()["a"]["mrtt_srv"] and wb.get("key") == sb["key"], str(sb)[:200])
    check("…never the account", "give" not in wb and "zzzz" not in json.dumps(wb))
    check("…its grants name the primary's address, which the links carry", (wb.get("grants") or {}).get("pw-one", {}).get("peer") == "a.example.com:46001", wb.get("grants"))
    iss = [str(i) for i in view("b").get("issues") or [] if "MRTT" in str(i)]
    check("…and it says what is missing before anybody needs it", len(iss) == 1 and "no VK account" in iss[0] and "after a switch" in iss[0], iss)
    check("its own account may be given; its setup is the primary's", req("/api/mrtt/calls/account", {"node": "b", "cookies": "remixsid=2"})[0] == 200
          and key(req("/api/mrtt/calls", {"node": "b", "domain": "q.calls.example"})) == "failover_read_only")

    section("[10] away")
    rm = req("/api/mrtt/calls", {"node": "a", "remove": True, "confirm_calls": True})
    check("confirmed: the record goes, every server is back on own calls", rm[0] == 200 and "mrtt_srv" not in store()["a"]
          and not any("mrtt_calls" in c for c in store()["a"]["csqtt"].values()) and sub_sa("p1") == "", rm)
    first = sync("a"); REP["a"] = {}
    check("the node is told while it still reports one, then nothing", first == {"remove": 1} and sync("a") is None, first)
    fb = sync("b"); REP["b"] = {}
    check("…and its failover node", fb == {"remove": 1} and sync("b") is None and "mrtt_srv" not in store()["b"], fb)

    section("[11] no MRTT server left")
    E = "e.calls.example"
    req("/api/mrtt/calls", {"node": "a", "domain": E}); fb = sync("b") or {}
    check("set up again: a sign-in given before and never taken is not handed over", "domains" in fb and "give" not in fb, fb.get("give"))
    REP["a"] = green(E); sync("a"); REP["b"] = green(E); sync("b")
    S(mrtt_calls={"def": "server"}, confirm_calls=True)
    sa1, tk = sub_sa("p1"), {"node": "two", "domain": E}
    nd = store()["a"]["csqtt"]["csqtt2"]; q = req("/api/csqtt/set", {"node": "a", "iface": "csqtt2", "mrtt_calls": {"def": "server"}, "confirm_calls": True})
    q2 = req("/api/csqtt/set", {"node": "a", "iface": "csqtt2", "fork": "csqtt", "line": "2.1"})
    check("a switch to 2.1 takes who gets them along: back on MRTT nobody moves unasked", q[0] == q2[0] == 200 and "mrtt_calls" not in store()["a"]["csqtt"]["csqtt2"]
          and "line" not in store()["a"]["csqtt"]["csqtt2"], (q, q2, store()["a"]["csqtt"]["csqtt2"]))
    s_ = store(); s_["a"]["csqtt"]["csqtt2"] = nd; json.dump(s_, open(NODES, "w"))
    check("set up again, and one server deleted of two: it goes on", E in sa1 and req("/api/csqtt/delete", {"node": "a", "iface": "csqtt2"})[0] == 200
          and "grants" in (sync("a") or {}) and key(req("/api/mrtt/calls", tk)) == "bad_request", sa1)
    nd = store(); mine = nd["a"]["csqtt"]["csqtt1"]; nd["a"]["csqtt"]["csqtt1"] = dict(mine, line="2.5", fork="csqtt"); json.dump(nd, open(NODES, "w"))
    w1, w2 = sync("a", runs="mrtt"), sync("a")
    check("the last one on csqtt again: all of it away, once it runs that and not before", "remove" not in (w1 or {}) and "domains" in (w1 or {}) and w2 == {"remove": 1}, (w1, w2))
    check("…until then its devices keep their right to a call", "pw-one" in ((w1 or {}).get("grants") or {}), w1)
    fb = sync("b", runs="2.5"); REP["a"] = REP["b"] = {}
    check("…on the failover node too, and then nothing more is said", fb == {"remove": 1} and sync("a") is None and sync("b", runs="2.5") is None, fb)
    check("…no alarm for it", not any("MRTT" in str(i) for n in ("a", "b") for i in view(n).get("issues") or []))
    nd = store(); nd["a"]["csqtt"]["csqtt1"] = mine; json.dump(nd, open(NODES, "w"))
    check("back on MRTT: the node gets the setup again, the same links", (sync("a") or {}).get("domains") == [E] and sub_sa("p1") == sa1 and key(req("/api/mrtt/calls", tk)) == "bad_request")
    dl = req("/api/csqtt/delete", {"node": "a", "iface": "csqtt1"}); mv = req("/api/mrtt/calls", tk)
    check("deleted: another node may take the name, and the record here goes", dl[0] == 200 and mv[0] == 200 and "mrtt_srv" not in store()["a"]
          and store()["two"]["mrtt_srv"]["domains"] == [E], (dl, mv))
except Exception as exc:          # a crash is its section's FAIL: the verdict below still runs
    import traceback
    traceback.print_exc()
    check("%s ran to its end" % SECTION[0], False, repr(exc))
finally:
    proc.terminate()
    try:
        proc.wait(5)
    except Exception:
        proc.kill()
    if FAILS and not MODE:
        print("".join(open(os.path.join(TMP, "panel.log"), errors="replace").readlines()[-25:]))
    shutil.rmtree(TMP, ignore_errors=True)

print()
if MODE:
    red = sorted({s_.split(" ")[0] for s_, _ in FAILS})
    ok = PLANTS[MODE][0] in red
    print("PERTURB %s (%s) — red: %s" % ("OK" if ok else "FAILED", MODE, red))
    sys.exit(0 if ok else 1)
if FAILS:
    print("FAILED: " + "; ".join("%s %s" % f for f in FAILS)); sys.exit(1)
print("ALL PASS"); sys.exit(0)
