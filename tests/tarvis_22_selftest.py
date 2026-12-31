#!/usr/bin/env python3
"""Self-test — TARVIS 22 on the panel (1.8.12 item 30, card tarvis-22).

Ivan4537's WDTT-Plus app is shown as «TARVIS» since its v21 (the repository, the package and the fork id `wdttplus` are
unchanged). Its servers run our builds of the v22 server (22-1, 22-2); from v22 the app starts in VK Teams mode, where a link's VK
hashes are ignored, so its links no longer warn about a missing VK call link — but only for the app release handed out:
a server still on 20-1 hands out the v20 app (its sub page pins the server's own release).

  [1] catalog  the client's and the server's shown name is TARVIS; the id, owner and repository are kept; WDTT_BUILDS
               names 22-2 first and keeps 22-1 and 20-1 as the rollback targets; KEYLESS_SHARE_BUILDS lists 22-1; a 22-1
               server's app pin is the v22 release
  [2] release  upstream publishes windows-vNN.0.0 beside vNN at the same commit date; the Android lookup, with the
               catalog's tag_re, takes vNN and its universal APK even when the Windows release is listed first
  [3] encoder  (node) the TARVIS link: app, label and hint; vkOptional for the TARVIS client by the release of the app
               handed out (v18/v20/18-2/20-1 → none; v22/22-1/v23 or no version = the latest → yes), the fact
               vkMissing kept; MCRF on the same encoder never; with a hash, the hashes stay in the link
  [4] screens  the device card passes a running TARVIS server's build (its sub page pins that release), and only to the
               fork's own app — TARVIS handed out on a qWDTT server reads no version, as on its sub page (review F5);
               ru.js carries the renamed strings and not the old ones

Run: python3 tests/tarvis_22_selftest.py   (0 = pass)
     --perturb <name>  plants one regression and expects RED in its section(s):
                       oldname / nobuild [1] · notagre [2] · dotted / mcrfopt [3] · cardfork / ownbuild [4]
"""
import importlib.machinery, importlib.util, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SERVER = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")

PLANTS = {   # name: (file, section(s), anchor, replacement)
    "oldname": ("p", "[1]", '"wdttplus":    {"name": "TARVIS",', '"wdttplus":    {"name": "WDTT-Plus",'),
    "nobuild": ("p", "[1]", '("22-3",     "wdtt-wdttplus-22-3"),      ', ''),
    "notagre": ("p", "[2]", '"autostart": True, "tag_re": r"^v\\d+$", "package": "com.wdtt.plus"},', '"autostart": True, "package": "com.wdtt.plus"},'),
    "dotted": ("t", "[3]", 'var tv = /^(?:windows-)?v?(\\d+)/.exec(String(w.version || "").trim());',
               'var tv = /^(?:windows-)?v?(\\d+)\\.(\\d+)/.exec(String(w.version || "").trim());'),   # qWDTT's parse: a TARVIS version has no dot
    "mcrfopt": ("t", "[3]", 'vkOptional: cid === "wdttplus" && (!tv || +tv[1] >= 22), enc: enc,', 'vkOptional: (!tv || +tv[1] >= 22), enc: enc,'),
    "cardfork": ("u", "[4]", '    version: (rb.fork === "qwdtt" || rb.fork === "wdttplus") ? (rb.version || "") : "",',
                 '    version: rb.fork === "qwdtt" ? (rb.version || "") : "",'),
    "ownbuild": ("u", "[4]", 'const wv = appOwnsBuild(cl, fork, os || "android") ? w : { ...w, version: "" };', 'const wv = w;'),
}
MODE = ""
if "--perturb" in sys.argv:
    MODE = sys.argv[sys.argv.index("--perturb") + 1]
    assert MODE in PLANTS, "unknown plant " + MODE

SECTION = [""]
FAILS = []
def section(s):
    SECTION[0] = s; print(s, flush=True)
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))

TMP = tempfile.mkdtemp(prefix="tarvis-22-")
FILES = {"p": SERVER, "t": os.path.join(ROOT, "turn-artifacts.js"), "u": os.path.join(ROOT, "js", "peer-ui.js"),
         "r": os.path.join(ROOT, "js", "lang", "ru.js")}
def planted(which):
    path = FILES[which]
    src = open(path, encoding="utf-8").read()
    if MODE and PLANTS[MODE][0] == which:
        old, new = PLANTS[MODE][2], PLANTS[MODE][3]
        assert src.count(old) == 1, "plant anchor for %s matched %d times — this run would measure nothing" % (MODE, src.count(old))
        src = src.replace(old, new)
    p = os.path.join(TMP, which + "-" + os.path.basename(path))
    open(p, "w", encoding="utf-8").write(src)
    return p, src
def load(path, name):
    os.environ["SWG_NO_REEXEC"] = "1"
    ld = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    try:
        ld.exec_module(m)
    except SystemExit:
        pass
    return m

SERVER_P, _ = planted("p")
TA_P, _ = planted("t")
_, PEERUI = planted("u")
_, RU = planted("r")
P = load(SERVER_P, "swgpanel_tarvis")

try:
    section("[1] catalog")
    cl = P.TURN_CLIENTS.get("wdttplus") or {}
    sv = P.TURN_SERVERS.get("wdttplus") or {}
    check("the app is shown as TARVIS, by Ivan4537, on the same encoder", (cl.get("name"), cl.get("author"), cl.get("encoder"))
          == ("TARVIS", "Ivan4537", "wdttplus"), (cl.get("name"), cl.get("author"), cl.get("encoder")))
    check("…and so is the server; its label, owner and repository are kept (the GitHub repository was not renamed)",
          (sv.get("product"), sv.get("label"), sv.get("owner")) == ("TARVIS", "Ivan4537", "Ivan4537/WDTT-Plus")
          and ((cl.get("platforms") or {}).get("android") or {}).get("github") == "https://github.com/Ivan4537/WDTT-Plus/releases",
          (sv.get("product"), sv.get("label"), sv.get("owner")))
    b = P.WDTT_BUILDS.get("wdttplus") or []
    check("WDTT_BUILDS: 22-3 first (22-2 + networks.json, card 16), then 22-2, 22-1 and 20-1 as the rollback targets",
          b[:4] == [("22-3", "wdtt-wdttplus-22-3"), ("22-2", "wdtt-wdttplus-22-2"), ("22-1", "wdtt-wdttplus-22-1"), ("20-1", "wdtt-wdttplus-20-1")], b[:4])
    check("KEYLESS_SHARE_BUILDS lists 22-1 for the WireGuard side", "22-1" in ((P.KEYLESS_SHARE_BUILDS.get("wdttplus") or {}).get("wg") or ()),
          P.KEYLESS_SHARE_BUILDS.get("wdttplus"))
    check("a 22-1 server's app pin names the v22 release", "v22" in P._pin_tags("22-1"), P._pin_tags("22-1"))

    section("[2] release")
    rels = [{"tag_name": "windows-v22.0.0", "published_at": "2026-12-06T21:35:56Z", "html_url": "w",
             "assets": [{"name": "TARVIS-Windows-v22.0.0.zip", "browser_download_url": "https://x/w.zip"}]},
            {"tag_name": "v22", "published_at": "2026-12-06T21:36:06Z", "html_url": "a",
             "assets": [{"name": "TARVIS-v22-arm64-v8a-release.apk", "browser_download_url": "https://x/arm64.apk"},
                        {"name": "TARVIS-v22-universal-release.apk", "browser_download_url": "https://x/universal.apk"},
                        {"name": "TARVIS-server-v22-installer-0.22.0-linux-amd64.tar.gz", "browser_download_url": "https://x/srv.tgz"}]},
            {"tag_name": "windows-v21.0.0", "assets": []}, {"tag_name": "v21", "assets": []}]
    asked = []
    def fake_api(path):
        asked.append(path)
        m = re.search(r"per_page=(\d+)", path)
        return rels[:int(m.group(1)) if m else 30]
    P._gh_api = fake_api
    P._GH_COMMIT_CACHE.clear()
    andr = (cl.get("platforms") or {}).get("android") or {}
    rel = P._gh_latest_release("Ivan4537", "WDTT-Plus", andr.get("tag_re"))
    check("the Windows release listed first: the Android lookup still takes v22", (rel or {}).get("tag") == "v22", (rel, asked))
    assets = [{"name": a["name"], "url": a["url"]} for a in ((rel or {}).get("assets") or [])]
    check("…and its universal APK is the Android button", P._match_os_asset(assets, "android") == "https://x/universal.apk",
          P._match_os_asset(assets, "android"))
    tr = andr.get("tag_re") or ""
    check("the Android tag_re takes vNN, never a Windows tag", bool(tr) and all(bool(re.search(tr, t)) == want for t, want in
          (("v22", True), ("v20", True), ("v123", True), ("windows-v22.0.0", False), ("v22.0.0", False), ("windows-v22", False))), tr)

    section("[3] encoder")
    JS = r"""
global.window = global; require(process.argv[1]); const T = global.SWGTurn;
const w = { password: "p&w", endpoint_host: "1.2.3.4", dtls_port: 56000, wg_port: 56001, vk_links: ["https://vk.ru/call/join/h1"], name: "n" };
const nohash = { ...w, vk_links: [] };
const a = T.wdttArtifact(nohash, "wdttplus", "wdttplus");
const vers = ["v20", "20-1", "v18", "18-2", "15", "v22", "22-1", "v23", "23-2", "", "  "];
console.log(JSON.stringify({ app: a.app, label: a.label, hint: a.hint,
  latest: [a.vkMissing, !!a.vkOptional],
  ver: vers.map(v => !!T.wdttArtifact({ ...nohash, version: v }, "wdttplus", "wdttplus").vkOptional),
  miss: vers.map(v => T.wdttArtifact({ ...nohash, version: v }, "wdttplus", "wdttplus").vkMissing),
  mcrf: vers.map(v => !!T.wdttArtifact({ ...nohash, version: v }, "wdttplus", "mcrf").vkOptional),
  nocid: !!T.wdttArtifact(nohash, "wdttplus").vkOptional,
  withHash: T.wdttArtifact({ ...w, version: "22-1" }, "wdttplus", "wdttplus"),
  q: [!!T.wdttArtifact({ ...nohash, version: "1.4.4-2" }, "qwdtt", "qwdtt").vkOptional, !!T.wdttArtifact({ ...nohash, version: "1.5.1-1" }, "qwdtt", "qwdtt").vkOptional] }));
"""
    pr = subprocess.run(["node", "-e", JS, TA_P], capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(pr.stdout.strip().splitlines()[-1])
    except Exception:
        o = {}
    check("node ran the encoder", bool(o), pr.stderr[-300:])
    if o:
        check("the TARVIS link names TARVIS (app, label, hint)", (o["app"], o["label"], o["hint"]) == ("TARVIS",
              "WDTT via TARVIS (wdtt://connect)", "Scan the QR or open the wdtt:// link in TARVIS."), (o["app"], o["label"], o["hint"]))
        check("no hash, the latest app (no version): TARVIS is told it needs none (vkOptional), the fact itself kept (vkMissing)",
              o["latest"] == [True, True], o["latest"])
        check("…by the release handed out: v18 / v20 / 18-2 / 20-1 / 15 need a hash; v22 / 22-1 / v23 / 23-2 / none do not",
              o["ver"] == [False] * 5 + [True] * 6, o["ver"])
        check("…vkMissing stays the plain fact at every version", o["miss"] == [True] * 11, o["miss"])
        check("MCRF, on the same encoder, keeps its warning at every version", o["mcrf"] == [False] * 11, o["mcrf"])
        check("…and a caller that names no client gets no vkOptional", o["nocid"] is False, o["nocid"])
        wh = o["withHash"]
        check("with a hash: nothing missing, the hashes stay in the link, the link unchanged in form",
              wh["vkMissing"] is False and wh["text"] == "wdtt://connect?v=1&host=1.2.3.4&dtls=56000&wg=56001&local=9000&password=p%26w&hashes=h1&name=n",
              wh.get("text"))
        check("qWDTT's own rule unchanged (1.4 app → none, 1.5 → yes)", o["q"] == [False, True], o["q"])

    section("[4] screens")
    ain = PEERUI[PEERUI.index("export function wdttArtInput("):]
    ain = ain[:ain.index("\n}\n")]
    m = re.search(r"\n    version: (.*?),\n", ain)
    expr = m.group(1) if m else "''"
    JS2 = "const f = rb => (" + expr + ");\nconsole.log(JSON.stringify([f({fork: 'wdttplus', version: '20-1'}), f({fork: 'wdttplus', version: '22-1'}),"
    JS2 += " f({fork: 'qwdtt', version: '1.4.4-2'}), f({fork: 'amurcanov', version: '1.2.4-3'}), f({fork: 'wdttplus'})]));"
    pr2 = subprocess.run(["node", "-e", JS2], capture_output=True, text=True, timeout=60)
    got = (pr2.stdout.strip().splitlines() or [""])[-1]
    check("the device card passes a running TARVIS (or qWDTT) server's build — the release its sub page pins — and nothing"
          " for another fork's server", got == json.dumps(["20-1", "22-1", "1.4.4-2", "", ""]).replace(" ", ""), (got, expr, pr2.stderr[-200:]))
    ob = PEERUI[PEERUI.index("export function appOwnsBuild("):]
    ob = ob[:ob.index("\n}\n") + 3].replace("export function", "function", 1)
    JS3 = ("const turnForkList = () => [{id: 'qwdtt', owner: 'SpaceNeuroX/proxy-turn-vk-android'}, {id: 'wdttplus', owner: 'Ivan4537/WDTT-Plus'}];\n"
           + ob + "\nconst C = JSON.parse(process.argv[1]);\nconsole.log(JSON.stringify([appOwnsBuild(C.wdttplus, 'qwdtt', 'android'),"
           " appOwnsBuild(C.wdttplus, 'wdttplus', 'android'), appOwnsBuild(C.wdttplus, 'wdttplus', 'windows'), appOwnsBuild(C.qwdtt, 'qwdtt', 'android'),"
           " appOwnsBuild(C.qwdtt, 'wdttplus', 'android'), appOwnsBuild(C.wdttplus, 'wdttplus', 'ios')]));")
    pr3 = subprocess.run(["node", "-e", JS3, json.dumps({c: P.TURN_CLIENTS[c] for c in ("wdttplus", "qwdtt")})], capture_output=True, text=True, timeout=60)
    got3 = (pr3.stdout.strip().splitlines() or [""])[-1]
    check("…to its fork's own app only: TARVIS on a TARVIS server (Android, Windows) and qWDTT on a qWDTT server read the build;"
          " TARVIS on a qWDTT server, qWDTT on a TARVIS one, and an OS the app has no release for do not",
          got3 == json.dumps([False, True, True, True, False, False]).replace(" ", ""), (got3, pr3.stderr[-200:]))
    check("…and the card's link is built with that rule (wdttClientCfg, which the card and its Alternatives share)",
          'const wv = appOwnsBuild(cl, fork, os || "android") ? w : { ...w, version: "" };' in PEERUI
          and '["workers"]) } : wv;' in PEERUI and "SWGTurn.wdttArtifact(wIn, enc, cid)" in PEERUI)
    check("ru.js translates the renamed label and hint, and no longer the old ones",
          '"WDTT via TARVIS (wdtt://connect)": "WDTT через TARVIS (wdtt://connect)",' in RU
          and '"Scan the QR or open the wdtt:// link in TARVIS.":\n    "Отсканируйте QR или откройте ссылку wdtt:// в TARVIS.",' in RU
          and "WDTT-Plus" not in RU, "WDTT-Plus" in RU)
finally:
    shutil.rmtree(TMP, ignore_errors=True)

if MODE:
    secs = PLANTS[MODE][1] if isinstance(PLANTS[MODE][1], tuple) else (PLANTS[MODE][1],)
    hit = [n for s, n in FAILS if s.startswith(secs)]
    stray = sorted({s.split(" ")[0] for s, n in FAILS if not s.startswith(secs)})
    print("\nperturb %s: %s" % (MODE, ("NOT caught by " + "/".join(secs)) if not hit
          else ("ALSO red outside its section(s): " + ", ".join(stray)) if stray else ("RED on " + "/".join(secs) + " as expected")))
    sys.exit(0 if hit and not stray else 1)
print("\n" + ("ALL PASS" if not FAILS else "%d FAIL: %s" % (len(FAILS), FAILS)))
sys.exit(1 if FAILS else 0)
