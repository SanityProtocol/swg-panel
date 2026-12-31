#!/usr/bin/env python3
"""Browser gate: exit groups on the screens (1.8.14 card 11) — a real panel, five nodes reporting to it, headless Chrome.

  [1] Settings ▸ Mesh: the card, a new group made in its window (nodes added, moved by the buttons), stored as chosen
  [2] a rule: the group stands in the destination list above the nodes; chosen and saved, the rule names it; taken off it, the
      save says so and the rule is a plain forward to the very node the group began with
  [3] a whole interface on a group: chosen, saved, shown on the node's page with the node that carries it now
  [4] the first node stops answering: the rule and the group's window say who and through whom; none answers: said too
  [5] a node that does not run groups refuses them with what to do; a group in use cannot be deleted
  [6] evenly: chosen in the window, no order shown, its nodes at work named; one out: only its devices moved, said so; the fastest:
      who carries is named, and no first node is missed
  [7] Russian, and a phone-wide window: nothing wider than the window; [console] clean
  [8] the window's edges: a drag, a save that gets no answer, a field another tab changed, a delete; «Everything else» on a group;
      no node left; removing a node nobody stands in for; a link relayed for another link's sake; a node not heard from yet

Run: python3 tests/spa_exit_groups_selftest.py      --perturb-<name>: one line undone in a copy of the SPA, must turn red
     SPA_SHOTS=<dir> keeps screenshots. Needs google-chrome (or $CHROME): a missing browser is a FAIL.
"""
import base64, http.client, json, os, shutil, socket, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from cdp_pipe import Browser, Tab, CHROME   # noqa: E402
SHOTS = os.environ.get("SPA_SHOTS")
PERTURB = next((a[len("--perturb-"):] for a in sys.argv if a.startswith("--perturb-")), None)
PLANTS = {   # name: (file, anchor, replacement)
    "off": ("js/routing.js", 'const off = was && was.group ? { group: "" } : {};', 'const off = {};'),
    "rowgroup": ("js/rulerows.js", '    if (base.action === "exit" && row.group) base.group = row.group;\n', ''),
    "body": ("js/routing.js", '...(eg.mode === "forward" ? { egress_group: eg.group || "" } : {}) }),', '}),'),
    "init": ("js/routing.js", 'group: m.egress_group || "",', 'group: "",'),
    "old": ("js/exitgroups.js", 'const old = !groupsRunOn(node) ?', 'const old = false ?'),
    "note": ("js/exitgroups.js", 'st === "none" ? T("none works") : T("now {v1}"', 'false ? T("none works") : T("then {v1}"'),
    "move": ("js/exitgroups.js", 'onClick=${() => move(i, -1)}', 'onClick=${() => 0}'),
    "ends": ("js/exitgroups.js", ' || !!x && x.none !== "own" && (', ' || false && ('),
    "endsnow": ("js/exitgroups.js", '|| !!now && !now.via);', '|| !(now || {}).via);'),
    "endsgone": ("js/exitgroups.js", '.some(id => id !== gone)', '.length'),
    "endssaid": ("js/exitgroups.js", '  if (r && r.none) return r.none === "block";\n', ''),
    "uses": ("js/exitgroups.js", 'disabled=${busy || uses.length > 0}', 'disabled=${busy}'),
    "evenly": ("js/exitgroups.js", '["spread", T("Evenly")', '["order2", T("Evenly")'),
    "by": ("js/exitgroups.js", 'Array.isArray(r.on) && r.on.length ? r.on : [r.via]', '[r.via]'),
    "part": ("js/exitgroups.js", '(now.down.length ? "part" : "")', '""'),
    "fast": ("js/exitgroups.js", 'g.mode !== "fastest" && now.via', 'now.via'),
    "ranked": ("js/exitgroups.js", 'ranked = mode === "order"', 'ranked = true'),
    "delclose": ("js/exitgroups.js", 'if (body.delete) closeModals(2); else closeModal();', 'closeModal();'),
    "nocatch": ("js/exitgroups.js", 'await sheetSend(() => api.exitGroup(body), setErr, setBusy)', '(setBusy(true), await api.exitGroup(body))'),
    "drag": ("js/exitgroups.js", '<div class="eg-list" ...${rs.container()}>', '<div class="eg-list">'),
    "touched": ("js/exitgroups.js", '? now.nodes : ids', '? ids : ids'),
    "catchnote": ("js/routing.js", '${catchAll && catchAll.action === "exit" && catchAll.group ? html`<${GroupNote}', '${false ? html`<${GroupNote}'),
    "nobody": ("js/exitgroups.js", 'return now ? now.by : [peer || ""];', 'return now && now.by.length ? now.by : [peer || ""];'),
    "alone": ("js/sheets-crud.js", 'const alone = mine.map(', 'const alone = [].map('),
    "relayed": ("js/iface.js", '${!relayOn ? elig.filter(', '${false ? elig.filter('),
    "unheard": ("js/exitgroups.js", 'refuse: !(Store.stats || {})[node]', 'refuse: false'),
    "emptywarn": ("js/exitgroups.js", 'return exitGroup(gid) && !groupMembers(g, node).length ? "none" : !now', 'return !now'),
    "firstgiven": ("js/exitgroups.js", 'first: given[0]', 'first: groupMembers(exitGroup(gid), node)[0]'),
    "wrap": ("app.css", '@media (max-width:560px){.eg-row{flex-wrap:wrap}', '@media (max-width:560px){.eg-row{white-space:nowrap}.eg-say{flex:none!important}.x{'),
}
FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:600]) if not cond else ""))
    if not cond:
        FAILS.append(name)
def bail(msg):
    print("  FAIL " + msg); sys.exit(1)
if not CHROME:
    bail("no Chrome/Chromium (set $CHROME) — this gate cannot run, which is not a pass")
D = tempfile.mkdtemp(prefix="spa-groups-")
WEB = ROOT
if PERTURB:
    f, old, new = PLANTS[PERTURB]
    src = open(os.path.join(ROOT, f), encoding="utf-8").read()
    if src.count(old) != 1:
        bail("PERTURB %s: anchor not there exactly once (%d)" % (PERTURB, src.count(old)))
    WEB = D + "/web"; os.makedirs(WEB)
    for i in os.listdir(ROOT):
        p = os.path.join(ROOT, i)
        if os.path.isdir(p) and i in ("js", "m", "vendor", "fonts", "img", "icons"):
            shutil.copytree(p, os.path.join(WEB, i))
        elif os.path.isfile(p) and (i.endswith((".html", ".js", ".css", ".svg", ".png", ".ico", ".json", ".woff2")) or i == "VERSION"):
            shutil.copy(p, os.path.join(WEB, i))
    open(os.path.join(WEB, f), "w", encoding="utf-8").write(src.replace(old, new))
for d in ("state", "conf", "stats"):
    os.makedirs(os.path.join(D, d))
json.dump({"nodes_path": D + "/state/nodes.json", "roster_path": D + "/state/users.json", "panel_settings_path": D + "/state/ps.json",
           "config_dir": D + "/conf", "stats_dir": D + "/stats", "store_configs": False}, open(D + "/fleet.json", "w"))
s = socket.socket(); s.bind(("127.0.0.1", 0)); PORT = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")],
    env=dict(os.environ, SWG_PANEL_FLEET=D + "/fleet.json", SWG_PANEL_WEB=WEB, SWG_PANEL_HOST="127.0.0.1", SWG_PANEL_PORT=str(PORT), SWG_PANEL_AUTH="",
             SWG_PANEL_TLS_CERT="", SWG_PANEL_TLS_KEY="", SWG_NFT_CLI_ONLY="1"), stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
def call(method, path, body=None, token=None, timeout=60):
    c = http.client.HTTPConnection("127.0.0.1", PORT, timeout=timeout)
    c.request(method, path, body=json.dumps(body) if body is not None else None,
              headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    r = c.getresponse(); raw = r.read(); c.close()
    return r.status, json.loads(raw or b"{}")
def must(r):
    if r[0] != 200 or r[1].get("ok", True) is not True:
        bail("fixture refused — %s %s" % (r[0], json.dumps(r[1])[:300]))
    return r[1]
br = None
try:
    for _ in range(600):
        try:
            if call("GET", "/api/state", timeout=2)[0] == 200:
                break
        except Exception:
            time.sleep(0.1)
    else:
        bail("the panel never came up")
    NAMES = ["ru-1", "de-1", "nl-2", "fi-1", "ru-3"]              # ru-3: an older node, no groups
    N = {n: must(call("POST", "/api/nodes/create", {"name": n, "endpoint_host": "203.0.113.%d" % (i + 7)}))["data"] for i, n in enumerate(NAMES)}
    ID = {n: v["id"] for n, v in N.items()}
    REP, LINKS = {}, []                                            # what ru-1 says about its groups; its link devices, once a step needs them
    def sync(n):
        i, now = NAMES.index(n), int(time.time())
        net = "10.6%d.0" % i
        snap = {"hostname": n, "generated_at": now, "noded_version": "1.8.14-beta", "kind": "baremetal", "turn_proxies": [], "node_ips": ["203.0.113.%d" % (i + 7)],
                "smartroute": {"mode": "kernel", "src": 2, "arr": 1, **({} if n == "ru-3" else {"grp": 1})},
                "interfaces": {x: {"peers": [], "meta": {"listen_port": 51820 + k, "address": "%s.1/24" % (net[:-1] + str(k)), "subnet": "%s.0/24" % (net[:-1] + str(k)), "type": "wg",
                                "public_key": base64.b64encode((n + x + "k" * 32)[:32].encode()).decode(), "endpoint": "203.0.113.%d:%d" % (i + 7, 51820 + k)}}
                               for k, x in enumerate(("wg0", "wg1"))},
                **({"exit_groups": REP} if n == "ru-1" and REP else {})}
        for k, x in enumerate(LINKS if n == "ru-1" else ()):
            snap["interfaces"][x] = {"peers": [], "meta": {"listen_port": 51900 + k, "address": "10.255.9.%d/31" % (2 * k), "subnet": "10.255.9.%d/31" % (2 * k), "type": "awg",
                                                           "public_key": base64.b64encode((x + "k" * 32)[:32].encode()).decode()}}
        return must(call("POST", "/api/node/sync", {"snapshot": snap}, token=N[n]["token"]))
    def all_sync():
        for n in NAMES:
            sync(n)
    all_sync()
    br = Browser()
    MOD = "(async n => import(performance.getEntriesByType('resource').map(r => r.name).find(u => new RegExp('/js/' + n + '\\\\.js\\\\?v=').test(u))))"
    def ev_mod(tab, module, body):
        return tab.ev("(async () => { const M = await %s(%s); %s })()" % (MOD, json.dumps(module), body))
    def settle(tab, ms=600):
        tab.ev("new Promise(r => setTimeout(r, %d))" % ms, timeout=15)
    def open_app(lang="en", vp=(1280, 1000), phone=False):
        tab = Tab(br)
        br.send("Emulation.setDeviceMetricsOverride", {"width": vp[0], "height": vp[1], "deviceScaleFactor": 1, "mobile": False}, session=tab.s)
        br.send("Page.addScriptToEvaluateOnNewDocument", {"source": "try { localStorage.setItem('swg-lang', '%s'); localStorage.setItem('swg-ui', '%s'); } catch (_) {}" % (lang, "m" if phone else "d")}, session=tab.s)
        tab.goto("http://127.0.0.1:%d/#/nodes" % PORT)
        for _ in range(150):
            if tab.ev("!!document.querySelector('.ncard, .nodegrid')"):
                break
            time.sleep(0.1)
        settle(tab, 1200)
        return tab
    def shot(tab, name):
        if SHOTS:
            open(os.path.join(SHOTS, name + ".png"), "wb").write(base64.b64decode(br.send("Page.captureScreenshot", {"format": "png"}, session=tab.s)["data"]))
    TOP = "([...document.querySelectorAll('.overlay.show .sheet')].pop() || document)"
    def click(tab, sel, rx, last=True):
        return tab.ev("(() => { const b = [...document.querySelectorAll(%s)].filter(e => %s.test(e.textContent) || %s.test(e.getAttribute('aria-label') || ''))%s;"
                      " if (!b) return false; b.click(); return true; })()" % (json.dumps(sel), rx, rx, ".pop()" if last else "[0]"))
    def type_in(tab, sel, v):
        tab.ev("(() => { const i = %s.querySelector(%s); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(i, %s);"
               " i.dispatchEvent(new Event('input', {bubbles: true})); })()" % (TOP, json.dumps(sel), json.dumps(v)))
    text = lambda tab, sel: tab.ev("[...%s.querySelectorAll(%s)].map(e => e.textContent.replace(/\\s+/g, ' ').trim())" % (TOP, json.dumps(sel)))
    def there(tab, js, secs=20):                                     # wait for what the step is about to use
        until(lambda: tab.ev("!!(" + js + ")"), secs); settle(tab, 300)
    def settings(tab):
        ev_mod(tab, "ui", "M.closeAllModals(); return true;"); settle(tab, 300)
        ev_mod(tab, "ui", "M.goSettings('links'); return true;"); there(tab, "document.querySelector('.eg-card')")
    def save_it(tab, rx="/^(Save|Apply)$/"):
        """Press the window's save and wait until the window is gone: a loaded box takes longer than any fixed wait."""
        n = tab.ev("document.querySelectorAll('.overlay.show').length")
        click(tab, ".overlay.show .sheet-foot button", rx)
        for _ in range(60):
            settle(tab, 300)
            if tab.ev("document.querySelectorAll('.overlay.show').length") < n:
                break
        settle(tab, 300)
    def pick(tab, btn, rx):
        """Open the dropdown whose button is btn (JS) and choose the option matching rx."""
        tab.ev("%s.click()" % btn); settle(tab, 300)
        ok = click(tab, ".ddpop .ddopt", rx); settle(tab, 300)
        return ok
    def bad(tab):
        return [json.dumps(e.get("params", {}).get("exceptionDetails", {}))[:300] for e in tab.mine("Runtime.exceptionThrown")] \
             + [json.dumps(e.get("params", {}).get("args", []))[:300] for e in tab.mine("Runtime.consoleAPICalled") if e.get("params", {}).get("type") == "error"]
    def refresh(tab):
        all_sync()
        for _ in range(2):                                           # a poll already under way answers with the state before the sync
            ev_mod(tab, "store", "await M.Store.poll(); return true;"); settle(tab, 300)
    def until(f, secs=9):                                            # the page polls on its own too: wait for the state it is given
        end = time.time() + secs
        while not f() and time.time() < end:
            settle(tab, 400)
        return bool(f())
    meta = lambda i: json.load(open(D + "/state/nodes.json"))[ID["ru-1"]]["ifaces"].get(i) or {}
    groups = lambda: json.load(open(D + "/state/ps.json")).get("exit_groups") if os.path.exists(D + "/state/ps.json") else None

    print("[1] the card and the window")
    tab = open_app()
    settings(tab)
    check("Settings ▸ Mesh has the card, with no group yet", tab.ev("(document.querySelector('.eg-card') || {}).textContent || ''").startswith("Exit groups"))
    shot(tab, "1-card-empty")
    click(tab, ".eg-card button", "/New group/"); there(tab, TOP + ".querySelector('#eg-name')")
    save = lambda: tab.ev("(() => { const b = [...%s.querySelectorAll('.sheet-foot button')].pop(); return [b.textContent.trim(), b.disabled]; })()" % TOP)
    check("a new group waits for a name and a node", save() == ["Save", True], save())
    type_in(tab, "#eg-name", "Europe")
    for n in ("nl-2", "de-1", "fi-1"):
        pick(tab, TOP + ".querySelector('.eg-add .ddbtn')", "/^%s$/" % n)
    tab.ev("%s.querySelectorAll('.eg-row')[1].querySelector('[aria-label=\"Move up\"]').click()" % TOP); settle(tab, 300)
    check("the nodes in their order, one moved up", text(tab, ".eg-nm") == ["de-1", "nl-2", "fi-1"], text(tab, ".eg-nm"))
    check("…each says how it lets traffic out", all("own address" in x for x in text(tab, ".eg-say")), text(tab, ".eg-say"))
    shot(tab, "2-window-new")
    save_it(tab, "/^Save$/")
    g = (groups() or [{}])[0]
    check("stored as chosen", (g.get("name"), g.get("mode"), g.get("none"), g.get("nodes")) == ("Europe", "order", "block", [ID[x] for x in ("de-1", "nl-2", "fi-1")]), g)
    check("the card lists it", "in order: de-1, nl-2, fi-1" in tab.ev("document.querySelector('.eg-card').textContent") and "Not used yet" in tab.ev("document.querySelector('.eg-card').textContent"))
    GID = g.get("id")

    print("[2] a rule")
    must(call("POST", "/api/iface/update", {"node": ID["ru-1"], "iface": "wg0", "egress_mode": "smart", "routing_v": 3,
              "routing": [{"enabled": True, "category": "custom", "targets": "203.0.113.0/24", "action": "exit", "node": ID["nl-2"]}]}))
    refresh(tab)
    def edit(tab, iface, node="ru-1"):
        ev_mod(tab, "ui", "M.closeAllModals(); return true;"); settle(tab, 300)
        ev_mod(tab, "iface", "M.openEditIface(%s, %s); return true;" % (json.dumps(ID[node]), json.dumps(iface))); there(tab, TOP + ".querySelector('.sheet-foot')")
        tab.ev("(() => { const b = [...document.querySelectorAll('.overlay.show button.disc')].find(b => /Routing rules|Правила маршрутизации/.test(b.textContent)); if (b && !b.classList.contains('open')) b.click(); })()"); settle(tab, 400)
    ROW = TOP + ".querySelector('.rrrow .rrdest .ddbtn')"
    edit(tab, "wg0")
    tab.ev(ROW + ".scrollIntoView({block: 'center'})"); tab.ev(ROW + ".click()"); settle(tab, 400)
    hd = tab.ev("[...document.querySelectorAll('.ddpop .ddgrp')].map(e => e.textContent)")
    check("the groups stand in the destination list, above the nodes", "Exit groups" in hd and hd.index("Exit groups") < hd.index("Forward to node (cascade)"), hd)
    check("…with the way it chooses", tab.ev("[...document.querySelectorAll('.ddpop .ddopt')].some(e => /Europe\\s*in order: de-1, nl-2, fi-1/.test(e.textContent))"))
    shot(tab, "3-rule-list")
    click(tab, ".ddpop .ddopt", "/^Europe/"); settle(tab, 400)
    save_it(tab)
    r = (meta("wg0").get("routing") or [{}])[0]
    check("saved: the rule names the group, its first node beside it", (r.get("group"), r.get("node")) == (GID, ID["de-1"]), r)
    refresh(tab); edit(tab, "wg0")
    check("reopened, it is on the group", tab.ev(ROW + ".textContent").startswith("Europe"), tab.ev(ROW + ".textContent"))
    pick(tab, ROW, "/^Forward to de-1$/")
    save_it(tab)
    r = (meta("wg0").get("routing") or [{}])[0]
    check("taken off the group onto its first node: a plain forward", "group" not in r and r.get("node") == ID["de-1"], r)
    refresh(tab); edit(tab, "wg0"); pick(tab, ROW, "/^Europe/")
    save_it(tab)

    print("[3] a whole interface")
    refresh(tab); edit(tab, "wg1")
    EG = "[..." + TOP + ".querySelectorAll('.ddbtn')].find(b => /^(Auto|Europe|Авто)/.test(b.textContent))"
    pick(tab, EG, "/^Europe/")
    shot(tab, "4-iface")
    save_it(tab)
    for _ in range(20):                                             # the save also waits for the node's own answer
        if meta("wg1").get("egress_group"):
            break
        settle(tab, 300)
    check("saved on the group", (meta("wg1").get("egress_mode"), meta("wg1").get("egress_group"), meta("wg1").get("egress_node")) == ("forward", GID, ID["de-1"]), meta("wg1"))
    REP[GID] = {"via": ID["de-1"], "m": {ID[x]: {"ok": True, "since": int(time.time()) - 900} for x in ("de-1", "nl-2", "fi-1")}}
    refresh(tab); edit(tab, "wg1")
    check("reopened, it is on the group, and offers no address of one node", tab.ev("!!" + EG) and "Outbound (egress) IP" not in tab.ev(TOP + ".textContent"))
    ev_mod(tab, "ui", "M.closeAllModals(); return true;"); tab.ev("location.hash = '#/node/%s'" % ID["ru-1"]); settle(tab, 1000)
    badge = lambda: tab.ev("[...document.querySelectorAll('.egb')].map(e => e.textContent.replace(/\\s+/g, ' ').trim())")
    check("the node's page: the group and who carries it", until(lambda: "Europe → de-1" in badge()), badge())

    print("[4] it moves")
    REP[GID]["via"] = ID["nl-2"]; REP[GID]["m"][ID["de-1"]] = {"ok": False, "since": int(time.time()) - 120}
    refresh(tab); settle(tab, 400)
    check("the page says the spare", until(lambda: "Europe → nl-2" in badge()) and tab.ev("!!document.querySelector('.egb.eg-warn')"), badge())
    shot(tab, "5-node-spare")
    edit(tab, "wg0")
    check("the rule's control and its line say it", until(lambda: "now nl-2" in tab.ev(ROW + ".textContent")) and any("de-1 has not answered since" in x for x in text(tab, ".rrnote")), [tab.ev(ROW + ".textContent"), text(tab, ".rrnote")])
    tab.ev(ROW + ".scrollIntoView({block: 'center'})"); shot(tab, "6-rule-spare")
    settings(tab)
    click(tab, ".eg-card button", "/^Edit$/"); there(tab, TOP + ".querySelector('.eg-nm')")
    say = text(tab, ".eg-say")
    check("the window: who does not answer, and who works for whom", len(say) == 3 and say[0] == "does not answer ru-1" and say[1].endswith("works now for ru-1") and "ru-1" not in say[2], say)
    dl = tab.ev("(() => { const b = %s.querySelector('.sheet-foot .btn-danger'); return b && b.disabled; })()" % TOP)
    check("a group in use cannot be deleted, and the window says who uses it", dl is True and "Used by ru-1 (wg0, wg1)" in tab.ev(TOP + ".textContent"), [dl, text(tab, ".hint")])
    shot(tab, "7-window-spare")
    REP[GID]["via"] = ""; REP[GID]["m"] = {k: {"ok": False, "since": int(time.time()) - 60} for k in REP[GID]["m"]}
    refresh(tab); edit(tab, "wg0")
    check("nobody: the rule says its traffic is stopped", until(lambda: "none works" in tab.ev(ROW + ".textContent")) and any("stopped until one does" in x for x in text(tab, ".rrnote")), text(tab, ".rrnote"))

    nr = "(M.Store.nodes || []).find(n => n.id === %s)" % json.dumps(ID["ru-1"])
    says = tab.ev("""(async () => { const load = %s, G = await load('exitgroups'), M = await load('store'); const n = %s, was = [n.default_routing, n.exit_groups];
      const ps = M.Store.panelSettings, gs = ps.exit_groups, de = %s, two = (none, nodes) => ({ id: 'gtwo', name: 'Two', mode: 'order', nodes, none });
      const ask = (none, act, seen, gone, nodes = [de], said) => { ps.exit_groups = [...gs, two(none, nodes)]; n.default_routing = [{ category: 'all', enabled: true, ...act }];
        n.exit_groups = { gone_: { via: '', m: {}, ...said }, ...(seen === undefined ? {} : { gtwo: { via: seen, m: {} } }) }; return G.groupBlocks({ id: 'gone_', none: 'own' }, n.id, gone); };
      const g2 = { action: 'exit', group: 'gtwo' }, r = [
        [ask('block', g2, ''), ask('block', g2, undefined, '', []), ask('own', { action: 'block' }), ask('block', g2, 'x', '', [de], { none: 'block' }), ask('block', g2, de, de), ask('block', g2, undefined, de)],
        [ask('block', g2, 'x'), ask('own', g2, ''), ask('block', { action: 'exit', node: 'x' }), ask('block', g2, '', '', [de], { none: 'own' }), ask('block', g2), ask('block', g2, undefined, 'x')]];
      ps.exit_groups = gs; [n.default_routing, n.exit_groups] = was; return r; })()""" % (MOD, nr, json.dumps(ID["de-1"])))
    check("«as if there were no group»: stopped where the list blocks, or ends in a group that blocks and has nobody; the panel's word first; a node about to go counts as gone", says[0] == [True] * 6, says)
    check("…else it leaves, also where that group is only not reported about", says[1] == [False] * 6, says)

    print("[5] an older node")
    edit(tab, "wg1", "ru-3")
    pick(tab, EG, "/^Europe/")
    t = tab.ev("[...document.querySelectorAll('.toast')].map(e => e.textContent).join('|')")
    check("a node that runs no groups: refused, with what to do", "Update ru-3" in t and tab.ev(EG + ".textContent").startswith("Auto"), [t, tab.ev(EG + ".textContent")])
    check("[console] clean", not bad(tab), bad(tab)[:3])
    tab.close()

    print("[6] evenly, and the fastest")
    def report(via, on=None, out=()):
        REP[GID] = {"via": ID[via], **({"on": [ID[x] for x in on]} if on else {}), "m": {ID[x]: {"ok": x not in out, "since": int(time.time()) - 60} for x in ("de-1", "nl-2", "fi-1")}}
    def choose(rx):
        settings(tab)
        click(tab, ".eg-card button", "/^Edit$/"); there(tab, TOP + ".querySelector('.eg-nm')")
        click(tab, ".overlay.show .eg-pick button", rx); settle(tab, 300)
    tab = open_app()
    choose("/^Evenly/")
    check("evenly: every node of the list works, so no order is shown", text(tab, ".eg-nm") == ["de-1", "nl-2", "fi-1"] and not text(tab, ".eg-n") and not tab.ev("!!%s.querySelector('[aria-label=\"Move up\"]')" % TOP), text(tab, ".eg-n"))
    shot(tab, "11-window-evenly")
    save_it(tab, "/^Save$/")
    check("stored", (groups() or [{}])[0].get("mode") == "spread", groups())
    check("the card says it", until(lambda: "evenly: de-1, nl-2, fi-1" in tab.ev("document.querySelector('.eg-card').textContent")))
    report("de-1", ("de-1", "nl-2", "fi-1")); refresh(tab)
    tab.ev("location.hash = '#/node/%s'" % ID["ru-1"]); settle(tab, 1000)
    check("the node's page: the nodes at work", until(lambda: "Europe → de-1, nl-2 +1" in badge()) and not tab.ev("!!document.querySelector('.egb.eg-warn')"), badge())
    report("de-1", ("de-1", "fi-1"), ("nl-2",)); refresh(tab); edit(tab, "wg0")
    check("one is out: the control names those at work, the line whose devices moved", until(lambda: "now de-1, fi-1" in tab.ev(ROW + ".textContent")) and any("No answer from nl-2" in x for x in text(tab, ".rrnote")), [tab.ev(ROW + ".textContent"), text(tab, ".rrnote")])
    tab.ev(ROW + ".scrollIntoView({block: 'center'})"); shot(tab, "12-rule-evenly")
    choose("/^The fastest/"); shot(tab, "13-window-fastest")
    save_it(tab, "/^Save$/")
    report("fi-1", None, ("de-1",)); refresh(tab); edit(tab, "wg0")
    check("the fastest: who carries now, and no first node is missed", (groups() or [{}])[0].get("mode") == "fastest" and until(lambda: "now fi-1" in tab.ev(ROW + ".textContent")) and not text(tab, ".rrnote"), [tab.ev(ROW + ".textContent"), text(tab, ".rrnote")])
    check("[console] clean, evenly and the fastest", not bad(tab), bad(tab)[:3])
    choose("/^In order/"); save_it(tab, "/^Save$/")
    tab.close()

    print("[7] Russian and a narrow window")
    REP[GID] = {"via": ID["nl-2"], "m": {ID[x]: {"ok": x == "nl-2", "since": int(time.time()) - 60} for x in ("de-1", "nl-2", "fi-1")}}
    for nm, md, ns in (("Для видео", "spread", ("nl-2", "fi-1")), ("Запад", "fastest", ("de-1", "nl-2"))):
        must(call("POST", "/api/exit-groups", {"group": {"name": nm, "mode": md, "nodes": [ID[x] for x in ns], "none": "block"}}))
    all_sync()
    for vp in ((1280, 1000), (390, 844)):
        tab = open_app("ru", vp, phone=vp[0] < 500)
        settings(tab)
        wide = "(() => document.documentElement.scrollWidth - innerWidth)()"
        w = [tab.ev(wide), *tab.ev("[...document.querySelectorAll('.eg-card, .eg-row')].map(e => e.scrollWidth - e.clientWidth)")]
        tab.ev("document.querySelector('.eg-card').style.display = 'none'"); w[0] -= tab.ev(wide); tab.ev("document.querySelector('.eg-card').style.display = ''")   # what the card itself adds
        check("%d px: the card fits" % vp[0], max(w) <= 1, w)
        tab.ev("document.querySelector('.eg-card').scrollIntoView({block: 'center'})"); shot(tab, "8-ru-card-%d" % vp[0])
        click(tab, ".eg-card button", "/^Изменить$/"); there(tab, TOP + ".querySelector('.eg-nm')")
        w = tab.ev("[...%s.querySelectorAll('.sheet-body, .eg-row, .eg-pick button')].map(e => e.scrollWidth - e.clientWidth)" % TOP)
        check("%d px: the window fits, in Russian" % vp[0], bool(w) and max(w) <= 1 and "По порядку" in tab.ev(TOP + ".textContent") and "does not" not in tab.ev(TOP + ".textContent"), w)
        shot(tab, "9-ru-window-%d" % vp[0])
        edit(tab, "wg0"); tab.ev(ROW + ".scrollIntoView({block: 'center'})"); shot(tab, "10-ru-rule-%d" % vp[0])
        tab.ev(ROW + ".click()"); settle(tab, 500); shot(tab, "14-ru-list-%d" % vp[0])
        check("%d px: the three ways in the list, in Russian" % vp[0], [x for x in ("по порядку: de-1", "поровну: nl-2", "самая быстрая из: de-1") if x not in tab.ev("[...document.querySelectorAll('.ddpop .ddopt')].map(e => e.textContent).join('|')")] == [])
        check("[console] %d px clean" % vp[0], not bad(tab), bad(tab)[:3])
        tab.close()
    print("[8] the edges")
    st = lambda i: {"ok": i, "since": int(time.time()) - 60}
    REP[GID] = {"via": ID["fi-1"], "m": {ID["nl-2"]: st(False), ID["fi-1"]: st(True)}}          # de-1, the first of the list, has no link here
    must(call("POST", "/api/iface/update", {"node": ID["ru-1"], "iface": "wg0", "egress_mode": "smart", "routing_v": 4,
              "routing": [{"enabled": True, "category": "all", "action": "exit", "group": GID}]}))
    refresh(tab := open_app())
    edit(tab, "wg0")
    check("«Everything else» on a group says who does not answer: the first this node was given", until(lambda: any("nl-2 has not answered since" in x for x in text(tab, ".rrnote"))), text(tab, ".rrnote"))
    REP[GID] = {"via": "", "m": {ID[x]: st(False) for x in ("de-1", "nl-2", "fi-1")}}; refresh(tab)
    peers = lambda gid: ev_mod(tab, "exitgroups", "return M.exitPeersNow(%s, %s, %s);" % (json.dumps(ID["ru-1"]), json.dumps(ID["de-1"]), json.dumps(gid)))
    check("nobody carries: no link is shown as the way out; nothing reported: the first", until(lambda: peers(GID) == []) and peers("g-none") == [ID["de-1"]], [peers(GID), peers("g-none")])
    def window(rx):
        settings(tab)
        tab.ev("[...document.querySelectorAll('.eg-card .eg-row')].find(e => %s.test(e.textContent)).querySelector('button').click()" % rx); there(tab, TOP + ".querySelector('.eg-nm')")
    window("/^Europe/")
    tab.ev("""(() => { const l = %s.querySelector('.eg-list'), r = [...l.querySelectorAll('.eg-row')], d = new DataTransfer(), top = r[0].getBoundingClientRect(),
      go = (el, t) => el.dispatchEvent(new DragEvent(t, { bubbles: true, cancelable: true, dataTransfer: d, clientX: top.left + 20, clientY: top.top + 2 }));
      go(r[2].querySelector('.drag-grip'), 'dragstart'); return new Promise(ok => setTimeout(() => { go(l, 'dragover'); go(l, 'drop'); setTimeout(() => { go(r[2].querySelector('.drag-grip'), 'dragend'); ok(true); }, 60); }, 60)); })()""" % TOP); settle(tab, 500)
    check("a row dragged to the top stands there", text(tab, ".eg-nm") == ["fi-1", "de-1", "nl-2"], text(tab, ".eg-nm"))
    tab.ev("window._f = window.fetch; window.fetch = (u, o) => String(u).includes('/api/exit-groups') ? Promise.reject(new TypeError('no network')) : window._f(u, o); true")
    click(tab, ".overlay.show .sheet-foot button", "/^Save$/"); settle(tab, 700)
    check("a save that gets no answer says so and can be pressed again", save() == ["Save", False] and tab.ev("/no network|connection|reach/i.test(%s.textContent)" % TOP), [save(), tab.ev(TOP + ".textContent")[-300:]])
    tab.ev("window.fetch = window._f; true")
    window("/^Europe/")
    must(call("POST", "/api/exit-groups", {"group": {"id": GID, "name": "Europe", "mode": "order", "nodes": [ID["de-1"], ID["fi-1"]], "none": "block"}}))
    ev_mod(tab, "store", "await M.Store.poll(); return true;"); settle(tab, 300)
    type_in(tab, "#eg-name", "Europe 2"); save_it(tab, "/^Save$/")
    g = next(x for x in groups() if x["id"] == GID)
    check("only what was changed here is changed: another tab's list stays", (g["name"], g["nodes"]) == ("Europe 2", [ID["de-1"], ID["fi-1"]]), g)
    window("/^Запад/")
    n = tab.ev("document.querySelectorAll('.overlay.show').length")
    click(tab, ".overlay.show .sheet-foot button", "/^Delete$/"); there(tab, "document.querySelectorAll('.overlay.show').length > %d" % n)
    click(tab, ".overlay.show button", "/^Delete$/")
    check("deleted: the question and the window both close", until(lambda: not tab.ev("document.querySelectorAll('.overlay.show').length")) and not [x for x in groups() if x["name"] == "Запад"], [tab.ev("document.querySelectorAll('.overlay.show').length"), groups()])
    must(call("POST", "/api/exit-groups", {"group": {"name": "Alone", "mode": "order", "nodes": [ID["nl-2"]], "none": "own"}}))
    al = next(x["id"] for x in groups() if x["name"] == "Alone")
    must(call("POST", "/api/exit-groups", {"group": {"id": GID, "name": "Europe", "mode": "order", "nodes": [ID["nl-2"]], "none": "block"}}))
    must(call("POST", "/api/iface/update", {"node": ID["fi-1"], "iface": "wg0", "egress_mode": "forward", "egress_group": al, "egress_node": ""}))
    refresh(tab)
    def removal(tab):
        ev_mod(tab, "ui", "M.closeAllModals(); return true;"); settle(tab, 300)
        ev_mod(tab, "store", "window._n = M.Store.nodes.find(n => n.id === %s); return true;" % json.dumps(ID["nl-2"]))
        ev_mod(tab, "sheets-crud", "M.openNodeRemove(window._n); return true;"); there(tab, TOP + ".querySelector('.notice')")
    removal(tab); w = " | ".join(text(tab, ".notice"))
    check("removing the only node of a group says what its traffic does", "no node left for ru-1: its traffic there stops" in w and "no node left for fi-1: its traffic there leaves as if" in w and "exit groups it is in: Для видео." in w, w)
    shot(tab, "20-remove")
    must(call("POST", "/api/exit-groups", {"group": {"id": GID, "name": "Europe", "mode": "order", "nodes": [ID["de-1"], ID["nl-2"]], "none": "block"}}))
    lk = lambda p: json.load(open(D + "/state/nodes.json"))[ID["ru-1"]]["links"][ID[p]]["iface"]
    check("fixture: the links exist", bool(lk("de-1") and lk("nl-2")))
    must(call("POST", "/api/connection/update", {"node": ID["ru-1"], "peer": ID["de-1"], "relay_mode": "relay"}))
    LINKS[:] = [lk("de-1"), lk("nl-2")]; refresh(tab); refresh(tab)
    ev_mod(tab, "iface", "M.openConnectionEdit(%s, %s); return true;" % (json.dumps(ID["ru-1"]), json.dumps(lk("nl-2")))); there(tab, TOP + ".querySelector('.dp-sec')")
    check("the window of a link on Forward says that a group's traffic is relayed there, and why", until(lambda: "Except the exit group Europe" in tab.ev(TOP + ".textContent") and "link to de-1 is set to Relay" in tab.ev(TOP + ".textContent"))
          and tab.ev(TOP + ".textContent.split('Except the exit group').length") == 2, text(tab, ".dp-sec"))
    shot(tab, "21-link")
    must(call("POST", "/api/iface/update", {"node": ID["fi-1"], "iface": "wg0", "egress_mode": "forward", "egress_group": al, "egress_node": ""}))
    o = ev_mod(tab, "exitgroups", "const S = (await " + MOD + "('store')).Store; await S.poll(); S.panelSettings.exit_groups.find(x => x.id === %s).nodes = []; const t = " % json.dumps(al) + "v => v == null || v === false ? '' : Array.isArray(v) ? v.map(t).join('') : typeof v === 'object' ? t((v.props || {}).children) : String(v); return t(M.groupBadge(%s, %s));" % (json.dumps(ID["fi-1"]), json.dumps(al)))
    check("a group left with no nodes says «none works» where it is used, with no report about it", "none works" in o, o)
    N["ru-9"] = must(call("POST", "/api/nodes/create", {"name": "ru-9", "endpoint_host": "203.0.113.99"}))["data"]; ID["ru-9"] = N["ru-9"]["id"]
    ev_mod(tab, "store", "await M.Store.poll(); return true;"); settle(tab, 400)
    o = ev_mod(tab, "exitgroups", "return M.groupOptions(%s, '', true).flatMap(g => g.items).map(i => i.refuse || '');" % json.dumps(ID["ru-9"]))
    check("a node not heard from yet is not told to update", bool(o) and all("hasn't reported" in x for x in o), o)
    check("[console] clean, the edges", not [x for x in bad(tab) if "no network" not in x], bad(tab)[:3])
    tab.close()
finally:
    if br:
        br.close()
    srv.terminate()
    try:
        srv.wait(timeout=10)
    except Exception:
        srv.kill()
    shutil.rmtree(D, ignore_errors=True)
if PERTURB:
    print("PERTURB %s: %s" % (PERTURB, "CAUGHT — " + FAILS[0] if FAILS else "NOT CAUGHT"))
    sys.exit(0 if FAILS else 1)
print("ALL PASS" if not FAILS else "%d FAIL" % len(FAILS))
sys.exit(1 if FAILS else 0)
