#!/usr/bin/env python3
"""The control API's card and windows in a real browser (Settings → Integrations; js/screen-settings.js ControlApiCard): the real
SPA on a real swg-panel-server.

  [1] making     the window opens on «Only its own users»; each ready choice fills the rights, and choosing by hand lets it go;
                 Create sends what is on screen, and the token is shown once, with an address and a check that works
  [2] the list   what each may do in one line, a new token, revoke, the switch — each through its door; the pencil opens the same rights
  [3] hidden     without SWG_CONTROL_API there is no card at all, and the rest of the page is there
  [4] both languages, the desktop page and a phone: every text has its Russian, nothing wider than its window, the console is clean

Run: python3 tests/spa_control_api_render_selftest.py    (0 = pass; SPA_SHOTS=<dir> keeps screenshots)
     --perturb <name>  plants one regression and expects RED on its section (PLANTS)
"""
import base64, http.client, json, os, re, shutil, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from cdp_pipe import Browser, Tab   # noqa: E402

PLANTS = {   # name: (section, anchor, replacement[, file: else js/screen-settings.js])
    "preset": ("[1]", 'aria-pressed=${same(v) === same(f)} onClick=${() => put(v)}', 'aria-pressed=${same(v) === same(f)} onClick=${() => put({})}'),
    "nodes": ("[1]", "      ...(f.nodes && caNodes(f) ? { nodes: f.nodes } : {}) });", "      });"),
    "token": ("[1]", "    if (r.data.token) openModal(", "    if (false) openModal("),
    "unasked": ("[1]", "f.nodes && caNodes(f) ?", "f.nodes ?"),
    "silent": ("[2]", "  try { r = await api.controlAccess(act, body); } catch (e) { r = {", "  r = await api.controlAccess(act, body); try { } catch (e) { r = {"),
    "phone-who": ("[4] on a phone", "& .act-row .act-detail:not(.act-api) { display: none; }", "& .act-row .act-detail { display: none; }", "m/m.css"),
    "said": ("[2]", '(k === "people" && a.own ? ", " + T("only what it created") : "")', '""'),
    "renew": ("[2]", 'const r = await caAct("renew", { id: a.id });', 'const r = { ok: true, data: { token: "x" } };'),
    "switch": ("[2]", 'failed(await caAct("switch", { on: v }));', ""),
    "shown": ("[3]", "  const c = caCfg();\n  if (!c) return null;", "  const c = caCfg() || { on: false, list: [] };"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
SHOTS = os.environ.get("SPA_SHOTS") or ""
FAILS, BAD = [], []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:600]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append(name)


D = tempfile.mkdtemp(prefix="spactl-")
WEB = ROOT
if MODE:
    _sec, _old, _new, _file = (PLANTS[MODE] + ("js/screen-settings.js",))[:4]
    _src = open(os.path.join(ROOT, _file), encoding="utf-8").read()
    if _src.count(_old) != 1:
        print("PERTURB FAILED — anchor for %s matched %d times" % (MODE, _src.count(_old))); sys.exit(1)
    WEB = os.path.join(D, "web"); os.makedirs(WEB)
    for it in os.listdir(ROOT):
        p = os.path.join(ROOT, it)
        if os.path.isdir(p) and it in ("js", "m", "vendor", "fonts", "img", "icons"):
            shutil.copytree(p, os.path.join(WEB, it))
        elif os.path.isfile(p) and (it.endswith((".html", ".js", ".css", ".svg", ".png", ".ico", ".json", ".woff2")) or it == "VERSION"):
            shutil.copy(p, os.path.join(WEB, it))
    open(os.path.join(WEB, _file), "w", encoding="utf-8").write(_src.replace(_old, _new))


class Srv:
    def __init__(self, tag, shown):
        d = os.path.join(D, tag)
        for x in ("state", "conf", "stats"):
            os.makedirs(os.path.join(d, x))
        self.d = d
        json.dump({n: {"id": n, "name": m, "created": 1, "ifaces": {}} for n, m in (("n1", "nl-1"), ("n2", "de-2"))}, open(d + "/state/nodes.json", "w"))
        json.dump({"nodes_path": d + "/state/nodes.json", "roster_path": d + "/state/users.json", "panel_settings_path": d + "/state/panel-settings.json",
                   "config_dir": d + "/conf", "stats_dir": d + "/stats", "store_configs": False}, open(d + "/fleet.json", "w"))
        sk = socket.socket(); sk.bind(("127.0.0.1", 0)); self.port = sk.getsockname()[1]; sk.close()
        env = {k: v for k, v in os.environ.items() if k != "SWG_CONTROL_API"}
        self.p = subprocess.Popen([sys.executable, os.path.join(ROOT, "swg-panel-server")], stdout=open(d + "/log", "w"), stderr=subprocess.STDOUT,
                                  env=dict(env, **({"SWG_CONTROL_API": "1"} if shown else {}), SWG_PANEL_FLEET=d + "/fleet.json", SWG_PANEL_WEB=WEB, SWG_PANEL_HOST="127.0.0.1",
                                           SWG_PANEL_PORT=str(self.port), SWG_PANEL_AUTH="", SWG_PANEL_TLS_CERT="", SWG_PANEL_TLS_KEY="", SWG_PANEL_STATE_TTL="0"))
        for _ in range(600):
            try:
                if self.call("GET", "/api/state")[0] == 200:
                    return
            except OSError:
                pass
            time.sleep(0.1)
        raise RuntimeError("the panel did not start: " + open(d + "/log").read()[-1500:])

    def call(self, method, path, body=None, token=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=60)
        c.request(method, path, body=json.dumps(body) if body is not None else None, headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
        r = c.getresponse(); raw = r.read(); c.close()
        return r.status, json.loads(raw or b"{}")

    def list(self):
        try:
            return json.load(open(self.d + "/state/panel-settings.json"))["api"]["control"]
        except (OSError, KeyError):
            return {"list": []}


A = H = br = None
try:
    A = Srv("on", True)
    H = Srv("off", False)
    br = Browser()
    RU = {}
    for m in re.finditer(r'^\s+"((?:[^"\\]|\\.)*)":\s*"((?:[^"\\]|\\.)*)"', open(os.path.join(ROOT, "js/lang/ru.js"), encoding="utf-8").read(), re.M):
        RU[json.loads('"%s"' % m[1])] = json.loads('"%s"' % m[2])

    def settle(tab, ms=500):
        tab.ev("new Promise(r => setTimeout(r, %d))" % ms, timeout=15)

    def page(srv, lang, phone="", wait="External API"):
        tab = Tab(br)
        w, h = (390, 844) if phone else (1100, 900)
        br.send("Emulation.setDeviceMetricsOverride", {"width": w, "height": h, "deviceScaleFactor": 1.5, "mobile": bool(phone)}, session=tab.s)
        br.send("Page.addScriptToEvaluateOnNewDocument", {"source": "try { localStorage.setItem('swg-lang', %s); localStorage.setItem('swg-ui', %s); } catch (_) {}" % (json.dumps(lang), json.dumps(phone or "d"))}, session=tab.s)
        tab.goto("http://127.0.0.1:%d/#/panel/settings" % srv.port)
        want = (RU[wait] if lang == "ru" else wait).lower()
        ready = "!!document.body && document.body.innerText.toLowerCase().includes(%s) && (%s || !!document.querySelector('#control-api'))" % (json.dumps(want), json.dumps(srv is H))
        for _ in range(300):
            if tab.ev(ready):
                break
            tab.ev("(t => { const b = [...document.querySelectorAll('.setrail-i')].find(x => x.textContent.trim() === t); if (b && !b.classList.contains('on')) b.click(); })(%s)"
                   % json.dumps(RU["Integrations"] if lang == "ru" else "Integrations"))
            time.sleep(0.2)
        settle(tab, 900)
        return tab

    CLICK = """(t => { const o = [...document.querySelectorAll('.overlay.show')].pop() || document.querySelector('#control-api'); if (!o) return false;
      const b = [...o.querySelectorAll('button')].filter(x => x.offsetParent && (x.textContent.trim().startsWith(t) || x.title === t))[0]; if (!b) return false; b.click(); return true; })(%s)"""
    SEG = """(([k, v]) => { const a = [...document.querySelectorAll('.overlay.show .ca-area')][k]; a.querySelectorAll('.seg')[v].click(); return true; })(%s)"""
    TICK = """(t => { const l = [...document.querySelectorAll('.overlay.show label')].find(x => x.textContent.trim().startsWith(t)); if (!l) return false; l.querySelector('input').click(); return true; })(%s)"""
    NAME = """(v => { const i = document.querySelector('.overlay.show .field input'); i.value = v; i.dispatchEvent(new Event('input', { bubbles: true })); return true; })(%s)"""
    LOOK = """(() => { const o = [...document.querySelectorAll('.overlay.show')].pop() || document.createElement('i'); return { seg: [...o.querySelectorAll('.ca-area')].map(a => [...a.querySelectorAll('.seg')].findIndex(b => b.classList.contains('on'))),
      pick: [...o.querySelectorAll('.ca-pick')].map(b => b.classList.contains('on')), tick: [...o.querySelectorAll('.ca-sub input')].map(i => i.checked), text: o.innerText || '' }; })()"""
    WIDE = "[...document.querySelectorAll('.overlay.show .sheet *, #control-api *')].filter(e => e.offsetParent && e.getBoundingClientRect().right > innerWidth + 1).map(e => e.className || e.tagName).slice(0, 4)"
    CARD = "(document.querySelector('#control-api') || {}).innerText || ''"
    go = lambda tab, js, a, ms=350: (tab.ev(js % json.dumps(a)), settle(tab, ms))[0]

    TOK = re.compile(r"swgc_[0-9a-f]{64}")

    def until(f, secs=25):                               # a slow box: wait for what must come, not for a time
        for _ in range(secs * 5):
            if f():
                return True
            time.sleep(0.2)
        return False

    def token(tab, other=""):
        until(lambda: (TOK.search(tab.ev(LOOK)["text"]) or [other])[0] != other)
        text = tab.ev(LOOK)["text"]
        return (TOK.search(text) or [""])[0], text

    def shot(tab, name):
        if SHOTS:
            open(os.path.join(SHOTS, name + ".png"), "wb").write(base64.b64decode(br.send("Page.captureScreenshot", {"format": "png"}, session=tab.s)["data"]))

    def done(tab):
        for e in tab.mine("Runtime.exceptionThrown"):
            BAD.append(json.dumps(e.get("params", {}).get("exceptionDetails", {}))[:300])
        for e in tab.mine("Runtime.consoleAPICalled"):
            if e.get("params", {}).get("type") == "error":
                BAD.append(json.dumps(e.get("params", {}).get("args", []))[:300])
        tab.close()

    print("[1] making an access")
    tab = page(A, "en")
    until(lambda: "No accesses yet." in tab.ev(CARD), 60)
    check("[1] nothing yet: the card says so, and has no switch", "No accesses yet." in tab.ev(CARD) and not tab.ev("!!document.querySelector('#control-api .swt, #control-api input[type=checkbox]')"), tab.ev(CARD))
    go(tab, CLICK, "Add access"); until(lambda: tab.ev(LOOK)["seg"]); l1 = tab.ev(LOOK); shot(tab, "new-en")
    go(tab, CLICK, "The whole panel"); l2 = tab.ev(LOOK)
    go(tab, CLICK, "Only its own users"); go(tab, SEG, [2, 1]); l3 = tab.ev(LOOK)
    check("[1] it opens on the first ready choice; the second fills every right; a right chosen by hand lets both go",
          (l1["seg"], l1["pick"], l1["tick"]) == ([2, 1, 0, 0], [True, False], [True, False]) and (l2["seg"], l2["pick"], l2["tick"]) == ([2, 2, 2, 2], [False, True], [False, False])
          and (l3["seg"], l3["pick"]) == ([2, 1, 1, 0], [False, False]), (l1, l2, l3))
    go(tab, TICK, "Only chosen nodes"); go(tab, NAME, "Telegram bot"); go(tab, CLICK, "Create access"); until(lambda: "Choose at least" in tab.ev(LOOK)["text"]); e1 = tab.ev(LOOK)["text"]
    go(tab, TICK, "nl-1"); go(tab, CLICK, "Create access"); tok, t1 = token(tab); shot(tab, "token-en")
    rec = (A.list()["list"] or [{}])[0]
    check("[1] chosen nodes with none chosen: said in the window, nothing made", "Choose at least one node" in e1, e1[-300:])
    check("[1] Create sends what is on screen", rec.get("name") == "Telegram bot" and rec.get("areas") == {"people": "change", "servers": "read", "rules": "read", "panel": "no"} and rec.get("own") is True
          and rec.get("nodes") == ["n1"], rec)
    check("[1] the token is shown with its address and a check, and it opens the API", bool(tok) and "/api/v2/me" in t1 and A.call("GET", "/api/v2/me", token=tok)[0] == 200, t1)
    go(tab, CLICK, "Done", 600)
    check("[1] …and nowhere after that", tok not in tab.ev("document.documentElement.innerHTML"))

    go(tab, CLICK, "Add access"); go(tab, TICK, "Only chosen nodes"); go(tab, SEG, [0, 0]); go(tab, SEG, [1, 0]); go(tab, SEG, [2, 2]); go(tab, NAME, "Rules"); l5 = tab.ev(LOOK)
    go(tab, CLICK, "Create access"); tokr, _t = token(tab); extra = next((r for r in A.list()["list"] if r["name"] == "Rules"), {})
    check("[1] chosen nodes are neither asked nor sent for an access that has no nodes to choose", "Only chosen nodes" not in l5["text"] and bool(tokr) and "nodes" not in extra, (l5["text"][-300:], extra))
    go(tab, CLICK, "Done", 600); A.call("POST", "/api/integrations/access/revoke", {"id": extra.get("id")}); until(lambda: "Rules" not in tab.ev(CARD))

    print("[2] the list")                                 # (a panel without a login: an unknown path answers 404)
    c = tab.ev(CARD); shot(tab, "list-en")
    check("[2] what it may do, in one line", "Users and devices: change, only what it created. Nodes and interfaces: read. Routing and blocking: read. Only on nl-1" in c and "used " in c, c)
    go(tab, CLICK, "Edit"); l4 = tab.ev(LOOK)
    check("[2] the pencil opens the same rights, without the ready choices", (l4["seg"], l4["tick"], l4["pick"]) == ([2, 1, 1, 0], [True, True], []), l4)
    go(tab, SEG, [0, 1]); go(tab, CLICK, "Save"); until(lambda: A.list()["list"][0]["areas"]["people"] == "read" and not tab.ev("!!document.querySelector('.overlay.show')"))
    check("[2] …and Save changes them, the token kept", '"people": "read"' in json.dumps(A.call("GET", "/api/v2/me", token=tok)[1]), A.list())
    go(tab, CLICK, "New token"); q = tab.ev(LOOK)["text"]; shot(tab, "renew-en"); go(tab, CLICK, "Make a new token"); tok2, t2 = token(tab)
    check("[2] a new token: asked, shown once, the old one dead", "stops working at once" in q and bool(tok2) and A.call("GET", "/api/v2/me", token=tok2)[0] == 200 and A.call("GET", "/api/v2/me", token=tok)[0] == 404, (q, t2))
    go(tab, CLICK, "Done", 600)
    tab.ev("(() => { window.__f = window.fetch; window.fetch = (u, o) => String(u).includes('/integrations/access/') ? Promise.reject(new TypeError('gone')) : window.__f(u, o); return true; })()")
    go(tab, CLICK, "Edit"); go(tab, CLICK, "Save"); until(lambda: "did not answer" in tab.ev(LOOK)["text"], 8); q = tab.ev(LOOK)["text"]
    able = tab.ev("[...document.querySelectorAll('.overlay.show button')].some(b => b.textContent.trim() === 'Save' && !b.disabled)")
    go(tab, CLICK, "Cancel", 600); tab.ev("(() => { window.fetch = window.__f; return true; })()")
    check("[2] the panel does not answer: said in the window, and Save works again", "did not answer" in q and able, q[-300:])
    tab.ev("(() => { const s = document.querySelector('#control-api .turnhead input, #control-api .turnhead button, #control-api .turnhead [role=switch]'); s.click(); return true; })()"); until(lambda: "The control API is off" in tab.ev(CARD))
    check("[2] the switch stops every access, keeps them, and the card says so", A.list().get("on") is False and A.call("GET", "/api/v2/me", token=tok2)[0] == 404 and "The control API is off" in tab.ev(CARD), (A.list(), tab.ev(CARD)))
    shot(tab, "off-en")
    go(tab, CLICK, "Revoke"); q = tab.ev(LOOK)["text"]; shot(tab, "revoke-en"); go(tab, CLICK, "Revoke"); until(lambda: not A.list()["list"])
    check("[2] revoke: asked, then gone", "it created stay" in q and A.list()["list"] == [], (q, A.list()))
    done(tab)

    print("[3] not shown")
    tab = page(H, "en")
    check("[3] no card, and the page below it is whole", tab.ev(CARD) == "" and "Control API" not in tab.ev("document.body.innerText") and "Access tokens" in tab.ev("document.body.textContent"))
    done(tab)

    print("[4] both languages, a phone")
    for who in ({"name": "Бот", "areas": {"people": "change", "servers": "read"}, "own": True}, {"name": "All", "areas": {k: "change" for k in ("people", "servers", "rules", "panel")}}):
        A.call("POST", "/api/integrations/access/save", who)
    KEYS = [k for k in re.findall(r'\bT\("((?:[^"\\]|\\.)*)"', open(os.path.join(ROOT, "js/screen-settings.js"), encoding="utf-8").read().split("the control API (docs/")[1].split("export function IntegrationsSettings")[0])]
    check("[4] every text has its Russian (%d)" % len(KEYS), len(KEYS) > 50 and not [k for k in KEYS if k not in RU], [k for k in KEYS if k not in RU])
    for lang, phone in (("en", "m"), ("ru", ""), ("ru", "m"), ("ru", "d")):   # the phone UI, and the desktop one in a window as narrow
        tab = page(A, lang, phone); tag = lang + ({"m": "-phone", "d": "-narrow"}.get(phone, ""))
        t = lambda s: RU[s] if lang == "ru" else s
        w1 = tab.ev(WIDE); shot(tab, "list-" + tag)
        go(tab, CLICK, t("Add access")); go(tab, TICK, t("Only chosen nodes")); w2 = tab.ev(WIDE); txt = tab.ev(LOOK)["text"]; shot(tab, "new-" + tag)
        check("[4] %s: the card and the window fit, and the window is in its language" % tag, not w1 and not w2 and t("What it may do").lower() in txt.lower() and t("Changes everything") in tab.ev(CARD), (w1, w2, txt[:200]))
        done(tab)
    who = A.call("POST", "/api/integrations/access/save", {"name": "Telegram bot with a long name", "areas": {"people": "change"}})[1]["data"]["token"]
    A.call("POST", "/api/integrations/access/switch", {"on": True})
    made = A.call("POST", "/api/v2/users", {"name": "Anna Petrova"}, token=who)[0]
    tab = page(A, "en", "m"); tab.ev("(() => { location.hash = '#/activity'; return true; })()")
    SEEN = "(() => { const r = [...document.querySelectorAll('.acthist .act-row')].find(x => x.textContent.includes('Anna Petrova')); if (!r) return null; const b = r.querySelector('.act-api'), n = r.querySelector('.act-name'); return { by: !!b && b.offsetWidth > 40 && b.innerText, name: n.offsetWidth, wide: document.documentElement.scrollWidth > innerWidth + 1 }; })()"
    until(lambda: tab.ev(SEEN)); e4 = tab.ev(SEEN); until(lambda: tab.ev("document.querySelector('.acthist .act-row').scrollLeft === 0")); shot(tab, "history-phone")   # the first row shows its swipe, then comes back
    check("[4] on a phone the history says a change came through the API, and by whom", made == 201 and bool(e4) and "via the API" in (e4["by"] or "") and e4["name"] > 40 and not e4["wide"], (made, e4))
    tab.ev("(() => { location.hash = '#/'; return true; })()"); until(lambda: tab.ev("!!document.querySelector('.actlist .act-api')")); tab.ev("(() => { document.querySelector('.actlist .act-api').scrollIntoView({ block: 'center' }); return true; })()"); settle(tab); shot(tab, "overview-phone")
    done(tab)
    check("[4] the console is clean", not BAD, BAD[:3])
finally:
    for x in (A, H):
        if x:
            x.p.terminate()
    if br:
        br.close()
    shutil.rmtree(D, ignore_errors=True)
if MODE:
    hit = [f for f in FAILS if f.startswith(PLANTS[MODE][0])]
    print("\nperturb %s: %s" % (MODE, "caught" if hit else "NOT CAUGHT")); sys.exit(0 if hit else 1)
print("\n%s" % ("ALL PASS" if not FAILS else "%d FAILED" % len(FAILS)))
sys.exit(1 if FAILS else 0)
