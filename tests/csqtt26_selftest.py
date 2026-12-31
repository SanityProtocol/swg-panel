"""Self-test — csqtt 2.6 on the panel (card csqtt-26; docs/CSQTT-26-PANEL-PLAN.md, local).

A REAL panel process (line 2.5 lists 2.6.1 first, then 2.6.0), the node played by POSTing snapshots; swg-noded loaded in-process
in a sandbox. A second copy with both taken off the list plays a panel that does not list it (D9 reverted).

  [1] create     a csqtt server CREATED on line 2.5 gets both protections ON (`ice_lock`, `dtls_only` true) unless the body
                 names them; one created on MRTT gets neither (an MRTT record stays «existing»: OFF if later switched); an
                 edit that names none keeps the record's; a non-bool is a 400 and nothing is written; «Calls» (`vk_calls`)
                 stores hashes / server, and own / "" removes it; anything else is a 400. ON only for a server that STARTS on a
                 2.6 build (review F1): one created on a node whose line gets 2.5.3 (no 2.6 listed yet, a noded that writes no
                 protections) gets neither, even one the body names (verify F24) — an existing server when it moves to 2.6
  [2] publish    /api/state's csqtt_cfg carries the three keys (the SPA's sheets read them), and `csqtt_line_names` names
                 line 2.5 by its current build ("2.6")
  [3] builds     ONE rule for what a node's line may get (_csqtt_allowed): a node whose noded writes the protections
                 (`csqtt_switches`) is sent the newest, 2.6.1; one that does not is sent 2.5.3, never 2.6 (its 2.6 server would read them
                 absent as ON); a node whose slot runs 2.6 is never sent a 2.5 build — not by a hold made before, not by a
                 noded that lost the flag (no `ver`: it keeps 2.6); the rollback list of a 2.6 slot holds no 2.5 build and a
                 2.5 hold there is refused, saying why; a 2.6 hold on a flag-less node is refused («update the node»); a released
                 hold names the newest build for THAT node (review F13); 2.1 as before
  [4] updates    a flag-less node on 2.5.3 is not «behind» (its line's newest for IT is 2.5.3); a flagged one is, behind 2.6.1
  [5] revert     D9 taken back (no 2.6 listed): a node whose slot runs 2.6 gets no `ver` — never moved back to 2.5.3
  [6] failover   B's copy follows A's three keys (FO_CSQTT_FOLLOW); a pair is judged as one (review F2): 2.6 only when BOTH
                 nodes write the protections (a partner that never reported does not), never 2.5 once either slot runs 2.6 — a node
                 that runs it keeps its builds whatever the partner says (verify F25) — the rule, and the sync's reply to A and to B
  [7] desired    the node writes line 2.5's desired.json with the three keys ALWAYS, explicit (absent → false / "own"); 2.1's
                 and MRTT's bodies carry none
  [8] start      at start, before any pass, a line-2.5 desired.json an older noded wrote (no keys) is rewritten from the saved
                 record with them — same passwords; a 2.1 server's file and a server with no file are left alone; the call is
                 in main() before the loop
  [9] store      the snapshot's store read: a key's times within 7 days as `ice`, none older; the meta rows as `store`
                 (switches, since, unknown, way, Teams links); a 2.5.3-shaped store adds nothing; the meta read never costs
                 the passwords
  [10] ru apps   App routing's Russian apps switch (`template_apps`; the operator, 2026-12-15: «A: a switch», off by
                 default): stored as the switch + the rule's own apps, only with «except» (an empty own list and the switch
                 stays «except»; «only» drops it; a non-bool is a 400); the node's reply has the 61 after the own apps, none
                 twice, no key — for the server rule and for an exception's own rule; a sync never writes them into the
                 store; switched off, the reply has the own apps only; the panel's own validator takes every one of the 61
  [11] mirror    a server the panel re-records from the node's report (T-18) keeps the protections and «Calls» its store runs
                 (review F3): on ones as true, «By links» / «From the server» as the way; off ones and «Own call» absent
  [12] take-over (1.8.14, csqtt-leftovers) a foreign 2.6 server's record keeps the protections, «Calls» and the provider its
                 store runs; a node whose noded says nothing of them is refused («update the node»), and so is one that would
                 start a build older than 2.6 there (a hold); a 2.5 / 2.1 server is taken over as before
  [13] candidate the node's candidate carries them as `store`, with the accounts' kinds alone (`accounts`) — for every store it
                 read, so the panel tells a node too old to say from a server with nothing set

Run: python3 tests/csqtt26_selftest.py   (0 = pass)
     --perturb <name>  plants one regression and expects RED on its section (names in PLANTS below)
"""
import importlib.machinery, importlib.util, json, os, shutil, sqlite3, sys, tempfile, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER = os.path.join(ROOT, "swg-panel-server")
NODED = os.path.join(ROOT, "swg-noded")
D9_OFF = 'CSQTT_LINES = {CSQTT_DEFAULT_LINE: CSQTT_BUILDS, "2.5": [("2.5.3", "csqtt-2.5.3"),'
D9_ON = 'CSQTT_LINES = {CSQTT_DEFAULT_LINE: CSQTT_BUILDS, "2.5": [("2.6.1", "csqtt-2.6.1"), ("2.6.0", "csqtt-2.6.0"), ("2.5.3", "csqtt-2.5.3"),'

# name: (sections that must go red, "panel" | "noded", anchor, replacement)
PLANTS = {
    "create-on": ("[1]", "panel", "            elif _guard_new:", "            elif False:"),
    "create-mrtt": ("[1]", "panel", "        _guard_new = (_csq_new and str(inst.get(\"line\") or CSQTT_DEFAULT_LINE) == CSQTT_GUARD_LINE and _csqtt_bound(",
                    "        _guard_new = (_csq_new and _csqtt_bound("),
    "create-26": ("[1]", "panel", " == CSQTT_GUARD_LINE and _csqtt_bound(\n            _csqtt_target(", " == CSQTT_GUARD_LINE and bool(1 or\n            _csqtt_target("),
    "bool": ("[1]", "panel", "                if not isinstance(body.get(_k), bool):", "                if False:"),
    "calls": ("[1]", "panel", "            if _vc not in CSQTT_VK_CALLS:", "            if False:"),
    "cfg": ("[2]", "panel", '"app_routing", "app_routing_except", "ice_lock", "dtls_only", "vk_calls", "prov", "mrtt_calls") if k in ov}',
            '"app_routing", "app_routing_except") if k in ov}'),
    "names": ("[2]", "panel", "            \"csqtt_line_names\": _csqtt_line_names(),", "            \"csqtt_line_names\": {},"),
    "allow-new": (("[3]", "[4]"), "panel", "    return [b for b in builds if (new_ok if _csqtt_bound(b) else not on26)]",
                  "    return [b for b in builds if (True if _csqtt_bound(b) else not on26)]"),
    "allow-back": (("[3]", "[5]"), "panel", "    return [b for b in builds if (new_ok if _csqtt_bound(b) else not on26)]",
                   "    return [b for b in builds if (new_ok if _csqtt_bound(b) else True)]"),
    "hold": ("[3]", "panel", "    if held and _csqtt_allowed(snap, line, [held]):", "    if held:"),
    "reply": ("[3]", "panel", "        _cver = _csqtt_target(_rsnap, _line, _turn_hold_get(_hid, _csqtt_hold_svc(_line)))   # §2.3's rule; normalised key",
              "        _cver = _turn_hold_get(_hid, _csqtt_hold_svc(_line)) or _csqtt_current_version(_line)   # §2.3's rule; normalised key"),
    "versions": ("[3]", "panel", "            _vs = _csqtt_allowed(_csqtt_rule_snap(nodes, deps.get(\"node_snaps\"), nid), _vl, _vs)", "            pass"),
    "version-post": ("[3]", "panel", "            if ver not in _csqtt_allowed(_csqtt_rule_snap(nodes, deps.get(\"node_snaps\"), nid), _vl, [ver]):",
                     "            if False:"),
    "newest": ("[3]", "panel", "        _newest = _csqtt_target(_csqtt_rule_snap(nodes, deps.get(\"node_snaps\"), nid), _vl, \"\") or _csqtt_current_version(_vl)",
               "        _newest = _csqtt_current_version(_vl)"),
    "pair": ("[6]", "panel", "    if not p:\n        return snap\n    other = (snaps or {}).get(p)", "    if True:\n        return snap\n    other = (snaps or {}).get(p)"),
    "mirror": ("[11]", "panel", "                    _csqtt_keep_store(_inst, dict(_rep[\"store\"] if isinstance(_rep.get(\"store\"), dict) else {}, devices=_rep.get(\"csqtt_devices\")))", "                    pass"),
    "named-old": ("[1]", "panel", "                if _csq_new and not _guard_new:", "                if False:"),
    "partner": ("[6]", "panel", "and (on26 or bool(other.get(\"csqtt_switches\")))", "and bool(other.get(\"csqtt_switches\"))"),
    "keep": ("[12]", "panel", "            _csqtt_keep_store(inst, _cd.get(\"store\"))", "            pass"),
    "keep-prov": ("[12]", "panel", "    if store.get(\"prov\") == \"dion\":\n        inst[\"prov\"]", "    if False:\n        inst[\"prov\"]"),
    "silent-node": ("[12]", "panel", "            if _cd.get(\"store_found\", True) and \"store\" not in _cd:", "            if False:"),
    "older": ("[12]", "panel", "            if not _csqtt_bound(_tv) or (", "            if False and not _csqtt_bound(_tv) or ("),
    "candidate": ("[13]", "noded", "**({\"store\": _csqtt_kept_settings(meta)} if store_found else {}),", ""),
    "accounts": ("[13]", "noded", "str((meta.get(k + \"_account\") or {}).get(\"state\") or \"none\") != \"none\"]", "k + \"_account\" in meta]"),
    "users-first": ("[13]", "noded", "            with contextlib.suppress(Exception):      # never at the users' cost: a store with no `meta` still has its users\n                meta = _csqtt_store_meta(c)",
                    "            meta = _csqtt_store_meta(c)"),
    "updates": ("[4]", "panel", "        if kind == \"csqtt\" and lt and (_ln or _csqtt_fork_line(_fk) or CSQTT_DEFAULT_LINE) != \"mrtt\":",
                "        if False:"),
    "follow": ("[6]", "panel", '                                     "ice_lock", "dtls_only", "vk_calls", "prov", "mrtt_calls")', '                                     )'),
    "desired": ("[7]", "noded", "    if _csqtt_line_of(inst) == CSQTT_GUARD_LINE:\n        body[\"ice_lock\"]",
                "    if False:\n        body[\"ice_lock\"]"),
    "explicit": ("[7]", "noded", "        body[\"ice_lock\"] = inst.get(\"ice_lock\") is True", "        body[\"ice_lock\"] = inst.get(\"ice_lock\", True) is True"),
    "backfill": ("[8]", "noded", "                _csqtt_lay_desired(dict(inst, iface=iface))", "                pass"),
    "backfill-call": ("[8]", "noded", "        _csqtt_guard_backfill()                # line 2.5's", "        pass                                   # line 2.5's"),
    "ice": ("[9]", "noded", "                    if any(t):\n                        pwds[str(pw)][\"ice\"] = t",
            "                    if False:\n                        pwds[str(pw)][\"ice\"] = t"),
    "week": ("[9]", "noded", "now - x < _CSQTT_ICE_WEEK else None", "True else None"),
    "meta": ("[9]", "noded", "                    out_store = _csqtt_store_meta(c) or None", "                    out_store = None"),
    "ru-wire": ("[10]", "panel", "            merged[\"app_routing\"] = _ar_for_node(merged[\"app_routing\"])  # its Russian apps switch, as apps (§8)",
                "            pass"),
    "ru-bodies": ("[10]", "panel", "[_ar_for_node(b) for _i, b in tab.values()]", "[b for _i, b in tab.values()]"),
    "ru-except": ("[10]", "panel", "    if apps == \"except\" and not lists[\"packages\"] and not tapps:",
                  "    if apps == \"except\" and not lists[\"packages\"]:"),
    "ru-store": ("[10]", "panel", "    r = dict(r)\n    if r.pop(\"template_apps\") is True", "    if r.pop(\"template_apps\") is True"),
    "ru-bool": ("[10]", "panel", "for k in (\"template_domains\", \"template_apps\", \"forced\"))):", "for k in (\"template_domains\", \"forced\"))):"),
    "ru-only": ("[10]", "panel", "    tapps = tapps and apps == \"except\"", "    tapps = tapps"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
FAILS, SECTION = [], [""]


def section(s):
    SECTION[0] = s; print(s, flush=True)


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))


TMP = tempfile.mkdtemp(prefix="csqtt26-")
os.makedirs(os.path.join(TMP, "bin"))   # no GitHub: every curl fails as an unreachable host would
open(os.path.join(TMP, "bin", "curl"), "w").write("#!/bin/sh\nexit 6\n")
os.chmod(os.path.join(TMP, "bin", "curl"), 0o755)
os.environ["PATH"] = os.path.join(TMP, "bin") + os.pathsep + os.environ.get("PATH", "")


def source(path, kind, d9):
    src = open(path, encoding="utf-8").read()
    if not d9:
        assert src.count(D9_ON) == 1, "the 2.5 list moved — this gate would measure nothing"
        src = src.replace(D9_ON, D9_OFF)
    if MODE and PLANTS[MODE][1] == kind:
        _s, _k, old, new = PLANTS[MODE]
        assert src.count(old) == 1, "plant anchor for %s matched %d times — this run would measure nothing" % (MODE, src.count(old))
        src = src.replace(old, new)
    return src


def load(name, path):
    ld = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    try:
        ld.exec_module(m)
    except SystemExit:
        pass
    return m


os.environ["SWG_NO_REEXEC"] = "1"
SRV = os.path.join(TMP, "swg-panel-server"); open(SRV, "w", encoding="utf-8").write(source(SERVER, "panel", True))
SRV0 = os.path.join(TMP, "swg-panel-server-nod9"); open(SRV0, "w", encoding="utf-8").write(source(SERVER, "panel", False))
P = load("swgpanel_c26", SRV)            # D9 listed
P0 = load("swgpanel_c26_nod9", SRV0)     # D9 not (yet / taken back)
NSRC = source(NODED, "noded", True)
NOD = os.path.join(TMP, "swg-noded"); open(NOD, "w", encoding="utf-8").write(NSRC)
N = load("swgnoded_c26", NOD)
N.CSQTT_ROOT = os.path.join(TMP, "csqtt"); N.CSQTT_RECORD = os.path.join(TMP, "csqtt.json")

state = os.path.join(TMP, "state"); os.makedirs(state); stats = os.path.join(TMP, "stats"); os.makedirs(stats)
NODES = os.path.join(state, "nodes.json")
json.dump({n: {"id": n, "name": n, "endpoint_host": "203.0.113.9", "links": {}, "ifaces": {}} for n in ("nflag", "nold", "n26")}, open(NODES, "w"))
open(os.path.join(state, "users.json"), "w").write("{}\n")
fleet = os.path.join(TMP, "fleet.json")
json.dump({"nodes_path": NODES, "roster_path": os.path.join(state, "users.json"), "stats_dir": stats}, open(fleet, "w"))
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
        return code, {"raw": raw[:200]}


def nodes():
    return json.load(open(NODES))


try:
    TOK = {n: req("/api/nodes/rotate", {"id": n})[1]["data"]["token"] for n in ("nflag", "nold", "n26")}
    RUN = {"nflag": "2.5.3", "nold": "2.5.3", "n26": "2.6.0"}

    def snap(nid, flag=True):
        s = {"hostname": nid, "generated_at": int(time.time()), "noded_version": "t", "interfaces": {}, "csqtt_lines": ["2.1", "2.5", "mrtt"],
             "csqtt": [{"iface": i, "kind": "csqtt", "fork": r.get("fork") or "csqtt", "active": "active", "max_passwords": 500, "params": "",
                        "line": r.get("line") or "2.1", "version": RUN[nid] if (r.get("line") or "2.1") == "2.5" else "2.1.9-4"}
                       for i, r in (nodes()[nid].get("csqtt") or {}).items()]}
        if flag:
            s["csqtt_switches"] = 1
        return s

    def sync(nid, flag=True):
        code, r = req("/api/node/sync", {"snapshot": snap(nid, flag)}, TOK[nid])
        assert code == 200, (code, r)
        return r.get("csqtt") or {}

    for n in TOK:
        sync(n)

    section("[1] create")
    base = {"tun_addr": "10.66.70.1/24", "listen": "0.0.0.0:46100", "max_passwords": 500, "stopped": False, "fork": "csqtt"}
    code, r = req("/api/csqtt/set", dict(base, node="nflag", iface="csqtt1"))
    rec = nodes()["nflag"]["csqtt"].get("csqtt1") or {}
    check("a create on 2.5 naming nothing: both protections ON", code == 200 and rec.get("line") == "2.5"
          and rec.get("ice_lock") is True and rec.get("dtls_only") is True, (code, r, rec))
    code, r = req("/api/csqtt/set", dict(base, node="nflag", iface="csqtt2", tun_addr="10.66.71.1/24", listen="0.0.0.0:46101", ice_lock=False))
    rec = nodes()["nflag"]["csqtt"].get("csqtt2") or {}
    check("…naming one off: that one off, the other on", code == 200 and rec.get("ice_lock") is False and rec.get("dtls_only") is True, (code, rec))
    code, r = req("/api/csqtt/set", dict(base, node="nflag", iface="mrtt1", tun_addr="10.66.72.1/24", listen="0.0.0.0:46102", fork="mrtt"))
    rec = nodes()["nflag"]["csqtt"].get("mrtt1") or {}
    check("a create on MRTT: neither key (an MRTT record stays «existing»)", code == 200 and rec.get("line") == "mrtt"
          and "ice_lock" not in rec and "dtls_only" not in rec, (code, r, rec))
    sync("nold", flag=False)                                 # its noded writes no protections: its line gets 2.5.3
    code, r = req("/api/csqtt/set", dict(base, node="nold", iface="csqtt7", tun_addr="10.66.73.1/24", listen="0.0.0.0:46103"))
    rec = nodes()["nold"]["csqtt"].get("csqtt7") or {}
    check("a create that starts on 2.5.3 (its node's noded writes no protections): neither key — an existing server at 2.6",
          code == 200 and rec.get("line") == "2.5" and "ice_lock" not in rec and "dtls_only" not in rec, (code, r, rec))
    code, r = req("/api/csqtt/set", dict(base, node="nold", iface="csqtt8", tun_addr="10.66.74.1/24", listen="0.0.0.0:46104", ice_lock=False, dtls_only=True))
    rec = nodes()["nold"]["csqtt"].get("csqtt8") or {}
    check("…whatever the body names (verify F24: the sheet sends both once one is turned off): still neither",
          code == 200 and "ice_lock" not in rec and "dtls_only" not in rec, (code, r, rec))
    code, r = req("/api/csqtt/set", dict(base, node="nold", iface="csqtt9", tun_addr="10.66.75.1/24", listen="0.0.0.0:46105", ice_lock="no"))
    check("…and a non-bool there is still a 400", code == 400 and "csqtt9" not in nodes()["nold"]["csqtt"], (code, r))
    check("…the same rule before 2.6 is listed: a flagged node's new server starts on 2.5.3 (no protections), on 2.6.1 once listed",
          P0._csqtt_target({"csqtt_switches": 1}, "2.5", "") == "2.5.3" and P._csqtt_target({"csqtt_switches": 1}, "2.5", "") == "2.6.1")
    code, r = req("/api/csqtt/set", {"node": "nflag", "iface": "csqtt1", "listen": "0.0.0.0:46100", "title": "x"})
    rec = nodes()["nflag"]["csqtt"]["csqtt1"]
    check("an edit naming none keeps the record's", code == 200 and rec.get("ice_lock") is True and rec.get("dtls_only") is True, rec)
    code, r = req("/api/csqtt/set", {"node": "nflag", "iface": "csqtt1", "listen": "0.0.0.0:46100", "ice_lock": "no"})
    check("a non-bool is a 400, nothing written", code == 400 and nodes()["nflag"]["csqtt"]["csqtt1"].get("ice_lock") is True, (code, r))
    code, _ = req("/api/csqtt/set", {"node": "nflag", "iface": "csqtt1", "listen": "0.0.0.0:46100", "vk_calls": "hashes"})
    c1 = nodes()["nflag"]["csqtt"]["csqtt1"].get("vk_calls")
    code2, _ = req("/api/csqtt/set", {"node": "nflag", "iface": "csqtt1", "listen": "0.0.0.0:46100", "vk_calls": "own"})
    c2 = nodes()["nflag"]["csqtt"]["csqtt1"].get("vk_calls", "<absent>")
    code3, _ = req("/api/csqtt/set", {"node": "nflag", "iface": "csqtt1", "listen": "0.0.0.0:46100", "vk_calls": "teams"})
    check("«Calls»: hashes stored, own removes it, anything else a 400", (code, c1, code2, c2, code3) == (200, "hashes", 200, "<absent>", 400),
          (code, c1, code2, c2, code3))

    section("[2] publish")
    code, st = req("/api/state")
    cfg = ((next((n for n in (st.get("data") or {}).get("nodes") or [] if n.get("id") == "nflag"), {}) or {}).get("csqtt_cfg") or {})
    req("/api/csqtt/set", {"node": "nflag", "iface": "csqtt1", "listen": "0.0.0.0:46100", "vk_calls": "server"})
    code, st = req("/api/state")
    cfg = ((next((n for n in (st.get("data") or {}).get("nodes") or [] if n.get("id") == "nflag"), {}) or {}).get("csqtt_cfg") or {})
    c1 = cfg.get("csqtt1") or {}
    check("csqtt_cfg carries ice_lock, dtls_only, vk_calls", (c1.get("ice_lock"), c1.get("dtls_only"), c1.get("vk_calls")) == (True, True, "server"), c1)
    check("csqtt_line_names names line 2.5 by its build: 2.6", ((st.get("data") or {}).get("csqtt_line_names") or {}) == {"2.5": "2.6"},
          (st.get("data") or {}).get("csqtt_line_names"))

    section("[3] builds")
    for i, n in enumerate(("nold", "n26")):                # each its own subnet: the fleet keeps them unique
        code, r = req("/api/csqtt/set", dict(base, node=n, iface="csqtt1", tun_addr="10.66.%d.1/24" % (80 + i)))
        assert code == 200, (n, code, r)
    r_flag = sync("nflag").get("csqtt1") or {}
    r_old = sync("nold", flag=False).get("csqtt1") or {}
    check("a node that writes the protections is sent 2.6.1", r_flag.get("ver") == "2.6.1", r_flag.get("ver"))
    check("one that does not is sent 2.5.3, never 2.6", r_old.get("ver") == "2.5.3", r_old.get("ver"))
    r26 = sync("n26", flag=False).get("csqtt1") or {}
    check("a 2.6 slot whose noded lost the flag: no `ver` (keeps 2.6, never 2.5)", "ver" not in r26, r26.get("ver"))
    sync("n26")                                              # its noded writes the protections again
    code, v = req("/api/csqtt/versions?node=n26&iface=csqtt1")
    vs = (v.get("data") or {}).get("versions")
    check("a 2.6 slot's rollback list: no 2.5 build", code == 200 and vs == ["2.6.1", "2.6.0"], (code, v))
    code, v = req("/api/csqtt/version", {"node": "n26", "iface": "csqtt1", "ver": "2.5.3"})
    check("…a 2.5 hold there is refused, saying why", code == 400 and "can't use 2.5 again" in json.dumps(v), (code, v))
    code, v = req("/api/csqtt/version", {"node": "nold", "iface": "csqtt1", "ver": "2.6.0"})
    sync("nold", flag=False)
    check("a 2.6 hold on a flag-less node is refused («update the node»)", code == 400 and "update the node" in json.dumps(v), (code, v))
    code, v = req("/api/csqtt/version", {"node": "nold", "iface": "csqtt1", "ver": "2.5.1"})
    r_old = sync("nold", flag=False).get("csqtt1") or {}
    check("a 2.5 hold on a 2.5 slot as before", code == 200 and r_old.get("ver") == "2.5.1", (code, r_old.get("ver")))
    code, v = req("/api/csqtt/version", {"node": "nold", "iface": "csqtt1", "ver": ""})
    check("a released hold on a flag-less node names ITS newest, 2.5.3 — not the panel's 2.6.1", code == 200 and (v.get("data") or {}).get("ver") == "2.5.3", (code, v))
    P_t = P._csqtt_target
    on26 = {"csqtt_switches": 1, "csqtt": [{"iface": "c", "line": "2.5", "version": "2.6.0"}]}
    check("a hold made before 2.6 ran cannot pull a 2.6 slot back", P_t(on26, "2.5", "2.5.3") == "2.6.1", P_t(on26, "2.5", "2.5.3"))
    check("2.1's build as before, any flag", P_t({}, "2.1", "") == P.CSQTT_BUILDS[0][0] and P_t(on26, "2.1", "2.1.9-3") == "2.1.9-3")

    section("[4] updates")
    P.TURN_LATEST["forks"] = {"csqtt@2.5": "2.6.1"}
    deps = {"node_snaps": {"a": {"csqtt_switches": 1, "csqtt": [{"iface": "c", "fork": "csqtt", "line": "2.5", "version": "2.5.3"}]},
                           "b": {"csqtt": [{"iface": "c", "fork": "csqtt", "line": "2.5", "version": "2.5.3"}]}}}
    rows = {r["node"]: r for r in P.turn_updates_view(deps, {})}
    check("a flagged node on 2.5.3 is behind 2.6.1", (rows.get("a") or {}).get("latest") == "2.6.1", rows)
    check("a flag-less node on 2.5.3 is not behind (its newest is 2.5.3)", "b" not in rows, rows)

    section("[5] revert")
    check("D9 taken back: a 2.6 slot gets no build (never 2.5.3)", P0._csqtt_target(on26, "2.5", "") == "", P0._csqtt_target(on26, "2.5", ""))
    check("…and a 2.5.3 slot gets 2.5.3 as before", P0._csqtt_target({"csqtt_switches": 1}, "2.5", "") == "2.5.3")

    section("[6] failover")
    check("B follows A's protections and way", all(k in P.FO_CSQTT_FOLLOW for k in ("ice_lock", "dtls_only", "vk_calls")), P.FO_CSQTT_FOLLOW)
    FN = {"a": {}, "b": {"failover_of": "a"}, "c": {}}
    sw = lambda v: {"csqtt_switches": 1, "csqtt": [{"iface": "c1", "line": "2.5", "version": v}]}
    no = lambda v: {"csqtt": [{"iface": "c1", "line": "2.5", "version": v}]}
    T6 = lambda snaps, nid: P._csqtt_target(P._csqtt_rule_snap(FN, snaps, nid), "2.5", "")
    check("a pair moves to 2.6 only when BOTH nodes write the protections: A and B alike",
          (T6({"a": sw("2.5.3"), "b": no("2.5.3")}, "a"), T6({"a": sw("2.5.3"), "b": no("2.5.3")}, "b"),
           T6({"a": sw("2.5.3"), "b": sw("2.5.3")}, "a"), T6({"a": sw("2.5.3"), "b": sw("2.5.3")}, "b")) == ("2.5.3", "2.5.3", "2.6.1", "2.6.1"))
    check("…a partner that never reported holds the pair on 2.5.3; a node in no pair is judged alone",
          T6({"a": sw("2.5.3")}, "a") == "2.5.3" and T6({"c": sw("2.5.3")}, "c") == "2.6.1")
    check("…once either slot runs 2.6, neither is sent 2.5: the one on it keeps getting its line's build (verify F25), the other none",
          T6({"a": sw("2.6.0"), "b": no("2.5.3")}, "b") == "" and T6({"a": sw("2.6.0"), "b": no("2.5.3")}, "a") == "2.6.1")
    check("…so a failover node just enrolled, never reported, takes nothing from a node on 2.6; one that lost the flag gets none",
          T6({"a": sw("2.6.0")}, "a") == "2.6.1" and T6({"a": no("2.6.0")}, "a") == "")
    RN = {"a": {"csqtt": {"c1": {"line": "2.5", "tun_addr": "10.66.90.1/24", "listen": "0.0.0.0:46200"}}},
          "b": {"failover_of": "a", "csqtt": {"c1": {"line": "2.5", "tun_addr": "10.66.90.1/24", "listen": "0.0.0.0:46200"}}}}
    sa, sb = dict(sw("2.5.3"), csqtt_lines=["2.1", "2.5", "mrtt"]), dict(no("2.5.3"), csqtt_lines=["2.1", "2.5", "mrtt"])
    ra = P._csqtt_reply({"peers": {}}, RN, "a", "", sa, None, {"a": sa, "b": sb}).get("c1") or {}
    rb = P._csqtt_reply({"peers": {}}, RN, "b", "", sb, "a", {"a": sa, "b": sb}).get("c1") or {}
    sb2 = dict(sb, csqtt_switches=1)
    ra2 = P._csqtt_reply({"peers": {}}, RN, "a", "", sa, None, {"a": sa, "b": sb2}).get("c1") or {}
    check("…the sync's reply: A and B named 2.5.3 while B can't take 2.6; 2.6.1 once it can",
          (ra.get("ver"), rb.get("ver"), ra2.get("ver")) == ("2.5.3", "2.5.3", "2.6.1"), (ra.get("ver"), rb.get("ver"), ra2.get("ver")))

    section("[7] desired")
    pw = {"pwA": {"expires_at": 0, "vk_hash": "", "name": "A", "is_deactivated": False}}
    b0 = json.loads(N._csqtt_desired_body({"iface": "x", "line": "2.5", "passwords": pw}))
    b1 = json.loads(N._csqtt_desired_body({"iface": "x", "line": "2.5", "passwords": pw, "ice_lock": True, "dtls_only": True, "vk_calls": "hashes"}))
    check("line 2.5, record without the keys: false, false, own — explicit", (b0.get("ice_lock"), b0.get("dtls_only"), b0.get("vk_calls")) == (False, False, "own"), b0)
    check("…with them: what the record says", (b1.get("ice_lock"), b1.get("dtls_only"), b1.get("vk_calls")) == (True, True, "hashes"), b1)
    b21 = json.loads(N._csqtt_desired_body({"iface": "x", "passwords": pw, "ice_lock": True}))
    bm = json.loads(N._csqtt_desired_body({"iface": "x", "line": "mrtt", "passwords": pw, "ice_lock": True}))
    check("2.1 and MRTT bodies carry none", set(b21) == {"passwords"} and set(bm) == {"passwords"}, (b21, bm))

    section("[8] start")
    os.makedirs(N._csqtt_dir("c25")); os.makedirs(N._csqtt_dir("c21")); os.makedirs(N._csqtt_dir("cnofile"))
    r25 = {"line": "2.5", "pw_seen": True, "passwords": pw, "iface": "c25"}
    r21 = {"pw_seen": True, "passwords": pw, "iface": "c21"}
    json.dump({"c25": r25, "c21": r21, "cnofile": dict(r25, iface="cnofile")}, open(N.CSQTT_RECORD, "w"))
    old_body = json.dumps({"passwords": [{"password": "pwA", "expires_at": 0, "vk_hash": "", "name": "A", "is_deactivated": False}]})
    for i in ("c25", "c21"):
        open(N._csqtt_dir(i) + "/desired.json", "w").write(old_body + "\n")
    N._csqtt_guard_backfill()
    d25 = json.load(open(N._csqtt_dir("c25") + "/desired.json"))
    check("a line-2.5 file an older noded wrote gets the keys, OFF, same passwords",
          (d25.get("ice_lock"), d25.get("dtls_only"), d25.get("vk_calls")) == (False, False, "own")
          and d25["passwords"] == json.loads(old_body)["passwords"], d25)
    check("a 2.1 server's file is left alone", open(N._csqtt_dir("c21") + "/desired.json").read() == old_body + "\n")
    check("a server with no file gets none", not os.path.exists(N._csqtt_dir("cnofile") + "/desired.json"))
    i_main = NSRC.index("\ndef main():")
    i_call, i_loop = NSRC.find("_csqtt_guard_backfill()", i_main), NSRC.find("    while True:", i_main)
    check("main() calls it before the loop", 0 < i_call < i_loop, (i_call, i_loop))

    section("[9] store")
    sd = os.path.join(TMP, "store"); os.makedirs(sd)
    c = sqlite3.connect(sd + "/csqtt.db")
    c.execute("CREATE TABLE passwords (password TEXT, ip TEXT, expires_at INT, up_bytes INT, down_bytes INT, is_deactivated INT, "
              "name TEXT, vk_hash TEXT, old_app_at INT, clock_off_at INT, wrap_at INT)")
    c.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    now = int(time.time())
    c.executemany("INSERT INTO passwords VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                  [("pwA", "10.0.0.2", 0, 1, 2, 0, "A", "", now - 3600, None, None), ("pwB", "10.0.0.3", 0, 1, 2, 0, "B", "", None, None, now - 8 * 86400),
                   ("pwC", "10.0.0.4", 0, 1, 2, 0, "C", "", None, now - 86400, now - 100), ("pwD", "10.0.0.5", 0, 1, 2, 0, "D", "", None, None, None)])
    c.executemany("INSERT INTO meta VALUES (?,?)", [("ice_lock", "0"), ("dtls_only", "1"), ("ice_count_since", str(now - 2 * 86400)),
                  ("ice_unknown", "12 %d" % (now - 600)), ("vk_calls", "hashes"), ("teams_links", "https://t/a,https://t/b"), ("main_password", "x")])
    c.commit(); c.close()
    r = N._csqtt_read_store(sd, "2.5")
    p_ = r.get("passwords") or {}
    check("times within 7 days as `ice`, none older or absent", p_.get("pwA", {}).get("ice") == [now - 3600, None, None]
          and "ice" not in p_.get("pwB", {}) and p_.get("pwC", {}).get("ice") == [None, now - 86400, now - 100] and "ice" not in p_.get("pwD", {}), p_)
    check("the meta rows as `store`", r.get("store") == {"ice_lock": False, "dtls_only": True, "since": now - 2 * 86400, "unknown": 12,
                                                          "vk_calls": "hashes", "teams_links": ["https://t/a", "https://t/b"]}, r.get("store"))
    c = sqlite3.connect(sd + "/csqtt.db"); c.execute("DROP TABLE meta"); c.commit(); c.close()
    r = N._csqtt_read_store(sd, "2.5")
    check("a store whose meta read fails keeps its passwords", len(r.get("passwords") or {}) == 4 and "store" not in r, r.keys())
    sd2 = os.path.join(TMP, "store253"); os.makedirs(sd2)
    c = sqlite3.connect(sd2 + "/csqtt.db")
    c.execute("CREATE TABLE passwords (password TEXT, ip TEXT, expires_at INT, up_bytes INT, down_bytes INT, is_deactivated INT, name TEXT, vk_hash TEXT)")
    c.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    c.execute("INSERT INTO passwords VALUES ('pwA','10.0.0.2',0,1,2,0,'A','')"); c.execute("INSERT INTO meta VALUES ('main_password','x')")
    c.commit(); c.close()
    r = N._csqtt_read_store(sd2, "2.5")
    check("a 2.5.3-shaped store adds nothing", "store" not in r and "ice" not in (r.get("passwords") or {}).get("pwA", {}), r)

    section("[10] ru apps")
    RU = list(P._AR_RU_APPS)
    L1 = {"node": "nflag", "iface": "csqtt1", "listen": "0.0.0.0:46100"}
    ar = lambda **k: dict({"apps_mode": "except", "packages": [], "domains_mode": "direct", "domains": [], "ips_mode": "direct", "ips": []}, **k)
    stored = lambda: nodes()["nflag"]["csqtt"]["csqtt1"].get("app_routing")
    code, r = req("/api/csqtt/set", dict(L1, app_routing=ar(packages=RU)))
    check("the panel's own validator takes every one of the 61", len(RU) == 61 and len(set(RU)) == 61 and code == 200
          and (stored() or {}).get("packages") == RU, (len(RU), code, r))
    code, r = req("/api/csqtt/set", dict(L1, app_routing=ar(packages=["com.a", "ru.rostel"], template_apps=True)))
    st = stored() or {}
    check("on with «except»: stored as the switch + the own apps", code == 200 and st.get("template_apps") is True
          and st.get("packages") == ["com.a", "ru.rostel"], (code, r, st))
    rep = (sync("nflag").get("csqtt1") or {}).get("app_routing") or {}
    check("the reply: the own apps, then the 61, none twice, no key", rep.get("packages") == ["com.a", "ru.rostel"] + RU[1:]
          and "template_apps" not in rep and rep.get("apps_mode") == "except", rep)
    st = stored() or {}
    check("a sync never writes them into the store", st.get("packages") == ["com.a", "ru.rostel"] and st.get("template_apps") is True, st)
    # The function itself: a sync parses the store afresh and saves nothing after its reply, so an in-place edit would be
    # lost today — this holds the guard for the day something saves after the reply.
    body = {"apps_mode": "except", "packages": ["com.a"], "template_apps": True}
    out = P._ar_for_node(body)
    check("the node's copy is a new dict: the record keeps its switch and its own apps",
          body == {"apps_mode": "except", "packages": ["com.a"], "template_apps": True} and out is not body
          and out.get("packages") == ["com.a"] + RU and "template_apps" not in out, (body, out.get("packages", [])[:3]))
    code, r = req("/api/csqtt/set", dict(L1, app_routing=ar(template_apps=True)))
    st = stored() or {}
    check("an empty own list and the switch stays «except»", code == 200 and st.get("apps_mode") == "except"
          and st.get("packages") == [] and st.get("template_apps") is True, (code, r, st))
    rep = (sync("nflag").get("csqtt1") or {}).get("app_routing") or {}
    check("…and its reply lists the 61", rep.get("packages") == RU and rep.get("apps_mode") == "except", rep)
    code, r = req("/api/csqtt/set", dict(L1, app_routing=ar(apps_mode="only", packages=["com.b"], template_apps=True)))
    st = stored() or {}
    check("«only these apps»: the switch is not stored", code == 200 and st.get("apps_mode") == "only" and "template_apps" not in st, st)
    code, r = req("/api/csqtt/set", dict(L1, app_routing=ar(packages=["com.a"], template_apps="yes")))
    check("a non-bool is a 400, nothing written", code == 400 and (stored() or {}).get("apps_mode") == "only", (code, r))
    code, r = req("/api/csqtt/set", dict(L1, app_routing=ar(packages=["com.a"])))
    rep = (sync("nflag").get("csqtt1") or {}).get("app_routing") or {}
    check("switched off: the own apps only", code == 200 and "template_apps" not in (stored() or {}) and rep.get("packages") == ["com.a"], rep)
    _c, u = req("/api/users/create", {"name": "ru-apps"})
    uid = ((u.get("data") or u).get("id")) if isinstance(u, dict) else None
    _c2, pr = req("/api/csqtt-peer/create", {"node": "nflag", "iface": "csqtt1", "title": "ru-apps · phone", "user_id": uid})
    code, r = req("/api/csqtt/set", dict(L1, app_routing_except=[{"who": {"users": [uid]}, "app_routing": ar(packages=["com.c"], template_apps=True)}]))
    got = sync("nflag").get("csqtt1") or {}
    bodies = got.get("ar_bodies") or []
    check("an exception's own rule with the switch: its body has the 61 after its own, no key", code == 200 and len(bodies) == 1
          and bodies[0].get("packages") == ["com.c"] + RU and "template_apps" not in bodies[0]
          and ((nodes()["nflag"]["csqtt"]["csqtt1"].get("app_routing_except") or [{}])[0].get("app_routing") or {}).get("template_apps") is True,
          (_c, uid, _c2, code, r, bodies))

    section("[11] mirror")
    s11 = snap("n26")
    row9 = {"iface": "csqtt9", "kind": "csqtt", "fork": "csqtt", "active": "active", "max_passwords": 500, "params": "", "line": "2.5",
            "version": "2.6.0", "listen": "0.0.0.0:46109", "tun_addr": "10.66.89.1/24", "passwords": {}}
    s11["csqtt"] += [dict(row9, store={"ice_lock": True, "dtls_only": False, "vk_calls": "hashes", "since": 1}),
                     dict(row9, iface="csqtt8", listen="0.0.0.0:46108", tun_addr="10.66.88.1/24", store={"ice_lock": False, "dtls_only": False, "vk_calls": ""})]
    code, r = req("/api/node/sync", {"snapshot": s11}, TOK["n26"])
    r9, r8 = (nodes()["n26"]["csqtt"].get(i) or {} for i in ("csqtt9", "csqtt8"))
    check("a server re-recorded from the report keeps what its store runs: the DTLS check on, «By links»",
          code == 200 and r9.get("line") == "2.5" and r9.get("ice_lock") is True and "dtls_only" not in r9 and r9.get("vk_calls") == "hashes", (code, r9))
    check("…one that runs both off and «Own call»: none of the keys", code == 200 and r8.get("line") == "2.5"
          and not ({"ice_lock", "dtls_only", "vk_calls"} & set(r8)), r8)

    section("[12] take-over")
    STORE = {"ice_lock": True, "dtls_only": False, "vk_calls": "hashes", "prov": "dion", "accounts": ["vk", "dion"]}

    def adopt(i, ver, line="2.5", body=None, **kw):
        c = dict({"iface": "for%d" % i, "pid": 1, "config_dir": "/etc/for%d" % i, "store_found": True, "listen": "0.0.0.0:47%03d" % i,
                  "tun_addr": "10.67.%d.1/24" % i, "users": [], "adoptable": True, "version": ver, "line": line}, **kw)
        code, r = req("/api/node/sync", {"snapshot": dict(snap("nflag"), csqtt_candidates=[c])}, TOK["nflag"])
        assert code == 200, (code, r)
        code, r = req("/api/csqtt/adopt", dict({"node": "nflag", "iface": c["iface"]}, **(body or {})))
        return code, r, nodes()["nflag"]["csqtt"].get(c["iface"])
    KEYS = {"ice_lock", "dtls_only", "vk_calls", "prov"}
    code, r, rec = adopt(1, "2.6.0", store=STORE)
    check("a 2.6 server keeps the protection it runs, «Calls» and the provider; what is off stays absent, its accounts are not recorded",
          code == 200 and {k: rec.get(k) for k in KEYS & set(rec)} == {"ice_lock": True, "vk_calls": "hashes", "prov": "dion"} and "accounts" not in rec, (code, r, rec))
    code, r, rec = adopt(2, "2.6.0", store={"ice_lock": False, "dtls_only": False, "vk_calls": "own", "accounts": []})
    check("…one with nothing set: none of the keys", code == 200 and not KEYS & set(rec), (code, r, rec))
    code, r, rec = adopt(3, "2.6.0")
    check("a node that can't say what is set there: refused, nothing recorded", code == 400 and r.get("code") == "node_too_old" and rec is None, (code, r, rec))
    code, r, rec = adopt(4, "2.6.0", store_found=False, body={"accept_no_store": True})
    check("…a store it couldn't read, accepted as lost: taken over as before", code == 200 and rec and not KEYS & set(rec), (code, r, rec))
    code, r, rec = adopt(5, "2.5.3")
    c21, r21, rec21 = adopt(6, "2.1.9-4", line="2.1")
    check("a 2.5 or 2.1 server on such a node: taken over as before", (code, c21) == (200, 200) and rec and rec21 and not KEYS & (set(rec) | set(rec21)), (r, r21))
    code, r = req("/api/csqtt/version", {"node": "nflag", "iface": "csqtt1", "ver": "2.5.3"})
    c7, r7, rec7 = adopt(7, "2.6.0", store=STORE)
    check("a node held on 2.5.3 would start 2.5.3 over it: refused, naming both versions' cause, nothing recorded",
          code == 200 and c7 == 400 and r7.get("code") == "version_older" and "2.6.0" in json.dumps(r7) and rec7 is None, (code, r, c7, r7, rec7))
    c8, r8, rec8 = adopt(8, "2.5.3")
    check("…a 2.5.3 server there: taken over", c8 == 200 and rec8, (c8, r8))
    req("/api/csqtt/version", {"node": "nflag", "iface": "csqtt1", "ver": ""})
    c7, r7, rec7 = adopt(7, "2.6.0", store=STORE)
    check("…released: taken over with its settings", c7 == 200 and (rec7 or {}).get("ice_lock") is True, (c7, r7, rec7))

    section("[13] candidate")
    def foreign(name, meta, table=True):
        d = os.path.join(TMP, name); os.makedirs(d)
        c = sqlite3.connect(d + "/csqtt.db")
        c.execute("CREATE TABLE passwords (password TEXT, ip TEXT, expires_at INT, up_bytes INT, down_bytes INT, is_deactivated INT, name TEXT, vk_hash TEXT)")
        c.execute("INSERT INTO passwords VALUES ('pwF','10.0.0.2',0,1,2,0,'F','')")
        if table:
            c.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)"); c.executemany("INSERT INTO meta VALUES (?,?)", meta)
        c.commit(); c.close()
        return d
    dirs = {"f26": foreign("f26", [("ice_lock", "1"), ("dtls_only", "0"), ("vk_calls", "server"), ("prov", "dion"), ("teams_links", "https://t/a"),
                                   ("vk_account", '{"state": "ok", "name": "Private Name"}'), ("dion_account", '{"state": "none"}')]),
            "f253": foreign("f253", [("main_password", "x")]), "fbare": foreign("fbare", [], table=False), "fgone": os.path.join(TMP, "nowhere")}
    N.NODE_KIND = "baremetal"
    N._proc_container = lambda pid: ""
    N._csqtt_exe_version = lambda pid: "2.6.0"
    N._csqtt_load = lambda: {}
    N._csqtt_procs = lambda *a, **k: [(100 + n, N._wdtt_flags_from_argv(["/usr/local/bin/csqtt", "--listen", "0.0.0.0:4700%d" % n, "--config-dir", d,
                                       "--iface", i, "--tun-addr", "10.68.%d.1/24" % n])) for n, (i, d) in enumerate(dirs.items())]
    cs = {c["iface"]: c for c in N.csqtt_candidates()}
    f26 = cs.get("f26") or {}
    check("a 2.6 server's candidate names what it runs, and its accounts by kind alone",
          f26.get("store") == {"ice_lock": True, "dtls_only": False, "vk_calls": "server", "prov": "dion", "accounts": ["vk"]}
          and "Private Name" not in json.dumps(f26), f26)
    check("…a 2.5.3 server's: nothing set; a store with no such rows keeps its users",
          (cs.get("f253") or {}).get("store") == {"accounts": []} and len((cs.get("fbare") or {}).get("users") or []) == 1
          and (cs.get("fbare") or {}).get("store") == {"accounts": []}, (cs.get("f253"), cs.get("fbare")))
    check("…a store it could not read: no word of settings", (cs.get("fgone") or {}).get("store_found") is False and "store" not in cs["fgone"], cs.get("fgone"))
finally:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except Exception:
        proc.kill()
    shutil.rmtree(TMP, ignore_errors=True)

if MODE:
    want = PLANTS[MODE][0]
    want = (want,) if isinstance(want, str) else want
    red = {s.split(" ")[0] for s, _ in FAILS}
    ok = all(w in red for w in want)
    print("\nPERTURB %s (%s) — red: %s" % ("OK" if ok else "FAILED", MODE, sorted(red)))
    sys.exit(0 if ok else 1)
print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d — %s" % (len(FAILS), FAILS)))
sys.exit(1 if FAILS else 0)
