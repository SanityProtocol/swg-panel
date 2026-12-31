#!/usr/bin/env python3
"""Self-test — a node's slow program download, the panel's half (1.8.14 card 17, docs/NODE-DOWNLOADS-1814-DESIGN.md §3).

A node says in its snapshot which programs are on their way ("fetch": server or proxy -> "" while one downloads, else why the
last try failed). A real panel on loopback, two nodes: nnew reports it, nold (1.8.13) does not.

  [1] errors    what the node says of a download is in its own field alone, any other error stays (the node decides which it is,
                node_downloads_selftest); a field of another shape is dropped, never refused; the nodes API hands the field to
                the screens, a failed download not while the node's server is being worked on (card 14 holds the command errors the same way)
  [2] proxy     a new proxy's request: its 240 s count from the END of the download, a failed download's wait included; a
                1.8.13 node's request ends after 240 s as before, and so does a failover node's copy whose download fails
  [3] take-over its 5 minutes count from the end of the download too; one whose download fails is tried for an hour, then given up
                with that reason. A WDTT one the same; one its node refused is given up with the node's reason, and its record goes
                (left, the node would install a new server on that name) unless the node reports the server. A 1.8.13 node is not asked
  [4] app       a server that runs reads «running» while its new version downloads or could not be; a new one «starting»;
                any other error is still «failed», and so is a line switch whose download failed

Run: python3 tests/node_downloads_panel_selftest.py   (0 = pass)
     --plant NAME    the defect it names, planted → RED  (names: see PLANTS)
"""
import contextlib, importlib.machinery, importlib.util, json, os, shutil, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")
for k in [k for k in os.environ if k.lower().endswith("_proxy")]:
    os.environ.pop(k)                             # a desktop's proxy would stand between this and 127.0.0.1
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else ""
PLANTS = {
    "hideerr":  ('        snap["fetch"] = {str(k): v[:300] for k', '        [snap["cmd_errors"].pop(k, None) for k in _f if isinstance(snap.get("cmd_errors"), dict)]\n        snap["fetch"] = {str(k): v[:300] for k'),
    "foprob":   (' or any((bsnap.get("fetch") or {}).values()):', ":"),
    "shape":    ("if isinstance(v, str)} if isinstance(_f, dict) else {}", "if isinstance(v, str)}"),
    "noapi":    ('(lambda f: {"fetch": f} if f else {})', "(lambda f: {})"),
    "atrest":   ('(lambda f: {"fetch": f} if f else {})', '(lambda f: {"fetch": f})'),
    "heldfail": (" if not v or not _proc_inprogress(_work)}", "}"),
    "from0":    ("done = svc in tps or _fetch_age(nid, svc, req.get(\"at\"), now_ts) > 240", "done = svc in tps or age > 240"),
    "failends": ('            if not _why or (_k in (node.get("turn") or {}) and not node.get("failover_of")):', "            if not _why:"),
    "copyheld": (' and not node.get("failover_of")):', "):"),
    "take0":    ("                    if _fetch_age(nid, _ifn, _aat) <= PROC_GRACE or", "                    if time.time() - _aat <= PROC_GRACE or"),
    "takeonce": (" or (_dlw and time.time() - _aat <= TAKE_DL_S):", ":"),
    "takeheld": ("(_dlw and time.time() - _aat <= TAKE_DL_S)", "_dlw"),
    "takewhy":  ("i=_ifn) if _dlw else _proc_msg(", "i=_ifn) if False else _proc_msg("),
    "takerefused": ("i=_ifn) if _why else {", "i=_ifn) if False else {"),
    "wtakedl":  ('                    _dlw = (snap.get("fetch") or {}).get(_ifn) or ""\n', '                    _dlw = (snap.get("fetch") or {}).get(_ifn) or "" if _kind == "csqtt" else ""\n'),
    "wtakekept": ('                    _st.pop(_ifn, None)\n', '                    if _kind == "csqtt": _st.pop(_ifn, None)\n'),
    "wtakewait": ('_wov.get("adopt_foreign") and _wifn in _wsnap:', '_wov.get("adopt_foreign") and (_wsnap.get(_wifn) or {}).get("server_pub"):'),
    "takeold":  ('        if _snap and not _snap.get("wdtt_takeover_safe"):\n', '        if False:\n'),
    "seenany":  (' and _wr.get("active") == "active" and _wr.get("server_pub") ', ' and _wr.get("server_pub") '),
    "seenonce": ('                    if _wov.get("adopted") != _was:', '                    if not _wov.get("adopted"):'),
    "seenusers": ('bool(_wr.get("passwords") or (_wov.get("adopted") or {}).get("users"))', 'bool(_wr.get("passwords"))'),
    "seenold":  ('        if not (snap or {}).get("wdtt_takeover_safe"): merged.pop("adopted", None)', '        if False: pass'),
    "seenkept": ('        nodes[nid]["wdtt"][iface]["adopted"] = {"over": True}', '        nodes[nid]["wdtt"][iface].pop("adopted", None)'),
    "seenover": ('        if fresh or (inst.get("adopted") or {}).get("over"):', '        if fresh:'),
    "seenall":  ('if (_wov.get("adopt_config_dir") or _wov.get("identity_path")) and _wr', 'if _wr'),
    "appfail":  ("    elif err:\n        state = \"failed\"\n    elif row.get", "    elif err or why:\n        state, err = \"failed\", err or why\n    elif row.get"),
    "appall":   ("    elif err:\n        state = \"failed\"\n    elif row.get", "    elif False:\n        state = \"failed\"\n    elif row.get"),
    "appline":  ("    elif why:\n        state, err = \"failed\", why\n", ""),
}
FAILS = []
def section(s): print("\n" + s, flush=True)
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail != "" and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)

TMP = tempfile.mkdtemp(prefix="node-downloads-panel-")
src = open(SERVER, encoding="utf-8").read()
if PLANT:
    a, b = PLANTS[PLANT]
    assert src.count(a) == 1, "plant anchor matched %d times — this run would measure nothing: %s" % (src.count(a), PLANT)
    src = src.replace(a, b)
server = os.path.join(TMP, "swg-panel-server"); open(server, "w", encoding="utf-8").write(src); os.chmod(server, 0o755)
os.makedirs(TMP + "/bin"); open(TMP + "/bin/curl", "w").write("#!/bin/sh\nexit 6\n"); os.chmod(TMP + "/bin/curl", 0o755)   # no GitHub
os.environ["PATH"] = TMP + "/bin" + os.pathsep + os.environ.get("PATH", "")
os.environ["SWG_NO_REEXEC"] = "1"
ld = importlib.machinery.SourceFileLoader("swgpanel_downloads", server)
P = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
with contextlib.suppress(SystemExit):
    ld.exec_module(P)

state = TMP + "/state"; os.makedirs(state); os.makedirs(TMP + "/stats"); NODES = state + "/nodes.json"
json.dump({n: {"id": n, "name": n, "links": {}, "ifaces": {}} for n in ("nnew", "nold")}, open(NODES, "w"))
open(state + "/users.json", "w").write("{}\n")
json.dump({"nodes_path": NODES, "roster_path": state + "/users.json", "stats_dir": TMP + "/stats"}, open(TMP + "/fleet.json", "w"))
sys.path.insert(0, HERE)
from _panel_up import start_panel  # noqa: E402
try:
    proc, PORT = start_panel(server, {**os.environ, "SWG_PANEL_FLEET": TMP + "/fleet.json", "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
                                      "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0"},
                             TMP + "/panel.log")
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
nodes = lambda: json.load(open(NODES))
def put(nid, **kw):
    n = nodes(); n[nid].update(kw)
    json.dump(n, open(NODES + ".tmp", "w")); os.replace(NODES + ".tmp", NODES)

try:
    TOK = {n: req("/api/nodes/rotate", {"id": n})[1]["data"]["token"] for n in ("nnew", "nold")}
    def sync(nid, **kw):
        code, r = req("/api/node/sync", {"snapshot": {"hostname": nid, "generated_at": int(time.time()), "noded_version": "t", "interfaces": {},
                                                      "wdtt": [], "csqtt": [], "turn_proxies": [], **kw}}, TOK[nid])
        return code, r
    def shown(nid):
        d = req("/api/state")[1]; d = d.get("data") or d
        return next(n for n in d["nodes"] if n["id"] == nid)

    section("[1] what is an error")
    code, _ = sync("nnew", cmd_errors={"b": "address already in use", "c": "bad params"}, fetch={"a": "", "b": "no route"})
    n = shown("nnew")
    check("a server's own error stays beside its download", code == 200 and n["cmd_errors"] == {"b": "address already in use", "c": "bad params"}, (code, n["cmd_errors"]))
    check("the screens get the field", n.get("fetch") == {"a": "", "b": "no route"}, n.get("fetch"))
    code, _ = sync("nnew", cmd_errors={"a": "x"}, fetch=["a"])
    check("a field of another shape is dropped, the snapshot taken", code == 200 and shown("nnew")["cmd_errors"] == {"a": "x"} and "fetch" not in shown("nnew"), code)
    sync("nold", cmd_errors={"a": "downloading"})
    check("a 1.8.13 node's words stay as it wrote them", shown("nold")["cmd_errors"] == {"a": "downloading"} and "fetch" not in shown("nold"), shown("nold")["cmd_errors"])

    put("nnew", proc_status={"state": "updating", "at": int(time.time())})
    sync("nnew", cmd_errors={"b": "no route"}, fetch={"a": "", "b": "no route"})
    n = shown("nnew")
    check("while its server is worked on a failed download is held, one that goes on is not", n.get("work") == "updating" and n.get("fetch") == {"a": ""}, (n.get("work"), n.get("fetch")))
    put("nnew", proc_status={})
    sync("nnew", cmd_errors={"b": "no route"}, fetch={"a": "", "b": "no route"})
    n = shown("nnew")
    check("…and after it the reason is there", not n.get("work") and n.get("fetch") == {"a": "", "b": "no route"}, (n.get("work"), n.get("fetch")))

    section("[2] a new proxy's request")
    S = "vk-turn-proxy-WINGS-N-56100"; old = lambda: {S: {"action": "install", "at": int(time.time()) - 400, "listen": "0.0.0.0:56100"}}
    put("nnew", turn=old()); put("nold", turn=old())
    sync("nold")
    check("a 1.8.13 node: over after 240 s, as before", S not in (nodes()["nold"].get("turn") or {}), nodes()["nold"].get("turn"))
    sync("nnew", fetch={S: ""})
    check("while its program downloads it stays open", S in (nodes()["nnew"].get("turn") or {}))
    sync("nnew")
    check("…and right after, the node has its 240 s to install it", S in (nodes()["nnew"].get("turn") or {}))
    S2 = "vk-turn-proxy-WINGS-N-56102"; put("nnew", turn={S2: {"action": "install", "at": int(time.time()) - 400}})
    sync("nnew", fetch={S2: "curl: (28) timed out"})
    check("a download that failed is tried again, so it stays open too", S2 in (nodes()["nnew"].get("turn") or {}))
    S3 = "vk-turn-proxy-WINGS-N-56103"; put("nnew", failover_of="nold", turn={S3: {"action": "install", "at": int(time.time()) - 400}})
    sync("nnew", fetch={S3: "curl: (28) timed out"})
    check("a failover node's copy ends as before: the next one asks for what the primary runs then", S3 not in (nodes()["nnew"].get("turn") or {}), nodes()["nnew"].get("turn"))
    def probs(**kw):
        sync("nnew", **kw); d = req("/api/state")[1]; d = d.get("data") or d
        return [p.get("kind") for n in d["nodes"] for p in ((n.get("failover") or {}).get("problems") or [])]
    got = (probs(fetch={"x": ""}), probs(fetch={"x": "no route"}))
    check("…and its failover row counts a failed download among what the node could not do", "cmd_errors" not in got[0] and "cmd_errors" in got[1], got)
    n = nodes(); n["nnew"].pop("failover_of"); json.dump(n, open(NODES + ".tmp", "w")); os.replace(NODES + ".tmp", NODES)
    now = int(time.time())
    check("…240 s after the last word of it, it ends", P._fetch_age("n", "s", now - 1000, now) > 240 and (P._FETCH_SEEN.update({("n", "s"): now - 100}) or True)
          and P._fetch_age("n", "s", now - 1000, now) == 100 and P._fetch_age("n", "s", now - 1000, now + 200) > 240 and P._fetch_age("n", "s", now - 50, now) == 50)
    put("nnew", turn={}); put("nold", turn={})

    section("[3] a take-over")
    take = lambda net, ago=400: {"adopt_foreign": True, "adopt_at": int(time.time()) - ago, "listen": "0.0.0.0:460%02d" % net, "tun_addr": "10.66.%d.1/24" % net}
    WHY = "GitHub was unreachable from this node: curl: (28) timed out"
    put("nnew", csqtt={"c1": take(71), "c2": take(72)}); put("nold", csqtt={"c1": take(73)})
    sync("nnew", fetch={"c1": "", "c2": WHY}); sync("nold")
    kept = lambda nid, i: bool(((nodes()[nid].get("csqtt") or {}).get(i) or {}).get("adopt_foreign"))
    check("while its program downloads the panel does not give it up", kept("nnew", "c1"), nodes()["nnew"].get("csqtt"))
    check("…nor one whose download failed: the node tries it again 5 minutes later", kept("nnew", "c2"), nodes()["nnew"].get("csqtt"))
    put("nnew", csqtt={"c2": take(72, 3700)}, proc_status={}); sync("nnew", fetch={"c2": WHY})
    ps = nodes()["nnew"].get("proc_status") or {}; said = ps.get("err", "")
    check("…after an hour it is given up, and says why, not «stop that server»", not kept("nnew", "c2") and WHY in said and "Stop it" not in said, (nodes()["nnew"].get("csqtt"), said))
    check("…in Russian too: its words are in the catalog", bool(ps.get("err_key")) and '"%s":' % ps["err_key"] in open(ROOT + "/js/lang/ru.js", encoding="utf-8").read(), ps)
    put("nnew", csqtt={"c3": take(74)}, proc_status={}); sync("nnew", cmd_errors={"c3": "couldn't stop the existing csqtt server"})
    check("…one that waits for something else has its 5 minutes", not kept("nnew", "c3"), nodes()["nnew"].get("csqtt"))
    check("…and a 1.8.13 node's, as before", not kept("nold", "c1"), nodes()["nold"].get("csqtt"))
    wtake = lambda net, ago=400: {"adopt_foreign": True, "adopt_at": int(time.time()) - ago, "listen": "0.0.0.0:560%02d" % net, "wg_addr": "10.66.%d.1/24" % net, "fork": "qwdtt"}
    wrec = lambda i: (nodes()["nnew"].get("wdtt") or {}).get(i); RU = open(ROOT + "/js/lang/ru.js", encoding="utf-8").read()
    NO = "refused: no key file at /srv/wg-keys.dat — nothing was changed"
    put("nnew", csqtt={}, wdtt={"w1": wtake(81), "w2": wtake(82), "w3": wtake(83, 100)}, proc_status={})
    _, r = sync("nnew", fetch={"w1": "", "w2": WHY}, cmd_errors={"w3": NO})
    check("a WDTT one waits for its download too, a failed one's next try included, and a refused one has its 5 minutes", all((wrec(i) or {}).get("adopt_foreign") for i in ("w1", "w2", "w3"))
          and (r["wdtt"].get("w3") or {}).get("adopt_at") and not nodes()["nnew"].get("proc_status"), (nodes()["nnew"].get("wdtt"), nodes()["nnew"].get("proc_status")))
    put("nnew", wdtt={"w2": wtake(82, 3700)}); _, r = sync("nnew", fetch={"w2": WHY}); ps = nodes()["nnew"].get("proc_status") or {}
    check("…after an hour the failed one is given up with that reason, and its record goes", wrec("w2") is None and "w2" not in (r.get("wdtt") or {}) and WHY in ps.get("err", "")
          and "WDTT server on w2" in ps["err"] and "Stop it" not in ps["err"] and '"%s":' % ps.get("err_key") in RU, (wrec("w2"), r.get("wdtt"), ps))
    put("nnew", wdtt={"w3": wtake(83)}, proc_status={}); _, r = sync("nnew", cmd_errors={"w3": NO}); ps = nodes()["nnew"].get("proc_status") or {}
    check("a WDTT one its node refused: after 5 minutes given up with the node's reason, never «stop that server», and its record goes", wrec("w3") is None and "w3" not in (r.get("wdtt") or {})
          and NO in ps.get("err", "") and "Stop it" not in ps["err"] and '"%s":' % ps.get("err_key") in RU, (wrec("w3"), r.get("wdtt"), ps))
    put("nnew", wdtt={"w5": wtake(85), "w6": wtake(86, 100)}, proc_status={})
    sync("nnew", cmd_errors={"w5": "the service did not stay up", "w6": "still running"}, wdtt=[{"iface": i, "server_pub": ""} for i in ("w5", "w6")])
    check("…one the node reports is taken over, whether ours does not start or the old one would not go: no give-up, never «nothing was taken over»", all(wrec(i) is not None and "adopt_foreign" not in wrec(i) for i in ("w5", "w6"))
          and not nodes()["nnew"].get("proc_status"), (nodes()["nnew"].get("wdtt"), nodes()["nnew"].get("proc_status")))
    put("nnew", wdtt={}, proc_status={})
    CAND = [{"name": "w9", "wdtt": {"pid": 1, "config_dir": "/etc/wdtt", "wg_addr": "10.66.99.1/24", "listen": "192.0.2.1:56099", "wg_port": 56098, "adoptable": True}}]
    ask = lambda nid: req("/api/wdtt/adopt", {"node": nid, "iface": "w9", "fork": "qwdtt"})
    sync("nold", iface_candidates=CAND); c0, r0 = ask("nold")
    sync("nnew", iface_candidates=CAND, wdtt_takeover_safe=True); c1, r1 = ask("nnew")
    check("a WDTT take-over is not asked of a 1.8.13 node, which could end it with a new key: update it first, in Russian too", c0 == 400 and r0.get("code") == "node_too_old"
          and "w9" not in (nodes()["nold"].get("wdtt") or {}) and '"%s":' % r0["error"].replace('"', '\\"') in RU, (c0, r0))
    check("…of a node that keeps the old server it is", c1 == 200 and wrec("w9") and wrec("w9").get("adopt_config_dir") == "/etc/wdtt", (c1, r1, wrec("w9")))
    put("nnew", wdtt={})

    section("[3b] a node installed anew: what the panel saw of a taken-over server")
    row = lambda **kw: [dict({"iface": "w1", "active": "active", "server_pub": "PUB1=", "passwords": {"p": {}}}, **kw)]
    base = {"listen": "0.0.0.0:56081", "wg_addr": "10.66.81.1/24", "fork": "qwdtt"}
    new = lambda **kw: put("nnew", wdtt={"w1": dict(base, **(kw or {"adopt_config_dir": "/etc/wdtt"}))})
    seen = lambda: (wrec("w1") or {}).get("adopted")
    new(); sync("nnew", wdtt=row(active="inactive", server_pub="THEIRS=", passwords={})); a = seen(); sync("nnew", wdtt=row(server_pub="")); b = seen()
    check("the key of a server that only holds the name (ours does not run) is not noted, nor an unknown one", a is None and b is None, (a, b))
    sync("nnew", wdtt=row()); a = seen(); sync("nnew", wdtt=row(active="inactive", server_pub="THEIRS=")); b = seen()
    check("…of ours that runs it is: the public key, and that it had users", a == b == {"pub": "PUB1=", "users": True}, (a, b))
    sync("nnew", wdtt=row(server_pub="PUB2=", passwords={}))
    check("it follows a change of the key; that there were users stays, also when all are deleted", seen() == {"pub": "PUB2=", "users": True}, seen())
    _, r = sync("nnew", wdtt_takeover_safe=True); _, r0 = sync("nnew")
    check("a node that has no record of the server is told; an older node's answer has nothing new", (r["wdtt"]["w1"]).get("adopted") == {"pub": "PUB2=", "users": True} and "adopted" not in r0["wdtt"]["w1"], (r["wdtt"], r0["wdtt"]))
    c, _ = req("/api/wdtt/recreate-fresh", {"node": "nnew", "iface": "w1"})
    put("nnew", wdtt_recreate={}); _, r = sync("nnew", wdtt=row(server_pub="NEW="), wdtt_takeover_safe=True); w = r["wdtt"]["w1"]
    check("created again with a new key: the old one is forgotten, and the folder it was taken from is its no more: a node installed anew is not told of either", c == 200
          and not (seen() or {}).get("pub") and "adopted" not in w and "adopt_config_dir" not in w and w["listen"], (c, seen(), w))
    check("…that folder is still not offered as another server", wrec("w1").get("adopt_config_dir") == "/etc/wdtt", wrec("w1"))
    new(identity_path="/srv/k/wg-keys.dat"); sync("nnew", wdtt=row()); a = seen(); new(title="x"); sync("nnew", wdtt=row()); b = seen()
    check("one taken over by its key file's path too; a server that was never taken over has no note", a and a["pub"] == "PUB1=" and b is None, (a, b))
    new(); sync("nnew", wdtt=row()); c, _ = req("/api/wdtt/delete", {"node": "nnew", "iface": "w1"}); a = wrec("w1"); new(); sync("nnew", wdtt=[])
    check("deleted and taken over again: nothing is left of the note", c == 200 and a is None and seen() is None, (c, a, seen()))
    put("nnew", wdtt={}, wdtt_delete={})

    section("[4] the app")
    st = lambda row, **snap: P._app_server_view({"line": "2.5", "listen": "0.0.0.0:46000"}, {"csqtt": [dict({"iface": "c1", "line": "2.5", "version": "2.5.3"}, **row)], **snap}, "c1")
    run = {"active": "active"}
    got = [st(run, fetch={"c1": ""})["state"], st(run, fetch={"c1": "no route"})["state"]]
    check("a server that runs is running while its new version downloads, and when it could not be", got == ["running", "running"], got)
    check("a new one is starting", st({"active": "inactive"}, fetch={"c1": ""})["state"] == "starting", st({"active": "inactive"}, fetch={"c1": ""}))
    e = st({"active": "active", "line": "2.1"}, fetch={"c1": "no route"})
    check("a line switch whose download failed is failed, with the reason", e["state"] == "failed" and "no route" in e.get("reason", ""), e)
    e = st({"active": "inactive"}, fetch={"c1": "no route"})
    check("a new one whose download failed is failed, with the reason", e["state"] == "failed" and e.get("reason") == "no route", e)
    e = st(run, cmd_errors={"c1": "bad params"})
    check("any other error is failed, with its reason", e["state"] == "failed" and e.get("reason") == "bad params", e)
except Exception as e:                            # a defect that raises is a check that could not pass: said as one
    import traceback; traceback.print_exc()
    check("the run reached its end", False, "%s: %s" % (type(e).__name__, e))
finally:
    proc.terminate()
    try: proc.wait(5)
    except Exception: proc.kill()
    shutil.rmtree(TMP, ignore_errors=True)

print()
if FAILS:
    print("FAIL (%d): %s" % (len(FAILS), "; ".join(FAILS)))
    sys.exit(1)
print("ALL PASS" + (" — but plant %r was planted and should have gone RED" % PLANT if PLANT else ""))
sys.exit(2 if PLANT else 0)
