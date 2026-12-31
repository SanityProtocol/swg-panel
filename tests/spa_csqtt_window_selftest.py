#!/usr/bin/env python3
"""The one window of a csqtt server in a real browser (js/group-sheet.js, js/turn.js CsqttServerSheet): the real SPA on a real
swg-panel-server, the node played by POSTing snapshots.

  [1] fields     every field of every group, changed alone and saved: the request names that setting and nothing else, and the panel
                 stores it; the group's dot stands while it is unsaved
  [2] one save   a change in each of the six groups, going from group to group: nothing typed is lost, ONE request carries them all
  [3] stays      what another tab changed meanwhile is not sent back; an untouched window has nothing to save
  [4] errors     a wrong value of a group that is not open: Save opens that group and says it there, and sends nothing; the menu marks it
  [5] phone      the menu first, a group its own screen; the phone's Back goes from the group to the menu, then closes, asking when
                 something is unsaved
                 (on a computer the keyboard reaches the menu)
  [6] leaving    Stop with something unsaved asks first
  [7] kinds      the groups of a 2.1 server and of MRTT (Advanced there only with something in it); a failover node's copy: said, no field, no Save, no Delete
  [8] both languages, no group wider than its window; every text has its Russian; the console is clean

Run: python3 tests/spa_csqtt_window_selftest.py    (0 = pass; SPA_SHOTS=<dir> keeps screenshots)
     --perturb <name>  plants one regression and expects RED on its section (PLANTS)
"""
import base64, http.client, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, time
os.environ["SWG_NFT_CLI_ONLY"] = "1"

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from cdp_pipe import Browser, Tab   # noqa: E402

PLANTS = {   # name: (section, file, anchor, replacement)
    "left": ("[1]", "js/turn.js", "...(reach !== reach0 ? { reach } : {}), ", ""),
    "every": ("[1]", "js/turn.js", "...(titleDirty ? { title: title.trim() } : {}),", "title: title.trim(),"),
    "dot": ("[1]", "js/turn.js", "    adv: paramsDirty || nicDirty,", "    adv: false,"),
    "unmount": ("[2]", "js/group-sheet.js", "(!seen.current[g.id] ? null :", "(g.id !== id ? null :"),
    "stale": ("[3]", "js/turn.js", "hostDirty ? picked.trim() || \"0.0.0.0\" : lhost || picked.trim() || \"0.0.0.0\"", "host0 || \"0.0.0.0\""),
    "sendall": ("[3]", "js/turn.js", "...(!has || endpointDirty || autoDirty ? {", "...(true ? {"),
    "dnsback": ("[3]", "js/turn.js", "opened = useOpened(cur); ", "opened = cur; "),
    "nodefault": ("[4]", "js/turn.js", "|| DEVICES_DEFAULT;", "|| CSQTT_DEVICES;"),
    "draft": ("[4]", "js/turn.js", "egDirty = egNow !== eg0 || egErr !== egErr0;", "egDirty = egNow !== eg0;"),
    "hook": ("[7]", "js/turn.js", "mc0 = useOpened(mcNow), mcDirty = mcHere && mcNow !== mc0;", "mcDirty = mcHere && mcNow !== useOpened(mcNow);"),
    "limitline": ("[7]", "js/turn.js", "guardWords(g) + (ownHere && !why ?", "guardWords(g) + (ownHere ?"),
    "auto": ("[7]", "js/turn.js", "if (eg.mode === \"auto\" && !eg.nic && !eg.ip) {", "if (false) {"),
    "autolist": ("[7]", "js/turn.js", "if ((n.default_routing || []).some(", "if (false && (n.default_routing || []).some("),
    "cascaded": ("[7]", "js/turn.js", " && r.aud !== \"cascaded\" && (r.category", " && (r.category"),
    "drafthold": ("[4]", "js/routing.js", "const held = v === \"smart\" ? value :", "const held = true ? value :"),
    "tab": ("[5]", "js/ui.js", "Array.from(root.querySelectorAll(\"input,textarea,select,button\"))", "fields().concat(Array.from(root.querySelectorAll(\"button\")))"),
    "noun": ("[8]", "js/lang/ru.js", "  filter: [", "  filterx: ["),
    "stays": ("[4]", "js/turn.js", "if (bad) { setAt(bad[0]); return setMsg", "if (bad) { return setMsg"),
    "warn": ("[4]", "js/group-sheet.js", "${\n  m.warn ?", "${\n  false ?"),
    "back": ("[5]", "js/ui.js", "stepRef.current ? stepRef.current() : tryCloseRef.current()", "tryCloseRef.current()"),
    "discard": ("[6]", "js/turn.js", "(anyEdit ? pushModal(html`<${ConfirmSheet} warn=${true} title=${T(\"Discard", "(false ? pushModal(html`<${ConfirmSheet} warn=${true} title=${T(\"Discard"),
    "emptyadv": ("[7]", "js/turn.js", " && natCards(node).length > 0)) && {", ")) && {"),
    "copy": ("[7]", "js/group-sheet.js", ".forEach(e => { e.disabled = true; });", ";"),
    "copysave": ("[7]", "js/group-sheet.js", "    ro ? footRow(", "    false ? footRow("),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
SHOTS = os.environ.get("SPA_SHOTS") or ""
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:500]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append(name)


D = tempfile.mkdtemp(prefix="spawin-")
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
    for _ in range(150):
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
    STORE = {"ice_lock": True, "dtls_only": True, "since": NOW - 30 * 86400, "words_since": NOW - 30 * 86400}
    S = {"line": "2.5", "ver": "2.6.1", "store": STORE, "cards": []}

    def sync():
        c = {"iface": "csqtt1", "kind": "csqtt", "fork": "mrtt" if S["line"] == "mrtt" else "csqtt", "active": "active", "line": S["line"], "version": S["ver"],
             "listen": rec().get("listen") or "203.0.113.7:56021", "tun_addr": "10.66.80.1/24", "store": S["store"], "passwords": {}, "dns": rec().get("dns") or []}
        return call("POST", "/api/node/sync", {"snapshot": {"hostname": "q-node", "generated_at": int(time.time()), "noded_version": "1.8.14-beta", "kind": "baremetal",
            "turn_manage": True, "turn_bind_any": True, "interfaces": {}, "turn_proxies": [], "node_ips": ["203.0.113.7", "203.0.113.8"], "node_ifaces": ["eth0"], "ether_ifaces": S["cards"],
            "csqtt_lines": ["2.1", "2.5", "mrtt"], "csqtt_switches": 1, "csqtt_owner": 1, "csqtt_ar_pw": 1, "csqtt": [c]}}, token=TOK)

    def rec():
        return (json.load(open(D + "/state/nodes.json"))[NID].get("csqtt") or {}).get("csqtt1") or {}
    setq = lambda **b: must(call("POST", "/api/csqtt/set", dict({"node": NID, "iface": "csqtt1"}, **b)), "set")
    must(sync(), "sync")
    setq(tun_addr="10.66.80.1/24", listen="203.0.113.7:56021", max_passwords=500, stopped=False, fork="csqtt", line="2.5")
    uid = must(call("POST", "/api/users/create", {"name": "Anna"}), "user")["id"]
    must(call("POST", "/api/csqtt-peer/create", {"node": NID, "iface": "csqtt1", "title": "phone", "user_id": uid}), "device")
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

    def settle(tab, ms=400):
        tab.ev("new Promise(r => setTimeout(r, %d))" % ms, timeout=15)

    HOOK = """window.__sent = []; { const f = window.fetch; window.fetch = (u, o) => { if (o && o.body && /\\/api\\/csqtt\\/(set|control|restart|start|stop)/.test(String(u))) window.__sent.push([String(u).replace(/^.*\\/api\\//, ''), JSON.parse(o.body)]); window.__due = (window.__due || 0) + 1; return f(u, o).finally(() => setTimeout(() => window.__due--, 100)); }; } true"""

    def app(lang, size=(1280, 1500), phone=False):
        tab = Tab(br)
        br.send("Emulation.setDeviceMetricsOverride", {"width": size[0], "height": size[1], "deviceScaleFactor": 1, "mobile": phone}, session=tab.s)
        br.send("Page.addScriptToEvaluateOnNewDocument", {"source": "try { localStorage.setItem('swg-lang', %s); localStorage.setItem('swg-ui', %s); } catch (_) {}" % (json.dumps(lang), json.dumps("m" if phone else "d"))}, session=tab.s)
        tab.goto(ORIGIN + "/#/users")
        for _ in range(200):
            try:
                if tab.ev("!!document.querySelector('.urow')"):
                    break
            except Exception:
                pass
            time.sleep(0.1)
        settle(tab, 900); tab.ev(HOOK)
        return tab

    def done(tab):
        for e in tab.mine("Runtime.exceptionThrown"):
            BAD.append(json.dumps(e.get("params", {}).get("exceptionDetails", {}))[:300])
        for e in tab.mine("Runtime.consoleAPICalled"):
            if e.get("params", {}).get("type") == "error":
                BAD.append(json.dumps(e.get("params", {}).get("args", []))[:300])
        tab.close()

    def shot(tab, name):
        if SHOTS:
            open(os.path.join(SHOTS, name + ".png"), "wb").write(base64.b64decode(br.send("Page.captureScreenshot", {"format": "png"}, session=tab.s)["data"]))

    # the top window's parts, as one finds them: a group, a field by its name, a button by its word
    JS = r"""
      const sleep = ms => new Promise(r => setTimeout(r, ms)), top = () => [...document.querySelectorAll('.overlay.show .sheet')].pop();
      const lab = f => ((f.querySelector('label') || {}).textContent || '').replace(/\s+/g, ' ').trim();
      const open = () => top() && top().querySelector('.gs-p:not([hidden])');
      const field = l => [...open().querySelectorAll('.field')].find(f => lab(f).startsWith(l));
      const grp = async g => { const b = top().querySelector('.gs-back'); if (b) { b.click(); await sleep(150); } const i = top().querySelector('.gs-i[data-g="' + g + '"]'); if (!i) return false; i.click(); await sleep(250); return true; };
      const type = (el, v) => { Object.getOwnPropertyDescriptor(el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype, 'value').set.call(el, v); el.dispatchEvent(new Event('input', { bubbles: true })); };
      const put = (l, v) => type(field(l).querySelector('textarea, input'), v);
      const pick = async (l, v) => { field(l).querySelector('.ddbtn').click(); await sleep(250); const o = [...document.querySelectorAll('.ddpop .ddopt')].find(b => b.textContent.trim().startsWith(v)); if (!o) throw new Error('no option ' + v + ' in ' + (document.querySelector('.ddpop') || {}).innerText); o.click(); await sleep(200); };
      const flip = t => [...open().querySelectorAll('label.toggle-row, .gs-box')].filter(l => l.textContent.includes(t)).pop().querySelector('input').click();
      const box = i => open().querySelectorAll('.gs-box input')[i].click();
      const btn = async w => { const b = [...top().querySelectorAll('.sheet-foot button')].filter(x => x.textContent.trim() === w).pop(); if (!b || b.disabled) return false; b.click(); await sleep(500); return true; };
      const head = () => ((top() || document).querySelector('h3') || {}).textContent || '', msg = () => ((top() || document).querySelector('.gs-msg') || {}).textContent || '';
      const line = g => ((top().querySelector('.gs-i[data-g="' + g + '"] .gs-s') || {}).textContent || '').trim();
      const marks = () => [...top().querySelectorAll('.gs-i')].filter(i => i.querySelector('.gs-dot')).map(i => i.dataset.g);
    """

    class Got(dict):   # what a script answered; a script that could not go on (a window that is gone) fails its check, not the run
        def __missing__(self, k):
            return None

    def js(tab, body, timeout=60):
        try:
            r = tab.ev("(async () => {" + JS + body + "})()", timeout=timeout)
        except RuntimeError as e:
            r = {"raised": str(e)[:300]}
        return Got(r) if isinstance(r, dict) else r

    def until(f, s=10):
        for _ in range(int(s * 5)):
            if f():
                return True
            time.sleep(0.2)
        return False

    def window(tab, at=None):
        until(lambda: not tab.ev("window.__due || 0"), 10)   # a save's answer closes the windows: let the last one land first
        tab.ev("""(async () => { const T = await %s('turn'), U = await %s('ui'), S = await %s('store'); U.closeAllModals(); await S.Store.poll(); await new Promise(r => setTimeout(r, 250)); T.openEditCsqtt(%s, 'csqtt1', %s); return true; })()"""
               % (MOD, MOD, MOD, json.dumps(NID), json.dumps(at)), timeout=30)
        until(lambda: tab.ev("!!document.querySelector('.overlay.show .sheet .gs-i, .overlay.show .sheet .gs-p')"), 10); settle(tab, 500); tab.ev("window.__sent.length = 0")
    sent = lambda tab: [{k: v for k, v in b.items() if k not in ("node", "iface")} for u, b in tab.ev("window.__sent") if u == "csqtt/set"]

    print("[1] every field alone")
    EG = {"block", "egress_mode", "egress_node", "egress_ip", "wan_iface", "p2p"}
    # group, what is done there, the question after Save (its button), what the request must carry, what the panel then holds
    FIELDS = [
        ("server", "put('Title', 'Office');", None, {"title": "Office"}, {"title": "Office"}),
        ("server", "put('Listen port', '56022');", "Apply change", {"listen": "203.0.113.7:56022", "host_auto": False}, {"listen": "203.0.113.7:56022"}),
        ("server", "await pick('Endpoint host / IP', 'Auto');", None, {"listen": "203.0.113.7:56022", "host_auto": True}, {"host_auto": True}),
        ("server", "await pick('Listen on', '203.0.113.8');", None, {"bind_ip": "203.0.113.8"}, {"bind_ip": "203.0.113.8"}),
        ("calls", "await pick('How devices join the call', 'From the server');", None, {"vk_calls": "server"}, {"vk_calls": "server"}),
        ("calls", "box(0);", None, {"client_set": {"calls": True}}, {"client_set": {"calls": True}}),
        ("calls", "flip('Backup way through DNS');", None, {"net_dns": False}, {"net_dns_off": True}),
        ("calls", "await pick('Provider', 'Dion');", None, {"prov": "dion"}, {"prov": "dion"}),
        ("calls", "box(1);", None, {"client_set": {"prov": True}}, {"client_set": {"calls": True, "prov": True}}),
        ("calls", "await pick('Streams', 'A set number'); put('Streams', '12');", None, {"client_set": {"streams": 12}}, {"client_set": {"calls": True, "prov": True, "streams": 12}}),
        ("who", "flip('Only apps that pass the check');", None, {"ice_lock": False}, {"ice_lock": False}),
        ("who", "flip('No WRAP connections');", None, {"dtls_only": False}, {"dtls_only": False}),
        ("who", "flip('Only new apps');", None, {"strict_apps": True}, {"strict_apps": True}),
        ("who", "flip('Bind to device');", None, {"bind_devices": True}, {"bind_devices": True}),
        ("who", "put('Connections at once', '5');", None, {"csqtt_devices": 5}, {"csqtt_devices": 5}),
        ("traffic", "[...open().querySelectorAll('.reachfield [role=radio]')].pop().click(); await sleep(200);", None, {"reach": "none"}, {"reach": "none"}),
        ("traffic", "[...open().querySelectorAll('button')].find(b => /SMTP/.test(b.textContent)).click(); await sleep(200);", None, EG, {}),
        ("apps", "await pick('Apps', 'Only these apps'); put('Apps', 'org.example.app');", None, {"app_routing"}, {}),
        ("apps", "put('Client DNS', '9.9.9.9');", None, {"dns": ["9.9.9.9"]}, {"dns": ["9.9.9.9"]}),
        ("apps", "box(0);", None, {"client_set": {"dns": True}}, {"client_set": {"calls": True, "prov": True, "streams": 12, "dns": True}}),
        ("apps", "await pick('Local network directly', 'On');", None, {"client_set": {"lan": True}}, {"client_set": {"calls": True, "prov": True, "streams": 12, "dns": True, "lan": True}}),
        ("adv", "put('Extra flags', '-debug');", None, {"params": "-debug"}, {"params": "-debug"}),
    ]
    tab = app("en")
    for g, do, ask, want, held in FIELDS:
        name = re.sub(r"^.*?'([^']+)'.*$", r"\1", do) if "'" in do else do
        window(tab, g)
        try:
            o = js(tab, do + "await sleep(250); const m = marks(), s0 = await btn('Save'), q = %s; let a = null; if (q) { a = head(); await btn(q); } return { m, s0, a, head: head(), msg: msg() };" % json.dumps(ask))
        except Exception as e:
            check("[1] %s: %s" % (g, name), False, e); continue
        ok = until(lambda: sent(tab) and all(rec().get(k) == v or (v is False and not rec().get(k)) for k, v in held.items()), 5); got = sent(tab)
        good = len(got) == 1 and (set(got[0]) <= want and "block" in got[0] if want is EG else set(got[0]) == want if isinstance(want, set) else got[0] == want)
        check("[1] %s: %s — sent alone, stored, its group marked while unsaved" % (g, name), good and ok and o["m"] == [g] and o["s0"], (o, got, {k: rec().get(k) for k in held}))
    r = rec(); check("[1] …a filter and the app rule are stored too", r.get("block") and (r.get("app_routing") or {}).get("packages") == ["org.example.app"], r)
    window(tab, "apps"); js(tab, "[...open().querySelectorAll('button')].find(b => /Add exception/.test(b.textContent)).click(); await sleep(600);")
    js(tab, "const i = top().querySelector('.usercombo input'); i.click(); type(i, 'Anna'); await sleep(500); const o = [...document.querySelectorAll('.uc-opt')].find(b => /Anna/.test(b.textContent)); if (o) o.click(); await sleep(400); await btn('Apply'); await btn('Save');")
    ok = until(lambda: rec().get("app_routing_except"), 5); got = sent(tab)
    check("[1] apps: an exception — sent alone, stored", ok and len(got) == 1 and set(got[0]) == {"app_routing_except"} and rec()["app_routing_except"][0]["who"] == {"users": [uid]}, (got, rec().get("app_routing_except"), js(tab, "return top() ? top().innerText.slice(0, 700) : '';")))

    print("[2] one save for all")
    window(tab)
    o = js(tab, """const kept = []; await grp('calls'); const i0 = field('Provider'); await grp('server'); put('Title', 'Home'); await grp('calls'); await pick('Provider', 'VK'); await grp('who'); put('Connections at once', '7');
      await grp('traffic'); open().querySelectorAll('.reachfield [role=radio]')[1].click(); await grp('apps'); put('Client DNS', '1.0.0.1'); await grp('adv'); put('Extra flags', '-v'); await sleep(300);
      const m = marks(); await grp('server'); kept.push(field('Title').querySelector('input').value); await grp('who'); kept.push(field('Connections at once').querySelector('input').value); await grp('calls'); kept.push(field('Provider') === i0); await btn('Save'); return { m, kept, head: head(), msg: msg() };""")
    until(lambda: rec().get("csqtt_devices") == 7, 5); got = sent(tab)
    check("[2] a change in each group, one request with all of them and nothing else", len(got) == 1 and got[0] == {"title": "Home", "prov": "", "csqtt_devices": 7, "reach": "user", "dns": ["1.0.0.1"], "params": "-v"}, (o, got))
    check("[2] every changed group is marked, what was typed is still there on the way back, and a group is not built again", o["m"] == ["server", "calls", "who", "traffic", "apps", "adv"] and o["kept"] == ["Home", "7", True], o)

    print("[3] only what was changed here")
    window(tab); shut = js(tab, "return [...top().querySelectorAll('.sheet-foot .btn-primary')].map(b => b.disabled);")
    setq(listen="203.0.113.7:56031", host_auto=False, csqtt_devices=9); tab.ev("(async () => { const S = await %s('store'); await S.Store.poll(); return 1; })()" % MOD); settle(tab, 500)
    js(tab, "await grp('server'); put('Title', 'Third'); await sleep(200); const s = await btn('Save'); window.__why = [s, head(), msg()];"); until(lambda: rec().get("title") == "Third", 5); got = sent(tab)
    check("[3] nothing changed: nothing to save", shut == [True], shut)
    check("[3] another tab moved the address and the number meanwhile: the save sends only the title", got == [{"title": "Third"}] and rec()["listen"] == "203.0.113.7:56031" and rec().get("csqtt_devices") == 9, (got, tab.ev("window.__why"), rec()))
    window(tab); setq(listen="203.0.113.7:56041", host_auto=False); tab.ev("(async () => { const S = await %s('store'); await S.Store.poll(); return 1; })()" % MOD); settle(tab, 500)
    js(tab, "await grp('server'); await pick('Listen on', 'Auto'); await btn('Save');"); until(lambda: not rec().get("bind_ip"), 5); got = sent(tab)
    check("[3] …and another field of the same group no more than itself", got == [{"bind_ip": ""}] and rec()["listen"] == "203.0.113.7:56041", (got, rec()))
    window(tab); setq(listen="203.0.113.8:56041", host_auto=False); tab.ev("(async () => { const S = await %s('store'); await S.Store.poll(); return 1; })()" % MOD); settle(tab, 500)
    js(tab, "await grp('server'); put('Listen port', '56043'); await sleep(200); await btn('Save'); await btn('Apply change');"); until(lambda: rec()["listen"].endswith(":56043"), 5); got = sent(tab)
    check("[3] the port changed here, the address meanwhile in another tab: both stand", rec()["listen"] == "203.0.113.8:56043", (got, rec().get("listen")))

    window(tab); setq(dns=["8.8.4.4"]); tab.ev("(async () => { const S = await %s('store'); await S.Store.poll(); return 1; })()" % MOD); settle(tab, 500)
    m = js(tab, "const m = marks(); await grp('server'); put('Title', 'Dns'); await sleep(200); await btn('Save'); return m;"); until(lambda: rec().get("title") == "Dns", 5); got = sent(tab)
    check("[3] client DNS changed in another tab: no edit here, and not sent back", m == [] and got == [{"title": "Dns"}] and rec().get("dns") == ["8.8.4.4"], (m, got, rec().get("dns")))

    print("[4] a wrong value elsewhere")
    window(tab, "who"); o = js(tab, "put('Connections at once', ''); await sleep(300); return { l: line('who'), v: field('Connections at once').querySelector('input').value };")
    check("[4] an emptied number: the window stands, and the menu says the number an empty one means", o["v"] == "" and "3 devices per link" in (o["l"] or ""), o)
    setq(block=[], egress_mode="smart", routing=[{"category": "custom", "action": "block", "targets": "198.51.100.0/24"}])
    window(tab, "traffic"); o = js(tab, "const i = open().querySelector('.tf-in'); i.focus(); type(i, 'example.org'); await sleep(400); const m = marks(); await grp('server'); put('Title', 'Lost'); await btn('Save'); return { m, at: open() && open().dataset.g, msg: msg() };")
    check("[4] a rule's text not applied yet: marked, and a save of the title opens Traffic and says so", o["m"] == ["traffic"] and o["at"] == "traffic" and o["msg"] and not sent(tab), (o, sent(tab)))
    window(tab, "traffic"); o = js(tab, "const i = open().querySelector('.tf-in'); i.focus(); type(i, 'example.org'); await sleep(400); const way = async v => { await pick('Outbound', v); await sleep(300); }; await way('Auto'); await way('Routing'); return { m: marks(), v: (open().querySelector('.tf-in') || {}).value };")
    check("[4] …and gone with the rules when another way out is picked: back on Routing nothing is left to save", o == {"m": [], "v": ""}, o)
    window(tab, "traffic"); o = js(tab, "[...open().querySelectorAll('button')].find(b => /Add rule/.test(b.textContent)).click(); await sleep(400); const m = marks(); await grp('server'); put('Title', 'Lost'); await btn('Save'); return { m, at: open() && open().dataset.g, msg: msg() };")
    check("[4] …and a rule added and left empty is not dropped by a save of the title either", o["m"] == ["traffic"] and o["at"] == "traffic" and "at least one" in (o["msg"] or "") and not sent(tab), (o, sent(tab)))
    setq(block=["smtp", "quic"], egress_mode="direct", routing=[])
    for g, do, away, say in (("server", "put('Listen port', '99999');", "traffic", ""), ("who", "put('Connections at once', '0');", "server", "from 1 to 100"),
                             ("calls", "await pick('Streams', 'A set number'); put('Streams', '101');", "adv", "from 3 to 100"), ("apps", "put('Client DNS', 'nonsense');", "server", "")):
        window(tab, g)
        o = js(tab, do + "await grp(%s); const w = [...top().querySelectorAll('.gs-i')].filter(i => i.querySelector('.gs-warn')).map(i => i.dataset.g); await btn('Save'); return { w, at: open().dataset.g, msg: msg() };" % json.dumps(away))
        check("[4] %s: marked in the menu, Save opens it and says why, nothing sent" % g, o["w"] == [g] and o["at"] == g and o["msg"] and say in o["msg"] and not sent(tab), (o, sent(tab)))

    print("[6] leaving")
    window(tab, "adv"); o = js(tab, "put('Extra flags', '-x'); await sleep(200); const b = [...top().querySelectorAll('.sheet-foot button')].find(x => x.textContent.trim() === 'Stop'); b.click(); await sleep(400); const h = head(); await btn('Cancel'); return { h, back: !!open(), kept: open() && field('Extra flags').querySelector('textarea').value };")
    check("[6] Stop with something unsaved asks, and Cancel leads back to it", o == {"h": "Discard unsaved changes?", "back": True, "kept": "-x"} and not rec().get("stopped"), (o, rec().get("stopped")))
    done(tab)

    print("[5] a phone")
    tab = app("en", (360, 800), phone=True); window(tab); shot(tab, "phone-menu")
    o = js(tab, """const back = async () => { history.back(); await sleep(500); return top() ? (open() ? open().dataset.g : 'menu') : 'closed'; };
      const first = open() ? open().dataset.g : 'menu', n = top().querySelectorAll('.gs-i').length; await grp('who'); const g = open().dataset.g, menu = !!top().querySelector('.gs-i'); const b1 = await back(); await grp('server'); put('Title', 'Fourth'); await sleep(200);
      const b2 = await back(); const mk = marks(); const b3 = await back(); const asks = top() ? (top().querySelector('.discard-msg') || {}).textContent || '' : ''; if (asks) { await btn('Discard'); } return { first, n, g, menu, b1, b2, mk, b3, asks: asks.trim(), left: !!top() };""")
    check("[5] the menu first, a group its own screen, Back to the menu; Back there asks about the unsaved title, then it is gone",
          o == {"first": "menu", "n": 6, "g": "who", "menu": False, "b1": "menu", "b2": "menu", "mk": ["server"], "b3": "menu", "asks": "Discard unsaved changes?", "left": False}, o)
    window(tab); o = js(tab, "history.back(); await sleep(500); return !!top();"); check("[5] …with nothing changed Back closes it", o is False, o)
    done(tab)

    tab = app("en"); window(tab)
    key = lambda mod: [br.send("Input.dispatchKeyEvent", dict({"type": t, "key": "Tab", "code": "Tab", "windowsVirtualKeyCode": 9, "modifiers": mod}), session=tab.s) for t in ("keyDown", "keyUp")]
    js(tab, "field('Title').querySelector('input').focus();"); key(8); a = js(tab, "return (document.activeElement.closest('.gs-i') || { dataset: {} }).dataset.g || document.activeElement.className;")
    js(tab, "[...top().querySelectorAll('.sheet-foot button')].filter(b => !b.disabled).pop().focus();"); key(0); b = js(tab, "return document.activeElement.className;")
    check("[5] a keyboard on a computer: Shift+Tab from the first field goes to the menu, Tab from the last button to the top of the window", a == "adv" and b == "iconbtn sheet-verset", (a, b)); done(tab)

    print("[7] the other kinds")
    GROUPS = "return [...top().querySelectorAll('.gs-i')].map(i => i.dataset.g);"
    for line, ver, store, cards, want in (("2.1", "2.1.9-4", {}, [], ["server", "traffic", "apps", "adv"]), ("mrtt", "1.8.0", {}, ["eth0"], ["server", "calls", "traffic", "apps", "adv"]),
                                          ("mrtt", "1.8.0", {}, [], ["server", "calls", "traffic", "apps"])):
        S.update(line=line, ver=ver, store=store, cards=cards); setq(line=line, fork="mrtt" if line == "mrtt" else "csqtt", listen="203.0.113.7:56041", params="", app_routing=None, app_routing_except=[]); sync()
        tab = app("en"); window(tab); o = js(tab, GROUPS); v = js(tab, "await grp('server'); return !!field('Version');"); shot(tab, "kind-" + line)
        if line == "mrtt" and cards:
            o2 = js(tab, "await pick('Server fork', 'SanityProtocol'); await sleep(400); return { g: [...top().querySelectorAll('.gs-i')].map(i => i.dataset.g), m: marks() };")
            check("[7] mrtt: another fork picked, the window stands with the groups of what it will run", o2["m"] == ["server"] and "traffic" in (o2["g"] or []) and "adv" in o2["g"], o2)
        done(tab)
        check("[7] %s%s: its groups, and Version only on 2.1" % (line, ", with a network card to pick" if cards else ", no card to pick" if line == "mrtt" else ""), o == want and v == (line == "2.1"), (o, v))
    S.update(line="2.5", ver="2.6.0", store=STORE); setq(line="2.5", fork="csqtt", listen="203.0.113.7:56041", egress_mode="direct", block=["smtp", "quic"]); sync()
    tab = app("en"); window(tab); o = js(tab, "return [line('who'), line('traffic')];")
    check("[7] csqtt 2.6.0: no number of devices it does not keep to", o[0] == "Protection off" and o[1] == "Out through this server, 2 filters", o)
    tab.ev("(async () => { const S = await %s('store'); S.Store.poll = async () => {}; const n = S.Store.nodes.find(x => x.id === %s); n.exits = [{ id: 'x1', label: 'Reserve', enabled: true }]; n.default_exit = 'x1'; S.Store.apply(); return 1; })()" % (MOD, json.dumps(NID))); window(tab)
    a = js(tab, "return line('traffic');"); tab.ev("(async () => { const S = await %s('store'); S.Store.nodes.find(x => x.id === %s).default_routing = [{ category: 'custom', targets: '198.51.100.0/24', action: 'direct', enabled: true }]; S.Store.apply(); return 1; })()" % (MOD, json.dumps(NID))); window(tab)
    b = js(tab, "return line('traffic');"); tab.ev("(async () => { const S = await %s('store'); S.Store.nodes.find(x => x.id === %s).default_routing = [{ category: 'custom', targets: '198.51.100.0/24', action: 'direct', aud: 'cascaded', enabled: true }, { category: 'all', action: 'dev', exit_id: 'x1', enabled: true }]; S.Store.apply(); return 1; })()" % (MOD, json.dumps(NID))); window(tab)
    c = js(tab, "return line('traffic');"); done(tab)
    check("[7] an Auto server on a node with a default exit, then with default rules: the menu names it", a == "Out through Reserve, 2 filters" and b == "Out by the node's default rules, 2 filters", (a, b))
    check("[7] …and rules only for what other nodes send in are not this server's", c == "Out through Reserve, 2 filters", c)
    S.update(line="2.5", ver="2.6.1", store=STORE); setq(line="2.5", fork="csqtt", listen="203.0.113.7:56041"); sync()
    tab = app("en"); tab.ev("(async () => { const S = await %s('store'); S.Store.poll = async () => {}; const n = S.Store.nodes.find(x => x.id === %s); n.failover_of = 'other'; S.Store.nodes.push({ id: 'other', name: 'main-node' }); S.Store.apply(); return 1; })()" % (MOD, json.dumps(NID)))
    tab.ev("(async () => { const T = await %s('turn'); T.openEditCsqtt(%s, 'csqtt1', 'who'); return 1; })()" % (MOD, json.dumps(NID))); settle(tab, 600)
    o = js(tab, """const gs = {}; for (const g of [...top().querySelectorAll('.gs-i')].map(i => i.dataset.g)) { await grp(g); await sleep(200); gs[g] = [!!open().querySelector('.notice'), [...open().querySelectorAll('input, select, textarea, button')].filter(e => !e.disabled && !e.closest('.rangetabs') && !e.matches('.guard-q, .acct-q')).map(e => e.className || e.tagName)]; }
      return { gs, foot: [...top().querySelectorAll('.sheet-foot button')].map(b => b.textContent.trim()) };"""); shot(tab, "kind-copy"); done(tab)
    check("[7] a failover node's copy: every group says so, no field works, no button but Close", o["foot"] == ["Close"] and all(v == [True, []] for v in o["gs"].values()) and len(o["gs"]) == 6, o)

    print("[8] both languages")
    for lang in ("en", "ru"):
        for size, phone in (((1280, 900), False), ((640, 900), False), ((360, 800), True)):
            tab = app(lang, size, phone); window(tab)
            o = js(tab, """const bad = []; for (const g of ['server', 'calls', 'who', 'traffic', 'apps', 'adv']) { await grp(g); const R = top().getBoundingClientRect();
              open().querySelectorAll('*').forEach(e => { if (e.offsetParent && e.getBoundingClientRect().right > R.right + 1) bad.push(g + ':' + (e.className || e.tagName)); }); } const b = top().querySelector('.sheet-body'); return [bad.slice(0, 5), b.scrollWidth - b.clientWidth];""")
            check("[8] %s %d: no group wider than its window" % (lang, size[0]), o[0] == [] and o[1] <= 0, o)
            if lang == "ru" and size[0] == 1280:
                o = js(tab, "return line('traffic');"); check("[8] ru: the filters are counted in Russian", o.endswith(", 2 фильтра"), o)
            done(tab)
    RU = set(json.loads('"%s"' % m) for m in re.findall(r'^\s+"((?:[^"\\]|\\.)*)":', open(os.path.join(ROOT, "js/lang/ru.js"), encoding="utf-8").read(), re.M))
    src = open(os.path.join(ROOT, "js/turn.js"), encoding="utf-8").read().split("export function openEditCsqtt(")[1].split("export function CsqttDeleteSheet(")[0] + open(os.path.join(ROOT, "js/group-sheet.js"), encoding="utf-8").read()
    keys = set(json.loads('"%s"' % m) for m in re.findall(r'\bT(?:rich)?\("((?:[^"\\]|\\.)+)"', src)); miss = sorted(k for k in keys if k not in RU)
    check("[8] every text has its Russian", len(keys) > 50 and not miss, miss)
    check("[8] the console is clean", not BAD, BAD[:3])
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
