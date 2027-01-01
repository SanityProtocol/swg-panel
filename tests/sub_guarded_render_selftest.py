#!/usr/bin/env python3
"""The subscription page of a csqtt 2.6 server with BOTH protections on (1.8.14 csqtt-leftovers): the real sub.js, served by the
real swg-sub over the panel's own catalog, in a real browser.

Fixture — one node, three csqtt 2.6.0 servers: csqtt1 both protections on, csqtt2 the DTLS check alone, csqtt3 «DTLS only» alone;
Anna's phone is on csqtt1, Boris's on csqtt2, Cara's on csqtt3. An app without the check is refused only while both are on (run on
2.6.0: docs/CSQTT-LEFTOVERS-1814-PLAN.md §0, local), so only Anna's page narrows its apps.

  [1] csqtt1: Android hands out our CSQTT app alone, Windows and Linux csq-socks alone, iPhone VK TURN Proxy (the operator's word)
  [2] csqtt1 on macOS: no app gets in — the card stays, with the server's name and a sentence naming macOS where the QR would be,
      no download row and no Start; the operator's «Not offered» on macOS still hides it. Android with our app's release unknown
      to the panel is not that: the card keeps its link
  [3] csqtt1 on an iPhone: the card is an ordinary one, with no word of the protection (the operator, 2026-12-22: «No note»)
  [4] csqtt2 and csqtt3 (one protection): every app of the line, as before — Rawline on macOS, FOCSQ in Android's list
  [5] an operator default (Rawline on Windows) and a visitor's own pick that the server doesn't answer give way to one it does
  [6] both languages; the console is clean
  [7] csqtt 2.6.1 that takes only new apps, or binds: our CSQTT app alone on Android, csq-socks alone on Windows and Linux, and
      the sentence of [2] where there is none (iPhone); the same setting left in a 2.6.0 server's store narrows nothing

Run: python3 tests/sub_guarded_render_selftest.py    (0 = pass; SUB_SHOTS=<dir> keeps screenshots)
     --perturb <name>  plants one regression and expects RED on its section (PLANTS)
"""
import base64, hashlib, importlib.machinery, importlib.util, json, os, secrets, shutil, socket, subprocess, sys, tempfile, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from cdp_pipe import Browser, Tab   # noqa: E402

PLANTS = {   # name: (section, file, anchor, replacement)
    "gate": ("[1]", "sub.js", 'if (forkId === "csqtt" && guard && !cl.csqtt_guarded) return null;', ""),
    "iphone": ("[1]", "swg-panel-server", '"csqtt_lines": ["2.1", "2.5"],  "csqtt_guarded": True, "scheme": "vkturnproxy://"', '"csqtt_lines": ["2.1", "2.5"],  "scheme": "vkturnproxy://"'),
    "noapp": ("[2]", "sub.js", "if (noApp && !(cqg && turnGetApp(cqf, cq.version, false, cq.line))) return;", "if (noApp) return;"),
    "none": ("[2]", "sub.js", "if (noApp && !(cqg && turnGetApp(cqf, cq.version, false, cq.line))) return;", "if (noApp && !cqg) return;"),
    "unresolved": ("[2]", "sub.js", "noApp: noApp && !turnGuardApp(cq.line, cqg)", "noApp: noApp"),
    "word": ("[7]", "sub.js", 'if (forkId === "csqtt" && guard === "word" && !cl.csqtt_word) return null;', ""),
    "wordios": ("[7]", "sub.js", '(guard !== "word" || cs[id].csqtt_word) && ', ""),
    "wordsocks": ("[7]", "swg-panel-server", '"csqtt_guarded": True, "csqtt_word": True, "scheme": "csqtt://", "qr": False, "platforms": {\n                       "linux"', '"csqtt_guarded": True, "scheme": "csqtt://", "qr": False, "platforms": {\n                       "linux"'),
    "wordver": ("[7]", "swg-sub", ">= (2, 6, 1)", ">= (2, 6, 0)"),
    "wordbind": ("[7]", "swg-sub", ' for k in ("strict_apps", "bind_devices"))', ' for k in ("strict_apps", "strict_apps"))'),
    "either": ("[4]", "swg-sub", 'x["store"].get("ice_lock") is True and x["store"].get("dtls_only") is True', 'x["store"].get("ice_lock") is True or x["store"].get("dtls_only") is True'),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append(name)


D = tempfile.mkdtemp(prefix="subguard-")
WEB, FILES = ROOT, {f: os.path.join(ROOT, f) for f in ("swg-panel-server", "swg-sub")}
if MODE:
    _sec, _f, _old, _new = PLANTS[MODE]
    _src = open(os.path.join(ROOT, _f), encoding="utf-8").read()
    if _src.count(_old) != 1:
        print("PERTURB FAILED — anchor for %s matched %d times" % (MODE, _src.count(_old))); sys.exit(1)
    if _f in FILES:
        FILES[_f] = os.path.join(D, _f)
        open(FILES[_f], "w", encoding="utf-8").write(_src.replace(_old, _new))
    else:
        WEB = os.path.join(D, "web"); os.makedirs(WEB)
        for it in os.listdir(ROOT):
            p = os.path.join(ROOT, it)
            if os.path.isdir(p) and it in ("js", "m", "vendor", "fonts", "img", "icons"):
                shutil.copytree(p, os.path.join(WEB, it))
            elif os.path.isfile(p) and it.endswith((".html", ".js", ".css", ".svg", ".png", ".ico", ".json", ".woff2")):
                shutil.copy(p, os.path.join(WEB, it))
        open(os.path.join(WEB, _f), "w", encoding="utf-8").write(_src.replace(_old, _new))

ld = importlib.machinery.SourceFileLoader("swgpanel_subguard", FILES["swg-panel-server"])
P = importlib.util.module_from_spec(importlib.util.spec_from_loader("swgpanel_subguard", ld))
P.__dict__["__file__"] = os.path.join(ROOT, "swg-panel-server")
try:
    ld.exec_module(P)
except SystemExit:
    pass
APK = "https://github.com/SanityProtocol/csqtt/releases/download/v2.6.0/CSQTT-2.6.0-universal.apk"
UNRESOLVED = json.loads(json.dumps(P.turn_catalog_view(pins=True)))   # a panel that can't reach GitHub: no release of our app known
P._RELEASE_INFO[("amurcanov", "csqtt", "")] = {"tag": "v2.6.0", "page": "https://github.com/SanityProtocol/csqtt/releases/tag/v2.6.0",
                                               "assets": [{"name": "CSQTT-2.6.0-universal.apk", "url": APK}]}
P._PLATFORM_ASSET[("amurcanov", "csqtt", "android")] = APK
catalog = P.turn_catalog_view(pins=True)

for d in ("subs/blobs", "stats"):
    os.makedirs(os.path.join(D, d))


def J(rel, obj):
    with open(os.path.join(D, rel), "w") as f:
        json.dump(obj, f)


def serve(defaults, cat=None):
    J("subs/serve.json", {"enabled": True, "turn_enabled": True, "turn_catalog": cat or catalog, "wg_catalog": P.wg_catalog_view(),
                          "turn_client_default": defaults, "languages": {"enabled": ["en", "ru"], "default": "en"}})


J("fleet.json", {"roster_path": D + "/users.json", "nodes_path": D + "/nodes.json", "stats_dir": D + "/stats", "sub_dir": D + "/subs"})
serve({})
VK = ["https://vk.ru/call/join/AAAAbbbbCCCCddddEEEEffffGGGGhhhh1234567890"]
WHO = {"u1": ("Anna", "p1", "csqtt1"), "u2": ("Boris", "p2", "csqtt2"), "u3": ("Cara", "p3", "csqtt3"), "u4": ("Dina", "p4", "csqtt4"),
       "u5": ("Egor", "p5", "csqtt5"), "u6": ("Fay", "p6", "csqtt6")}
J("users.json", {"users": {u: {"name": n, "vk_links": VK} for u, (n, _p, _i) in WHO.items()},
                 "peers": {p: {"id": p, "user_id": u, "title": "phone", "csqtt_password": "pw" + p,
                               "targets": [{"node": "n1", "iface": i, "type": "csqtt"}]} for u, (_n, p, i) in WHO.items()}})
J("nodes.json", {"n1": {"name": "q-node", "endpoint_host": "203.0.113.7",
                        "csqtt": {"csqtt%d" % i: {"listen": "0.0.0.0:5600%d" % i, "line": "2.5"} for i in range(1, 7)}}})
J("stats/stats-n1.json", {"interfaces": {}, "csqtt": [
    {"iface": "csqtt%d" % i, "fork": "csqtt", "version": v, "line": "2.5", "store": dict({"ice_lock": a, "dtls_only": b}, **own)}
    for i, a, b, v, own in ((1, True, True, "2.6.0", {}), (2, True, False, "2.6.0", {}), (3, False, True, "2.6.0", {}), (4, False, False, "2.6.1", {"strict_apps": True}),
                            (5, True, True, "2.6.1", {"bind_devices": True}), (6, False, False, "2.6.0", {"strict_apps": True}))]})
SEAL = r"""
const [k, pt] = process.argv.slice(1);
const key = await crypto.subtle.importKey('raw', Buffer.from(k, 'hex'), {name: 'AES-GCM'}, false, ['encrypt']);
const iv = crypto.getRandomValues(new Uint8Array(12));
const ct = new Uint8Array(await crypto.subtle.encrypt({name: 'AES-GCM', iv}, key, new TextEncoder().encode(pt)));
const all = new Uint8Array(12 + ct.length); all.set(iv); all.set(ct, 12);
console.log(Buffer.from(all).toString('base64'));
"""
b64 = lambda n: base64.b64encode(os.urandom(n)).decode()
links, users_sub = {}, {}
for uid, (_n, pid, _i) in WHO.items():
    key, token = os.urandom(32), secrets.token_urlsafe(24)
    sec = subprocess.run(["node", "--input-type=module", "-e", SEAL, key.hex(), json.dumps({"k": b64(32), "p": b64(32)})],
                         capture_output=True, text=True, timeout=60).stdout.strip()
    users_sub[uid] = {"enabled": True, "token_sha": hashlib.sha256(token.encode()).hexdigest()}
    J("subs/blobs/%s.json" % uid, {pid: {"sec": sec}})
    links[uid] = "%s#%s" % (token, base64.urlsafe_b64encode(key).decode().rstrip("="))
J("subs/users.json", users_sub)

sk = socket.socket(); sk.bind(("127.0.0.1", 0)); PORT = sk.getsockname()[1]; sk.close()
srv = subprocess.Popen([sys.executable, FILES["swg-sub"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       env=dict(os.environ, SWG_SUB_FLEET=D + "/fleet.json", SWG_SUB_WEB=WEB, SWG_SUB_HOST="127.0.0.1",
                                SWG_SUB_PORT=str(PORT), SWG_SUB_TLS_DIR=D + "/no-tls"))
ORIGIN = "http://127.0.0.1:%d" % PORT
SHOTS = os.environ.get("SUB_SHOTS") or ""
READ = r"""(() => {
  const vis = e => !!e && getComputedStyle(e).visibility !== "hidden" && getComputedStyle(e).display !== "none";
  const txt = (e, s) => { const x = e.querySelector(s); return x ? x.textContent : ""; };
  const st = document.getElementById("state");         // "Loading…" with its spinner is not an answer yet
  return { state: st && !st.hidden && !st.querySelector(".spin") ? st.textContent : "", cells: [...document.querySelectorAll("section.ppage[data-mode=turn]")].flatMap(pg =>
    [...pg.querySelectorAll(".scell")].map(c => ({ tag: txt(c, ".scell-tag"), role: txt(c, ".scell-role-if"), get: txt(c, ".scell-getapp"),
      note: txt(c, ".scell-appnote"), label: vis(pg.querySelector(".pbtn-start-lbl")), fail: txt(c, ".cfg-fail"), qr: !!c.querySelector(".qrbox img, pre.cfgtext"), start: vis(pg.querySelector(".pbtn-start")) }))) };
})()"""
br = None
try:
    for _ in range(100):
        try:
            urllib.request.urlopen(ORIGIN + "/healthz", timeout=1); break
        except Exception:
            time.sleep(0.1)
    br = Browser()
    BAD = []

    def page(uid, os_, lang="en", pick=None, size=(390, 844), shot=""):
        tab = Tab(br)
        br.send("Emulation.setDeviceMetricsOverride", {"width": size[0], "height": size[1], "deviceScaleFactor": 2, "mobile": size[0] < 500}, session=tab.s)
        tab.goto(ORIGIN + "/healthz")
        for _ in range(50):
            if tab.ev("location.href").startswith(ORIGIN):
                break
            time.sleep(0.1)
        seed = dict({"swgsub-os": os_, "swgsub-lang": lang, "swgsub-apphint": "1"}, **({"swgsub-app:csqtt@2.5:" + os_: pick} if pick else {}))
        tab.ev("localStorage.clear(); " + "; ".join("localStorage.setItem(%s, %s)" % (json.dumps(k), json.dumps(v)) for k, v in seed.items()) + "; true")
        tab.goto(ORIGIN + "/" + links[uid])
        out, end = None, time.time() + 30
        while time.time() < end:
            try:
                out = tab.ev(READ)
            except Exception:
                out = None
            if out and (out["state"].strip() or (out["cells"] and all(c["qr"] or c["fail"] for c in out["cells"]))):
                time.sleep(0.5); out = tab.ev(READ); break
            time.sleep(0.2)
        # the visitor's app list, where there is a choice
        lst = tab.ev(r"""(() => { const t = document.querySelector("section.ppage[data-mode=turn] .scell-tag-pick"); if (!t) return []; t.click();
          const r = [...document.querySelectorAll(".cp-overlay .cp-row, .cp-overlay [role=option], .cp-overlay button")].map(x => x.textContent); return r; })()""") if not shot else []
        if shot and SHOTS:
            open(os.path.join(SHOTS, shot + ".png"), "wb").write(base64.b64decode(br.send("Page.captureScreenshot", {"format": "png"}, session=tab.s)["data"]))
        for e in tab.mine("Runtime.exceptionThrown"):
            BAD.append(json.dumps(e.get("params", {}).get("exceptionDetails", {}))[:200])
        for e in tab.mine("Runtime.consoleAPICalled"):
            if e.get("params", {}).get("type") == "error":
                BAD.append(json.dumps(e.get("params", {}).get("args", []))[:200])
        tab.close()
        return ((out or {}).get("cells") or []), " | ".join(lst or [])

    print("[1] a protected server hands out only the apps it answers")
    for os_, app in (("android", "CSQTT"), ("windows", "csq-socks"), ("linux", "csq-socks"), ("ios", "VK TURN Proxy")):
        cs, lst = page("u1", os_)
        others = [a for a in ("Rawline", "FOCSQ", "La Lune", "MCRF") if a in lst or any(a in c["tag"] for c in cs)]
        check("[1] %s: %s, and no app the server refuses" % (os_, app), len(cs) == 1 and app in cs[0]["tag"] and cs[0]["role"] == "CSQTT 2.6"
              and cs[0]["qr"] and not others, (cs, lst))

    print("[2] macOS: the card stays and says why")
    for lang, word in (("en", "no app for macOS"), ("ru", "для macOS")):
        cs, _l = page("u1", "macos", lang, size=(1280, 800))
        check("[2] macOS/%s: one card, the sentence, no QR, no download, no Start" % lang, len(cs) == 1 and word in cs[0]["fail"] and cs[0]["role"] == "CSQTT 2.6"
              and not cs[0]["qr"] and not cs[0]["get"] and not cs[0]["start"] and not cs[0]["label"], cs)
    serve({"csqtt@2.5": {"macos": "none"}})
    cs, _l = page("u1", "macos")
    check("[2] «Not offered» on macOS still hides the card", not cs, cs)
    serve({})

    serve({}, UNRESOLVED)
    cs, _l = page("u1", "android")
    check("[2] Android, the app's release unknown to the panel: the card keeps its link and does not say there is no app", len(cs) == 1 and cs[0]["qr"]
          and not cs[0]["fail"] and "CSQTT" in cs[0]["tag"], cs)
    cs, _l = page("u1", "macos")
    check("[2] …and macOS still says it", len(cs) == 1 and "no app for macOS" in cs[0]["fail"], cs)
    serve({})

    print("[3] the iPhone card")
    cs, _l = page("u1", "ios"); c2, _l = page("u2", "ios")
    same = lambda c: {k: c[k] for k in ("tag", "role", "get", "note", "fail", "qr", "start")}
    check("[3] iPhone: the same card as on a server with one protection, no note", len(cs) == len(c2) == 1 and same(cs[0]) == same(c2[0]) and not cs[0]["note"], (cs, c2))

    print("[7] only new apps, or binding")
    for uid in ("u4", "u5"):
        cs, lst = page(uid, "android"); ios, _l = page(uid, "ios")
        others = [a for a in ("Rawline", "FOCSQ", "La Lune", "MCRF") if a in lst or any(a in c["tag"] for c in cs)]
        check("[7] %s: our app alone on Android" % WHO[uid][2], len(cs) == 1 and "CSQTT" in cs[0]["tag"] and cs[0]["qr"] and not others, (cs, lst))
        check("[7] %s: iPhone says there is no app" % WHO[uid][2], len(ios) == 1 and "no app for" in ios[0]["fail"] and not ios[0]["qr"], ios)
        for os_ in ("windows", "linux"):
            cs, lst = page(uid, os_)
            check("[7] %s: csq-socks alone on %s" % (WHO[uid][2], os_), len(cs) == 1 and "csq-socks" in cs[0]["tag"] and not cs[0]["fail"]
                  and not [a for a in ("Rawline", "FOCSQ", "La Lune", "MCRF") if a in lst], (cs, lst))
    cs, lst = page("u6", "android")
    check("[7] csqtt6 went back to 2.6.0, which holds neither: every app, as before", len(cs) == 1 and "FOCSQ" in lst, (cs, lst))

    print("[4] one protection narrows nothing")
    for uid in ("u2", "u3"):
        cs, lst = page(uid, "android"); mac, _l = page(uid, "macos")
        check("[4] %s: Android's list has the other apps, macOS its Rawline" % WHO[uid][2], len(cs) == 1 and "FOCSQ" in lst and "La Lune" in lst
              and len(mac) == 1 and "Rawline" in mac[0]["tag"] and mac[0]["qr"], (cs, lst, mac))

    print("[5] a default or a pick the server doesn't answer")
    serve({"csqtt@2.5": {"windows": "rawline"}, "csqtt": {"windows": "lalune"}})
    cs, _l = page("u1", "windows"); c2, _l = page("u2", "windows")
    check("[5] the operator's Rawline: csq-socks on the protected server, Rawline on the other", len(cs) == 1 and "csq-socks" in cs[0]["tag"]
          and len(c2) == 1 and "Rawline" in c2[0]["tag"], (cs, c2))
    serve({})
    cs, _l = page("u1", "android", pick="focsq"); c2, _l = page("u2", "android", pick="focsq")
    check("[5] the visitor's FOCSQ: the CSQTT app on the protected server, FOCSQ on the other", len(cs) == 1 and "FOCSQ" not in cs[0]["tag"]
          and len(c2) == 1 and "FOCSQ" in c2[0]["tag"], (cs, c2))
    check("[6] the console is clean on every render", not BAD, BAD[:3])
    if SHOTS:
        page("u1", "ios", "ru", shot="page-iphone"); page("u1", "macos", "ru", size=(1280, 800), shot="page-macos")
        page("u1", "android", "ru", shot="page-android"); page("u1", "ios", "en", shot="page-iphone-en")
finally:
    if br:
        br.close() if hasattr(br, "close") else None
    srv.kill()
    shutil.rmtree(D, ignore_errors=True)
if MODE:
    hit = [f for f in FAILS if f.startswith(PLANTS[MODE][0])]
    print("\nPERTURB %s (%s)" % ("OK" if hit else "FAILED", MODE)); sys.exit(0 if hit else 1)
print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d" % len(FAILS)))
sys.exit(1 if FAILS else 0)
