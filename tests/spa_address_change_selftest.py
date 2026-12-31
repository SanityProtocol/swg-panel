#!/usr/bin/env python3
"""A change of the panel's address on the screen (docs/ACCESS-STAGED-1814-DESIGN.md §10): the REAL app in a REAL browser against
the REAL panel, which stands behind a "reverse proxy" (plain HTTP on the loopback), so its port and its name can move here.

  [1] a new port: Save draws the one card instead of the form, the settings are not touched; the check from the old port is
      refused in words; another screen carries the thin bar, whose button leads back; a second tab draws the same card;
      confirmed in a tab on the new port, the settings are saved and every tab's form shows them
  [2] Cancel: nothing was saved, and what was typed is still in the form
  [3] a new name: the card's link opens the new address, and that alone finishes it
  [4] every state, in English and Russian, on a desktop and a phone: its own words, its own buttons, nothing cut or left in English
  [5] a tab that is ON the new address confirms by itself, a tab of a private console never does; the link's page asks again
      while a container is not through its restart
  [6] a tab whose address stopped answering says where the panel is
  [7] the panel's port open past the proxy: Overview's notice, its button to the form with 127.0.0.1 filled in, and hidden for good

Needs google-chrome (or $CHROME). SPA_SHOTS=<dir> keeps the pictures.
Run: python3 tests/spa_address_change_selftest.py      (0 = pass)
     --perturb [name]   each planted fault, or the one named, in a copy of the app, and expects red
"""
import base64, http.client, json, os, re, shutil, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from cdp_pipe import Browser, Tab, CHROME   # noqa: E402

SHOTS = os.environ.get("SPA_SHOTS")
PLANTS = {   # name: (file, old, new)
    "the form stays beside the card": ("js/screen-settings.js", "  if (pend) return html`<${AddrChange} c=${pend}/>`;\n", ""),
    "a cancelled change takes the typed values": ("js/screen-settings.js", "    if (JSON.stringify(accForm(Store.panelSettings.access)) !==", "    if (over) resyncFromStore();\n    if (JSON.stringify(accForm(Store.panelSettings.access)) !=="),
    "another tab's typed values are lost": ("js/screen-settings.js", "resyncFromStore(true) && over)", "resyncFromStore() && over)"),
    "a finished change is not shown in the form": ("js/screen-settings.js", "resyncFromStore(true) && over)", "over)"),
    "no bar on the other screens": ("app.js", "const bar = c || (pend && !pend.page_only && !onCard);", "const bar = c;"),
    "a tab on the new address does not confirm": ("app.js", "    if (!(c.url_moved ? hereIs(_parseAddr(c.url) || {}) : c.form === \"docker\" || (c.beside && (_parseAddr(c.url) || {}).host === location.hostname))) return;\n", "    return;\n"),
    "a private console confirms by itself": ("app.js", "if (!c || c.tunnel || proved", "if (!c || proved"),
    "the link gives up at the first not ready": ("app.js", "if (!r || r.code !== \"not_ready\" || Date.now() > end) break;", "break;"),
    "a reboot is taken for a move": ("app.js", "c || !sawMove ? null :", "c ? null :"),
    "another try sends the whole address": ("js/screen-settings.js", 'api.post("/api/access/apply", want)', 'api.post("/api/access/apply", { panel: ((Store.panelSettings || {}).access || {}).panel, ...want })'),
    "a refused try closes the card": ("js/screen-settings.js", "    setBusy(true); setMsg(null);\n    const r = await api.post(\"/api/access/apply\"", "    setBusy(true); setMsg(null); ACC_SEEN.at = last;\n    const r = await api.post(\"/api/access/apply\""),
    "a silent tab says nothing": ("app.js", "const to = Store.missed > 3 ?", "const to = false ?"),
    "Cancel offered while it cannot be taken": ("js/screen-settings.js", "[\"page\", \"back\", \"stuck\"].includes(c.state) ? null", "false ? null"),
    "own TLS stays on loopback": ("js/screen-settings.js", "else if (on && _isLoopback(pHost)) setPHost(\"0.0.0.0\");", ""),
    "plain HTTP stays on every address": ("js/screen-settings.js", "if (pHost === \"0.0.0.0\" && _isLoopback(orig.pHost)) setPHost(orig.pHost);", ""),
    "the address keeps the internal port": ("js/screen-settings.js", "if (pUrl === withUrlPort(orig.pUrl, pPort)) setPUrl(orig.pUrl);", ""),
    "a file named keeps loopback": ("js/screen-settings.js", "hostFollows(mode, e.target.value); ", ""),
    "an arrow where no proxy was": ("js/screen-settings.js", "inner && !c.flip ?", "inner ?"),
    "a closing port waits for a click": ("app.js", 'c.form === "docker" || (c.beside && (_parseAddr(c.url) || {}).host === location.hostname))', 'c.form === "docker")'),
    "the notice's button fills nothing in": ("js/ui.js", "_pendingLocal = true; ", ""),
    "…or for every later visit": ("js/ui.js", "_pendingLocal = false; return v;", "return v;"),
    "on a phone the notice is laid out as a row of cells": ("m/m.css", "  & .attn-row.openport { display: flex; overflow: visible; }", ""),
    "hidden is not told to the panel": ("js/screen-overview.js", "{ open_port_ok: true }", "{}"),
    "a closing port asks to re-point the proxy": ("js/screen-settings.js", "${closesPort() ?", "${false ?"),
    "the reason is not shown": ("js/screen-settings.js", "${Store.accessLast ? html", "${false ? html"),
    "a tunnel's tab confirms a closing port": ("app.js", "(c.beside && (_parseAddr(c.url) || {}).host === location.hostname)", "c.beside"),
    "a refused confirmation is not tried again": ("app.js", 'if (c.beside && r && r.ok === false) proved.current = ""; else return', "return"),
    "a closing port's card asks to re-point the proxy": ("js/screen-settings.js", ": c.beside ? T(", ": false ? T("),
    "…and promises an end by itself where no tab can bring it": ("js/screen-settings.js", '(c.tunnel || !c.url ? "" :', '(false ? "" :'),
    "a saved address with the inner port keeps the tab silent": ("app.js", "(_parseAddr(c.url) || {}).host === location.hostname", "hereIs(_parseAddr(c.url) || {})"),
    "opening it again asks to re-point the proxy": ("js/screen-settings.js", ": opensPort() ? null", ": false ? null"),
}
if "--perturb" in sys.argv:
    from concurrent.futures import ThreadPoolExecutor
    def plant(p):
        name, (f, old, new) = p
        web = tempfile.mkdtemp(prefix="addr-plant-")
        shutil.copytree(ROOT, web, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git", "docs", "tests", "dryrun", ".campaign", "swg-*", "*.sh"))
        src = open(os.path.join(ROOT, f)).read()
        if src.count(old) != 1:
            print("  FAIL anchor not found once: " + name, flush=True); return 1
        open(os.path.join(web, f), "w").write(src.replace(old, new))
        r = subprocess.run([sys.executable, os.path.abspath(__file__)], env=dict(os.environ, SWG_ADDR_WEB=web, SPA_SHOTS=""), capture_output=True, text=True)
        red = [x for x in r.stdout.splitlines() if x.startswith("  FAIL")]
        print(("  caught  " if red else "  MISSED  ") + name + ("  — " + red[0][7:120] if red else ""), flush=True)
        shutil.rmtree(web, ignore_errors=True)
        return not red
    one = sys.argv[sys.argv.index("--perturb") + 1] if sys.argv[-1] != "--perturb" else ""       # none named: all of them
    todo = [p for p in PLANTS.items() if one in ("", p[0])]
    with ThreadPoolExecutor(4) as ex:                       # each a panel and a browser of its own
        bad = sum(ex.map(plant, todo)) + (not todo)
    print("PERTURB OK — %d planted" % len(todo) if not bad else "PERTURB FAILED — %d" % bad)
    sys.exit(1 if bad else 0)

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + ("" if ok else "  — " + str(detail)[:400]), flush=True)
    if not ok:
        FAILS.append(name)

if not CHROME:
    print("  FAIL no Chrome/Chromium (set $CHROME) — this gate cannot run, which is not a pass"); sys.exit(1)

def free():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

WEB = os.environ.get("SWG_ADDR_WEB") or ROOT
D = tempfile.mkdtemp(prefix="spa-addr-")
P1, P2, P3 = free(), free(), free()
for d in ("state", "conf", "stats"):
    os.makedirs(os.path.join(D, d))
SETTINGS, PEND = D + "/state/panel-settings.json", D + "/state/panel-access-pending.json"
json.dump({"nodes_path": D + "/state/nodes.json", "roster_path": D + "/state/users.json", "panel_settings_path": SETTINGS,
           "config_dir": D + "/conf", "stats_dir": D + "/stats", "store_configs": False}, open(D + "/fleet.json", "w"))
json.dump({"access": {"panel": {"url": "http://127.0.0.1:%d" % P1, "port": P1},      # no host, as an installer leaves it
                      "sub": {"url": "", "host": "127.0.0.1", "port": 8444}, "tls": {"mode": "skip"}}}, open(SETTINGS, "w"))
srv = subprocess.Popen([sys.executable, os.path.join(ROOT, "swg-panel-server")], stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                       env=dict(os.environ, SWG_PANEL_FLEET=D + "/fleet.json", SWG_PANEL_WEB=WEB, SWG_PANEL_HOST="127.0.0.1",
                                SWG_PANEL_PORT=str(P1), SWG_PANEL_AUTH="", SWG_PANEL_TLS_CERT="", SWG_PANEL_TLS_KEY=""))

def up(port):
    try:
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=5); c.request("GET", "/api/state"); r = c.getresponse(); r.read(); return r.status == 200
    except OSError:
        return False

def saved():
    return json.load(open(SETTINGS))["access"]["panel"]

def until(f, secs=20):
    end = time.time() + secs
    while time.time() < end:
        try:
            r = f()
        except Exception:
            r = None
        if r:
            return r
        time.sleep(0.15)
    return None

# every answer of /api/state passes here: a patch lays a state over it; __dead: nothing answers; __posts: what was sent
HOOK = """(() => { const f = window.fetch; window.__posts = []; window.__notready = 0;
  window.fetch = async function (u, o) { const s = String((u && u.url) || u), P = window.__patch || window.__patch0;
    if (window.__dead) throw new TypeError("Failed to fetch");
    if (o && o.method === "POST") { window.__posts.push([s.replace(/^.*\\/api\\//, ""), String(o.body || "")]);
      if (window.__swallow) { window.__swallow--; return new Response(JSON.stringify(window.__answer || { ok: true }), { status: window.__answer ? 409 : 200, headers: { "Content-Type": "application/json" } }); } }
    const r = await f.apply(this, arguments);
    if (!P || !/\\/api\\/state(\\?|$)/.test(s)) return r;
    const j = await r.clone().json().catch(() => null); if (!j || !j.data) return r;
    Object.assign(j.data, P); return new Response(JSON.stringify(j), { status: r.status, headers: r.headers }); }; })();"""
MOD = "(async n => import(performance.getEntriesByType('resource').map(r => r.name).find(u => new RegExp('/js/' + n + '\\\\.js\\\\?v=').test(u))))"
br = Browser()

def open_tab(origin, lang="en", size=(1280, 900), pre="", access=True):
    t = Tab(br)
    br.send("Emulation.setDeviceMetricsOverride", {"width": size[0], "height": size[1], "deviceScaleFactor": 1, "mobile": False}, session=t.s)
    br.send("Page.addScriptToEvaluateOnNewDocument", {"source": "try { localStorage.setItem('swg-lang', %s); } catch (_) {}\n%s\n%s" % (json.dumps(lang), HOOK, pre)}, session=t.s)
    t.goto(origin)
    until(lambda: t.ev("!!document.querySelector('.appbar-right') && !document.querySelector('#view > .loading') && document.getElementById('view').children.length > 0"))
    if access:
        go_access(t)
    return t

def go_access(t, again=8):
    # from another screen each time: Settings reads the section it opens on only when it is drawn anew
    front(t)
    t.ev("(async () => { const M = await %s('ui'); location.hash = '#/users'; await new Promise(r => setTimeout(r, 300)); M.setPendingSection('access'); location.hash = '#/panel/settings'; })()" % MOD)
    there = lambda: t.ev("!!document.querySelector('.addrmove, .acctls')")
    if not (until(there, 6) and (time.sleep(.6) or there())) and again:
        go_access(t, again - 1)                # the app's own first navigation came after ours; a busy machine takes longer

def poll(t, patch=None):
    front(t)
    t.ev("(async () => { window.__patch = %s; const M = await %s('store'); await M.Store.poll().catch(() => {}); await new Promise(r => setTimeout(r, 250)); })()" % (json.dumps(patch), MOD))

def text(t, sel):
    return t.ev("((document.querySelector(%s) || {}).innerText || '')" % json.dumps(sel)) or ""

def front(t):               # a tab behind another draws nothing
    br.send("Page.bringToFront", {}, session=t.s)

def click(t, label, sel="button, a.btn"):
    front(t); time.sleep(.2)
    return t.ev("(() => { const b = [...document.querySelectorAll(%s)].filter(e => e.offsetParent && e.textContent.trim().startsWith(%s))[0]; if (!b || b.disabled) return false; b.click(); return true; })()" % (json.dumps(sel), json.dumps(label)))

def type_port(t, old, new):
    front(t)
    return t.ev("""(() => { const i = [...document.querySelectorAll('.acctls input')].find(e => e.value === %s); if (!i) return false;
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(i, %s); i.dispatchEvent(new Event('input', { bubbles: true })); i.dispatchEvent(new Event('change', { bubbles: true })); return true; })()""" % (json.dumps(str(old)), json.dumps(str(new))))

def set_input(t, hint, value):
    front(t); r = t.ev("""(() => { const i = [...document.querySelectorAll('.acctls input')].find(e => e.placeholder.includes(%s)); if (!i) return false;
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(i, %s); i.dispatchEvent(new Event('input', { bubbles: true })); return true; })()""" % (json.dumps(hint), json.dumps(value))); time.sleep(.3); return r

def shot(t, name):
    if SHOTS:
        open(os.path.join(SHOTS, name + ".png"), "wb").write(base64.b64decode(br.send("Page.captureScreenshot", {"format": "png"}, session=t.s)["data"]))

def port_shown(t, port):
    return t.ev("[...document.querySelectorAll('.acctls input')].some(e => e.value === %s)" % json.dumps(str(port)))

try:
    if not until(lambda: up(P1), 30):
        print("  FAIL the panel never came up " + (srv.stderr.read(2000).decode("utf-8", "replace") if srv.poll() is not None else "")); sys.exit(1)
    O1, O2 = "http://127.0.0.1:%d/" % P1, "http://127.0.0.1:%d/" % P2

    print("[1] a new port")
    a = open_tab(O1)
    check("[1] the form is there, no card", port_shown(a, P1) and not text(a, ".addrmove"), text(a, "#view")[:300])
    ip = lambda: a.ev("[...document.querySelectorAll('.field')].find(e => e.querySelector('label') && e.querySelector('label').textContent.startsWith('Listen IP')).querySelector('.ddlbl').textContent") or ""
    def pick(now, then):
        click(a, now, ".ddbtn"); time.sleep(.3); r = a.ev("(() => { const b = [...document.querySelectorAll('.ddopt')].find(e => e.textContent.trim().startsWith(%s)); if (b) b.click(); return !!b; })()" % json.dumps(then)); time.sleep(.3); return r
    ways = [ip(), pick("None", "Self-signed"), ip(), pick("Self-signed", "None"), ip()]
    check("[1] the form shows where the panel listens; its own TLS opens every address, and back again closes it",
          [str(w)[:9] for w in ways] == ["127.0.0.1", "True", "0.0.0.0 —"[:9], "True", "127.0.0.1"], ways)
    url = lambda: a.ev("[...document.querySelectorAll('.acctls input')].map(e => e.value).find(v => v.startsWith('http://127.0.0.1'))") or ""
    ways = [url(), type_port(a, P1, P2), pick("None", "Self-signed"), url(), pick("Self-signed", "None"), url()]
    check("[1] …and the address loses the internal port it was given on the way", ways[0] == ways[5] == O1.rstrip("/") and ways[3] == O2.rstrip("/"), ways)
    ways = [pick("None", "Existing"), ip(), set_input(a, "fullchain.pem", "/etc/x.pem"), ip(), set_input(a, "fullchain.pem", ""), ip()]
    check("[1] certificate files of the owner's: every address once a file is named, not before", [str(w)[:9] for w in ways] == ["True", "127.0.0.1", "True", "0.0.0.0 —"[:9], "True", "127.0.0.1"], ways)
    a.ev("location.reload()"); time.sleep(1); go_access(a); until(lambda: port_shown(a, P1))
    check("[1] a new port typed and saved", type_port(a, P1, P2) and (time.sleep(.3) or click(a, "Save", ".setfoot button")))
    card = until(lambda: "Check and finish" in text(a, ".addrmove") and text(a, ".addrmove"), 60)
    check("[1] one card with both ports takes the form's place", bool(card) and "127.0.0.1:%d" % P1 in card and "127.0.0.1:%d" % P2 in card
          and not a.ev("!!document.querySelector('.acctls')") and "Address settings" in text(a, ".addrfold"), card or text(a, "#view")[:400])
    shot(a, "1-port")
    check("[1] nothing is saved: the settings hold the old port, the record waits beside them", saved()["port"] == P1 and os.path.exists(PEND), saved())
    click(a, "Check and finish")
    check("[1] asked from the old port: refused, in words", bool(until(lambda: "still routing to the old port" in text(a, ".addrmove"))), text(a, ".addrmove"))
    a.ev("location.hash = '#/users'")
    check("[1] another screen carries the bar", bool(until(lambda: "is not finished" in text(a, ".addr-old-ribbon.pend"))), text(a, ".addr-old-ribbon"))
    shot(a, "1-bar")
    click(a, "Open", ".addr-old-ribbon button")
    check("[1] its button leads back to the card, where the bar goes", bool(until(lambda: text(a, ".addrmove") and not text(a, ".addr-old-ribbon.pend"))))
    b = open_tab(O2)
    check("[1] a second tab, on the new port, draws the same card and does not finish it by itself", "Check and finish" in text(b, ".addrmove") and os.path.exists(PEND))
    click(b, "Check and finish")
    check("[1] confirmed there: the new port is saved, the record is gone", bool(until(lambda: saved()["port"] == P2 and not os.path.exists(PEND))), saved())
    check("[1] …and that tab's form shows it, with nothing left to save", bool(until(lambda: port_shown(b, P2) and b.ev("[...document.querySelectorAll('.setfoot button')].find(e => e.textContent === 'Save').disabled"))), text(b, "#view")[:300])
    a.close()

    print("[2] Cancel")
    cur = P2                                    # the proxy was proved to use it: the old port closed at once
    type_port(b, cur, P3); time.sleep(.3)
    ok = click(b, "Save", ".setfoot button")
    check("[2] a second change is asked for", bool(ok and until(lambda: text(b, ".addrmove .acts"), 60)), [cur, text(b, "#view")[:500]])
    click(b, "Cancel")
    check("[2] cancelled: the settings are as they were, the record is gone", bool(until(lambda: not os.path.exists(PEND) and not text(b, ".addrmove"))) and saved()["port"] == cur, saved())
    check("[2] …and what was typed is still in the form", bool(port_shown(b, P3)), text(b, "#view")[:300])

    print("[3] a new name")
    type_port(b, P3, cur)
    d = open_tab("http://127.0.0.1:%d/" % cur)
    type_port(d, cur, P3)                       # another tab, with an edit of its own that nobody saved
    check("[3] a new name typed and saved", type_port(b, saved()["url"], "http://localhost:%d" % cur) and (time.sleep(.3) or click(b, "Save", ".setfoot button")), saved())
    href = until(lambda: b.ev("(document.querySelector('.addrmove a.btn-primary') || {}).href"), 60)
    check("[3] the card links the new address", bool(href) and href.startswith("http://localhost:%d/" % cur), [href, text(b, "#view")[:300]])
    if href:
        c = Tab(br); c.goto(href)
        check("[3] opening it finishes the change", bool(until(lambda: saved()["url"] == "http://localhost:%d" % cur and not os.path.exists(PEND))), saved())
        c.close()
        check("[3] another tab: the field nobody touched follows, the typed one stays", bool(until(lambda: poll(d) or port_shown(d, "http://localhost:%d" % cur))) and port_shown(d, P3), text(d, "#view")[:300])
    d.close()

    print("[4] every state")
    base = {"nonce": "n1", "form": "listener", "step": "try", "at": 1, "url": "https://panel.example.org:9443", "old_url": "https://panel.example.org:8443",
            "host": "0.0.0.0", "port": 9443, "old_host": "0.0.0.0", "old_port": 8443, "bind": True, "url_moved": True, "https": True, "flip": False,
            "path_moved": False, "state": "confirm", "message": "", "failed": False, "verified": True, "tunnel": False,
            "open": "https://panel.example.org:9443/?__apply=n1", "left": 72, "arm": 0}
    docker = {"form": "docker", "left": None}
    port = {"form": "proxy", "state": "proxy", "url_moved": False, "host": "127.0.0.1", "port": 8090, "old_host": "127.0.0.1", "old_port": 8088, "open": "", "left": None}
    CASES = {   # name: (what differs, the main button, is Cancel offered) in English, Russian
        "issuing": ({"form": "cert", "state": "issuing", "url_moved": False, "bind": False, "left": None}, None, True),
        "checking": ({"state": "checking", "left": None}, None, True),
        "confirm": ({}, ("Open the new address", "Открыть новый адрес"), True),
        "unseen": ({"verified": False}, ("Open the new address", "Открыть новый адрес"), True),
        "ufw": ({"ufw": 9443}, ("Open the new address", "Открыть новый адрес"), True),
        "tunnel": ({"tunnel": True, "open": ""}, ("Check and finish", "Проверить и закончить"), True),
        "proxy-port": (port, ("Check and finish", "Проверить и закончить"), True),
        "proxy-beside": ({**port, "https": False, "beside": True, "port": 8088, "old_host": "0.0.0.0"}, ("Check and finish", "Проверить и закончить"), True),
        "proxy-beside-tunnel": ({**port, "https": False, "beside": True, "tunnel": True, "port": 8088, "old_host": "0.0.0.0"}, ("Check and finish", "Проверить и закончить"), True),
        "proxy-name": ({"form": "proxy", "state": "proxy", "left": None}, ("Open the new address", "Открыть новый адрес"), True),
        "docker-review": ({**docker, "state": "review"}, ("Restart on the new address", "Перезапустить на новом адресе"), True),
        "docker-learning": ({**docker, "state": "review", "arm": 15}, ("Restart on the new address (", "Перезапустить на новом адресе ("), True),
        "docker-failed": ({**docker, "state": "review", "failed": True, "message": "port 9443 is taken"}, ("Restart on the new address", "Перезапустить на новом адресе"), True),
        "docker-trying": ({**docker, "state": "trying"}, None, True),
        "docker-restarting": ({**docker, "step": "restart", "state": "restarting"}, None, True),
        "docker-ready": ({**docker, "step": "restart", "state": "ready", "left": 130}, ("Open the new address", "Открыть новый адрес"), True),
        "back": ({**docker, "step": "back", "state": "back"}, None, False),
        "stuck": ({**docker, "step": "back", "state": "stuck", "failed": True, "message": "docker compose up failed"}, ("Try again", "Повторить"), False),
        "page": ({"step": "page", "state": "page", "left": None}, None, False),
        "page-alone": ({"step": "page", "state": "page", "left": None, "page_only": True, "url_moved": False, "bind": False}, None, False),
        "page-cert": ({"step": "page", "state": "page", "left": None, "page_only": True, "page_cert": True, "url_moved": False, "bind": False}, None, False),
        "docker-port": ({**docker, **port, "form": "docker", "state": "review", "https": False}, ("Restart on the new address", "Перезапустить на новом адресе"), True),
        "docker-port-restarting": ({**docker, **port, "form": "docker", "step": "restart", "state": "restarting", "https": False}, None, True),
        "proxy-both": ({**port, "https": False, "url_moved": True, "open": base["open"]}, ("Open the new address", "Открыть новый адрес"), True),
    }
    LAST = {"failed": {"what": "panel", "state": "failed", "at": 5, "error_key": "the certificate for {v1} was not issued: {v2}", "error_vars": {"v1": "new.example.org", "v2": "no DNS record"}},
            "page-failed": {"what": "page", "state": "failed", "at": 6, "message": "port 9444 is taken", "want": {"url": "https://sub.example.org:9444", "host": "0.0.0.0", "port": 9444}}}
    O = "http://127.0.0.1:%d/" % cur
    seen = {}
    for lang, size, where in (("en", (1280, 900), "desktop"), ("ru", (1280, 900), "desktop"), ("ru", (390, 844), "phone"), ("en", (390, 844), "phone")):
        t, ru, bad = open_tab(O, lang, size), lang == "ru", []
        for name, (diff, main, cancel) in CASES.items():
            poll(t, {"access_pending": {**base, **diff}, "access_last": None})
            m = t.ev("""(() => { const c = document.querySelector('.addrmove'); if (!c) return null; const r = c.getBoundingClientRect();
              return { t: c.innerText, b: [...c.querySelectorAll('.acts .btn')].map(e => e.textContent.trim()), side: document.documentElement.scrollWidth - document.documentElement.clientWidth,
                       out: [...c.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > r.right + 1).length }; })()""")
            want = ([main[ru]] if main else []) + ([("Cancel", "Отменить")[ru]] if cancel else [])
            if not m or m["side"] > 0 or m["out"] or len(m["b"]) != len(want) or not all(x.startswith(y) for x, y in zip(m["b"], want)):
                bad.append((name, m, want)); continue
            if ru and re.search(r"(?<![\w./:-])(the|is|new|address|panel)\b(?![\w./:-])", m["t"].replace(diff.get("message") or "-", "")):
                bad.append((name, "English left", m["t"]))
            if ("sudo ufw allow 9443/tcp" in m["t"]) != (name == "ufw"):
                bad.append((name, "the ufw line", m["t"])); continue
            if name.startswith("proxy-beside") and ("nginx" in m["t"] or ("by itself", "само")[ru] not in m["t"] and name == "proxy-beside" or ("by itself", "само")[ru] in m["t"] and name != "proxy-beside"):
                bad.append((name, "what the proxy needs", m["t"])); continue
            seen.setdefault((lang, where), []).append(re.sub(r"\d+:\d\d", "", m["t"]))
            shot(t, "4-%s-%s-%s" % (name, lang, where))
        check("[4] %s, %s: all %d states with their buttons, nothing cut" % (lang, where, len(CASES)), not bad, bad[:3])
        bad = []
        poll(t, {"access_pending": None, "access_last": None})
        plain = t.ev("document.documentElement.scrollWidth")          # the form's own width
        for name, last in LAST.items():
            poll(t, {"access_pending": None, "access_last": last})
            s = text(t, ".addrmove.failed")
            if not s or not t.ev("!!document.querySelector('.acctls')") or ("new.example.org" if name == "failed" else "9444") not in s \
                    or t.ev("document.documentElement.scrollWidth") > plain:
                bad.append((name, s))
            shot(t, "4-%s-%s-%s" % (name, lang, where))
        check("[4] %s, %s: a change that did not happen says why, above the form" % (lang, where), not bad, bad)
        poll(t, {"access_pending": None, "access_last": LAST["failed"]})
        click(t, ("Close", "Закрыть")[ru], ".addrmove button")
        check("[4] %s, %s: closed, it stays closed" % (lang, where), (poll(t, {"access_pending": None, "access_last": LAST["failed"]}) or True) and not text(t, ".addrmove"))
        t.close()
    t = open_tab(O); poll(t, {"access_pending": {**base, **CASES["proxy-both"][0], "flip": True}, "access_last": None})
    rows = t.ev("[...document.querySelectorAll('.addrmove .route .a')].map(e => e.textContent)")
    check("[4] from its own TLS to a proxy: only the new address leads through one", rows == [base["old_url"], base["url"] + " → 127.0.0.1:8090"], rows); t.close()
    check("[4] every state has words of its own", all(len(set(v)) == len(v) for v in seen.values()), {k: len(set(v)) for k, v in seen.items()})

    t = open_tab(O); LP = {"access_pending": None, "access_last": LAST["page-failed"]}
    poll(t, {**LP, "access_cooldown": {"secs": 40, "reason": "grace"}})
    check("[4] the page did not move: another try waits until the panel's own change has settled", t.ev("(document.querySelector('.addrmove.failed .btn-primary') || {}).disabled") is True and "(40)" in text(t, ".addrmove.failed"), text(t, ".addrmove.failed"))
    poll(t, {**LP, "access_cooldown": {"secs": 0, "reason": ""}})
    t.ev("window.__posts = []; window.__swallow = 1; window.__answer = { ok: false, code: 'cooldown', error: 'wait a little' }")
    click(t, "Try again", ".addrmove button"); time.sleep(.4)
    sent = [json.loads(p[1]) for p in t.ev("window.__posts") if p[0] == "access/apply"]
    check("[4] …it asks for the page alone, and a refusal leaves the card", sent == [{"sub": LAST["page-failed"]["want"]}] and "9444" in text(t, ".addrmove.failed"), (sent, text(t, ".addrmove.failed")))
    t.close()

    print("[5] who confirms by itself")
    t = open_tab(O, access=False)
    def posts(diff):
        t.ev("window.__posts = []; window.__swallow = 1; window.__answer = null")
        poll(t, {"access_pending": {**base, "nonce": "x%d" % time.time_ns(), **diff}}); time.sleep(.3)
        r = [p for p in t.ev("window.__posts") if p[0] == "access/confirm"]; t.ev("window.__swallow = 0"); return len(r)
    check("[5] a tab on the new address does", posts({"url": O.rstrip("/")}) == 1)
    check("[5] a tab on the old one does not", posts({}) == 0)
    check("[5] a tab of a private console does not", posts({"url": O.rstrip("/"), "tunnel": True, "open": ""}) == 0)
    side = {"form": "proxy", "state": "proxy", "url_moved": False, "https": False, "beside": True, "open": "", "left": None}
    check("[5] a tab behind a proxy whose port only closes to the outside does: the proxy goes on as it is", posts({**side, "url": O.rstrip("/")}) == 1)
    check("[5] …also when the saved address still carries the inner port", posts({**side, "url": "https://127.0.0.1:8088"}) == 1)
    check("[5] …not one on another address, a tunnel's: it says nothing about the proxy", posts(side) == 0)
    t.ev("window.__posts = []; window.__swallow = 9; window.__answer = { ok: false, code: 'proxy_not_switched', error: 'old' }")
    for _ in range(3): poll(t, {"access_pending": {**base, **side, "nonce": "again", "url": O.rstrip("/")}}); time.sleep(.3)
    n = len([p for p in t.ev("window.__posts") if p[0] == "access/confirm"]); t.ev("window.__swallow = 0; window.__answer = null")
    check("[5] …and refused, because a kept connection still led to the old listener, it asks again at the next poll", 2 <= n <= 6, n)
    check("[5] …nor while the address is only being checked", posts({"url": O.rstrip("/"), "state": "checking"}) == 0)
    check("[5] a container back on an address that did not move does", posts({**docker, "step": "restart", "state": "ready", "url_moved": False, "open": ""}) == 1)
    t.close()
    t = Tab(br)
    br.send("Page.addScriptToEvaluateOnNewDocument", {"source": HOOK + "window.__swallow = 2; window.__answer = { ok: false, code: 'not_ready', error: 'wait' };"}, session=t.s)
    t.goto(O + "?__apply=abc123")
    n = until(lambda: (lambda k: k if k >= 3 else 0)(len([p for p in t.ev("window.__posts") if p[0] == "access/confirm"])), 15)
    check("[5] the link's page asks again until the restart is through", bool(n), n)
    t.close()

    print("[6] a tab whose address went silent")
    t = open_tab(O, "ru")
    silent = lambda: t.ev("(async () => { window.__dead = true; const M = await %s('store'); M.Store.missed = 4; M.bus.emit(); await new Promise(r => setTimeout(r, 300)); })()" % MOD)
    poll(t, {"access_pending": None, "panel_public_url": "https://panel.example.org:9443"}); silent()
    check("[6] a tab by the server's IP, and nothing moved: a reboot is no move", not text(t, ".addrdead"), text(t, ".addrdead"))
    t.ev("window.__dead = false"); poll(t, {"access_pending": base, "panel_public_url": "https://panel.example.org:8443"})
    poll(t, {"access_pending": None, "panel_public_url": "https://panel.example.org:9443"})
    check("[6] nothing while it answers", not text(t, ".addrdead"))
    silent()
    s = text(t, ".addrdead")
    check("[6] it names the new address and links it", "https://panel.example.org:9443" in s and "Панель теперь по другому адресу" in s
          and t.ev("document.querySelector('.addrdead a').href").startswith("https://panel.example.org:9443"), s)
    shot(t, "6-dead")
    t.ev("window.__dead = false"); poll(t, {"access_pending": None, "panel_public_url": "https://panel.example.org:9443"})
    check("[6] …and goes once it answers again", not text(t, ".addrdead"))
    t.close()

    print("[7] the port open past the proxy: Overview's notice")
    def rq(u, body=None, tok=None):
        c = http.client.HTTPConnection("127.0.0.1", cur, timeout=10); h = {"Content-Type": "application/json", **({"Authorization": "Bearer " + tok} if tok else {})}
        c.request("POST" if body else "GET", u, json.dumps(body) if body else None, h); r = json.loads(c.getresponse().read()); return r.get("data", r)
    tok = rq("/api/nodes/create", {"name": "ams", "endpoint_host": "203.0.113.7"})["token"]      # Overview has rows only where there is a server
    def heard(): rq("/api/node/sync", {"snapshot": {"hostname": "ams", "generated_at": int(time.time()), "noded_version": "t", "interfaces": {}}}, tok)
    heard(); ps = rq("/api/state")["panel_settings"]; ps["access"]["panel"].update(url="https://panel.example.org", host="0.0.0.0")
    OPEN = {"access_pending": None, "access_last": None, "open_port": cur, "panel_settings": ps, "panel_public_url": "https://panel.example.org"}
    for lang, size, where in (("en", (1280, 900), "desktop"), ("ru", (1280, 900), "desktop"), ("ru", (390, 844), "phone"), ("en", (390, 844), "phone")):
        ru, W = lang == "ru", {"en": ("Go to the setting", "Don't show again", "is open without encryption", "is already filled in"), "ru": ("Перейти к настройке", "Больше не показывать", "открыт без шифрования", "уже вписан")}[lang]
        heard(); t = open_tab(O, lang, size, pre="try { localStorage.setItem('swg-ui', '%s'); } catch (_) {} window.__patch0 = %s;" % ("m" if where == "phone" else "d", json.dumps(OPEN)), access=False)
        poll(t, OPEN); s = until(lambda: text(t, ".openport")) or ""
        m = t.ev("""(() => { const c = document.querySelector('.openport'); if (!c) return null; c.scrollIntoView({ block: 'center' }); const r = c.getBoundingClientRect();
          return { b: [...c.querySelectorAll('.btn')].map(e => e.textContent.trim()), side: document.documentElement.scrollWidth - document.documentElement.clientWidth, out: [...c.querySelectorAll('*')].filter(e => e.getBoundingClientRect().right > r.right + 1).length,
                   over: [...c.children].some((e, i, a) => i && e.getBoundingClientRect().top < a[i - 1].getBoundingClientRect().bottom) }; })()""") or {}
        shot(t, "7-notice-%s-%s" % (lang, where))
        check("[7] %s, %s: the notice names the port, with both buttons, nothing cut" % (lang, where), str(cur) in s and W[2] in s and m.get("b") == list(W[:2]) and m["side"] <= 0 and not m["out"] and not m["over"], (s, m))
        t.ev("window.__posts = []"); click(t, W[0], ".openport .btn"); until(lambda: t.ev("!!document.querySelector('.acctls')")); time.sleep(.6)
        f = text(t, ".acctls"); shot(t, "7-form-%s-%s" % (lang, where))
        check("[7] %s, %s: its button opens the address with 127.0.0.1 filled in, and nothing is sent" % (lang, where), W[3] in f and "nginx" not in f.split(W[3])[0][-400:] and "127.0.0.1 —" in f and not [p for p in t.ev("window.__posts") if p[0].startswith("access")], f[:900])
        if lang == "en" and where == "desktop":
            t.ev("window.__posts = []; window.__swallow = 1; window.__answer = null"); click(t, "Save", ".setfoot button"); time.sleep(.5)
            sent = [json.loads(p[1])["panel"] for p in t.ev("window.__posts") if p[0] == "access/apply"]
            check("[7] Save asks for the same port on 127.0.0.1", [(x["host"], x["port"], x["url"]) for x in sent] == [("127.0.0.1", cur, "https://panel.example.org")], sent)
            u = open_tab(O, pre="window.__patch0 = %s;" % json.dumps({**OPEN, "open_port": 0, "panel_settings": {**ps, "access": {**ps["access"], "panel": {**ps["access"]["panel"], "host": "127.0.0.1"}}}}))
            u.ev("(() => [...document.querySelectorAll('.acctls .ddbtn')].find(e => e.textContent.includes('127.0.0.1')).click())()"); time.sleep(.3)
            u.ev("(() => [...document.querySelectorAll('.ddopt')].find(e => e.textContent.includes('0.0.0.0')).click())()"); time.sleep(.4)
            f = text(u, ".acctls"); u.close(); front(t)
            check("[7] opening it again on every address asks nothing of the proxy either", "0.0.0.0 —" in f and "re-point your reverse proxy" not in f, f[-1500:])
            t.ev("location.hash = '#/'"); until(lambda: text(t, ".openport")); t.ev("window.__posts = []; window.__swallow = 1; window.__patch = window.__patch0 = Object.assign({}, window.__patch0, { open_port: 0 })")
            click(t, W[1], ".openport .btn"); gone = until(lambda: not text(t, ".openport")); sent = [json.loads(p[1]) for p in t.ev("window.__posts") if p[0] == "panel/settings"]
            check("[7] «Don't show again» says so to the panel, and it goes", gone and sent == [{"open_port_ok": True}], (gone, sent))
            t.ev("location.hash = '#/users'"); time.sleep(.4); go_access(t); time.sleep(.6)
            check("[7] …the address page opened later is as saved", "127.0.0.1 —" not in text(t, ".acctls") and "0.0.0.0 —" in text(t, ".acctls"), text(t, ".acctls")[:600])
        if where != "phone" or lang != "en": t.close()
    errs = [e for e in t.mine("Runtime.exceptionThrown")]
    check("[console] no exception", not errs, errs[:2])
finally:
    br.close(); srv.terminate()
    try:
        srv.wait(timeout=10)
    except Exception:
        srv.kill()
    shutil.rmtree(D, ignore_errors=True)
print("ALL PASS" if not FAILS else "%d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)
