"""Self-test — what the owner of a csqtt server decides for its devices, from csqtt 2.6.1 (card csqtt-limits; docs/OWNER-CONTROLS-PLAN.md
§2, §5, §6, §7, local).

A REAL panel process, the node played by POSTing snapshots; swg-noded loaded in-process in a sandbox, its nft calls recorded.

  [1] store      the node's read of a 2.6.1 store: a key's further addresses, when it last came with an app that says neither
                 word (7 days), its bindings, the two switches and the server's own number; a 2.6.0 store adds nothing; a
                 further address another key now holds is dropped from the stale one; who holds what only from a WHOLE read
  [2] desired    desired.json gets workers / device_limit / unbind and the two switches only on line 2.5 and only as the panel
                 sent them — a wrong type or range is dropped, never written; without them the file keeps its bytes; the
                 record on disk never keeps an unbind
  [3] rules-at   when this node read a server's store for the rules now in force, for the server's word on a freed address: at most
                 once a minute, only after a pass that wrote every rule naming an address (device access, guarded networks,
                 routing, Kernel SNI, limits) and with nothing older standing
  [4] reply      each password's number: its own, else its server's, else 3; its streams cap; only to a node that says
                 `csqtt_owner`, only on line 2.5, the server's record keys never shipped raw
  [5] doors      the numbers are checked and null clears them; the device keeps them across other saves; a switch goes ON only
                 where node and build can hold it (a pair: both), OFF always; /api/state carries them; the failover copy follows
  [6] unbind     one exact binding, named until the node no longer reports it; a report without the server's row changes
                 nothing; an unknown one is refused; a deleted server forgets it; a failover copy's own bindings by its node
  [7] sources    every address of a key counts as its device's: one limit over both, both let into a guarded network; an
                 address the panel was not told of is nobody's
  [8] take-over  a 2.6.1 server's switches, its client settings, its number and each key's own limits come across
  Card csqtt-client-settings: «Required rule» (`forced` in an App routing rule) and «Client settings» (`client_set`) — written
  only on line 2.5 [2], set only where they can hold and taken back anywhere [5], and rules-at stands still only for a limit that
  failed on a csqtt server's interface [3].

Run: python3 tests/csqtt_owner_selftest.py   (0 = pass)
     --perturb <name>  plants one regression and expects RED on its section (names in PLANTS below)
"""
import contextlib, importlib.machinery, importlib.util, json, os, shutil, sqlite3, subprocess, sys, tempfile, time, types
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER, NODED = os.path.join(ROOT, "swg-panel-server"), os.path.join(ROOT, "swg-noded")

# name: (section that must go red, "panel" | "noded", anchor, replacement)
PLANTS = {
    "extra": ("[1]", "noded", '**{k: e[k] for k in ("extra_ips", "old", "bound") if e.get(k)},', '**{k: e[k] for k in ("old", "bound") if e.get(k)},'),
    "stale": ("[1]", "noded", "[a for a in e[\"extra_ips\"] if owners.setdefault(a, pw) == pw and a != e.get(\"ip\")]", "[a for a in e[\"extra_ips\"]]"),
    "oldweek": ("[1]", "noded", "x > now - _CSQTT_ICE_WEEK else None for x in (no_word, no_id)", "True else None for x in (no_word, no_id)"),
    "partial": ("[1]", "noded", "    pwds, devs, out_store, owners = {}, {}, None, None", "    pwds, devs, out_store, owners = {}, {}, None, {}"),
    "types": ("[2]", "noded", "if type(e.get(k)) is int and lo <= e[k] <= 100:", "if e.get(k) is not None:"),
    "line": ("[2]", "noded", "    guard = _csqtt_line_of(inst) == CSQTT_GUARD_LINE\n", "    guard = True\n"),
    "record": ("[2]", "noded", 'if any(isinstance(e, dict) and "unbind" in e for e in', "if False and any(e for e in"),
    "minute": ("[3]", "noded", "        if 0 <= at - _RULES_AT.get(iface, 0) < RULES_AT_EVERY_S:", "        if False:"),
    "clock": ("[3]", "noded", "        if 0 <= at - _RULES_AT.get(iface, 0) < RULES_AT_EVERY_S:", "        if at - _RULES_AT.get(iface, 0) < RULES_AT_EVERY_S:"),
    "refused": ("[3]", "noded", "or lim.get(\"raised\") or _RULES_LATE", "or _RULES_LATE"),
    "stands": ("[3]", "noded", " or _RULES_LATE or _REACH[\"stale\"]", " or _RULES_LATE"),
    "limfail": ("[3]", "noded", "any(dev in _CSQTT_READ_AT for dev in _LIMITS[\"fail\"])", "False"),
    "otherif": ("[3]", "noded", "any(dev in _CSQTT_READ_AT for dev in _LIMITS[\"fail\"])", "_LIMITS[\"fail\"]"),
    "leftover": ("[3]", "noded", "        del st[\"fail\"][dev]  ", "        pass  "),
    "setread": ("[1]", "noded", "            out[\"client_set\"] = cs\n", "            pass\n"),
    "forcedline": ("[2]", "noded", "\"forced\": True} if forced and r.get", "\"forced\": True} if r.get"),
    "forcedown": ("[2]", "noded", "own_by = [fit(_csqtt_app_routing(b, tpl, guard))", "own_by = [fit(_csqtt_app_routing(b, tpl))"),
    "settypes": ("[2]", "noded", "        cs = _csqtt_client_set(inst.get(\"client_set\"))\n        if cs: ", "        cs = inst.get(\"client_set\")\n        if cs: "),
    "setgate": ("[5]", "panel", "            if any(_was.get(_k) != _v for _k, _v in _now.items()):", "            if False:"),
    "setmerge": ("[5]", "panel", "            _now = {**_was, **_cs}\n", "            _now = dict(_cs)\n"),
    "setcheck": ("[5]", "panel", "any(_v is not None and _k not in _csqtt_client_set({_k: _v}) for _k, _v in _cs.items())", "False"),
    "forcedgate": ("[5]", "panel", "            if _csqtt_forced(inst) > _csqtt_forced(", "            if False and _csqtt_forced("),
    "forcedkeep": ("[5]", "panel", "        out[\"forced\"] = True\n", "        pass\n"),
    "keepset": ("[8]", "panel", "        inst[\"client_set\"] = _cs\n    _n, _ok", "        pass\n    _n, _ok"),
    "adoptset": ("[8]", "noded", "\"bind_devices\", \"client_set\", \"net_dns\", \"devices\") if k in meta}", "\"bind_devices\", \"net_dns\", \"devices\") if k in meta}"),
    "ksni": ("[3]", "noded", "            _RULES_LATE.add(\"ksni\")\n", ""),
    "smart": ("[3]", "noded", "        _RULES_LATE.add(\"smart\") ", "        pass "),
    "settled": ("[3]", "noded", "    _RULES_LATE.discard(\"smart\")\n", ""),
    "early": ("[3]", "noded", "            if _rules_res and _rules_current(*_rules_res, _lres):", "            if True:"),
    "wholeread": ("[1]", "noded", "        if pj.get(\"owners\") is not None:\n", "        if True:\n"),
    "anyline": ("[4]", "panel", "            if owner:                      # whatever", "            if owner and str(insts[t[\"iface\"]].get(\"line\") or \"\") == \"2.5\":  # whatever"),
    "oldnode": ("[5]", "panel", "            for _k in (*CSQTT_OWNER_SWITCHES, \"csqtt_devices\", \"client_set\"):", "            for _k in (\"csqtt_devices\",):"),
    "sharenet": ("[7]", "panel", "                    src.update(keyless_sources(q, t, kidx)[0])\n                continue", "                    src.update(keyless_sources(q, t, kidx)[0][:1])\n                continue"),
    "freeaddr": ("[7]", "panel", "        zones.setdefault(frozenset(), set()).update(free)", "        pass"),
    "groups": ("[8]", "noded", "COALESCE(p.device_limit, g.device_limit)", "p.device_limit"),
    "adoptnum": ("[8]", "noded", "        m = dict({\"devices\": inst.get(\"csqtt_devices\") or CSQTT_DEVICES_DEFAULT}, **", "        m = dict({}, **"),
    "adoptold": ("[8]", "panel", " or (_csqtt_owner_build(_cd.get(\"version\")) and not _csqtt_owner_build(_tv)):", ":"),
    "mirror": ("[8]", "panel", "        n, ok = _csqtt_count(own.get(mk), lo)\n        if ok and n:\n            f[k] = n", "        n, ok = None, True\n        if ok and n:\n            f[k] = n"),
    "mirrorn": ("[8]", "panel", "devices=_rep.get(\"csqtt_devices\")", "devices=None"),
    "ownrep": ("[1]", "noded", "                    pwds[pw][\"own\"] = _own2", "                    pass"),
    "default": ("[4]", "panel", "insts[t[\"iface\"]].get(\"csqtt_devices\") or CSQTT_DEVICES_DEFAULT", "insts[t[\"iface\"]].get(\"csqtt_devices\") or 1"),
    "flag": ("[4]", "panel", "    _owner = bool((snap or {}).get(\"csqtt_owner\"))", "    _owner = True"),
    "raw": ("[4]", "panel", "            for _k in (*CSQTT_OWNER_SWITCHES, \"csqtt_devices\", \"client_set\"):", "            for _k in CSQTT_OWNER_SWITCHES:"),
    "whitelist": ("[5]", "panel", '              "csqtt_streams", "csqtt_devices",\n', ""),
    "gate": ("[5]", "panel", "                if body[_k] and not inst.get(_k):", "                if False:"),
    "patch": ("[5]", "panel", ">= (2, 6, 1)", ">= (2, 6, 0)"),
    "pair": ("[5]", "panel", "    for n in (nid, failover_partners(nodes).get(nid)):", "    for n in (nid,):"),
    "state": ("[5]", "panel", '"egress_ip", "csqtt_devices", "strict_apps", "bind_devices", "client_set",', '"egress_ip",'),
    "follow": ("[5]", "panel", '                                     "csqtt_devices", "strict_apps", "bind_devices", "client_set", "net_dns_off",   #', "                                     #"),
    "exact": ("[6]", "panel", '    if not there if every else what not in there:', "    if False:"),
    "done": ("[6]", "panel", "left = _CSQTT_UNBINDS[k] & _csqtt_bindings(row, k[2]) if k[2] in pws else set()", "left = _CSQTT_UNBINDS[k]"),
    "norow": ("[6]", "panel", "            if k[2] not in pws or k[2] in ((row or {}).get(\"passwords\") or {}):\n", "            if row is not None:\n"),
    "forget": ("[6]", "panel", "            _csqtt_unbinds_drop(nid, iface)\n", "            pass\n"),
    "sources": ("[7]", "panel", 'for a in (pe.get("ip"), *more)]', 'for a in (pe.get("ip"),)]'),
    "keep": ("[8]", "panel", "    inst.update({_k: True for _k in CSQTT_OWNER_SWITCHES if store.get(_k) is True})", "    pass"),
    "keepn": ("[8]", "panel", '        inst["csqtt_devices"] = _n\ndef', "        pass\ndef"),
    "users": ("[8]", "noded", "                            out[str(pw)].update({k: v for k, v in", "                            dict({k: v for k, v in"),
    "import": ("[8]", "panel", "                        if _ok and _n:\n                            _f[_k] = _n", "                        if False:\n                            _f[_k] = _n"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
FAILS, SECTION = [], [""]


def section(s):
    SECTION[0] = s; print(s, flush=True)


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))


TMP = tempfile.mkdtemp(prefix="csqttown-")
os.makedirs(os.path.join(TMP, "bin"))   # no GitHub: every curl fails as an unreachable host would
open(os.path.join(TMP, "bin", "curl"), "w").write("#!/bin/sh\nexit 6\n")
os.chmod(os.path.join(TMP, "bin", "curl"), 0o755)
os.environ["PATH"] = os.path.join(TMP, "bin") + os.pathsep + os.environ.get("PATH", "")
os.environ["SWG_NO_REEXEC"] = "1"
os.environ["SWG_NODED_STATE"] = os.path.join(TMP, "noded")
os.makedirs(os.environ["SWG_NODED_STATE"])


def source(path, kind):
    src = open(path, encoding="utf-8").read()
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


SRV = os.path.join(TMP, "swg-panel-server"); open(SRV, "w", encoding="utf-8").write(source(SERVER, "panel"))
P = load("swgpanel_owner", SRV)
NSRC = source(NODED, "noded")
NOD = os.path.join(TMP, "swg-noded"); open(NOD, "w", encoding="utf-8").write(NSRC)
N = load("swgnoded_owner", NOD)
N.CSQTT_ROOT = os.path.join(TMP, "csqtt"); N.CSQTT_RECORD = os.path.join(TMP, "csqtt.json")

state = os.path.join(TMP, "state"); os.makedirs(state); stats = os.path.join(TMP, "stats"); os.makedirs(stats)
NODES, USERS = os.path.join(state, "nodes.json"), os.path.join(state, "users.json")
json.dump({n: {"id": n, "name": n, "endpoint_host": "203.0.113.9", "links": {}, "ifaces": {}} for n in ("new", "old")}, open(NODES, "w"))
open(USERS, "w").write("{}\n")
fleet = os.path.join(TMP, "fleet.json")
json.dump({"nodes_path": NODES, "roster_path": USERS, "stats_dir": stats}, open(fleet, "w"))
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


NOW = int(time.time())
D1, D2 = "3491150b" + "0" * 24, "a07f22c1" + "1" * 24


def store(name, rows, meta=(), bound=(), owner=True):
    """A csqtt store as 2.6.1 writes it (owner=False: 2.6.0's columns)."""
    d = os.path.join(TMP, name); os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):
        os.unlink(os.path.join(d, f))
    c = sqlite3.connect(d + "/csqtt.db")
    base = "password TEXT PRIMARY KEY, ip TEXT, expires_at INT, up_bytes INT, down_bytes INT, is_deactivated INT, name TEXT, vk_hash TEXT, old_app_at INT, clock_off_at INT, wrap_at INT"
    c.execute("CREATE TABLE passwords (%s%s)" % (base, ", extra_ips TEXT NOT NULL DEFAULT '', no_word_at INT, no_id_at INT, workers INT, device_limit INT, group_id TEXT NOT NULL DEFAULT ''" if owner else ""))
    c.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)"); c.executemany("INSERT INTO meta VALUES (?,?)", list(meta))
    for r in rows:
        r = dict({"expires_at": 0, "up_bytes": 1, "down_bytes": 2, "is_deactivated": 0, "name": r["password"], "vk_hash": ""}, **r)
        c.execute("INSERT INTO passwords (%s) VALUES (%s)" % (",".join(r), ",".join("?" * len(r))), list(r.values()))
    if owner:
        c.execute("CREATE TABLE client_groups (id TEXT PRIMARY KEY, name TEXT, workers INT, device_limit INT)"); c.execute("INSERT INTO client_groups VALUES ('g1','G',10,1)")
        c.execute("CREATE TABLE bound_devices (password TEXT, device TEXT, bound_at INT, last_at INT)")
        c.executemany("INSERT INTO bound_devices VALUES (?,?,?,?)", list(bound))
    c.commit(); c.close()
    return d


try:
    TOK = {n: req("/api/nodes/rotate", {"id": n})[1]["data"]["token"] for n in ("new", "old")}

    section("[1] store")
    d = store("s1", [{"password": "pwA", "ip": "10.0.0.2", "extra_ips": "10.0.0.7,10.0.0.8", "no_word_at": NOW - 3600, "no_id_at": NOW - 8 * 86400},
                     {"password": "pwB", "ip": "10.0.0.3", "no_id_at": NOW - 60}, {"password": "pwC", "ip": "10.0.0.4", "old_app_at": NOW - 5}],
              [("strict_apps", "1"), ("bind_devices", "1"), ("words_since", str(NOW - 86400)), ("device_limit", "3"), ("ice_lock", "1"),
               ("client_set", '{"calls":true,"streams":0,"lan":false,"dns":"yes","later":1}')],
              [("pwA", D2, 200, 300), ("pwA", D1, 100, 400), ("pwX", D1, 1, 1)])
    r = N._csqtt_read_store(d, "2.5"); p_ = r.get("passwords") or {}
    check("a key's further addresses", p_["pwA"].get("extra_ips") == ["10.0.0.7", "10.0.0.8"] and "extra_ips" not in p_["pwB"], p_)
    check("when it came with an app without the words, within 7 days", p_["pwA"].get("old") == [NOW - 3600, None] and p_["pwB"].get("old") == [None, NOW - 60]
          and "old" not in p_["pwC"], p_)
    check("…and 2.6's own times beside them, as before", p_["pwC"].get("ice") == [NOW - 5, None, None] and "ice" not in p_["pwA"], p_)
    check("its bindings, oldest first; none of a key the store does not list", p_["pwA"].get("bound") == [[D1, 100, 400], [D2, 200, 300]] and "pwX" not in p_, p_["pwA"])
    st = r.get("store") or {}
    check("the switches, since when, the server's number", (st.get("strict_apps"), st.get("bind_devices"), st.get("words_since"), st.get("devices")) == (True, True, NOW - 86400, 3), st)
    check("the client settings, only what this node knows", st.get("client_set") == {"calls": True, "streams": 0, "lan": False}, st)
    check("who holds which address", r.get("owners") == {"10.0.0.2": "pwA", "10.0.0.3": "pwB", "10.0.0.4": "pwC", "10.0.0.7": "pwA", "10.0.0.8": "pwA"}, r.get("owners"))
    r0 = N._csqtt_read_store(store("s260", [{"password": "pwA", "ip": "10.0.0.2"}], [("ice_lock", "1")], owner=False), "2.5")
    check("a 2.6.0 store adds nothing", "owners" not in r0 and not ({"extra_ips", "old", "bound"} & set(r0["passwords"]["pwA"])) and r0["store"] == {"ice_lock": True}, r0)
    rs = N._csqtt_read_store(store("s2", [{"password": "pwA", "ip": "10.0.0.2", "extra_ips": "10.0.0.9"}, {"password": "pwN", "ip": "10.0.0.9"}]), "2.5")
    check("a further address another key now holds is that key's alone", "extra_ips" not in rs["passwords"]["pwA"] and rs["owners"]["10.0.0.9"] == "pwN", rs)
    d3 = store("s3", [{"password": "pwA", "ip": "10.0.0.2"}])
    open(d3 + "/csqtt.db", "r+b").truncate(5000)
    rb = N._csqtt_read_store(d3, "2.5")
    check("a store that can't be read says nothing of who holds what", "owners" not in rb, rb)
    N._csqtt_load = lambda: {"cq": {"iface": "cq", "line": "2.5", "csqtt_devices": 5, "passwords": {"pwA": {"device_limit": 2, "workers": 10}, "pwB": {"device_limit": 5}}}}
    N._csqtt_store_dir = lambda base, line: d
    N._csqtt_running_line = lambda i: "2.5"
    N._unit_active = lambda s: "active"
    row = next(iter(N.csqtt_snapshot()), {})
    check("the snapshot carries them, and the passwords' holders stay on the node", row["passwords"]["pwA"].get("extra_ips") == ["10.0.0.7", "10.0.0.8"]
          and row["passwords"]["pwA"].get("bound") and "owners" not in json.dumps(row), row)
    check("…and its own two numbers where they differ from the server's; the server's as the panel sent it", row.get("csqtt_devices") == 5
          and row["passwords"]["pwA"].get("own") == {"devices": 2, "streams": 10} and "own" not in row["passwords"]["pwB"], row)
    t_ = N._CSQTT_READ_AT.get("cq") or 0; good = N._csqtt_read_store
    N._csqtt_read_store = lambda *a, **k: {"passwords": {}, "devices": {}}; N.csqtt_snapshot(); N._csqtt_read_store = good
    check("when its store was read; not where it could not be read whole", NOW - 5 <= t_ <= time.time() and "cq" not in N._CSQTT_READ_AT, (t_, N._CSQTT_READ_AT))

    section("[2] desired")
    pw = {"pwA": {"expires_at": 0, "vk_hash": "", "name": "A", "is_deactivated": False}}
    body = lambda line, e, **k: json.loads(N._csqtt_desired_body(dict({"iface": "x", "line": line, "passwords": {"pwA": dict(pw["pwA"], **e)}}, **k)))
    ub = "%s@%d" % (D1, 100)
    full = {"workers": 20, "device_limit": 3, "unbind": [ub]}
    b = body("2.5", full, strict_apps=True, bind_devices=True)
    check("line 2.5: the numbers, the unbind, the switches", {k: b["passwords"][0].get(k) for k in full} == full and b.get("strict_apps") is True and b.get("bind_devices") is True, b)
    b = body("2.5", {"workers": "20", "device_limit": True, "unbind": ub}, strict_apps=1, bind_devices="yes")
    b2 = body("2.5", {"workers": 2, "device_limit": 101, "unbind": [ub, "x@1", 7, ub.upper()]})
    check("a wrong type or range is dropped, never written", not ({"workers", "device_limit", "unbind"} & set(b["passwords"][0])) and not ({"strict_apps", "bind_devices"} & set(b))
          and b2["passwords"][0].get("unbind") == [ub] and not ({"workers", "device_limit"} & set(b2["passwords"][0])), (b, b2))
    check("without them the file keeps its bytes", N._csqtt_desired_body({"iface": "x", "line": "2.5", "passwords": pw}) ==
          json.dumps({"passwords": [{"password": "pwA", "expires_at": 0, "vk_hash": "", "name": "A", "is_deactivated": False}], "ice_lock": False, "dtls_only": False, "vk_calls": "own"}))
    rule = {"apps_mode": "all", "packages": [], "domains_mode": "direct", "domains": ["ya.ru"], "template_domains": False, "ips_mode": "direct", "ips": []}
    cset = {"calls": True, "prov": True, "streams": 0, "dns": True, "lan": False}
    b = body("2.5", {"ar": 0}, app_routing=dict(rule, forced=True), ar_bodies=[dict(rule, domains=["vk.com"], forced=True)], client_set=cset)
    check("a required rule, the server's and an exception's, and the client settings", b["app_routing"].get("forced") is True
          and b["passwords"][0]["app_routing"] == dict(rule, domains=["vk.com"], forced=True) and b.get("client_set") == cset, b)
    b = body("2.5", {"ar": 0}, app_routing=dict(rule, forced="yes"), ar_bodies=[rule], client_set={"calls": 1, "prov": "x", "streams": True, "lan": 0, "dns": None})
    b2 = body("2.5", {}, client_set={"streams": 2, "lan": True}); b3 = body("2.5", {}, client_set=["calls"])
    check("…of a wrong type or range: the rule goes as an ordinary one, the setting is dropped", b["app_routing"] == rule and b["passwords"][0]["app_routing"] == rule
          and "client_set" not in b and b2.get("client_set") == {"lan": True} and "client_set" not in b3, (b, b2, b3))
    for ln in ("mrtt", "2.1"):
        b = body(ln, {"ar": 0}, app_routing=dict(rule, forced=True), ar_bodies=[dict(rule, forced=True)], client_set=cset)
        check("%s: the rule without the mark, no client settings" % ln, "forced" not in json.dumps(b) and "client_set" not in b and b["app_routing"] == rule, b)
    bm, b21 = body("mrtt", full, strict_apps=True), body("2.1", full, bind_devices=True)
    check("MRTT and 2.1 get none", set(bm) == {"passwords"} == set(b21) and not ({"workers", "device_limit", "unbind"} & (set(bm["passwords"][0]) | set(b21["passwords"][0]))), (bm, b21))
    inst = {"cq": {"iface": "cq", "line": "2.5", "strict_apps": True, "passwords": {"pwA": dict(pw["pwA"], **full)}}}
    N._csqtt_save(inst)
    kept = json.load(open(N.CSQTT_RECORD))["cq"]
    check("the record keeps the limits and the switch, never the unbind; the reply is left whole", kept["passwords"]["pwA"].get("device_limit") == 3
          and kept.get("strict_apps") is True and "unbind" not in kept["passwords"]["pwA"] and "unbind" in inst["cq"]["passwords"]["pwA"], kept)

    section("[3] rules-at")
    N.CSQTT_ROOT = os.path.join(TMP, "csq"); os.makedirs(N.CSQTT_ROOT + "/cq")
    at = lambda: open(N.CSQTT_ROOT + "/cq/rules-at").read() if os.path.exists(N.CSQTT_ROOT + "/cq/rules-at") else None
    N._CSQTT_READ_AT.clear(); N._CSQTT_READ_AT["cq"] = 1000; N._rules_at_write()
    check("the time the store was read, one integer, beside desired.json", at() == "1000\n", at())
    N._CSQTT_READ_AT["cq"] = 1059; N._rules_at_write(); a1 = at(); N._CSQTT_READ_AT["cq"] = 1060; N._rules_at_write(); a2 = at()
    N._CSQTT_READ_AT["cq"] = 500; N._rules_at_write()
    check("at most once a minute; a clock set back does not stop it", (a1, a2, at()) == ("1000\n", "1060\n", "500\n"), (a1, a2, at()))
    N._CSQTT_READ_AT.clear(); N._CSQTT_READ_AT["gone"] = 1000; N._rules_at_write()
    check("a server whose folder is gone stops nothing", "gone" not in N._RULES_AT and at() == "500\n")
    ok = {"errors": []}; no = {"errors": ["x"]}
    N._LIMITS.update(fail={}, sweepfail=None, err={}); N._REACH["stale"] = None; N._RULES_LATE.clear()
    cur = lambda a=ok, b=ok, c=ok: N._rules_current(a, b, c)
    N._CSQTT_READ_AT.clear(); N._CSQTT_READ_AT["cq"] = 1000
    got = [cur(), cur(a=no), cur(b=no), cur(c=dict(no, raised=True))]
    N._REACH["stale"] = {"why": "nft_failed"}; got.append(cur()); N._REACH["stale"] = None
    N._LIMITS["fail"] = {"cq": 1}; got.append(cur()); N._LIMITS["fail"] = {}
    N._LIMITS["sweepfail"] = (0, "x"); got.append(cur()); N._LIMITS["sweepfail"] = None
    N._LIMITS["err"] = {"cq": "bad rate"}; got.append(cur()); N._LIMITS["err"] = {}
    check("only when device access, guarded networks and limits are all in force, from this pass; an entry refused for its form does not count",
          got == [True, False, False, False, False, False, False, True], got)
    N._LIMITS["fail"] = {"wg0": 1}; got = [cur(), cur(c=no)]
    check("a limit that failed on an interface of another kind names no csqtt address: does not count", got == [True, True], got)
    N._LIMITS.update(fail={"cq": ((), 0.0, "not loaded")}, dev={}, plan=None, wire=None, cdevs=None, started=True, mark=False); N._CLIENT_DEVS["list"] = ["cq"]
    N._ensure_limits({}, [], {}, {"changed": 0, "errors": []})
    check("a failed limit that is asked for no more is forgotten", N._LIMITS["fail"] == {} and cur(), N._LIMITS["fail"])
    def fake(rc):
        return lambda cmd, input_text=None, **k: types.SimpleNamespace(returncode=rc, stdout="", stderr="no")
    N.run = fake(1); N._ipset_headers = lambda: {}
    N._xts_src_sets({"swgs_a": {("cq", "10.0.0.2/32")}}, {"changed": 0, "errors": []}, {})
    check("a Kernel SNI set that was not written: not in force, also in the passes after it", "ksni" in N._RULES_LATE and not cur() and not cur(), N._RULES_LATE)
    N._RULES_LATE.clear(); N._SMART_MODE = getattr(N, "_SMART_MODE", {})
    with contextlib.suppress(Exception):
        N._ensure_smart_nft([{"subnet": "10.0.0.0/24", "category": "all", "table": 1000, "action": "exit"}], {}, {"changed": 0, "errors": []})
    check("a routing batch nft refused: not in force", "smart" in N._RULES_LATE and not cur(), N._RULES_LATE)
    N._ensure_smart_nft([], {}, {"changed": 0, "errors": []})
    check("…until it is written, or nothing is routed any more", "smart" not in N._RULES_LATE and cur(), N._RULES_LATE)
    i0 = NSRC.index("\ndef main():"); pos = lambda s: NSRC.find(s, i0)
    check("written after the last rules of the pass, and only by a pass that got to its end",
          0 < pos("        _rules_res = None ") < pos("snap = build_snapshot(") < pos("_sync_post(url") < pos("_rules_res = (_dar, _shr)")
          < pos("_ensure_limits(node_cfg, _lim_wire") < pos("if _rules_res and _rules_current(*_rules_res, _lres):") < pos("_rules_at_write()"))
    N.CSQTT_ROOT = os.path.join(TMP, "csq2")

    section("[4] reply")
    base = {"max_passwords": 500, "stopped": False, "fork": "csqtt"}
    VER, EXTRA = {"new": "2.6.1", "old": "2.6.0"}, {}
    def snap(nid, flag=None, rows=True):
        s = {"hostname": nid, "generated_at": int(time.time()), "noded_version": "t", "interfaces": {}, "csqtt_lines": ["2.1", "2.5", "mrtt"], "csqtt_switches": 1,
             "csqtt": [{"iface": i, "kind": "csqtt", "fork": x.get("fork") or "csqtt", "active": "active", "max_passwords": 500, "params": "", "line": x.get("line") or "2.1",
                        "version": VER[nid], "passwords": EXTRA.get((nid, i)) or {}} for i, x in (nodes()[nid].get("csqtt") or {}).items()] if rows else []}
        if flag if flag is not None else nid == "new":
            s["csqtt_owner"] = 1
        return s
    def sync(nid, **k):
        code, r = req("/api/node/sync", {"snapshot": snap(nid, **k)}, TOK[nid])
        assert code == 200, (code, r)
        return r.get("csqtt") or {}
    for n in TOK:
        sync(n)
    for n, k in (("new", 1), ("old", 2)):
        code, r = req("/api/csqtt/set", dict(base, node=n, iface="csqtt%d" % k, tun_addr="10.66.7%d.1/24" % k, listen="0.0.0.0:4610%d" % k))
        assert code == 200, (code, r)
    code, r = req("/api/csqtt-peer/create", {"targets": [{"node": "new", "iface": "csqtt1"}, {"node": "old", "iface": "csqtt2"}], "title": "phone"})
    peer = lambda: next(iter(json.load(open(USERS))["peers"].values()))
    PID, PW = next(iter(json.load(open(USERS))["peers"])), peer()["csqtt_password"]
    e = sync("new")["csqtt1"]["passwords"][PW]
    check("a device that sets nothing: 3 at once, no streams key", e.get("device_limit") == 3 and "workers" not in e, e)
    req("/api/csqtt/set", {"node": "new", "iface": "csqtt1", "listen": "0.0.0.0:46101", "csqtt_devices": 5})
    s1 = sync("new")["csqtt1"]
    check("…its server's number, sent along for keys the panel does not know yet", s1["passwords"][PW].get("device_limit") == 5 and s1.get("csqtt_devices") == 5, s1)
    nd = nodes(); keepn = json.dumps(nd); nd["new"]["csqtt"]["csqtt1"]["line"] = "mrtt"
    e = (P.desired_csqtt_for_node(json.load(open(USERS)), nd, "new", owner=True).get("csqtt1") or {}).get(PW) or {}
    check("…also while a move to another line waits or failed: the server that runs still reads them", e.get("device_limit") == 5, e)
    code, r = req("/api/peers/update", {"peer_id": PID, "csqtt_streams": 20, "csqtt_devices": 2})
    e = sync("new")["csqtt1"]["passwords"][PW]
    check("…its own", code == 200 and (e.get("device_limit"), e.get("workers")) == (2, 20), (code, r, e))
    req("/api/csqtt/set", {"node": "old", "iface": "csqtt2", "listen": "0.0.0.0:46102", "csqtt_devices": 4}); o = sync("old")["csqtt2"]
    check("a node that does not say csqtt_owner gets today's reply", not ({"device_limit", "workers", "unbind"} & set(o["passwords"][PW])) and "csqtt_devices" not in o, o)

    section("[5] doors")
    bad = [req("/api/peers/update", {"peer_id": PID, k: v})[0] for k, v in (("csqtt_streams", 2), ("csqtt_streams", 101), ("csqtt_devices", True), ("csqtt_devices", "x"), ("csqtt_devices", "²"), ("csqtt_devices", 1.5))]
    bad += [req("/api/csqtt/set", {"node": "new", "iface": "csqtt1", "listen": "0.0.0.0:46101", "csqtt_devices": v})[0] for v in (0.5, 101, [3])]
    check("a number out of range, or no number, is refused and nothing is written", set(bad) == {400} and (peer().get("csqtt_streams"), peer().get("csqtt_devices")) == (20, 2)
          and nodes()["new"]["csqtt"]["csqtt1"]["csqtt_devices"] == 5, (bad, peer()))
    req("/api/peers/update", {"peer_id": PID, "title": "phone 2"})
    check("another save keeps the device's numbers", (peer().get("csqtt_streams"), peer().get("csqtt_devices"), peer()["title"]) == (20, 2, "phone 2"), peer())
    req("/api/peers/update", {"peer_id": PID, "csqtt_streams": None, "csqtt_devices": ""})
    req("/api/csqtt/set", {"node": "new", "iface": "csqtt1", "listen": "0.0.0.0:46101", "csqtt_devices": 3})
    check("null clears one; 3 is the server's absent value", not ({"csqtt_streams", "csqtt_devices"} & set(peer())) and "csqtt_devices" not in nodes()["new"]["csqtt"]["csqtt1"], peer())
    S = lambda n, i, **b: req("/api/csqtt/set", dict({"node": n, "iface": i, "listen": "0.0.0.0:4610" + i[-1]}, **b))
    code, r = S("new", "csqtt1", strict_apps=True, bind_devices=True)
    rec = nodes()["new"]["csqtt"]["csqtt1"]
    s1 = sync("new")["csqtt1"]
    check("both switches ON where node and build can: stored and sent", code == 200 and rec.get("strict_apps") is True and s1.get("strict_apps") is True and s1.get("bind_devices") is True, (code, r, s1))
    code, r = S("old", "csqtt2", strict_apps=True)
    sync("old", flag=True); code2, r2 = S("old", "csqtt2", strict_apps=True)
    VER["old"] = "2.6.1"; sync("old", flag=False); code3, r3 = S("old", "csqtt2", bind_devices=True)
    check("refused on 2.6.0, and on a node that can't hand it on: 409, nothing stored", [code, code2, code3] == [409] * 3 and r2.get("code") == "needs_261"
          and not ({"strict_apps", "bind_devices"} & set(nodes()["old"]["csqtt"]["csqtt2"])), (r, r2, r3))
    code4, _ = S("new", "csqtt1", strict_apps="yes")
    s0 = sync("new", flag=False)["csqtt1"]; s1 = sync("new")["csqtt1"]; sync("new", flag=False)
    check("…the switches go only to a node that says csqtt_owner", not ({"strict_apps", "bind_devices", "csqtt_devices"} & set(s0)) and s1.get("bind_devices") is True, (s0, s1))
    code5, r5 = S("new", "csqtt1", title="t", strict_apps=True); code6, _ = S("new", "csqtt1", strict_apps=False)
    rec = nodes()["new"]["csqtt"]["csqtt1"]
    check("no text; one already on saves whatever the node says; OFF always, and absent", (code4, code5, code6) == (400, 200, 200) and "strict_apps" not in rec and rec.get("bind_devices") is True, (code4, code5, code6, rec))
    sync("new")
    code, sr = req("/api/state")
    cfg = next(n for n in sr["data"]["nodes"] if n["id"] == "new")["csqtt_cfg"]["csqtt1"] if code == 200 else {}
    check("/api/state carries the server's settings", cfg.get("bind_devices") is True and "strict_apps" not in cfg, cfg)
    rule = {"apps_mode": "all", "domains_mode": "direct", "domains": ["ya.ru"], "ips_mode": "direct"}
    VER["old"] = "2.6.0"; sync("old", flag=True)
    codes = [S("new", "csqtt1", client_set=v)[0] for v in ({"calls": False}, {"streams": 2}, {"streams": "0"}, {"streams": True}, {"lan": 1}, {"later": True}, ["calls"], None)]
    codes += [S("new", "csqtt1", app_routing=dict(rule, forced="yes"))[0]]
    check("a client setting or a mark of a wrong type is refused, nothing is written", set(codes) == {400} and not ({"client_set", "app_routing"} & set(nodes()["new"]["csqtt"]["csqtt1"])), codes)
    code, r = S("new", "csqtt1", client_set={"calls": True, "streams": 0, "lan": False}); code2, _ = S("new", "csqtt1", client_set={"streams": 20, "calls": None, "dns": True})
    rec = nodes()["new"]["csqtt"]["csqtt1"]
    s0 = sync("new", flag=False)["csqtt1"]; s1 = sync("new")["csqtt1"]
    check("only what a save names changes, null gives one back; sent only to a node that hands them on", (code, code2) == (200, 200)
          and rec.get("client_set") == {"streams": 20, "dns": True, "lan": False} == s1.get("client_set") and "client_set" not in s0, (code, r, rec, s0))
    who = [{"who": {"peers": [PID]}, "app_routing": dict(rule, domains=["vk.com"], forced=True)}]
    code, r = S("new", "csqtt1", app_routing=dict(rule, forced=True), app_routing_except=who)
    rec = nodes()["new"]["csqtt"]["csqtt1"]; s1 = sync("new")["csqtt1"]
    check("a required rule, the server's and an exception's: stored and sent", code == 200 and rec["app_routing"].get("forced") is True and s1["app_routing"].get("forced") is True
          and s1["ar_bodies"][s1["passwords"][PW]["ar"]].get("forced") is True, (code, r, s1))
    code, r = S("new", "csqtt1", app_routing={"forced": True}); rec = nodes()["new"]["csqtt"]["csqtt1"]
    code2, r2 = S("new", "csqtt1", app_routing=rule); rec2 = nodes()["new"]["csqtt"]["csqtt1"]
    check("a rule that sets nothing can't be required; one no longer required is stored as it always was", code == code2 == 200 and "app_routing" not in rec
          and "forced" not in rec2["app_routing"], (code, r, rec, rec2))
    S("new", "csqtt1", app_routing=dict(rule, forced=True))
    got = [S("old", "csqtt2", line="2.5", **b) for b in ({"client_set": {"dns": True}}, {"app_routing": dict(rule, forced=True)}, {"app_routing_except": who})]
    check("refused on 2.6.0: 409, nothing stored; the rule itself is taken", [c for c, _ in got] == [409] * 3 and got[0][1].get("code") == "needs_261"
          and "client_set" not in nodes()["old"]["csqtt"]["csqtt2"] and S("old", "csqtt2", line="2.5", app_routing=rule)[0] == 200, got)
    VER["new"] = "2.6.0"; sync("new")
    code, r = S("new", "csqtt1", client_set={"streams": None, "dns": None}, app_routing=dict(rule, forced=True, domains=["ok.ru"])); rec = nodes()["new"]["csqtt"]["csqtt1"]
    code2, _ = S("new", "csqtt1", client_set={"streams": 30}); code3, _ = S("new", "csqtt1", client_set={"lan": None}); rec3 = nodes()["new"]["csqtt"]["csqtt1"]
    check("back on 2.6.0: given back always, a required rule already there saves, nothing new is set", (code, code2, code3) == (200, 409, 200) and rec.get("client_set") == {"lan": False}
          and rec["app_routing"].get("forced") is True and "client_set" not in rec3, (code, r, code2, code3, rec, rec3))
    VER["new"] = "2.6.1"; sync("new"); S("new", "csqtt1", client_set={"calls": True}); S("new", "csqtt1", line="mrtt", fork="mrtt", app_routing=dict(rule, forced=True)); rec = nodes()["new"]["csqtt"]["csqtt1"]
    check("moved to MRTT, the panel keeps both for the way back", rec.get("line") == "mrtt" and rec.get("client_set") == {"calls": True} and rec["app_routing"].get("forced") is True, rec)
    S("new", "csqtt1", line="2.5", fork="csqtt"); cfg = next(n for n in req("/api/state")[1]["data"]["nodes"] if n["id"] == "new")["csqtt_cfg"]["csqtt1"]
    check("/api/state carries the client settings", cfg.get("client_set") == {"calls": True}, cfg)
    S("new", "csqtt1", client_set={"calls": None}, app_routing=None, app_routing_except=[]); sync("new")
    can = {"csqtt_owner": 1, "csqtt": [{"iface": "c1", "line": "2.5", "version": "2.6.1"}]}
    pr = {"a": {}, "b": {"failover_of": "a"}}
    W = lambda sb: P._csqtt_owner_why(pr, {"a": can, "b": sb}, "a", "c1")
    check("a failover pair: both, or neither", W(can) is None and W({}) and W(dict(can, csqtt_owner=0)) and W(dict(can, csqtt=[dict(can["csqtt"][0], version="2.6.0")])), W({}))
    check("the failover copy follows them", {"csqtt_devices", "strict_apps", "bind_devices", "client_set", "app_routing"} <= set(P.FO_CSQTT_FOLLOW))

    section("[6] unbind")
    EXTRA[("new", "csqtt1")] = {PW: {"ip": "10.66.71.2", "bound": [[D1, 100, 400], [D2, 200, 300]]}}
    sync("new")
    U = lambda **k: req("/api/csqtt-peer/unbind", dict({"peer_id": PID, "node": "new", "iface": "csqtt1", "device": D1, "bound_at": 100}, **k))
    codes = [U(bound_at=101)[0], U(device=D1[:8])[0], U(node="old")[0], U(peer_id="nope")[0]]
    check("not that exact binding, or no such device: refused", codes == [409, 409, 404, 404], codes)
    code, r = U()
    e = sync("new")["csqtt1"]["passwords"][PW]; e2 = sync("new")["csqtt1"]["passwords"][PW]
    check("asked for until it is gone", code == 200 and e.get("unbind") == [D1 + "@100"] == e2.get("unbind"), (code, r, e))
    view = next(n for n in req("/api/state")[1]["data"]["nodes"] if n["id"] == "new").get("csqtt_unbinds")
    check("…and shown as asked", view == {"csqtt1": [D1 + "@100"]}, view)
    sync("new", rows=False); e = sync("new")["csqtt1"]["passwords"][PW]
    keep_, EXTRA[("new", "csqtt1")] = EXTRA[("new", "csqtt1")], {}
    sync("new"); EXTRA[("new", "csqtt1")] = keep_; e2 = sync("new")["csqtt1"]["passwords"][PW]
    check("a report without the server's row, or with a store it could not read, changes nothing", e.get("unbind") == [D1 + "@100"] == e2.get("unbind"), (e, e2))
    EXTRA[("new", "csqtt1")] = {PW: {"ip": "10.66.71.2", "bound": [[D1, 900, 900], [D2, 200, 300]]}}
    e = sync("new")["csqtt1"]["passwords"][PW]
    check("done once that binding is gone — the same phone bound again is left alone", "unbind" not in e and not next(n for n in req("/api/state")[1]["data"]["nodes"] if n["id"] == "new").get("csqtt_unbinds"), e)
    U(bound_at=900); req("/api/csqtt/delete", {"node": "new", "iface": "csqtt1"})
    check("a deleted server forgets what was asked", not next(n for n in req("/api/state")[1]["data"]["nodes"] if n["id"] == "new").get("csqtt_unbinds"))
    P._CSQTT_UNBINDS[("b", "c1", "pwA")] = {"x@1"}
    check("a failover copy's own bindings, by its own node", P._csqtt_unbinds_for("a", "c1", {"passwords": {}}, {"pwA": {}}) == {}
          and P._csqtt_unbinds_for("b", "c1", {"passwords": {"pwA": {"bound": [["x", 1, 1]]}}}, {"pwA": {}}) == {"pwA": ["x@1"]}
          and "/api/csqtt-peer/unbind" in P._FO_RO_DOORS)

    section("[7] sources")
    P.KEYLESS_SHARE_BUILDS["csqtt"] = {"raw": ("2.6.1",)}       # as the publishing of 2.6.1 lists it
    inst = {"iface": "c1", "kind": "csqtt", "fork": "csqtt", "active": "active", "version": "2.6.1", "line": "2.5",
            "passwords": {"pwA": {"ip": "10.9.0.2", "extra_ips": ["10.9.0.7"]}, "pwB": {"ip": "10.9.0.3", "extra_ips": 7}, "pwP": {"ip": "10.9.0.4"}}}
    sn = {"csqtt": [inst], "interfaces": {}, "net_deps": {"reach": 2}}
    T = [{"node": "n", "iface": "c1", "type": "csqtt"}]
    ros = {"users": {"u1": {"name": "one"}, "u2": {"name": "two"}}, "groups": {}, "peers": {
        "a": {"csqtt_password": "pwA", "user_id": "u1", "targets": T, "limits": {"d": 10, "u": 10}},
        "b": {"csqtt_password": "pwB", "user_id": "u2", "targets": T}, "p": {"csqtt_password": "pwP", "user_id": "u1", "targets": T, "private": True}}}
    src = P.keyless_sources(ros["peers"]["a"], T[0], P._keyless_index(sn))[0]
    check("both of a key's addresses are its device's", src == [("c1", "10.9.0.2/32"), ("c1", "10.9.0.7/32")], src)
    check("a malformed list is no address, never an error", P.keyless_sources(ros["peers"]["b"], T[0], P._keyless_index(sn))[0] == [("c1", "10.9.0.3/32")])
    rn = json.loads(json.dumps(ros)); rn["peers"]["o"] = {"id": "o", "pubkey": "OFF=", "user_id": "u1", "targets": [], "share": {"users": {}}}
    ns = P.net_share_for_node(rn, "n", {"o": {"iface": "wg0", "devs": ["wg0"], "pk": "OFF=", "nets": ["192.168.1.0/24"]}}, sn)
    check("a guarded network lets in every phone of its owner's key", len(ns) == 1 and ["c1", "10.9.0.2/32", 0] in ns[0]["from"] and ["c1", "10.9.0.7/32", 0] in ns[0]["from"]
          and ["c1", "10.9.0.3/32", 0] not in ns[0]["from"], ns)
    lim = P.limits_for_node(ros, "n", {}, sn)
    check("one limit over both, not one each", len(lim) == 1 and lim[0][1] == ["10.9.0.2/32", "10.9.0.7/32"], lim)
    dr = P.dev_reach_for_node(ros, {"csqtt": {"c1": {"reach": "user"}}}, "n", sn, {})
    pz = next((z for z in dr["zones"] if "10.9.0.4" in z["to"]), {})
    mine = [s for u in pz.get("users") or [] for s in dr["users"][u]]
    check("a private device lets in both addresses of its owner's phone, nobody else's, and none it was not told of",
          ["c1", "10.9.0.7/32"] in mine and ["c1", "10.9.0.3/32"] not in mine and "10.9.0.8" not in json.dumps(dr), dr)

    inst["tun_addr"] = "10.9.0.1/28"
    dr = P.dev_reach_for_node(ros, {"csqtt": {"c1": {"reach": "everyone"}}}, "n", sn, {})
    nob = next((z["to"] for z in dr.get("zones") or [] if z["users"] == []), [])
    check("an Everyone server with a private device: an address nobody holds yet is nobody's until the node says whose", dr.get("open") == ["c1"]
          and nob == ["10.9.0.%d" % i for i in (5, 6, 8, 9, 10, 11, 12, 13, 14)] and not any("10.9.0.3" in z["to"] for z in dr["zones"]), dr)
    inst["version"] = "2.6.0"; P.KEYLESS_SHARE_BUILDS["csqtt"] = {"raw": ("2.6.1", "2.6.0")}
    check("…before 2.6.1 a key keeps its one address: the reply it got", not any(z["users"] == [] for z in P.dev_reach_for_node(ros, {"csqtt": {"c1": {"reach": "everyone"}}}, "n", sn, {}).get("zones") or []))
    inst["version"] = "2.6.1"

    section("[8] take-over")
    inst = {}
    P._csqtt_keep_store(inst, {"strict_apps": True, "bind_devices": True, "devices": 7, "client_set": {"prov": True, "streams": 1}})
    same = {}; P._csqtt_keep_store(same, {"devices": 3})
    check("the switches, the client settings and the server's number; 3 is absent", inst == {"strict_apps": True, "bind_devices": True, "client_set": {"prov": True}, "csqtt_devices": 7} and same == {}, (inst, same))
    users, ok, meta = N._csqtt_db_users(store("s8", [{"password": "pwA", "ip": "10.0.0.2", "workers": 12, "device_limit": 4}, {"password": "pwB", "ip": "10.0.0.3"},
                                               {"password": "pwG", "ip": "10.0.0.4", "group_id": "g1"}, {"password": "pwH", "ip": "10.0.0.5", "group_id": "g1", "device_limit": 6}],
                                              [("strict_apps", "1"), ("device_limit", "7"), ("client_set", '{"dns":true}')]))
    ks = N._csqtt_kept_settings(meta)
    check("the node hands up each key's own limits, and the server's settings", ok and (users["pwA"].get("streams"), users["pwA"].get("devices")) == (12, 4)
          and not ({"streams", "devices"} & set(users["pwB"])) and (ks.get("strict_apps"), ks.get("devices"), ks.get("client_set")) == (True, 7, {"dns": True}), (users, ks))
    lims = lambda k: (users[k].get("streams"), users[k].get("devices"))
    check("…a group's numbers for a key that has none of its own", (lims("pwG"), lims("pwH")) == ((10, 1), (10, 6)), users)
    u0, ok0, _m = N._csqtt_db_users(store("s80", [{"password": "pwA", "ip": "10.0.0.2"}], owner=False))
    check("…a 2.6.0 server's keys as before", ok0 and set(u0["pwA"]) == {"vk_hash", "expires_at", "is_deactivated", "comment"}, u0)
    adopted = {"passwords": {}, "adopt_users": users}; N._csqtt_serve_adopted(adopted)
    check("…and serves them with those limits meanwhile", (adopted["passwords"]["pwA"].get("workers"), adopted["passwords"]["pwA"].get("device_limit")) == (12, 4), adopted)
    a7 = {"passwords": {}, "adopt_users": users, "csqtt_devices": 7}; N._csqtt_serve_adopted(a7)
    check("…a key without a number gets the server's, else 3, never none", [x["passwords"]["pwB"].get("device_limit") for x in (a7, adopted)] == [7, 3], (a7, adopted))
    s = snap("new"); s["csqtt_candidates"] = [{"iface": "csqtt7", "version": "2.6.1", "line": "2.5", "listen": "0.0.0.0:46107", "tun_addr": "10.66.77.1/24", "store_found": True, "store": {"strict_apps": True}, "users": []}]
    held = os.path.join(os.path.dirname(USERS), "turn-holds.json")      # csqtt is held at 2.6.0 there: what this panel publishes itself is newer
    json.dump({"new|" + P._csqtt_hold_svc("2.5"): {"tag": "2.6.0", "at": 1}}, open(held, "w"))
    req("/api/node/sync", {"snapshot": s}, TOK["new"]); code, r = req("/api/csqtt/adopt", {"node": "new", "iface": "csqtt7"})
    s["csqtt_candidates"][0]["version"] = "2.6.0"; req("/api/node/sync", {"snapshot": s}, TOK["new"]); code2, r2 = req("/api/csqtt/adopt", {"node": "new", "iface": "csqtt7"})
    os.remove(held)
    check("a 2.6.1 server is not taken over where an older build would start; a 2.6.0 one is", code == 400 and "older version" in json.dumps(r) and code2 == 200, (code, r, code2, r2))
    s = snap("new"); s["csqtt"].append({"iface": "csqtt9", "kind": "csqtt", "fork": "csqtt", "active": "active", "line": "2.5", "version": "2.6.1", "max_passwords": 500, "params": "", "listen": "0.0.0.0:46109",
                                        "tun_addr": "10.66.79.1/24", "csqtt_devices": 1, "store": {"strict_apps": True},
                                        "passwords": {"pwMirrored000001": {"ip": "10.66.79.2", "own": {"devices": 2, "streams": 10}}, "pwMirrored000002": {"ip": "10.66.79.3"}}})
    code, r = req("/api/node/sync", {"snapshot": s}, TOK["new"]); by = {p.get("csqtt_password"): p for p in json.load(open(USERS))["peers"].values()}
    rec9 = nodes()["new"]["csqtt"].get("csqtt9") or {}; m1, m2 = by.get("pwMirrored000001") or {}, by.get("pwMirrored000002") or {}
    check("a server the panel lost comes back with its number and each device's own", rec9.get("csqtt_devices") == 1 and rec9.get("strict_apps") is True
          and (m1.get("csqtt_devices"), m1.get("csqtt_streams")) == (2, 10) and m2 and "csqtt_devices" not in m2, (code, rec9, m1, m2))
    s = snap("old"); s["csqtt"][0]["adopt_users"] = {"pwImported00001": users["pwA"]}
    code, r = req("/api/node/sync", {"snapshot": s}, TOK["old"])
    imp = next((p for p in json.load(open(USERS))["peers"].values() if p.get("csqtt_password") == "pwImported00001"), {})
    check("the imported device keeps them", code == 200 and (imp.get("csqtt_streams"), imp.get("csqtt_devices")) == (12, 4), imp)
finally:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except Exception:
        proc.kill()
    shutil.rmtree(TMP, ignore_errors=True)

if MODE:
    red = {s.split(" ")[0] for s, _ in FAILS}
    ok = PLANTS[MODE][0] in red
    print("\nPERTURB %s (%s) — red: %s" % ("OK" if ok else "FAILED", MODE, sorted(red)))
    sys.exit(0 if ok else 1)
print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d — %s" % (len(FAILS), FAILS)))
sys.exit(1 if FAILS else 0)
