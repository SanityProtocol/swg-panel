#!/usr/bin/env python3
"""Behavioural gate: a save that asks two questions gets to the second one (card small-fixes-1814).
The real SPA, served by the real swg-panel-server, in headless Chrome over its DevTools pipe (tests/cdp_pipe.py).

Before (1.8.13): turning BOTH protections of a csqtt server on in one save asked «Turn on the DTLS check?», then «Turn WRAP
off?» with its button disabled on «Working…» for good, and nothing was saved. A confirm whose onConfirm closes it and asks the
next question in the same step hands its place in the modal stack to that question, and Preact reuses the sheet, busy state
and all; a confirm left UNDER the question it asked stayed busy the same way. Each scenario presses the real buttons:

  [1] csqtt, both protections turned on (counting for under 7 days): two questions, each pressable, then ONE save that carries
      both switches; the panel stored them and the sheet is closed. A double click on the first answers only the first
  [2] csqtt, a protection and the listen port: the protection's question, then the endpoint's, then the save
  [3] csqtt, another version and the listen port: Cancel on the second question goes back to the sheet with both edits, a save
      with no connection says so on the sheet (not under a question left open), and confirming through saves
  [4] WDTT, another fork and the listen port: two questions, then the save
Two more of the same card, on the same panel:
  [5] the Users screen left on Messages when the last csqtt server goes shows the users, and stays there when a new csqtt
      server is made — it used to open on Messages by itself
  [6] with no connection to the panel a sheet's Save says so in the panel's words (English, Russian), with the edit kept —
      it used to print the browser's own («Failed to fetch», «NetworkError when attempting to fetch resource.»)
And of the page's first moment (the scenarios above open a sheet right after a load, and one was lost now and then):
  [7] a sheet opened between the first paint and App registering its renderer is drawn when it registers — it used to be
      kept and never shown, so the click did nothing

Needs google-chrome (or $CHROME). A missing browser is a FAIL, never a skip.
Run: python3 tests/spa_confirm_chain_selftest.py      (0 = pass)
     --perturb-<name>  serves a copy of the SPA with one fix undone and expects RED: busy | dblclick | linestack | msgmode | neterr | early
"""
import base64, http.client, json, os, shutil, socket, subprocess, sys, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from cdp_pipe import Browser, Tab, CHROME   # noqa: E402

SERVER = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")
PERTURB = next((a[len("--perturb-"):] for a in sys.argv if a.startswith("--perturb-")), None)

FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + json.dumps(detail, default=str, ensure_ascii=False)[:700]) if detail and not cond else ""))
    if not cond:
        FAILS.append(name)

def bail(msg):
    print("  FAIL " + msg)
    sys.exit(1)

if not CHROME:
    bail("no Chrome/Chromium (set $CHROME) — this gate cannot run, which is not a pass")

PERTURBATIONS = {
    "busy": ("js/ui.js", "if (_modalSeq === seq) closeModal(); else setTimeout(() => setBusy(false), 500); }", "if (_modalSeq === seq) closeModal(); }"),
    "dblclick": ("js/ui.js", "else setTimeout(() => setBusy(false), 500); }", "else setBusy(false); }"),
    "linestack": ("js/turn.js", "endpointDirty ? () => { closeModal(); askEndpoint(); } : doSave", "endpointDirty ? askEndpoint : doSave"),
    "msgmode": ("js/screen-roster.js", '  if (usersView.mode === "messages") usersView.mode = "users";', ""),
    "early": ("js/ui.js", "_setStack = fn; if (_stack.length) fn(_stack); };", "_setStack = fn; };"),
    "neterr": ("js/store.js", 'if (e && e.name === "TypeError") throw', 'if (false) throw'),
}
WEB = ROOT
if PERTURB:
    if PERTURB not in PERTURBATIONS:
        bail("unknown perturbation %r (one of: %s)" % (PERTURB, ", ".join(PERTURBATIONS)))
    f, old, new = PERTURBATIONS[PERTURB]
    src = open(os.path.join(ROOT, f), encoding="utf-8").read()
    if src.count(old) != 1:
        print("PERTURB FAILED — %s: the anchor is not in %s exactly once (%d)" % (PERTURB, f, src.count(old)))
        sys.exit(1)
    WEB = tempfile.mkdtemp(prefix="confirm-chain-perturb-")
    for item in ("js", "m", "vendor", "fonts", "img", "icons"):
        if os.path.isdir(os.path.join(ROOT, item)):
            shutil.copytree(os.path.join(ROOT, item), os.path.join(WEB, item))
    for item in os.listdir(ROOT):
        p = os.path.join(ROOT, item)
        if os.path.isfile(p) and item.endswith((".html", ".js", ".css", ".svg", ".png", ".ico", ".json", ".woff2")) or item == "VERSION":
            shutil.copy(p, os.path.join(WEB, item))
    with open(os.path.join(WEB, f), "w", encoding="utf-8") as fh:
        fh.write(src.replace(old, new))

D = tempfile.mkdtemp(prefix="confirm-chain-")
for d in ("state", "conf", "stats"):
    os.makedirs(os.path.join(D, d))
json.dump({"nodes_path": D + "/state/nodes.json", "roster_path": D + "/state/users.json",
           "panel_settings_path": D + "/state/panel-settings.json", "config_dir": D + "/conf", "stats_dir": D + "/stats",
           "store_configs": False}, open(os.path.join(D, "fleet.json"), "w"))
s = socket.socket(); s.bind(("127.0.0.1", 0)); PORT = s.getsockname()[1]; s.close()
env = dict(os.environ, SWG_PANEL_FLEET=D + "/fleet.json", SWG_PANEL_WEB=WEB, SWG_PANEL_HOST="127.0.0.1", SWG_PANEL_PORT=str(PORT),
           SWG_PANEL_AUTH="", SWG_PANEL_TLS_CERT="", SWG_PANEL_TLS_KEY="")
srv = subprocess.Popen([sys.executable, SERVER], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
ORIGIN = "http://127.0.0.1:%d" % PORT

def call(method, path, body=None, token=None, timeout=60):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=timeout)
    h = {"Content-Type": "application/json"}
    if token:
        h["Authorization"] = "Bearer " + token
    c.request(method, path, body=json.dumps(body) if body is not None else None, headers=h)
    r = c.getresponse(); raw = r.read(); c.close()
    try:
        return r.status, json.loads(raw or b"{}")
    except ValueError:
        return r.status, {"raw": raw[:200]}

def nodes():
    return json.load(open(D + "/state/nodes.json"))

stop = threading.Event()
br = None
try:
    for _ in range(150):
        try:
            if call("GET", "/api/state", timeout=2)[0] == 200:
                break
        except Exception:
            time.sleep(0.1)
    else:
        bail("the panel never came up")
    def must(r, what):
        st, o = r
        if st != 200 or o.get("ok") is False:
            bail("fixture: %s refused — %s %s" % (what, st, json.dumps(o)[:300]))
        return o
    A = must(call("POST", "/api/nodes/create", {"name": "qa-a", "endpoint_host": "203.0.113.10"}), "node A")["data"]
    AWG0 = {"awg0": {"peers": [], "meta": {"listen_port": 51820, "address": "10.60.0.1/24", "subnet": "10.60.0.0/24", "type": "awg",
                                           "public_key": base64.b64encode(b"a" * 32).decode(), "endpoint": "203.0.113.10:51820", "awg_params": {}}}}
    ROWS = {}
    def sync():
        now = int(time.time())
        rows = {}
        for kind, rs in ROWS.items():   # the servers as the panel's record has them now (a save moves the port at once)
            rec = nodes()[A["id"]].get(kind) or {}
            rows[kind] = [dict(r, listen=(rec.get(r["iface"]) or {}).get("listen") or r["listen"], bind=(rec.get(r["iface"]) or {}).get("listen") or r["bind"]) for r in rs]
        call("POST", "/api/node/sync", {"snapshot": {
            "hostname": "qa-a", "generated_at": now, "noded_version": "1.8.13-beta", "kind": "baremetal", "interfaces": AWG0,
            "turn_proxies": [], "node_ips": ["203.0.113.10"], "node_ifaces": ["eth0"], "csqtt_switches": 1, "csqtt_lines": ["2.1", "2.5"],
            "wdtt_forks": ["amurcanov", "ildarmaga", "wdttplus", "xxcipherx", "qwdtt"], **rows}}, token=A["token"])
    sync()
    for i, port, line in ((1, 56010, "2.5"), (2, 56012, "2.5"), (3, 56014, "2.1")):
        must(call("POST", "/api/csqtt/set", {"node": A["id"], "iface": "csqtt%d" % i, "listen": "203.0.113.10:%d" % port, "tun_addr": "10.1%d.0.1/24" % i,
                                             "title": "", "params": "", "block": [], "line": line, "ice_lock": False, "dtls_only": False}), "csqtt%d" % i)
    must(call("POST", "/api/wdtt/set", {"node": A["id"], "iface": "wdtt1", "listen": "203.0.113.10:56000", "wg_port": 56001, "fork": "amurcanov",
                                        "wg_addr": "10.21.0.1/24", "title": "", "params": "", "raw": False, "block": []}), "wdtt1")
    young = {"ice_lock": False, "dtls_only": False, "since": int(time.time()) - 3600, "unknown": 0}
    ROWS["csqtt"] = [{"iface": "csqtt%d" % i, "service": "swg-csqtt-csqtt%d" % i, "active": "active", "listen": "203.0.113.10:%d" % port,
                      "bind": "203.0.113.10:%d" % port, "tun_addr": "10.1%d.0.1/24" % i, "kind": "csqtt", "fork": "csqtt", "version": ver, "line": line,
                      "stopped": False, "params": "", "passwords": {}, **({"store": young} if line == "2.5" else {})}
                     for i, port, line, ver in ((1, 56010, "2.5", "2.6.0"), (2, 56012, "2.5", "2.6.0"), (3, 56014, "2.1", "2.1.9-4"))]
    ROWS["wdtt"] = [{"iface": "wdtt1", "service": "swg-wdtt-wdtt1", "active": "active", "listen": "203.0.113.10:56000", "bind": "203.0.113.10:56000",
                     "wg_addr": "10.21.0.1/24", "wg_port": 56001, "fork": "amurcanov", "version": "1.2.4-3", "stopped": False, "params": "", "passwords": {}}]
    sync()
    def keep_syncing():
        while not stop.wait(3):
            try:
                sync()
            except Exception:
                pass
    threading.Thread(target=keep_syncing, daemon=True).start()

    br = Browser()
    tab = Tab(br)
    br.send("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 900, "deviceScaleFactor": 1, "mobile": False}, session=tab.s)
    br.send("Page.addScriptToEvaluateOnNewDocument", {"source": "try { if (!localStorage.getItem('swg-lang')) localStorage.setItem('swg-lang', 'en'); } catch (_) {}"}, session=tab.s)
    tab.goto(ORIGIN + "/#/node/" + A["id"])
    for _ in range(200):
        try:
            if tab.ev("document.querySelectorAll('.ifcard.tp[data-rid]').length >= 4"):
                break
        except Exception:
            pass
        time.sleep(0.1)
    tab.ev("""window.__posts = []; { const of = window.fetch; window.fetch = function (u, o) {
        if (o && o.method === 'POST') { const c = { url: String(u).replace(/^.*?(\\/api\\/)/, '/api/'), body: JSON.parse(o.body || '{}') }; window.__posts.push(c);
          return of.apply(this, arguments).then(r => { c.status = r.status; return r; }); }
        return of.apply(this, arguments); }; } true""")
    HELP = r"""
      const sleep = ms => new Promise(r => setTimeout(r, ms));
      const until = async (f, ms = 15000) => { const t0 = Date.now(); for (;;) { const v = f(); if (v || Date.now() - t0 > ms) return v; await sleep(100); } };
      const sheets = () => [...document.querySelectorAll('.overlay.show .sheet')];
      const top = () => sheets().pop();
      const title = sh => sh ? ((sh.querySelector('h3') || {}).textContent || '').trim() : null;
      const lab = f => ((f.querySelector('label') || {}).textContent || '').replace(/\s+/g, ' ').trim();
      const field = (sh, re) => [...sh.querySelectorAll('.field')].find(f => re.test(lab(f)));
      const typeInto = (el, v) => { Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, v); el.dispatchEvent(new Event('input', { bubbles: true })); };
      const primary = sh => sh && [...sh.querySelectorAll('.sheet-foot .btn-primary, .sheet-foot .btn-danger')].pop();
      const open = async rid => { document.querySelector('.ifcard.tp[data-rid="' + rid + '"]').click(); return until(top); };
      const pick = async (sh, re, want) => { field(sh, re).querySelector('.ddbtn').click(); await sleep(300);
        const o = [...document.querySelectorAll('.ddpop .ddopt')].find(b => want.test(b.textContent) && !b.classList.contains('sel') && b.getAttribute('aria-disabled') !== 'true' && !b.disabled); if (!o) return false; o.click(); await sleep(300); return true; };
      const guard = async re => { const d = [...top().querySelectorAll('button.disc')].find(b => /Scanner protection/.test(b.textContent)); if (d && !d.classList.contains('open')) { d.click(); await sleep(300); }
        [...top().querySelectorAll('.guard-sw')].filter(f => re.test(f.textContent)).forEach(f => f.querySelector('input').click()); await sleep(200); };
      // the question on top once it can be read: its title, and whether its button can be pressed within 3 s
      const asked = async re => { const ok = await until(() => re.test(title(top()) || ''), 4000); if (!ok) return { title: title(top()), press: false };
        const press = !!(await until(() => { const b = primary(top()); return b && !b.disabled; }, 3000)); return { title: title(top()), press, btn: ((primary(top()) || {}).textContent || '').trim() }; };
      const go = () => { const b = primary(top()); if (b && !b.disabled) b.click(); };
      const posts = () => window.__posts.splice(0).filter(c => /\/(csqtt|wdtt)\/set$/.test(c.url));
      const gone = () => until(() => !top(), 15000);
    """.replace("\\\\", "\\")
    def run(js):
        return tab.ev("(async () => {" + HELP + js + "})()", timeout=90)
    def close_all():
        for _ in range(4):
            tab.ev("(() => { const b = [...document.querySelectorAll('.overlay.show .btn-dismiss')].pop(); if (b) b.click(); })()")
            time.sleep(0.3)
    def scenario(name, fn):
        print("\n" + name)
        try:
            fn()
        except Exception as e:
            check(name + " (raised)", False, "%s: %s" % (type(e).__name__, str(e)[:300]))
        close_all()

    def s1():
        o = run("""await open('csqtt:csqtt1'); await guard(/DTLS check|DTLS only/); go();
          const a = await asked(/DTLS check/); go(); await sleep(150); go(); await sleep(150); const dbl = { title: title(top()), posts: window.__posts.length };
          const b = await asked(/WRAP off/); go(); await gone(); await sleep(500);
          return { a, dbl, b, left: title(top()), posts: posts() };""")
        check("[1] the first question can be answered", o["a"]["press"], o)
        check("[1] a double click (150 ms apart) leaves the second question open, nothing sent", o["dbl"] == {"title": "Turn WRAP off?", "posts": 0}, o)
        check("[1] the second question can be answered too — never left on «Working…»", o["b"]["press"], o)
        check("[1] one save, with both switches", [(p["status"], p["body"].get("ice_lock"), p["body"].get("dtls_only")) for p in o["posts"]] == [(200, True, True)], o)
        rec = nodes()[A["id"]]["csqtt"]["csqtt1"]
        check("[1] the panel stored both, and the sheet closed", rec.get("ice_lock") is True and rec.get("dtls_only") is True and o["left"] is None, [rec, o["left"]])
    scenario("[1] both protections turned on in one save", s1)

    def s2():
        o = run("""const sh = await open('csqtt:csqtt2'); await guard(/DTLS check/); typeInto(field(sh, /^Listen port/).querySelector('input'), '56022'); await sleep(300); go();
          const a = await asked(/DTLS check/); go(); const b = await asked(/endpoint or port/); go(); await gone(); await sleep(500);
          return { a, b, left: title(top()), posts: posts() };""")
        check("[2] the protection's question can be answered", o["a"]["press"], o)
        check("[2] the endpoint's question after it can be answered", o["b"]["press"], o)
        check("[2] one save, with the switch and the port", [(p["status"], p["body"].get("ice_lock"), p["body"].get("listen")) for p in o["posts"]] == [(200, True, "203.0.113.10:56022")], o)
    scenario("[2] a protection and the listen port", s2)

    def s3():
        o = run("""const sh = await open('csqtt:csqtt3'); const picked = await pick(sh, /^Version/, /./); typeInto(field(sh, /^Listen port/).querySelector('input'), '56024'); await sleep(300);
          const port = () => { const f = top() && field(top(), /^Listen port/); return f ? f.querySelector('input').value : null; };
          const ask2 = async () => { go(); const a = await asked(/^Switch to/); go(); return { a, b: await asked(/endpoint or port/) }; };
          const one = await ask2(); top().querySelector('.sheet-foot .btn-dismiss').click(); const back = await asked(/csqtt-proxy/); back.port = port();
          const two = await ask2(); const wf = window.fetch; window.fetch = (u, o) => (o && o.method === 'POST' ? Promise.reject(new TypeError('Failed to fetch')) : wf(u, o));
          go(); await sleep(1500); window.fetch = wf; const no = { title: title(top()), err: !!(top() && top().querySelector('.formmsg.err')), port: port() };
          if (!/csqtt-proxy/.test(no.title || '')) return { picked, one, back, two, no, posts: posts() };
          const three = await ask2(); go(); await gone(); await sleep(500);
          return { picked, one, back, two, no, three, left: title(top()), posts: posts() };""")
        check("[3] the version's and the endpoint's questions can be answered", o["picked"] and o["one"]["a"]["press"] and o["one"]["b"]["press"], o)
        check("[3] Cancel on the endpoint's goes back to the sheet, the port kept and Save pressable", o["back"]["press"] and o["back"].get("port") == "56024", o)
        check("[3] a save that did not get through says so on the sheet, on top", "csqtt-proxy" in (o["no"]["title"] or "") and o["no"]["err"] and o["no"]["port"] == "56024", o)
        check("[3] confirming through saves once, with the version and the port", [(p["status"], p["body"].get("line"), p["body"].get("listen")) for p in o["posts"]] == [(200, "2.5", "203.0.113.10:56024")], o)
    scenario("[3] another version and the listen port, one question cancelled", s3)

    def s4():
        o = run("""const sh = await open('wdtt:wdtt1'); const picked = await pick(sh, /^Server fork/, /./); typeInto(field(sh, /^Listen port/).querySelector('input'), '56030'); await sleep(300); go();
          const a = await asked(/^Switch to/); go(); const b = await asked(/endpoint or port/); go(); await gone(); await sleep(500);
          return { picked, a, b, left: title(top()), posts: posts() };""")
        check("[4] the fork's question can be answered", o["picked"] and o["a"]["press"], o)
        check("[4] the endpoint's question after it can be answered", o["b"]["press"], o)
        check("[4] one save, with the port", [(p["status"], p["body"].get("listen"), p["body"].get("fork_switch")) for p in o["posts"]] == [(200, "203.0.113.10:56030", True)], o)
    scenario("[4] WDTT: another fork and the listen port", s4)

    MOD = "(async n => import(performance.getEntriesByType('resource').map(r => r.name).find(u => new RegExp('/js/' + n + '\\\\.js\\\\?v=').test(u))))"
    def s5():
        view = lambda: tab.ev("(async () => { const V = await %s('views'), S = await %s('store'); await S.Store.poll(); await new Promise(r => setTimeout(r, 600)); "
                              "return { mode: V.usersView.mode, msgs: !!document.querySelector('.msg-cols'), icon: !!document.querySelector('.pm-msgs') }; })()" % (MOD, MOD), timeout=30)
        tab.ev("location.hash = '#/users'; true"); time.sleep(1)
        tab.ev("document.querySelector('.pm-msgs').click()"); a = view()
        for i in (1, 2, 3):
            must(call("POST", "/api/csqtt/delete", {"node": A["id"], "iface": "csqtt%d" % i}), "delete csqtt%d" % i)
        ROWS["csqtt"] = []; sync(); b = view()
        must(call("POST", "/api/csqtt/set", {"node": A["id"], "iface": "csqtt9", "listen": "203.0.113.10:56040", "tun_addr": "10.19.0.1/24", "title": "", "params": "",
                                             "block": [], "line": "2.5"}), "csqtt9"); c = view()
        check("[5] Messages opens from its icon while there is a csqtt server", a["msgs"] and a["icon"], a)
        check("[5] with the last csqtt server gone the screen shows the users, and no Messages icon", not b["msgs"] and not b["icon"], b)
        check("[5] a new csqtt server brings the icon back, and the screen stays on the users", c["icon"] and not c["msgs"], c)
    scenario("[5] the Users screen after the last csqtt server goes", s5)

    def s6():
        for lang, want in (("en", "No connection to the panel. Check the network and try again."), ("ru", "Нет связи с панелью. Проверьте сеть и попробуйте ещё раз.")):
            tab.ev("window.__before = 1; localStorage.setItem('swg-lang', %s); location.hash = %s; location.reload(); true" % (json.dumps(lang), json.dumps("#/node/" + A["id"])))
            for _ in range(200):
                try:
                    if tab.ev("!window.__before && !!document.querySelector('.ifcard.tp[data-rid=\"wdtt:wdtt1\"]')"):   # the reloaded page, not the one leaving
                        break
                except Exception:
                    pass
                time.sleep(0.1)
            br.send("Network.enable", {}, session=tab.s)
            run("await open('wdtt:wdtt1'); typeInto(top().querySelector('.field input'), 'Office'); await sleep(200); return true;")
            off = {"latency": 0, "downloadThroughput": -1, "uploadThroughput": -1}
            br.send("Network.emulateNetworkConditions", dict(off, offline=True), session=tab.s)
            o = run("""go(); await until(() => top().querySelector('.formmsg.err')); const e = top().querySelector('.formmsg.err');
              return { msg: e ? e.textContent.trim() : null, title: top().querySelector('.field input').value };""")
            br.send("Network.emulateNetworkConditions", dict(off, offline=False), session=tab.s)
            check("[6] %s: the sheet says «%s», the edit kept" % (lang, want), o == {"msg": want, "title": "Office"}, o)
            close_all()
    scenario("[6] no connection to the panel", s6)

    def s7():       # ui.js loaded once more beside the page's own: a module nobody has registered a renderer with yet
        o = tab.ev("""(async () => { const u = performance.getEntriesByType('resource').map(r => r.name).find(x => /\\/js\\/ui\\.js\\?v=/.test(x)); const U = await import(u + '&early=1');
          const none = [], got = []; U.setModalRenderer(s => none.push(s.length)); const quiet = none.length; U.setModalRenderer(() => {});
          U.pushModal('a sheet'); U.setModalRenderer(s => got.push([...s])); U.pushModal('its question'); U.closeModal(); return { quiet, got }; })()""", timeout=30)
        check("[7] a sheet opened before the renderer is registered is drawn at the registration, and what follows as ever",
              o == {"quiet": 0, "got": [["a sheet"], ["a sheet", "its question"], ["a sheet"]]}, o)
    scenario("[7] a sheet opened in the page's first moment", s7)
finally:
    stop.set()
    if br:
        try:
            br.close()
        except Exception:
            pass
    srv.terminate()
    try:
        srv.wait(5)
    except Exception:
        srv.kill()
    shutil.rmtree(D, ignore_errors=True)
    if WEB != ROOT:
        shutil.rmtree(WEB, ignore_errors=True)

print()
if PERTURB:
    if FAILS:
        print("PERTURB OK (%s) — %d checks went red" % (PERTURB, len(FAILS))); sys.exit(0)
    print("PERTURB FAILED — %s undone and every check still passed" % PERTURB); sys.exit(1)
if FAILS:
    print("FAILED: %d — %s" % (len(FAILS), "; ".join(FAILS))); sys.exit(1)
print("ALL PASS")
