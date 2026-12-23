"""Self-test — what the owner of a csqtt server decides for its devices, from csqtt 2.6.1 (card csqtt-limits; docs/OWNER-CONTROLS-PLAN.md
§2, §5, §6, §7, local).

A REAL panel process, the node played by POSTing snapshots; swg-noded loaded in-process in a sandbox, its nft calls recorded.

  [1] store      the node's read of a 2.6.1 store: a key's further addresses, when it last came with an app that says neither
                 word (7 days), its bindings, the two switches and the server's own number; a 2.6.0 store adds nothing; a
                 further address another key now holds is dropped from the stale one; who holds what only from a WHOLE read
  [2] desired    desired.json gets workers / device_limit / unbind and the two switches only on line 2.5 and only as the panel
                 sent them — a wrong type or range is dropped, never written; without them the file keeps its bytes; the
                 record on disk never keeps an unbind
  [3] moved      an address that changed hands since the rules were written has no traffic, with the panel cut off: another
                 key's, or nobody's; through a restart of swg-noded, not through a reboot; a store that can't be read changes
                 nothing; an address no rule names is never held; the next valid reply lets it through; nothing held, nothing
                 loaded after the first pass; a failed device-access or guarded-network write keeps the old holders
  [4] reply      each password's number: its own, else its server's, else 3; its streams cap; only to a node that says
                 `csqtt_owner`, only on line 2.5, the server's record keys never shipped raw
  [5] doors      the numbers are checked and null clears them; the device keeps them across other saves; a switch goes ON only
                 where node and build can hold it (a pair: both), OFF always; /api/state carries them; the failover copy follows
  [6] unbind     one exact binding, named until the node no longer reports it; a report without the server's row changes
                 nothing; an unknown one is refused; a deleted server forgets it; a failover copy's own bindings by its node
  [7] sources    every address of a key counts as its device's: one limit over both, both let into a guarded network; an
                 address the panel was not told of is nobody's
  [8] take-over  a 2.6.1 server's switches, its number and each key's own limits come across

Run: python3 tests/csqtt_owner_selftest.py   (0 = pass)
     --perturb <name>  plants one regression and expects RED on its section (names in PLANTS below)
"""
import importlib.machinery, importlib.util, json, os, shutil, sqlite3, subprocess, sys, tempfile, time, types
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
    "moved": ("[3]", "noded", "        if (now.get(addr) != pw) if now is not None else", "        if (addr not in now) if now is not None else"),
    "gone": ("[3]", "noded", "        if (now.get(addr) != pw) if now is not None else", "        if (now.get(addr, pw) != pw) if now is not None else"),
    "unread": ("[3]", "noded", "if now is not None else (iface, addr) in _MOVED[\"set\"]:", "if now is not None else False:"),
    "boot": ("[3]", "noded", "            if d.get(\"boot\") == _boot_id():", "            if True:"),
    "restart": ("[3]", "noded", "            if d.get(\"boot\") == _boot_id():", "            if False:"),
    "named": ("[3]", "noded", "for a, pw in (own or {}).items() if a in named}", "for a, pw in (own or {}).items()}"),
    "lift": ("[3]", "noded", "    if _MOVED[\"set\"]:\n        _moved_load(())", "    if False:\n        _moved_load(())"),
    "syntax": ("[3]", "noded", "ip saddr @gone counter drop; }", "ip saddr @gone counter drop }"),
    "order": ("[3]", "noded", "                _moved_check()\n", "                pass\n"),
    "failed": ("[3]", "noded", "                if not (_dar[\"errors\"] or _shr[\"errors\"]):", "                if True:"),
    "default": ("[4]", "panel", "insts[t[\"iface\"]].get(\"csqtt_devices\") or CSQTT_DEVICES_DEFAULT", "insts[t[\"iface\"]].get(\"csqtt_devices\") or 1"),
    "flag": ("[4]", "panel", "    _owner = bool((snap or {}).get(\"csqtt_owner\"))", "    _owner = True"),
    "raw": ("[4]", "panel", "        merged.pop(\"csqtt_devices\", None)", "        pass"),
    "whitelist": ("[5]", "panel", '              "csqtt_streams", "csqtt_devices",\n', ""),
    "gate": ("[5]", "panel", "                if body[_k] and not inst.get(_k):", "                if False:"),
    "patch": ("[5]", "panel", ">= (2, 6, 1)", ">= (2, 6, 0)"),
    "pair": ("[5]", "panel", "    for n in (nid, failover_partners(nodes).get(nid)):", "    for n in (nid,):"),
    "state": ("[5]", "panel", '"egress_ip", "csqtt_devices", "strict_apps", "bind_devices",', '"egress_ip",'),
    "follow": ("[5]", "panel", '                                     "csqtt_devices", "strict_apps", "bind_devices",   #', "                                     #"),
    "exact": ("[6]", "panel", '    if what not in _csqtt_bindings(_csqtt_row(snap, iface), p["csqtt_password"]):', "    if False:"),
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
    c.execute("CREATE TABLE passwords (%s%s)" % (base, ", extra_ips TEXT NOT NULL DEFAULT '', no_word_at INT, no_id_at INT, workers INT, device_limit INT" if owner else ""))
    c.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)"); c.executemany("INSERT INTO meta VALUES (?,?)", list(meta))
    for r in rows:
        r = dict({"expires_at": 0, "up_bytes": 1, "down_bytes": 2, "is_deactivated": 0, "name": r["password"], "vk_hash": ""}, **r)
        c.execute("INSERT INTO passwords (%s) VALUES (%s)" % (",".join(r), ",".join("?" * len(r))), list(r.values()))
    if owner:
        c.execute("CREATE TABLE bound_devices (password TEXT, device TEXT, bound_at INT, last_at INT)")
        c.executemany("INSERT INTO bound_devices VALUES (?,?,?,?)", list(bound))
    c.commit(); c.close()
    return d


try:
    TOK = {n: req("/api/nodes/rotate", {"id": n})[1]["data"]["token"] for n in ("new", "old")}

    section("[1] store")
    d = store("s1", [{"password": "pwA", "ip": "10.0.0.2", "extra_ips": "10.0.0.7,10.0.0.8", "no_word_at": NOW - 3600, "no_id_at": NOW - 8 * 86400},
                     {"password": "pwB", "ip": "10.0.0.3", "no_id_at": NOW - 60}, {"password": "pwC", "ip": "10.0.0.4", "old_app_at": NOW - 5}],
              [("strict_apps", "1"), ("bind_devices", "1"), ("words_since", str(NOW - 86400)), ("device_limit", "3"), ("ice_lock", "1")],
              [("pwA", D2, 200, 300), ("pwA", D1, 100, 400), ("pwX", D1, 1, 1)])
    r = N._csqtt_read_store(d, "2.5"); p_ = r.get("passwords") or {}
    check("a key's further addresses", p_["pwA"].get("extra_ips") == ["10.0.0.7", "10.0.0.8"] and "extra_ips" not in p_["pwB"], p_)
    check("when it came with an app without the words, within 7 days", p_["pwA"].get("old") == [NOW - 3600, None] and p_["pwB"].get("old") == [None, NOW - 60]
          and "old" not in p_["pwC"], p_)
    check("…and 2.6's own times beside them, as before", p_["pwC"].get("ice") == [NOW - 5, None, None] and "ice" not in p_["pwA"], p_)
    check("its bindings, oldest first; none of a key the store does not list", p_["pwA"].get("bound") == [[D1, 100, 400], [D2, 200, 300]] and "pwX" not in p_, p_["pwA"])
    st = r.get("store") or {}
    check("the switches, since when, the server's number", (st.get("strict_apps"), st.get("bind_devices"), st.get("words_since"), st.get("devices")) == (True, True, NOW - 86400, 3), st)
    check("who holds which address", r.get("owners") == {"10.0.0.2": "pwA", "10.0.0.3": "pwB", "10.0.0.4": "pwC", "10.0.0.7": "pwA", "10.0.0.8": "pwA"}, r.get("owners"))
    r0 = N._csqtt_read_store(store("s260", [{"password": "pwA", "ip": "10.0.0.2"}], [("ice_lock", "1")], owner=False), "2.5")
    check("a 2.6.0 store adds nothing", "owners" not in r0 and not ({"extra_ips", "old", "bound"} & set(r0["passwords"]["pwA"])) and r0["store"] == {"ice_lock": True}, r0)
    rs = N._csqtt_read_store(store("s2", [{"password": "pwA", "ip": "10.0.0.2", "extra_ips": "10.0.0.9"}, {"password": "pwN", "ip": "10.0.0.9"}]), "2.5")
    check("a further address another key now holds is that key's alone", "extra_ips" not in rs["passwords"]["pwA"] and rs["owners"]["10.0.0.9"] == "pwN", rs)
    d3 = store("s3", [{"password": "pwA", "ip": "10.0.0.2"}])
    open(d3 + "/csqtt.db", "r+b").truncate(5000)
    rb = N._csqtt_read_store(d3, "2.5")
    check("a store that can't be read says nothing of who holds what", "owners" not in rb, rb)
    N._csqtt_load = lambda: {"cq": {"iface": "cq", "line": "2.5"}}
    N._csqtt_store_dir = lambda base, line: d
    N._csqtt_running_line = lambda i: "2.5"
    N._unit_active = lambda s: "active"
    row = next(iter(N.csqtt_snapshot()), {})
    check("the snapshot carries them, and the passwords' holders stay on the node", row["passwords"]["pwA"].get("extra_ips") == ["10.0.0.7", "10.0.0.8"]
          and row["passwords"]["pwA"].get("bound") and "owners" not in json.dumps(row) and (N._CSQTT_OWNERS["cq"] or {}).get("10.0.0.7") == "pwA", row)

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
    bm, b21 = body("mrtt", full, strict_apps=True), body("2.1", full, bind_devices=True)
    check("MRTT and 2.1 get none", set(bm) == {"passwords"} == set(b21) and not ({"workers", "device_limit", "unbind"} & (set(bm["passwords"][0]) | set(b21["passwords"][0]))), (bm, b21))
    inst = {"cq": {"iface": "cq", "line": "2.5", "strict_apps": True, "passwords": {"pwA": dict(pw["pwA"], **full)}}}
    N._csqtt_save(inst)
    kept = json.load(open(N.CSQTT_RECORD))["cq"]
    check("the record keeps the limits and the switch, never the unbind; the reply is left whole", kept["passwords"]["pwA"].get("device_limit") == 3
          and kept.get("strict_apps") is True and "unbind" not in kept["passwords"]["pwA"] and "unbind" in inst["cq"]["passwords"]["pwA"], kept)

    section("[3] moved")
    LOADS, NFT = [], {"rc": 0}
    def fake_run(cmd, input_text=None, **k):
        if cmd[:1] == ["nft"]:
            LOADS.append(input_text or "")
            return types.SimpleNamespace(returncode=NFT["rc"], stdout="", stderr="")
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")
    N.run = fake_run
    N._boot_id = lambda: "boot-1"
    REPLY = {"dev_reach": {"ifaces": ["cq"], "users": [[["cq", "10.0.0.2/32"], ["cq", "10.0.0.7/32"]]], "zones": [{"to": ["10.0.0.7"], "users": [0]}]},
             "limits": [["cq", ["10.0.0.3/32"], 5, 5, 0, ""]]}
    def restart():
        N._MOVED.update(rules=None, set=frozenset(), loaded=None); LOADS.clear()
    def holds():
        t = LOADS[-1] if LOADS else ""
        return sorted(a for a in ("10.0.0.2", "10.0.0.3", "10.0.0.7", "10.0.0.8") if '"cq" . ' + a in t)
    def own(**k):
        N._CSQTT_OWNERS.clear(); N._CSQTT_OWNERS["cq"] = {a.replace("_", "."): p for a, p in ((x[1:], y) for x, y in k.items())}
    A = dict(_10_0_0_2="pwA", _10_0_0_3="pwB", _10_0_0_7="pwA", _10_0_0_8="pwA")
    restart(); own(**A)
    N._moved_check()
    check("the first pass clears what an earlier program left", len(LOADS) == 1 and LOADS[0].endswith("delete table inet swg_moved\n"), LOADS)
    N._moved_rules(REPLY); LOADS.clear(); N._moved_check()
    check("nobody moved: nothing loaded", LOADS == [], LOADS)
    check("who the rules were written for is on disk, for its owner alone", os.stat(N.MOVED_FILE).st_mode & 0o777 == 0o600, oct(os.stat(N.MOVED_FILE).st_mode))
    own(**dict(A, _10_0_0_7="pwNew")); N._moved_check()
    check("given to another key: no traffic, both ways", holds() == ["10.0.0.7"] and "iifname . ip saddr @gone counter drop" in LOADS[-1]
          and "oifname . ip daddr @gone counter drop" in LOADS[-1], LOADS)
    N._moved_check()
    check("…held on each pass", len(LOADS) == 2 and holds() == ["10.0.0.7"], LOADS)
    restart(); N._moved_check()
    check("…through a restart of swg-noded with the panel still away", holds() == ["10.0.0.7"], LOADS)
    N._CSQTT_OWNERS["cq"] = None; N._moved_check()
    check("a store that can't be read lets nothing through", holds() == ["10.0.0.7"], LOADS)
    own(**A); N._moved_check()
    check("back with its key: let through", holds() == [] and N._MOVED["set"] == frozenset(), LOADS)
    own(**{k: v for k, v in A.items() if k != "_10_0_0_7"}); N._moved_check()
    check("taken back and nobody's yet: held already", holds() == ["10.0.0.7"], LOADS)
    own(**A); N._moved_check(); LOADS.clear()
    N._CSQTT_OWNERS["cq"] = None; N._moved_check()
    check("…and an unread store holds nothing back", LOADS == [], LOADS)
    own(**dict(A, _10_0_0_8="pwNew")); N._moved_check()
    check("an address no rule names is never held", LOADS == [], LOADS)
    own(**dict(A, _10_0_0_7="pwNew")); N._moved_check()
    N._moved_rules({"dev_reach": {"users": [[["cq", "10.0.0.2/32"]]]}})
    check("the panel's next answer lets it through", holds() == [] and N._MOVED["rules"] == {("cq", "10.0.0.2"): "pwA"}, (LOADS, N._MOVED))
    N._moved_rules(REPLY); restart(); N._boot_id = lambda: "boot-2"; own(**A); N._moved_check()
    check("after a reboot the old rules are gone, and so are their holders, on disk too", holds() == [] and N._MOVED["rules"] == {} and not os.path.exists(N.MOVED_FILE), N._MOVED)
    N._moved_rules(REPLY); LOADS.clear(); N._moved_rules({})
    check("no rule names an address: no file, nothing loaded", not os.path.exists(N.MOVED_FILE) and LOADS == [])
    NFT["rc"] = 1; restart(); N._moved_check(); N._moved_check()
    check("a node with no nft is asked once", len(LOADS) == 1, LOADS)
    real = N._moved_text({("cq", "10.0.0.7"), ("csqtt12", "10.0.0.8")})
    pre = [] if os.geteuid() == 0 else ["sudo", "-n"]           # the kernel's own word, in a namespace of its own: a fake nft takes any text
    try:
        k = subprocess.run(pre + ["unshare", "--net", "sh", "-c", "cat > /dev/null; true"], input="", capture_output=True, text=True, timeout=30)
        k = k.returncode == 0 and subprocess.run(pre + ["unshare", "--net", "sh", "-c", 't=$(cat); printf "%s\n" "$t" | nft -f - && printf "%s\n" "$t" | nft -f - '
                                                        '&& nft list table inet swg_moved && printf "%s\n" "$1" | nft -f - && nft list tables', "sh", N._moved_text(())],
                                                 input=real, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        k = None
    if not k:
        print("  SKIP the real nft takes the table  — no root, no sudo -n, or no unshare here")
    else:
        flat = " ".join(k.stdout.split())
        check("the real nft takes the table, twice, and its removal", k.returncode == 0 and '"cq" . 10.0.0.7' in flat and '"csqtt12" . 10.0.0.8' in flat
              and flat.count(" drop") == 2 and flat.endswith("}"), (k.stdout, k.stderr))
    i0 = NSRC.index("\ndef main():"); at = lambda s: NSRC.find(s, i0)
    check("checked before the panel is asked; the holders taken after the limits, and only once device access and the guarded networks were written",
          0 < at("snap = build_snapshot(") < at("                _moved_check()") < at("_sync_post(url") < at("if not (_dar[\"errors\"] or _shr[\"errors\"]):")
          < at("_moved_wire = reply") < at("_ensure_limits(node_cfg, _lim_wire") < at("_moved_rules(_moved_wire)"))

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
    check("…its server's number, which is never shipped raw", s1["passwords"][PW].get("device_limit") == 5 and "csqtt_devices" not in s1, s1)
    code, r = req("/api/peers/update", {"peer_id": PID, "csqtt_streams": 20, "csqtt_devices": 2})
    e = sync("new")["csqtt1"]["passwords"][PW]
    check("…its own", code == 200 and (e.get("device_limit"), e.get("workers")) == (2, 20), (code, r, e))
    o = sync("old")["csqtt2"]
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
    sync("new", flag=False)
    code5, r5 = S("new", "csqtt1", title="t", strict_apps=True); code6, _ = S("new", "csqtt1", strict_apps=False)
    rec = nodes()["new"]["csqtt"]["csqtt1"]
    check("no text; one already on saves whatever the node says; OFF always, and absent", (code4, code5, code6) == (400, 200, 200) and "strict_apps" not in rec and rec.get("bind_devices") is True, (code4, code5, code6, rec))
    sync("new")
    code, sr = req("/api/state")
    cfg = next(n for n in sr["data"]["nodes"] if n["id"] == "new")["csqtt_cfg"]["csqtt1"] if code == 200 else {}
    check("/api/state carries the server's settings", cfg.get("bind_devices") is True and "strict_apps" not in cfg, cfg)
    can = {"csqtt_owner": 1, "csqtt": [{"iface": "c1", "line": "2.5", "version": "2.6.1"}]}
    pr = {"a": {}, "b": {"failover_of": "a"}}
    W = lambda sb: P._csqtt_owner_why(pr, {"a": can, "b": sb}, "a", "c1")
    check("a failover pair: both, or neither", W(can) is None and W({}) and W(dict(can, csqtt_owner=0)) and W(dict(can, csqtt=[dict(can["csqtt"][0], version="2.6.0")])), W({}))
    check("the failover copy follows the three", {"csqtt_devices", "strict_apps", "bind_devices"} <= set(P.FO_CSQTT_FOLLOW))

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
    lim = P.limits_for_node(ros, "n", {}, sn)
    check("one limit over both, not one each", len(lim) == 1 and lim[0][1] == ["10.9.0.2/32", "10.9.0.7/32"], lim)
    dr = P.dev_reach_for_node(ros, {"csqtt": {"c1": {"reach": "user"}}}, "n", sn, {})
    pz = next((z for z in dr["zones"] if "10.9.0.4" in z["to"]), {})
    mine = [s for u in pz.get("users") or [] for s in dr["users"][u]]
    check("a private device lets in both addresses of its owner's phone, nobody else's, and none it was not told of",
          ["c1", "10.9.0.7/32"] in mine and ["c1", "10.9.0.3/32"] not in mine and "10.9.0.8" not in json.dumps(dr), dr)

    section("[8] take-over")
    inst = {}
    P._csqtt_keep_store(inst, {"strict_apps": True, "bind_devices": True, "devices": 7})
    same = {}; P._csqtt_keep_store(same, {"devices": 3})
    check("the switches and the server's number; 3 is absent", inst == {"strict_apps": True, "bind_devices": True, "csqtt_devices": 7} and same == {}, (inst, same))
    users, ok, meta = N._csqtt_db_users(store("s8", [{"password": "pwA", "ip": "10.0.0.2", "workers": 12, "device_limit": 4}, {"password": "pwB", "ip": "10.0.0.3"}],
                                              [("strict_apps", "1"), ("device_limit", "7")]))
    ks = N._csqtt_kept_settings(meta)
    check("the node hands up each key's own limits, and the server's settings", ok and (users["pwA"].get("streams"), users["pwA"].get("devices")) == (12, 4)
          and not ({"streams", "devices"} & set(users["pwB"])) and (ks.get("strict_apps"), ks.get("devices")) == (True, 7), (users, ks))
    u0, ok0, _m = N._csqtt_db_users(store("s80", [{"password": "pwA", "ip": "10.0.0.2"}], owner=False))
    check("…a 2.6.0 server's keys as before", ok0 and set(u0["pwA"]) == {"vk_hash", "expires_at", "is_deactivated", "comment"}, u0)
    adopted = {"passwords": {}, "adopt_users": users}; N._csqtt_serve_adopted(adopted)
    check("…and serves them with those limits meanwhile", (adopted["passwords"]["pwA"].get("workers"), adopted["passwords"]["pwA"].get("device_limit")) == (12, 4), adopted)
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
