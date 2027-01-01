#!/usr/bin/env python3
"""The panel's side of 1.8.14 csqtt-leftovers in a real browser: the real SPA on a real swg-panel-server, the node played by
POSTing snapshots.

  [1] take-over  the sheet of a foreign csqtt 2.6.0 server names its version (2.6, not its line) and what comes across (scanner protection, how devices join the call,
                 the provider) and warns that its VK / Dion accounts do not; a 2.1.9 server's sheet, and one from a node that
                 reports no settings, has neither
  [2] create     with every WDTT and CSQTT server switched off in Settings → Turn proxies the create sheet keeps both types,
                 dimmed: no word until one is tapped, then one line with a link there, which opens that section; a second tap folds
                 it; it is never chosen. Switched on again the chips are the usual ones; with turn proxies off altogether, or on a
                 node the panel doesn't manage them on, there is no chip, as before
  [3] device     a device's app list (Alternatives) on a server with both protections on holds only the apps it answers and the
                 iPhone app (the operator, 2026-12-22: with no note); with one protection on, every app
  [4] both languages; the console is clean

Run: python3 tests/spa_csqtt_leftovers_render_selftest.py    (0 = pass; SPA_SHOTS=<dir> keeps screenshots)
     --perturb <name>  plants one regression and expects RED on its section (PLANTS)
"""
import base64, http.client, json, os, shutil, socket, subprocess, sys, tempfile, threading, time
os.environ["SWG_NFT_CLI_ONLY"] = "1"
os.environ["SWG_PANEL_STATE_TTL"] = "0"      # a page opened right after a node's report or a save reads that, not a state up to 2 s old

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from cdp_pipe import Browser, Tab   # noqa: E402

PLANTS = {   # name: (section, file, anchor, replacement)
    "kept": ("[1]", "js/csqtt-guard.js", '  if (!store || !("ice_lock" in store)) return null;', "  return null;"),
    "accounts": ("[1]", "js/csqtt-guard.js", "  if (!a.length) return null;\n  return html`<div class=\"notice warn\"", "  return null;\n  return html`<div class=\"notice warn\""),
    "chip": ("[2]", "js/iface.js", ".filter(([k]) => forksOff(k))", ".filter(() => false)"),
    "nag": ("[2]", "js/iface.js", 'useState("");\n  const isWdtt', 'useState("wdtt");\n  const isWdtt'),
    "unmanaged": ("[2]", "js/iface.js", "const forksOff = kind => turnHere && ", "const forksOff = kind => "),
    "entries": ("[3]", "js/turn.js", "    && (!guard || (cmap[en.cid] || {}).csqtt_guarded)", ""),
    "card": ("[3]", "js/peer-ui.js", 'const ca = cardApp(csqttRunFork(rb), rb.line || "", csqttGuarded(rb, bindWord(peer, t.node, t.iface)));   //', 'const ca = cardApp(csqttRunFork(rb), rb.line || "");   //'),
    "either": ("[3]", "js/csqtt-guard.js", '"word" : st.ice_lock === true && st.dtls_only === true; };', '"word" : st.ice_lock === true || st.dtls_only === true; };'),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
SHOTS = os.environ.get("SPA_SHOTS") or ""
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:500]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append(name)


D = tempfile.mkdtemp(prefix="spaleft-")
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
    STORE, MANAGED = {"csqtt1": (True, True)}, [True]
    USERS = [{"comment": "a", "vk_hash": "", "expires_at": 0, "is_deactivated": False}] * 3

    def cand(iface, port, net, ver, line, **kw):
        return {"iface": iface, "pid": 1, "config_dir": "/etc/" + iface, "container": "", "store_found": True, "listen": "0.0.0.0:%d" % port,
                "tun_addr": "10.66.%d.1/24" % net, "max_passwords": "", "users": USERS, "adoptable": True, "version": ver, "line": line, **kw}

    def sync():
        return call("POST", "/api/node/sync", {"snapshot": {
            "hostname": "q-node", "generated_at": int(time.time()), "noded_version": "1.8.14-beta", "kind": "baremetal", "turn_manage": MANAGED[0],
            "interfaces": {}, "turn_proxies": [], "node_ips": ["203.0.113.7"], "node_ifaces": ["eth0"], "csqtt_lines": ["2.1", "2.5"], "csqtt_switches": 1,
            "csqtt": [{"iface": i, "kind": "csqtt", "fork": "csqtt", "active": "active", "line": "2.5", "version": "2.6.0", "listen": "0.0.0.0:46000",
                       "tun_addr": "10.66.80.1/24", "store": {"ice_lock": a, "dtls_only": b}, "passwords": {}} for i, (a, b) in STORE.items()],
            "csqtt_candidates": [
                cand("csqtt26", 46100, 81, "2.6.0", "2.5", store={"ice_lock": True, "dtls_only": True, "vk_calls": "server", "prov": "dion", "accounts": ["vk", "dion"]}),
                cand("csqtt21", 46200, 82, "2.1.9", "2.1", store={"accounts": []}), cand("csqttold", 46300, 83, "2.6.0", "2.5")]}}, token=TOK)
    must(sync(), "sync")
    must(call("POST", "/api/csqtt/set", {"node": NID, "iface": "csqtt1", "tun_addr": "10.66.80.1/24", "listen": "0.0.0.0:46000", "max_passwords": 500,
                                         "stopped": False, "fork": "csqtt"}), "server")
    uid = must(call("POST", "/api/users/create", {"name": "Anna"}), "user")["id"]
    must(call("POST", "/api/csqtt-peer/create", {"node": NID, "iface": "csqtt1", "title": "phone", "user_id": uid}), "device")
    must(sync(), "sync")

    def keep():
        while not stop.wait(2):
            try:
                sync()
            except Exception:
                pass
    threading.Thread(target=keep, daemon=True).start()
    FORKS = must(call("GET", "/api/state"), "state")["panel_settings"]["enabled_turn_forks"]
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

    print("[1] the take-over sheet")
    for lang, w in (("en", ("2.6\n", "Scanner protection", "From the server", "Provider", "The server's VK and Dion accounts don't come across")),
                    ("ru", ("2.6\n", "Защита от сканеров", "С сервера", "Провайдер", "Аккаунты VK и Dion сервера не переносятся"))):
        tab = app(lang)
        C = "{ node: %s, c: nrec.csqtt_candidates.find(c => c.iface === %s) }"
        openm(tab, "iface", "AdoptCsqttSheet", C % (json.dumps(NID), '"csqtt26"')); s = sheet(tab); shot(tab, "adopt-" + lang)
        check("[1] %s: a 2.6 server's sheet names what comes across and what does not" % lang, all("\n" + x.lower() in s.lower() for x in w), s)
        openm(tab, "iface", "AdoptCsqttSheet", C % (json.dumps(NID), '"csqtt21"')); s1 = sheet(tab)
        openm(tab, "iface", "AdoptCsqttSheet", C % (json.dumps(NID), '"csqttold"')); s2 = sheet(tab).replace("\n2.6\n", "\n")   # its version is still named
        check("[1] %s: …a 2.1 server's, and one with no settings reported, have none of it" % lang,
              s1 and s2 and not any("\n" + x.lower() in (s1 + s2).lower() for x in w), (s1, s2))
        done(tab)

    print("[2] the create sheet")
    CH = """[...document.querySelectorAll('.overlay.show .proto3 .chip')].map(c => c.textContent + (c.classList.contains('off') ? ' off' : '') + (c.classList.contains('on') ? ' on' : ''))"""
    tap = "(t => { const b = [...document.querySelectorAll('.overlay.show .proto3 .chip')].find(c => c.textContent === t); if (b) b.click(); return !!b; })(%s)"
    W_OFF = {"en": "is switched off in", "ru": "выключен в разделе"}

    def forks(on):
        must(call("POST", "/api/panel/settings", {"enabled_turn_forks": on}), "forks")
    forks([f for f in FORKS if f in ("WINGS-N", "samosvalishe", "anton48", "Moroka8", "MYSOREZ")])
    for lang in ("en", "ru"):
        tab = app(lang)
        openm(tab, "iface", "LoadIfaceSheet", "{ node: %s }" % json.dumps(NID))
        c0, s0 = tab.ev(CH), sheet(tab)
        check("[2] %s: both types stay, dimmed, with no word" % lang, c0 == ["WireGuard on", "AmneziaWG", "WDTT off", "CSQTT off"] and W_OFF[lang] not in s0, (c0, s0[:200]))
        shot(tab, "chips-a-" + lang)
        tab.ev(tap % '"WDTT"'); settle(tab, 300); s1 = sheet(tab); c1 = tab.ev(CH); shot(tab, "chips-a-open-" + lang)
        check("[2] %s: a tap says where it is switched on, and chooses nothing" % lang, "WDTT " + W_OFF[lang] in s1 and c1 == c0, (c1, s1[:300]))
        tab.ev(tap % '"WDTT"'); settle(tab, 300)
        check("[2] %s: a second tap folds it" % lang, W_OFF[lang] not in sheet(tab))
        tab.ev(tap % '"CSQTT"'); settle(tab, 300)
        tab.ev("(document.querySelector('.overlay.show .field .linkbtn') || {click() {}}).click()"); settle(tab, 900)
        got = tab.ev("[location.hash, !!document.querySelector('.overlay.show'), document.body.innerText.includes('CSQTT') || document.body.innerText.includes('csqtt')]")
        check("[2] %s: the link opens Settings at the turn proxies" % lang, got[0].startswith("#/panel/settings") and not got[1] and got[2], got)
        done(tab)
    forks(FORKS)
    tab = app("en"); openm(tab, "iface", "LoadIfaceSheet", "{ node: %s }" % json.dumps(NID))
    c = tab.ev(CH); check("[2] switched on again: the usual chips", c == ["WireGuard on", "AmneziaWG", "WDTT", "CSQTT"], c); done(tab)
    forks([]); must(call("POST", "/api/panel/settings", {"turn_enabled": False}), "turn off")
    tab = app("en"); openm(tab, "iface", "LoadIfaceSheet", "{ node: %s }" % json.dumps(NID))
    c = tab.ev(CH); done(tab)
    must(call("POST", "/api/panel/settings", {"turn_enabled": True}), "turn on"); MANAGED[0] = False; sync()
    tab = app("en"); openm(tab, "iface", "LoadIfaceSheet", "{ node: %s }" % json.dumps(NID))
    c2 = tab.ev(CH); done(tab)
    check("[2] turn proxies off altogether, or a node not managed: no chip, as before", c == c2 == ["WireGuard on", "AmneziaWG"], (c, c2))
    MANAGED[0] = True; forks(FORKS); sync()

    print("[3] a device's apps")
    ALT = """(async () => { const M = await %s('peer-ui'), U = await %s('ui'), S = await %s('store'), { h } = await import('preact');
      U.closeAllModals(); await new Promise(r => setTimeout(r, 300)); const p = S.Store.recon.peers.find(x => x.csqtt_password);
      U.openModal(h(M.WdttConfigSheet, { peer: p, t: p.targets[0], kind: 'csqtt' })); await new Promise(r => setTimeout(r, 700));
      const T = await %s('turn'), out = {}; for (const os of ['android', 'ios', 'windows', 'macos', 'linux'])
        out[os] = T.appEntries('csqtt', '2.5', os, (await %s('csqtt-guard')).csqttGuarded(S.Store.stats[%s].csqtt[0])).map(e => e.cid).sort();
      return out; })()""" % (MOD, MOD, MOD, MOD, MOD, json.dumps(NID))
    for lang in ("en", "ru"):
        STORE["csqtt1"] = (True, True); sync()
        tab = app(lang); got = tab.ev(ALT, timeout=30); s = sheet(tab)
        check("[3] %s: both protections on — only the apps it answers, and the iPhone's" % lang,
              got == {"android": ["csqttapp"], "ios": ["vkturnproxy"], "windows": ["csqsocks"], "macos": [], "linux": ["csqsocks"]}, got)
        done(tab)
    must(call("POST", "/api/panel/settings", {"turn_client_default": {"csqtt@2.5": {"android": "focsq"}}}), "default app")
    CARD = """(async () => { const M = await %s('peer-ui'), U = await %s('ui'), S = await %s('store'), { h } = await import('preact');
      U.closeAllModals(); await new Promise(r => setTimeout(r, 300)); const p = S.Store.recon.peers.find(x => x.csqtt_password);
      U.openModal(h(U.Sheet, { title: 'card' }, h(M.TargetCardCsqtt, { peer: p, t: p.targets[0], bare: true }))); await new Promise(r => setTimeout(r, 900)); return true; })()""" % (MOD, MOD, MOD)
    seen = []
    for v in ((True, True), (True, False)):
        STORE["csqtt1"] = v; sync(); tab = app("en"); tab.ev(CARD, timeout=30); seen.append(sheet(tab)); done(tab)
    check("[3] the operator's default the server doesn't answer: the card shows the CSQTT app there, the default with one protection off",
          "FOCSQ" not in seen[0] and "CSQTT" in seen[0] and "FOCSQ" in seen[1], seen)
    STORE["csqtt1"] = (True, False); sync()
    tab = app("en"); got = tab.ev(ALT, timeout=30)
    check("[3] one protection on: every app of the line", "focsq" in got["android"] and "rawline" in got["macos"], got)
    done(tab)
    check("[4] the console is clean", not BAD, BAD[:3])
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
