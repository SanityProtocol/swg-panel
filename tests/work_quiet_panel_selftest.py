#!/usr/bin/env python3
"""Self-test — while a server is worked on, what the work causes is not an alarm (1.8.14 card 14, the server's side).

An update, a re-install or a convert takes services down, swaps the datapath and stops the node's reports for a while, and
every one of those had an alarm of its own. box_work answers "is that what is going on", and each reader asks it.

  [1] word     running with a sign of life in 5 minutes, or a good end up to 2 minutes old: the state's own word; "uptodate", a failure,
               an interruption, silence, or longer ago: None. An Update request counts; the panel's own box covers the node
               on it, never the other way round, and never that node's own failure; "starting" after the panel's start
  [2] issues   what the box runs is left out while there is a word and is back after it; what the panel's own records say stays; an
               operator's restart silences its own interface or service only, the panel's automatic start silences nothing
  [3] record   missing / broken / lost interfaces, blocking that did not load, "repair node": empty meanwhile; a command's error only
               while the work runs; the word is published; another node, broken at the same time, says everything
  [4] exits    a node that exits through the one being worked on is not told it is offline
  [5] host     the panel's own services and datapath: empty while its box is worked on and for a minute after it asked its root helper
  [6] rest     a fleet nobody works on is published byte for byte as before the change
  [7] webhook  silent during the work and back in time: no event; still silent when the quiet ends: node.offline then; a
               failed update: at once; the panel's own restart: none for a node that comes back, none lost for one that does not
  [8] start    the panel's automatic start of a down interface waits while the work runs, and its tries are not used up

Run: python3 tests/work_quiet_panel_selftest.py      (0 = pass)
     --perturb <name>   plants one regression and expects RED in its section (PLANTS below)
"""
import contextlib, copy, importlib.machinery, importlib.util, json, os, shutil, subprocess, sys, tempfile, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
BASE = "7086b0e1"      # the last commit before the change
PLANTS = {   # name: (section, anchor, replacement)
    "nograce":   ("[1]", "return state if age <= PROC_GRACE else None\n    return state if state in WORK_DONE", "return state\n    return state if state in WORK_DONE"),
    "forever":   ("[1]", "state in WORK_DONE and age <= WORK_SETTLE else None", "state in WORK_DONE else None"),
    "uptodate":  ("[1]", 'WORK_DONE = ("reinstalled",', 'WORK_DONE = ("uptodate", "reinstalled",'),
    "guessed":   ("[1]", 'None if ps.get("guess") else _work_word(', '_work_word('),
    "failhost":  ("[1]", '    if st in PROC_INPROGRESS or st.endswith(("-failed", "-aborted")) or st == "failed":\n        return None ', '    if False:\n        return None '),
    "anyhost":   ("[1]", "    if host and snap_is_local(snap):", "    if host:"),
    "loud":      ("[2]", "    runs = (lambda e: None) if work else issues.append", "    runs = issues.append"),
    "mute":      ("[2]", "    issues = []\n    runs = (lambda e: None) if work else issues.append", "    if work: return []\n    issues = []\n    runs = issues.append"),
    "askedauto": ("[2]", 'set(c.get("iface_start") or {}) - set(c.get("iface_autostart") or {})', 'set(c.get("iface_start") or {})'),
    "missing":   ("[3]", '"missing_ifaces": {} if _work else', '"missing_ifaces":'),
    "heldkey":   ("[3]", 'if m.get("key_blob") and i in (snap.get("ifaces_awaiting_key") or ())', 'if False'),
    "allkeys":   ("[3]", 'if m.get("key_blob") and i in (snap.get("ifaces_awaiting_key") or ())', 'if m.get("key_blob")'),
    "askcreate": ("[2]", 'for k in ("restart", "iface_stop") for i in', 'for k in ("restart", "iface_stop", "create", "delete") for i in'),
    "startfrac": ("[1]", "PANEL_STARTED = int(time.time())", "PANEL_STARTED = time.time()"),
    "declnode":  ("[5]", "                        if not PANEL_DECLARATIVE:\n", "                        if True:\n"),
    "declold":   ("[5]", '                            _c.pop("proc_status"); _hit = True', "                            pass"),
    "repair":    ("[3]", '"repairable": not _work and bool(', '"repairable": bool('),
    "blockerr":  ("[3]", "if online and not _work else {}", "if online else {}"),
    "cmderr":    ("[3]", "{} if _proc_inprogress(_work) else (snap", "{} if _work else (snap"),
    "exitsoff":  ("[4]", "t not in _works and ", ""),
    "hostloud":  ("[5]", '"panel_services": None if _hquiet else', '"panel_services":'),
    "netctl":    ("[5]", "        _NETCTL_ASKED[0] = time.time()\n", ""),
    "needsup":   ("[2]", 'runs(perr("the torrent policy needs a node update', 'issues.append(perr("the torrent policy needs a node update'),
    "always":    ("[6]", '**({"work": _work, "work_ifaces":', '**({"work": _work}), **({"work_ifaces":'),
    "cards":     ("[3]", '**_missing_ifaces(c, snap, _ivk_now), **_ghost_ifaces(', '**_ghost_ifaces('),
    "hookloud":  ("[7]", "held = None if online else box_work(", "held = None and box_work("),
    "hooklost":  ("[7]", "                        state[nid] = not said\n", "                        pass\n"),
    "hookold":   ("[7]", "                        state[nid] = not said\n", "                        state[nid] = True\n"),
    "nomark":    ("[7]", "                    marks[nid] = not online\n", "                    pass\n"),
    "flood":     ("[7]", "state.get(nid, online and not said)", "state.get(nid, not said)"),
    "cameback":  ("[7]", "state.get(nid, online and not said)", "state.get(nid, online)"),
    "markstart": ("[7]", 'if nid not in state and held != "starting":', "if nid not in state:"),
    "markstay":  ("[7]", "_offline_said(deps, {n: False for n in nodes_load(deps[\"nodes_path\"])})", "pass"),
    "marksave":  ("[7]", "            hit = True\n        if hit:\n            nodes_save(", "            hit = True\n        if True:\n            nodes_save("),
    "ghostmark": ("[7]", "            if c is None or bool(", "            if c is None: c = nodes.setdefault(nid, {})\n            if bool("),
    "hookforget": ("[7]", "state[nid] = not said\n                    continue\n", "state[nid] = not said\n                    state[nid] = online; continue\n"),
    "startnow":  ("[8]", '            or _proc_inprogress(box_work(node, snap, None, host_work(Handler.deps)))', "            or False"),
    "startover": ("[8]", '            or _proc_inprogress(box_work(node, snap, None, host_work(Handler.deps)))', "            or bool(box_work(node, snap, None, host_work(Handler.deps)))"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
SECTION, FAILS = [""], []
def section(s):
    SECTION[0] = s; print(s, flush=True)
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:500]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))

SRC = open(os.path.join(ROOT, "swg-panel-server"), encoding="utf-8").read()
for _n, (_s, _o, _r) in PLANTS.items():
    if SRC.count(_o) != 1:
        sys.exit("plant %s: its anchor is there %d times" % (_n, SRC.count(_o)))
if MODE:
    SRC = SRC.replace(PLANTS[MODE][1], PLANTS[MODE][2])
TMP = tempfile.mkdtemp(prefix="work-quiet-")
os.environ["SWG_PANEL_FLEET"] = os.path.join(TMP, "none.json")
os.environ["SWG_PANEL_UNITS"] = "panel:swg-none.service"          # a unit that is not there: a reading, never this machine's own
def load(name, src):
    p = os.path.join(TMP, name + ".py"); open(p, "w", encoding="utf-8").write(src)
    shutil.copy(os.path.join(ROOT, "VERSION"), TMP)
    ld = importlib.machinery.SourceFileLoader(name, p); m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    with contextlib.suppress(SystemExit):
        ld.exec_module(m)
    return m

HOSTN = os.uname().nodename
def sick(host, **kw):
    """A report in which everything the work can cause is wrong at once."""
    return {"hostname": host, "kind": "baremetal", "noded_version": "t", "generated_at": int(time.time()), "node_ips": ["203.0.113.9"],
            "interfaces": {"awg0": {"down": True, "meta": {}, "peers": []}, "awg1": {"stopped": True, "meta": {}, "peers": []},
                           "awg2": {"boot_persist": False, "meta": {"listen_port": 51820, "subnet": "10.8.2.0/24"}, "peers": []}},
            "turn_proxies": [{"service": "vk-turn-proxy-a.service", "flapping": 9, "flapping_for": 120}, {"service": "vk-turn-proxy-b.service", "running": False}],
            "datapath": {"awg": {"needed": True, "ok": False, "fallback": True}}, "dpkg": {"pending": ["amneziawg-dkms"]},
            "ip_forward": {"needed": True, "ok": False}, "rp_filter": {"needed": True, "bad": ["awg2"]},
            "devexit": [{"dev": "wgx0", "state": "down", "subnet": "10.8.2.0/24"}], "udp_ports": "60000-60010",
            "block_err": {"ports": {"ids": ["smtp"], "why": "nft"}}, "limit_err": {"sweep": "tc"}, "smartroute": {}, "cmd_errors": {"awg0": "no module"}, **kw}
def rec(nid, **kw):
    return {"id": nid, "name": nid, "links": {}, "endpoint_host": "203.0.113.77", "ifaces": {
                "awg0": {"_lastcfg": {"subnet": "10.8.0.0/24"}}, "awg1": {}, "awg2": {}, "awg3": {"_lastcfg": {"subnet": "10.8.3.0/24", "listen_port": 1}}},
            "exits": [{"id": "x1", "label": "Out", "device": "wgx0", "producer": "adopted"}], **kw}
RUNS = ("interface down", "interface stopped", "after a reboot", "crash-looping", "not running", "interface missing", "AmneziaWG kernel module",
        "package manager", "IP forwarding", "reverse-path", "exit device", "blocking is not working", "speed limits", "needs a node update")
RECORDS = ("the address clients dial", "firewall range")
ago = lambda s: int(time.time()) - s

def deps_of(P, name, nodes, snaps, seen=5, host=None, host_age=0):
    d = os.path.join(TMP, name); os.makedirs(os.path.join(d, "stats"), exist_ok=True)
    np = os.path.join(d, "nodes.json"); rp = os.path.join(d, "users.json"); hp = os.path.join(d, "host_proc")
    json.dump(nodes, open(np, "w")); open(rp, "w").write("{}\n")
    with contextlib.suppress(OSError): os.remove(hp)
    if host:
        open(hp, "w").write(host); os.utime(hp, (time.time() - host_age,) * 2)
    return {"fleet": {"nodes_path": np, "roster_path": rp, "stats_dir": os.path.join(d, "stats")}, "host_proc_path": hp, "roster_path": rp,
            "stats_dir": os.path.join(d, "stats"), "panel_settings_path": os.path.join(d, "ps.json"), "panel_settings": {}, "nodes_path": np,
            "nodes": nodes, "node_snaps": snaps, "node_seen": {n: ago(seen[n] if isinstance(seen, dict) else seen) for n in nodes},
            "live_samples": {}, "now": lambda: int(time.time())}
def view(P, deps):
    P.Handler.deps = deps
    code, r = P.api("GET", "/api/nodes", {}, {}, deps); assert code == 200, r
    return {n["id"]: n for n in r["data"]["nodes"]}
says = lambda n, words: [w for w in words if any(w in i for i in n["issues"])]

try:
    P = load("panel_new", SRC); BORN = P.PANEL_STARTED; P.PANEL_STARTED = 0.0

    section("[1] word — what box_work says")
    ps = lambda st, age: {"proc_status": {"state": st, "at": ago(age)}}
    loc = {"hostname": HOSTN}
    for label, c, kw, want in (
            ("nothing is going on", {}, {}, None), *[("%s, heard 10 s ago" % s, ps(s, 10), {}, s) for s in P.PROC_INPROGRESS],
            ("updating, heard 290 s ago", ps("updating", 290), {}, "updating"), ("…310 s ago: silent", ps("updating", 310), {}, None),
            ("updated 110 s ago", ps("updated", 110), {}, "updated"), ("…130 s ago", ps("updated", 130), {}, None),
            ("a re-install that ended", ps("reinstalled-updated", 5), {}, "reinstalled-updated"), ("a convert that ended", ps("converted-docker", 5), {}, "converted-docker"),
            ("up to date: nothing was touched", ps("uptodate", 5), {}, None), ("failed", ps("update-failed", 1), {}, None), ("interrupted", ps("convert-aborted", 1), {}, None),
            ("a container taken over", ps("adopted-container", 5), {}, None),
            ("an end the panel only guessed", {"proc_status": {"state": "updated", "at": ago(5), "guess": True}}, {}, None),
            ("…on the panel's box, whose work was heard from 4 minutes ago", {"proc_status": {"state": "updated", "at": ago(5), "guess": True}},
             {"snap": loc, "host": "updating"}, "updating"),
            ("an Update request", {"update": {"at": ago(20)}}, {}, "updating"), ("…older than 5 minutes", {"update": {"at": ago(320)}}, {}, None),
            ("…with a sign of life", {"update": {"at": ago(720)}, **ps("updating", 30)}, {}, "updating"),
            ("the panel's box is worked on: the node on it", {}, {"snap": loc, "host": "updating"}, "updating"),
            ("…another node: not covered", {}, {"snap": {"hostname": "elsewhere"}, "host": "updating"}, None),
            ("…the node on it, whose own update failed", ps("update-failed", 5), {"snap": loc, "host": "updated"}, None),
            ("…or went silent", ps("updating", 320), {"snap": loc, "host": "updated"}, None)):
        got = P.box_work(c, **kw); check("%s: %s" % (label, want), got == want, got)
    check("the panel's start is in whole seconds, as the time a node was seen: one that syncs in the first second was heard", BORN == int(BORN), BORN)
    P.PANEL_STARTED = time.time() - 30
    check("the panel started 30 s ago, the node has not synced since: starting", P.box_work({}, seen=ago(60)) == "starting")
    check("…it has: nothing", P.box_work({}, seen=ago(5)) is None)
    check("…a node never heard from: nothing", P.box_work({}, seen=None) is None)
    P.PANEL_STARTED = time.time() - 130
    check("…130 s ago: nothing", P.box_work({}, seen=ago(300)) is None)
    P.PANEL_STARTED = 0.0

    section("[2] issues — what the box runs, and what the panel's records say")
    snaps = {"n1": sick("n1"), "n2": sick("n2")}
    mk = lambda **kw: {"n1": rec("n1", **kw), "n2": rec("n2")}
    v = view(P, deps_of(P, "a", mk(), snaps))
    check("at rest everything is said (the fixture holds every line)", says(v["n1"], RUNS + RECORDS) == list(RUNS + RECORDS),
          [w for w in RUNS + RECORDS if w not in says(v["n1"], RUNS + RECORDS)])
    for st, age in (("updating", 10), ("reinstalling", 200), ("converting-docker", 10), ("updated", 60)):
        v = view(P, deps_of(P, "a", mk(**ps(st, age)), snaps))
        check("%s: nothing the work causes" % st, not says(v["n1"], RUNS), says(v["n1"], RUNS))
        check("%s: the panel's own records are said as before" % st, says(v["n1"], RECORDS) == list(RECORDS), v["n1"]["issues"])
        check("%s: another node with the same faults says them all" % st, says(v["n2"], RUNS) == list(RUNS), says(v["n2"], RUNS))
    for st, age in (("update-failed", 1), ("update-aborted", 1), ("updated", 130), ("updating", 310), ("uptodate", 1)):
        v = view(P, deps_of(P, "a", mk(**ps(st, age)), snaps))
        check("%s, %d s: everything is said" % (st, age), says(v["n1"], RUNS) == list(RUNS), says(v["n1"], RUNS))
    v = view(P, deps_of(P, "a", mk(restart={"awg0": 1}, turn={"vk-turn-proxy-b.service": {"action": "restart"}}), snaps))
    check("a restart the operator asked for: its own interface and service only", not says(v["n1"], ("interface down", "not running"))
          and says(v["n1"], RUNS) == [w for w in RUNS if w not in ("interface down", "not running")], says(v["n1"], RUNS))
    v = view(P, deps_of(P, "a", mk(iface_start={"awg0": 1}, iface_autostart={"awg0": {"n": 1, "at": 1}}), snaps))
    check("the panel's own automatic start: the line stays", says(v["n1"], ("interface down",)), v["n1"]["issues"])

    for asked in ({"create": {"awg0": {"cmd": ["awg"]}, "awg3": {"cmd": ["awg"]}}}, {"delete": {"awg0": 1}}):
        v = view(P, deps_of(P, "a", mk(**asked), snaps))
        check("a pending %s has no end of its own: its interface is still said" % next(iter(asked)), says(v["n1"], ("interface down", "interface missing")) == ["interface down", "interface missing"], v["n1"]["issues"])

    section("[3] record — the rest of the node's record")
    held = ("missing_ifaces", "broken_ifaces", "block_err", "repairable")
    v = view(P, deps_of(P, "a", mk(), snaps))["n1"]
    check("at rest they are there", all(v.get(k) for k in held + ("cmd_errors",)) and "work" not in v, {k: v.get(k) for k in held})
    r1, r2 = (lambda x: (x["n1"], x["n2"]))(view(P, deps_of(P, "a", mk(**ps("updating", 5)), snaps)))
    check("while it runs they are empty, and the word is there", not any(r1.get(k) for k in held + ("cmd_errors",)) and r1.get("work") == "updating", {k: r1.get(k) for k in held + ("cmd_errors", "work")})
    check("…and the interfaces the box does not report are named, so their cards stay", r1.get("work_ifaces") and set(v["missing_ifaces"]) <= set(r1["work_ifaces"]) and "work_ifaces" not in v, (r1.get("work_ifaces"), v["missing_ifaces"]))
    check("…with what they are", all(r1["work_ifaces"].get(i) == ("awg" if g["awg_params"] else "wg") for i, g in v["missing_ifaces"].items()), (r1.get("work_ifaces"), v["missing_ifaces"]))
    check("…the other node's are not", all(r2.get(k) for k in held + ("cmd_errors",)) and "work" not in r2)
    v = view(P, deps_of(P, "a", mk(**ps("updated", 5)), snaps))["n1"]
    check("after it: still held, but a command's error is shown", not any(v.get(k) for k in held) and v.get("cmd_errors") and v.get("work") == "updated", {k: v.get(k) for k in held + ("cmd_errors", "work")})
    v = view(P, deps_of(P, "a", mk(**ps("update-failed", 1)), snaps))["n1"]
    check("failed: all of it at once", all(v.get(k) for k in held + ("cmd_errors",)) and "work" not in v, {k: v.get(k) for k in held})

    ivk, P._current_ivk_pub = P._current_ivk_pub, lambda d: "VAULT"
    esc = mk(**ps("reinstalling", 5)); esc["n1"]["ifaces"]["awg3"].update(public_key="PUB", key_blob={"pub": "PUB", "vault": "VAULT", "ct": "x"})
    v = view(P, deps_of(P, "a", esc, snaps))["n1"]
    check("an interface with a key in the vault, the node not waiting for it: held like the others", not v["missing_ifaces"] and not v["work_keys"], (v["missing_ifaces"], v["work_keys"]))
    v = view(P, deps_of(P, "a", esc, {**snaps, "n1": sick("n1", ifaces_awaiting_key=["awg3"])}))["n1"]
    check("the node waits for that key: the browser gets what it needs to hand it over, at once, and no screen a missing interface", list(v["work_keys"]) == ["awg3"]
          and v["work_keys"]["awg3"].get("key_blob") and v["work_keys"]["awg3"].get("key_source") == "vault" and "awg3" in v["work_ifaces"] and not v["missing_ifaces"], (v["work_keys"], v["missing_ifaces"]))
    esc["n1"].pop("proc_status"); v = view(P, deps_of(P, "a", esc, {**snaps, "n1": sick("n1", ifaces_awaiting_key=["awg3"])}))["n1"]
    check("…at rest it is a missing interface again, and nothing else is published", "awg3" in v["missing_ifaces"] and "work_keys" not in v, v["missing_ifaces"])
    P._current_ivk_pub = ivk

    section("[4] exits — the nodes that go out through it")
    via = lambda **kw: {"n1": rec("n1", **kw), "n2": rec("n2", default_routing=[{"category": "all", "action": "exit", "node": "n1"}])}
    gone = {"n1": 90, "n2": 5}
    v = view(P, deps_of(P, "a", via(), snaps, gone)); check("offline at rest: said", says(v["n2"], ("which is offline",)), v["n2"]["issues"])
    v = view(P, deps_of(P, "a", via(**ps("updating", 20)), snaps, gone)); check("silent during its update: not said", not says(v["n2"], ("which is offline",)))
    v = view(P, deps_of(P, "a", via(**ps("update-failed", 1)), snaps, gone)); check("its update failed: said", says(v["n2"], ("which is offline",)))

    section("[5] host — the panel's own box")
    lsn = {"n1": sick(HOSTN), "n2": sick("n2")}
    v = view(P, deps_of(P, "a", mk(), lsn, host="updating", host_age=20))
    check("its update covers the node on it, and no other", v["n1"].get("work") == "updating" and "work" not in v["n2"], (v["n1"].get("work"), v["n2"].get("work")))
    P.host_datapath_health = lambda *a: {"awg": {"needed": True, "ok": False}}
    def host_view(**kw):
        d = deps_of(P, "a", mk(**kw.pop("node", {})), lsn, **kw); P.Handler.deps = d
        code, r = P.api("GET", "/api/state", {}, {}, d); assert code == 200, r
        return r["data"]["panel_services"], r["data"]["datapath"]
    check("at rest: its services and datapath are reported", all(host_view()), host_view())
    check("while it is worked on: neither, and said as no reading (null), not as all well ({})", host_view(host="updating", host_age=20) == (None, None), host_view(host="updating", host_age=20))
    check("…and for 2 minutes after", host_view(host="updated", host_age=60) == (None, None))
    check("failed: both at once", all(host_view(host="update-failed\nx")))
    check("the NODE on it being worked on does not silence the panel's own", all(host_view(node=ps("updating", 5))))
    d = deps_of(P, "a", mk(), lsn); os.makedirs(os.path.join(TMP, "a", "netctl", "queue"), exist_ok=True)
    P._netctl_enqueue(d, "reload", ["sub"])
    check("a minute after the panel asked its root helper for something: neither", host_view() == (None, None), host_view())
    P._NETCTL_ASKED[0] -= 61; check("…then both again", all(host_view())); P._NETCTL_ASKED[0] = 0.0

    P.UPDATE_TRIGGER = os.path.join(TMP, "trigger")
    for decl, old, want in ((False, "", "updating"), (True, "", None), (True, "update-failed", None), (True, "updating", "updating")):
        P.PANEL_DECLARATIVE = decl; nodes = mk(**(ps(old, 5) if old else {})); d = deps_of(P, "u", nodes, lsn); P.Handler.deps = d
        code, r = P.api("POST", "/api/host/update", {}, {}, d); assert code == 200, r
        got = (json.load(open(d["nodes_path"]))["n1"].get("proc_status") or {}).get("state")
        check("Update pressed on a %s host, its own node %s: %s" % ("declarative" if decl else "plain", old or "at rest", want or "left to the host's word (nothing would end its own)"), got == want, got)
    P.PANEL_DECLARATIVE = False; P.UPDATE_TRIGGER = None

    section("[6] rest — nobody works on anything")
    B = load("panel_base", subprocess.run(["git", "-C", ROOT, "show", BASE + ":swg-panel-server"], capture_output=True, text=True, check=True).stdout)
    for label, nodes in (("a sick fleet", mk()), ("one with an old failure", mk(**ps("update-failed", 9000))), ("one updated an hour ago", mk(**ps("updated", 3600)))):
        P.time_now = None; t0 = int(time.time())
        got = []
        for m in (B, P):
            dd = deps_of(m, "r", copy.deepcopy(nodes), copy.deepcopy(snaps)); dd["now"] = lambda: t0; dd["node_seen"] = {n: t0 - 5 for n in nodes}
            got.append(json.dumps(view(m, dd), sort_keys=True))
        check("%s: the same bytes as before the change" % label, got[0] == got[1], [k for k in json.loads(got[0])["n1"] if json.loads(got[0])["n1"].get(k) != json.loads(got[1])["n1"].get(k)])

    section("[7] webhook — node.offline and node.online")
    class Clock:
        """time for the loop alone: sleep() moves it, and calls the script between two passes."""
        def __init__(self, t, steps): self.t, self.steps = t, list(steps)
        def time(self): return self.t
        def sleep(self, s):
            self.t += s
            if not self.steps: raise SystemExit
            self.steps.pop(0)(self.t)
    saves = []
    def watch(steps, nodes, seen_ago, started=0.0, hooks=lambda s: True):
        """steps: one function(t, nodes, seen) after each pass (10 s apart). Returns [(event, node, seconds since the start)].
        `saves` holds the marks as each write of the node store left them; hooks(seconds): is a webhook there?"""
        saves.clear()
        t0 = float(int(time.time())); sent = []
        dd = deps_of(P, "w", nodes, {n: {"hostname": n} for n in nodes}); dd["panel_settings"] = {"api": {"webhooks": [{"url": "http://x"}]}}
        dd["node_seen"] = {n: t0 - s for n, s in seen_ago.items()}
        def save(t, f):
            f(t, nodes, dd["node_seen"]); json.dump(nodes, open(dd["nodes_path"], "w"))
        clk = Clock(t0, [(lambda t, f=f: save(t, f)) for f in steps])
        real, emit, load_, sett, save_ = P.time, P.webhook_emit, P.nodes_load, P._api_settings, P.nodes_save
        P.nodes_save = lambda p, n: saves.append({i: bool(c.get("offline_said")) for i, c in n.items()})
        P.time = types.SimpleNamespace(time=clk.time, sleep=clk.sleep); P.PANEL_STARTED = t0 + started if started else 0.0
        P.webhook_emit = lambda d, ev, data: sent.append((ev, data["id"], int(clk.t - t0))); P.nodes_load = lambda p: nodes; P._api_settings = lambda d: d["panel_settings"]["api"] if hooks(clk.t - t0) else {}
        try: P._node_watch_loop(dd)
        except SystemExit: pass
        finally: P.time, P.webhook_emit, P.nodes_load, P._api_settings, P.nodes_save, P.PANEL_STARTED = real, emit, load_, sett, save_, 0.0
        return sent
    def alive(*ids): return lambda t, n, s: s.update({i: t for i in ids})
    def state(st, inner): return lambda t, n, s: (n["n1"].update(proc_status={"state": st, "at": int(t)}), inner(t, n, s))
    two = lambda: {"n1": {"id": "n1", "name": "n1"}, "n2": {"id": "n2", "name": "n2"}}
    ok2 = {"n1": 2, "n2": 2}
    got = watch([alive("n1", "n2")] + [alive("n2")] * 8, two(), ok2)
    check("a node that dies on its own: node.offline once", [g[:2] for g in got] == [("node.offline", "n1")], got)
    check("…and that is written down, once", saves == [{"n1": True, "n2": False}], saves)
    got = watch([alive("n2")] * 5 + [alive("n1", "n2")] * 3, two(), ok2)
    check("…back again: node.online, the mark is gone", [g[:2] for g in got] == [("node.offline", "n1"), ("node.online", "n1")] and saves[1:] == [{"n1": False, "n2": False}], (got, saves))
    got = watch([state("updating", alive("n1", "n2"))] + [alive("n2")] * 8 + [state("updated", alive("n1", "n2"))] + [alive("n1", "n2")] * 16, two(), ok2)
    check("silent for 80 s of its update, back in time: no event at all", got == [], got)
    got = watch([state("updating", alive("n1", "n2"))] + [alive("n2")] * 4 + [state("updated", alive("n2"))] + [alive("n2")] * 20, two(), ok2)
    check("still silent when the quiet ends: node.offline then, once", [g[:2] for g in got] == [("node.offline", "n1")] and 170 <= got[0][2] <= 190, got)
    got = watch([state("updating", alive("n1", "n2"))] + [alive("n2")] * 4 + [state("update-failed", alive("n2"))] + [alive("n2")] * 3, two(), ok2)
    check("its update failed: node.offline at once", [g[:2] for g in got] == [("node.offline", "n1")] and got[0][2] <= 70, got)
    got = watch([state("updating", alive("n1", "n2"))] + [alive("n1")] * 6, two(), ok2)
    check("another node that dies meanwhile: at once", [g[:2] for g in got] == [("node.offline", "n2")] and got[0][2] <= 60, got)
    got = watch([alive("n1", "n2")] * 16, two(), {"n1": 80, "n2": 80}, started=-5)
    check("the panel was away for 80 s: no node.online for the fleet", got == [], got)
    got = watch([alive("n2")] * 16, two(), {"n1": 6, "n2": 6}, started=-3)
    check("a node that died while the panel restarted: its node.offline is not lost", [g[:2] for g in got] == [("node.offline", "n1")], got)

    def busy(st, **kw): x = two(); x["n1"].update(kw, proc_status={"state": st, "at": int(time.time())}); return x
    got = watch([state("updating", alive("n2"))] * 3 + [state("update-failed", alive("n2"))] + [alive("n2")] * 3, busy("updating"), {"n1": 60, "n2": 2}, started=-5)
    check("silent during its update when the panel itself restarted, and never back: node.offline is not lost", [g[:2] for g in got] == [("node.offline", "n1")], got)
    got = watch([state("updating", alive("n1", "n2"))] * 3 + [state("updated", alive("n1", "n2"))] + [alive("n1", "n2")] * 14, busy("updating"), {"n1": 60, "n2": 2}, started=-5)
    check("…and back in time: no event", got == [], got)
    got = watch([state("updating", alive("n2"))] * 3 + [state("update-failed", alive("n2"))] + [alive("n2")] * 3, busy("updating"), {"n1": 90000, "n2": 2}, started=-5)
    check("(fixture) the same without a mark, offline since yesterday: nobody was told, so it is said", [g[:2] for g in got] == [("node.offline", "n1")], got)
    for ago_, when in ((90000, "since yesterday"), (60, "for a minute")):
        got = watch([state("updating", alive("n2"))] * 3 + [state("update-failed", alive("n2"))] + [alive("n2")] * 3, busy("updating", offline_said=1), {"n1": ago_, "n2": 2}, started=-5)
        check("said to be offline %s, updated then, and the panel restarted: not said again" % when, got == [] and saves == [], (got, saves))
    told = lambda: {"n1": {"id": "n1", "name": "n1", "offline_said": 1}, "n2": {"id": "n2", "name": "n2"}}
    got = watch([alive("n1", "n2")] * 4, told(), ok2, started=-5)
    check("said to be offline, back while the panel was away: node.online, once", [g[:2] for g in got] == [("node.online", "n1")] and saves == [{"n1": False, "n2": False}], (got, saves))
    dead = {"n1": 90000, "n2": 2}
    got = watch([alive("n2")] * 20, two(), dead, started=-5)
    check("a panel that never wrote marks, a node offline since yesterday: nothing is sent, only written down", got == [] and saves == [{"n1": True, "n2": False}], (got, saves))
    got = watch([alive("n2")] * 6, two(), dead)
    check("…the same when that panel has been up for a while", got == [] and saves == [{"n1": True, "n2": False}], (got, saves))
    got = watch([alive("n2")] * 6 + [state("updating", alive("n2"))] * 2 + [state("update-failed", alive("n2"))] + [alive("n2")] * 3, two(), dead)
    check("…and an update tried on it later sends nothing either", got == [], got)
    got = watch([lambda t, n, s: (n.pop("n1", None), s.update(n2=t))] + [alive("n2")] * 6, told(), dead)
    check("a node deleted while it was said to be offline: no word, and no record made for it", got == [] and not any("n1" in s for s in saves), (got, saves))
    dn = deps_of(P, "w", two(), {}); raw = open(dn["nodes_path"], "rb").read()
    P._offline_said(dn, {"gone": True, "n1": False}); same = open(dn["nodes_path"], "rb").read() == raw
    P._offline_said(dn, {"gone": True, "n1": True}); n = json.load(open(dn["nodes_path"]))
    check("…nor when it was deleted a moment before the mark is written", same and sorted(n) == ["n1", "n2"] and n["n1"].get("offline_said") and "offline_said" not in n["n2"], n)
    got = watch([alive("n1", "n2")] * 8, told(), ok2, hooks=lambda s: s >= 30)
    check("no webhook left: nobody was told anything, and one added later starts from what is", got == [] and saves == [{"n1": False, "n2": False}], (got, saves))
    got = watch([alive("n1", "n2")] * 8, two(), ok2, hooks=lambda s: False)
    check("…without marks nothing is written", got == [] and saves == [], (got, saves))

    section("[8] start — the automatic start of a down interface")
    sys.path.insert(0, HERE)
    from _panel_up import start_panel
    import urllib.request
    d8 = os.path.join(TMP, "p"); os.makedirs(os.path.join(d8, "stats")); np = os.path.join(d8, "nodes.json"); fl = os.path.join(d8, "fleet.json")
    json.dump({"n1": {"id": "n1", "name": "n1", "links": {}, "endpoint_host": "203.0.113.1", "ifaces": {}}}, open(np, "w")); open(os.path.join(d8, "users.json"), "w").write("{}\n")
    json.dump({"nodes_path": np, "roster_path": os.path.join(d8, "users.json"), "stats_dir": os.path.join(d8, "stats")}, open(fl, "w"))
    proc, port = start_panel(os.path.join(TMP, "panel_new.py"), {**os.environ, "SWG_PANEL_FLEET": fl, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
        "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0"}, os.path.join(d8, "log"))
    try:
        def req(path, data, tok=""):
            r = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=json.dumps(data).encode(), headers={"Content-Type": "application/json", "Authorization": "Bearer " + tok})
            with urllib.request.urlopen(r, timeout=30) as x: return json.loads(x.read())
        tok = req("/api/nodes/rotate", {"id": "n1"})["data"]["token"]
        def pass_(st=None, age=5, down=True):
            n = json.load(open(np)); n["n1"].pop("proc_status", None)
            if st: n["n1"]["proc_status"] = {"state": st, "at": ago(age)}
            json.dump(n, open(np + ".t", "w")); os.replace(np + ".t", np)
            req("/api/node/sync", {"snapshot": {"hostname": "n1", "kind": "baremetal", "noded_version": "t", "generated_at": int(time.time()),
                "interfaces": {"awg0": {"down": True, "meta": {}, "peers": []} if down else {"meta": {"subnet": "10.8.0.0/24", "listen_port": 51820}, "peers": []}}}}, tok)
            n = json.load(open(np))["n1"]; return n.get("iface_start") or {}, n.get("iface_autostart") or {}
        pass_(down=False)
        got = [pass_("updating"), pass_("updating", 250), pass_("converting-docker")]
        check("it is down while the work runs: not started, no try used", got == [({}, {})] * 3, got)
        s, a = pass_("updated")
        check("the work has ended and it is still down: started, the first try", list(s) == ["awg0"] and a["awg0"]["n"] == 1, (s, a))
    finally:
        proc.terminate()
        with contextlib.suppress(Exception): proc.wait(timeout=10)
finally:
    shutil.rmtree(TMP, ignore_errors=True)

if MODE:
    hit = [n for s, n in FAILS if s.startswith(PLANTS[MODE][0])]
    print("\nperturb %s: %s" % (MODE, ("caught by %s: %s" % (PLANTS[MODE][0], hit[0])) if hit else "NOT caught by " + PLANTS[MODE][0]))
    sys.exit(0 if hit else 1)
print("\n%s" % ("ALL PASS" if not FAILS else "%d FAIL(S)" % len(FAILS)))
sys.exit(1 if FAILS else 0)
