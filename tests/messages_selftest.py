"""Self-test — messages to the users of csqtt servers (1.8.13 card messages; docs/MESSAGES-PLAN.md, local).

A REAL panel process from swg-panel-server, the node played by POSTing snapshots; swg-noded loaded in-process in a sandbox. The
server side's rules (csqtt fork card B8: rust-server model.rs clean_notice_text / NOTICE_*, main.rs swgpanel_notices) are what
the door and the file must keep — a message the server would skip must be refused here, never sent.

  [1] door      create: the text cleaned as the server does (line ends, the trailing whitespace — a trailing tab trimmed), rev 1,
                expiry = days; refused: no text, over 1 000 characters, an inner control (a tab), half of an emoji (a lone
                surrogate — csqtt's JSON reader refuses the whole file over one), who naming nobody or a NEW id
                that does not exist, days outside 1–90 or not a whole number, the 21st live message; users.json has no
                `messages` key until one is written
  [2] edit      rev rises when the text changes and only then; created_at never moves; a new expiry is capped at created_at +
                90 days; a stored addressee that has gone since is dropped quietly (a new one is refused); the last delete takes
                the key away; an expired message is swept at the next write and an edit of it is a 404
  [3] reply     the sync reply carries `notices` only on a server a live message reaches — none at all with no message (the
                reply is the bytes it was); "all" for everyone and for a server named whole; else the sorted passwords of the
                devices a user / group / device names there; a device on another server is not in it; newest first (then by
                id — held with ids made to sort against it, review F15); an expired
                message is gone; a failover node's reply carries its primary's entries, the same ids and revs
  [4] file      noded writes line 2.5's desired.json with `notices` rebuilt entry by entry, a malformed entry dropped (half
                of an emoji in a text or a password too); no key
                when there is none (the file as before); 2.1 and MRTT never
  [5] store     the snapshot's store read: `store.notices` {id: rev} when the store has the table (an empty one too), and per
                password `na` — the acks at the rev the server holds, an old rev's never; a 2.5-shaped store adds nothing; the
                snapshot passes `na` on beside `ice`
  [6] activity  each write leaves one activity row (kind `message`, its first line as the name), and the SPA files it under Users
  [7] twins     the SPA's limits (js/messages.js MSG_*) are the panel's MESSAGE_* — and the server's (1 000, 20, 90); the
                panel's whitespace set is Unicode White_Space (Python's isspace() less U+001C–001F)
  [8] wire      what the texts add to a sync reply, measured and held in a band: a csqtt server with 50 devices, 3 messages of
                300 characters of Russian prose (188 Cyrillic letters each, the rest digits, spaces and stops) add 3–5 KB, the
                20 × 1 000 cap of «Ж» 110–130 KB, to everyone (JSON escapes a Cyrillic letter as 6 bytes)
  [9] servers   a csqtt server that goes leaves every message: deleted, it is struck from `who` (a message left naming nobody
                goes) and a server made later under its name gets nothing; a removed node's servers the same (review F3)

Run: python3 tests/messages_selftest.py   (0 = pass)
     --perturb <name>  plants one regression and expects RED on its section (names in PLANTS below)
"""
import importlib.machinery, importlib.util, json, os, shutil, sqlite3, sys, tempfile, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER = os.path.join(ROOT, "swg-panel-server")
NODED = os.path.join(ROOT, "swg-noded")

# name: (sections that must go red, "panel" | "noded", anchor, replacement)
PLANTS = {
    "trim": ("[1]", "panel", "    while n and t[n - 1] in _RUST_WS:\n        n -= 1", "    while False:\n        n -= 1"),
    "ctrl": ("[1]", "panel", "    if any(c != \"\\n\" and (ord(c) < 0x20 or 0x7f <= ord(c) <= 0x9f) for c in t):", "    if False:"),
    "max20": ("[1]", "panel", "        if len(live) >= MESSAGES_LIVE_MAX:", "        if False:"),
    "who-new": (("[1]", "[2]"), "panel", "        if any(x not in known[k] and x not in stored[k] for x in ids):\n            return None, perr(\"A chosen server",
                "        if False:\n            return None, perr(\"A chosen server"),
    "nokey": ("[2]", "panel", "    else:\n        roster.pop(\"messages\", None)", "    else:\n        roster[\"messages\"] = {}"),
    "rev": ("[2]", "panel", "            if not why and text != cur[\"text\"]:\n                m[\"text\"], m[\"rev\"] = text, cur[\"rev\"] + 1",
            "            if not why:\n                m[\"text\"], m[\"rev\"] = text, cur[\"rev\"] + 1"),
    "cap90": ("[2]", "panel", "min(now + days * 86400, cur[\"created_at\"] + MESSAGE_DAYS_MAX * 86400)", "now + days * 86400"),
    "sweep": ("[2]", "panel", "    keep = {mid: m for mid, m in msgs.items() if isinstance(m, dict) and type(m.get(\"expires_at\")) is int and m[\"expires_at\"] > now}",
              "    keep = dict(msgs)"),
    "reply-none": ("[3]", "panel", "        out[iface][\"notices\"] = ntc\n    return out",
                   "        out[iface][\"notices\"] = ntc\n    for _m in out.values():\n        _m.setdefault(\"notices\", [])\n    return out"),
    "reply-server": ("[3]", "panel", "            if who == \"all\" or (rid + \"|\" + iface) in srv:", "            if who == \"all\":"),
    "reply-group": ("[3]", "panel", "if pid in pids or (uid and uid in uids)})", "if pid in pids})"),
    "reply-order": ("[3]", "panel", "key=lambda kv: (-kv[1][\"created_at\"], kv[0])", "key=lambda kv: kv[0]"),
    "reply-rid": ("[3]", "panel", "    for iface, ntc in csqtt_notices_for(roster, _hid, set(out), int(time.time())).items():",
                  "    for iface, ntc in csqtt_notices_for(roster, node_id, set(out), int(time.time())).items():"),
    "file-line": ("[4]", "noded", "        ntc = _csqtt_notices(inst.get(\"notices\"))\n        if ntc:", "        ntc = _csqtt_notices(inst.get(\"notices\"))\n        if ntc or True:"),
    "file-check": ("[4]", "noded", "        if not (to == \"all\" or (isinstance(to, list) and all(isinstance(x, str) for x in to))):", "        if False:"),
    "store-rev": ("[5]", "noded", "\"ON n.id = a.notice_id AND n.rev = a.rev ORDER BY a.notice_id\"", "\"ON n.id = a.notice_id ORDER BY a.notice_id\""),
    "store-na": ("[5]", "noded", "                        **({\"na\": e[\"na\"]} if e.get(\"na\") else {})}", "                        }"),
    "ev": ("[6]", "panel", "        ev_append(roster_path, \"message\", mid, \"Created message\", message_snip(text))", "        pass"),
    "surrogate": ("[1]", "panel", "    if any(0xD800 <= ord(c) <= 0xDFFF for c in t):", "    if False:"),
    "file-utf8": ("[4]", "noded", "                and _utf8_ok(n[\"text\"]) and (to == \"all\" or all(_utf8_ok(x) for x in to))):", "                ):"),
    "srv-delete": ("[9]", "panel", "            changed = messages_servers_moved(roster, lambda x: None if x == nid + \"|\" + iface else x, int(time.time()))",
                   "            changed = False"),
    "srv-node": ("[9]", "panel", "    if messages_servers_moved(roster, lambda x: None if x.startswith(nid + \"|\") else x, int(time.time())):",
                 "    if False:"),
    "srv-nobody": ("[9]", "panel", "        if who:\n            msgs[mid] = dict(m, who=who)\n        else:\n            msgs.pop(mid)",
                   "        msgs[mid] = dict(m, who=who)"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
if MODE and MODE not in PLANTS:
    print("unknown perturbation %r" % MODE); sys.exit(2)
FAILS, SECTION = [], [""]


def section(s):
    SECTION[0] = s; print(s, flush=True)


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))


TMP = tempfile.mkdtemp(prefix="messages-")
os.makedirs(os.path.join(TMP, "bin"))   # no GitHub: every curl fails as an unreachable host would
open(os.path.join(TMP, "bin", "curl"), "w").write("#!/bin/sh\nexit 6\n")
os.chmod(os.path.join(TMP, "bin", "curl"), 0o755)
os.environ["PATH"] = os.path.join(TMP, "bin") + os.pathsep + os.environ.get("PATH", "")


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


os.environ["SWG_NO_REEXEC"] = "1"
SRV = os.path.join(TMP, "swg-panel-server"); open(SRV, "w", encoding="utf-8").write(source(SERVER, "panel"))
P = load("swgpanel_msgs", SRV)
NOD = os.path.join(TMP, "swg-noded"); open(NOD, "w", encoding="utf-8").write(source(NODED, "noded"))
N = load("swgnoded_msgs", NOD)
N.CSQTT_ROOT = os.path.join(TMP, "csqtt"); N.CSQTT_RECORD = os.path.join(TMP, "csqtt.json")

state = os.path.join(TMP, "state"); os.makedirs(state); stats = os.path.join(TMP, "stats"); os.makedirs(stats)
NODES = os.path.join(state, "nodes.json"); USERS = os.path.join(state, "users.json")
json.dump({n: {"id": n, "name": n, "links": {}, "ifaces": {}} for n in ("na", "nb")}, open(NODES, "w"))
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


def roster():
    return json.load(open(USERS))


def nodes():
    return json.load(open(NODES))


def msgs():
    return roster().get("messages")


def put_roster(r):
    json.dump(r, open(USERS, "w"))


try:
    TOK = {n: req("/api/nodes/rotate", {"id": n})[1]["data"]["token"] for n in ("na", "nb")}

    def snap(nid):
        return {"hostname": nid, "generated_at": int(time.time()), "noded_version": "t", "interfaces": {},
                "csqtt_lines": ["2.1", "2.5", "mrtt"], "csqtt_switches": 1,
                "csqtt": [{"iface": i, "kind": "csqtt", "fork": r.get("fork") or "csqtt", "active": "active", "max_passwords": 500,
                           "params": "", "line": r.get("line") or "2.1", "version": "2.6.0" if r.get("line") == "2.5" else "2.1.9-4"}
                          for i, r in (nodes()[nid].get("csqtt") or {}).items()]}

    def sync(nid):
        code, r = req("/api/node/sync", {"snapshot": snap(nid)}, TOK[nid])
        assert code == 200, (code, r)
        return r.get("csqtt") or {}

    for n in TOK:
        sync(n)
    base = {"listen": "0.0.0.0:46100", "max_passwords": 500, "stopped": False, "fork": "csqtt"}
    for n, i, sub, port in (("na", "csqtt0", 70, 46100), ("na", "csqtt1", 71, 46101), ("nb", "csqtt0", 72, 46102)):
        code, r = req("/api/csqtt/set", dict(base, node=n, iface=i, tun_addr="10.66.%d.1/24" % sub, listen="0.0.0.0:%d" % port))
        assert code == 200, (n, i, code, r)
    # people: u1 (devices on na/csqtt0 and nb/csqtt0), u2 (na/csqtt1), u3 (na/csqtt0); group g1 = {u2}
    U = {}
    for nm in ("Маша", "Лев", "Ира"):
        code, r = req("/api/users/create", {"name": nm}); U[nm] = r["data"]["id"]
    code, r = req("/api/groups/create", {"name": "Семья", "users": [U["Лев"]]}); G1 = r["data"]["id"]
    DEV = {}
    for key, uid, tg in (("m1", U["Маша"], [("na", "csqtt0"), ("nb", "csqtt0")]), ("l1", U["Лев"], [("na", "csqtt1")]),
                         ("i1", U["Ира"], [("na", "csqtt0")])):
        code, r = req("/api/peers/create", {"user_id": uid, "title": key, "targets": [{"node": a, "iface": b} for a, b in tg]})
        assert code == 200, (key, code, r)
        DEV[key] = r["data"]["id"] if isinstance(r.get("data"), dict) and r["data"].get("id") else r["data"]["peer_id"]
    PW = {k: roster()["peers"][pid]["csqtt_password"] for k, pid in DEV.items()}
    for n in TOK:
        sync(n)
    REPLY0 = {n: json.dumps(sync(n), sort_keys=True) for n in TOK}

    section("[1] door")
    check("users.json has no `messages` key before one is written", "messages" not in roster(), list(roster()))
    code, r = req("/api/messages/create", {"text": "Плановые работы\r\nв субботу\t \n", "who": "all", "days": 7})
    m1 = (r.get("data") or {})
    t0 = int(time.time())
    check("created: the text cleaned as the server does (\\r\\n → \\n, the trailing tab and spaces trimmed), rev 1, 7 days",
          code == 200 and m1.get("text") == "Плановые работы\nв субботу" and m1.get("rev") == 1
          and abs(m1.get("expires_at", 0) - m1.get("created_at", 0) - 7 * 86400) == 0 and abs(m1.get("created_at", 0) - t0) <= 5, (code, r))
    MID1 = m1.get("id") or ""
    check("its id is the server's shape ([A-Za-z0-9_-]{1,32}) and the key is now in users.json",
          bool(N._CSQTT_NOTICE_ID.match(MID1)) and MID1 in (msgs() or {}), (MID1, msgs()))
    bad = [("no text", {"text": " \n\t", "who": "all", "days": 7}), ("1 001 characters", {"text": "я" * 1001, "who": "all", "days": 7}),
           ("an inner tab", {"text": "a\tb", "who": "all", "days": 7}), ("U+0085", {"text": "a\x85b", "who": "all", "days": 7}),
           ("half of an emoji", {"text": "Скидка \ud83d", "who": "all", "days": 7}),
           ("who empty", {"text": "x", "who": {}, "days": 7}), ("who unknown user", {"text": "x", "who": {"users": ["nope"]}, "days": 7}),
           ("who a known and an unknown user", {"text": "x", "who": {"users": [U["Маша"], "nope"]}, "days": 7}),
           ("who unknown server", {"text": "x", "who": {"servers": ["na|csqtt9"]}, "days": 7}), ("who a string", {"text": "x", "who": "some", "days": 7}),
           ("days 0", {"text": "x", "who": "all", "days": 0}), ("days 91", {"text": "x", "who": "all", "days": 91}),
           ("days true", {"text": "x", "who": "all", "days": True}), ("days 7.0", {"text": "x", "who": "all", "days": 7.0})]
    res = {k: req("/api/messages/create", b)[0] for k, b in bad}
    check("refused, nothing written: " + ", ".join(k for k, _ in bad), all(c == 400 for c in res.values()) and len(msgs()) == 1, (res, len(msgs())))
    code, r = req("/api/messages/create", {"text": "я" * 990 + "😀" * 10, "who": {"servers": ["na|csqtt1"], "users": [U["Маша"]]}, "days": 90})
    check("1 000 characters (10 of them emoji, 1 010 in UTF-16 — the browser counts as the server does), a server and a user: "
          "taken; `who` keeps only non-empty lists", code == 200
          and (r.get("data") or {}).get("who") == {"servers": ["na|csqtt1"], "users": [U["Маша"]]}, (code, r))
    for i in range(18):
        req("/api/messages/create", {"text": "n%d" % i, "who": "all", "days": 1})
    code, r = req("/api/messages/create", {"text": "the 21st", "who": "all", "days": 1})
    check("the 21st live message is refused, in words the browser translates", code == 400 and len(msgs()) == 20
          and r.get("error") == "Already 20 live messages — delete one to send a new one", (code, r, len(msgs())))

    section("[2] edit")
    ids = sorted(msgs(), key=lambda k: msgs()[k]["created_at"])
    for k in ids:
        if k not in (MID1,) and msgs()[k]["text"].startswith("n"):
            req("/api/messages/delete", {"id": k})
    check("deletes leave the rest", len(msgs()) == 2, len(msgs()))
    code, r = req("/api/messages/update", {"id": MID1, "who": {"groups": [G1]}})
    check("a change of addressees keeps rev", code == 200 and msgs()[MID1]["rev"] == 1 and msgs()[MID1]["who"] == {"groups": [G1]}, (code, r))
    code, r = req("/api/messages/update", {"id": MID1, "text": "Плановые работы\nв субботу  "})
    check("the same text again (its trailing spaces trimmed) keeps rev", code == 200 and msgs()[MID1]["rev"] == 1, msgs()[MID1])
    c0 = msgs()[MID1]["created_at"]
    code, r = req("/api/messages/update", {"id": MID1, "text": "Работы переносятся на воскресенье"})
    check("a new text raises rev by one; created_at never moves", code == 200 and msgs()[MID1]["rev"] == 2
          and msgs()[MID1]["created_at"] == c0, msgs()[MID1])
    ro = roster(); ro["messages"][MID1]["created_at"] -= 80 * 86400; ro["messages"][MID1]["expires_at"] = int(time.time()) + 86400; put_roster(ro)
    code, r = req("/api/messages/update", {"id": MID1, "days": 30})
    mm = msgs()[MID1]
    check("on day 80, «30 days» is capped at created_at + 90 days (the server would skip it past that)",
          code == 200 and mm["expires_at"] == mm["created_at"] + 90 * 86400, (code, mm))
    code, r = req("/api/messages/update", {"id": MID1, "who": {"groups": [G1], "users": ["ghost"]}})
    check("a NEW id that does not exist is refused", code == 400 and msgs()[MID1]["who"] == {"groups": [G1]}, (code, r))
    ro = roster(); ro["messages"][MID1]["who"] = {"groups": [G1], "users": ["ghost"]}; put_roster(ro)
    code, r = req("/api/messages/update", {"id": MID1, "who": {"groups": [G1], "users": ["ghost"]}})
    check("a STORED addressee that has gone since is dropped quietly", code == 200 and msgs()[MID1]["who"] == {"groups": [G1]}, (code, r))
    ids = list(msgs())
    other = [k for k in ids if k != MID1][0]
    ro = roster(); ro["messages"][other]["expires_at"] = int(time.time()) - 5; put_roster(ro)
    code, r = req("/api/messages/update", {"id": other, "text": "late"})
    check("an expired message cannot be edited", code == 404, (code, r))
    req("/api/messages/update", {"id": MID1, "text": "Работы переносятся на воскресенье!"})
    check("…and it is swept at the next write", other not in (msgs() or {}) and MID1 in (msgs() or {}), list(msgs() or {}))
    code, r = req("/api/messages/delete", {"id": MID1})
    check("the last delete takes the key away (users.json as before)", code == 200 and "messages" not in roster(), list(roster()))
    code, r = req("/api/messages/delete", {"id": MID1})
    check("a second delete is a 404", code == 404, code)

    section("[3] reply")
    check("no message: every reply is the bytes it was", all(json.dumps(sync(n), sort_keys=True) == REPLY0[n] for n in TOK))
    check("…no csqtt record carries `notices`", not any("notices" in r for n in TOK for r in sync(n).values()))
    _, r1 = req("/api/messages/create", {"text": "всем", "who": "all", "days": 3})
    time.sleep(1.1)
    _, r2 = req("/api/messages/create", {"text": "серверу и Лёве", "who": {"servers": ["nb|csqtt0"], "groups": [G1]}, "days": 3})
    time.sleep(1.1)
    _, r3 = req("/api/messages/create", {"text": "Маше и Ире", "who": {"users": [U["Маша"]], "peers": [DEV["i1"]]}, "days": 3})
    A1, A2, A3 = (x["data"]["id"] for x in (r1, r2, r3))
    ra, rb = sync("na"), sync("nb")
    sl = lambda rep, i: [(e["id"], e["to"]) for e in (rep.get(i) or {}).get("notices") or []]
    check("na/csqtt0: newest first — Маша's and Ира's passwords sorted, then everyone's \"all\"",
          sl(ra, "csqtt0") == [(A3, sorted([PW["m1"], PW["i1"]])), (A1, "all")], sl(ra, "csqtt0"))
    check("na/csqtt1: the group's member (Лев), then everyone", sl(ra, "csqtt1") == [(A2, [PW["l1"]]), (A1, "all")], sl(ra, "csqtt1"))
    check("nb/csqtt0: Маша's device there, the server named whole (\"all\"), everyone",
          sl(rb, "csqtt0") == [(A3, [PW["m1"]]), (A2, "all"), (A1, "all")], sl(rb, "csqtt0"))
    e = ((ra.get("csqtt0") or {}).get("notices") or [{}])[-1]
    check("an entry is the server's exact shape", sorted(e) == ["created_at", "expires_at", "id", "rev", "text", "to"]
          and e["text"] == "всем" and e["rev"] == 1, e)
    RO = P.roster_load(USERS); ND = P.nodes_load(NODES)
    FN = {"na": ND["na"], "nfo": {"id": "nfo", "failover_of": "na", "csqtt": {"csqtt0": dict(ND["na"]["csqtt"]["csqtt0"])}}}
    pa = P._csqtt_reply(RO, FN, "na", "", None, None, {}).get("csqtt0") or {}
    pb = P._csqtt_reply(RO, FN, "nfo", "", None, "na", {}).get("csqtt0") or {}
    check("a failover node's reply carries its primary's entries — the same ids, revs and passwords",
          len(pb.get("notices") or []) == 2 and pb.get("notices") == pa.get("notices"), (pa.get("notices"), pb.get("notices")))
    _t = int(time.time())
    _ord = {"aa": _t - 30, "zz": _t - 10, "mm": _t - 20, "bb": _t - 10}     # ids made to sort AGAINST the time (review F15)
    _ro = {"peers": {}, "messages": {k: {"text": k, "rev": 1, "created_at": c, "expires_at": _t + 999, "who": "all"} for k, c in _ord.items()}}
    _got = [e["id"] for e in P.csqtt_notices_for(_ro, "na", {"csqtt0"}, _t).get("csqtt0") or []]
    check("newest first, then by id — whatever order the ids would give", _got == ["bb", "zz", "mm", "aa"], _got)
    ro = roster(); ro["messages"][A3]["expires_at"] = int(time.time()) - 1; put_roster(ro)
    check("an expired message leaves the reply", [x for x, _ in sl(sync("na"), "csqtt0")] == [A1], sl(sync("na"), "csqtt0"))

    section("[4] file")
    inst = {"iface": "csqtt0", "line": "2.5", "passwords": {"pwX": {}}, "notices": [
        {"to": "all", "text": "t", "expires_at": 20, "created_at": 10, "rev": 1, "id": "ab12cd34", "extra": 1},
        {"id": "bad id!", "rev": 1, "text": "t", "created_at": 1, "expires_at": 2, "to": "all"},
        {"id": "x1", "rev": 0, "text": "t", "created_at": 1, "expires_at": 2, "to": "all"},
        {"id": "x2", "rev": 1, "text": "t", "created_at": 1, "expires_at": 2, "to": [1]},
        {"id": "x3", "rev": 1, "text": "t", "created_at": 1.5, "expires_at": 2, "to": "all"},
        {"id": "x4", "rev": 1, "text": "t", "created_at": 1, "expires_at": 2, "to": ["pwX"]},
        {"id": "x5", "rev": 1, "text": "Скидка \ud83d", "created_at": 1, "expires_at": 2, "to": "all"},
        {"id": "x6", "rev": 1, "text": "t", "created_at": 1, "expires_at": 2, "to": ["pw\udc00"]}]}
    body = json.loads(N._csqtt_desired_body(inst))
    check("line 2.5: `notices` rebuilt in one key order, the malformed dropped (bad id, rev 0, a non-string `to`, a float time, "
          "half of an emoji in a text or a password)",
          [list(x) for x in body.get("notices") or []] == [["id", "rev", "text", "created_at", "expires_at", "to"]] * 2
          and [x["id"] for x in body["notices"]] == ["ab12cd34", "x4"], body.get("notices"))
    plain = dict(inst); plain.pop("notices")
    check("no messages: no key — the file is the bytes it was", N._csqtt_desired_body(dict(inst, notices=[])) == N._csqtt_desired_body(plain)
          and "notices" not in json.loads(N._csqtt_desired_body(plain)))
    check("2.1 and MRTT never get it", all("notices" not in json.loads(N._csqtt_desired_body(dict(inst, line=l))) for l in ("2.1", "mrtt")))

    section("[5] store")
    sd = os.path.join(TMP, "store26"); os.makedirs(sd)
    c = sqlite3.connect(sd + "/csqtt.db")
    c.execute("CREATE TABLE passwords (password TEXT, ip TEXT, expires_at INT, up_bytes INT, down_bytes INT, is_deactivated INT, "
              "name TEXT, vk_hash TEXT, old_app_at INT, clock_off_at INT, wrap_at INT)")
    c.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    # B8's own schema (csqtt rust-server model.rs DATABASE_SCHEMA)
    c.executescript("""CREATE TABLE IF NOT EXISTS notices (id TEXT PRIMARY KEY, rev INTEGER NOT NULL, text TEXT NOT NULL,
        created_at INTEGER NOT NULL, expires_at INTEGER NOT NULL, to_kind TEXT NOT NULL DEFAULT 'all', to_value TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS notice_acks (notice_id TEXT NOT NULL, password TEXT NOT NULL, rev INTEGER NOT NULL,
        PRIMARY KEY (notice_id, password));""")
    c.executemany("INSERT INTO passwords VALUES (?,?,?,?,?,?,?,?,?,?,?)", [(p, "10.0.0.%d" % i, 0, 1, 2, 0, p, "", None, None, None)
                                                                          for i, p in enumerate(("pwA", "pwB", "pwC"), 2)])
    c.execute("INSERT INTO meta VALUES ('ice_lock', '1')")
    c.commit()
    r = N._csqtt_read_store(sd, "2.5")
    check("an empty table: store.notices {} (this server takes messages), no `na`",
          (r.get("store") or {}).get("notices") == {} and not any("na" in v for v in (r.get("passwords") or {}).values()), r.get("store"))
    c.executemany("INSERT INTO notices VALUES (?,?,?,?,?,?,?)", [("m1", 2, "t", 1, 2, "all", ""), ("m2", 1, "t", 1, 2, "all", "")])
    c.executemany("INSERT INTO notice_acks VALUES (?,?,?)", [("m1", "pwA", 2), ("m1", "pwB", 1), ("m2", "pwA", 1), ("m9", "pwC", 1)])
    c.commit(); c.close()
    r = N._csqtt_read_store(sd, "2.5")
    pw = r.get("passwords") or {}
    check("store.notices = what the server holds, {id: rev}", (r.get("store") or {}).get("notices") == {"m1": 2, "m2": 1}, r.get("store"))
    check("`na` = the acks at the rev the server holds — pwA both, pwB's old rev none, an orphan none",
          pw.get("pwA", {}).get("na") == ["m1", "m2"] and "na" not in pw.get("pwB", {}) and "na" not in pw.get("pwC", {}), pw)
    check("…beside the meta rows, which stay as they were", (r.get("store") or {}).get("ice_lock") is True, r.get("store"))
    sd2 = os.path.join(TMP, "store253"); os.makedirs(sd2)
    c = sqlite3.connect(sd2 + "/csqtt.db")
    c.execute("CREATE TABLE passwords (password TEXT, ip TEXT, expires_at INT, up_bytes INT, down_bytes INT, is_deactivated INT, name TEXT, vk_hash TEXT)")
    c.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    c.execute("INSERT INTO passwords VALUES ('pwA','10.0.0.2',0,1,2,0,'A','')"); c.commit(); c.close()
    r = N._csqtt_read_store(sd2, "2.5")
    check("a 2.5-shaped store adds nothing", "store" not in r and "na" not in (r.get("passwords") or {}).get("pwA", {}), r)
    # the snapshot passes `na` on: csqtt_snapshot over a stubbed record and store read
    N._csqtt_load = lambda: {"csqtt0": {"iface": "csqtt0", "line": "2.5", "listen": "0.0.0.0:1"}}
    N._csqtt_read_store = lambda d, line="": {"passwords": {"pwA": {"up_bytes": 1, "down_bytes": 1, "na": ["m1"]}, "pwB": {}},
                                               "devices": {}, "store": {"notices": {"m1": 2}}}
    N._unit_active = lambda s: "active"
    N._csqtt_running_line = lambda i: "2.5"
    rows = N.csqtt_snapshot()
    p_ = (rows[0] if rows else {}).get("passwords") or {}
    check("the snapshot passes `na` beside `ice`, and `store.notices`", p_.get("pwA", {}).get("na") == ["m1"] and "na" not in p_.get("pwB", {})
          and ((rows[0] or {}).get("store") or {}).get("notices") == {"m1": 2}, rows[:1])

    section("[6] activity")
    _, r = req("/api/messages/create", {"text": "Первая строка сообщения, длинная — до сорока символов и дальше\nвторая", "who": "all", "days": 1})
    ev = [json.loads(l) for l in open(os.path.join(state, "events.jsonl")) if l.strip()]
    mine = [e for e in ev if e.get("kind") == "message"]
    check("each write leaves one row: created, edited, deleted", [e["verb"] for e in mine].count("Created message") >= 4
          and "Edited message" in [e["verb"] for e in mine] and "Deleted message" in [e["verb"] for e in mine], [e["verb"] for e in mine])
    check("…named by its first line, 40 characters at most", mine[-1]["name"] == "Первая строка сообщения, длинная — до сорока символов"[:39] + "…"
          and len(mine[-1]["name"]) == 40 and mine[-1]["id"] == r["data"]["id"], mine[-1])
    vsrc = open(os.path.join(ROOT, "js", "views.js"), encoding="utf-8").read()
    check("the SPA files a message row under Users and opens the Messages view",
          'if (e.kind === "message") return "User";' in vsrc and 'usersView.mode = "messages"' in vsrc)
    section("[7] twins")
    jsrc = open(os.path.join(ROOT, "js", "messages.js"), encoding="utf-8").read()
    import re as _re
    jm = dict(_re.findall(r"\b(MSG_TEXT_MAX|MSG_LIVE_MAX|MSG_DAYS_MAX) = (\d+)", jsrc))
    check("the SPA's limits are the panel's (1 000 characters, 20 live, 90 days)",
          (int(jm.get("MSG_TEXT_MAX", -1)), int(jm.get("MSG_LIVE_MAX", -1)), int(jm.get("MSG_DAYS_MAX", -1)))
          == (P.MESSAGE_TEXT_MAX, P.MESSAGES_LIVE_MAX, P.MESSAGE_DAYS_MAX) == (1000, 20, 90), jm)
    _ws = {c for c in map(chr, range(0x110000)) if c.isspace()} - set("\x1c\x1d\x1e\x1f")
    check("the panel's whitespace is Unicode White_Space, all 25 of it (Rust's trim_end; Python's isspace() adds U+001C–001F)",
          P._RUST_WS == _ws and len(_ws) == 25, sorted("%04x" % ord(c) for c in P._RUST_WS ^ _ws))
    section("[8] wire")
    _peers = {"p%d" % i: {"user_id": "u%d" % i, "csqtt_password": "%032x" % i, "title": "Пользователь %d · телефон" % i,
                          "targets": [{"node": "w1", "iface": "csqtt0"}]} for i in range(50)}
    _users = {"u%d" % i: {"name": "Пользователь %d" % i} for i in range(50)}
    _nodes = {"w1": {"csqtt": {"csqtt0": {"line": "2.5", "listen": "0.0.0.0:46000", "tun_addr": "10.66.70.1/24"}}}}
    _now = int(time.time())
    _txt = ("Плановые работы в субботу с 03:00 до 04:00 по Москве. " * 6)[:300]

    def _size(ms):
        r = {"users": _users, "peers": _peers, **({"messages": ms} if ms else {})}
        return len(json.dumps(P._csqtt_reply(r, _nodes, "w1", "", None, None, {})).encode())
    b0 = _size({})
    b3 = _size({"m%d" % i: {"text": _txt, "rev": 1, "created_at": _now - i, "expires_at": _now + 86400, "who": "all"} for i in range(3)})
    b20 = _size({"m%02d" % i: {"text": "Ж" * 1000, "rev": 1, "created_at": _now - i, "expires_at": _now + 86400, "who": "all"} for i in range(20)})
    print("  (a csqtt server with 50 devices: %d B a sync; 3 messages of 300 characters of Russian prose +%d B; the 20 × 1 000 cap, to everyone, +%d B)"
          % (b0, b3 - b0, b20 - b0))
    check("the texts ride each sync: 3 typical messages add 3–5 KB to a server's reply, the cap to everyone 110–130 KB (plan §2.7's figures)",
          3000 <= b3 - b0 <= 5000 and 110000 <= b20 - b0 <= 130000, (b0, b3 - b0, b20 - b0))
    section("[9] servers")
    _x = req("/api/messages/create", {"text": "X", "who": {"servers": ["na|csqtt1"], "users": [U["Ира"]]}, "days": 3})[1]["data"]["id"]
    _y = req("/api/messages/create", {"text": "Y", "who": {"servers": ["na|csqtt1"]}, "days": 3})[1]["data"]["id"]
    _z = req("/api/messages/create", {"text": "Z", "who": {"servers": ["nb|csqtt0"]}, "days": 3})[1]["data"]["id"]
    code, r = req("/api/csqtt/delete", {"node": "na", "iface": "csqtt1"})
    m9 = msgs() or {}
    check("a deleted server is struck from `who`; a message left naming nobody goes; another server's stays",
          code == 200 and (m9.get(_x) or {}).get("who") == {"users": [U["Ира"]]} and _y not in m9
          and (m9.get(_z) or {}).get("who") == {"servers": ["nb|csqtt0"]}, (code, {k: (m9.get(k) or {}).get("who") for k in (_x, _y, _z)}))
    code, r = req("/api/csqtt/set", dict(base, node="na", iface="csqtt1", tun_addr="10.66.71.1/24", listen="0.0.0.0:46101"))
    _ids = [e["id"] for e in (sync("na").get("csqtt1") or {}).get("notices") or []]
    check("a server made later under the same name gets none of them", code == 200 and _x not in _ids and _y not in _ids, (code, _ids))
    code, r = req("/api/nodes/delete", {"id": "nb"})
    check("a removed node's servers leave every message too", code == 200 and _z not in (msgs() or {}), (code, list(msgs() or {})))
except Exception:
    check("the self-test ran to its end", False, __import__("traceback").format_exc()[-600:])
finally:
    proc.terminate()
    with __import__("contextlib").suppress(Exception):
        proc.wait(timeout=10)
    shutil.rmtree(TMP, ignore_errors=True)

print()
if MODE:
    want = PLANTS[MODE][0] if isinstance(PLANTS[MODE][0], tuple) else (PLANTS[MODE][0],)
    red = {s for s, _ in FAILS}
    ok = all(any(r.startswith(w + " ") for r in red) for w in want)
    print(("PERTURB OK (%s) — red: %s" if ok else "PERTURB FAILED (%s) — red: %s, wanted %s") % ((MODE, sorted(red)) if ok else (MODE, sorted(red), want)))
    sys.exit(0 if ok else 1)
if FAILS:
    print("FAIL (%d): %s" % (len(FAILS), "; ".join(n for _, n in FAILS[:8])))
    sys.exit(1)
print("ALL PASS")
