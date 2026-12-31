#!/usr/bin/env python3
"""Self-test — csqtt version LINES, the panel's half (docs/CSQTT-LINES-PLAN.md §4.3, gates G1 + P2).

A REAL panel process (temp state, scratch port, no auth) offering the released lines (2.1, and 2.5 since 2026-10-16;
today csqtt-2.5.1) — until then a stand-in line played 2.5 — and the node's side played by POSTing snapshots to /api/node/sync.
`nnew` advertises `csqtt_lines`; `nold` is an older noded that does not.

  [1] G1         an old node gets today's reply for a 2.1 server (no `line`, 2.1's build) and NO `ver` at all for a
                 server whose record says another line — an old noded would put that build under every csqtt server
  [2] reply      a capable node gets each server's line and that line's build
  [3] refuse     2.5 on a node that cannot run it is a 400 naming the node; an unknown line is a 400; 2.1 is the
                 absent value in the record; a switch is logged
  [4] publish    csqtt_cfg carries `line` (or the next save from the SPA posts it back as 2.1) and /api/state lists
                 the lines on offer
  [5] holds      versions + rollback are per (node, line): 2.5's picker lists 2.5's builds, a 2.1 build is refused
                 there, the hold lands on fork:csqtt@2.5 and moves only the 2.5 server's `ver`
  [6] updates    a 2.5 server is its own update unit: behind 2.5's latest it is a row {fork: csqtt, line: 2.5}; a
                 2.1 server on 2.1's newest is not behind (and a 2.5 server is never "behind" 2.1's latest)
  [7] prune      every line's current build and a per-line hold are in the mirror's needed-set
  [8] mirror     a server the node runs with no record is recorded with the line it runs (or the next reply
                 would ask the node to switch it to 2.1)
  [9] default    the released lines are on offer; a stand-in never replaces a real line (2.1, or the released 2.5) and
                 one naming an unpublished build adds nothing
  [10] unoffered a server recorded on a line this panel does not offer (a stand-in line dropped, a panel rolled back) gets
                 no line and no build — the node keeps what runs — and the mirror records such a line as it runs
  code review (2026-10-08):
  [11] running   during a pending/failed switch (record 2.5, the node runs 2.1) the version endpoints act on the line
                 the server RUNS — the one its update row and Version row show — and the reply names that line's
                 build as `cur_ver` so it keeps getting updates
  [12] offline   a hold for a server on a line this panel does not offer is refused, saying why (no build of that
                 line is listed here); no 2.1 hold results
  [13] app routing  /api/csqtt/set on a 2.5 server stores the validated rule (normalised), refuses a bad one leaving the
                 stored rule, removes it on an all-defaults one; a switch to 2.1 drops it and a 2.1 server stores none
  S13a (2026-10-28):
  [14] 2.5.3     the 2.5 line lists 2.6.1 first (1.8.14), then 2.6.0, 2.5.3, 2.5.1-2 and 2.5.1 for a rollback, 2.5.2 not at all; a 2.5
                 server with no hold, on a node that does not write 2.6's protections, is asked for 2.5.3, a hold on 2.5.1-2 takes it back there, and 2.1's reply is as before
  [15] address   2.5.3 does not start on a host number in .2–.250: a 2.5 server stored on one (typed, switched from 2.1,
                 already there) is SENT .1 of its /24 and keeps its record as typed (operator, 2026-10-29); .0 .1 .251 are sent
                 as stored, a 2.1 server keeps .5, and an older node (no 2.5 build) is sent what is stored
  [16] staged    verify F7/F8: the node restarts on a new build or line before it writes a new address, so while a server
                 still reports its old one the reply keeps it on what it runs — its 2.5 line gets no `ver` (every server
                 on that line), a pending switch waits on the line it runs, a server running 2.5 asked back to 2.1 is
                 sent .1 until it runs 2.1 — and the sync after names the build and line

Run: python3 tests/csqtt_lines_panel_selftest.py   (0 = pass)
     --perturb <name>  plants one regression and expects RED on its section:
                       g1 [1] · refuse [3] · publish [4] · holdkey [5] · split [6] · needed [7] · mirror [8] ·
                       override [9] · unoffered [10] · runline / runline-get / curver [11] · refuseoff [12] ·
                       arstore / arclear / ar21 [13] · list253 / listroll / list260 [14] · tunbad / tun21 [15] ·
                       stage / stayall / curpop / f8 [16] · forkline / forkleave / forkversion / forkver / forkcheck /
                       forkunknown / forkadopt / forkhold / forkvouch [17] · createline / linename [18]
  [17] fork      MRTT is a csqtt FORK, not a version (operator 2026-11-25): created on the fork it records fork + line mrtt and
                 the node is sent MRTT's build; asked for as a Version it is refused; leaving it for amurcanov lands on 2.5 and
                 back; a node that cannot run it refuses it, naming MRTT; the Version control offers 2.1 and 2.5 only; its
                 latest is upstream's newest, chosen by the line (1.8.12 item 33); an unknown line is "not offered", never "a fork"; a found MRTT server is never
                 taken over; an MRTT server's hold is its line's (fork:csqtt@mrtt), so a held one leaves the update badge;
                 a csqtt-kind build vouches under either csqtt fork (a switch pending or fallen back); a fork switch keeps
                 the extra flags, both ways — MRTT takes none (the node does not pass them), csqtt's apply again on csqtt
  1.8.12 item 28:
  [18] create    2.1 is not offered for a NEW server: a create that names no line is made on 2.5 (the app's line); on a node
                 that cannot run 2.5 it is refused (node_too_old) and nothing is written, never a 2.1 server instead; a create
                 that names 2.1 is 2.1; an edit that names no line keeps the server's, and an edit's "line": "" is still 2.1;
                 a record with no line still reads as 2.1
"""
import importlib.machinery, importlib.util, json, os, shutil, socket, subprocess, sys, tempfile, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")

PLANTS = {
    "g1": ("[1]", "        elif _line != CSQTT_DEFAULT_LINE:\n            _cver = \"\"", "        elif False:\n            _cver = \"\""),
    "refuse": (("[3]", "[18]"), "                if _ln not in (_lsnap.get(\"csqtt_lines\") or []):", "                if False:"),
    "publish": ("[4]", "\"dns_orig\", \"bind_ip\", \"line\",\n", "\"dns_orig\", \"bind_ip\",\n"),
    "holdkey": (("[5]", "[11]"), "    return \"fork:csqtt\" if line == CSQTT_DEFAULT_LINE else \"fork:csqtt@\" + line",
                "    return \"fork:csqtt\""),
    "split": ("[6]", "                if _cl and _cl != CSQTT_DEFAULT_LINE:\n                    _cf += \"@\" + _cl\n",
              "                pass\n"),
    "needed": ("[7]", "    for _cl in CSQTT_LINES:                   # every line's current build",
               "    for _cl in [CSQTT_DEFAULT_LINE]:          # every line's current build"),
    "override": ("[9]", "and line not in CSQTT_LINES and builds:", "and builds:"),
    "unoffered": ("[10]", "        if _line not in CSQTT_LINES:\n", "        if False:\n"),
    "runline-get": ("[11]", "        _vl = (_csqtt_run_line(((deps.get(\"node_snaps\") or {}).get(nid)), _qi, _vi) if _vi",
                    "        _vl = (_csqtt_line_of(_vi) if _vi"),
    "runline": (("[11]", "[12]"), "        _vl = (_csqtt_run_line(((deps.get(\"node_snaps\") or {}).get(nid)), iface, ((nodes[nid].get(\"csqtt\")) or {}).get(iface))",
                "        _vl = (_csqtt_line_of(((nodes[nid].get(\"csqtt\")) or {}).get(iface))"),
    "curver": (("[11]", "[16]"), "            if _run and _run != _line and _run in CSQTT_LINES:", "            if False:"),
    "refuseoff": ("[12]", "        if _vl not in CSQTT_LINES:\n            # a server on a line", "        if False:\n            # a server on a line"),
    "arstore": ("[13]", "            _ar, _are = _validate_app_routing(body.get(\"app_routing\"))",
                "            _ar, _are = body.get(\"app_routing\"), None"),
    "arclear": ("[13]", "                else:\n                    inst.pop(\"app_routing\", None)\n", "                else:\n                    pass\n"),
    "ar21": ("[13]", "            inst.pop(\"app_routing\", None)            # 2.1 has no App routing", "            pass                                     # 2.1 has no App routing"),
    "list253": (("[3]", "[14]", "[16]"), "(\"2.6.0\", \"csqtt-2.6.0\"), (\"2.5.3\", \"csqtt-2.5.3\"), ", "(\"2.6.0\", \"csqtt-2.6.0\"), "),
    "list26x": (("[14]", "[18]"), "\"2.5\": [(\"2.6.1\", \"csqtt-2.6.1\"), (\"2.6.0\", \"csqtt-2.6.0\"), ", "\"2.5\": ["),
    "list261": ("[14]", "\"2.5\": [(\"2.6.1\", \"csqtt-2.6.1\"), ", "\"2.5\": ["),
    "linename": ("[18]", "    return \"MRTT\" if line == \"mrtt\" else \"csqtt \" + _csqtt_line_names().get(line, str(line))", "    return \"MRTT\" if line == \"mrtt\" else \"csqtt \" + str(line)"),
    "listroll": ("[14]", "(\"2.5.3\", \"csqtt-2.5.3\"), (\"2.5.1-2\", \"csqtt-2.5.1-2\"), ", "(\"2.5.3\", \"csqtt-2.5.3\"), "),
    "tunbad": (("[15]", "[16]"), "    if len(octs) == 4 and octs[3].isdigit() and 2 <= int(octs[3]) <= 250:", "    if False:"),
    "tun21": (("[15]", "[16]"), "            if _tun and (_line != CSQTT_DEFAULT_LINE or _run not in (\"\", CSQTT_DEFAULT_LINE)):", "            if _tun:"),
    "stage": ("[16]", "                        and str(_row.get(\"tun_addr\") or \"\") != merged[\"tun_addr\"]):", "                        and False):"),
    "stayall": ("[16]", "        if merged.get(\"line\") in _stay:\n            merged.pop(\"ver\", None)", "        if merged.get(\"line\") in _stay:\n            pass"),
    "curpop": ("[16]", "            merged.pop(\"cur_ver\", None)\n", "            pass\n"),
    "f8": ("[16]", "(_line != CSQTT_DEFAULT_LINE or _run not in (\"\", CSQTT_DEFAULT_LINE))", "_line != CSQTT_DEFAULT_LINE"),
    "mirror": (("[8]", "[10]"), "                    _inst[\"line\"] = _rep[\"line\"]", "                    pass"),
    "forkline": ("[17]", "        if _fl:\n            body = dict(body, line=_fl)\n", "        if False:\n            body = dict(body, line=_fl)\n"),
    "forkleave": ("[17]", "            body = dict(body, line=\"2.5\")\n", "            pass\n"),
    "forkversion": (("[4]", "[17]"), "            \"csqtt_lines\": _csqtt_version_lines(),", "            \"csqtt_lines\": list(CSQTT_LINES),"),
    "forkcheck": ("[17]", "                _l = _csqtt_fork_line(fid) or CSQTT_DEFAULT_LINE   # MRTT: upstream's newest",
                  "                _l = CSQTT_DEFAULT_LINE   # MRTT: upstream's newest"),
    "forkunknown": ("[17]", "str(body.get(\"line\") or \"\").strip() in set(CSQTT_LINES) - set(_csqtt_version_lines()):",
                    "str(body.get(\"line\") or \"\").strip() not in [CSQTT_DEFAULT_LINE, \"\"] + _csqtt_version_lines():"),
    "forkadopt": ("[17]", "            if _ln not in _csqtt_version_lines():     # a fork's own line (MRTT)", "            if False:     # a fork's own line (MRTT)"),
    "forkhold": ("[17]", "_csqtt_hold_svc(_ln or CSQTT_DEFAULT_LINE) if kind == \"csqtt\" else _turn_hold_key(kind, fork)", "_turn_hold_key(kind, fork)"),
    "forkvouch": ("[17]", "] if csq else [fork]\n", "] if False else [fork]\n"),
    "createline": ("[18]", "            if \"line\" not in body:\n                body = dict(body, line=APP_LINE)\n", "            pass\n"),
    "forkver": ("[17]", "    if (TURN_SERVERS.get(fork.partition(\"@\")[0]) or {}).get(\"kind\") == \"csqtt\":", "    if fork == \"csqtt\" or fork.startswith(\"csqtt@\"):"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
SECTION = [""]
FAILS = []
def section(s):
    SECTION[0] = s; print(s, flush=True)
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))

TMP = tempfile.mkdtemp(prefix="csqtt-lines-panel-")
server = SERVER
# No GitHub: upstream's newest MRTT (1.8.12 item 33) reads as v2.3, every other curl fails as an unreachable host would —
# for the panel this gate starts and for the copies it loads alike.
os.makedirs(os.path.join(TMP, "bin"))
open(os.path.join(TMP, "bin", "curl"), "w").write("#!/bin/sh\ncase \"$*\" in *ttrroyy/MRTT/releases/latest*) "
                                               "printf %s https://github.com/ttrroyy/MRTT/releases/tag/v2.3; exit 0;; esac\nexit 6\n")
os.chmod(os.path.join(TMP, "bin", "curl"), 0o755)
os.environ["PATH"] = os.path.join(TMP, "bin") + os.pathsep + os.environ.get("PATH", "")
if MODE:
    _sec, old, new = PLANTS[MODE]
    src = open(SERVER, encoding="utf-8").read()
    assert src.count(old) == 1, "plant anchor for %s matched %d times — this run would measure nothing" % (MODE, src.count(old))
    server = os.path.join(TMP, "swg-panel-server")
    open(server, "w", encoding="utf-8").write(src.replace(old, new))

def load(name, standin):
    if standin:
        os.environ["SWG_CSQTT_STANDIN"] = standin
    else:
        os.environ.pop("SWG_CSQTT_STANDIN", None)
    ld = importlib.machinery.SourceFileLoader(name, server)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    try:
        ld.exec_module(m)
    except SystemExit:
        pass
    return m
P = load("swgpanel_lines", "")
P1 = load("swgpanel_lines_off", "")
for _m in (P, P1):   # MRTT's version: MRTT_BASE, never a panel installed on this host
    _m.MRTT_VERSION_PATH = os.path.join(TMP, "mrtt-version.json"); _m._MRTT_VER.clear()
# The line's newest build below 2.6 — read, not spelled: what the nodes here get, which say nothing about 2.6's protections (a
# 1.8.12 noded); a node that writes them gets 2.6 (tests/csqtt26_selftest.py).
V25, T25 = next((v, t) for v, t in P.CSQTT_LINES["2.5"] if not v.startswith("2.6"))
L25 = list(P.CSQTT_LINES["2.5"])      # …and every 2.5 build the panel lists, newest first (2.5.1-2, 2.5.1 kept for a rollback)


state = os.path.join(TMP, "state"); os.makedirs(state); stats = os.path.join(TMP, "stats"); os.makedirs(stats)
NODES = os.path.join(state, "nodes.json")
C1 = {"listen": "0.0.0.0:46000", "tun_addr": "10.66.67.1/24", "max_passwords": 500}
json.dump({n: {"id": n, "name": n, "links": {}, "ifaces": {},
               "csqtt": {"csqtt1": dict(C1, tun_addr="10.66.%d.1/24" % (67 + i))}} for i, n in enumerate(("nnew", "nold"))},
          open(NODES, "w"))
open(os.path.join(state, "users.json"), "w").write("{}\n")
fleet = os.path.join(TMP, "fleet.json")
json.dump({"nodes_path": NODES, "roster_path": os.path.join(state, "users.json"), "stats_dir": stats}, open(fleet, "w"))
# up when ITS OWN log names its port (a neighbour gate's panel can take a port picked free: tests/_panel_up.py)
sys.path.insert(0, HERE)
from _panel_up import start_panel  # noqa: E402
try:
    proc, PORT = start_panel(server, {**os.environ, "SWG_PANEL_FLEET": fleet, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
                                      "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "",
                                      "SWG_PANEL_STATE_TTL": "0"}, os.path.join(TMP, "panel.log"))
except RuntimeError:                       # it stopped its own panel; the copies and the state go too (the finally below is not reached)
    shutil.rmtree(TMP, ignore_errors=True)
    raise

def req(path, data=None, token=None):
    r = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, path),
                               data=json.dumps(data).encode() if data is not None else None,
                               headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            raw = resp.read(); code = resp.status
    except urllib.error.HTTPError as e:
        raw = e.read(); code = e.code
    try:
        return code, json.loads(raw or b"{}")
    except Exception:
        return code, {"raw": raw[:200]}

try:
    TOK = {n: req("/api/nodes/rotate", {"id": n})[1]["data"]["token"] for n in ("nnew", "nold")}

    def nodes():
        return json.load(open(NODES))
    def put_csqtt(nid, iface, rec):
        n = nodes(); n[nid].setdefault("csqtt", {})[iface] = rec
        with open(NODES + ".tmp", "w") as f:
            json.dump(n, f)
        os.replace(NODES + ".tmp", NODES)
    NNEW_LINES = ["2.1", "2.5"]
    def snap(nid, rows=None):
        s = {"hostname": nid, "generated_at": int(time.time()), "noded_version": "t", "interfaces": {},
             "csqtt": rows if rows is not None else [{"iface": i, "kind": "csqtt", "fork": "csqtt", "active": "active",
                                                       "version": "2.1.9-4", "line": "2.1", "max_passwords": 500, "params": ""}
                                                      for i in (nodes()[nid].get("csqtt") or {})]}
        if nid == "nnew":
            s["csqtt_lines"] = list(NNEW_LINES)
        else:
            for r in s["csqtt"]:
                r.pop("line", None)
        return s
    def sync(nid, rows=None):
        code, r = req("/api/node/sync", {"snapshot": snap(nid, rows)}, TOK[nid])
        assert code == 200, (code, r)
        return r.get("csqtt") or {}

    section("[1] G1 — an old node")
    r = sync("nold")
    c1 = r.get("csqtt1") or {}
    check("a 2.1 server: no `line` in the reply", "line" not in c1, c1)
    check("a 2.1 server: 2.1's current build, as today", c1.get("ver") == "2.1.9-4", c1.get("ver"))
    put_csqtt("nold", "csqtt2", dict(C1, tun_addr="10.66.90.1/24", listen="0.0.0.0:46010", line="2.5"))
    c2 = (sync("nold").get("csqtt2") or {})
    check("a server recorded on 2.5: no `ver` at all (nothing for the old noded to swap)", "ver" not in c2, c2)
    check("…and no `line`", "line" not in c2, c2)

    section("[2] a capable node")
    c1 = sync("nnew").get("csqtt1") or {}
    check("a 2.1 server gets line 2.1 and 2.1's build", c1.get("line") == "2.1" and c1.get("ver") == "2.1.9-4", c1)

    section("[3] switching from the panel")
    code, r = req("/api/csqtt/set", {"node": "nold", "iface": "csqtt1", "line": "2.5"})
    check("2.5 on a node that cannot run it is refused", code == 400 and r.get("code") == "node_too_old", (code, r))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt1", "line": "9.9"})
    check("a line the panel does not offer is refused", code == 400, (code, r))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt1", "line": "2.5"})
    check("2.5 on a capable node is accepted", code == 200, (code, r))
    check("the record says line 2.5", (nodes()["nnew"]["csqtt"]["csqtt1"]).get("line") == "2.5", nodes()["nnew"]["csqtt"]["csqtt1"])
    c1 = sync("nnew").get("csqtt1") or {}
    check("the next reply asks for line 2.5 with 2.5's build", c1.get("line") == "2.5" and c1.get("ver") == V25, c1)
    code, ev = req("/api/events?limit=50")
    check("the switch is in the activity log", "Switching a csqtt server's version" in json.dumps(ev), str(ev)[:200])

    section("[4] what the SPA reads")
    code, st = req("/api/state")
    d = st.get("data") or st
    nn = next((n for n in (d.get("nodes") or []) if n.get("id") == "nnew"), {})
    check("csqtt_cfg publishes the line", ((nn.get("csqtt_cfg") or {}).get("csqtt1") or {}).get("line") == "2.5", nn.get("csqtt_cfg"))
    check("/api/state offers the Versions 2.1 and 2.5 (MRTT is a fork, not a version)", d.get("csqtt_lines") == ["2.1", "2.5"], d.get("csqtt_lines"))

    section("[5] versions and holds per line")
    put_csqtt("nnew", "csqtt2", dict(C1, tun_addr="10.66.91.1/24", listen="0.0.0.0:46020"))
    sync("nnew", [{"iface": "csqtt1", "kind": "csqtt", "fork": "csqtt", "line": "2.5", "version": V25, "max_passwords": 500, "params": ""},
                  {"iface": "csqtt2", "kind": "csqtt", "fork": "csqtt", "line": "2.1", "version": "2.1.9-4", "max_passwords": 500, "params": ""}])   # the switch landed
    code, v = req("/api/csqtt/versions?node=nnew&iface=csqtt1")
    vd = v.get("data") or {}
    check("2.5's picker lists 2.5's builds — those this node may get (no 2.6: it writes no protections)", vd.get("line") == "2.5"
          and vd.get("versions") == [v for v, _ in L25 if not v.startswith("2.6")], vd)
    code, v = req("/api/csqtt/versions?node=nnew&iface=csqtt2")
    check("2.1's picker lists 2.1's builds", (v.get("data") or {}).get("versions", [None])[0] == "2.1.9-4", v)
    code, r = req("/api/csqtt/version", {"node": "nnew", "iface": "csqtt1", "ver": "2.1.9-4"})
    check("a 2.1 build is not a 2.5 rollback target", code == 400, (code, r))
    code, r = req("/api/csqtt/version", {"node": "nnew", "iface": "csqtt1", "ver": V25})
    holds = json.load(open(os.path.join(state, "turn-holds.json"))) if os.path.exists(os.path.join(state, "turn-holds.json")) else {}
    check("the hold lands on fork:csqtt@2.5", code == 200 and "nnew|fork:csqtt@2.5" in holds and "nnew|fork:csqtt" not in holds, (code, holds))
    rr = sync("nnew", [{"iface": "csqtt1", "kind": "csqtt", "fork": "csqtt", "line": "2.5", "version": V25, "max_passwords": 500, "params": ""},
                       {"iface": "csqtt2", "kind": "csqtt", "fork": "csqtt", "line": "2.1", "version": "2.1.9-4", "max_passwords": 500, "params": ""}])
    check("the 2.1 server's ver is untouched by 2.5's hold", (rr.get("csqtt2") or {}).get("ver") == "2.1.9-4", rr.get("csqtt2"))
    check("state's turn_holds names the 2.5 hold apart", ((d2 := (req("/api/state")[1].get("data") or {})).get("turn_holds") or {}).get("nnew", {}).get("csqtt@2.5") == V25, d2.get("turn_holds"))

    section("[6] updates per line")
    deps = {"node_snaps": {"n": {"csqtt": [
        {"iface": "a", "fork": "csqtt", "line": "2.5", "version": "2.1.9-2"},
        {"iface": "b", "fork": "csqtt", "line": "2.1", "version": "2.1.9-4"},
        {"iface": "c", "fork": "csqtt", "version": "2.1.9-4"}]}}}
    P.TURN_HOLDS_PATH = os.path.join(TMP, "holds-mod.json")
    P._check_turn_latest(deps)
    rows = P.turn_updates_view(deps)
    check("one row: the 2.5 server behind 2.5's latest", [(x.get("fork"), x.get("line"), x.get("ids"), x.get("latest")) for x in rows] == [("csqtt", "2.5", ["a"], V25)], rows)
    deps["node_snaps"]["n"]["csqtt"][0]["version"] = V25
    P._check_turn_latest(deps)
    check("a 2.5 server on 2.5's newest is not behind 2.1's latest", P.turn_updates_view(deps) == [], P.turn_updates_view(deps))

    section("[7] the mirror's needed-set")
    P.Handler.deps = {"stats_dir": stats}
    _real25 = P.CSQTT_LINES["2.5"]
    P.CSQTT_LINES["2.5"] = [("2.5.0-1", "csqtt-2.5.0-1")]
    json.dump({"x|fork:csqtt@2.5": {"tag": "2.5.0-0"}}, open(P.TURN_HOLDS_PATH, "w"))
    need = (P._turn_bins_needed() or {}).get(P.CSQTT_MIRROR_OWNER) or set()
    check("2.5's current build is needed", "2.5.0-1" in need, need)
    check("2.1's current build is needed", "2.1.9-4" in need, need)
    check("a 2.5 hold is needed", "2.5.0-0" in need, need)
    P.CSQTT_LINES["2.5"] = _real25

    section("[8] the T-18 mirror records the running line")
    rows = [{"iface": "csqtt1", "kind": "csqtt", "fork": "csqtt", "line": "2.5", "version": V25, "max_passwords": 500, "params": ""},
            {"iface": "csqtt2", "kind": "csqtt", "fork": "csqtt", "line": "2.1", "version": "2.1.9-4", "max_passwords": 500, "params": ""},
            {"iface": "csqtt7", "kind": "csqtt", "fork": "csqtt", "line": "2.5", "version": V25, "listen": "0.0.0.0:46070",
             "tun_addr": "10.66.97.1/24", "max_passwords": 500, "params": "", "passwords": {}}]
    rr = sync("nnew", rows)
    rec7 = (nodes()["nnew"].get("csqtt") or {}).get("csqtt7") or {}
    check("the mirrored record says line 2.5", rec7.get("line") == "2.5", rec7)
    check("…so the reply does not ask the node to switch it", (rr.get("csqtt7") or {}).get("line") in (None, "2.5") and
          ((sync("nnew", rows).get("csqtt7") or {}).get("line") == "2.5"), rr.get("csqtt7"))

    section("[9] the default: the released lines")
    check("2.1, 2.5 and mrtt on offer", list(P1.CSQTT_LINES) == ["2.1", "2.5", "mrtt"], list(P1.CSQTT_LINES))
    check("a stand-in naming an unpublished build adds nothing", (P1._csqtt_standin("2.6=9.9.9") or True) and list(P1.CSQTT_LINES) == ["2.1", "2.5", "mrtt"])
    check("a stand-in cannot replace 2.1", (P1._csqtt_standin("2.1=2.0.1") or True) and P1.CSQTT_LINES["2.1"][0][0] == "2.1.9-4")
    P1._csqtt_standin("2.5=2.1.9-3")
    check("a stand-in cannot replace the released 2.5", P1.CSQTT_LINES["2.5"] == L25, P1.CSQTT_LINES["2.5"])

    section("[10] a line this panel does not offer")
    put_csqtt("nnew", "csqtt8", dict(C1, tun_addr="10.66.98.1/24", listen="0.0.0.0:46080", line="3.0"))
    c8 = sync("nnew", rows + [{"iface": "csqtt8", "kind": "csqtt", "fork": "csqtt", "line": "3.0", "version": "3.0.0-1", "max_passwords": 500, "params": ""}]).get("csqtt8") or {}
    check("no line in the reply (the node keeps what runs)", "line" not in c8, c8)
    check("no build in the reply", "ver" not in c8, c8)
    rows9 = rows + [{"iface": "csqtt9", "kind": "csqtt", "fork": "csqtt", "line": "3.0", "version": "3.0.0-1", "listen": "0.0.0.0:46090",
                     "tun_addr": "10.66.99.1/24", "max_passwords": 500, "params": "", "passwords": {}}]
    sync("nnew", rows9)
    check("the mirror records a line it does not offer as it runs", ((nodes()["nnew"].get("csqtt") or {}).get("csqtt9") or {}).get("line") == "3.0",
          (nodes()["nnew"].get("csqtt") or {}).get("csqtt9"))
    section("[11] the line a server runs, during a pending switch")
    put_csqtt("nnew", "csqtt5", dict(C1, tun_addr="10.66.95.1/24", listen="0.0.0.0:46050", line="2.5"))
    rows11 = rows + [{"iface": "csqtt5", "kind": "csqtt", "fork": "csqtt", "line": "2.1", "version": "2.1.9-4", "max_passwords": 500, "params": "",
                      "line_failed": {"line": "2.5", "ver": V25, "why": "x"}}]
    c5 = sync("nnew", rows11).get("csqtt5") or {}
    check("the reply still asks for 2.5 with 2.5's build", c5.get("line") == "2.5" and c5.get("ver") == V25, c5)
    check("…and names the build of the 2.1 it runs as cur_ver", c5.get("cur_ver") == "2.1.9-4", c5)
    code, v = req("/api/csqtt/versions?node=nnew&iface=csqtt5")
    check("its rollback picker is 2.1's (what runs)", (v.get("data") or {}).get("line") == "2.1", v)
    code, r = req("/api/csqtt/version", {"node": "nnew", "iface": "csqtt2", "ver": "2.1.9-3"})   # a 2.1 hold on this node
    check("(setup) a 2.1 hold is set on the node", code == 200 and "nnew|fork:csqtt" in json.load(open(os.path.join(state, "turn-holds.json"))), (code, r))
    code, r = req("/api/csqtt/version", {"node": "nnew", "iface": "csqtt5", "ver": ""})     # Update from its (2.1) row
    holds = json.load(open(os.path.join(state, "turn-holds.json")))
    check("Update from its row releases the 2.1 hold", code == 200 and "nnew|fork:csqtt" not in holds, (code, holds))
    check("…and leaves the 2.5 hold alone", "nnew|fork:csqtt@2.5" in holds, holds)

    section("[12] a hold for a line this panel does not offer")
    code, r = req("/api/csqtt/version", {"node": "nnew", "iface": "csqtt8", "ver": "2.1.9-3"})
    check("refused", code == 400 and "isn't a version" in json.dumps(r), (code, r))
    holds = json.load(open(os.path.join(state, "turn-holds.json")))
    check("…and no 2.1 hold was set by it", "nnew|fork:csqtt" not in holds, holds)

    section("[13] App routing through /api/csqtt/set")
    put_csqtt("nnew", "csqtt6", dict(C1, tun_addr="10.66.96.1/24", listen="0.0.0.0:46060", line="2.5"))
    rec6 = lambda: (nodes()["nnew"].get("csqtt") or {}).get("csqtt6") or {}
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt6", "app_routing": {"domains": "www.ya.ru vk.com", "ips": ["192.168.1.10/24"]}})
    ar = rec6().get("app_routing") or {}
    check("a 2.5 server stores the rule as the app applies it", code == 200 and ar.get("domains") == ["ya.ru", "vk.com"]
          and ar.get("ips") == ["192.168.1.0/24"], (code, r, ar))
    check("…and the node's reply carries it", (sync("nnew").get("csqtt6") or {}).get("app_routing") == ar, ar)
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt6", "app_routing": {"ips": ["2001:db8::/32"]}})
    check("a bad rule is a 400 and the stored one stays", code == 400 and rec6().get("app_routing") == ar, (code, r, rec6().get("app_routing")))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt6", "app_routing": {"apps_mode": "all"}})
    check("an all-defaults rule removes it", code == 200 and "app_routing" not in rec6(), (code, rec6()))
    req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt6", "app_routing": {"domains": ["ya.ru"]}})
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt6", "line": "2.1"})
    check("a switch to 2.1 drops the rule (2.1 has none; never kept hidden)", code == 200 and "app_routing" not in rec6(), (code, rec6()))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt6", "app_routing": {"domains": ["ya.ru"]}})
    check("a 2.1 server stores none", code == 200 and "app_routing" not in rec6(), (code, rec6()))

    section("[14] csqtt 2.5.3 on the 2.5 line")
    vs = [v for v, _ in P.CSQTT_LINES["2.5"]]
    check("2.6.1 first, then 2.6.0 and 2.5.3; 2.5.1-2 and 2.5.1 kept for a rollback", vs == ["2.6.1", "2.6.0", "2.5.3", "2.5.1-2", "2.5.1"], vs)
    check("2.6.1 and 2.6.0 resolve to their releases", [P._csqtt_tag_for(v) for v in ("2.6.1", "2.6.0")] == ["csqtt-2.6.1", "csqtt-2.6.0"], vs)
    check("2.5.2 is not listed (2.5.3 is the same server)", "2.5.2" not in vs, vs)
    check("2.5.3 resolves to its release", P._csqtt_tag_for("2.5.3") == "csqtt-2.5.3", P._csqtt_tag_for("2.5.3"))
    put_csqtt("nnew", "csqtt30", dict(C1, tun_addr="10.66.130.1/24", listen="0.0.0.0:46300", line="2.5"))
    r30 = [{"iface": "csqtt30", "kind": "csqtt", "fork": "csqtt", "line": "2.5", "version": "2.5.1-2", "max_passwords": 500, "params": ""},
           {"iface": "csqtt2", "kind": "csqtt", "fork": "csqtt", "line": "2.1", "version": "2.1.9-4", "max_passwords": 500, "params": ""}]
    json.dump({}, open(os.path.join(state, "turn-holds.json"), "w"))
    rr = sync("nnew", r30)
    check("a 2.5 server with no hold is asked for 2.5.3 (its node writes no protections: never 2.6)", (rr.get("csqtt30") or {}).get("ver") == "2.5.3", rr.get("csqtt30"))
    check("…and a 2.1 server still for 2.1's build, line 2.1", (rr.get("csqtt2") or {}).get("ver") == "2.1.9-4"
          and (rr.get("csqtt2") or {}).get("line") == "2.1", rr.get("csqtt2"))
    code, r = req("/api/csqtt/version", {"node": "nnew", "iface": "csqtt30", "ver": "2.5.1-2"})
    check("a rollback to 2.5.1-2 is accepted", code == 200, (code, r))
    check("…and the next reply names 2.5.1-2", (sync("nnew", r30).get("csqtt30") or {}).get("ver") == "2.5.1-2", r)

    section("[15] the 2.5 address rule")
    rec = lambda i: (nodes()["nnew"].get("csqtt") or {}).get(i)
    def mk(i, sub, port, line=None):
        return req("/api/csqtt/set", {"node": "nnew", "iface": i, "tun_addr": sub, "listen": "0.0.0.0:%d" % port,
                                      "max_passwords": 500, "stopped": False, **({"line": line} if line else {})})
    for i, sub, port, line in (("csqtt40", "10.66.140.5/24", 46400, "2.5"), ("csqtt41", "10.66.141.1/24", 46410, "2.5"),
                               ("csqtt42", "10.66.142.0/24", 46420, "2.5"), ("csqtt43", "10.66.143.251/24", 46430, "2.5"),
                               ("csqtt44", "10.66.144.5/24", 46440, "2.1")):
        code, r = mk(i, sub, port, line)
        check("%s saved on %s (%s)" % (i, sub, line or "2.1"), code == 200 and (rec(i) or {}).get("tun_addr") == sub, (code, r))
    put_csqtt("nnew", "csqtt45", dict(C1, tun_addr="10.66.145.250/24", listen="0.0.0.0:46450", line="2.5"))
    r15 = sync("nnew")
    got = {i: (r15.get(i) or {}).get("tun_addr") for i in ("csqtt40", "csqtt41", "csqtt42", "csqtt43", "csqtt44", "csqtt45")}
    check("a 2.5 server stored on .5 is sent .1 of its /24", got["csqtt40"] == "10.66.140.1/24", got)
    check("…one already stored on .250 too", got["csqtt45"] == "10.66.145.1/24", got)
    check("…and both records keep what was typed", rec("csqtt40")["tun_addr"] == "10.66.140.5/24" and rec("csqtt45")["tun_addr"] == "10.66.145.250/24",
          (rec("csqtt40"), rec("csqtt45")))
    check(".1, .0 and .251 are sent as stored", (got["csqtt41"], got["csqtt42"], got["csqtt43"]) == ("10.66.141.1/24", "10.66.142.0/24", "10.66.143.251/24"), got)
    check("a 2.1 server on .5 is sent .5 (2.1 runs it)", got["csqtt44"] == "10.66.144.5/24", got)
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt44", "line": "2.5"})
    check("its switch to 2.5 is accepted, and the next reply sends it .1", code == 200
          and (sync("nnew").get("csqtt44") or {}).get("tun_addr") == "10.66.144.1/24", (code, r))
    put_csqtt("nold", "csqtt46", dict(C1, tun_addr="10.66.146.5/24", listen="0.0.0.0:46460", line="2.5"))
    check("an older node (no 2.5 build named) is sent what is stored", (sync("nold").get("csqtt46") or {}).get("tun_addr") == "10.66.146.5/24",
          sync("nold").get("csqtt46"))

    section("[16] the move to .1 lands before the build or line moves")
    json.dump({}, open(os.path.join(state, "turn-holds.json"), "w"))
    n = nodes(); n["nnew"]["csqtt"] = {
        "csqtt50": dict(C1, tun_addr="10.66.150.5/24", listen="0.0.0.0:46500", line="2.5"),
        "csqtt51": dict(C1, tun_addr="10.66.151.1/24", listen="0.0.0.0:46510", line="2.5"),
        "csqtt52": dict(C1, tun_addr="10.66.152.1/24", listen="0.0.0.0:46520")}
    with open(NODES + ".tmp", "w") as f:
        json.dump(n, f)
    os.replace(NODES + ".tmp", NODES)
    row = lambda i, line, ver, tun: {"iface": i, "kind": "csqtt", "fork": "csqtt", "active": "active", "line": line,
                                     "version": ver, "tun_addr": tun, "max_passwords": 500, "params": ""}
    R51 = row("csqtt51", "2.5", "2.5.1-2", "10.66.151.1/24"); R52 = row("csqtt52", "2.1", "2.1.9-4", "10.66.152.1/24")
    r = sync("nnew", [row("csqtt50", "2.5", "2.5.1-2", "10.66.150.5/24"), R51, R52])
    a, b, c = (r.get(i) or {} for i in ("csqtt50", "csqtt51", "csqtt52"))
    check("a 2.5 server still on .5 is sent .1 and no build (it moves on 2.5.1-2 first)",
          a.get("tun_addr") == "10.66.150.1/24" and a.get("line") == "2.5" and "ver" not in a, a)
    check("…its sibling on the same line gets no build either (one binary per line)", "ver" not in b and b.get("line") == "2.5", b)
    check("…a 2.1 server on the node keeps its build", c.get("ver") == "2.1.9-4" and c.get("line") == "2.1", c)
    R50 = row("csqtt50", "2.5", "2.5.1-2", "10.66.150.1/24")
    r = sync("nnew", [R50, R51, R52])
    check("once it reports .1, both are named 2.5.3", (r.get("csqtt50") or {}).get("ver") == "2.5.3"
          and (r.get("csqtt51") or {}).get("ver") == "2.5.3", (r.get("csqtt50"), r.get("csqtt51")))
    put_csqtt("nnew", "csqtt53", dict(C1, tun_addr="10.66.153.5/24", listen="0.0.0.0:46530", line="2.5"))
    r = sync("nnew", [R50, R51, R52, row("csqtt53", "2.1", "2.1.9-4", "10.66.153.5/24")])
    d = r.get("csqtt53") or {}
    check("a switch from 2.1 on .5 waits on 2.1: sent .1 with 2.1's build, no 2.5 build", d.get("line") == "2.1"
          and d.get("tun_addr") == "10.66.153.1/24" and d.get("ver") == "2.1.9-4" and "cur_ver" not in d, d)
    check("…and the other 2.5 servers are not held for it", (r.get("csqtt50") or {}).get("ver") == "2.5.3", r.get("csqtt50"))
    R53 = row("csqtt53", "2.1", "2.1.9-4", "10.66.153.1/24")
    d = sync("nnew", [R50, R51, R52, R53]).get("csqtt53") or {}
    check("…once it reports .1, the switch is asked: line 2.5, 2.5.3", d.get("line") == "2.5" and d.get("ver") == "2.5.3", d)
    put_csqtt("nnew", "csqtt54", dict(C1, tun_addr="10.66.154.5/24", listen="0.0.0.0:46540", line="2.1"))
    put_csqtt("nnew", "csqtt55", dict(C1, tun_addr="10.66.155.1/24", listen="0.0.0.0:46550", line="2.1"))
    R55 = row("csqtt55", "2.5", "2.5.1-2", "10.66.155.1/24")
    r = sync("nnew", [R50, R51, R52, R53, row("csqtt54", "2.5", "2.5.3", "10.66.154.1/24"), R55])
    e = r.get("csqtt54") or {}
    check("a server running 2.5 asked back to 2.1 is sent .1 while it runs 2.5 (F8)", e.get("tun_addr") == "10.66.154.1/24"
          and e.get("line") == "2.1" and e.get("cur_ver") == "2.5.3", e)
    e = sync("nnew", [R50, R51, R52, R53, row("csqtt54", "2.1", "2.1.9-4", "10.66.154.1/24"), R55]).get("csqtt54") or {}
    check("…and its record's .5 once it runs 2.1", e.get("tun_addr") == "10.66.154.5/24", e)
    r = sync("nnew", [row("csqtt50", "2.5", "2.5.1-2", "10.66.150.5/24"), R51, R52, R53, R55])
    check("while a 2.5 server moves, one running 2.5 on its way to 2.1 gets no 2.5 build to swap (no cur_ver)",
          "cur_ver" not in (r.get("csqtt55") or {}) and (r.get("csqtt55") or {}).get("line") == "2.1", r.get("csqtt55"))

    section("[17] the fork MRTT")
    NNEW_LINES[:] = ["2.1", "2.5", "mrtt"]
    sync("nnew")
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt70", "tun_addr": "10.66.170.1/24", "listen": "0.0.0.0:46700", "fork": "mrtt", "max_passwords": 500})
    rec = nodes()["nnew"]["csqtt"].get("csqtt70") or {}
    check("a server created on the fork MRTT records fork mrtt and its line (no Version asked)",
          code == 200 and rec.get("fork") == "mrtt" and rec.get("line") == "mrtt", (code, r, rec))
    d = sync("nnew").get("csqtt70") or {}
    check("…the node is sent fork mrtt, line mrtt and the panel's MRTT version (MRTT_BASE until an Update)",
          d.get("fork") == "mrtt" and d.get("line") == "mrtt" and d.get("ver") == P.MRTT_BASE, d)
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt71", "tun_addr": "10.66.171.1/24", "listen": "0.0.0.0:46710", "line": "mrtt", "max_passwords": 500})
    check("MRTT asked for as a csqtt Version is refused — a fork, not a version",
          code == 400 and "fork, not a version" in json.dumps(r) and "csqtt71" not in (nodes()["nnew"].get("csqtt") or {}), (code, r))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt70", "fork": "csqtt"})
    rec = nodes()["nnew"]["csqtt"].get("csqtt70") or {}
    check("leaving MRTT for amurcanov's csqtt lands on 2.5 (a new csqtt server's line)", code == 200 and rec.get("fork") == "csqtt" and rec.get("line") == "2.5", (code, r, rec))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt70", "fork": "mrtt", "line": "2.5"})
    rec = nodes()["nnew"]["csqtt"].get("csqtt70") or {}
    check("…and back: the fork sets its own line, whatever version the save carries", code == 200 and rec.get("fork") == "mrtt" and rec.get("line") == "mrtt", (code, r, rec))
    sync("nnew", [{"iface": "csqtt70", "kind": "csqtt", "fork": "mrtt", "active": "active", "line": "mrtt", "version": "mrtt-1.9",
                   "tun_addr": "10.66.170.1/24", "listen": "0.0.0.0:46700", "passwords": {}, "devices": {}}])   # the node runs it on MRTT
    req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt70", "params": "--samples 50"})   # csqtt's flags, stored from before
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt70", "fork": "csqtt"})
    rec = nodes()["nnew"]["csqtt"].get("csqtt70") or {}
    check("a fork switch neither refuses nor clears the extra flags: MRTT takes none (the node does not pass them), csqtt's stay "
          "stored and apply again on csqtt (the operator 2026-12-06: «MRTT takes no Extra flags»)",
          code == 200 and rec.get("fork") == "csqtt" and rec.get("line") == "2.5" and rec.get("params") == "--samples 50", (code, r, rec))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt70", "fork": "mrtt"})
    rec = nodes()["nnew"]["csqtt"].get("csqtt70") or {}
    check("…both ways", code == 200 and rec.get("fork") == "mrtt" and rec.get("line") == "mrtt" and rec.get("params") == "--samples 50", (code, r, rec))
    NNEW_LINES[:] = ["2.1", "2.5"]
    sync("nnew")
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt72", "tun_addr": "10.66.172.1/24", "listen": "0.0.0.0:46720", "fork": "mrtt", "max_passwords": 500})
    check("a node that cannot run MRTT refuses it, naming MRTT", code == 400 and r.get("code") == "node_too_old" and "MRTT" in json.dumps(r), (code, r))
    d = req("/api/state")[1].get("data") or {}
    ms = next((x for x in ((d.get("turn_catalog") or {}).get("servers") or []) if x.get("id") == "mrtt"), {})
    check("the Version control offers 2.1 and 2.5; the catalog has MRTT as a csqtt fork of ttrroyy with its line",
          d.get("csqtt_lines") == ["2.1", "2.5"] and ms.get("kind") == "csqtt" and ms.get("line") == "mrtt" and ms.get("label") == "ttrroyy",
          (d.get("csqtt_lines"), {k: ms.get(k) for k in ("kind", "line", "label")}))
    code, r = req("/api/turn/check-updates", {"forks": [{"id": "mrtt", "owner": "ttrroyy/MRTT"}, {"id": "csqtt", "owner": "amurcanov/csqtt"}]})
    lt = ((r.get("data") or {}).get("latest") or {})
    check("Settings' update check names upstream's newest MRTT (item 33), and our build for csqtt — never its upstream tag",
          code == 200 and lt.get("mrtt") == "mrtt-2.3" and lt.get("csqtt") == P1._csqtt_current_version(), (code, lt))
    check("its latest is upstream's newest, chosen by the LINE: an update row mrtt@mrtt, the fork alone, csqtt on MRTT's line; "
          "MRTT on 2.5's line (a switch pending or fallen back) keeps 2.5's build",
          P1._turn_latest_for("mrtt@mrtt") == P1._turn_latest_for("mrtt") == P1._turn_latest_for("csqtt@mrtt") == "mrtt-2.3"
          and P1._turn_latest_for("mrtt@2.5") == P1.CSQTT_LINES["2.5"][0][0],
          [P1._turn_latest_for(f) for f in ("mrtt@mrtt", "mrtt", "csqtt@mrtt", "mrtt@2.5")])
    # mrtt-fork review F7: an unknown line is told so — only a fork's own line is "a fork, not a version"
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt73", "tun_addr": "10.66.173.1/24", "listen": "0.0.0.0:46730", "line": "3.0", "max_passwords": 500})
    check("a line the panel doesn't know is refused as not offered, never called a fork",
          code == 400 and "isn't a version this panel offers" in json.dumps(r) and "fork" not in json.dumps(r), (code, r))
    # mrtt-fork review F6: a found server that runs MRTT's line is never taken over — as amurcanov's csqtt either
    s0 = snap("nnew")
    s0["csqtt_candidates"] = [{"iface": "csqttx", "line": "mrtt", "version": "mrtt-1.9", "config_dir": "/etc/mrtt",
                               "listen": "0.0.0.0:46790", "tun_addr": "10.66.179.1/24", "store_found": True}]
    NNEW_LINES[:] = ["2.1", "2.5", "mrtt"]
    s0["csqtt_lines"] = list(NNEW_LINES)
    assert req("/api/node/sync", {"snapshot": s0}, TOK["nnew"])[0] == 200
    code, r = req("/api/csqtt/adopt", {"node": "nnew", "iface": "csqttx"})
    check("a found MRTT server is not taken over, even with no fork named (never fork csqtt on line mrtt)",
          code == 400 and "can't be taken over" in json.dumps(r) and "csqttx" not in (nodes()["nnew"].get("csqtt") or {}), (code, r))
    NNEW_LINES[:] = ["2.1", "2.5"]
    # mrtt-fork review F2: an MRTT server's hold is its line's (fork:csqtt@mrtt), where every writer and the SPA keep it
    deps = {"node_snaps": {"n": {"csqtt": [{"iface": "m", "fork": "mrtt", "line": "mrtt", "version": "mrtt-0.9"}]}}}
    P.TURN_HOLDS_PATH = os.path.join(TMP, "holds-fork.json")
    P._check_turn_latest(deps)
    check("an MRTT server behind upstream's newest is one update row: fork mrtt, line mrtt",
          [(x.get("fork"), x.get("line"), x.get("latest")) for x in P.turn_updates_view(deps)] == [("mrtt", "mrtt", "mrtt-2.3")], P.turn_updates_view(deps))
    json.dump({"n|" + P._csqtt_hold_svc("mrtt"): {"tag": "mrtt-0.9"}}, open(P.TURN_HOLDS_PATH, "w"))
    check("…held where /api/csqtt/version holds it: no row, so the header badge clears", P.turn_updates_view(deps) == [], P.turn_updates_view(deps))
    # mrtt-fork review F5: a csqtt-kind build vouches whichever csqtt fork the node's report names (a switch pending or fallen back)
    check("a csqtt-kind build vouches under either csqtt fork; an unvetted build under neither; a WDTT fork stays its own",
          P.keyless_share_capable("mrtt", "raw", "2.5.3") and P.keyless_share_capable("csqtt", "raw", P.MRTT_BASE)
          and P.keyless_share_capable("mrtt", "raw", P.MRTT_BASE) and not P.keyless_share_capable("mrtt", "raw", "2.1.9")
          and not P.keyless_share_capable("qwdtt", "wg", "1.2.4-3") and P.keyless_share_capable("amurcanov", "wg", "1.2.4-3"),
          [P.keyless_share_capable(f, "raw", v) for f, v in (("mrtt", "2.5.3"), ("csqtt", P.MRTT_BASE), ("mrtt", "2.1.9"))])

    section("[18] a new server is never 2.1 unless asked")
    rec18 = lambda i: (nodes()["nnew"].get("csqtt") or {}).get(i)
    def mk18(nid, i, n, **kw):
        return req("/api/csqtt/set", dict({"node": nid, "iface": i, "tun_addr": "10.66.%d.1/24" % n, "listen": "0.0.0.0:%d" % (46000 + n),
                                           "max_passwords": 500, "stopped": False}, **kw))
    code, r = mk18("nnew", "csqtt80", 180)
    check("a create that names no line is made on 2.5", code == 200 and (rec18("csqtt80") or {}).get("line") == "2.5", (code, r, rec18("csqtt80")))
    check("…and the next reply asks the node for 2.5 and its build", (sync("nnew").get("csqtt80") or {}).get("line") == "2.5"
          and (sync("nnew").get("csqtt80") or {}).get("ver") == V25, sync("nnew").get("csqtt80"))
    code, r = mk18("nold", "csqtt81", 181)
    check("…on a node that cannot run 2.5 it is refused, and nothing is written (never a 2.1 server instead)",
          code == 400 and r.get("code") == "node_too_old" and "csqtt81" not in (nodes()["nold"].get("csqtt") or {}), (code, r))
    check("…by the build's name, as every screen has it: «csqtt 2.6», update the node first (1.8.13: no Version field says it)",
          "csqtt 2.6" in json.dumps(r) and "update the node first" in json.dumps(r) and "csqtt 2.5" not in json.dumps(r), r)
    code, r = mk18("nnew", "csqtt82", 182, line="2.1")
    check("a create that names 2.1 is 2.1 (no line in the record)", code == 200 and "line" not in (rec18("csqtt82") or {"line": "?"}), (code, r, rec18("csqtt82")))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt82", "title": "t82"})
    check("an edit that names no line keeps the server's (2.1)", code == 200 and "line" not in rec18("csqtt82") and rec18("csqtt82").get("title") == "t82", (code, r, rec18("csqtt82")))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt80", "title": "t80"})
    check("…and keeps a 2.5 server's (2.5)", code == 200 and rec18("csqtt80").get("line") == "2.5", (code, r, rec18("csqtt80")))
    code, r = req("/api/csqtt/set", {"node": "nnew", "iface": "csqtt80", "line": ""})
    check("an edit's \"line\": \"\" still switches it to 2.1", code == 200 and "line" not in rec18("csqtt80"), (code, r, rec18("csqtt80")))
    check("a record with no line still reads as 2.1", P._csqtt_line_of({}) == P._csqtt_line_of({"line": ""}) == "2.1"
          and (sync("nnew").get("csqtt82") or {}).get("line") == "2.1", sync("nnew").get("csqtt82"))
finally:
    proc.terminate()
    try: proc.wait(5)
    except Exception: proc.kill()
    shutil.rmtree(TMP, ignore_errors=True)

if MODE:
    secs = PLANTS[MODE][0] if isinstance(PLANTS[MODE][0], tuple) else (PLANTS[MODE][0],)
    hit = [n for s, n in FAILS if s.startswith(secs)]
    stray = sorted({s.split(" ")[0] for s, n in FAILS if not s.startswith(secs)})
    print("\nperturb %s: %s" % (MODE, ("NOT caught by " + "/".join(secs)) if not hit
          else ("ALSO red outside its section(s): " + ", ".join(stray)) if stray else ("RED on " + "/".join(secs) + " as expected")))
    sys.exit(0 if hit and not stray else 1)
print("\n" + ("ALL PASS" if not FAILS else "%d FAIL: %s" % (len(FAILS), FAILS)))
sys.exit(1 if FAILS else 0)
