#!/usr/bin/env python3
"""Self-test — a csqtt link's own streams, connections and binding, in a real browser (card csqtt-group-controls): the device's window,
its group's, the new-device one and what the server's says of them, over a real panel whose node is played by POSTing snapshots.

  [1] who       who decides is named (the group, the server), its number stands in the empty field, at two widths and in two languages
  [2] asks      a change that cuts somebody off, or ends bindings, asks first — of a device, of a group and of its deletion
  [3] all       «Unbind all» asks, sends every binding of the link, and is not offered while they are going
  [4] saves     a group's save names only what changed; a new device comes with its own
  [5] builds    what csqtt 2.6.1 can't do is said, in each window and in Version & rollback
  [6] texts     nothing wider than its window; the console is clean (every text's Russian: spa_csqtt_owner_render_selftest.py [5])

Run: python3 tests/spa_csqtt_own_render_selftest.py    (0 = pass; SPA_SHOTS=<dir> keeps screenshots)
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
    "who": ("[1]", "js/csqtt-owner.js", "const g = capsOf(uid === undefined ? peer.user_id : uid)", "const g = capsOf(null)"),
    "list": ("[1]", "js/csqtt-owner.js", "if (!row || !bindsHere(node, t.iface, wordOf(peer))) return null;", 'if (!row || !bindsHere(node, t.iface, "")) return null;'),
    "ends": ("[2]", "js/csqtt-owner.js", "if (b && (e.bound || []).length) ends.add(peer.id);", ""),
    "cuts": ("[2]", "js/csqtt-owner.js", "if (a && Array.isArray(e.old) && e.old[1]) cut.set", "if (false) cut.set"),
    "all": ("[3]", "js/csqtt-owner.js", "node, iface, all: true }", "node, iface }"),
    "group": ("[4]", "js/peer-ui.js", "...(volume ? { volume } : {}), ...caps.body })", "...(volume ? { volume } : {}) })"),
    "only": ("[4]", "js/csqtt-owner.js", "...(cd ? { csqtt_devices: d || null } : {})", "csqtt_devices: d || null"),
    "new": ("[4]", "js/sheets-crud.js", "...(capsOn ? caps.body : {})", ""),
    "old": ("[5]", "js/csqtt-owner.js", "const ownBuild = ver => csqttAtLeast261(ver) && !/^2\\.6\\.1(?!\\d)/.test(String(ver));", "const ownBuild = ver => csqttAtLeast261(ver);"),
    "server": ("[1]", "js/csqtt-owner.js", "${i && own ? html`", "${false ? html`"),
    "assign": ("[2]", "js/peer-actions.js", "return askAssign(peer, userId, () => mutate({", "return ((a, b, c) => c())(peer, userId, () => mutate({"),
    "assignadd": ("[2]", "js/sheets-crud.js", "askAssign(p, userId, () => {", "((a, b, c) => c())(p, userId, () => {"),
    "moved": ("[2]", "js/sheets-crud.js", "return askBindShift(peerShift(live, caps, peer.user_id || userId || null), () => write(", "if (peer.user_id && (userId || \"\") !== peer.user_id) return write(expSec, limits, volume);\n    return askBindShift(peerShift(live, caps, userId || null), () => write("),
    "unpicked": ("[4]", "js/sheets-crud.js", "if (capsOn && !caps.body)", "if (!caps.body)"),
    "delete": ("[2]", "js/peer-ui.js", "askBindShift(groupShift(g.id, null, g.users), () => openConfirm({", "askBindShift([], () => openConfirm({"),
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
    D1, D2 = "3491150b" + "0" * 24, "a07f22c1" + "1" * 24
    S = {"ver": "2.6.1", "owner": True, "store": {"ice_lock": True, "dtls_only": True, "since": NOW - 30 * 86400, "words_since": NOW - 3 * 86400}, "pw": {}}

    def sync():
        s = {"hostname": "q-node", "generated_at": int(time.time()), "noded_version": "1.8.14-beta", "kind": "baremetal", "turn_manage": True, "interfaces": S.get("ifs") or {},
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

    SENT = "(() => { window.__sent = []; const f = window.fetch; window.fetch = (u, o) => { if (o && o.body) window.__sent.push(String(u) + ' ' + o.body); return f(u, o); }; return true; })()"
    setq = lambda **b: must(call("POST", "/api/csqtt/set", dict({"node": NID, "iface": "csqtt1", "listen": "0.0.0.0:46000"}, **b)), "set")
    rep = lambda: must(call("GET", "/api/state"), "state")
    asked = lambda: next(n for n in rep()["nodes"] if n["id"] == NID).get("csqtt_unbinds") or {}
    S.update(ver="2.6.2", hands=2, pw={PW["phone"]: {"ip": "10.66.80.2", "bound": [[D1, NOW - 5 * 86400, NOW - 7200], [D2, NOW - 86400, NOW - 60]]}, PW["laptop"]: {"ip": "10.66.80.3", "old": [None, NOW - 90000]}})
    S["store"] = {"ice_lock": False, "words_since": NOW - 9 * 86400}; sync()
    setq(bind_devices=False, strict_apps=False, csqtt_devices=3, client_set={"calls": None}, app_routing=None); up = lambda p, **b: must(call("POST", p, b), p)
    gid = up("/api/groups/create", name="Friends", users=[uid], csqtt_devices=2, csqtt_bind="on")["id"]; gone = lambda: json.load(open(D + "/state/users.json"))["groups"]
    PID = {t: p["id"] if "id" in p else k for k, p in json.load(open(D + "/state/users.json"))["peers"].items() for t in [p["title"]]}
    ON = "([...document.querySelectorAll('.overlay.show')].pop().querySelector('.bindfield .seg.on') || {}).textContent || ''"
    PILLS = "[...[...document.querySelectorAll('.overlay.show')].pop().querySelectorAll('.bindfield .seg')].map(x => x.textContent)"
    PILL = "(t => { const b = [...[...document.querySelectorAll('.overlay.show')].pop().querySelectorAll('.bindfield .seg')].find(x => x.textContent === t); if (!b) return false; b.click(); return true; })(%s)"
    group = lambda tab: (tab.ev("(async () => { const P = await %s('peer-ui'), U = await %s('ui'); U.closeAllModals(); await new Promise(r => setTimeout(r, 300)); P.openGroup(%s); return true; })()" % (MOD, MOD, json.dumps(gid)), timeout=30), settle(tab, 700))
    for lang in ("en", "ru"):
        t = lambda s: L(lang, s)
        for size in ((1280, 1750), (360, 2300)):
            tab = app(lang, size); device(tab, "phone"); s = sheet(tab); w = tab.ev(WIDE); shot(tab, "own-device-%s-%d" % (lang, size[0]))
            check("[1] %s %d: the group decides, by name; its number stands in the empty field; its bound devices, with all of them at once" % (lang, size[0]), t("By default it is on now: set in the group «{v1}».").replace("{v1}", "Friends") in s
                  and tab.ev(PILLS) == [t("bind|By default").replace("bind|", ""), t("bind|On").replace("bind|", ""), t("bind|Off").replace("bind|", "")] and tab.ev(ON) == tab.ev(PILLS)[0]
                  and ev(tab, INP, [t("Connections at once"), None]) == ["", "2"] and "3491150b" in s and t("Unbind all") in s, s[-1300:])
            group(tab); s = sheet(tab); w += tab.ev(WIDE); shot(tab, "own-group-%s-%d" % (lang, size[0]))
            check("[1] %s %d: the group's window has the three, and says whose setting holds" % (lang, size[0]), t("Links on csqtt servers") in s and ev(tab, INP, [t("Connections at once"), None])[0] == "2"
                  and tab.ev(ON) == tab.ev(PILLS)[1] and t("For this group's devices: the server's setting doesn't apply.") in s, s[-900:])
            server(tab, "who"); s = sheet(tab); w += tab.ev(WIDE)
            check("[1] %s %d: the server's window says its switch is the default, and who has a setting of their own" % (lang, size[0]), t("This is the default. With their own setting here: {v1}.").replace("{v1}", "1 " + ("group" if lang == "en" else "группа")) in s, s[-900:])
            check("[6] %s %d: nothing of these wider than the window" % (lang, size[0]), not w, w); done(tab)
    tab = app("en", (1280, 1750)); device(tab, "phone"); ev(tab, PILL, "Off"); settle(tab, 200); ev(tab, CLICK, "Save"); settle(tab, 600); q = sheet(tab)
    check("[2] off for one device: asks, because its bindings end; nothing saved yet", "Turn off binding?" in q and "1 device will no longer be bound" in q and "csqtt_bind" not in peers()["phone"], q)
    ev(tab, CLICK, "Turn off and save"); ok = until(lambda: peers()["phone"].get("csqtt_bind") == "off"); done(tab)
    tab = app("en", (1280, 1750)); device(tab, "phone"); s = sheet(tab); got = tab.ev(ON); ev(tab, PILL, "By default"); settle(tab, 200); ev(tab, CLICK, "Save")
    check("[2] …then saved, shown again, its list gone, and given back without a question", ok and got == "Off" and "3491150b" not in s and until(lambda: "csqtt_bind" not in peers()["phone"]), (ok, got, s[-700:])); done(tab)
    up("/api/peers/update", peer_id=PID["laptop"], csqtt_bind="off"); tab = app("en", (1280, 1750)); device(tab, "laptop"); ev(tab, PILL, "By default"); settle(tab, 200); ev(tab, CLICK, "Save"); settle(tab, 600); q = sheet(tab)
    check("[2] on for a device seen with an app that can't be bound: asks, naming it", "Turn on binding?" in q and "laptop" in q and "can't be bound" in q and peers()["laptop"].get("csqtt_bind") == "off", q)
    ev(tab, CLICK, "Turn on and save"); check("[2] …then saves", until(lambda: "csqtt_bind" not in peers()["laptop"]), peers()["laptop"]); done(tab)
    tab = app("en", (1280, 1750)); device(tab, "phone"); ev(tab, CLICK, "Unbind all"); settle(tab, 500); q = sheet(tab); ev(tab, CLICK, "Unbind all"); settle(tab, 900)
    check("[3] «Unbind all» asks, and sends every binding of this link", "Unbind all 2 devices?" in q and "10 minutes" in q and until(lambda: sorted(asked().get("csqtt1") or []) == sorted(["%s@%d" % (D1, NOW - 5 * 86400), "%s@%d" % (D2, NOW - 86400)])), (q, asked()))
    check("[3] …and is not offered while they are going", until(lambda: sheet(tab).count("Unbinding…") == 2) and "Unbind all" not in sheet(tab), sheet(tab)[-700:]); done(tab)
    tab = app("en", (1280, 1750)); tab.ev(SENT); group(tab); ev(tab, INP, ["Streams, at most", "2"]); settle(tab, 200); ev(tab, CLICK, "Save"); settle(tab, 400); s = sheet(tab); n0 = [x for x in tab.ev("window.__sent") if "/api/groups/" in x]
    ev(tab, INP, ["Streams, at most", "20"]); settle(tab, 200); ev(tab, CLICK, "Save"); ok = until(lambda: gone()[gid].get("csqtt_streams") == 20); sent = [x for x in tab.ev("window.__sent") if "/api/groups/update" in x]
    check("[4] the group's Save checks the number, and names only what changed", "a whole number from 3 to 100" in s and not n0 and ok and len(sent) == 1 and '"csqtt_streams":20' in sent[0] and "csqtt_devices" not in sent[0] and "csqtt_bind" not in sent[0], (s[-500:], n0, sent)); done(tab)
    tab = app("en", (1280, 1750)); group(tab); ev(tab, CLICK, "Delete group"); settle(tab, 600); q = sheet(tab); ev(tab, CLICK, "Continue"); settle(tab, 600); q2 = sheet(tab)
    check("[2] deleting the group asks the same before its own question, and deletes nothing yet", "Turn off binding?" in q and "Turn off binding?" not in q2 and "Friends" in q2 and gid in gone(), (q, q2)); done(tab)
    tab = app("en", (1280, 1750)); tab.ev("""(async () => { const P = await %s('sheets-crud'), U = await %s('ui'); U.closeAllModals(); await new Promise(r => setTimeout(r, 300)); P.openCreatePeer({ user_id: %s, node: %s, iface: 'csqtt1', lock: true }); return true; })()""" % (MOD, MOD, json.dumps(uid), json.dumps(NID))); settle(tab, 900)
    s = sheet(tab); ev(tab, INP, ["Connections at once", "1"]); ev(tab, PILL, "Off"); settle(tab, 200); ev(tab, CLICK, "Create device")
    new = lambda: [p for t, p in peers().items() if t not in PW]
    check("[4] a new device: says what its person's group gives, and comes with its own", "set in the group «Friends»" in s and until(lambda: new() and (new()[0].get("csqtt_devices"), new()[0].get("csqtt_bind")) == (1, "off")) and "csqtt_streams" not in new()[0], (s[-500:], new())); done(tab)
    boris = up("/api/users/create", name="Boris")["id"]; PICK = """(async n => { const o = [...document.querySelectorAll('.overlay.show')].pop(), i = o.querySelector('.usercombo input'); i.click(); await new Promise(r => setTimeout(r, 300));
      const b = [...document.querySelectorAll('.uc-opt')].find(x => x.textContent.includes(n)); if (!b) return false; b.click(); await new Promise(r => setTimeout(r, 300)); return true; })(%s)"""
    tab = app("en", (1280, 1750)); device(tab, "phone"); got = ev(tab, PICK, "Boris"); ev(tab, PILL, "Off"); settle(tab, 200); ev(tab, CLICK, "Save"); settle(tab, 900); q = sheet(tab)
    check("[2] given to another person with its binding off in one save: asks about the binding before anything is saved", got and "Turn off binding?" in q and "csqtt_bind" not in peers()["phone"] and peers()["phone"]["user_id"] == uid, (got, q[-600:])); done(tab)
    for name in ("spare", "spare2"):      # nobody's, seen with an app that can't be bound
        up("/api/csqtt-peer/create", node=NID, iface="csqtt1", title=name); S["pw"][peers()[name]["csqtt_password"]] = {"ip": "10.66.80.%d" % (20 + len(name)), "old": [None, NOW - 7200]}
    sync(); tab = app("en", (1280, 1750)); tab.ev("(async () => { const A = await %s('peer-actions'), S = await %s('store'); A.assignPeer(S.Store.recon.peers.find(p => p.title === 'spare'), %s); return true; })()" % (MOD, MOD, json.dumps(uid)), timeout=30)
    settle(tab, 700); q = sheet(tab); was = peers()["spare"].get("user_id"); ev(tab, CLICK, "Continue"); ok = until(lambda: peers()["spare"].get("user_id") == uid)
    check("[2] an unassigned device given to a person whose group binds: asks, naming it, then gives it", "Turn on binding?" in q and "spare" in q and not was and ok, (q, was, ok)); done(tab)
    tab = app("en", (1280, 1750)); openm(tab, "sheets-crud", "AddPeersSheet", "{ userId: %s, userName: 'Anna' }" % json.dumps(uid)); got = tab.ev("(() => { const b = document.querySelector('.overlay.show .pg2-act.free'); if (!b) return false; b.click(); return true; })()")
    settle(tab, 700); q = sheet(tab); was = peers()["spare2"].get("user_id"); ev(tab, CLICK, "Continue"); ok = until(lambda: peers()["spare2"].get("user_id") == uid)
    check("[2] …and the same from «Add devices»", got and "Turn on binding?" in q and "spare2" in q and not was and ok, (got, q, was, ok)); done(tab)
    S["ifs"] = {"wg0": {"meta": {"public_key": base64.b64encode(os.urandom(32)).decode(), "listen_port": 51830, "endpoint": "203.0.113.7:51830", "address": "10.17.0.1/24", "subnet": "10.17.0.0/24"}, "peers": []}}; sync()
    TGT = "(n => { const r = [...document.querySelectorAll('.overlay.show .targetopt')].find(x => x.querySelector('.tp').textContent === n); if (!r) return false; r.querySelector('.topt-main').click(); return true; })(%s)"
    tab = app("en", (1280, 1750)); tab.ev(SENT); tab.ev("(async () => { const P = await %s('sheets-crud'); P.openCreatePeer({ user_id: %s }); return true; })()" % (MOD, json.dumps(uid))); settle(tab, 900)
    until(lambda: "wg0" in tab.ev("[...document.querySelectorAll('.overlay.show .targetopt .tp')].map(x => x.textContent)"))
    got = [ev(tab, TGT, "csqtt1")]; settle(tab, 300); ev(tab, INP, ["Streams, at most", "2"]); settle(tab, 200); ev(tab, CLICK, "Create device"); settle(tab, 400); s = sheet(tab)
    got += [ev(tab, TGT, "csqtt1"), ev(tab, TGT, "wg0")]; settle(tab, 1200); s2 = sheet(tab); ev(tab, CLICK, "Create device"); ok = until(lambda: any("/create" in x for x in tab.ev("window.__sent"))); sent = [x for x in tab.ev("window.__sent") if "/create" in x]
    check("[4] a number typed for a connection that is unpicked again: not checked, and not sent", got == [True] * 3 and "a whole number from 3 to 100" in s and "Streams, at most" not in s2 and ok and "csqtt_" not in sent[0], (got, s[-400:], s2[-400:], sent)); done(tab)
    S["ver"] = "2.6.1"; sync(); tab = app("en", (1280, 1750)); device(tab, "phone"); until(lambda: "newer than 2.6.1" in sheet(tab)); s = sheet(tab); n = tab.ev(PILLS); group(tab); s2 = sheet(tab); server(tab, "who"); s3 = sheet(tab)
    check("[5] 2.6.1 on the server: no pills on a device, what is needed is said; a group's own is shown as not in force", n == [] and "newer than 2.6.1" in s and "Not in force on q-node csqtt1" in s2 and "This is the default." not in s3, (n, s[-600:], s2[-600:])); done(tab)
    S["ver"] = "2.6.2"; sync(); tab = app("en"); note = lambda: tab.ev("(async () => { const O = await %s('csqtt-owner'); return ['2.6.1', '2.6.2', '2.6.10'].map(v => O.csqttOwnerRollbackNote(%s, ['csqtt1'], v)); })()" % (MOD, json.dumps(NID)), timeout=30); until(lambda: note()[0]); q = note()
    check("[5] picking 2.6.1 in Version & rollback says what stops holding", "2.6.1" in q[0] and "csqtt1" in q[0] and q[1:] == ["", ""], q); done(tab)

    check("[6] the console is clean", not BAD, BAD[:3])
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
