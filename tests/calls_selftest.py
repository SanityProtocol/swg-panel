"""Self-test — card calls (1.8.13 card 2, docs/CALLS-PLAN.md): VK hashes back in every csqtt link, VK Teams and Dion links in the
pool and a user's links, each carried only to the apps that read it, and a csqtt 2.6 server's own VK / Dion sign-in relayed once
from the panel. The panel over HTTP (a throwaway one), its functions and swg-noded in-process, the link builders in node.

  [1] kind       _call_kind: VK (a bare hash its link), VK Teams and Dion by our app's own rule (host in any case, nothing
                 after the code), anything else "" — the twin vectors are tests/cross_language_twins_selftest.py [7]
  [2] user       the users door takes all three kinds and refuses anything else; `vk_link` is the first VK link; a list keeps
                 16 of EACH kind (was 16 in all)
  [3] pool       the pool door takes all three kinds; each entry reads its `kind`; a new user gets N of EACH kind the pool
                 holds (the operator, 2026-12-16), fewer where it has fewer; a dead link is replaced by one of its kind;
                 «Add from pool» gives one, of the kind the user holds fewest of
  [4] check      the alive check asks VK Teams and Dion about their own links and never VK: a run skips a VK row, a row's Check
                 answers "unknown" for one without asking (the operator, 1.8.14)
  [5] records    the servers' records (csqtt, WDTT, the one hash) read VK links only — a Teams code is no VK hash
  [6] doors      a device's own vk_hash (API doors) refuses a Teams / Dion link
  [7] gives      a csqtt 2.6 server's sign-in: taken by shape, held in memory only (never nodes.json, never /api/state),
                 carried in the node's reply until the store reports its id taken, then dropped; a remove the same way; a
                 server before 2.6 refuses (needs_26); a failover copy never gets its primary's
  [8] noded      desired.json carries `prov` only when Dion and a sign-in only while relayed; the record never keeps one;
                 desired.json is written 0600; the store's rows (room, provider, account state) read with no secret
  [9] links      csqttArtifact: hashes back for every csqtt app (≥ 16, ≤ 6), our app's link alone carries calls / teams /
                 dion / prov (the server's own first), MCRF warns with no VK link; the iPhone takes Teams links first;
                 FreeTurn one Teams link alone; the free-turn CLI -provider workspace; WDTT VK only
  [10] sub       swg-sub hands the sub page a csqtt 2.6 server's way, links, room and provider (no secret)
  [11] make      a Dion room (and a VK link: only of a server that says it makes them) asked of a csqtt 2.6.1 server with an account (1.8.14 card 23): the wish rides the reply until the store
                 answers its id, the room goes to the pool or to the user it was asked for, a refusal is said; an older node, a
                 server without an account or build, a full user are refused before anything is asked; a wish nobody takes ends

Run: python3 tests/calls_selftest.py              (0 = pass)
     --perturb <name>   plant one defect (PLANTS) → its section must go RED; --perturb all runs each in turn.
"""
import importlib.machinery, importlib.util, json, os, shutil, sqlite3, subprocess, sys, tempfile, time, threading
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FILES = {"panel": os.path.join(ROOT, "swg-panel-server"), "noded": os.path.join(ROOT, "swg-noded"),
         "js": os.path.join(ROOT, "turn-artifacts.js"), "sub": os.path.join(ROOT, "swg-sub")}

# name: (section that must go red, file, anchor, replacement)
PLANTS = {
    "kind-teams": ("[1]", "panel", '    if _TEAMS_CALL_RE.match(low):\n        return "teams"', '    if False:\n        return "teams"'),
    "primary-any": ("[2]", "panel", '    return next((x for x in (links or []) if _is_vk_link(x)), "")', '    return next(iter(links or []), "")'),
    "canon-off": ("[3]", "panel", "        return m.group(1).lower() + m.group(2) if m else s\n    return s\n\n\ndef _vk_fallback",
                  "        return s\n    return s\n\n\ndef _vk_fallback"),
    "cap-total": ("[2]", "panel", "        if per[k] <= VK_POOL_PER_USER_MAX:", "        if len(capped) < VK_POOL_PER_USER_MAX:"),
    "pick-blind": ("[3]", "panel", "    for kind in CALL_KINDS:\n        got = 0", "    for kind in (None,):\n        got = 0"),
    "repl-blind": ("[3]", "panel", 'kind=(e or {}).get("kind") or _call_kind(old_url) or None)', "kind=None)"),
    "add-blind": ("[3]", "panel", "        e = _vk_pool_pick(ps, exclude_urls=links, counts=counts, kind=k)",
                  "        e = _vk_pool_pick(ps, exclude_urls=links, counts=counts, kind=None)"),
    "add-kindless": ("[3]", "panel", "    return sorted(CALL_KINDS, key=lambda k: (have.count(k), CALL_KINDS.index(k)))",
                     "    return [min(CALL_KINDS, key=lambda k: (have.count(k), CALL_KINDS.index(k)))]"),
    "check-vk": ("[4]", "panel", '    if kind not in CALL_CHECK_KINDS:\n        return "unknown"', '    if False:\n        return "unknown"'),
    "run-vk": ("[4]", "panel", 'CALL_CHECK_KINDS = ("teams", "dion")', 'CALL_CHECK_KINDS = ("teams", "dion", "vk")'),
    "vkonly-off": ("[5]", "panel", '    return [x for x in (links or []) if _is_vk_link(x)]', '    return [x for x in (links or []) if isinstance(x, str)]'),
    "isvk-loose": ("[1]", "panel", "    return isinstance(s, str) and _VK_CALL_RE.match(_vk_link_norm(s)) is not None",
                   "    return isinstance(s, str) and bool(s)"),
    "door-hash": ("[6]", "panel", '"at least one csqtt target is required", "code": "bad_request"}\n        title = strip_ctrl(body.get("title", ""))\n'
                  '        _vkin = body.get("vk_hash") or body.get("vk_link") or ""\n        if _vkin and isinstance(_vkin, str) and _call_kind(_vkin) in ("teams", "dion"):',
                  '"at least one csqtt target is required", "code": "bad_request"}\n        title = strip_ctrl(body.get("title", ""))\n'
                  '        _vkin = body.get("vk_hash") or body.get("vk_link") or ""\n        if False:'),
    "door-hash-wdtt": ("[6]", "panel", '"at least one WDTT target is required", "code": "bad_request"}\n        title = strip_ctrl(body.get("title", ""))\n'
                       '        _vkin = body.get("vk_hash") or body.get("vk_link") or ""\n        if _vkin and isinstance(_vkin, str) and _call_kind(_vkin) in ("teams", "dion"):',
                       '"at least one WDTT target is required", "code": "bad_request"}\n        title = strip_ctrl(body.get("title", ""))\n'
                       '        _vkin = body.get("vk_hash") or body.get("vk_link") or ""\n        if False:'),
    "give-kept": ("[7]", "panel", "                _CSQTT_GIVES.pop((node_id, iface, kind), None)\n                _invalidate_state_cache()          # the sheet's",
                  "                pass\n                _invalidate_state_cache()          # the sheet's"),
    "give-unsent": ("[7]", "panel", "            merged.update(_csqtt_gives_for(node_id, iface, _csqtt_row(snap, iface), inst))", "            pass"),
    "give-fo": ("[7]", "panel", "            merged.update(_csqtt_gives_for(node_id, iface, _csqtt_row(snap, iface), inst))",
                "            merged.update(_csqtt_gives_for(_hid, iface, _csqtt_row(snap, iface), inst))"),
    "give-oldnode": ("[7]", "panel", '        if (snap or {}).get("csqtt_gives"):              # card calls', "        if True:              # card calls"),
    "give-text": ("[7]", "panel", "    if any(body.get(k) is not None and not isinstance(body.get(k), str) for k in (\"cookies\", \"token\")):",
                  "    if False:"),
    "vklink-raw": ("[2]", "panel", '        vk = _call_link_canon(fields.get("vk_link"))[:512]           # …in the list',
                   '        vk = _vk_link_norm(fields.get("vk_link"))[:512]           # …in the list'),
    "js-wdtt-own": ("[9]", "js", '    [own].concat(vkList.map(stripVkUrl)).forEach(function (h) {',
                    '    (vkList.length ? [] : [own]).concat(vkList.map(stripVkUrl)).forEach(function (h) {'),
    "js-wdtt-bad": ("[9]", "js", 'return h.length < 16 || /[\\s,]/.test(h) ? "" : h; }', 'return h; }'),
    "give-unrep": ("[7]", "panel", "    if _csqtt_line_of(inst) == CSQTT_GUARD_LINE and not row:", "    if False:"),
    "give-keepdel": ("[7]", "panel", "            _csqtt_gives_drop(nid, iface)          # card calls", "            pass          # card calls"),
    "hash-rule": ("[5]", "panel", "        if not h or not _VK_HASH_RE.fullmatch(h) or h in out:",
                  "        if not h or len(h) < _CSQTT_VK_MINLEN or any(c.isspace() for c in h) or \",\" in h or h in out:"),
    "fb-raw": ("[5]", "panel", "    return h or _wdtt_vk_hash(_vk_primary([_vk_fallback(fallback_vk)]))", "    return h or _wdtt_vk_hash(_vk_primary([fallback_vk or \"\"]))"),
    "pw-only": ("[8]", "noded", '    return have == json.loads(body)["passwords"]', "    return False"),
    "pass-old": ("[8]", "noded", "_csqtt_desired_changed(iface, _body) and _csqtt_desired_ok(iface, _body, _pw_seen)",
                 "_pw_seen and _csqtt_desired_changed(iface, _body)"),
    "js-cli-warn": ("[9]", "js", 'vkMissing: a === "samosvalishe" ? callMissing : vkMissing }', "vkMissing: vkMissing }"),
    "give-shape": ("[7]", "panel", '    if "vc-refresh-token=" in low and (', '    if True or ('),
    "give-26": ("[7]", "panel", "    if _csqtt_line_of(inst) != CSQTT_GUARD_LINE or not _csqtt_bound(row.get(\"version\")):", "    if False:"),
    "record-keeps": ("[8]", "noded", "    insts = {k: ({kk: vv for kk, vv in v.items() if kk not in _CSQTT_GIVES} if isinstance(v, dict) else v)",
                     "    insts = {k: (v if isinstance(v, dict) else v)"),
    "mode-0644": ("[8]", "noded", "        os.fchmod(f.fileno(), 0o600)   # a file that already existed", "        os.fchmod(f.fileno(), 0o644)   # a file that already existed"),
    "prov-always": ("[8]", "noded", '        if inst.get("prov") == "dion":\n            body["prov"] = "dion"', '        body["prov"] = inst.get("prov") or "vk"'),
    "room-raw": ("[8]", "noded", '        out["dion_room"] = "https://dion.vc/event/" + str(rows["dion_room"])', '        out["dion_room"] = str(rows["dion_room"])'),
    "js-nohashes": ("[9]", "js", '    var p25 = pBase + (hs.length ? "&hashes="', '    var p25 = pBase + (false ? "&hashes="'),
    "js-ours-all": ("[9]", "js", "    var ours = cid === CSQTT_OWN_APP && line === CSQTT_OWN_LINE;", "    var ours = true;"),
    "js-ios-order": ("[9]", "js", 'teams.concat(hs.map(function (h) { return "https://vk.ru/call/join/" + h; }))',
                     'hs.map(function (h) { return "https://vk.ru/call/join/" + h; }).concat(teams)'),
    "js-srv-always": ("[9]", "js", "    var teams = both(srvOn ? c.srv_teams : null, \"teams\"), dion = both(srvOn ? c.srv_dion : null, \"dion\");",
                      "    var teams = both(c.srv_teams, \"teams\"), dion = both(c.srv_dion, \"dion\");"),
    "js-prov-server": ("[9]", "js", '      var prov = calls === "server" ? "" : String(c.prov || "");', '      var prov = String(c.prov || "");'),
    "js-freeturn": ("[9]", "js", "      var ftLinks = teamsList.length ? teamsList.slice(0, 1) : vkList;", "      var ftLinks = vkList.length ? vkList : teamsList;"),
    "js-wdtt-kind": ("[9]", "js", '    var vkList = linksOf(w.vk_links, "vk"), teamsList = linksOf(w.vk_links, "teams");',
                     '    var vkList = linksOf(w.vk_links, "vk").concat(linksOf(w.vk_links, "teams")), teamsList = linksOf(w.vk_links, "teams");'),
    "sub-store": ("[10]", "sub", '                        "tstore": _running_store(snap),', '                        "tstore": {},'),
    "make-restoring": ("[11]", "panel", "        no = _restore_going()                 # said yes", "        no = None                 # said yes"),
    "make-oldnode": ("[11]", "panel", '    if _csqtt_gives_ver(snap) < 2:\n        return "node_update"', '    if False:\n        return "node_update"'),
    "make-anyid": ("[11]", "panel", 'got.get("id") != w["id"] or not', 'False or not'),
    "make-stopped": ("[11]", "panel", ' and _keyless_runs(row) else "offline"', ' else "offline"'),
    "make-forever": ("[11]", "panel", '        if w and _call_wish_state(w) == "making":\n            return {"make_link"', '        if w:\n            return {"make_link"'),
    "make-stuck": ("[11]", "panel", '    return w.get("err") or (', '    return {"wait": "making"}.get(w.get("err"), w.get("err")) or ('),   # Dion's «wait» read as «still being made»
    "make-user-pool": ("[11]", "panel", 'err = "" if _call_link_add(deps, url, w["uid"]) else "no_user"', 'err = "" if _call_link_add(deps, url, "") else "no_user"'),
    "make-full": ("[11]", "panel", "    if sum(_call_kind(x) == kind for x in links) >= VK_POOL_PER_USER_MAX:", "    if False:"),
    "make-norev": ("[11]", "panel", '"dead": False, "added": int(time.time())}]\n        ps["vk_pool_rev"] = int(ps.get("vk_pool_rev") or 0) + 1', '"dead": False, "added": int(time.time())}]'),
    "make-record": ("[11]", "noded", '_CSQTT_GIVES = ("vk_account", "dion_account", "make_link")', '_CSQTT_GIVES = ("vk_account", "dion_account")'),
    "make-vk-unsaid": ("[11]", "panel", '    if kind == "vk" and not acct.get(word):', '    if False:'),
    "make-vk-dropped": ("[11]", "noded", '"checked", "captcha",\n                       "makes", "checks")', '"checked", "captcha", "checks")'),
    "make-vk-kind": ("[11]", "panel", '            return {"make_link": {"id": w["id"], "kind": w["kind"]}}', '            return {"make_link": {"id": w["id"], "kind": "dion"}}'),
    "make-vk-other": ("[11]", "panel", '        if _call_kind(url) == w["kind"]:', '        if _call_kind(url) == "dion":'),
    "make-vk-words": ("[11]", "panel", '"kind", "account", "confirm")', '"kind")'),
    "ask-unsaid": ("[11]", "panel", '    if kind == "vk" and not acct.get(word):', '    if kind == "vk" and not acct.get("makes"):'),
    "ask-dropped": ("[11]", "noded", '"makes", "checks")', '"makes")'),
    "ask-nostates": ("[11]", "noded", '("id", "url", "err", "states")', '("id", "url", "err")'),
    "ask-once": ("[11]", "panel", '    dead = [u for u in links if said[u] == "dead"]', '    dead = []'),
    "ask-first": ("[11]", "panel", '        if w and _call_wish_state(w) == "making":\n            return {"make_link"', '        if w and not _CALL_CHECKS and _call_wish_state(w) == "making":\n            return {"make_link"'),
    "ask-again-made": ("[11]", "panel", '        if w and _call_wish_state(w) == "making":\n            return {"make_link"', '        if w and w.get("err") != "account":\n            return {"make_link"'),
    "ask-row-late": ("[11]", "panel", 'key=lambda x: (not x[1]["row"], x[1]["at"])', 'key=lambda x: x[1]["at"]'),
    "ask-one-each": ("[4]", "panel", 'now_url.get(e) == u][:VK_ASK_MANY]', 'now_url.get(e) == u][:1]'),
    "ask-cut": ("[4]", "panel", 'cut if at.get(u, 0) >= asked else "unknown"', '"unknown"'),
    "ask-nolinks": ("[11]", "noded", 'if isinstance(g.get("links"), list):', 'if False:'),
    "ask-halfchar": ("[11]", "noded", '[u if isinstance(u, str) and _utf8_ok(u) else "" for u in g["links"]]', 'g["links"]'),
    "ask-row-long": ("[11]", "panel", '"SWG_PANEL_VK_ASK_ROW", 55)', '"SWG_PANEL_VK_ASK_ROW", 75)'),
    "ask-cut-again": ("[4]", "panel", '    return {**said, **(_vk_ask(deps, dead, row, end) if dead else {})}',
                      '    return {**said, **({u: v if v in ("alive", "dead") else "unknown" for u, v in _vk_ask(deps, dead, row, end).items()} if dead else {})}'),
    "ask-row-alone": ("[11]", "panel", 'for i, x in _CALL_CHECKS.items() if row and x["row"]', 'for i, x in _CALL_CHECKS.items() if False and x["row"]'),
    "ask-row-late-in": ("[11]", "panel", 'x["srv"] == srv and not x["sent"]', 'x["srv"] == srv'),
    "ask-nocheck": ("[4]", "panel", '    return CALL_CHECK_KINDS + (("vk",) if _vk_checker(deps) else ())', '    return CALL_CHECK_KINDS'),
    "make-unread": ("[11]", "noded", '            out["made_link"] = {', '            _ = {'),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv[:-1] else ""

if MODE == "all":
    bad = []
    for name, (sec, *_r) in PLANTS.items():
        pr = subprocess.run([sys.executable, os.path.abspath(__file__), "--perturb", name], capture_output=True, text=True, timeout=900)
        ok = pr.returncode == 0 and "PERTURB OK" in pr.stdout
        print(("  RED   " if ok else "  MISS  ") + name + " → " + sec + ("" if ok else "  (got: %s)" % pr.stdout[-300:]), flush=True)
        if not ok:
            bad.append(name)
    print("ALL PLANTS RED" if not bad else "PLANTS NOT CAUGHT: " + ", ".join(bad))
    sys.exit(1 if bad else 0)

FAILS, SECTION = [], [""]


def section(s):
    SECTION[0] = s; print(s, flush=True)


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))


TMP = tempfile.mkdtemp(prefix="calls-")


def source(kind):
    src = open(FILES[kind], encoding="utf-8").read()
    if MODE and PLANTS[MODE][1] == kind:
        _s, _k, old, new = PLANTS[MODE]
        assert src.count(old) == 1, "plant anchor for %s matched %d times — this run would measure nothing" % (MODE, src.count(old))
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
SRV = source("panel")
P = load("swgpanel_calls", SRV)
N = load("swgnoded_calls", source("noded"))
N.CSQTT_ROOT = os.path.join(TMP, "csqtt"); N.CSQTT_RECORD = os.path.join(TMP, "csqtt.json")
SUB = load("swgsub_calls", source("sub"))
JS = source("js")

J, TJ, DJ = "https://vk.ru/call/join/", "https://calls.myteam.mail.ru/join/", "https://dion.vc/event/"
VK = [J + c * 20 for c in "ABCDEFGH"]
TE = [TJ + "Team" + c * 16 for c in "abcdef"]
DI = [DJ + "room-" + c for c in "xyz"]

state = os.path.join(TMP, "state"); os.makedirs(state); stats = os.path.join(TMP, "stats"); os.makedirs(stats)
NODES = os.path.join(state, "nodes.json")
json.dump({n: {"id": n, "name": n, "links": {}, "ifaces": {}, **({"wdtt": {"wdtt1": {"listen": "0.0.0.0:56100"}}} if n == "n26" else {})}
           for n in ("n26", "nold")}, open(NODES, "w"))   # n26's WDTT server: [6]'s door twin
open(os.path.join(state, "users.json"), "w").write("{}\n")
fleet = os.path.join(TMP, "fleet.json")
json.dump({"nodes_path": NODES, "roster_path": os.path.join(state, "users.json"), "stats_dir": stats,
           "panel_settings_path": os.path.join(state, "panel-settings.json")}, open(fleet, "w"))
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


def roster():
    return json.load(open(os.path.join(state, "users.json")))


def _gv(nid):
    st_ = req("/api/state")[1]
    return next((x for x in ((st_.get("data") or {}).get("nodes") or []) if x.get("id") == nid), {}).get("csqtt_gives") or {}


try:
    section("[1] kind")
    vec = {VK[0]: "vk", "A" * 20: "vk", "A" * 15: "", J + "abc?x=1": "vk", TE[0]: "teams", TE[0].replace("https://calls", "HTTPS://Calls"): "teams",
           TE[0].replace("/join/", "/JOIN/"): "", TE[0] + "?x=1": "", TJ + "short": "", DI[0]: "dion", DJ + "abc": "",
           "https://example.com/join/" + "a" * 20: "", "": ""}
    got = {k: P._call_kind(k) for k in vec}
    check("VK (a bare hash its link), VK Teams, Dion, by our app's own rule; anything else none", got == vec,
          {k[-30:]: (v, vec[k]) for k, v in got.items() if v != vec[k]})
    odd = [VK[0].upper().replace("HTTPS://", "https://"), J + "abc?x=1\n", " " + VK[1] + " ", "https://m.vk.com/call/join/" + "z" * 20, None, 7]
    check("…and the hash readers' cheap VK test says what the full rule says, on each of them (`_is_vk_link`)",
          all(P._is_vk_link(k) == (P._call_kind(k) == "vk") for k in list(vec) + odd if isinstance(k, str))
          and not P._is_vk_link(None) and not P._is_vk_link(7),
          [k for k in list(vec) + odd if isinstance(k, str) and P._is_vk_link(k) != (P._call_kind(k) == "vk")])

    section("[2] a user's links")
    code, r = req("/api/users/create", {"name": "Alina"})
    uid = (r.get("data") or {}).get("id")
    code, r = req("/api/users/update", {"id": uid, "vk_links": [TE[0], VK[0], DI[0], VK[1]]})
    u = roster()["users"][uid]
    check("the users door takes all three kinds, in the order given", code == 200 and u["vk_links"] == [TE[0], VK[0], DI[0], VK[1]], (code, r, u.get("vk_links")))
    check("…and `vk_link` (the legacy single every single-link reader takes) is the first VK link, not a Teams one", u.get("vk_link") == VK[0], u.get("vk_link"))
    code, r = req("/api/users/update", {"id": uid, "vk_links": [VK[0], "https://example.com/x"]})
    check("…anything that is no call link is refused", code == 400 and roster()["users"][uid]["vk_links"][0] == TE[0], (code, r))
    many = [J + "%020d" % i for i in range(17)] + TE[:2]
    code, r = req("/api/users/update", {"id": uid, "vk_links": many})
    kept = roster()["users"][uid]["vk_links"]
    check("…a list keeps 16 of EACH kind (a new user may get N ≤ 16 of each from the pool)",
          code == 200 and len([x for x in kept if "vk.ru" in x]) == 16 and kept[-2:] == TE[:2], (code, len(kept), kept[-3:]))

    mixed = TE[1].replace("https://calls.myteam", "https://Calls.MyTeam")
    code, r = req("/api/users/update", {"id": uid, "vk_links": [mixed, VK[0]], "vk_link": mixed})
    kept = roster()["users"][uid]["vk_links"]
    nl, _p = P._norm_vk_links({"vk_links": [mixed], "vk_link": mixed}, {})
    check("…a VK Teams link typed with capitals in its host is kept once, in the list's form, sent in both fields as the field's "
          "«Add link» does (verify F28)", code == 200 and kept == [TE[1], VK[0]] and nl == [TE[1]], (code, kept, nl))

    section("[3] the pool")
    code, r = req("/api/vk-pool", {"pool": [{"url": u_} for u_ in VK[2:5] + TE[2:5] + DI[:1]], "rev": 0, "pool_v": 2})
    pool = (r.get("data") or {}).get("pool") or []
    check("the pool door takes VK, VK Teams and Dion links, each read with its kind",
          code == 200 and [e.get("kind") for e in pool] == ["vk"] * 3 + ["teams"] * 3 + ["dion"], (code, r))
    code, r = req("/api/vk-pool", {"pool": pool + [{"url": "https://example.com/" + "x" * 20}], "rev": 1, "pool_v": 2})
    check("…and refuses a link that is no call link", code == 400, (code, r))
    code, r = req("/api/vk-pool", {"pool": pool + [{"url": TE[2].replace("https://calls.myteam", "HTTPS://Calls.MyTeam")}], "rev": 1, "pool_v": 2})
    check("…and one VK Teams call typed again with its host in capitals is the same link: refused as already in the pool",
          code == 400 and "already in the pool" in json.dumps(r), (code, r))
    code, _r = req("/api/vk-pool/per-user", {"n": 2})
    code, r = req("/api/users/create", {"name": "Boris"})
    b = roster()["users"][(r.get("data") or {}).get("id")]
    kinds = [P._call_kind(x) for x in b.get("vk_links") or []]
    check("a new user gets N of EACH kind the pool holds, fewer where it has fewer (N = 2: 2 VK, 2 Teams, the 1 Dion)",
          kinds == ["vk", "vk", "teams", "teams", "dion"] and len(set(b["vk_links"])) == 5 and b.get("vk_link") == b["vk_links"][0], b.get("vk_links"))
    held_t = [x for x in b["vk_links"] if "myteam" in x][0]
    # Gleb holds the pool's one Teams link Boris lacks, and its Dion room: a pick blind to the kind then always finds a VK link held
    # by fewer (Boris's third, by no one) — the two plants below go red every run, not on a tie's coin
    spare_t = [x for x in TE[2:5] if x not in b["vk_links"]][0]
    code, r = req("/api/users/create", {"name": "Gleb"}); gid_ = (r.get("data") or {}).get("id")
    code, r = req("/api/users/update", {"id": gid_, "vk_links": [spare_t, DI[0]]})
    assert code == 200, (code, r)
    ps = json.load(open(os.path.join(state, "panel-settings.json")))
    rev = int(ps.get("vk_pool_rev") or 0)
    pool = [dict(e, dead=(e["url"] == held_t)) for e in (req("/api/vk-pool")[1].get("data") or {}).get("pool") or []]
    code, r = req("/api/vk-pool", {"pool": [{k: v for k, v in e.items() if k in ("id", "url", "dead", "added")} for e in pool], "rev": rev, "pool_v": 2})
    b2 = roster()["users"][b["id"]]
    check("a dead Teams link is replaced by the pool's Teams link left (its holder keeps two of that kind), though a VK link is held by fewer",
          code == 200 and held_t not in b2["vk_links"] and spare_t in b2["vk_links"]
          and [P._call_kind(x) for x in b2["vk_links"]].count("teams") == 2, (code, b2.get("vk_links")))
    code, r = req("/api/users/create", {"name": "Vera"}); vid = (r.get("data") or {}).get("id")
    req("/api/users/update", {"id": vid, "vk_links": [VK[2], VK[3], TE[2]]})
    code, r = req("/api/user/vk-pool-add", {"id": vid})
    added = [x for x in roster()["users"][vid]["vk_links"] if x not in (VK[2], VK[3], TE[2])]
    ps_f8 = {"vk_pool": [{"id": "v5", "url": VK[5], "added": 1}, {"id": "d1", "url": DI[1], "added": 1}, {"id": "d2", "url": DI[2], "added": 1}]}
    got8 = P._vk_pool_add_pick(ps_f8, [VK[0]], {VK[5]: 0, DI[1]: 6, DI[2]: 6}) or {}
    check("…and a kind the pool has none of passes to the next fewest held, not to the least-used of any kind (no Teams: Dion, "
          "though the VK link is used by fewer)", got8.get("url") in (DI[1], DI[2]), got8)
    check("«Add from pool» gives one link, of the kind the user holds fewest of (no Dion yet → Dion, the pool's busiest link)",
          code == 200 and len(added) == 1 and P._call_kind(added[0]) == "dion", (code, r, added))

    section("[4] the alive check")
    asked = []
    P._call_ask = lambda kind, key, fresh=False: asked.append((kind, key)) or "alive"
    out = P._vk_check_one({"panel_settings": {"vk_pool": []}, "roster_path": os.path.join(state, "users.json")},
                          {"id": "v1", "url": VK[0], "dead": False})
    check("a row's Check of a VK link answers «unknown» and asks nothing (1.8.14: VK tells a guest nothing)", out.get("verdict") == "unknown" and not asked, (out, asked))
    ps_run = {"vk_pool": [{"id": "v1", "url": VK[0], "dead": False, "added": 1}, {"id": "t1", "url": TE[0], "dead": False, "added": 1},
                          {"id": "d1", "url": DI[0], "dead": False, "added": 1}], "vk_pool_rev": 1, "vk_check_auto": True}
    deps_run = {"panel_settings": ps_run, "roster_path": os.path.join(TMP, "run-users.json"), "panel_settings_path": os.path.join(TMP, "run-ps.json")}
    open(deps_run["roster_path"], "w").write('{"users": {}, "peers": {}}')
    asked.clear()
    P._vk_check_run(deps_run, True)
    check("a run asks each link's own provider about its code or slug: VK Teams and Dion, never VK",
          asked == [("teams", TE[0].rsplit("/", 1)[-1]), ("dion", DI[0].rsplit("/", 1)[-1])], asked)

    real_ = P._vk_checker
    seven = ["https://vk.ru/call/join/seven-links-%02d-abcdef" % i for i in range(7)]
    def vk_run(states, why=("",), auto=True):
        """A run over seven VK links and one Dion room: `states` = what each wish is answered, `why` how each was cut."""
        said_, on = [], [True]
        def server_():                                    # a csqtt server's half: each wish answered once, in letters
            last = ""
            while on[0]:
                w_ = P._call_wish_for("nA", "csqtt1").get("make_link")
                if w_ and w_["id"] != last:
                    i, last = len(said_), w_["id"]
                    said_.append(len(w_["links"]))
                    a_ = {"id": last, "states": states[i] if i < len(states) else "a" * len(w_["links"]), "err": why[i] if i < len(why) else ""}
                    P._call_wishes_absorb({}, "nA", {"csqtt": [{"iface": "csqtt1", "store": {"made_link": a_}}]})
                time.sleep(0.05)
        P._vk_checker = lambda deps: ("nA", "csqtt1")
        threading.Thread(target=server_, daemon=True).start()
        ps_ = {"vk_pool": [{"id": "s%d" % i, "url": u, "dead": False, "added": 1} for i, u in enumerate(seven)]
               + [{"id": "d1", "url": DI[0], "dead": False, "added": 1}], "vk_pool_rev": 1}
        try:
            P._vk_check_run(dict(deps_run, panel_settings=ps_), True)
        finally:
            P._vk_checker, on[0] = real_, False
        return said_, [e["id"] for e in ps_["vk_pool"] if e.get("dead")], {k: v for k, v in ps_["call_check"].items() if k != "at"}
    r_all, r_dead = vk_run([]), vk_run(["adaaa", "d"])
    check("a run with a csqtt server that can ask: seven VK links in wishes of five and two; a dead one is asked about once more, then marked",
          r_all == ([5, 2], [], {}) and r_dead == ([5, 1, 2], ["s1"], {}), (r_all, r_dead))
    r_rev, r_cut = vk_run(["adaaa", "a"]), vk_run(["aduuu", "d"], ("wait",))
    check("…alive the second time: not marked; cut short by VK: what it said counts, its part ends there and the next run goes on from there",
          r_rev == ([5, 1, 2], [], {}) and r_cut == ([5, 1], ["s1"], {"stop": {"vk": "limited"}, "next": {"vk": "s2"}}), (r_rev, r_cut))
    r_late = vk_run(["adaaa", ""], ("", "wait")), vk_run([""], ("account",))
    check("…cut short while a dead one was asked about again: that one is not marked and the next run starts at it; no answer from the account ends VK's part",
          r_late == (([5, 1], [], {"stop": {"vk": "limited"}, "next": {"vk": "s1"}}), ([5], [], {"stop": {"vk": "failed"}, "next": {"vk": "s0"}})), r_late)
    r_most = vk_run(["ddddd", "ddddd"])
    check("…most of them dead at once: none is marked", r_most[1] == [] and r_most[2].get("stop") == {"vk": "suspect"}, r_most)

    section("[5] the servers' records")
    pr_, ur_ = {"vk_hash": ""}, {"vk_links": [TE[0], VK[0], DI[0]], "vk_link": TE[0]}
    check("csqtt's record: the VK hashes only", P._csqtt_vk_hashes(pr_, ur_) == VK[0].rsplit("/", 1)[-1], P._csqtt_vk_hashes(pr_, ur_))
    check("WDTT's record: the VK hashes only", P._wdtt_vk_hashes(pr_, ur_) == VK[0].rsplit("/", 1)[-1], P._wdtt_vk_hashes(pr_, ur_))
    check("the one hash a server is told: the first VK link's, even where an older `vk_link` is a Teams one",
          P._peer_vk_hash(pr_, ur_) == VK[0].rsplit("/", 1)[-1], P._peer_vk_hash(pr_, ur_))
    odd_ = P._csqtt_vk_hashes({"vk_hash": "https://vk.com/call/join/AbCdEfGhIjKlMnOpQr#x"}, {"vk_links": [VK[1]]})
    check("…csqtt's record keeps the link's hash form only (A–Z a–z 0–9 _ -, 16+), as the csqtt:// link does (review F17)",
          odd_ == VK[1].rsplit("/", 1)[-1], odd_)
    fb_ = "vk.com/call/join/" + "Z" * 20
    tonly = {"vk_links": [TE[0], DI[0]], "vk_link": ""}
    check("a fallback stored without https:// still serves a user with no VK link — a Teams-only one too (review F3/F4)",
          P._peer_vk_hash({}, tonly, fb_) == "Z" * 20 and P._csqtt_vk_hashes({}, tonly, "http://vk.com/call/join/" + "Y" * 20) == "Y" * 20,
          (P._peer_vk_hash({}, tonly, fb_), P._csqtt_vk_hashes({}, tonly, "http://vk.com/call/join/" + "Y" * 20)))

    section("[6] a device's own hash")
    TOK = {n: req("/api/nodes/rotate", {"id": n})[1]["data"]["token"] for n in ("n26", "nold")}
    VER = {"n26": "2.6.0", "nold": "2.5.3"}
    STORE = {}
    OLDNODE = [False]                    # a node whose swg-noded predates card calls: no `csqtt_gives` in its snapshot
    ACTIVE = ["active"]
    GIVES = [1]                          # …and what a newer one hands on: 2 = a wish for a link too (card 23)

    def snap(nid):
        nd = json.load(open(NODES))[nid]
        return {"hostname": nid, "generated_at": int(time.time()), "noded_version": "t", "interfaces": {}, "csqtt_lines": ["2.1", "2.5", "mrtt"],
                "csqtt_switches": 1, "node_ips": ["203.0.113.7"], **({} if OLDNODE[0] else {"csqtt_gives": GIVES[0]}),
                "csqtt": [{"iface": i, "kind": "csqtt", "fork": "csqtt", "active": ACTIVE[0], "max_passwords": 500, "params": "",
                           "listen": r_.get("listen"), "tun_addr": r_.get("tun_addr"),
                           "line": r_.get("line") or "2.1", "version": VER[nid], **({"store": STORE[(nid, i)]} if (nid, i) in STORE else {})}
                          for i, r_ in (nd.get("csqtt") or {}).items()]}

    def sync(nid):
        code, r = req("/api/node/sync", {"snapshot": snap(nid)}, TOK[nid])
        assert code == 200, (code, r)
        return r.get("csqtt") or {}

    for n in TOK:
        sync(n)
    base = {"tun_addr": "10.66.80.1/24", "listen": "0.0.0.0:46200", "max_passwords": 500, "stopped": False, "fork": "csqtt", "line": "2.5"}
    for n, port, net in (("n26", 46200, 80), ("nold", 46201, 81)):
        code, r = req("/api/csqtt/set", dict(base, node=n, iface="csqtt1", listen="0.0.0.0:%d" % port, tun_addr="10.66.%d.1/24" % net))
        assert code == 200, (n, code, r)
        sync(n)
    code, r = req("/api/csqtt-peer/create", {"targets": [{"node": "n26", "iface": "csqtt1"}], "vk_link": TE[0]})
    code2, r2 = req("/api/csqtt-peer/create", {"targets": [{"node": "n26", "iface": "csqtt1"}], "vk_link": VK[0]})
    refused = lambda c_, r_: c_ == 400 and str(r_.get("error") or "").startswith("vk_hash must be a VK call link")
    check("a device's own vk_hash refuses a VK Teams link (it is a VK hash); a VK link is taken", refused(code, r) and code2 == 200, (code, r, code2, r2))
    code3, r3 = req("/api/wdtt-peer/create", {"targets": [{"node": "n26", "iface": "wdtt1"}], "vk_link": DI[0]})
    check("…and a WDTT device's refuses a Dion link the same way", refused(code3, r3), (code3, r3))

    section("[7] the server's sign-in, relayed once")
    COOK = "remixsid=SECRETsid0123; p=SECRETp456"
    code, r = req("/api/csqtt/account", {"node": "n26", "iface": "csqtt1", "kind": "vk", "cookies": COOK})
    check("a csqtt 2.6 server takes a VK sign-in: held to relay", code == 200 and (r.get("data") or {}).get("pending") == "vk", (code, r))
    code_o, r_o = req("/api/csqtt/account", {"node": "nold", "iface": "csqtt1", "kind": "vk", "cookies": COOK})
    code_b, r_b = req("/api/csqtt/account", {"node": "n26", "iface": "csqtt1", "kind": "dion", "cookies": "vc-access-token=x"})
    code_j, r_j = req("/api/csqtt/account", {"node": "n26", "iface": "csqtt1", "kind": "vk", "token": "not-a-token"})
    check("…a server before 2.6 refuses (needs_26); a Dion paste with no refresh cookie and a VK token of another shape are refused",
          code_o == 409 and r_o.get("code") == "needs_26" and code_b == 400 and code_j == 400, (code_o, r_o, code_b, r_b, code_j, r_j))
    st = req("/api/state")[1]
    nst = next((x for x in ((st.get("data") or {}).get("nodes") or []) if x.get("id") == "n26"), {})
    check("…/api/state says it is on its way, and carries no secret", (nst.get("csqtt_gives") or {}).get("csqtt1") == ["vk"]
          and "SECRET" not in json.dumps(st), nst.get("csqtt_gives"))
    check("…nothing on disk holds it (nodes.json, the roster, the settings)",
          all("SECRET" not in open(os.path.join(dp_, f), errors="replace").read() for dp_, _d, fs in os.walk(state) for f in fs), os.listdir(state))
    rep = sync("n26").get("csqtt1") or {}
    gid = (rep.get("vk_account") or {}).get("id")
    check("…the node's reply carries it — id and cookies — for the server", (rep.get("vk_account") or {}).get("cookies") == COOK and gid, rep.get("vk_account"))
    rep = sync("n26").get("csqtt1") or {}
    check("…again on the next sync while the server has not reported it", (rep.get("vk_account") or {}).get("id") == gid, rep.get("vk_account"))
    STORE[("n26", "csqtt1")] = {"vk_account": {"state": "ok", "user_id": "81234567", "given": gid}}
    rep = sync("n26").get("csqtt1") or {}
    check("…the sync whose store reports its id taken drops it: no more in the reply, not «on its way»",
          "vk_account" not in rep and not ((next((x for x in ((req("/api/state")[1].get("data") or {}).get("nodes") or []) if x.get("id") == "n26"), {})
                                            .get("csqtt_gives") or {}).get("csqtt1")), rep)
    code, r = req("/api/csqtt/account", {"node": "n26", "iface": "csqtt1", "kind": "vk", "remove": True})
    rep = sync("n26").get("csqtt1") or {}
    check("…a remove rides the same way, an id and `remove`", code == 200 and (rep.get("vk_account") or {}).get("remove") is True
          and "cookies" not in (rep.get("vk_account") or {}), rep.get("vk_account"))
    OLDNODE[0] = True
    sync("n26")
    code_o2, r_o2 = req("/api/csqtt/account", {"node": "n26", "iface": "csqtt1", "kind": "dion", "cookies": "vc-authentication-token=a; vc-refresh-token=b"})
    rep_o = sync("n26").get("csqtt1") or {}
    OLDNODE[0] = False
    sync("n26")
    check("…a node whose swg-noded predates this is refused (409 node_update) and its reply carries none — an old noded would keep "
          "the sign-in in its record (review F9)", code_o2 == 409 and r_o2.get("code") == "node_update" and "vk_account" not in rep_o
          and "dion_account" not in rep_o, (code_o2, r_o2, rep_o))
    code, r = req("/api/csqtt/account", {"node": "n26", "iface": "csqtt1", "kind": "vk", "cookies": ["remixsid=abc"]})
    check("…a sign-in that is not text (a list) is refused at once, not relayed as its repr (review F18)",
          code == 400 and r.get("field") == "cookies", (code, r))
    code, r = req("/api/csqtt/account", {"node": "n26", "iface": "csqtt1", "kind": "vk", "token": "vk1.a.short"})
    check("…a refused sign-in names the field it came in (verify F36)", code == 400 and r.get("field") == "token", (code, r))
    code, r = req("/api/csqtt/set", dict(base, node="n26", iface="csqtt2", listen="0.0.0.0:46210", tun_addr="10.66.82.1/24"))
    code_u, r_u = req("/api/csqtt/account", {"node": "n26", "iface": "csqtt2", "kind": "vk", "cookies": "remixsid=a"})
    check("…a server the node has not reported yet answers 409 not_reported (wait), not needs_26 (review F11)",
          code == 200 and code_u == 409 and r_u.get("code") == "not_reported", (code, r, code_u, r_u))
    sync("n26")
    code_g, r_g = req("/api/csqtt/account", {"node": "n26", "iface": "csqtt2", "kind": "vk", "cookies": "remixsid=a"})
    req("/api/csqtt/delete", {"node": "n26", "iface": "csqtt2"})
    req("/api/csqtt/set", dict(base, node="n26", iface="csqtt2", listen="0.0.0.0:46210", tun_addr="10.66.82.1/24"))
    rep2 = sync("n26").get("csqtt2") or {}
    check("…a server deleted while a sign-in waits for it: forgotten — the next one made under its name is never handed it (review F5)",
          code_g == 200 and "vk_account" not in rep2 and not (_gv("n26").get("csqtt2")), (code_g, r_g, rep2))
    P._CSQTT_GIVES[("nA", "csqtt1", "dion")] = {"id": "x", "cookies": "c"}
    # the reply itself (review F21): B serves A's users (rid = A) and must not get A's sign-in — the merge reads node_id
    fo_inst = {"line": "2.5", "listen": "0.0.0.0:46300", "tun_addr": "10.66.90.1/24", "max_passwords": 500}
    fo_nodes = {"nA": {"id": "nA", "csqtt": {"csqtt1": dict(fo_inst)}}, "nB": {"id": "nB", "failover_of": "nA", "csqtt": {"csqtt1": dict(fo_inst)}}}
    fo_snap = {"csqtt": [{"iface": "csqtt1", "line": "2.5", "version": "2.6.0"}], "csqtt_lines": ["2.1", "2.5", "mrtt"], "csqtt_switches": 1, "csqtt_gives": 1}
    try:
        repB = (P._csqtt_reply({"users": {}, "peers": {}}, fo_nodes, "nB", "", fo_snap, "nA", {"nA": fo_snap, "nB": fo_snap}) or {}).get("csqtt1") or {}
        repA = (P._csqtt_reply({"users": {}, "peers": {}}, fo_nodes, "nA", "", fo_snap, None, {"nA": fo_snap, "nB": fo_snap}) or {}).get("csqtt1") or {}
    except Exception as e_:
        repB, repA = {"error": repr(e_)}, {}
    check("…keyed by the node that runs the server: a failover copy's reply (it serves its primary's users) never carries its "
          "primary's sign-in; the primary's does", "dion_account" not in repB and "error" not in repB and "dion_account" in repA, (repB, repA))
    P._CSQTT_GIVES.pop(("nA", "csqtt1", "dion"), None)
    gc = P._csqtt_give_check
    check("…a Dion paste under either name of its access cookie (vc-authentication-token now, vc-access-token before) is taken; "
          "a VK Cookie header pasted with its «Cookie:» name loses it",
          (gc("dion", {"cookies": "vc-authentication-token=a; vc-refresh-token=b"})[0] or {}).get("cookies") == "vc-authentication-token=a; vc-refresh-token=b"
          and (gc("dion", {"cookies": "vc-access-token=a; vc-refresh-token=b"})[0] or {}).get("cookies") == "vc-access-token=a; vc-refresh-token=b"
          and (gc("vk", {"cookies": "Cookie: remixstid=1; remixnsid=2"})[0] or {}).get("cookies") == "remixstid=1; remixnsid=2",
          [gc("dion", {"cookies": "vc-authentication-token=a; vc-refresh-token=b"}), gc("vk", {"cookies": "Cookie: remixstid=1; remixnsid=2"})])

    section("[8] the node")
    d9 = N._csqtt_dir("csqtt9"); os.makedirs(d9, exist_ok=True)
    i9 = {"iface": "csqtt9", "line": "2.5", "passwords": {}}
    open(d9 + "/desired.json", "w").write(N._csqtt_desired_body(i9))
    b9 = N._csqtt_desired_body(dict(i9, prov="dion", dion_account={"id": "g9", "cookies": "c"}))
    ok_empty = N._csqtt_desired_ok("csqtt9", b9, False)
    open(d9 + "/desired.json", "w").write(N._csqtt_desired_body(dict(i9, passwords={"pwA": {"expires_at": 0, "vk_hash": "", "name": "a", "is_deactivated": False}})))
    ok_users = N._csqtt_desired_ok("csqtt9", b9, False)
    nsrc = open(FILES["noded"], encoding="utf-8").read() if not MODE else open(os.path.join(TMP, "swg-noded"), encoding="utf-8").read()
    check("a server with no device yet takes its provider and a relayed sign-in (the passwords on disk stay as they are), but an "
          "empty set is never written over users it holds — and the pass asks the same rule (review F2)",
          ok_empty is True and ok_users is False and "_csqtt_desired_changed(iface, _body) and _csqtt_desired_ok(iface, _body, _pw_seen)" in nsrc,
          (ok_empty, ok_users))
    inst = {"iface": "csqtt1", "line": "2.5", "prov": "dion", "passwords": {},
            "vk_account": {"id": "g1", "cookies": "remixsid=a; p=b"}, "dion_account": {"id": "g2", "remove": True}}
    body = json.loads(N._csqtt_desired_body(inst))
    check("desired.json: `prov` when Dion, and each sign-in the reply carries (id + cookies / remove)",
          body.get("prov") == "dion" and body.get("vk_account") == {"id": "g1", "cookies": "remixsid=a; p=b"}
          and body.get("dion_account") == {"id": "g2", "remove": True}, body)
    body2 = json.loads(N._csqtt_desired_body({"iface": "csqtt1", "line": "2.5", "passwords": {}}))
    check("…none of them when the record says VK and nothing is relayed (an older panel's file reads the same)",
          "prov" not in body2 and "vk_account" not in body2 and "dion_account" not in body2, body2)
    N._csqtt_save({"csqtt1": inst})
    check("the node's record never keeps a sign-in", "remixsid" not in open(N.CSQTT_RECORD).read() and json.load(open(N.CSQTT_RECORD))["csqtt1"].get("prov") == "dion")
    os.makedirs(N._csqtt_dir("csqtt1"), exist_ok=True)
    dp = N._csqtt_dir("csqtt1") + "/desired.json"
    open(dp, "w").write("{}"); os.chmod(dp, 0o644)
    N._csqtt_write_desired(dp, json.dumps(body))
    check("desired.json is written owner-only (0600), an existing 0644 one too", (os.stat(dp).st_mode & 0o777) == 0o600, oct(os.stat(dp).st_mode & 0o777))
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    db.executemany("INSERT INTO meta VALUES (?, ?)", [("dion_room", "kqz-mtr-wpa"), ("prov", "dion"), ("vk_calls", "hashes"),
                   ("vk_account", json.dumps({"state": "ok", "user_id": "81234567", "given": "g1", "cookies": "LEAK", "token": "LEAK"})),
                   ("dion_account", json.dumps({"state": "broken", "given": "g2", "given_err": "Dion refused"}))])
    meta = N._csqtt_store_meta(db)
    check("the store's rows: the room as a link, the provider, each account's state with its last give — never a secret",
          meta.get("dion_room") == DJ + "kqz-mtr-wpa" and meta.get("prov") == "dion" and meta.get("vk_account") == {"state": "ok", "user_id": "81234567", "given": "g1"}
          and meta.get("dion_account") == {"state": "broken", "given": "g2", "given_err": "Dion refused"} and "LEAK" not in json.dumps(meta), meta)

    section("[9] the links")
    jsprog = r"""
global.window = global; require(process.argv[1]); const T = window.SWGTurn;
const VK = %s, TE = %s, DI = %s, out = {};
const c = { host: "1.2.3.4", port: 46000, password: "p", vk_links: [TE[0], VK[0], DI[0], VK[1], "https://vk.ru/call/join/short"],
  calls: "hashes", srv_teams: [TE[5]], srv_dion: "https://dion.vc/event/srvroom", prov: "dion" };
out.ours = T.csqttArtifact(c, "csqtt", "2.5", "csqttapp").src;
out.oursOwn = T.csqttArtifact(Object.assign({}, c, { calls: "own" }), "csqtt", "2.5", "csqttapp").src;
out.oursSrv = T.csqttArtifact(Object.assign({}, c, { calls: "server" }), "csqtt", "2.5", "csqttapp").src;
out.iosOwn = null;
out.mcrf = T.csqttArtifact(c, "wdttplus", "2.5", "mcrf").src;
out.focsq = T.csqttArtifact(c, "csqtt", "2.5", "focsq").src;
out.ours21 = T.csqttArtifact(c, "csqtt", "2.1", "csqttapp").text;
out.mrtt = T.csqttArtifact(c, "csqtt", "mrtt", "mrttapp").src;
out.warn = [T.csqttArtifact({ host: "h", port: 1, password: "p", vk_links: [TE[0]] }, "wdttplus", "2.5", "mcrf").vkMissing,
            T.csqttArtifact({ host: "h", port: 1, password: "p", vk_links: [TE[0]] }, "csqtt", "2.5", "csqttapp").vkMissing,
            T.csqttArtifact({ host: "h", port: 1, password: "p", vk_links: [VK[0]] }, "wdttplus", "2.5", "mcrf").vkMissing];
const dec = u => JSON.parse(Buffer.from(u.split("data=")[1], "base64url").toString());
out.ios = dec(T.csqttArtifact(c, "anton48", "2.5", "vkturnproxy").text).settings.vkLink.split("\n");
out.iosOwn = dec(T.csqttArtifact(Object.assign({}, c, { calls: "own" }), "anton48", "2.5", "vkturnproxy").text).settings.vkLink.split("\n");
const conf = "[Interface]\nPrivateKey = a\nAddress = 10.0.0.2/32\n\n[Peer]\nPublicKey = b\nEndpoint = 9.9.9.9:51820\nAllowedIPs = 0.0.0.0/0\n";
const tp = { service: "x", listen: "0.0.0.0:3478", connect: "127.0.0.1:51820" };
out.ft = JSON.parse(Buffer.from(T.artifact(conf, tp, "", {}, [VK[0], TE[0], TE[1]], "freeturn").text.split("://")[1], "base64url").toString()).vk;
out.ftVk = JSON.parse(Buffer.from(T.artifact(conf, tp, "", {}, [VK[0], VK[1]], "freeturn").text.split("://")[1], "base64url").toString()).vk;
T.setCliAuthors(() => ["samosvalishe"]);
out.cli = T.artifact(conf, tp, "", {}, [VK[0], TE[0], TE[1]], "sidecar-x").cmd;
out.wings = T.artifact(conf, tp, "", {}, [TE[0], VK[0]], "wingsv").vkMissing;
out.wdtt = T.wdttArtifact({ password: "p", endpoint_host: "1.2.3.4", vk_links: [TE[0], VK[0]] }, "wdttplus").text;
T.setCliAuthors(() => ["Moroka8", "samosvalishe"]);
out.cliWarn = T.artifact(conf, tp, "", {}, [TE[0]], "sidecar-x").cliAuthors.map(a => [a.fork, a.vkMissing]);
out.wdttOwn = T.wdttArtifact({ password: "p", endpoint_host: "1.2.3.4", vk_hash: "PeerOwnHash000000000001", vk_links: [TE[0], VK[0]] }, "wdttplus").text;
out.wdttBad = ["abc,def", "short", "PeerOwnHash000000000001,PeerOwnHash000000000002"].map(own => T.wdttArtifact({ password: "p", endpoint_host: "1.2.3.4", vk_hash: own, vk_links: [TE[0], VK[0]] }, "wdttplus").text);
out.wdttIos = dec(T.wdttArtifact({ password: "p", endpoint_host: "1.2.3.4", vk_links: [VK[0], TE[0]] }, "anton48").text).settings.vkLink.split("\n");
console.log(JSON.stringify(out));
""" % (json.dumps(VK), json.dumps(TE), json.dumps(DI))
    pr = subprocess.run(["node", "-e", jsprog, JS], capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(pr.stdout.strip().splitlines()[-1])
    except Exception:
        o = {}
    check("node ran the link builders", bool(o), pr.stderr[-400:])
    if o:
        h0, h1 = VK[0].rsplit("/", 1)[-1], VK[1].rsplit("/", 1)[-1]
        enc = lambda u: u.replace(":", "%3A").replace("/", "%2F")
        check("our app's 2.5 link: the VK hashes (≥ 16, the short one left out), then the server's way, its Teams link before the "
              "user's, its room before the user's, Dion as provider — csqttPanel's order",
              o["ours"] == "connect?v=2&host=1.2.3.4&peer=46000&password=p&hashes=%s+%s&calls=hashes&teams=%s+%s&dion=%s+%s&prov=dion"
              % (h0, h1, enc(TE[5]), enc(TE[0]), enc("https://dion.vc/event/srvroom"), enc(DI[0])), o["ours"])
        check("…the server's Teams links and room only while it runs «По ссылкам» (the fork's link_calls): «Свой звонок» the user's "
              "and the provider; «С сервера» the user's and no provider; the iPhone likewise",
              o["oursOwn"] == "connect?v=2&host=1.2.3.4&peer=46000&password=p&hashes=%s+%s&teams=%s&dion=%s&prov=dion" % (h0, h1, enc(TE[0]), enc(DI[0]))
              and o["oursSrv"] == "connect?v=2&host=1.2.3.4&peer=46000&password=p&hashes=%s+%s&calls=server&teams=%s&dion=%s" % (h0, h1, enc(TE[0]), enc(DI[0]))
              and o["iosOwn"][0] == TE[0] and TE[5] not in o["iosOwn"], (o["oursOwn"], o["oursSrv"], o["iosOwn"]))
        check("MCRF's and FOCSQ's: the VK hashes and nothing of our app's (MCRF refuses a key it does not know)",
              o["mcrf"] == o["focsq"] == "connect?v=2&host=1.2.3.4&peer=46000&password=p&hashes=%s+%s" % (h0, h1), (o["mcrf"], o["focsq"]))
        check("a 2.1 link (our app on 2.1 is amurcanov's): the hashes, plain, none of the 2.6 keys",
              o["ours21"] == "csqtt://connect?v=2&host=1.2.3.4&peer=46000&password=p&hashes=%s+%s" % (h0, h1), o["ours21"])
        check("an MRTT link: no hashes at all (its app drops them)", o["mrtt"] == "mrtt:connect?v=2&host=1.2.3.4&peer=46000&password=p", o["mrtt"])
        check("the warning: MCRF with no VK link warns (a Teams link does not help it), our app never, MCRF with one not",
              o["warn"] == [True, False, False], o["warn"])
        check("the iPhone: the server's Teams link, then the user's, then the VK links (anonymous mode joins line 1)",
              o["ios"][:2] == [TE[5], TE[0]] and o["ios"][2:4] == [J + h0, J + h1], o["ios"])
        check("FreeTurn: the user's first Teams link alone (its guest mode); with no Teams link, the VK links as before",
              o["ft"] == TE[0] and o["ftVk"] == VK[0] + "," + VK[1], (o["ft"], o["ftVk"]))
        check("the free-turn CLI: -provider workspace with every Teams link, no VK cookies", " -provider workspace -links %s,%s" % (TE[0], TE[1]) in o["cli"]
              and "vk-cookies" not in o["cli"], o["cli"])
        check("each CLI build warns for itself: with Teams links only, Moroka8's (VK only) does, free-turn's does not (review F15)",
              o["cliWarn"] == [["Moroka8", True], ["samosvalishe", False]], o["cliWarn"])
        check("WDTT's link: the device's own hash first, then the user's VK links — as the panel's record (verify F30)",
              "hashes=PeerOwnHash000000000001%%2C%s" % h0 in o["wdttOwn"], o["wdttOwn"])
        _bad = [P._wdtt_vk_hashes({"vk_hash": own}, {"vk_links": [TE[0], VK[0]]}) for own in ("abc,def", "short", "PeerOwnHash000000000001,PeerOwnHash000000000002")]
        check("WDTT's link leaves out an own hash the panel's record leaves out — short, or several run together (verify F39)",
              _bad == [h0] * 3 and all(("hashes=%s&" % h0) in t or t.endswith("hashes=%s" % h0) for t in o["wdttBad"]), (_bad, o["wdttBad"]))
        check("WINGS V (VK only) still sees the VK link; WDTT's link carries the VK hash only; WDTT's iPhone link Teams first",
              o["wings"] is False and "hashes=%s" % h0 in o["wdtt"] and "Team" not in o["wdtt"] and o["wdttIos"] == [TE[0], VK[0]], (o["wdtt"], o["wdttIos"]))

    section("[10] the subscription page")
    snap_ = {"csqtt": [{"iface": "csqtt1", "line": "2.5", "store": {"vk_calls": "server", "teams_links": [TE[0]], "dion_room": DJ + "r1", "prov": "dion",
                                                                     "vk_account": {"state": "ok"}, "ice_lock": True}}]}
    sp = os.path.join(TMP, "stats-sub.json"); json.dump(snap_, open(sp, "w"))
    run = SUB._running_store(snap_)
    check("swg-sub hands the page a 2.6 server's way, Teams links, room and provider — nothing else of the store",
          run == {"csqtt1": {"vk_calls": "server", "teams_links": [TE[0]], "dion_room": DJ + "r1", "prov": "dion"}}, run)
    src_sub = open(FILES["sub"], encoding="utf-8").read() if not MODE else open(os.path.join(TMP, "swg-sub"), encoding="utf-8").read()
    check("…through describe() into the csqtt target (`store`)", '"tstore": _running_store(snap),' in src_sub
          and '"store": _store_for((nd.get("tstore") or {}).get(t.get("iface")) or {},' in src_sub)

    section("[11] make")
    ask = lambda **k: req("/api/calls/make", dict({"kind": "dion", "node": "n26", "iface": "csqtt1"}, **k))
    rooms = lambda: (next((x for x in req("/api/state")[1]["data"]["nodes"] if x["id"] == "n26"), {}).get("call_rooms") or {}).get("csqtt1")
    pool_ = lambda: req("/api/vk-pool")[1]["data"]
    key = ("n26", "csqtt1")
    VER["n26"], GIVES[0], acct_ = "2.6.0", 2, {"dion_account": {"state": "ok"}}
    STORE[key] = dict(acct_); sync("n26")
    a26, v26 = ask(), rooms()
    VER["n26"] = "2.6.1"; STORE[key] = {}; sync("n26")
    a_no, v_no = ask(), rooms()
    STORE[key] = dict(acct_); GIVES[0] = 1; sync("n26")
    a_old, v_old = ask(), rooms()
    rep_o = sync("n26").get("csqtt1") or {}
    GIVES[0] = 2; sync("n26")
    check("refused before anything is asked: a 2.6.0 server, one with no Dion account (neither is offered), a node that would keep the "
          "wish in its record (offered with its reason)",
          [(a[0], a[1].get("code")) for a in (a26, a_no, a_old)] == [(409, "version"), (409, "account"), (409, "node_update")]
          and v26 is None and v_no is None and v_old == {"why": "node_update"} and "make_link" not in rep_o, (a26, a_no, a_old, v26, v_no, v_old))
    ACTIVE[0] = "failed"; sync("n26")
    a_down, v_down = ask(), rooms()
    ACTIVE[0] = "active"; sync("n26")
    check("…and a server that does not run, though its store is still reported (offered as offline)",
          (a_down[0], a_down[1].get("code")) == (409, "offline") and v_down == {"why": "offline"} and rooms() == {"why": ""}, (a_down, v_down, rooms()))
    r0 = pool_()
    code, r = ask()
    w1 = (sync("n26").get("csqtt1") or {}).get("make_link") or {}
    STORE[key] = dict(acct_, made_link={"id": "another", "url": DJ + "not-ours"})
    w2 = (sync("n26").get("csqtt1") or {}).get("make_link")
    check("the wish rides the node's reply, the same one every time, while the store answers another id; the screen says so",
          code == 200 and w1.get("kind") == "dion" and len(w1.get("id") or "") == 16 and w1 == w2 and rooms() == {"why": "", "wish": "making", "uid": ""}
          and pool_()["pool"] == r0["pool"], (code, r, w1, w2, rooms()))
    check("…a second one for the same server is refused meanwhile", (lambda a: (a[0], a[1].get("code")))(ask()) == (409, "busy"))
    STORE[key] = dict(acct_, made_link={"id": w1.get("id")})
    check("…asked and not answered yet: it stays", (sync("n26").get("csqtt1") or {}).get("make_link") == w1)
    STORE[key] = dict(acct_, made_link={"id": w1.get("id"), "url": DJ + "made-one"})
    rep = sync("n26").get("csqtt1") or {}
    r1 = pool_()
    check("the room comes with a sync: at the end of the pool, its rev moved (an open editor is refused), the wish gone",
          "make_link" not in rep and [e["url"] for e in r1["pool"]] == [e["url"] for e in r0["pool"]] + [DJ + "made-one"]
          and r1["pool"][-1]["dead"] is False and r1["rev"] == r0["rev"] + 1 and rooms() == {"why": ""}, (rep.get("make_link"), r0, r1, rooms()))
    sync("n26")
    check("…once, though the store goes on saying it", len(pool_()["pool"]) == len(r1["pool"]))
    was_ = roster()["users"][uid]["vk_links"]
    ask(user=uid)
    w3 = (sync("n26").get("csqtt1") or {}).get("make_link") or {}
    STORE[key] = dict(acct_, made_link={"id": w3.get("id"), "url": DJ + "made-two"})
    sync("n26")
    check("a room asked for one user goes to that user, not to the pool", roster()["users"][uid]["vk_links"] == was_ + [DJ + "made-two"]
          and len(pool_()["pool"]) == len(r1["pool"]), roster()["users"][uid]["vk_links"])
    req("/api/users/update", {"id": uid, "vk_link": VK[5]})
    check("«Add link» sends the typed link alone: first in the list the panel holds, a room its browser has not seen stays",
          roster()["users"][uid]["vk_links"] == [VK[5]] + was_ + [DJ + "made-two"], roster()["users"][uid]["vk_links"])
    req("/api/users/update", {"id": uid, "vk_links": [DJ + "full-%02d" % i for i in range(16)]})
    a_full, a_none = ask(user=uid), ask(user="nobody")
    check("a user with 16 rooms already, and no user, are refused before a room is made", (a_full[0], a_full[1].get("code")) == (409, "full")
          and a_none[0] == 404 and "make_link" not in (sync("n26").get("csqtt1") or {}), (a_full, a_none))
    raw = {"dion_account": {"state": "ok"}, "vk_account": {"state": "ok", "makes": 1}}
    db.execute("DELETE FROM meta WHERE key = 'vk_account'")
    db.execute("INSERT INTO meta VALUES ('vk_account', ?)", (json.dumps(raw["vk_account"]),))
    via = dict(raw, vk_account=N._csqtt_store_meta(db).get("vk_account"))       # as the node reports it
    STORE[key] = {"dion_account": {"state": "ok"}, "vk_account": {"state": "ok"}}; sync("n26")
    a_mute, v_mute = ask(kind="vk"), rooms()
    STORE[key] = {"vk_account": dict(via["vk_account"], state="failed")}; sync("n26")
    a_bad, v_bad = ask(kind="vk"), rooms()
    STORE[key] = {"vk_account": via["vk_account"]}; sync("n26")
    a_dion, v_only = ask(), rooms()
    check("a VK link: a server with a VK account that does not say it can make one is not offered for it, nor one whose account does not work; "
          "one that says it is, a Dion account or not",
          [(a[0], a[1].get("code")) for a in (a_mute, a_bad, a_dion)] == [(409, "version"), (409, "account"), (409, "account")]
          and v_mute == {"why": ""} and v_bad is None and v_only == {"why": "account", "vk": ""}, (a_mute, a_bad, a_dion, v_mute, v_bad, v_only))
    STORE[key] = dict(via); sync("n26")
    made_vk = "https://vk.ru/call/join/made-by-the-server"
    r2, a_vk = pool_(), ask(kind="vk")
    w5, v_vk, a_two = (sync("n26").get("csqtt1") or {}).get("make_link") or {}, rooms(), ask()
    STORE[key] = dict(via, made_link={"id": w5.get("id"), "url": made_vk})
    sync("n26")
    r3 = pool_()
    check("…its wish says vk, holds the server for Dion's too, and the link goes to the end of the pool", a_vk[0] == 200 and w5.get("kind") == "vk"
          and v_vk == {"why": "", "vk": "", "wish": "making", "uid": "", "kind": "vk"} and (a_two[0], a_two[1].get("code")) == (409, "busy")
          and [e["url"] for e in r3["pool"]] == [e["url"] for e in r2["pool"]] + [made_vk] and rooms() == {"why": "", "vk": ""}, (a_vk, w5, v_vk, a_two, r2, r3, rooms()))
    said = []
    for err in ({"err": "account"}, {"err": "confirm"}, {"url": DJ + "not-vk"}):
        ask(kind="vk")
        w6 = (sync("n26").get("csqtt1") or {}).get("make_link") or {}
        STORE[key] = dict(via, made_link=dict(err, id=w6.get("id"))); sync("n26")
        said.append(((rooms() or {}).get("wish"), (rooms() or {}).get("kind")))
    check("…VK's own two refusals are said as they are, and a link of another kind is no answer to it",
          said == [("account", "vk"), ("confirm", "vk"), ("refused", "vk")] and pool_()["pool"] == r3["pool"], (said, pool_()["pool"]))
    def wished():
        """The next wish that rides this server's reply, {} when none comes within 4 s."""
        for _ in range(40):
            w_ = (sync("n26").get("csqtt1") or {}).get("make_link")
            if w_:
                return w_
            time.sleep(0.1)
        return {}

    def pressed(url_):
        """A row's Check in a thread of its own → (thread, {"r": its answer})."""
        eid_, box_ = next(e["id"] for e in pool_()["pool"] if e["url"] == url_), {}
        th_ = threading.Thread(target=lambda: box_.update(r=req("/api/vk-pool/check", {"id": eid_})[1].get("data") or {}))
        th_.start()
        return th_, box_

    def answered(w_, **a_):
        STORE[key] = dict(viac, made_link=dict(a_, id=w_.get("id"))); sync("n26")

    STORE[key] = dict(via); sync("n26")
    th, box = pressed(made_vk); th.join(20)
    v_none = rooms()
    db.execute("DELETE FROM meta WHERE key IN ('vk_account', 'made_link')")
    db.executemany("INSERT INTO meta VALUES (?, ?)", [("vk_account", json.dumps(dict(raw["vk_account"], checks=1))), ("made_link", '{"id": "c1", "states": "adu", "err": "wait"}')])
    rep_ = N._csqtt_store_meta(db)
    db.execute("DELETE FROM meta WHERE key = 'made_link'")
    check("the check of VK links: a server that does not say it can is not asked; the node hands up that it can, and its answer by letters",
          box.get("r", {}).get("verdict") == "unknown" and "check" not in v_none and (rep_.get("vk_account") or {}).get("checks") == 1
          and rep_.get("made_link") == {"id": "c1", "states": "adu", "err": "wait"}, (box, v_none, rep_))
    viac = dict(raw, vk_account={"state": "ok", "makes": 1, "checks": 1})
    STORE[key] = dict(viac); sync("n26")
    v_can = rooms()
    th, box = pressed(made_vk); w7 = wished(); answered(w7, states="d"); w8 = wished(); answered(w8, states="d"); th.join(20)
    dead_ = next(e for e in pool_()["pool"] if e["url"] == made_vk)
    check("…one that says so is: a row's Check sends the link, a dead answer is asked for twice and marks it", v_can.get("check") == 1
          and w7.get("kind") == w8.get("kind") == "vk-check" and w7.get("links") == w8.get("links") == [made_vk] and w7["id"] != w8["id"]
          and box.get("r", {}).get("marked") is True and dead_.get("dead_by") == "check", (v_can, w7, w8, box, dead_))
    th, box = pressed(made_vk); w9 = wished(); answered(w9, states="a"); th.join(20)
    th, box2 = pressed(made_vk); w10 = wished(); answered(w10, err="wait"); th.join(20)
    th, box3 = pressed(made_vk); w11 = wished(); answered(w11, err="confirm"); th.join(20)
    check("…a live answer brings it back; VK's limit is said as one, another refusal is no clear answer, and neither marks it",
          box.get("r", {}).get("revived") is True and box2.get("r", {}).get("verdict") == "limited" and box3.get("r", {}).get("verdict") == "unknown"
          and not next(e for e in pool_()["pool"] if e["url"] == made_vk)["dead"], (box, box2, box3))
    th, box = pressed(made_vk); w12 = wished()
    made_ = ask(kind="vk"); w13 = wished()
    answered(w13, err="account"); w14 = wished(); v_said = rooms()
    answered(w14, states="a"); th.join(20)
    w15 = (sync("n26").get("csqtt1") or {}).get("make_link")
    check("…a link being made goes before a check, the check comes back after it, what became of the link stays said, and the link is never asked for again",
          made_[0] == 200 and w12.get("kind") == "vk-check" and w13.get("kind") == "vk" and w14 == w12 and v_said.get("wish") == "account"
          and v_said.get("kind") == "vk" and box.get("r", {}).get("verdict") == "alive" and w15 is None, (w12, made_, w13, w14, v_said, box, w15))
    P._CALL_CHECKS.update(run={"srv": ("nA", "csqtt1"), "links": ["r"], "row": False, "sent": False, "at": time.time() - 9},
                          row={"srv": ("nA", "csqtt1"), "links": ["p"], "row": True, "sent": False, "at": time.time()})
    first_ = P._call_wish_for("nA", "csqtt1")
    P._csqtt_gives_drop("nA", "csqtt1")
    check("…a row's before a run's; a deleted server's are forgotten", first_ == {"make_link": {"id": "row", "kind": "vk-check", "links": ["p"]}}
          and not P._CALL_CHECKS, (first_, P._CALL_CHECKS))
    # what a real server wrote to its store for such wishes (tests/fixtures/csqtt_vk_check.json: csqtt dev fa9840c, its own check code, VK
    # alone a stand-in), read by the node and said by the panel; the wish's id alone is put in
    real_ck = json.load(open(os.path.join(ROOT, "tests", "fixtures", "csqtt_vk_check.json"), encoding="utf-8"))["cases"]

    def stored(case_, id_):
        db.execute("DELETE FROM meta WHERE key IN ('vk_account', 'made_link')")
        db.executemany("INSERT INTO meta VALUES (?, ?)", [(k_, v_.replace('"id":"%s"' % case_["wish"]["id"], '"id":"%s"' % id_)) for k_, v_ in case_["meta"]])
        STORE[key] = N._csqtt_store_meta(db)

    got_, sent_ = [], []
    for c_ in real_ck:
        box, w_, real_pick = {}, {}, P._vk_checker          # two links in one wish are a run's: the panel's functions in this process
        P._vk_checker = lambda deps: ("nA", "csqtt1")
        th = threading.Thread(target=lambda: box.update(r=P._vk_ask({}, c_["wish"]["links"], len(c_["wish"]["links"]) == 1, time.monotonic() + 10)))
        th.start()
        while not w_ and th.is_alive():
            w_ = P._call_wish_for("nA", "csqtt1").get("make_link") or {}
        stored(c_, w_.get("id")); P._call_wishes_absorb({}, "nA", {"csqtt": [{"iface": "csqtt1", "store": STORE[key]}]}); th.join(20)
        P._vk_checker = real_pick
        file_ = json.loads(N._csqtt_desired_body({"iface": "csqtt1", "line": "2.5", "passwords": {}, "make_link": w_})).get("make_link")
        sent_.append(dict(file_, id="") == dict(c_["wish"], id="")); got_.append(list(box["r"].values()))
    check("…the node writes the panel's wish to the server's file as a real csqtt server took it, and its own answers read: no account, alive and dead, alive, cut short, VK's pause",
          all(sent_) and got_ == [["unknown"], ["alive", "dead"], ["alive"], ["dead", "limited"], ["limited"]],
          (sent_, got_, real_ck))
    STORE[key] = dict(viac); sync("n26")
    th, box = pressed(made_vk); stored(real_ck[2], wished().get("id")); sync("n26"); th.join(20)
    v_real = rooms()
    th, box2 = pressed(made_vk); stored(real_ck[4], wished().get("id")); sync("n26"); th.join(20)
    check("…at a row's Check too, and the server's own account row offers the check", box.get("r", {}).get("verdict") == "alive"
          and box2.get("r", {}).get("verdict") == "limited" and (v_real or {}).get("check") == 1, (box, box2, v_real))
    db.execute("DELETE FROM meta WHERE key = 'made_link'")
    half_ = N._csqtt_desired_body({"iface": "csqtt1", "line": "2.5", "passwords": {}, "make_link": {"id": "h", "kind": "vk-check", "links": ["a?" + chr(0xD83D), "b"]}})
    check("…a link cut inside a character keeps its place and never reaches the server's file, which would be refused whole; a row answers before nginx gives up",
          json.loads(half_).get("make_link") == {"id": "h", "kind": "vk-check", "links": ["", "b"]} and P.VK_ASK_ROW < 60, (half_, P.VK_ASK_ROW))
    STORE[key] = dict(viac); sync("n26")
    P._vk_checker, rows_ = (lambda deps: ("nA", "csqtt1")), {}
    def row_(u):
        t_ = threading.Thread(target=lambda: rows_.update(P._vk_ask({}, [u], True, time.monotonic() + 10))); t_.start(); return t_
    def says_(w_, s_): P._call_wishes_absorb({}, "nA", {"csqtt": [{"iface": "csqtt1", "store": {"made_link": {"id": w_.get("id"), "states": s_}}}]})
    ts_ = [row_("r1")]; time.sleep(0.2); wa = P._call_wish_for("nA", "csqtt1")["make_link"]; wa = dict(wa, links=list(wa["links"]))
    ts_ += [row_("r2")]; time.sleep(0.2); ts_ += [row_("r3")]; time.sleep(0.2); wa2 = P._call_wish_for("nA", "csqtt1")["make_link"]
    says_(wa, "a"); wb = P._call_wish_for("nA", "csqtt1").get("make_link") or {}; says_(wb, "da"); [t_.join(20) for t_ in ts_]
    P._vk_checker = real_
    check("…rows pressed while another is under way share the next wish, and each gets its own answer", wa["links"] == wa2["links"] == ["r1"]
          and wb.get("links") == ["r2", "r3"] and rows_ == {"r1": "alive", "r2": "dead", "r3": "alive"} and not P._CALL_CHECKS, (wa, wa2, wb, rows_, P._CALL_CHECKS))
    said = []
    for err in ("sign_in", "wait", "a word of a later server"):
        ask()
        w4 = (sync("n26").get("csqtt1") or {}).get("make_link") or {}
        STORE[key] = dict(acct_, made_link={"id": w4.get("id"), "err": err})
        said.append(("make_link" in (sync("n26").get("csqtt1") or {}), (rooms() or {}).get("wish")))
    check("a refusal ends the wish and is said, a word this panel does not know as «refused»; the next press goes through",
          said == [(False, "sign_in"), (False, "wait"), (False, "refused")] and ask()[0] == 200, said)
    P._CALL_WISHES[("nA", "csqtt1")] = {"id": "w", "kind": "dion", "uid": "", "at": time.time() - P.CALL_WISH_WAIT + 30}
    fresh = P._call_wish_for("nA", "csqtt1")
    P._CALL_WISHES[("nA", "csqtt1")]["at"] -= 60
    late = (P._call_wish_for("nA", "csqtt1"), P._call_wish_state(P._CALL_WISHES[("nA", "csqtt1")]))
    P._csqtt_gives_drop("nA", "csqtt1")
    check("a wish nobody takes within CALL_WISH_WAIT is sent no more and reads «late»; a deleted server's is forgotten",
          fresh == {"make_link": {"id": "w", "kind": "dion"}} and late == ({}, "late") and ("nA", "csqtt1") not in P._CALL_WISHES, (fresh, late))
    hold_ = P._call_paced
    P._call_paced = lambda f: (P._RESTORE.__setitem__("phase", "going"), (TE[0], ""))[1]      # an owner says yes to a restore while VK is asked
    dp_ = {"roster_path": os.path.join(TMP, "r-users.json"), "panel_settings": {}, "panel_settings_path": os.path.join(TMP, "r-ps.json")}
    a_rst = P._call_make(dp_, {"kind": "teams"})
    P._call_paced = hold_; P._RESTORE.pop("phase", None)
    check("a restore said yes to while VK was asked: refused with the panel's own words, the link is written nowhere",
          (a_rst[0], a_rst[1].get("code")) == (409, "restoring") and not dp_["panel_settings"] and not os.path.exists(dp_["panel_settings_path"]), (a_rst, dp_))
    wi = {"iface": "csqtt1", "line": "2.5", "passwords": {}, "make_link": {"id": "w1", "kind": "dion"}}
    N._csqtt_save({"csqtt1": wi})
    db.execute("INSERT INTO meta VALUES ('made_link', ?)", (json.dumps({"id": "w1", "url": DJ + "made-one", "more": 1}),))
    check("the node: the wish is in desired.json and never in its record; the store's answer is in its report",
          json.loads(N._csqtt_desired_body(wi)).get("make_link") == {"id": "w1", "kind": "dion"} and "make_link" not in open(N.CSQTT_RECORD).read()
          and N._csqtt_store_meta(db).get("made_link") == {"id": "w1", "url": DJ + "made-one"}, N._csqtt_store_meta(db).get("made_link"))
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
