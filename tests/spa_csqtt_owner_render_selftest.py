#!/usr/bin/env python3
"""csqtt 2.6.1's owner controls in a real browser (card csqtt-limits; js/csqtt-owner.js): the real SPA on a real
swg-panel-server, the node played by POSTing snapshots.

  [1] server     the server's window, «Who can connect»: the number, the two switches, who each cuts this week, «Counting since…»
                 only under 7 days; one Save writes them, and only what changed; a wrong number says so and saves nothing
  [2] ask        a switch that cuts somebody asks first, two switches ask one after the other, binding turned off asks too; a
                 question left unanswered saves nothing
  [3] older      a csqtt 2.6.0 server, and a node whose swg-noded can't hand them on: one line saying why, no field
  [4] device     the device's window: its two numbers with the server's as the placeholder, saved and cleared; the bound devices
                 with «Unbind» only while the server binds; it asks, sends that exact binding and shows «Unbinding…» until the
                 node reports it gone
  [6] client     what is fixed in people's apps (card csqtt-client-settings), each beside what it is about: people's own or set; one Save sends only what
                 changed, a count out of range says so, a setting is taken back; «Required rule» in App routing, the server's and
                 an exception's; an older server shows only what is set there, as not in force
  [7] versions   a switch to MRTT or 2.1, and a rollback, name every setting that stops applying, by its name on screen; the way
                 back names what applies again; nothing set, nothing said
  [8] dns        «Backup way through DNS»: only under «From the server», on unless switched off; the node looks once when the window
                 opens; what it found is said, and nothing while an edit is unsaved; one Save switches it off; an old node: why not
  [5] both languages, no field wider than its window at 360 px; every text has its Russian; the console is clean

Run: python3 tests/spa_csqtt_owner_render_selftest.py    (0 = pass; SPA_SHOTS=<dir> keeps screenshots)
     --perturb <name>  plants one regression and expects RED on its section (PLANTS)
"""
import base64, http.client, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time
os.environ["SWG_NFT_CLI_ONLY"] = "1"
os.environ["SWG_PANEL_STATE_TTL"] = "0"      # a page opened right after a node's report or a save reads that, not a state up to 2 s old

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from cdp_pipe import Browser, Tab   # noqa: E402

PLANTS = {   # name: (section, file, anchor, replacement)
    "section": ("[1]", "js/csqtt-owner.js", '  if (why) return html\x60<div class="field" style="margin:0">', '  return null;\n  if (why) return html\x60<div class="field" style="margin:0">'),
    "only": ("[1]", "js/csqtt-owner.js", "...(changed.strict ? { strict_apps: now.strict } : {}),", "strict_apps: now.strict,"),
    "since": ("[1]", "js/csqtt-owner.js", "${since && panelNowS() - since < WEEK ?", "${since ?"),
    "ask": ("[2]", "js/csqtt-owner.js", "&& (fresh || oldApps(rows, i, i ? ownWord(node, iface) : null).length));", "&& false);"),
    "off": ("[2]", "js/csqtt-owner.js", '  if (o.was.bind && !o.now.bind) asks.push(["unbind"]);', ""),
    "patch": ("[3]", "js/csqtt-guard.js", "w = [2, 6, 1];", "w = [2, 6, 0];"),
    "notinforce": ("[3]", "js/csqtt-owner.js", ".filter(([k]) => o.was[k]).map(([k, title])", ".filter(() => false).map(([k, title])"),
    "offsave": ("[3]", "js/turn.js", "ownHere && own.dirty && (own.offOnly || !why);", "ownHere && own.dirty && !why;"),
    "lost": ("[3]", "js/turn.js", 'own.dirty ? (own.offOnly ? "" : why) || own.err : ""]', 'own.dirty ? own.err : ""]'),
    "rollback": ("[3]", "js/csqtt-owner.js", '  if (!ver || ownBuild(ver)) return "";', '  return "";'),
    "takeover": ("[3]", "js/csqtt-guard.js", "  if (!s.strict_apps && !s.bind_devices) return null;", "  return null;"),
    "cardword": ("[3]", "js/turn.js", 'guard !== "word" || (cmap[en.cid] || {}).csqtt_word', "true"),
    "altword": ("[3]", "js/peer-ui.js", ' && (csqttGuarded(rb, bind) !== "word" || cmap[cid].csqtt_word)', ""),
    "copydown": ("[5]", "app.css", ".ro-act:has(>.mono:not(.ro-note)){", ".ro-act:has(>.mono){"),
    "noded": ("[3]", "js/csqtt-owner.js", '(Store.stats[node] || {}).csqtt_owner ? "" :', 'true ? "" :'),
    "bound": ("[4]", "js/csqtt-owner.js", "if (!row || !bindsHere(node, t.iface, wordOf(peer))) return null;", "if (!row) return null;"),
    "copy": ("[2]", "js/csqtt-owner.js", "[node, copyOf(node)].filter(Boolean).map(n => csqttRow(n, iface));", "[csqttRow(node, iface)];"),
    "ips": ("[4]", "js/model.js", "...((t && t.extra_ips) || [])", ""),
    "clonly": ("[6]", "js/csqtt-owner.js", "Object.fromEntries(changed.map(k => [k, val[k]]))", "Object.fromEntries(Object.keys(val).map(k => [k, val[k]]))"),
    "clbad": ("[6]", "js/csqtt-owner.js", "bad = now.streams === \"n\" && !n;", "bad = false;"),
    "clhide": ("[6]", "js/csqtt-owner.js", "  if (why && !s.was[k]) return null;", "  if (why) return null;"),
    "clpick": ("[6]", "js/csqtt-owner.js", "${why && !s.was[k] ? html", "${why ? html"),
    "clsent": ("[6]", "js/turn.js", "...(csDirty ? cs.body : {}), ...(mcDirty", "...(mcDirty"),
    "reqsum": ("[6]", "js/turn.js", "return tpl && a.forced ? html", "return false ? html"),
    "reqhide": ("[6]", "js/turn.js", "  if (why && !on) return null;", ""),
    "reqsend": ("[6]", "js/turn.js", "  ...(a.forced && arOn(a).length ? { forced: true } : {}) });", "  });"),
    "swnote": ("[7]", "js/turn.js", '${own ? html`<p class="hint">${own}</p>` : null}${netsGone}', '${netsGone}'),
    "swback": ("[7]", "js/csqtt-owner.js", 'to === "2.5" ? T("From csqtt 2.6.1 on', 'false ? T("From csqtt 2.6.1 on'),
    "swbind": ("[7]", "js/csqtt-owner.js", '(cfg.bind_devices || (canBind(node, iface) && own.some(p => wordOf(p) === "on"))) && T("Bind to device"),', ''),
    "swnames": ("[7]", "js/csqtt-owner.js", 'T("Fixed in people\'s apps")].filter(Boolean)', '""].filter(Boolean)'),
    "dnsother": ("[8]", "js/csqtt-guard.js", '  if (calls !== "server") return null;\n  const l', '  const l'),
    "dnslook": ("[8]", "js/csqtt-guard.js", "if (runs) api.csqttDnsCheck", "if (false) api.csqttDnsCheck"),
    "dnsdraft": ("[8]", "js/csqtt-guard.js", "const l = !runs || !on || !v ?", "const l = !v ?"),
    "dnswhy": ("[8]", "js/csqtt-guard.js", ': { i: "warn", t: srvText(v.why) };', ': { i: "warn", t: "" };'),
    "dnssend": ("[8]", "js/csqtt-guard.js", ', ...("dns" in draft ? { net_dns: dns } : {}) } };', " } };"),
    "asked": ("[4]", "js/csqtt-owner.js", 'asked.includes(id + "@" + at)', "false"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
SHOTS = os.environ.get("SPA_SHOTS") or ""
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:500]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append(name)


D = tempfile.mkdtemp(prefix="spaown-")
WEB = ROOT
if MODE:
    _sec, _f, _old, _new = PLANTS[MODE]
    _src = open(os.path.join(ROOT, _f), encoding="utf-8").read()
    if _src.count(_old) != 1:
        print("PERTURB FAILED — anchor for %s matched %d times" % (MODE, _src.count(_old))); sys.exit(1)
    WEB = os.path.join(D, "web"); os.makedirs(WEB)
    for it in os.listdir(ROOT):
        p = os.path.join(ROOT, it)
        if os.path.isdir(p) and it in ("js", "m", "vendor", "fonts", "img", "icons"):
            shutil.copytree(p, os.path.join(WEB, it))
        elif os.path.isfile(p) and (it.endswith((".html", ".js", ".css", ".svg", ".png", ".ico", ".json", ".woff2")) or it == "VERSION"):
            shutil.copy(p, os.path.join(WEB, it))
    open(os.path.join(WEB, _f), "w", encoding="utf-8").write(_src.replace(_old, _new))
for d in ("state", "conf", "stats"):
    os.makedirs(os.path.join(D, d))
json.dump({"nodes_path": D + "/state/nodes.json", "roster_path": D + "/state/users.json", "panel_settings_path": D + "/state/panel-settings.json",
           "config_dir": D + "/conf", "stats_dir": D + "/stats", "store_configs": False}, open(os.path.join(D, "fleet.json"), "w"))
sk = socket.socket(); sk.bind(("127.0.0.1", 0)); PORT = sk.getsockname()[1]; sk.close()
srv = subprocess.Popen([sys.executable, os.path.join(ROOT, "swg-panel-server")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env=dict(os.environ, SWG_PANEL_FLEET=D + "/fleet.json", SWG_PANEL_WEB=WEB, SWG_PANEL_HOST="127.0.0.1", SWG_PANEL_PORT=str(PORT),
                                SWG_PANEL_AUTH="", SWG_PANEL_TLS_CERT="", SWG_PANEL_TLS_KEY=""))
ORIGIN = "http://127.0.0.1:%d" % PORT


def call(method, path, body=None, token=None):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=60)
    c.request(method, path, body=json.dumps(body) if body is not None else None,
              headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    r = c.getresponse(); raw = r.read(); c.close()
    try:
        return r.status, json.loads(raw or b"{}")
    except ValueError:
        return r.status, {"raw": raw[:200]}


stop, br, BAD = threading.Event(), None, []
try:
    for _ in range(600):
        try:
            if call("GET", "/api/state")[0] == 200:
                break
        except Exception:
            time.sleep(0.1)

    def must(r, what):
        assert r[0] == 200 and r[1].get("ok", True) is True, (what, r)
        return r[1].get("data")
    n = must(call("POST", "/api/nodes/create", {"name": "q-node", "endpoint_host": "203.0.113.7"}), "node")
    NID, TOK = n["id"], n["token"]
    NOW = int(time.time())
    D1, D2 = "3491150b" + "0" * 24, "a07f22c1" + "1" * 24
    S = {"ver": "2.6.1", "owner": True, "store": {"ice_lock": True, "dtls_only": True, "since": NOW - 30 * 86400, "words_since": NOW - 3 * 86400}, "pw": {}}

    def sync():
        s = {"hostname": "q-node", "generated_at": int(time.time()), "noded_version": "1.8.14-beta", "kind": "baremetal", "turn_manage": True, "interfaces": {},
             "turn_proxies": [], "node_ips": ["203.0.113.7"], "node_ifaces": ["eth0"], "csqtt_lines": ["2.1", "2.5"], "csqtt_switches": 1,
             "csqtt": [{"iface": "csqtt1", "kind": "csqtt", "fork": "csqtt", "active": "active", "line": "2.5", "version": S["ver"], "listen": "0.0.0.0:46000",
                        "tun_addr": "10.66.80.1/24", "store": S["store"], "passwords": S["pw"]}]}
        if S["owner"]:
            s["csqtt_owner"] = S.get("hands", 1)
        if S.get("dns") is not None:
            s["csqtt_dns"] = S["dns"]
        r = call("POST", "/api/node/sync", {"snapshot": s}, token=TOK)
        ask = ((r[1].get("csqtt") or {}).get("csqtt1") or {}).get("net_dns_check")
        if ask and S.get("dns"):                          # the node looked again: what it found, and which question it answered
            S.setdefault("looks", set()).add(ask)
            S["dns"] = {"csqtt1": dict(S["dns"]["csqtt1"], check=ask)}
        return r
    must(sync(), "sync")
    must(call("POST", "/api/csqtt/set", {"node": NID, "iface": "csqtt1", "tun_addr": "10.66.80.1/24", "listen": "0.0.0.0:46000", "max_passwords": 500,
                                         "stopped": False, "fork": "csqtt"}), "server")
    uid = must(call("POST", "/api/users/create", {"name": "Anna"}), "user")["id"]
    for t in ("phone", "laptop"):
        must(call("POST", "/api/csqtt-peer/create", {"node": NID, "iface": "csqtt1", "title": t, "user_id": uid}), "device")

    def peers():
        return {p["title"]: p for p in json.load(open(D + "/state/users.json"))["peers"].values()}

    def rec():
        return json.load(open(D + "/state/nodes.json"))[NID]["csqtt"]["csqtt1"]
    PW = {t: p["csqtt_password"] for t, p in peers().items()}
    S["pw"] = {PW["phone"]: {"ip": "10.66.80.2", "old": [NOW - 7200, NOW - 7200]}, PW["laptop"]: {"ip": "10.66.80.3", "old": [None, NOW - 90000]}}
    must(sync(), "sync")

    def keep():
        while not stop.wait(1):
            try:
                sync()
            except Exception:
                pass
    threading.Thread(target=keep, daemon=True).start()
    br = Browser()
    MOD = "(async n => import(performance.getEntriesByType('resource').map(r => r.name).find(u => new RegExp('/js/' + n + '\\\\.js\\\\?v=').test(u))))"

    def app(lang, size=(1280, 900)):
        tab = Tab(br)
        br.send("Emulation.setDeviceMetricsOverride", {"width": size[0], "height": size[1], "deviceScaleFactor": 1.5, "mobile": size[0] < 500}, session=tab.s)
        br.send("Page.addScriptToEvaluateOnNewDocument", {"source": "try { localStorage.setItem('swg-lang', %s); } catch (_) {}" % json.dumps(lang)}, session=tab.s)
        tab.goto(ORIGIN + "/#/users")
        for _ in range(200):
            try:
                if tab.ev("!!document.querySelector('.urow')"):
                    break
            except Exception:
                pass
            time.sleep(0.1)
        settle(tab, 1500)
        return tab

    def settle(tab, ms=600):
        tab.ev("new Promise(r => setTimeout(r, %d))" % ms, timeout=15)

    def mod(tab, module, body):
        return tab.ev("(async () => { const M = await %s(%s); %s })()" % (MOD, json.dumps(module), body), timeout=30)

    def sheet(tab):
        return tab.ev("(([...document.querySelectorAll('.overlay.show .sheet')].pop()) || {}).innerText || ''")

    def openm(tab, module, comp, props):    # a sheet by its component, with live data from the store
        tab.ev("""(async () => { const M = await %s(%s), U = await %s('ui'), S = await %s('store');
          const { h } = await import('preact'); U.closeAllModals(); await new Promise(r => setTimeout(r, 300));
          const nrec = S.Store.nodes.find(n => n.id === %s); U.openModal(h(M[%s], %s)); return true; })()"""
               % (MOD, json.dumps(module), MOD, MOD, json.dumps(NID), json.dumps(comp), props), timeout=30)
        settle(tab)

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


    CLICK = """(t => { const o = [...document.querySelectorAll('.overlay.show')].pop(); if (!o) return false;
      const b = [...o.querySelectorAll('button, .disc-h, .disc-head, summary, [role=button]')].filter(x => x.offsetParent && x.textContent.trim().toLowerCase().includes(t.toLowerCase())).pop();
      if (!b) return false; b.click(); return true; })(%s)"""
    SW = """(t => { const o = [...document.querySelectorAll('.overlay.show')].pop(); if (!o) return false; const l = [...o.querySelectorAll('label.toggle-row')].find(x => x.textContent.includes(t));
      if (!l) return false; (l.querySelector('input, button, [role=switch], .switch') || l).click(); return true; })(%s)"""
    INP = """(([t, v]) => { const o = [...document.querySelectorAll('.overlay.show')].pop(); if (!o) return null; const f = [...o.querySelectorAll('.field')].find(x => { const l = x.querySelector('label'); return l && l.textContent.trim() === t; });
      const i = f && f.querySelector('input'); if (!i) return null; if (v !== null) { i.value = v; i.dispatchEvent(new Event('input', { bubbles: true })); } return [i.value, i.placeholder]; })(%s)"""
    WIDE = """[...document.querySelectorAll('.overlay.show .sheet *')].filter(e => e.offsetParent && !e.closest('.targetopt') && e.getBoundingClientRect().right > innerWidth + 1).map(e => e.className || e.tagName).slice(0, 4)"""
    COUNT = "document.querySelectorAll('.overlay.show').length"
    ev = lambda tab, js, a: tab.ev(js % json.dumps(a))

    def grp(tab, g):      # a group of the server's window: from the menu, on a narrow window through its list
        got = tab.ev("""(async g => { const o = [...document.querySelectorAll('.overlay.show')].pop(), b = o && o.querySelector('.gs-back'); if (b) { b.click(); await new Promise(r => setTimeout(r, 200)); }
          const i = o && o.querySelector('.gs-i[data-g="' + g + '"]'); if (!i) return false; i.click(); return true; })(%s)""" % json.dumps(g)); settle(tab, 400)
        return got

    def server(tab, g):
        openm(tab, "turn", "CsqttServerSheet", "{ node: %s, iface: 'csqtt1', at: %s }" % (json.dumps(NID), json.dumps(g))); settle(tab, 500)
    BOX = "[...document.querySelectorAll('.overlay.show .gs-p:not([hidden]) .gs-box input')].map(i => i.checked)"
    UNBOX = "(i => { document.querySelectorAll('.overlay.show .gs-p:not([hidden]) .gs-box input')[i].click(); return true; })(%s)"

    def device(tab, name):
        openm(tab, "sheets-crud", "EditPeerSheet", "{ peer: S.Store.recon.peers.find(p => p.title === %s), done: () => U.closeAllModals(), flash: () => {} }" % json.dumps(name)); settle(tab, 400)

    def until(f, s=12):
        for _ in range(int(s * 5)):
            if f():
                return True
            time.sleep(0.2)
        return False
    RU = {}
    for m in re.finditer(r'^\s+"((?:[^"\\]|\\.)*)":\s*"((?:[^"\\]|\\.)*)"', open(os.path.join(ROOT, "js/lang/ru.js"), encoding="utf-8").read(), re.M):
        RU[json.loads('"%s"' % m[1])] = json.loads('"%s"' % m[2])
    L = lambda lang, s: RU.get(s, "MISSING " + s) if lang == "ru" else s

    print("[1] the server's window")
    for lang in ("en", "ru"):
        t = lambda s: L(lang, s)
        tab = app(lang); server(tab, "who"); s = sheet(tab); shot(tab, "server-" + lang)
        check("[1] %s: the number, both switches, who each would cut, since when it counts" % lang,
              t("Only new apps").lower() in s.lower() and t("Bind to device").lower() in s.lower() and ev(tab, INP, [t("Connections at once"), None]) == ["3", "3"]
              and t("Counting since {v1} — under 7 days.").split("{v1}")[0] in s and len(re.findall(r"\b[12] (?:devices? connected|устройств)", s)) == 2, s[-280:])
        done(tab)
    S["store"]["words_since"] = NOW - 9 * 86400; sync()
    tab = app("en"); server(tab, "who"); s = sheet(tab)
    check("[1] counting for over a week: no such line", "only new apps" in s.lower() and "Counting since" not in s, s[-900:])
    ev(tab, INP, ["Connections at once", "0"]); settle(tab, 300); s = sheet(tab)
    ev(tab, CLICK, "Save"); settle(tab, 700)
    check("[1] a wrong number says so, and is not saved", "a whole number from 1 to 100" in s and "csqtt_devices" not in rec(), (s[-600:], rec()))
    tab.ev("(() => { window.__sent = []; const f = window.fetch; window.fetch = (u, o) => { if (o && o.body) window.__sent.push(String(u) + ' ' + o.body); return f(u, o); }; return true; })()")
    ev(tab, INP, ["Connections at once", "5"]); settle(tab, 300); ev(tab, CLICK, "Save"); ok = until(lambda: rec().get("csqtt_devices") == 5)
    sent = [x for x in tab.ev("window.__sent") if "/api/csqtt/set" in x]
    check("[1] Save writes the number, and no switch nobody touched", ok and len(sent) == 1 and "csqtt_devices" in sent[0] and "strict_apps" not in sent[0]
          and "bind_devices" not in sent[0], (rec(), sent))
    done(tab)

    print("[2] what is asked")
    for lang in ("en", "ru"):
        t = lambda s: L(lang, s)
        tab = app(lang); server(tab, "who"); ev(tab, SW, t("Only new apps")); ev(tab, SW, t("Bind to device")); settle(tab, 300)
        ev(tab, CLICK, t("Save")); settle(tab, 600); q1 = sheet(tab); shot(tab, "ask-strict-" + lang)
        check("[2] %s: asks before old apps are cut, naming them, and saves nothing yet" % lang, t("Take only new apps?") in q1 and "phone" in q1 and "laptop" not in q1 and "strict_apps" not in rec(), q1)
        if lang == "ru":
            done(tab); break
        ev(tab, CLICK, "Turn on and save"); settle(tab, 600); q2 = sheet(tab); shot(tab, "ask-bind-" + lang)
        check("[2] …then before binding, for whom it cuts", "Turn on binding?" in q2 and "laptop" in q2 and "strict_apps" not in rec(), q2)
        ev(tab, CLICK, "Turn on and save")
        check("[2] …then saves both", until(lambda: rec().get("strict_apps") is True and rec().get("bind_devices") is True), rec())
        done(tab); must(call("POST", "/api/csqtt/set", {"node": NID, "iface": "csqtt1", "listen": "0.0.0.0:46000", "strict_apps": False}), "off")
        must(call("POST", "/api/csqtt/set", {"node": NID, "iface": "csqtt1", "listen": "0.0.0.0:46000", "bind_devices": False}), "off")
    must(call("POST", "/api/csqtt/set", {"node": NID, "iface": "csqtt1", "listen": "0.0.0.0:46000", "bind_devices": True}), "bind on")
    S["store"]["bind_devices"] = True; sync()
    tab = app("en"); server(tab, "who"); ev(tab, SW, "Bind to device"); settle(tab, 300); ev(tab, CLICK, "Save"); settle(tab, 600); q = sheet(tab)
    check("[2] binding turned off asks: every binding is forgotten", "Turn off binding?" in q and rec().get("bind_devices") is True, q)
    done(tab)

    keep_ = S["pw"]; S["pw"] = {PW["phone"]: {"ip": "10.66.80.2"}}; sync(); tab = app("en")
    q = tab.ev("""(async () => { const O = await %s('csqtt-owner'), S = (await %s('store')).Store, n = %s; window.__went = false;
      S.nodes = [...S.nodes, { id: 'copy01', name: 'copy', failover_of: n }];
      S.stats = { ...S.stats, copy01: { csqtt: [{ iface: 'csqtt1', store: { words_since: 1 }, passwords: { %s: { old: [Math.floor(Date.now() / 1000) - 60, null] } } }] } };
      O.askCsqttOwner(n, 'csqtt1', { was: {}, now: { strict: true } }, () => { window.__went = true; }); await new Promise(r => setTimeout(r, 400));
      return [window.__went, (document.querySelector('.overlay.show') || {}).textContent || '']; })()""" % (MOD, MOD, json.dumps(NID), json.dumps(PW["phone"])), timeout=30)
    check("[2] seen only by its failover node: asks too, naming them", q[0] is False and "Take only new apps?" in q[1] and "phone" in q[1], q)
    done(tab); S["pw"] = keep_; sync()

    print("[3] older builds")
    for k, v, w in (("ver", "2.6.0", "from csqtt 2.6.1 on"), ("owner", False, "Update this node first")):
        keepv = S[k]; S[k] = v; sync()
        tab = app("en"); server(tab, "who"); until(lambda: w in sheet(tab)); s = sheet(tab)     # the page may open on the state of a moment ago
        device(tab, "phone"); until(lambda: w in sheet(tab)); s2 = sheet(tab)
        check("[3] %s: a line saying why, and no field, in both windows" % w, w in s and "only new apps" not in s.lower() and w in s2 and "streams, at most" not in s2.lower(), (s[-500:], s2[-500:]))
        done(tab); S[k] = keepv; sync()

    must(call("POST", "/api/csqtt/set", {"node": NID, "iface": "csqtt1", "listen": "0.0.0.0:46000", "strict_apps": True}), "strict on")
    S["ver"] = "2.6.0"; sync(); tab = app("en"); server(tab, "who"); s = sheet(tab); shot(tab, "not-in-force-en")
    check("[3] back on 2.6.0 with both on: both shown, as not in force", s.count("Set, but not in force on this server now.") == 2 and "only new apps" in s.lower() and "bind to device" in s.lower(), s[-700:])
    ev(tab, SW, "Only new apps"); settle(tab, 300); ev(tab, CLICK, "Save")
    check("[3] …and one can be turned off there", until(lambda: "strict_apps" not in rec()) and rec().get("bind_devices") is True, rec()); done(tab)
    S["ver"] = "2.6.1"; sync(); tab = app("en"); server(tab, "who"); until(lambda: ev(tab, INP, ["Connections at once", None])); typed = ev(tab, INP, ["Connections at once", "9"]); settle(tab, 300)
    S["ver"] = "2.6.0"; sync(); until(lambda: "from csqtt 2.6.1 on" in sheet(tab)); ev(tab, CLICK, "Save"); settle(tab, 900); s = sheet(tab)
    check("[3] the server went back while the number was typed: Save says so, and saves nothing", (typed or [""])[0] == "9" and "from csqtt 2.6.1 on" in s and rec().get("csqtt_devices") != 9, (typed, s[-400:], rec())); done(tab)
    tab = app("en")
    q = tab.ev("""(async () => { const O = await %s('csqtt-owner'), G = await %s('csqtt-guard'), T = await %s('turn'), { render, h } = await import('preact'); const at = (c, p) => { const d = document.createElement('div'); render(h(c, p), d); return d.textContent; };
      const both = { ice_lock: false, strict_apps: true, bind_devices: true, devices: 7 }, plain = { ice_lock: false };
      globalThis.PU = await %s('peer-ui');
      return [O.csqttOwnerRollbackNote(%s, ['csqtt1'], '2.6.0'), O.csqttOwnerRollbackNote(%s, ['csqtt1'], '2.6.1'), at(G.CsqttKeptRows, { store: both }), at(G.CsqttOwnerLeft, { store: both }),
        at(G.CsqttOwnerLeft, { store: plain }), T.appEntries('csqtt', '2.5', 'android', 'word').map(e => e.cid), T.appEntries('csqtt', '2.5', 'android', false).length,
        T.appEntries('csqtt', '2.5', 'windows', 'word').map(e => e.cid), T.appEntries('csqtt', '2.5', 'windows', true).length,
        ...[{ strict_apps: true }, { ice_lock: true, dtls_only: true }].map(st => (globalThis.PU).csqttClientIds({ fork: 'csqtt', line: '2.5', version: '2.6.1', store: st })),
        T.appEntries('csqtt', '2.5', 'ios', 'word').map(e => e.cid), T.appEntries('csqtt', '2.5', 'ios', true).map(e => e.cid)]; })()"""
               % (MOD, MOD, MOD, MOD, json.dumps(NID), json.dumps(NID)), timeout=30)
    check("[3] an older build picked in Version & rollback: says what stops holding, on which server; a newer one says nothing", "2.6.0" in q[0] and "csqtt1" in q[0] and q[1] == "", q[:2])
    check("[3] the take-over names the switches and the number, and what does not come across", "Only new apps" in q[2] and "Bind to device" in q[2] and "7" in q[2]
          and "bindings don't come across" in q[3] and "main password" in q[3] and q[4] == "", q[2:5])
    check("[3] the panel's own app lists: only the apps that say what such a server asks for", q[5] == ["csqttapp"] and q[6] > 1 and q[7] == ["csqsocks"] and q[8] == 1, q[5:9])
    check("[3] …an app that passes the check and doesn't say it is left out: the iPhone's", q[11] == [] and q[12] == ["vkturnproxy"], q[11:])
    check("[3] …and the device's Alternatives the same", sorted(q[9]) == ["csqsocks", "csqttapp"] and len(q[10]) > 2, q[9:11])
    done(tab); S["ver"] = "2.6.1"; sync()

    print("[4] the device's window")
    S["pw"][PW["phone"]]["bound"] = [[D1, NOW - 5 * 86400, NOW - 7200], [D2, NOW - 86400, NOW - 60]]; sync()
    for lang in ("en", "ru"):
        t = lambda s: L(lang, s)
        for size in ((1280, 1400), (360, 1600)):
            tab = app(lang, size); device(tab, "phone"); s = sheet(tab); shot(tab, "device-%s-%d" % (lang, size[0]))
            check("[4] %s %d: the server's number stands in the empty field; two bound devices" % (lang, size[0]), ev(tab, INP, [t("Connections at once"), None]) == ["", "5"]
                  and "3491150b" in s and "a07f22c1" in s and t("Bound devices: {v1} of {v2}").replace("{v1}", "2").replace("{v2}", "5").lower() in s.lower(), s[-1200:])
            w = tab.ev(WIDE); server(tab, "who"); shot(tab, "server-%s-%d" % (lang, size[0])); w += tab.ev(WIDE)
            check("[5] %s %d: nothing wider than the window" % (lang, size[0]), not w, w)
            done(tab)
    tab = app("en"); device(tab, "phone"); ev(tab, INP, ["Streams, at most", "2"]); settle(tab, 200); s = sheet(tab)
    ev(tab, INP, ["Streams, at most", "20"]); ev(tab, INP, ["Connections at once", "2"]); settle(tab, 200); ev(tab, CLICK, "Save")
    ok = until(lambda: (peers()["phone"].get("csqtt_streams"), peers()["phone"].get("csqtt_devices")) == (20, 2)); done(tab)
    tab = app("en"); device(tab, "phone"); got = [ev(tab, INP, [x, None])[0] for x in ("Streams, at most", "Connections at once")]
    ev(tab, INP, ["Streams, at most", ""]); ev(tab, INP, ["Connections at once", ""]); settle(tab, 200); ev(tab, CLICK, "Save")
    check("[4] its numbers are checked, saved, shown again and cleared", "a whole number from 3 to 100" in s and ok and got == ["20", "2"]
          and until(lambda: not ({"csqtt_streams", "csqtt_devices"} & set(peers()["phone"]))), (ok, got, peers()["phone"]))
    done(tab)
    tab = app("en"); device(tab, "phone"); ev(tab, CLICK, "Unbind"); settle(tab, 500); q = sheet(tab); shot(tab, "ask-unbind-en")
    ev(tab, CLICK, "Unbind"); settle(tab, 1200)
    rep = lambda: must(call("GET", "/api/state"), "state")
    asked = lambda: next(n for n in rep()["nodes"] if n["id"] == NID).get("csqtt_unbinds") or {}
    check("[4] Unbind asks, saying what to do next, and sends that exact binding", "Unbind device a07f22c1?" in q and "10 minutes" in q
          and until(lambda: asked() == {"csqtt1": ["%s@%d" % (D2, NOW - 86400)]}), (q, asked()))
    check("[4] …and the window says so until it is gone", until(lambda: "Unbinding…" in sheet(tab)), sheet(tab)[-700:])
    S["pw"][PW["phone"]]["bound"].pop(); sync()
    check("[4] …then it is off the list", until(lambda: "a07f22c1" not in sheet(tab) and "3491150b" in sheet(tab)), sheet(tab)[-700:]); done(tab)
    must(call("POST", "/api/csqtt/set", {"node": NID, "iface": "csqtt1", "listen": "0.0.0.0:46000", "bind_devices": False}), "bind off")
    S["store"]["bind_devices"] = False; sync()
    tab = app("en"); device(tab, "phone"); s = sheet(tab); done(tab)
    check("[4] the server doesn't bind: no list", "streams, at most" in s.lower() and "3491150b" not in s, s[-700:])

    tab = app("en")
    q = tab.ev("""(async () => { const M = await %s('model'), S = (await %s('store')).Store; S.nodes = S.nodes.map(n => ({ ...n, doh_peers: { '10.66.80.9': 1 } }));
      return [M.peerUncategorised({ node: %s, ip: '10.66.80.2', extra_ips: ['10.66.80.9'] }), M.peerUncategorised({ node: %s, ip: '10.66.80.2', extra_ips: [] })]; })()"""
               % (MOD, MOD, json.dumps(NID), json.dumps(NID)), timeout=30)
    check("[4] a further phone on encrypted DNS marks its device", q == [True, False], q); done(tab)

    print("[6] client settings, required rule")
    PICK = """(async ([l, v]) => { const o = [...document.querySelectorAll('.overlay.show')].pop(); const f = o && [...o.querySelectorAll('.field')].filter(x => { const a = x.querySelector('label'); return a && a.textContent.trim() === l; }).pop();
      const b = f && f.querySelector('button'); if (!b) return null; if (v === null) return b.textContent.replace('▾', '').trim(); b.click(); await new Promise(r => setTimeout(r, 250));
      const i = [...document.querySelectorAll('.ddpop [role=option], .ddpop .ddopt, .ddpop button')].find(x => x.textContent.trim() === v); if (!i) return 'no option: ' + (document.querySelector('.ddpop') || {}).innerText; i.click(); await new Promise(r => setTimeout(r, 200)); return b.textContent.replace('▾', '').trim(); })(%s)"""
    SENT = "(() => { window.__sent = []; const f = window.fetch; window.fetch = (u, o) => { if (o && o.body) window.__sent.push(String(u) + ' ' + o.body); return f(u, o); }; return true; })()"
    setq = lambda **b: must(call("POST", "/api/csqtt/set", dict({"node": NID, "iface": "csqtt1", "listen": "0.0.0.0:46000"}, **b)), "set")
    for lang in ("en", "ru"):
        t = lambda s: L(lang, s)
        for size in ((1280, 2500), (360, 3300)):
            tab = app(lang, size); server(tab, "apps"); b = tab.ev(BOX) + [ev(tab, PICK, [t("Local network directly"), None])]; s0 = sheet(tab)
            grp(tab, "calls"); b += tab.ev(BOX) + [ev(tab, PICK, [t("Streams"), None])]; s0 += sheet(tab)
            check("[6] %s %d: five settings, each people's own to choose, each beside what it is about" % (lang, size[0]), b == [True, t("People choose"), True, True, t("People choose")] and s0.count(t("People can change this in their app")) == 3, (b, s0[-700:]))
            tab.ev(UNBOX % 0); ev(tab, PICK, [t("Streams"), t("A set number")]); settle(tab, 200); s = sheet(tab); note = t("Old apps don't keep to this. To have the server refuse them, turn on «Only new apps».")
            check("[6] %s %d: only with something fixed: what holds, and which apps don't keep to it" % (lang, size[0]), note in s and note not in s0, s[-700:])
            shot(tab, "client-%s-%d" % (lang, size[0])); w = tab.ev(WIDE); grp(tab, "apps"); w += tab.ev(WIDE)
            check("[5] %s %d: the new sections are no wider than the window" % (lang, size[0]), not w, w); done(tab)
    tab = app("en", (1280, 1700)); server(tab, "calls"); tab.ev(SENT)
    ev(tab, PICK, ["Streams", "A set number"]); ev(tab, INP, ["Streams", "101"]); settle(tab, 200)
    ev(tab, CLICK, "Save"); settle(tab, 600); s = sheet(tab); n0 = [x for x in tab.ev("window.__sent") if "/api/csqtt/set" in x]
    check("[6] a count out of range says so, and nothing is sent", "a whole number from 3 to 100" in s and not n0, (s[-500:], n0))
    ev(tab, INP, ["Streams", "30"]); grp(tab, "apps"); ev(tab, PICK, ["Local network directly", "Off"]); settle(tab, 200); ev(tab, CLICK, "Save")
    ok = until(lambda: rec().get("client_set") == {"streams": 30, "lan": False}); sent = [x for x in tab.ev("window.__sent") if "/api/csqtt/set" in x]
    check("[6] Save writes them, and names only what changed", ok and len(sent) == 1 and '"client_set":{"streams":30,"lan":false}' in sent[0], (rec(), sent)); done(tab)
    tab = app("en", (1280, 1700)); server(tab, "calls"); got = [ev(tab, PICK, ["Streams", None])]; ev(tab, PICK, ["Streams", "Dynamic"]); grp(tab, "apps")
    got.append(ev(tab, PICK, ["Local network directly", None])); ev(tab, PICK, ["Local network directly", "People choose"]); settle(tab, 200); ev(tab, CLICK, "Save")
    check("[6] shown again, changed, one given back to the user", got == ["A set number", "Off"] and until(lambda: rec().get("client_set") == {"streams": 0}), (got, rec())); done(tab)

    tab = app("en", (1280, 1700)); server(tab, "apps"); s0 = sheet(tab); ev(tab, SW, "Required rule"); settle(tab, 200)
    tab.ev("(() => { const i = [...document.querySelectorAll('.overlay.show textarea')].find(x => x.placeholder.startsWith('ya.ru')); if (!i) return 0; i.value = 'ya.ru'; i.dispatchEvent(new Event('input', { bubbles: true })); return 1; })()"); settle(tab, 300)
    ev(tab, SW, "Required rule"); settle(tab, 300); s = sheet(tab); shot(tab, "required-en"); ev(tab, CLICK, "Save")
    check("[6] a rule that sets nothing can't be required; one that does is, and the menu says there is a rule", "Fill in the rule above first." in s0 and "A rule for sites or addresses" in s and "It holds whatever the user chooses" in s
          and until(lambda: (rec().get("app_routing") or {}).get("forced") is True) and rec()["app_routing"]["domains"] == ["ya.ru"], (s0[-300:], s[:900], rec())); done(tab)
    setq(app_routing=None, app_routing_except=[{"who": {"users": [uid]}, "app_routing": {"domains": ["vk.com"], "forced": True}}])
    tab = app("ru", (1280, 1700)); server(tab, "apps"); s = sheet(tab); shot(tab, "exception-ru"); done(tab)
    check("[6] an exception's own rule too, said in its row", L("ru", "app rule|required") in s, s[:1200])
    setq(app_routing={"domains": ["ya.ru"], "forced": True}, app_routing_except=[], client_set={"calls": True}); S["ver"] = "2.6.0"; sync()
    tab = app("en", (1280, 1700)); server(tab, "calls"); s = sheet(tab); got = [ev(tab, PICK, ["Streams", None])] + tab.ev(BOX); grp(tab, "apps"); got += tab.ev(BOX); s2 = sheet(tab); shot(tab, "client-not-in-force-en")
    check("[6] back on 2.6.0: only what is set, as not in force, in both places", "from csqtt 2.6.1 on" in s2 and got == ["Dynamic", False] and [x.count("Set, but not in force on this server now.") for x in (s, s2)] == [2, 1], (got, s[-900:], s2[-900:]))
    ev(tab, SW, "Required rule"); grp(tab, "calls"); False in got and tab.ev(UNBOX % 0); ev(tab, PICK, ["Streams", "People choose"]); settle(tab, 200); ev(tab, CLICK, "Save")
    check("[6] …and all of it can be taken back there", until(lambda: "client_set" not in rec() and "forced" not in (rec().get("app_routing") or {"forced": 1})), rec()); done(tab)
    tab = app("en", (1280, 1700)); server(tab, "apps"); s = sheet(tab); done(tab)
    check("[6] …then nothing offers it there", "required rule" not in s.lower() and "a rule for sites or addresses" in s.lower(), s[-500:]); S["ver"] = "2.6.1"; sync()

    print("[7] another version")
    setq(strict_apps=True, bind_devices=True, csqtt_devices=5, client_set={"dns": True}, app_routing={"domains": ["ya.ru"], "forced": True})
    must(call("POST", "/api/peers/update", {"peer_id": peers()["phone"]["id"], "csqtt_streams": 20}), "streams")
    for lang in ("en", "ru"):
        t = lambda s: L(lang, s)
        tab = app(lang)
        q = tab.ev("""(async () => { const T = await %s('turn'), O = await %s('csqtt-owner'), U = await %s('ui'), S = (await %s('store')).Store; const n = %s, cfg = S.nodes.find(x => x.id === n).csqtt_cfg.csqtt1;
          const ask = async (run, to, c) => { U.closeAllModals(); await new Promise(r => setTimeout(r, 250)); T.askCsqttLine({ run }, n, 'csqtt1', c, to, () => {}); await new Promise(r => setTimeout(r, 350)); return ([...document.querySelectorAll('.overlay.show')].pop() || {}).innerText || ''; };
          const out = [await ask('2.5', 'mrtt', cfg)]; window.__shot = 1; out.push(await ask('2.5', '2.1', cfg), await ask('mrtt', '2.5', cfg), await ask('2.1', 'mrtt', cfg),
            await ask('2.5', 'mrtt', { line: '2.5' }), O.csqttOwnerRollbackNote(n, ['csqtt1'], '2.6.0')); await ask('2.5', 'mrtt', cfg); return out; })()""" % (MOD, MOD, MOD, MOD, json.dumps(NID)), timeout=60)
        shot(tab, "switch-mrtt-" + lang); done(tab)
        nm = lambda *k: ", ".join("«%s»" % t(x) for x in k); T_ = lambda k, **v: re.sub(r"\{(v\d)\}", lambda m: v[m[1]], t(k))
        allof = nm("Only new apps", "Bind to device", "Connections at once", "Streams, at most", "Required rule", "Fixed in people's apps")
        stops = "{v1} has no {v2}: on {v3} this stops applying until csqtt 2.6.1 or newer runs there."
        check("[7] %s: to MRTT — every setting that stops applying, by name" % lang, T_(stops, v1="MRTT", v2=allof, v3="csqtt1") in q[0], q[0])
        check("[7] %s: to 2.1 — the same without the rule, which is removed" % lang, T_(stops, v1="csqtt 2.1", v2=nm("Only new apps", "Bind to device", "Connections at once", "Streams, at most", "Fixed in people's apps"), v3="csqtt1") in q[1]
              and T_("Its App routing is removed: {v1} has none.", v1="csqtt 2.1") in q[1], q[1])
        check("[7] %s: the way back — it applies again; between two that have none, nothing" % lang, T_("From csqtt 2.6.1 on, this applies on {v1} again: {v2}.", v1="csqtt1", v2=allof) in q[2]
              and nm("Only new apps") not in q[3] and q[3], q[2:4])
        check("[7] %s: a rollback says the same sentence" % lang, q[5] == T_(stops, v1="csqtt 2.6.0", v2=allof, v3="csqtt1"), q[5])
    check("[7] nothing of the server's own set: only the device's cap is named", nm("Streams, at most") in q[4] and nm("Fixed in people's apps") not in q[4], q[4])

    print("[8] the way through DNS")
    NAME, ARRIVE = "Backup way through DNS", "Requests do not arrive: open port 53 (UDP) at the hosting provider"
    setq(strict_apps=False, bind_devices=False, csqtt_devices=None, client_set={"dns": None}, app_routing=None, vk_calls="hashes")
    S["dns"] = {"csqtt1": {"s": "bad", "k": "arrive", "at": NOW}}; sync()
    tab = app("en", (1280, 1700)); server(tab, "calls"); settle(tab, 400); s = sheet(tab); done(tab)
    check("[8] another way of the calls: no such switch", "How devices join the call".lower() in s.lower() and NAME.lower() not in s.lower() and not S.get("looks"), s[-700:])
    setq(vk_calls="server"); sync()
    for lang in ("en", "ru"):
        t = lambda s: L(lang, s)
        for size in ((1280, 1700), (360, 2200)):
            S["dns"] = {"csqtt1": {"s": "bad", "k": "arrive", "at": NOW}}; was = len(S.get("looks") or ()); sync()
            tab = app(lang, size); server(tab, "calls"); said = until(lambda: len(S.get("looks") or ()) > was) and until(lambda: t(ARRIVE) in sheet(tab)); s = sheet(tab)
            w = tab.ev("[...document.querySelectorAll('.overlay.show .guard-sw, .overlay.show .guard-sw *')].filter(e => e.offsetParent && e.getBoundingClientRect().right > innerWidth).map(e => e.className)")
            shot(tab, "dns-%s-%d" % (lang, size[0]))
            check("[8] %s %d: on, the node looked once, and what it found" % (lang, size[0]), said and t(NAME).lower() in s.lower() and len(S["looks"]) == was + 1 and "net_dns_off" not in rec(), (was, S.get("looks"), s[-900:]))
            check("[5] %s %d: nothing wider than the window" % (lang, size[0]), not w, w)
            if (lang, size[0]) == ("ru", 360):
                break
            done(tab)
    q = tab.ev("""(() => { const d = document.createElement('div'); d.className = 'field'; const row = c => '<div class="ro-field ro-act ' + c;
      d.innerHTML = row('mc-rec"><span class="ro-note mono"><b>vpn.example.com</b> <span class="faint">A</span> 203.0.113.7</span><button class="btn btn-ghost btn-mini">Copy</button></div>');
      document.querySelector('.overlay.show .field').parentNode.append(d); const a = d.querySelector('.ro-note').getBoundingClientRect(), b = d.querySelector('.btn').getBoundingClientRect();
      return [innerWidth, Math.round(a.top), Math.round(a.bottom), Math.round(b.top), Math.round(b.bottom)]; })()""")
    check("[5] 360: «Copy» stays beside its record in the MRTT calls window", q[0] == 360 and q[3] < q[2] and q[4] > q[1], q)
    done(tab); S["dns"] = {"csqtt1": {"s": "ok", "at": int(time.time())}}; sync()
    tab = app("en", (1280, 1700)); server(tab, "calls"); ok = until(lambda: "Works, checked" in sheet(tab)); shot(tab, "dns-works-en"); ev(tab, SW, NAME); settle(tab, 300); s = sheet(tab); ev(tab, CLICK, "Save")
    check("[8] works is said; nothing beside an unsaved edit; one Save switches it off", ok and "Works, checked" not in s and until(lambda: rec().get("net_dns_off") is True), (ok, s[-700:], rec())); done(tab)
    setq(net_dns=True); S["dns"] = None; sync(); tab = app("en", (1280, 1700)); server(tab, "calls"); settle(tab, 900); s = sheet(tab); done(tab)
    check("[8] an older node: the line says to update it", "Update this node first" in s, s[-700:])

    src = open(os.path.join(ROOT, "js/csqtt-owner.js"), encoding="utf-8").read()
    keys = set(re.findall(r'\bT\("((?:[^"\\]|\\.)+)"', src)); tn = set(re.findall(r'\bTn\("((?:[^"\\]|\\.)+)"', src))
    guard_ = {"The bindings don't come across: each link is bound again to the devices that connect first.", "The server's main password becomes an ordinary device: an old app can't connect with it any more."}
    guard_ |= {"Required rule", "Fill in the rule above first.", "app rule|required", "It holds whatever the user chooses: they can only add their own entries to these lists. Old apps take it as an ordinary rule."}
    miss = [k for k in guard_ | keys | tn | {"one|" + k for k in tn} if k not in RU]
    check("[5] every text has its Russian", len(keys) > 30 and not miss, miss)
    check("[5] the console is clean", not BAD, BAD[:3])
finally:
    stop.set()
    if br:
        br.close()
    srv.kill()
    shutil.rmtree(D, ignore_errors=True)
if MODE:
    hit = [f for f in FAILS if f.startswith(PLANTS[MODE][0])]
    print("\nPERTURB %s (%s)" % ("OK" if hit else "FAILED", MODE)); sys.exit(0 if hit else 1)
print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d" % len(FAILS)))
sys.exit(1 if FAILS else 0)
