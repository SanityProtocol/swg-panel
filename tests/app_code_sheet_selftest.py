#!/usr/bin/env python3
"""Self-test — the console's side of the CSQTT app's pairing, in a real browser (1.8.12 item 27, D6).

Where the admin finds the code and what the screen does with it: the line on «Add node», the «Code for the app» sheet, and
Settings → Integrations → Apps. A throwaway panel, headless Chrome (tests/cdp_pipe.py), the page as shipped.

  [1] «Add node» has the line with its link, and opening the sheet makes no node record
  [2] the sheet shows a fresh code as a QR and as text, in the box every config and subscription link uses; a click or a
      tap on the code copies ALL of it, and so does the Copy button — a button, in the box's corner, covering none of it
      (operator, 2026-11-27)
  [3] it says when it worked: a REAL pairing with the code on the screen → «App added: {label}», and the dead code is gone
  [4] an open sheet never shows a dead code: at the code's time it asks for the next one, once; an ask that fails says so
      and is asked again by itself
  [5] Settings → Integrations → Apps, between the access tokens and the webhooks: empty, then the paired apps; «Revoke»
      asks first, and after it the app's token is refused
  [6] an activity row of something the app did names the app
  [7] every string of it has its Russian, none of them says «подключ…» (a device's VPN connections keep that word) and none
      calls the app's access a token

Run: python3 tests/app_code_sheet_selftest.py      (0 = pass; needs Chrome, as tests/spa_render_selftest.py does)
     --perturb [<name>]   each behaviour taken out of a copy of the page must turn its check red; with a name, that plant alone
"""
import gzip, json, os, re, shutil, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
WEB = os.environ.get("SWG_APPSHEET_WEB") or ROOT
sys.path.insert(0, HERE)

# name → (file under the web root, anchor, replacement, the check that must go red)
PLANTS = {
    "no-line": ("js/sheets-crud.js", '<p class="hint appcode-ask">', '<p class="hint appcode-ask" hidden>', "[1] «Add node» has the line, and its link opens the sheet"),
    "no-click-copy": ("js/sheets-crud.js", "onClick=${e => { e.target.select(); copyCode(); }}>${st.code}</textarea>", "onClick=${e => { e.target.select(); }}>${st.code}</textarea>",
     "[2] a click on the code copies all of it, and so does the Copy button"),
    "icon-not-button": ("js/sheets-crud.js", '<button class="btn btn-mini" onClick=${copyCode}><${Ic} i="copy"/> ${T("Copy")}</button></div>',
     '<button class="cmd-copy" onClick=${copyCode}><${Ic} i="copy"/></button></div>', "[2] …the Copy control is a button with its word, inside the box and clear of the code"),
    "covers": ("app.css", ".appcode-box .turncfg-ta{padding-bottom:44px}", ".appcode-box .turncfg-ta{padding-bottom:9px}", "[2] …the Copy control is a button with its word, inside the box and clear of the code"),
    "silent": ("js/sheets-crud.js", "  const added = apps.find(a => !had.current.has(idOf(a)));", "  const added = null;", "[3] a real pairing with the code on the screen: «App added: {label}», and the code is gone"),
    "dead-code": ("js/sheets-crud.js", '    const id = setTimeout(ask, st.k === "err" ? 10000 : Math.max(1000, st.expires * 1000 - panelNow()));\n    return () => clearTimeout(id);\n', "    return;\n",
     "[4] at the code's time the sheet asks for the next one, once, and shows it"),
    "throw-stuck": ("js/sheets-crud.js", "    try { r = await api.appCode(); } catch (e) { r = { ok: false }; }", "    r = await api.appCode();",
     "[4] an ask that fails (the network gone) says so, and the sheet asks again by itself: then a fresh code"),
    "err-no-retry": ("js/sheets-crud.js", 'if (added || (st.k !== "code" && st.k !== "err")) return;', 'if (added || st.k !== "code") return;',
     "[4] an ask that fails (the network gone) says so, and the sheet asks again by itself: then a fresh code"),
    "no-block": ("js/screen-settings.js", '    <div class="seclabel">${T("Apps")}</div>', '    <div class="seclabel" hidden>${T("Apps!")}</div>', "[5] Settings → Integrations → Apps, between the access tokens and the webhooks: nothing yet, and the way to a code"),
    "revoke-unasked": ("js/screen-settings.js", '  const revokeApp = a => openConfirm({ title: T("Revoke access"), confirmLabel: T("Revoke"), danger: true,', '  const revokeApp = a => ({ title: T("Revoke access"), confirmLabel: T("Revoke"), danger: true,',
     "[5] «Revoke» asks first, then the app is gone from the list and its token is refused"),
    "no-by": ("js/screen-roster.js", '          ${e.by ? html`<span class=${"act-detail" + (e.via === "api" ? " act-api" : "")}>${e.via === "api" ? T("via the API: {v1}", { v1: e.by }) : T("via the app {v1}", { v1: e.by })}</span>` : null}\n', "", "[6] an activity row of something the app did names the app"),
    "ru-missing": ("js/lang/ru.js", '  "App added: {v1}": "Приложение добавлено: {v1}",\n', "", "[7] every string has its Russian"),
    "ru-word": ("js/lang/ru.js", '"Код для приложения"', '"Код подключения"', "[7] …none says «подключ…», none calls the access a token"),
}

if "--perturb" in sys.argv:
    # `--perturb <name>`: that plant alone — how the plant runner runs them, one per run (its 600 s bounds each run, and
    # each of these is a browser run of a minute); `--perturb` alone: every plant, one after another
    only = sys.argv[sys.argv.index("--perturb") + 1] if len(sys.argv) > sys.argv.index("--perturb") + 1 else ""
    if only and only not in PLANTS:
        print("no plant named %r" % only); sys.exit(2)
    bad = 0
    for name, (rel, old, new, must) in PLANTS.items():
        if only and name != only:
            continue
        src = open(os.path.join(ROOT, rel), encoding="utf-8").read()
        if src.count(old) != 1:
            print("  %-16s STALE ANCHOR (%d) — this plant would plant nothing" % (name, src.count(old))); bad += 1; continue
        d = tempfile.mkdtemp(prefix="appsheet-plant-")
        web = os.path.join(d, "web"); os.makedirs(web)
        for x in ("index.html", "app.css", "app.js", "reconcile.js", "js", "vendor", "m"):       # the page as the panel serves it
            a = os.path.join(ROOT, x)
            if os.path.isdir(a):
                shutil.copytree(a, os.path.join(web, x))
            elif os.path.exists(a):
                shutil.copy(a, os.path.join(web, x))
        with open(os.path.join(web, rel), "w", encoding="utf-8") as fh:
            fh.write(src.replace(old, new))
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, SWG_APPSHEET_WEB=web), capture_output=True, text=True, timeout=600)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-16s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in (r.stderr + r.stdout) else "NOT CAUGHT")), flush=True)
        bad += not red
    n = 1 if only else len(PLANTS)
    print("%d plants, %d caught" % (n, n - bad))
    sys.exit(1 if bad else 0)

import cdp_pipe  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:900]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


TMP = tempfile.mkdtemp(prefix="appsheet-")
state = os.path.join(TMP, "state"); os.makedirs(state)
stats = os.path.join(TMP, "stats"); os.makedirs(stats)
json.dump({}, open(os.path.join(state, "nodes.json"), "w"))
json.dump({"users": {}, "peers": {}, "groups": {}}, open(os.path.join(state, "users.json"), "w"))
fleet = os.path.join(TMP, "fleet.json")
json.dump({"nodes_path": os.path.join(state, "nodes.json"), "roster_path": os.path.join(state, "users.json"), "stats_dir": stats}, open(fleet, "w"))
ENV = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}


def start_panel():
    """(the panel, its port). The port is picked free and bound by the panel a moment later: with gates side by side another
    one can take it in between — the panel then exits on its bind, and a /healthz on that port is ANOTHER gate's panel
    answering (this gate's run in the qualification of 2026-11-29). So the panel is up when its own log says it serves
    on its port, and one that could not bind is started again on a new port."""
    for _attempt in range(5):
        s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
        lg = open(os.path.join(TMP, "panel.log"), "wb")
        p = subprocess.Popen([sys.executable, os.path.join(ROOT, "swg-panel-server")], stdout=lg, stderr=subprocess.STDOUT,
                             env={**ENV, "SWG_PANEL_FLEET": fleet, "SWG_PANEL_WEB": WEB, "SWG_PANEL_HOST": "127.0.0.1", "SWG_PANEL_PORT": str(port),
                                  "SWG_PANEL_AUTH": "", "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_NO_REEXEC": "1"})
        for _ in range(400):
            if ("swg-panel-server on http://127.0.0.1:%d" % port).encode() in open(lg.name, "rb").read():
                return p, port, lg
            if p.poll() is not None:
                break
            time.sleep(0.05)
        p.kill(); p.wait(5); lg.close()
        if b"Address already in use" not in open(lg.name, "rb").read():
            raise RuntimeError("the panel did not start: " + open(lg.name, "rb").read()[-2000:].decode("utf-8", "replace"))
    raise RuntimeError("no free port in five tries")


panel, PORT, lg = start_panel()
URL = "http://127.0.0.1:%d" % PORT


def req(path, data=None, token=None):
    r = urllib.request.Request(URL + path, data=json.dumps(data).encode() if data is not None else None,
                               headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(r, timeout=30) as resp:
            out, code = resp.read(), resp.status
            if resp.headers.get("Content-Encoding") == "gzip":
                out = gzip.decompress(out)
    except urllib.error.HTTPError as e:
        out, code = e.read(), e.code
    try:
        return code, json.loads(out or b"{}")
    except ValueError:                                  # /healthz answers a word
        return code, {"raw": out[:80].decode("utf-8", "replace")}


CODE = "(document.querySelector('.appcode-box textarea') || {}).value || ''"
TEXT = "(() => { const sh = document.querySelector('.sheet, [role=dialog]'); return sh ? (sh.innerText || '').replace(/\\s+/g, ' ') : ''; })()"
br = None
try:
    for _ in range(400):
        try:
            if req("/healthz")[0] == 200:
                break
        except OSError:
            if panel.poll() is not None:
                raise RuntimeError("the panel exited: " + open(lg.name).read()[-2000:])
            time.sleep(0.05)
    br = cdp_pipe.Browser()

    def page(route, lang="en", width=1280):
        tab = cdp_pipe.Tab(br)
        br.send("Emulation.setDeviceMetricsOverride", {"width": width, "height": 1000, "deviceScaleFactor": 1, "mobile": width < 600}, session=tab.s)
        br.send("Page.addScriptToEvaluateOnNewDocument", {"source": "try { localStorage.setItem('swg-lang', %s); } catch (e) {}" % json.dumps(lang)}, session=tab.s)
        tab.goto(URL + "/" + route)
        br.pump(2.2)
        return tab

    def integrations(tab):
        tab.ev("(() => { const b = Array.from(document.querySelectorAll('.setrail-i')).find(x => /integrations|интеграции/i.test(x.textContent || '')); if (b) b.click(); })()")
        br.pump(1.0)
        return tab.ev("""(() => { const labs = Array.from(document.querySelectorAll('.seclabel')).map(l => (l.textContent || '').trim());
          const lab = Array.from(document.querySelectorAll('.seclabel')).find(l => /^(apps|приложения)$/i.test((l.textContent || '').trim()) && !l.hidden);
          const out = []; let n = lab ? lab.nextElementSibling : null;
          while (n && !n.classList.contains('seclabel')) { out.push((n.innerText || '').replace(/\\s+/g, ' ').trim()); n = n.nextElementSibling; }
          return { labels: labs, block: out, rows: lab ? Array.from(lab.parentElement.querySelectorAll('.toklist .tokrow')).filter(r => r.compareDocumentPosition(lab) & 2).length : 0 }; })()""")

    # ── [5a] Settings, no app yet ────────────────────────────────────────────────────────────────────────────
    print("[5] Settings → Integrations → Apps")
    tab = page("#/panel/settings")
    v = integrations(tab)
    labs = [x.lower() for x in v["labels"]]
    check("[5] Settings → Integrations → Apps, between the access tokens and the webhooks: nothing yet, and the way to a code",
          "apps" in labs and labs.index("access tokens") < labs.index("apps") < labs.index("webhooks")
          and v["block"][:2] == ["Apps that can add nodes, and create, restart and delete CSQTT servers. The External API switch does not affect them.", "No app has access yet."]
          and "Code for the app" in v["block"][-1], v)
    tab.close()

    # ── [1]–[3] «Add node» → the sheet → a real pairing ──────────────────────────────────────────────────────
    print("\n[1] «Add node»")
    tab = page("#/nodes")
    tab.ev("(async () => { const m = await import('./js/sheets-crud.js'); m.openNodeCreate(); })()"); br.pump(0.9)
    line = tab.ev("(() => { const p = document.querySelector('.appcode-ask'); return p && !p.hidden ? (p.innerText || '').replace(/\\s+/g, ' ').trim() : ''; })()")
    tab.ev("(() => { const b = document.querySelector('.appcode-ask .linkbtn'); if (b) b.click(); })()"); br.pump(1.4)
    title = tab.ev("(document.querySelector('.sheet h2, .sheet h3, .sheet-title, .sheet .title') || {}).textContent || ''")
    check("[1] «Add node» has the line, and its link opens the sheet", line == "Setting up from the CSQTT app? Code for the app" and "Code for the app" in tab.ev(TEXT)[:40], (line, tab.ev(TEXT)[:80]))
    check("[1] …and opening it makes no node record", json.load(open(os.path.join(state, "nodes.json"))) == {})
    print("\n[2] the sheet")
    code = tab.ev(CODE)
    shape = tab.ev("""(() => { const ta = document.querySelector('.appcode-box textarea'), btn = document.querySelector('.appcode-box button'), img = document.querySelector('.appcode-qr .qrimg');
      if (!ta || !btn) return null;
      const tr = ta.getBoundingClientRect(), b = btn.getBoundingClientRect(), st = getComputedStyle(ta);
      return { cls: ta.className, wrap: ta.parentElement.className, qr: img ? Math.round(img.getBoundingClientRect().width) : 0, btn_text: (btn.innerText || '').trim(), btn_cls: btn.className,
               inside: b.right <= tr.right && b.bottom <= tr.bottom && b.top >= tr.top && b.left >= tr.left,
               clear: (tr.bottom - parseFloat(st.paddingBottom)) <= b.top + 1, fits: ta.scrollHeight <= ta.clientHeight + 4, readonly: ta.readOnly,
               foot: Array.from(document.querySelectorAll('.sheet .btn-dismiss')).map(x => (x.innerText || '').trim()) }; })()""")
    check("[2] a fresh code: swga1_…, as a QR and as text in the box every config link uses (.turncfg-tawrap, a read-only .turncfg-ta as tall as its text)",
          code.startswith("swga1_") and len(code) > 100 and shape and shape["cls"] == "turncfg-ta" and "turncfg-tawrap" in shape["wrap"] and shape["qr"] >= 200
          and shape["fits"] and shape["readonly"] and shape["foot"] == ["Close"], (code[:30], shape))
    check("[2] …the Copy control is a button with its word, inside the box and clear of the code",
          bool(shape) and shape["btn_text"] == "Copy" and "btn" in shape["btn_cls"].split() and shape["inside"] and shape["clear"], shape)
    cp = tab.ev("""(async () => { const got = []; const cb = { writeText: t => { got.push(t); return Promise.resolve(); } };
      try { Object.defineProperty(navigator, 'clipboard', { value: cb, configurable: true }); } catch (e) { navigator.clipboard.writeText = cb.writeText; }
      const ta = document.querySelector('.appcode-box textarea'), btn = document.querySelector('.appcode-box button');
      ta.click(); await new Promise(r => setTimeout(r, 120)); btn.click(); await new Promise(r => setTimeout(r, 120));
      return { n: got.length, click: got[0] === ta.value, button: got[1] === ta.value }; })()""")
    check("[2] a click on the code copies all of it, and so does the Copy button", cp == {"n": 2, "click": True, "button": True}, cp)
    two = "Scan it in the CSQTT app, or copy it there. Valid until " in tab.ev(TEXT) and "The app will be able to add nodes, and create, restart and delete CSQTT servers." in tab.ev(TEXT)
    check("[2] …and two lines say what to do with it, until when it is good, and what the app will be able to do", two and re.search(r"Valid until \d{1,2}:\d{2}", tab.ev(TEXT)), tab.ev(TEXT)[-260:])
    print("\n[3] it says when it worked")
    st, o = req("/api/app/v1/pair", {"code": code, "install": "install-000000000000sheet", "label": "Pixel 8"})
    TOK = (o.get("data") or {}).get("token") or ""
    br.pump(6.8)                                         # the page's own next poll
    t3 = tab.ev(TEXT)
    check("[3] a real pairing with the code on the screen: «App added: {label}», and the code is gone", st == 200 and "App added: Pixel 8" in t3 and tab.ev(CODE) == ""
          and not tab.ev("!!document.querySelector('.appcode-qr')"), (st, t3[:200]))
    tab.close()

    # ── [4] renewed at its time ──────────────────────────────────────────────────────────────────────────────
    print("\n[4] an open sheet never shows a dead code")
    tab = page("#/nodes")
    tab.ev("""(() => { const of = window.fetch.bind(window); window.__codes = []; let first = true;
      window.fetch = async (...a) => { const r = await of(...a); const u = String((a[0] && a[0].url) || a[0] || '');
        if (!/\\/api\\/integrations\\/app-code$/.test(u)) return r;
        const j = await r.clone().json(); window.__codes.push(j.data.code);
        if (first) { first = false; j.data.expires = Math.floor(Date.now() / 1000) + 3; }      // this one answer: a code with 3 s left
        return new Response(JSON.stringify(j), { status: r.status, headers: { 'Content-Type': 'application/json' } }); }; })()""")
    tab.ev("(async () => { const m = await import('./js/sheets-crud.js'); m.openNodeCreate(); })()"); br.pump(0.8)
    tab.ev("(() => { const b = document.querySelector('.appcode-ask .linkbtn'); if (b) b.click(); })()"); br.pump(1.3)
    c1 = tab.ev(CODE)
    br.pump(5.5)
    c2, n2 = tab.ev(CODE), tab.ev("window.__codes.length")
    br.pump(6.5)
    n3, c3 = tab.ev("window.__codes.length"), tab.ev(CODE)
    check("[4] at the code's time the sheet asks for the next one, once, and shows it", bool(c1) and bool(c2) and c1 != c2 and n2 == 2 and n3 == 2 and c3 == c2
          and c2 == tab.ev("window.__codes[1]"), (n2, n3, c1[:24], c2[:24]))
    tab.close()
    tab = page("#/nodes")
    tab.ev("""(() => { const of = window.fetch.bind(window); window.__asks = 0;
      window.fetch = async (...a) => { const u = String((a[0] && a[0].url) || a[0] || '');
        if (/\\/api\\/integrations\\/app-code$/.test(u) && ++window.__asks === 1) throw new TypeError('Failed to fetch');   // the first ask: no network
        return of(...a); }; })()""")
    tab.ev("(async () => { const m = await import('./js/sheets-crud.js'); m.openNodeCreate(); })()"); br.pump(0.8)
    tab.ev("(() => { const b = document.querySelector('.appcode-ask .linkbtn'); if (b) b.click(); })()"); br.pump(1.3)
    f1, fc1 = tab.ev(TEXT), tab.ev(CODE)
    br.pump(10.6)
    fc2, fn2 = tab.ev(CODE), tab.ev("window.__asks")
    check("[4] an ask that fails (the network gone) says so, and the sheet asks again by itself: then a fresh code",
          "Request failed." in f1 and "generating" not in f1 and fc1 == "" and fc2.startswith("swga1_") and fn2 == 2, (f1[:160], fc1[:20], fc2[:20], fn2))
    tab.close()

    # ── [5b] the list, and a revoke ──────────────────────────────────────────────────────────────────────────
    print("\n[5] …with apps")
    c_b = req("/api/integrations/app-code", {})[1]["data"]["code"]
    req("/api/app/v1/pair", {"code": c_b, "install": "install-00000000000second", "label": "the second phone"})
    st_n, o_n = req("/api/app/v1/nodes", {"name": "box1", "vps": "vps-00000001"}, TOK)
    tab = page("#/panel/settings")
    v = integrations(tab)
    check("[5] the paired apps, each with its name, when it was added and «Revoke»", len(v["block"]) >= 2 and "Pixel 8 added " in v["block"][1] and "the second phone added " in v["block"][1]
          and v["block"][1].count("Revoke") == 2 and "No app has access yet." not in " ".join(v["block"]), v)
    tab.ev("(() => { const r = Array.from(document.querySelectorAll('.tokrow')).find(x => /Pixel 8/.test(x.textContent || '')); if (r) r.querySelector('.btn-danger').click(); })()"); br.pump(0.8)
    ask = tab.ev(TEXT)
    still = req("/api/app/v1/nodes/x", None, TOK)[0]
    tab.ev("(() => { const b = Array.from(document.querySelectorAll('.sheet .btn-danger, .sheet .btn-primary')).find(x => /^revoke$/i.test((x.innerText || '').trim())); if (b) b.click(); })()"); br.pump(1.6)
    v2 = integrations(tab)
    check("[5] «Revoke» asks first, then the app is gone from the list and its token is refused",
          "Revoke Pixel 8? The app loses access to this panel at once. What it created stays." in ask and still == 404
          and "Pixel 8" not in " ".join(v2["block"]) and "the second phone" in " ".join(v2["block"]) and req("/api/app/v1/nodes/x", None, TOK)[0] == 401, (ask[:160], still, v2["block"]))
    tab.close()

    # ── [6] the activity row ─────────────────────────────────────────────────────────────────────────────────
    print("\n[6] activity")
    tab = page("#/activity"); br.pump(0.8)
    rows = tab.ev("Array.from(document.querySelectorAll('.act-row')).map(r => (r.innerText || '').replace(/\\s+/g, ' ').trim())")
    check("[6] an activity row of something the app did names the app", st_n == 200 and any("Enrolled node box1 via the app Pixel 8" in r for r in rows)
          and not any("Added app" in r and "via the app" in r for r in rows), rows[:5])
    tab.close()

    # ── [7] the words ────────────────────────────────────────────────────────────────────────────────────────
    print("\n[7] the words")
    ru = open(os.path.join(WEB, "js", "lang", "ru.js"), encoding="utf-8").read()
    EN = ["Setting up from the CSQTT app?", "Code for the app", "Scan it in the CSQTT app, or copy it there.", "Valid until {v1}, once.",
          "The app will be able to add nodes, and create, restart and delete CSQTT servers.",
          "Apps that can add nodes, and create, restart and delete CSQTT servers. The External API switch does not affect them.", "No app has access yet.", "Revoke access",
          "Revoke *{label}*? The app loses access to this panel at once. What it created stays.", "App added: {v1}", "added {v1}", "via the app {v1}", "Code copied",
          "Added app", "Revoked app access", "Apps"]
    got = {}
    for e in EN:
        m = re.search(r'^\s*"' + re.escape(e) + r'":\s*\n?\s*"([^"\n]+)",?\s*$', ru, re.M)
        got[e] = m.group(1) if m else None
    check("[7] every string has its Russian", all(v and re.search("[а-яё]", v) for v in got.values()), [k for k, v in got.items() if not v])
    words = " ".join(v or "" for v in got.values()).lower()
    check("[7] …none says «подключ…», none calls the access a token", "подключ" not in words and "токен" not in words and "token" not in " ".join(EN).lower(), words[:300])
finally:
    if br is not None:
        br.close()
    panel.terminate()
    try:
        panel.wait(5)
    except Exception:
        panel.kill()
    if "Traceback" in open(lg.name).read():
        print("PANEL LOG:\n" + open(lg.name).read()[-2000:]); FAILS.append("the panel logged a traceback")
    shutil.rmtree(TMP, ignore_errors=True)

print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d\n  " % len(FAILS) + "\n  ".join(FAILS)))
sys.exit(1 if FAILS else 0)
