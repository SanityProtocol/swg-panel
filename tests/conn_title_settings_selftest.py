"""Self-test — the «Connection title» setting is saved as sent, reaches the subscription page, and is absent until set
(1.8.13 card connection-titles; docs/CONNECTION-TITLES-PLAN.md D1).

The template (`conn_title`) is made into each link's title in the browser (turn-artifacts.js connTitle, gated by
tests/spa_conn_title_selftest.mjs); this holds the two hops that carry it there from Settings:

  [1] a panel that never set it stores nothing and serves nothing: no key in panel-settings.json, in the poll's
      panel_settings, or in subs/serve.json — absent means the default ({device}), which lives in the JS maker alone
  [2] a save that does not send the key (an SPA cached from before the setting) leaves it as it was — absent stays
      absent, a stored one stays
  [3] a save that sends it stores it as sent, a tab or line break a space (dropped, it would join the two names beside
      it — the browser's maker squeezes whitespace before it drops control characters), other control characters
      dropped, at most 200 characters; "" (no title) is
      stored as "" — not as absent, which would bring the default back; a value that is not a string (null, a number, an
      object) is not a template and leaves the stored one as it was
  [4] serve.json carries what is stored, "" included, and swg-sub's page data hands it to the page only when it is there

Run: python3 tests/conn_title_settings_selftest.py        (0 = pass)
     --perturb keep   the save ignores the key                        → RED in [2] [3] [4]
     --perturb empty  the save turns "" into absent                   → RED in [3] [4]
     --perturb join   a tab or line break is dropped, not a space      → RED in [3]
     --perturb serve  write_sub_serve leaves the key out              → RED in [4]
     --perturb sub    swg-sub leaves the key out of the page's data   → RED in [4]
"""
import hashlib, importlib.machinery, importlib.util, json, os, socket, subprocess, sys, tempfile, time
import urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER = os.path.join(ROOT, "swg-panel-server")
SUBSRV = os.path.join(ROOT, "swg-sub")

PLANTS = {   # name: (file, anchor, replacement)
    "keep": (SERVER, '        if isinstance(incoming.get("conn_title"), str):   # «Connection title»',
                     '        if False:   # «Connection title»'),
    "empty": (SERVER, '            cur["conn_title"] = re.sub(r"[\\x00-\\x1f\\x7f-\\x9f]", "", re.sub(r"[\\t\\n\\v\\f\\r]", " ", incoming["conn_title"]))[:200]',
                      '            cur["conn_title"] = re.sub(r"[\\x00-\\x1f\\x7f-\\x9f]", "", re.sub(r"[\\t\\n\\v\\f\\r]", " ", incoming["conn_title"]))[:200]\n'
                      '            if not cur["conn_title"]:\n                cur.pop("conn_title")'),
    "join": (SERVER, 're.sub(r"[\\x00-\\x1f\\x7f-\\x9f]", "", re.sub(r"[\\t\\n\\v\\f\\r]", " ", incoming["conn_title"]))[:200]',
                     're.sub(r"[\\x00-\\x1f\\x7f-\\x9f]", "", incoming["conn_title"])[:200]'),
    "serve": (SERVER, '           **({"conn_title": ps["conn_title"]} if isinstance(ps.get("conn_title"), str) else {}),',
                      '           **{},'),
    "sub": (SUBSRV, '            **({"conn_title": subs["conn_title"]} if isinstance(subs.get("conn_title"), str) else {}),',
                    '            **{},'),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else None

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:260]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append(name)

TMP = tempfile.mkdtemp(prefix="conn-title-")
server, subsrv = SERVER, SUBSRV
if MODE:
    f, old, new = PLANTS[MODE]
    src = open(f, encoding="utf-8").read()
    assert src.count(old) == 1, "plant anchor for %s matched %d times — this run would measure nothing" % (MODE, src.count(old))
    planted = os.path.join(TMP, os.path.basename(f))
    open(planted, "w", encoding="utf-8").write(src.replace(old, new))
    if f == SERVER:
        server = planted
    else:
        subsrv = planted


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

state = os.path.join(TMP, "state"); os.makedirs(state); stats = os.path.join(TMP, "stats"); os.makedirs(stats)
NODES = os.path.join(state, "nodes.json"); ROSTER = os.path.join(state, "users.json")
PSET = os.path.join(state, "panel-settings.json"); SERVE = os.path.join(state, "subs", "serve.json")
json.dump({}, open(NODES, "w"))
json.dump({"users": {"u1": {"name": "Мария"}}, "peers": {}}, open(ROSTER, "w"))
fleet = os.path.join(TMP, "fleet.json")
json.dump({"nodes_path": NODES, "roster_path": ROSTER, "stats_dir": stats}, open(fleet, "w"))
PORT = free_port()
log = open(os.path.join(TMP, "panel.log"), "w+")
env = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
proc = subprocess.Popen([sys.executable, server], stdout=log, stderr=subprocess.STDOUT,
                        env={**env, "SWG_PANEL_FLEET": fleet, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1",
                             "SWG_PANEL_PORT": str(PORT), "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "",
                             "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0", "SWG_NO_REEXEC": "1"})


def req(path, data=None):
    r = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, path),
                               data=json.dumps(data).encode() if data is not None else None,
                               headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, {"raw": e.read()[:200]}


def polled():
    """The poll's panel_settings (/api/state answers {ok, data}); None when the answer carries none at all."""
    d = req("/api/state")[1]
    return (d.get("data") if isinstance(d.get("data"), dict) else d).get("panel_settings")


def stored():
    return json.load(open(PSET)) if os.path.exists(PSET) else {}


def served():
    return json.load(open(SERVE)) if os.path.exists(SERVE) else {}


def page():
    """swg-sub's page data for user u1, read from the files the panel wrote (a fresh module: no read cache between cases)."""
    l = importlib.machinery.SourceFileLoader("swgsub_ct%d" % time.monotonic_ns(), subsrv)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(l.name, l))
    l.exec_module(m)
    sv = served(); sv["enabled"] = True
    json.dump(sv, open(SERVE, "w"))
    json.dump({"u1": {"enabled": True, "token_sha": hashlib.sha256(b"tok").hexdigest()}}, open(os.path.join(state, "subs", "users.json"), "w"))
    return m.read_data(m.State({"roster_path": ROSTER, "nodes_path": NODES, "stats_dir": stats}), "tok") or {}


try:
    for _ in range(300):
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/healthz" % PORT, timeout=2); break
        except Exception:
            if proc.poll() is not None:
                sys.exit("panel exited: " + open(log.name).read()[-2000:])
            time.sleep(0.1)

    print("[1] never set: stored nowhere, served nowhere")
    req("/api/panel/settings", {"vk_link": ""})      # any save: the settings file and serve.json are written
    check("panel-settings.json has no conn_title", "conn_title" not in stored(), stored().get("conn_title"))
    check("the poll's panel_settings has none", isinstance(polled(), dict) and "conn_title" not in polled(), polled())
    check("serve.json has none", os.path.exists(SERVE) and "conn_title" not in served(), served())
    check("the page's data has none (the default is the page's own)", "conn_title" not in page())

    print("\n[2] a save without the key leaves it as it was")
    req("/api/panel/settings", {"vk_link": "https://vk.com/call/join/abc"})
    check("absent stays absent", "conn_title" not in stored())
    req("/api/panel/settings", {"conn_title": "{device} · {node}"})
    req("/api/panel/settings", {"vk_link": ""})
    check("a stored one stays", stored().get("conn_title") == "{device} · {node}", stored().get("conn_title"))
    for junk in (None, 5, {"a": 1}, ["x"]):
        req("/api/panel/settings", {"conn_title": junk})
    check("null, a number, an object, a list: not a template — the stored one stays", stored().get("conn_title") == "{device} · {node}", stored().get("conn_title"))

    print("\n[3] a save that sends it")
    req("/api/panel/settings", {"conn_title": "{device}\t{node}\n\x01· {iface}\x7f"})
    check("stored as sent, a tab or line break a space (not two names joined), other control characters gone",
          stored().get("conn_title") == "{device} {node} · {iface}", repr(stored().get("conn_title")))
    req("/api/panel/settings", {"conn_title": "Ж" * 300})
    check("at most 200 characters", stored().get("conn_title") == "Ж" * 200, len(stored().get("conn_title") or ""))
    req("/api/panel/settings", {"conn_title": ""})
    check("\"\" stored as \"\" (no title), not as absent", "conn_title" in stored() and stored()["conn_title"] == "", stored())
    check("the poll carries it", (polled() or {}).get("conn_title") == "", polled())

    print("\n[4] serve.json and the page's data carry it")
    check("serve.json: \"\"", served().get("conn_title") == "", served())
    check("the page's data: \"\"", page().get("conn_title") == "", page().get("conn_title", "(absent)"))
    req("/api/panel/settings", {"conn_title": "{user}: {device}"})
    check("serve.json: the template", served().get("conn_title") == "{user}: {device}", served())
    check("the page's data: the template", page().get("conn_title") == "{user}: {device}", page().get("conn_title", "(absent)"))
finally:
    proc.terminate()
    try:
        proc.wait(10)
    except Exception:
        proc.kill()

print()
if MODE:
    ok = bool(FAILS)
    print(("PERTURB OK (%s) — %d checks went red" % (MODE, len(FAILS))) if ok else "PERTURB FAILED — %s left every check green" % MODE)
    sys.exit(0 if ok else 1)
print("ALL PASS" if not FAILS else "FAIL: " + ", ".join(FAILS))
sys.exit(1 if FAILS else 0)
