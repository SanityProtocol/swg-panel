#!/usr/bin/env python3
"""Self-test — a csqtt link's three values (streams, connections at once, binding to a device): the device's own, else its person's
groups', else the server's (card csqtt-group-controls; docs/STATE.md `csqtt_bind`, local).

A REAL panel process, the node played by POSTing snapshots; swg-noded, swg-sub and a second panel loaded in-process.

  [1] rule      every mix of device x group x second group: the device's own first, of several groups the strictest; the same answer
                from the panel, the user's page (one text) and the browser (js/csqtt-owner.js groupCaps, which also names the group)
  [2] reply     what a server is told of each link; its word on binding only to a node that hands it on (csqtt_owner 2), and only
                where a device or a group has one; gone with the group, with the membership, with the value
  [3] desired   desired.json carries a true or a false, never another type, and nothing when nothing was sent
  [4] doors     each of the three is checked at a group's and a device's door, null clears one, other saves keep them all
  [5] unbind    «every device»: each binding the server reports now, none it reports later; none there: refused
  [6] carried   a group taken to another panel, a store taken over (a key's own, else its group's), a server the panel lost
  [7] page      the apps a page offers follow the link's own word, only where build and node keep one
  [8] outside   the control API's `csqtt` of a group, in and out

Run: python3 tests/csqtt_group_caps_selftest.py   (0 = pass)
     --perturb <name>  plants one regression and expects RED on its section (PLANTS)
"""
import importlib.machinery, importlib.util, itertools, json, os, shutil, sqlite3, subprocess, sys, tempfile, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FILES = {"panel": "swg-panel-server", "noded": "swg-noded", "sub": "swg-sub", "js": "js/csqtt-owner.js"}
PLANTS = {   # name: (section that must go red, file, anchor, replacement)
    "lowest": ("[1]", "panel", "else min(v, to[k])", "else max(v, to[k])"),
    "bindwins": ("[1]", "panel", '("on" if "on" in (v, to[k]) else "off") if k == "csqtt_bind"', 'v if k == "csqtt_bind"'),
    "ownfirst": ("[1]", "panel", "**csqtt_caps_of(p)}", "}"),
    "onetext": ("[1]", "sub", "else min(v, to[k])", "else max(v, to[k])"),
    "jslowest": ("[1]", "js", "v < w.v)", "v > w.v)"),
    "jsbind": ("[1]", "js", 'v === "on" && w.v === "off"', "false"),
    "jsname": ("[1]", "js", "(a.id < b.id ? -1", "(a.id > b.id ? -1"),
    "groups": ("[2]", "panel", "        caps = csqtt_caps(p, gcaps) if owner else {}", "        caps = csqtt_caps(p, {}) if owner else {}"),
    "oldnode": ("[2]", "panel", "    return type(v) is int and v >= 2\n", "    return bool(v)\n"),
    "always": ("[2]", "panel", '                if own_bind and caps.get("csqtt_bind"):\n                    rec["bind_devices"] = caps["csqtt_bind"] == "on"', '                if own_bind:\n                    rec["bind_devices"] = caps.get("csqtt_bind") == "on"'),
    "types": ("[3]", "noded", 'if type(e.get("bind_devices")) is bool:    #', 'if e.get("bind_devices") is not None:    #'),
    "handed": ("[3]", "noded", '                rec["bind_devices"] = e["bind_devices"]', "                pass"),
    "groupkeep": ("[4]", "panel", '    for k in ("limits", "volume", "ext", *CSQTT_OWN_KEYS):', '    for k in ("limits", "volume", "ext"):'),
    "peerkeep": ("[4]", "panel", '              "csqtt_bind", "routes", ', '              "routes", '),
    "word": ("[4]", "panel", '        if body["csqtt_bind"] not in (None, "", "on", "off"):', "        if False:"),
    "range": ("[4]", "panel", "            out[k], ok = _csqtt_count(body[k], lo)\n", "            out[k], ok = body[k], True\n"),
    "create": ("[4]", "panel", '"overrides": body.get("overrides") or {}, **own}', '"overrides": body.get("overrides") or {}}'),
    "all": ("[5]", "panel", "set()).update(there if every else {what})", "set()).update({what})"),
    "none": ("[5]", "panel", "    if not there if every else what not in there:", "    if not every and what not in there:"),
    "sent": ("[6]", "panel", "            groups[gid].update(csqtt_caps_of(g))  ", "            pass  "),
    "carry": ("[6]", "panel", "                                    **csqtt_caps_of(g)})", "                                    })"),
    "storegroup": ("[6]", "noded", "COALESCE(p.bind_devices, g.bind_devices)", "p.bind_devices"),
    "imported": ("[6]", "panel", '                        _f["csqtt_bind"] = "on" if _meta["bind"] else "off"', "                        pass"),
    "lost": ("[6]", "panel", '        f["csqtt_bind"] = "on" if own["bind"] else "off"', "        pass"),
    "report": ("[6]", "noded", '                    _own2["bind"] = e["bind_devices"]', "                    pass"),
    "pagebuild": ("[7]", "sub", "in m.groups()) > (2, 6, 1)", "in m.groups()) >= (2, 6, 1)"),
    "pagenode": ("[7]", "sub", 'snap["csqtt_owner"] >= 2:', 'snap["csqtt_owner"] >= 1:'),
    "pageown": ("[7]", "sub", '    own = (store.get("own") or {}).get(bind)\n', "    own = None\n"),
    "outfalse": ("[8]", "panel", 'return {k: {"on": True, "off": False}[own[f]] if', 'return {k: {"on": True, "off": None}[own[f]] if'),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
FAILS, SECTION = [], [""]


def section(s):
    SECTION[0] = s; print(s, flush=True)


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))


TMP = tempfile.mkdtemp(prefix="csqttcaps-")
os.makedirs(os.path.join(TMP, "bin"))   # no GitHub: every curl fails as an unreachable host would
open(os.path.join(TMP, "bin", "curl"), "w").write("#!/bin/sh\nexit 6\n")
os.chmod(os.path.join(TMP, "bin", "curl"), 0o755)
os.environ["PATH"] = os.path.join(TMP, "bin") + os.pathsep + os.environ.get("PATH", "")
os.environ.update(SWG_NO_REEXEC="1", SWG_NODED_STATE=os.path.join(TMP, "noded"))
os.makedirs(os.environ["SWG_NODED_STATE"])
SRC = {}
for _k, _f in FILES.items():
    SRC[_k] = open(os.path.join(ROOT, _f), encoding="utf-8").read()
    if MODE and PLANTS[MODE][1] == _k:
        _n = SRC[_k].count(PLANTS[MODE][2])
        if _n != 1:
            print("PERTURB FAILED — anchor for %s matched %d times" % (MODE, _n)); sys.exit(1)
        SRC[_k] = SRC[_k].replace(PLANTS[MODE][2], PLANTS[MODE][3])


def load(kind):
    path = os.path.join(TMP, FILES[kind]); open(path, "w", encoding="utf-8").write(SRC[kind])
    ld = importlib.machinery.SourceFileLoader("caps_" + kind, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
    try:
        ld.exec_module(m)
    except SystemExit:
        pass
    return m


P, N, U = load("panel"), load("noded"), load("sub")
state = os.path.join(TMP, "state"); os.makedirs(state); os.makedirs(os.path.join(TMP, "stats"))
NODES, USERS = os.path.join(state, "nodes.json"), os.path.join(state, "users.json")
json.dump({"n": {"id": "n", "name": "n", "endpoint_host": "203.0.113.9", "links": {}, "ifaces": {}}}, open(NODES, "w"))
open(USERS, "w").write("{}\n")
json.dump({"nodes_path": NODES, "roster_path": USERS, "stats_dir": os.path.join(TMP, "stats")}, open(os.path.join(TMP, "fleet.json"), "w"))
sys.path.insert(0, HERE)
from _panel_up import start_panel  # noqa: E402
try:
    proc, PORT = start_panel(os.path.join(TMP, FILES["panel"]), {**os.environ, "SWG_PANEL_FLEET": os.path.join(TMP, "fleet.json"), "SWG_PANEL_WEB": ROOT,
                             "SWG_PANEL_HOST": "127.0.0.1", "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0"},
                             os.path.join(TMP, "panel.log"))
except RuntimeError:
    shutil.rmtree(TMP, ignore_errors=True)
    raise


def req(path, data=None, token=None):
    r = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, path), data=json.dumps(data).encode() if data is not None else None,
                               headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def ok(path, data):
    code, r = req(path, data)
    assert code == 200, (path, data, code, r)
    return r.get("data") or {}


roster = lambda: json.load(open(USERS))
OWN = ("csqtt_streams", "csqtt_devices", "csqtt_bind")
own = lambda rec: {k: rec[k] for k in OWN if k in rec}
NOW = int(time.time())
D1, D2, D3 = "3491150b" + "0" * 24, "a07f22c1" + "1" * 24, "bb07f22c" + "2" * 24
try:
    section("[1] rule")
    cut = lambda s: s[s.index("# ── a csqtt device's three values"):s.index("# ── MRTT calls from the server: who has them")]
    check("the panel and the user's page work it out by one text", cut(SRC["panel"]) == cut(SRC["sub"]))
    num, word = (None, 2, 7), (None, "on", "off")
    rows, want = [], []
    for d, a, b in [*((("csqtt_devices", x), ("csqtt_devices", y), ("csqtt_devices", z)) for x, y, z in itertools.product(num, repeat=3)),
                    *((("csqtt_bind", x), ("csqtt_bind", y), ("csqtt_bind", z)) for x, y, z in itertools.product(word, repeat=3))]:
        k, gs = d[0], [v for _k, v in (a, b) if v is not None]
        strict = ("on" if "on" in gs else "off") if k == "csqtt_bind" and gs else min(gs) if gs else None
        rows.append({"k": k, "dev": d[1], "a": a[1], "b": b[1]})
        want.append({"val": d[1] if d[1] is not None else strict, "group": strict, "by": None if strict is None else "A" if a[1] == strict else "B"})
    rec = lambda k, v, **x: {**x, **({k: v} if v is not None else {})}
    def py(M, r):
        ro = {"users": {"u": {}}, "peers": {}, "groups": {"a": rec(r["k"], r["a"], name="A", users=["u"]), "b": rec(r["k"], r["b"], name="B", users=["u", "w"])}}
        return M.csqtt_caps(rec(r["k"], r["dev"], user_id="u"), M.csqtt_group_caps(ro)).get(r["k"])
    for name, M in (("the panel", P), ("the page", U)):
        bad = [(r, py(M, r), w["val"]) for r, w in zip(rows, want) if py(M, r) != w["val"]]
        check("%s: the device's own, else the strictest of its person's groups, in all %d mixes" % (name, len(rows)), not bad, bad[:3])
    js = SRC["js"]; js = js[js.index('const OWN = ["csqtt_streams"'):js.index("const capsOf = ")].replace("export function", "function")
    arg = [[dict(rec(r["k"], r["b"]), id="b", name="B"), dict(rec(r["k"], r["a"]), id="a", name="A")] for r in rows]   # given in the other order
    got = json.loads(subprocess.run(["node", "-e", js + "\nconsole.log(JSON.stringify(%s.map(groupCaps)))" % json.dumps(arg)], capture_output=True, text=True, timeout=60).stdout or "[]")
    bad = [(r, g, w) for r, g, w in zip(rows, got, want) if ((g.get(r["k"]) or {}).get("v"), (g.get(r["k"]) or {}).get("name")) != (w["group"], w["by"])]
    check("the browser: the same of the groups, and which of them decides (equal: the first by id)", len(got) == len(rows) and not bad, bad[:3] or len(got))
    junk = {"groups": {"a": {"users": ["u"], "csqtt_devices": True, "csqtt_streams": 2, "csqtt_bind": "yes"}, "b": {"users": [{}, None, "u"], "csqtt_streams": 9}, "c": None, "d": {"csqtt_streams": 4}}}
    check("a value no door takes is none; a malformed group costs nothing else", P.csqtt_group_caps(junk) == {"u": {"csqtt_streams": 9}} and P.csqtt_group_caps({}) == {}
          and P.csqtt_group_caps({"groups": []}) == {} and P.csqtt_caps({"user_id": None}, {"u": {"csqtt_streams": 9}}) == {}, P.csqtt_group_caps(junk))

    section("[2] reply")
    TOK = req("/api/nodes/rotate", {"id": "n"})[1]["data"]["token"]
    EXTRA = {}
    def sync(owner=2):
        s = {"hostname": "n", "generated_at": int(time.time()), "noded_version": "t", "interfaces": {}, "csqtt_lines": ["2.1", "2.5", "mrtt"], "csqtt_switches": 1, "csqtt_owner": owner,
             "csqtt": [{"iface": i, "kind": "csqtt", "fork": "csqtt", "active": "active", "max_passwords": 500, "params": "", "line": "2.5", "version": "2.6.2",
                        "passwords": EXTRA} for i in (json.load(open(NODES))["n"].get("csqtt") or {})]}
        code, r = req("/api/node/sync", {"snapshot": s}, TOK)
        assert code == 200, (code, r)
        return ((r.get("csqtt") or {}).get("csqtt1") or {}).get("passwords") or {}
    sync()
    ok("/api/csqtt/set", {"node": "n", "iface": "csqtt1", "tun_addr": "10.66.71.1/24", "listen": "0.0.0.0:46101", "max_passwords": 500, "stopped": False, "fork": "csqtt", "csqtt_devices": 5})
    uid = ok("/api/users/create", {"name": "Anna"})["id"]
    made = ok("/api/csqtt-peer/create", {"targets": [{"node": "n", "iface": "csqtt1"}], "title": "phone", "user_id": uid})
    PID = next(iter(roster()["peers"])); peer = lambda: roster()["peers"][PID]; PW = peer()["csqtt_password"]
    told = lambda **k: {x: y for x, y in sync(**k)[PW].items() if x in ("device_limit", "workers", "bind_devices")}
    check("nothing set: the server's number, no word on binding", told() == {"device_limit": 5}, told())
    g1 = ok("/api/groups/create", {"name": "G1", "users": [uid], "csqtt_streams": 20, "csqtt_devices": 4, "csqtt_bind": "off"})["id"]
    check("its group's three", told() == {"device_limit": 4, "workers": 20, "bind_devices": False}, told())
    check("a node that does not hand a link's own word on gets the numbers alone", told(owner=1) == {"device_limit": 4, "workers": 20} == told(owner=True), told(owner=1))
    g2 = ok("/api/groups/create", {"name": "G2", "users": [uid], "csqtt_streams": 50, "csqtt_devices": 2, "csqtt_bind": "on"})["id"]
    check("of two groups the strictest, each value for itself", told() == {"device_limit": 2, "workers": 20, "bind_devices": True}, told())
    ok("/api/peers/update", {"peer_id": PID, "csqtt_devices": 9, "csqtt_bind": "off"})
    check("the device's own before them", told() == {"device_limit": 9, "workers": 20, "bind_devices": False}, told())
    ok("/api/peers/update", {"peer_id": PID, "csqtt_devices": None, "csqtt_bind": None}); ok("/api/groups/update", {"id": g2, "remove": [uid]})
    a = told(); ok("/api/groups/update", {"id": g1, "csqtt_bind": None, "csqtt_streams": None}); b = told(); ok("/api/groups/delete", {"id": g1}); c = told()
    check("gone with the membership, with the value, with the group", (a, b, c) == ({"device_limit": 4, "workers": 20, "bind_devices": False}, {"device_limit": 4}, {"device_limit": 5}), (a, b, c))

    section("[3] desired")
    body = lambda line, **e: json.loads(N._csqtt_desired_body({"iface": "x", "line": line, "passwords": {"pwA": dict({"expires_at": 0, "vk_hash": "", "name": "A", "is_deactivated": False}, **e)}}))["passwords"][0]
    check("true and false go as they came", [body("2.5", bind_devices=v).get("bind_devices") for v in (True, False)] == [True, False])
    check("nothing sent: not there; another type: dropped; another line: not there", not any("bind_devices" in x for x in (body("2.5"), body("2.5", bind_devices="on"), body("2.5", bind_devices=1), body("2.1", bind_devices=True), body("mrtt", bind_devices=True))))
    check("the node says it can", N.build_snapshot.__code__ is not None and 'snap["csqtt_owner"] = 2 ' in SRC["noded"])

    section("[4] doors")
    full = {"csqtt_streams": 20, "csqtt_devices": 3, "csqtt_bind": "on"}
    gid = ok("/api/groups/create", {"name": "Kept", "users": [uid], **full})["id"]; grp = lambda: roster()["groups"][gid]
    ok("/api/peers/update", {"peer_id": PID, **full})
    bad = [("csqtt_streams", 2), ("csqtt_streams", 101), ("csqtt_streams", "x"), ("csqtt_devices", True), ("csqtt_devices", 101), ("csqtt_bind", True), ("csqtt_bind", "ON"), ("csqtt_bind", ["on"])]
    TGT = {"targets": [{"node": "n", "iface": "csqtt1", "type": "csqtt"}], "title": "second", "user_id": uid}
    n0 = len(roster()["peers"]), len(roster()["groups"])
    got = [(req(p, {**b, k: v})[0], req(p, {**b, k: v})[1].get("field")) for k, v in bad for p, b in (("/api/groups/update", {"id": gid}), ("/api/groups/create", {"name": "Bad"}),
           ("/api/peers/update", {"peer_id": PID}), ("/api/peers/create", TGT))]
    check("a wrong number or word is refused by its name at all four doors, nothing is written", got == [(400, k) for k, _v in bad for _ in range(4)] and own(grp()) == full == own(peer())
          and n0 == (len(roster()["peers"]), len(roster()["groups"])), got[:6])
    ok("/api/groups/update", {"id": gid, "name": "Renamed"}); ok("/api/groups/update", {"id": gid, "limits": {"d": 10, "u": 10}}); ok("/api/groups/update", {"id": gid, "remove": [uid]}); ok("/api/groups/update", {"id": gid, "add": [uid]})
    ok("/api/peers/update", {"peer_id": PID, "title": "phone 2"}); ok("/api/peers/update", {"peer_id": PID, "expiry": NOW + 9 * 86400}); ok("/api/peers/update", {"peer_id": PID, "private": True})
    check("other saves keep all three, of the group and of the device", own(grp()) == full == own(peer()), (grp(), peer()))
    ok("/api/groups/update", {"id": gid, "csqtt_bind": None}); ok("/api/peers/update", {"peer_id": PID, "csqtt_bind": ""})
    two = {k: full[k] for k in OWN[:2]}; a = own(grp()), own(peer())
    ok("/api/groups/update", {"id": gid, **dict.fromkeys(OWN)}); ok("/api/peers/update", {"peer_id": PID, **dict.fromkeys(OWN)})
    check("null clears one and leaves the others; all three: nothing left in the record", a == (two, two) and own(grp()) == {} == own(peer()), (a, grp(), peer()))
    code, r = req("/api/peers/create", {**TGT, **full}); new = [p for p in roster()["peers"].values() if p.get("title") == "second"]
    check("a new device comes with its own", code == 200 and len(new) == 1 and own(new[0]) == full and sync()[new[0]["csqtt_password"]].get("bind_devices") is True, (code, r, new))

    section("[5] unbind")
    EXTRA[PW] = {"ip": "10.66.71.2", "bound": [[D1, 100, 400], [D2, 200, 300]]}; sync()
    ask = lambda **k: req("/api/csqtt-peer/unbind", dict({"peer_id": PID, "node": "n", "iface": "csqtt1"}, **k))
    code, r = ask(all=True); e = sync()[PW].get("unbind")
    check("every binding the server reports now", code == 200 and r["data"].get("unbound") == 2 and sorted(e or []) == sorted([D1 + "@100", D2 + "@200"]), (code, r, e))
    EXTRA[PW]["bound"] = [[D1, 900, 900], [D3, 901, 901]]
    check("…and none that came after", "unbind" not in sync()[PW], sync()[PW])
    EXTRA[PW]["bound"] = []; sync(); got = [ask(all=True), ask(all="yes"), ask(all=1, device=D1, bound_at=900)]
    check("none there, or «all» that is not true: refused, nothing asked", [c for c, _ in got] == [409] * 3 and "unbind" not in sync()[PW], got)

    section("[6] carried")
    ro = {"users": {"u1": {"name": "x"}}, "peers": {}, "groups": {"held": {"name": "H", "users": [], "csqtt_devices": 8}}}
    P.transfer_merge_groups(ro, {"g9": {"name": "T", "users": ["u1"], **full}, "g8": {"name": "J", "users": ["u1"], "csqtt_bind": "maybe", "csqtt_devices": 900}, "held": {"name": "H", "users": ["u1"], **full}})
    check("a group taken to another panel: a new one with its values, one already there keeps its own", own(ro["groups"]["g9"]) == full and own(ro["groups"]["g8"]) == {}
          and own(ro["groups"]["held"]) == {"csqtt_devices": 8}, ro["groups"])
    was = {k: getattr(P, k) for k in ("load_sub_escrow", "load_sub_users", "load_sub_blobs", "_panel_public_url")}
    P.load_sub_escrow = P.load_sub_users = lambda deps: {}; P.load_sub_blobs = lambda deps, uid: {}; P._panel_public_url = lambda deps: "https://a.example"
    src = {"users": {"u1": {"name": "x"}}, "groups": {"g9": {"name": "T", "users": ["u1"], **full}, "g8": {"name": "J", "users": ["u1"]}},
           "peers": {"p1": {"user_id": "u1", "csqtt_password": "pw", "csqtt_bind": "off", "targets": [{"node": "n1", "iface": "c", "type": "csqtt"}]}}}
    ns = {"n1": {"id": "n1", "name": "n1", "csqtt": {"c": {"line": "2.5"}}}}; plan = P.transfer_plan({"now": lambda: 0}, ns, "n1", {}, {}, src); b = P.transfer_bundle({}, ns, "n1", plan)
    for k, v in was.items():
        setattr(P, k, v)
    ro = {"users": {"u1": {"name": "x"}}, "peers": {}, "groups": {}}; P.transfer_merge_groups(ro, b.get("groups"))
    check("…and the panel that sends it puts them in: the real plan, bundle and merge", own(ro["groups"].get("g9", {})) == full and own(ro["groups"].get("g8", {"csqtt_bind": "?"})) == {}
          and own((plan["peers"].get("p1") or {})) == {"csqtt_bind": "off"}, (plan.get("groups"), ro["groups"], plan.get("peers")))
    d = os.path.join(TMP, "store"); os.makedirs(d); c = sqlite3.connect(d + "/csqtt.db")
    c.execute("CREATE TABLE passwords (password TEXT PRIMARY KEY, ip TEXT, expires_at INT, up_bytes INT, down_bytes INT, is_deactivated INT, name TEXT, vk_hash TEXT, old_app_at INT, clock_off_at INT, wrap_at INT,"
              " extra_ips TEXT NOT NULL DEFAULT '', no_word_at INT, no_id_at INT, workers INT, device_limit INT, group_id TEXT NOT NULL DEFAULT '', bind_devices INT)")
    c.execute("CREATE TABLE client_groups (id TEXT PRIMARY KEY, name TEXT, workers INT, device_limit INT, bind_devices INT)"); c.execute("INSERT INTO client_groups VALUES ('g','G',NULL,NULL,1)")
    c.execute("CREATE TABLE bound_devices (password TEXT, device TEXT, bound_at INT, last_at INT)"); c.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    for pw, g, b in (("pwOwnOff0000001", "g", 0), ("pwGroup00000002", "g", None), ("pwNone000000003", "", None), ("pwOwnOn00000004", "", 1)):
        c.execute("INSERT INTO passwords (password, ip, expires_at, up_bytes, down_bytes, is_deactivated, name, vk_hash, group_id, bind_devices) VALUES (?,?,0,0,0,0,?,'',?,?)", (pw, "10.0.0." + pw[-1], pw, g, b))
    c.commit(); c.close()
    users, whole, _meta = N._csqtt_db_users(d)
    check("a store: each key's own word, else its group's, else none", whole and [users[k].get("bind") for k in ("pwOwnOff0000001", "pwGroup00000002", "pwNone000000003", "pwOwnOn00000004")] == [False, True, None, True], users)
    inst = {"passwords": {}, "adopt_users": users}; N._csqtt_serve_adopted(inst)
    check("…served with it until the panel knows them", [inst["passwords"][k].get("bind_devices") for k in ("pwOwnOff0000001", "pwGroup00000002", "pwNone000000003")] == [False, True, None], inst["passwords"])
    s = {"hostname": "n", "generated_at": int(time.time()), "noded_version": "t", "interfaces": {}, "csqtt_lines": ["2.1", "2.5"], "csqtt_switches": 1, "csqtt_owner": 2,
         "csqtt": [{"iface": "csqtt1", "kind": "csqtt", "fork": "csqtt", "active": "active", "line": "2.5", "version": "2.6.2", "max_passwords": 500, "params": "", "passwords": {}, "adopt_users": users}]}
    code, r = req("/api/node/sync", {"snapshot": s}, TOK); by = {p.get("csqtt_password"): p.get("csqtt_bind") for p in roster()["peers"].values()}
    check("…and kept by the devices it becomes", code == 200 and [by.get(k, "no device") for k in ("pwOwnOff0000001", "pwGroup00000002", "pwNone000000003")] == ["off", "on", None], by)
    N._csqtt_load = lambda: {"cq": {"iface": "cq", "line": "2.5", "passwords": {"pwOwnOff0000001": {"device_limit": 3, "bind_devices": False}, "pwNone000000003": {"device_limit": 3}}}}
    N._csqtt_store_dir = lambda base, line: d
    N._csqtt_running_line = lambda i: "2.5"
    N._unit_active = lambda x: "active"
    row = next(iter(N.csqtt_snapshot()), {}); pws = row.get("passwords") or {}
    check("the node tells it back for a panel that lost the server", pws["pwOwnOff0000001"].get("own") == {"bind": False} and "own" not in pws["pwNone000000003"], pws)
    got = [P.turn_user_fields("csqtt", "n", "cq", "pw", {"own": {"bind": v}}).get("csqtt_bind") for v in (True, False, "on", None)]
    check("…which takes a true or a false, nothing else", got == ["on", "off", None, None], got)

    section("[7] page")
    st = lambda ver, owner, **x: (U._running_store({"csqtt_owner": owner, "csqtt": [{"iface": "c", "version": ver, "store": x}]}).get("c") or {})
    off, on, lock = st("2.6.2", 2), st("2.6.2", 2, bind_devices=True), st("2.6.2", 2, ice_lock=True, dtls_only=True)
    g = lambda s, w: U._store_for(s, w).get("guard")
    check("the server binds nobody: a link with its own «on» needs an app that can be bound", (g(off, None), g(off, "on"), g(off, "off")) == (None, "word", None), off)
    check("the server binds everybody: a link with its own «off» takes the other apps again", (g(on, None), g(on, "on"), g(on, "off")) == ("word", "word", None), on)
    check("…but what the protections ask for stays", (g(lock, None), g(lock, "off"), g(st("2.6.2", 2, strict_apps=True), "off")) == (True, True, "word"), lock)
    check("2.6.1, or a node that does not hand it on: the server's switch alone", [g(st(v, o, bind_devices=True), "off") for v, o in (("2.6.1", 2), ("2.6.2", 1), ("2.6.2", True))] == ["word"] * 3
          and [g(st(v, o), "on") for v, o in (("2.6.1", 2), ("2.6.2", 1))] == [None] * 2)
    check("nothing of this is left in what the page is given", "own" not in U._store_for(on, "off") and "own" not in U._store_for(on, None))

    section("[8] outside")
    check("in: each key for itself, null clears, false is «off»", P._v2_csqtt_in({"bind_phones": False, "streams": None}) == {"csqtt_bind": "off", "csqtt_streams": None}
          and P._v2_csqtt_in({"bind_phones": True, "connections": 2}) == {"csqtt_bind": "on", "csqtt_devices": 2})
    def refused(v):
        try:
            P._v2_csqtt_in(v)
        except ValueError:
            return True
        return False
    check("…another key, type or range is refused", all(refused(v) for v in ({}, [], {"bind": True}, {"streams": 2}, {"streams": True}, {"connections": 101}, {"bind_phones": "on"}, {"bind_phones": 1})))
    got = [P._v2_csqtt_out(x) for x in (full, {"csqtt_bind": "off"}, {})]
    check("out: always the three, false told from none", got == [{"streams": 20, "connections": 3, "bind_phones": True}, {"streams": None, "connections": None, "bind_phones": False}, {"streams": None, "connections": None, "bind_phones": None}], got)
finally:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except Exception:
        proc.kill()
    shutil.rmtree(TMP, ignore_errors=True)

if MODE:
    red = {s.split(" ")[0] for s, _ in FAILS}
    good = PLANTS[MODE][0] in red
    print("\nPERTURB %s (%s) — red: %s" % ("OK" if good else "FAILED", MODE, sorted(red)))
    sys.exit(0 if good else 1)
print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d — %s" % (len(FAILS), FAILS)))
sys.exit(1 if FAILS else 0)
