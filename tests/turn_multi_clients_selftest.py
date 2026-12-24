#!/usr/bin/env python3
"""Self-test: MCRF and Rawline, two other authors' apps that speak several of our server kinds (1.8.12 items 9 + 10,
docs/RELEASE-1.8.12-PLAN.md), and the release lookup's `tag_re`.

  [1] the catalog: MCRF reuses the `wdttplus` encoder (csqtt 2.1 + 2.5, Android one-tap, its own app releases only);
      Rawline is one entry with RawlineMobile as its Android name, csqtt 2.5 only (every csqtt link imports into it as
      2.5.0), one-tap on every OS (both register rawline://); MCRF in WG_APPS picks releases the same way
  [2] compat: both friendly on csqtt and the visible WDTT forks, Rawline on hackdiaz too; the hidden xxcipherx neither
  [3] client settings: none on csqtt / WDTT (the link is the configuration); Rawline on hackdiaz has FreeTurn's knobs,
      whose "auto" relay transport its link writes as udp (operator, 2026-11-24: udp by default); no "Manual captcha"
      (`mcap`): free-turn v5 and FreeTurn 6.1+ have no such field (1.8.12 item 31d)
  [4] tag_re: the newest of a page of 10 whose tag matches (mcrf's betas and android-engines-v* skipped); no match →
      None, so the button keeps /releases; a client without it asks one release, as before; a repository whose platforms
      pick releases two ways (TARVIS: Android vNN, Windows windows-vNN.0.0, 1.8.13) gets each platform its own release —
      the release cache is keyed by repository and tag_re — and the cache file keeps them apart across a restart
  [5] the download button: Rawline's bundled-Qt .deb, not the -system-qt one; its installer .exe; the arm64 macOS zip
  [6] the links (node): Rawline's freeturn:// carries transport=udp when nothing is saved or "auto", tcp when saved;
      FreeTurn's link unchanged; a stale saved `mcap` reaches neither link; on WDTT Rawline gets the colon form, MCRF
      wdtt://connect; csqtt 2.5 seals for both
  [7] the sub page: Start hands Rawline rawline://add/ with each app's form — the desktop a JSON list of the link, RawlineMobile
      the plain link (run from sub.js, decoded back) — and an MRTT profile already in that form as it is; La Lune on Android
      lalune://<base64url> (1.8.13), elsewhere its link unchanged; in a Chromium browser on Android an app with a catalog
      `package` gets intent://…;package=…;S.browser_fallback_url=<its download>;end (the CSQTT app's that of the APK handed
      out: ours for our 2.5 builds, his for his releases, his 2.5.0 included), never in
      Firefox, an app's WebView, without a download or on another OS (1.8.13 item 8); its 2.5 note and MCRF's download
      note in English and Russian; the WG row
  [8] the WG / AWG apps (1.8.12 item 24): Rawline and WINGS V in WG_APPS, each repository as its turn entry has it;
      WINGS V's direct link (run from turn-artifacts.js, inflated and read back): WireGuard = type 1, backend 4, the
      server's endpoint and the title; AmneziaWG = type 3, backend 8, the whole .conf and the title; the list's order; DefaultVPN
      (1.8.14) first on the iPhone and nowhere else, never on an AmneziaWG 3.1 card (wgAppList / wgGetApp run from sub.js)

Hermetic (node for [6]). Run: python3 tests/turn_multi_clients_selftest.py   (0 = pass)
     --perturb-tagre  the lookup reads only the newest release (a beta or engine pack wins) → RED in [4]
     --perturb-udp    Rawline's link keeps no transport when none is saved (its relay falls to tcp) → RED in [6]
     --perturb-qt     the -system-qt package is not ranked last → RED in [5]
     --perturb-lines  Rawline is offered on csqtt 2.1 → RED in [1]
     --perturb-wrap   RawlineMobile is handed the desktop's JSON list (it rejects a string inside an array) → RED in [7]
     --perturb-gen    MCRF's 2.1 link names no generation (its Windows app asks the user) → RED in [6]
     --perturb-genver MCRF's 2.1 link names 2.1.9 whatever the server runs (a 2.0.1 rollback dials the wrong wire) → RED in [6]
     --perturb-blobs  mcrf-desktop's runtime-*.bin blobs and update zip are listed as installers → RED in [5]
     --perturb-qr     MCRF's Windows cell opens on a QR its app cannot scan → RED in [7]
     --perturb-engines MCRF's engine APKs (mcrf-engine-*, mcrf-anubis) are listed as installers → RED in [5]
     --perturb-wsvawg WINGS V's AmneziaWG link names the WireGuard backend → RED in [8]
     --perturb-dv31   DefaultVPN is offered on an AmneziaWG 3.1 card → RED in [8]
     --perturb-dvlast DefaultVPN stands after AmneziaVPN, so an iPhone starts on an app its App Store may not have → RED in [8]
     --perturb-rlteams Rawline's profiles do not ask for VK Teams → RED in [6]
     --perturb-rlopt   Rawline's WDTT artifact does not say it needs no VK link → RED in [6]
     --perturb-rlver   the note about the first version without a VK account keeps a bare {ver} → RED on its check
     --perturb-rlhash  Rawline's csqtt profile carries the VK hashes, which it takes instead of VK Teams → RED in [6]
     --perturb-mcapknob FreeTurn's knobs offer "Manual captcha" again → RED in [3]
     --perturb-mcap   a saved `mcap` is written into the freeturn:// link again → RED in [6]
     --perturb-relkey the release cache is keyed by repository alone again (TARVIS's two releases collide) → RED in [4]
     --perturb-intent the intent link is handed out in Firefox too → RED in [7]
     --perturb-pkgfile the CSQTT app's package no longer follows the APK handed out (ours named for his v2.5.0) → RED in [7]
     --perturb-srvname the page's chip names a 2.6 server by its line again (CSQTT 2.5) → RED in [7]
     --perturb-app26line our 2.6 release counts as another line's app, so a 2.6 server with no pin is offered none → RED in [7]
"""
import json, os, re, shutil, subprocess, sys, tempfile, types, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
ARGS = set(sys.argv[1:])
PLANTS = {
    "--perturb-tagre": ("swg-panel-server", "10 if tag_re else 1", "1"),
    "--perturb-udp":   ("turn-artifacts.js", 'if (!csR.transport || csR.transport === "auto") csR.transport = "udp";', ""),
    "--perturb-qt":    ("swg-panel-server", 'cands.sort(key=lambda nu: bool(re.search(r"system-qt", nu[0], re.I)))', "pass"),
    "--perturb-lines": ("swg-panel-server", '"encoder": "rawline", "csqtt_lines": ["2.5", "mrtt"]', '"encoder": "rawline", "csqtt_lines": ["2.1", "2.5", "mrtt"]'),
    "--perturb-relkey": ("swg-panel-server", '_RELEASE_INFO[(owner, repo, links.get("tag_re") or "")] = {', '_RELEASE_INFO[(owner, repo, "")] = {'),
    "--perturb-intent": ("sub.js", 'return /Android/.test(ua) && /Chrome\\/\\d/.test(ua) && !/; wv\\)/.test(ua);', 'return /Android/.test(ua);'),
    "--perturb-wrap":  ("sub.js", 'subOs() === "android" ? link : JSON.stringify([link])', "JSON.stringify([link])"),
    "--perturb-pkgfile": ("sub.js", 'tag = m ? m[1] : "", k = "";', 'tag = "csqtt-app-2.5.", k = "";'),
    "--perturb-srvname": ("sub.js", '((cd.line === "2.5" && verXY(cd.version)) || cd.line || "2.1")', '(cd.line || "2.1")'),
    "--perturb-app26line": ("sub.js", 'return xy === "2.6" ? "2.5" : xy; }', "return xy; }"),
    "--perturb-gen":   ("turn-artifacts.js", 'if (asClient === "wdttplus") { var mg = mcrfGeneration(c.version); if (mg) qp.push("mcrf_generation=" + mg); }', ""),
    "--perturb-genver": ("turn-artifacts.js", "var mg = mcrfGeneration(c.version);", 'var mg = "2.1.9";'),
    "--perturb-blobs": ("sub.js", "      if (/^runtime-[0-9a-f]{64}\\.bin$|[-_]app[-_]update\\.zip$/i.test(n)) return false;", ""),
    "--perturb-qr":    ("sub.js", "    return !(p && p.qr === false);", "    return true;"),
    "--perturb-engines": ("sub.js", "      if (/^mcrf-(engine|anubis)[-_]/i.test(n)) return false;", ""),
    "--perturb-wsvawg": ("turn-artifacts.js", "{ ver: 1, type: 3, backend: 8, awg:", "{ ver: 1, type: 3, backend: 4, awg:"),
    "--perturb-dv31": ("sub.js", "var WG_NO_31 = { defaultvpn: 1 };", "var WG_NO_31 = {};"),
    "--perturb-dvlast": ("sub.js", 'awg: ["defaultvpn", "amneziavpn",', 'awg: ["amneziavpn", "defaultvpn",'),
    "--perturb-rlteams": ("turn-artifacts.js", "    prof.prefer_teams = true;", ""),
    "--perturb-rlopt": ("turn-artifacts.js", "vkMissing: vkMissing, vkOptional: true,", "vkMissing: vkMissing,"),
    "--perturb-rlver": ("sub.js", '.replace("{ver}", subOs() === "android" ? "1.2.6" : "1.2.5")', ""),
    "--perturb-rlhash": ("turn-artifacts.js", "text: rawlineLink({ type: \"csqtt\",", "text: rawlineLink({ type: \"csqtt\", hashes: hs,"),
    "--perturb-mcapknob": ("swg-panel-server", '{"key": "dnss", "type": "text", "default": "", "label": "Custom DNS",',
                           '{"key": "mcap", "type": "bool", "default": False, "label": "Manual captcha"}, {"key": "dnss", "type": "text", "default": "", "label": "Custom DNS",'),
    "--perturb-mcap":  ("turn-artifacts.js", 'if (dnss) o.dnss = dnss;', 'if (dnss) o.dnss = dnss; if (csBool(cs, "mcap", false)) o.mcap = true;'),
}
PERTURB = [a for a in ARGS if a in PLANTS]

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:240]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)

def source(rel):
    s = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    for a in PERTURB:
        f, old, new = PLANTS[a]
        if f == rel:
            assert s.count(old) == 1, "plant anchor missing for %s — this run would FALSE-PASS" % a
            s = s.replace(old, new)
    return s

src = source("swg-panel-server")
P = types.ModuleType("p")
P.__dict__.update({"__name__": "p", "__file__": os.path.join(ROOT, "swg-panel-server")})
exec(compile(src.split("\nif __name__ ==")[0], "swg-panel-server", "exec"), P.__dict__)
TC, WG = P.TURN_CLIENTS, P.WG_APPS
MCRF_RE = r"^android-v\d+\.\d+\.\d+$"
MCRFD_RE = r"^v\d+\.\d+(\.\d+)?$"

print("[1] the catalog")
m, r = TC.get("mcrf") or {}, TC.get("rawline") or {}
check("MCRF reuses the wdttplus encoder, csqtt 2.1 + 2.5", m.get("encoder") == "wdttplus" and m.get("csqtt_lines") == ["2.1", "2.5"], m)
check("…Android one-tap with its app releases only, Windows (mcrf-desktop, no scheme) with its own",
      sorted(m.get("platforms") or {}) == ["android", "windows"] and m["platforms"]["android"].get("autostart") is True
      and m["platforms"]["android"].get("tag_re") == MCRF_RE and not m["platforms"]["windows"].get("autostart")
      and "mcrf-desktop" in m["platforms"]["windows"].get("github", "") and m["platforms"]["windows"].get("tag_re") == MCRFD_RE, m.get("platforms"))
check("Rawline: its own encoder, csqtt 2.5 and MRTT (never 2.1; MRTT 2.x from Rawline 1.2.3 / RawlineMobile 1.2.0, 1.8.13)",
      r.get("encoder") == "rawline" and r.get("csqtt_lines") == ["2.5", "mrtt"], r)
check("…desktop + RawlineMobile on Android", sorted(r.get("platforms") or {}) == ["android", "linux", "macos", "windows"]
      and r["platforms"]["android"].get("name") == "RawlineMobile" and "RawlineMobile" in r["platforms"]["android"].get("github", ""), r.get("platforms"))
check("…one-tap on every OS (rawline:// registered there)", all(p.get("autostart") is True for p in (r.get("platforms") or {}).values()), r.get("platforms"))
check("MCRF in WG_APPS, Android and Windows, each repository's tag_re", sorted((WG.get("mcrf") or {}).get("platforms") or {}) == ["android", "windows"]
      and WG["mcrf"]["platforms"]["android"].get("tag_re") == MCRF_RE and WG["mcrf"]["platforms"]["windows"].get("tag_re") == MCRFD_RE, WG.get("mcrf"))
check("…mcrf-desktop's tag_re takes v1.2, not its engine catalogue", [t for t in ("v1.2", "v1.1.2", "windows-engines-2026-11-16") if re.search(MCRFD_RE, t)] == ["v1.2", "v1.1.2"])

print("\n[2] compat")
for sid in ("csqtt", "amurcanov", "ildarmaga", "wdttplus", "qwdtt"):
    cm = P._turn_compat(sid)
    check("%s offers MCRF and Rawline as friendly" % sid, cm.get("mcrf") == "friendly" and cm.get("rawline") == "friendly", cm)
cm = P._turn_compat("samosvalishe")
check("hackdiaz offers Rawline, not MCRF (no turn-proxy parser)", cm.get("rawline") == "friendly" and "mcrf" not in cm, cm)
check("the hidden xxcipherx keeps its map", "mcrf" not in P._TURN_CLIENT_COMPAT["xxcipherx"] and "rawline" not in P._TURN_CLIENT_COMPAT["xxcipherx"])

print("\n[3] client settings")
for sid in ("csqtt", "amurcanov", "ildarmaga"):
    check("%s: MCRF and Rawline take none" % sid, P._client_schema_for(sid, "mcrf") == [] and P._client_schema_for(sid, "rawline") == [])
rs, fs = P._client_schema_for("samosvalishe", "rawline"), P._client_schema_for("samosvalishe", "freeturn")
check("Rawline on hackdiaz: FreeTurn's knobs, the same list", rs == fs and len(rs) >= 5, [d["key"] for d in rs])
rt = next((d for d in rs if d["key"] == "transport"), {})
check("…its relay transport auto (the link writes it as udp, [6]) or a pick of udp / tcp", rt.get("default") == "auto"
      and {"udp", "tcp"} <= set(rt.get("values") or []) and "(udp)" in rt.get("help", ""), rt)
check("…no \"Manual captcha\": free-turn v5 / FreeTurn 6.1+ read no `mcap` (its FreeturnLinkTest calls it a legacy field)",
      "mcap" not in [d["key"] for d in fs] and not any(d.get("label") == "Manual captcha" for d in fs), [d["key"] for d in fs])

print("\n[4] tag_re")
REL = [{"tag_name": "android-engines-v2.0.0", "assets": [{"name": "mcrf-engine-bs-arm64-v8a-release.apk", "browser_download_url": "u0"}]},
       {"tag_name": "android-v2.0.0-beta.10178", "prerelease": True, "assets": [{"name": "mcrf-android-beta-universal-release.apk", "browser_download_url": "u1"}]},
       {"tag_name": "android-v2.0.1", "assets": [{"name": "mcrf-android-universal-release.apk", "browser_download_url": "u2"}]},
       {"tag_name": "android-v2.0.0", "assets": []}]
CALLS = []
def api(path):
    CALLS.append(path)
    n = int(re.search(r"per_page=(\d+)", path).group(1))
    return [x for x in REL if "nomatch" not in path][:n]
P._gh_api = api
P._GH_COMMIT_CACHE.clear()
got = P._gh_latest_release("vnenapravo7-source", "mcrf", MCRF_RE)
check("the newest matching release of a page of 10 (engines and the beta skipped)", (got or {}).get("tag") == "android-v2.0.1"
      and CALLS[-1].endswith("per_page=10"), (got, CALLS))
check("no match → None (the button keeps /releases)", P._gh_latest_release("o", "r", r"^nothing$") is None)
CALLS.clear()
plain = P._gh_latest_release("vnenapravo7-source", "mcrf")
check("without tag_re: one release, the newest, as before (its own cache entry)", (plain or {}).get("tag") == "android-engines-v2.0.0"
      and CALLS == ["/repos/vnenapravo7-source/mcrf/releases?per_page=1"], (plain, CALLS))
repos = {}
for cat in (TC, WG):
    for c in cat.values():
        for pl in (c.get("platforms") or {}).values():
            orp = P._gh_owner_repo((pl or {}).get("github"))
            if orp[0]:
                repos.setdefault(orp, set()).add((pl or {}).get("tag_re"))
check("only TARVIS's repository picks releases two ways (its Android vNN, its Windows windows-vNN.0.0)",
      {k: v for k, v in repos.items() if len(v) > 1} == {("Ivan4537", "WDTT-Plus"): {r"^v\d+$", r"^windows-v\d+\.\d+\.\d+$"}},
      {k: v for k, v in repos.items() if len(v) > 1})
tw = TC["wdttplus"]["platforms"]
check("…TARVIS's tag_re: Android takes v22 (not windows-v22.0.0), Windows windows-v22.0.0 (not v22)",
      [t for t in ("v22", "windows-v22.0.0") if re.search(tw["android"]["tag_re"], t)] == ["v22"]
      and [t for t in ("v22", "windows-v22.0.0") if re.search(tw["windows"]["tag_re"], t)] == ["windows-v22.0.0"], tw)
_hl, _gl = P._hosted_latest, P._gh_latest_release
P._hosted_latest = lambda o, r: None
P._gh_latest_release = lambda o, r, tre=None: {"tag": ("windows-v22.0.0" if "windows" in (tre or "") else "v22") if r == "WDTT-Plus" else "x1",
    "html_url": "https://github.com/%s/%s/releases/tag/t" % (o, r), "assets": [{"name": "TARVIS-22.0.0-x64-setup.exe", "url": "uw"}, {"name": "TARVIS-v22-universal-release.apk", "url": "ua"}]}
P._RELEASE_INFO.clear(); P._PLATFORM_ASSET.clear()
P._turn_warm_assets()
rt = P._client_platforms_resolved(TC["wdttplus"])
check("…and each platform reads its own release: the bubble's version on Android v22, on Windows windows-v22.0.0",
      rt["android"].get("tag") == "v22" and rt["windows"].get("tag") == "windows-v22.0.0", {o: rt[o].get("tag") for o in rt})
check("…the Windows button is the setup .exe", rt["windows"].get("url") == "uw", rt["windows"].get("url"))
_tmp = tempfile.mkdtemp(prefix="relkey-"); _deps = {"nodes_path": os.path.join(_tmp, "nodes.json")}
try:   # removed whatever happens (review F11: each run left one behind)
    P._release_cache_save(_deps); _before = dict(P._RELEASE_INFO); P._RELEASE_INFO.clear(); P._release_cache_load(_deps)
    check("…the cache file keeps the two apart across a restart", P._RELEASE_INFO == _before and len(_before) > 1, sorted(map(str, P._RELEASE_INFO)))
    json.dump({"release_info": {"Ivan4537/WDTT-Plus": {"tag": "v21"}}}, open(os.path.join(_tmp, "release-cache.json"), "w"))
    P._RELEASE_INFO.clear(); P._release_cache_load(_deps)
    check("…a cache written before 1.8.13 loads (its entry is no platform's: the first warm resolves them again)",
          P._RELEASE_INFO == {("Ivan4537", "WDTT-Plus", ""): {"tag": "v21"}}, P._RELEASE_INFO)
finally:
    shutil.rmtree(_tmp, ignore_errors=True)
P._hosted_latest, P._gh_latest_release = _hl, _gl

print("\n[5] the download button")
RAW = [{"name": n, "url": n} for n in ("Rawline-1.2-arch-x86_64.pkg.tar.zst", "Rawline-1.2-debian-amd64-system-qt.deb", "Rawline-1.2-debian-amd64.deb",
       "Rawline-1.2-debian-arm64-system-qt.deb", "Rawline-1.2-macos-amd64.zip", "Rawline-1.2-macos-arm64.zip", "Rawline-1.2-macoslegacy-amd64.zip",
       "Rawline-1.2-windows-arm64.zip", "Rawline-1.2-windows-universal-installer.exe", "Rawline-1.2-windows64.zip")]
check("Linux: the bundled-Qt .deb", P._match_os_asset(RAW, "linux") == "Rawline-1.2-debian-amd64.deb", P._match_os_asset(RAW, "linux"))
check("Windows: the installer", P._match_os_asset(RAW, "windows") == "Rawline-1.2-windows-universal-installer.exe", P._match_os_asset(RAW, "windows"))
check("macOS: the arm64 zip", P._match_os_asset(RAW, "macos") == "Rawline-1.2-macos-arm64.zip", P._match_os_asset(RAW, "macos"))
# mcrf-desktop v1.2 (live, 2026-11-24): the app, its update payload, its source, and ~33 runtime blobs
MD = ["mcrf.exe", "mcrf-app-update.zip", "mcrf-1.2-source.zip"] + ["runtime-%064x.bin" % i for i in range(3)]
check("Windows, mcrf-desktop: the button gets mcrf.exe", P._match_os_asset([{"name": n, "url": n} for n in MD], "windows") == "mcrf.exe",
      P._match_os_asset([{"name": n, "url": n} for n in MD], "windows"))
# mcrf android-v2.0.1 (live, 2026-11-26): the app and the engines it downloads on first start
MA = ["mcrf-android-universal-release.apk", "mcrf-anubis-release.apk", "mcrf-engine-bs-arm64-v8a-release.apk", "mcrf-engine-bs-x86_64-release.apk"]
subsrc = source("sub.js")
fa = subsrc[subsrc.index("  function installerAssets("):]
fa = fa[:fa.index("\n  }\n") + 4]
pr5 = subprocess.run(["node", "-e", fa + "\nconsole.log(JSON.stringify(installerAssets(JSON.parse(process.argv[1])).map(a => a.name)));",
                      json.dumps([{"name": n} for n in MD + MA + ["Rawline-1.2-windows64.zip", "Amnezia.apk", "Foo-1.0-linux-x64.bin"]])], capture_output=True, text=True, timeout=60)
kept = (pr5.stdout.strip().splitlines() or ["null"])[-1]
check("…and its download bubble lists the app only, not its update payload or the runtime blobs (other zips and an app's own .bin installer stay)",
      json.loads(kept)[:1] == ["mcrf.exe"] and json.loads(kept)[2:] == ["Rawline-1.2-windows64.zip", "Amnezia.apk", "Foo-1.0-linux-x64.bin"], (kept, pr5.stderr[-200:]))
check("…on Android the app, not the engine APKs it fetches itself (mcrf-engine-*, mcrf-anubis)",
      json.loads(kept)[1:2] == ["mcrf-android-universal-release.apk"], (kept, pr5.stderr[-200:]))

print("\n[6] the links")
JS = r"""
global.window = global; require(process.argv[1]); const T = global.SWGTurn;
const conf = "[Interface]\nPrivateKey = a\nAddress = 10.0.0.5/32\n[Peer]\nPublicKey = b\nEndpoint = 1.2.3.4:51820\nAllowedIPs = 0.0.0.0/0\n";
const tp = { service: "free-turn", listen: "1.2.3.4:56009", wrap_key: "ab".repeat(32), params: "-obf-profile rtpopus" };
const prof = a => JSON.parse(Buffer.from(a.text.slice("rawline://add/".length), "base64url").toString());
const dec = l => JSON.parse(Buffer.from(l.replace(/^freeturn:\/\//, "").replace(/-/g, "+").replace(/_/g, "/"), "base64").toString());
const vk = ["https://vk.ru/call/join/abc"], out = {};
for (const [k, cs] of [["none", {}], ["auto", {transport: "auto"}], ["tcp", {transport: "tcp"}]]) {
  const a = T.artifact(conf, tp, "", cs, vk, "rawline"), p = prof(a); out[k] = { t: p.relay_transport || null, app: a.app, vk: a.vkMissing }; out.ftProf = p; }
out.ftSame = dec(T.artifact(conf, tp, "", { transport: "tcp", n: 7, spc: 3, dns: "doh", dnss: "9.9.9.9" }, vk, "freeturn", "Анна").text);
out.ftAll = prof(T.artifact(conf, tp, "", { transport: "tcp", n: 7, spc: 3, dns: "doh", dnss: "9.9.9.9" }, vk, "rawline", "Анна"));
out.freeturn = dec(T.artifact(conf, tp, "", {}, vk, "freeturn").text).transport || null;
out.mcap = ["mcap" in dec(T.artifact(conf, tp, "", { mcap: true, dnss: "9.9.9.9" }, vk, "freeturn").text), "manual_captcha" in prof(T.artifact(conf, tp, "", { mcap: true }, vk, "rawline"))];
out.mcapDnss = dec(T.artifact(conf, tp, "", { mcap: true, dnss: "9.9.9.9" }, vk, "freeturn").text).dnss || null;
const w = { password: "p", endpoint_host: "1.2.3.4", vk_links: ["https://vk.ru/call/join/h1"] };
out.wdttRawline = prof(T.wdttArtifact({ ...w, name: "Анна" }, "rawline")); out.wdttVk = [a => a.vkMissing, a => a.vkOptional].map(f => f(T.wdttArtifact({ ...w, vk_links: [] }, "rawline"))); out.wdttMcrf = T.wdttArtifact(w, "wdttplus").text;
const c = { host: "1.2.3.4", port: 46000, password: "p", vk_links: ["https://vk.ru/call/join/AbCdEfGhIjKlMnOp12"] };   // a hash our app takes (≥ 16)
out.c25 = [T.csqttArtifact(c, "rawline", "2.5"), T.csqttArtifact(c, "wdttplus", "2.5")].map(a => !!(a.src && a.buildAsync));
out.csProf = prof(T.csqttArtifact({ ...c, name: "Анна", calls: "hashes", srv_teams: ["https://calls.myteam.mail.ru/join/AbCdEfGhIjKlMnOp12"], prov: "dion" }, "rawline", "2.5"));
out.c21 = T.csqttArtifact(c, "wdttplus", "2.1").text; out.c21other = T.csqttArtifact(c, "lalune", "2.1").text;
out.c25src = T.csqttArtifact(c, "wdttplus", "2.5").src;
out.cvk = [T.csqttArtifact(c, "rawline", "2.5"), T.csqttArtifact(c, "wdttplus", "2.5"), T.csqttArtifact(c, "wdttplus", "2.1"),
           T.csqttArtifact({ ...c, vk_links: [] }, "rawline", "2.5"), T.csqttArtifact({ ...c, vk_links: [] }, "wdttplus", "2.1")].map(a => a.vkMissing);
out.gens = Object.fromEntries(["2.1.9-4", "2.0.1", "2.1.5", "2.4.0"].map(v => [v, (T.csqttArtifact({ ...c, version: v }, "wdttplus", "2.1").text.match(/mcrf_generation=([^&]*)/) || [])[1] || null]));
console.log(JSON.stringify(out));
"""
with tempfile.TemporaryDirectory() as td:
    ta = os.path.join(td, "turn-artifacts.js")
    open(ta, "w", encoding="utf-8").write(source("turn-artifacts.js"))
    pr = subprocess.run(["node", "-e", JS, ta], capture_output=True, text=True, timeout=60)
try:
    o = json.loads(pr.stdout.strip().splitlines()[-1])
except Exception:
    o = {}
check("node ran the encoders", bool(o), pr.stderr[-400:])
if o:
    check("Rawline, nothing saved → transport=udp", o["none"]["t"] == "udp", o["none"])
    check("…\"auto\" saved → udp too", o["auto"]["t"] == "udp", o["auto"])
    check("…tcp saved → tcp", o["tcp"]["t"] == "tcp", o["tcp"])
    check("…named Rawline, and no VK link asked for", o["none"]["app"] == "Rawline" and o["none"]["vk"] is False, o["none"])
    check("FreeTurn's own link unchanged (no transport: the app's udp)", o["freeturn"] is None, o["freeturn"])
    check("a stale saved `mcap` (a panel saved before 1.8.12) reaches neither FreeTurn's nor Rawline's link; the knob beside it still does",
          o["mcap"] == [False, False] and o["mcapDnss"] == "9.9.9.9", (o["mcap"], o["mcapDnss"]))
    check("Rawline on WDTT: the plain-WDTT profile its importer makes of the colon link, in VK Teams mode; MCRF wdtt://connect",
          o["wdttRawline"] == {"type": "wdttplus", "legacy": True, "tag": "Анна", "server": "1.2.3.4", "server_port": 56000, "wg_port": 56001,
                               "local_port": 9000, "password": "p", "hashes": "h1", "prefer_teams": True}
          and o["wdttMcrf"].startswith("wdtt://connect?"), (o["wdttRawline"], o["wdttVk"], o["wdttMcrf"]))
    check("…with no VK link it says so and that it needs none, so neither the device card nor the page warns", o["wdttVk"] == [True, True], o["wdttVk"])
    check("…on csqtt 2.5: its csqtt profile in VK Teams mode — no hash (it would take them instead), none of csqtt 2.6's words",
          o["csProf"] == {"type": "csqtt", "csqtt_version": "2.5.0", "tag": "Анна", "server": "1.2.3.4", "server_port": 46000, "password": "p", "prefer_teams": True}, o["csProf"])
    fa, fs, vk = o["ftAll"], o["ftSame"], "https://vk.ru/call/join/abc"
    check("…on FreeTurn: every value of the freeturn:// link under its importer's name, the VK calls with them (a version before VK Teams needs them), in VK Teams mode",
          fa == {"type": "freeturn", "name": fs["name"], "server": "1.2.3.4", "server_port": 56009, "provider": fs["provider"], "relay_transport": "tcp",
                 "obf_profile": fs["obf"], "obf_key": fs["key"], "client_id": fs["cid"], "dns_mode": "doh", "dns_servers": "9.9.9.9", "threads": 7,
                 "streams_per_cred": 3, "wg_config": fs["wg"], "links": vk, "prefer_teams": True} and fs["vk"] == vk, (fa, fs))
    check("csqtt 2.5: MCRF's sealed, Rawline's a profile; 2.1: MCRF the plain link", o["c25"] == [False, True] and o["c21"].startswith("csqtt://connect?v=2"), (o["c25"], o["c21"]))
    check("…MCRF gets the csqtt link WITH the user's VK hashes again (card calls, 1.8.13: MCRF refuses a link without; "
          "2.5 sealed, 2.1 plain) and none of our own app's keys; only MCRF warns, and only with no VK link",
          o["c25src"] == "connect?v=2&host=1.2.3.4&peer=46000&password=p&hashes=AbCdEfGhIjKlMnOp12"
          and o["c21"].startswith("csqtt://connect?v=2&host=1.2.3.4&peer=46000&password=p&hashes=AbCdEfGhIjKlMnOp12&")
          and "hashes=AbCdEfGhIjKlMnOp12" in o["c21other"]
          and o["cvk"] == [False, False, False, False, True], (o["c25src"], o["c21"], o["cvk"]))
    check("…MCRF's 2.1 link names its generation (its Windows app would ask), no other app's does",
          o["c21"].endswith("&mcrf_generation=2.1.9") and "mcrf_generation" not in o["c21other"], (o["c21"][-30:], o["c21other"][-30:]))
    check("…the generation the server runs: 2.1.9-4 → 2.1.9, a 2.0.1 rollback → 2.0, an adopted 2.1.5 → 2.1.5, a build MCRF has no engine for → none (it asks)",
          o["gens"] == {"2.1.9-4": "2.1.9", "2.0.1": "2.0", "2.1.5": "2.1.5", "2.4.0": None}, o["gens"])

print("\n[7] the sub page")
sub = source("sub.js")
fn = sub[sub.index("  function appOpenUri("):]
fn = fn[:fn.index("  function intentBrowser("):]
fn = fn + sub[sub.index("  function intentBrowser("):][:sub[sub.index("  function intentBrowser("):].index("\n  }\n") + 4]
check("sub.js: a release's line — our 2.6 app is line 2.5's, so a 2.6 server with no pin yet is still offered it",
      'function verLine(v) { var xy = verXY(v); return xy === "2.6" ? "2.5" : xy; }' in sub and "links.pinned && relLine !== line) return null;" in sub)
JS7 = r"""
const os_ = process.argv[1]; function subOs() { return os_; }
var navigator = { userAgent: process.argv[2] || "" };
var _lastData = { turn_catalog: { clients: JSON.parse(process.argv[3] || "{}") } };
""" + fn + r"""
const links = ["freeturn://eyJ2IjoxfQ", "wdtt://1.2.3.4:56000:56001:9000:p:h1", "csqtt://AbC-_x"];
const ga = { autostart: true, file: "https://github.com/x/y/releases/download/t/a.apk" }, CQ = "https://github.com/";
console.log(JSON.stringify({ r: links.map(l => appOpenUri("rawline", l)), o: links.map(l => appOpenUri("lalune", l)),
  keep: appOpenUri("rawline", "rawline://add/eyJ0eXBlIjoibXJ0dCJ9"),
  c21: appOpenUri("csqttapp", "csqtt://connect?v=2&host=1.2.3.4&peer=46000&password=p%26w", { autostart: true, file: CQ + "SanityProtocol/swg-panel/releases/download/csqtt-app-2.1.9/CSQTT-universal.apk" }),
  c25: appOpenUri("csqttapp", "csqtt://AbC-_x", { autostart: true, file: CQ + "SanityProtocol/swg-panel/releases/download/csqtt-app-2.5.3/CSQTT-2.5.3-universal.apk" }),
  c26: appOpenUri("csqttapp", "csqtt://AbC-_x", { autostart: true, file: CQ + "SanityProtocol/csqtt/releases/download/v2.6.0/net.sanityprotocol.csqtt-2.6.0-universal.apk" }),
  srv: [["2.5", "2.6.0"], ["2.5", "2.5.3"], ["2.5", ""], ["2.1", "2.1.9-4"], ["2.1", "2.0.1"], ["", ""], ["mrtt", "mrtt-2.1"]].map(x => csqttSrvName({ line: x[0], version: x[1] })),
  c25his: appOpenUri("csqttapp", "csqtt://AbC-_x", { autostart: true, file: CQ + "amurcanov/csqtt/releases/download/v2.5.0/CSQTT-universal.apk" }),
  f: appOpenUri("focsq", "csqtt://AbC-_x", ga),
  t: appOpenUri("wdttplus", "wdtt://connect?v=1&host=1.2.3.4", ga),
  nofile: appOpenUri("focsq", "csqtt://AbC-_x", { autostart: true, file: "" }),
  mrtt: appOpenUri("mrttapp", "mrtt://AbC", ga) }));
"""
import base64
def unwrap(u):
    return base64.urlsafe_b64decode(u[len("rawline://add/"):] + "==").decode() if u.startswith("rawline://add/") else None
LINKS = ["freeturn://eyJ2IjoxfQ", "wdtt://1.2.3.4:56000:56001:9000:p:h1", "csqtt://AbC-_x"]
CHROME = "Mozilla/5.0 (Linux; Android 14; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36"
PKGCAT = json.dumps({cid: {"platforms": P.TURN_CLIENTS[cid]["platforms"]} for cid in ("csqttapp", "focsq", "mcrf", "wdttplus", "mrttapp", "lalune")})
for os_ in ("android", "windows"):
    pr = subprocess.run(["node", "-e", JS7, os_, CHROME, PKGCAT], capture_output=True, text=True, timeout=60)
    try:
        o7 = json.loads(pr.stdout.strip().splitlines()[-1])
    except Exception:
        o7 = {}
    check("%s: sub.js's appOpenUri ran" % os_, bool(o7), pr.stderr[-300:])
    if not o7:
        continue
    want = LINKS if os_ == "android" else [json.dumps([l], separators=(",", ":")) for l in LINKS]
    check("%s: Rawline gets rawline://add/ with %s" % (os_, "the plain link" if os_ == "android" else "a JSON list of the link"),
          [unwrap(u) for u in o7["r"]] == want and not any(c in u[len("rawline://add/"):] for u in o7["r"] for c in "+/="), o7["r"])
    check("%s: La Lune %s" % (os_, "takes lalune://<base64url of the link> (its only scheme)" if os_ == "android" else "is handed its link unchanged"),
          o7["o"] == (["lalune://" + base64.urlsafe_b64encode(l.encode()).decode().rstrip("=") for l in LINKS] if os_ == "android" else LINKS), o7["o"])
    check("%s: an MRTT profile already in rawline://add/ form goes as it is" % os_, o7["keep"] == "rawline://add/eyJ0eXBlIjoibXJ0dCJ9", o7["keep"])
    if os_ == "android":
        FB = ";S.browser_fallback_url=https%3A%2F%2Fgithub.com%2Fx%2Fy%2Freleases%2Fdownload%2Ft%2Fa.apk;end"
        fb = lambda f: ";S.browser_fallback_url=" + urllib.parse.quote("https://github.com/" + f, safe="") + ";end"
        check("android, Chrome: the CSQTT app is named by the package of the APK handed out, its download the fallback — our 2.1.9 mirror"
              " his, our 2.5 and 2.6 builds ours, amurcanov's own v2.5.0 (a 2.5 server's page when ours is not there) his, whatever the line",
              o7["c21"] == "intent://connect?v=2&host=1.2.3.4&peer=46000&password=p%26w#Intent;scheme=csqtt;package=csqtt.quic.amurcanov"
              + fb("SanityProtocol/swg-panel/releases/download/csqtt-app-2.1.9/CSQTT-universal.apk")
              and o7["c25"] == "intent://AbC-_x#Intent;scheme=csqtt;package=net.sanityprotocol.csqtt"
              + fb("SanityProtocol/swg-panel/releases/download/csqtt-app-2.5.3/CSQTT-2.5.3-universal.apk")
              and o7["c26"] == "intent://AbC-_x#Intent;scheme=csqtt;package=net.sanityprotocol.csqtt"
              + fb("SanityProtocol/csqtt/releases/download/v2.6.0/net.sanityprotocol.csqtt-2.6.0-universal.apk")
              and o7["c25his"] == "intent://AbC-_x#Intent;scheme=csqtt;package=csqtt.quic.amurcanov"
              + fb("amurcanov/csqtt/releases/download/v2.5.0/CSQTT-universal.apk"), [o7["c21"], o7["c25"], o7["c26"], o7["c25his"]])
        check("the page names a csqtt server by the build it runs: 2.6.0 → CSQTT 2.6, 2.5.3 → CSQTT 2.5; 2.1's line whatever its build, none = 2.1, MRTT",
              o7["srv"] == ["CSQTT 2.6", "CSQTT 2.5", "CSQTT 2.5", "CSQTT 2.1", "CSQTT 2.1", "CSQTT 2.1", "MRTT"], o7["srv"])
        check("android, Chrome: FOCSQ and TARVIS by theirs; the MRTT app (mrtt://, its own scheme) and an app with no download keep their link",
              o7["f"] == "intent://AbC-_x#Intent;scheme=csqtt;package=com.focsq" + FB and o7["t"] == "intent://connect?v=1&host=1.2.3.4#Intent;scheme=wdtt;package=com.wdtt.plus" + FB
              and o7["mrtt"] == "mrtt://AbC" and o7["nofile"] == "csqtt://AbC-_x", o7)
        for ua, what in (("Mozilla/5.0 (Android 14; Mobile; rv:133.0) Gecko/133.0 Firefox/133.0", "Firefox"),
                         ("Mozilla/5.0 (Linux; Android 14; K; wv) AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/131.0.0.0 Mobile Safari/537.36", "an app's WebView")):
            pu = subprocess.run(["node", "-e", JS7, os_, ua, PKGCAT], capture_output=True, text=True, timeout=60)
            ou = json.loads((pu.stdout.strip().splitlines() or ["{}"])[-1])
            check("android, %s: no intent link — the plain one, as before" % what, ou.get("f") == "csqtt://AbC-_x" and ou.get("t") == "wdtt://connect?v=1&host=1.2.3.4", ou)
        for ua, what in (("Mozilla/5.0 (Linux; Android 14; SAMSUNG SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/26.0 Chrome/122.0.0.0 Mobile Safari/537.36", "Samsung Internet"),
                         ("Mozilla/5.0 (Linux; Android 14; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 YaBrowser/24.12.0.0 Mobile Safari/537.36", "Yandex Browser")):
            pu = subprocess.run(["node", "-e", JS7, os_, ua, PKGCAT], capture_output=True, text=True, timeout=60)
            ou = json.loads((pu.stdout.strip().splitlines() or ["{}"])[-1])
            check("android, %s: the intent link" % what, str(ou.get("f", "")).startswith("intent://AbC-_x#Intent;scheme=csqtt;package=com.focsq;"), ou.get("f"))
    else:
        check("windows (a desktop UA would not matter): no intent link off Android", o7["f"] == "csqtt://AbC-_x" and o7["t"] == "wdtt://connect?v=1&host=1.2.3.4", o7)
for key in ("rawlineNote25:", "iosNote25:", 'dlNotes: { "mcrf@android":'):
    check("%s in English and Russian" % key.split(":")[0], sub.count(key) == 2, sub.count(key))
check("Start hands every cell's app its own form (csqtt, WDTT, turn, WG / AWG)", sub.count("appOpenUri(") == 5, sub.count("appOpenUri("))
check("…and an intent link arms no download timer of its own (the browser's fallback is the download)",
      'if (/^intent:/i.test(c.openUri)) { fireScheme(c); return; }' in sub and sub.index('if (/^intent:/i.test(c.openUri))') < sub.index("      fireDeepLink(c);\n    };"))
check("the 2.5 notes ride the download bubble on a 2.5 / 2.6 server only: Rawline's caveat, the iPhone app's build 486",
      'var note25 = cd.line !== "2.5" ? "" : cga.cid === "rawline" ? "rawlineNote25" : cga.cid === "vkturnproxy" ? "iosNote25" : "";' in sub
      and "if (note25) cshown.note = t(note25)" in sub and all("486" in l for l in sub.splitlines() if l.strip().startswith("iosNote25:")))
check("Rawline's note names the first version that needs no VK account on csqtt (RawlineMobile 1.2.6, Rawline 1.2.5), in both languages",
      all("{ver}" in l and "VK" in l for l in sub.splitlines() if l.strip().startswith("rawlineNote25:"))
      and '.replace("{ver}", subOs() === "android" ? "1.2.6" : "1.2.5")' in sub)
check("MCRF in both WG/AWG lists", '"amneziawg", "mcrf", ' in sub and '"wireguard", "mcrf", ' in sub)
check("a download note can be per OS (MCRF's Android one is not shown on Windows)", 'dnotes[ga.cid + "@" + ga.platform]' in sub)
fq = sub[sub.index("  function appScans("):]
fq = fq[:fq.index("\n  }\n") + 4]
JSQ = r"""
const os_ = process.argv[1]; function subOs() { return os_; }
var _lastData = { turn_catalog: { clients: JSON.parse(process.argv[2]) } };
""" + fq + r"""
console.log(JSON.stringify(["mcrf", "rawline", "csqttapp"].map(appScans)));
"""
cat = json.dumps({cid: {"platforms": P.TURN_CLIENTS[cid]["platforms"]} for cid in ("mcrf", "rawline", "csqttapp")})
scans = {}
for os_ in ("windows", "android"):
    pq = subprocess.run(["node", "-e", JSQ, os_, cat], capture_output=True, text=True, timeout=60)
    scans[os_] = json.loads((pq.stdout.strip().splitlines() or ["null"])[-1])
check("MCRF scans no QR on Windows (a pasted link only), on Android it does; other apps as their catalog says",
      scans == {"windows": [False, True, True], "android": [True, True, True]}, scans)
check("…and the csqtt and WDTT cells ask it before a QR, the app list's import line, and the WG / AWG card's QR caption",
      sub.count("appScans(") == 5, sub.count("appScans("))

print("\n[8] the WG / AWG apps")
for cid in ("rawline", "wingsv"):
    w, tcp = (WG.get(cid) or {}).get("platforms") or {}, TC[cid]["platforms"]
    check("%s in WG_APPS: each OS's repository and release choice as its turn entry has them" % cid,
          bool(w) and all(tcp.get(o, {}).get("github") == p.get("github") and tcp.get(o, {}).get("tag_re") == p.get("tag_re") for o, p in w.items()), w)
check("WINGS V in WG_APPS on Android only (WINGS DeX takes no direct profile)", sorted((WG.get("wingsv") or {}).get("platforms") or {}) == ["android"])
check("Rawline in WG_APPS on all four OSes", sorted((WG.get("rawline") or {}).get("platforms") or {}) == ["android", "linux", "macos", "windows"])
m8 = re.search(r'var WG_ORDER = \{ awg: (\[.*?\]), wg: (\[.*?\]) \};', sub)
check("the list: DefaultVPN (the iPhone's), AmneziaVPN, Rawline after MCRF, then WINGS V; WireGuard for WireGuard only",
      bool(m8) and json.loads(m8.group(1)) == ["defaultvpn", "amneziavpn", "amneziawg", "mcrf", "rawline", "wingsv"]
      and json.loads(m8.group(2)) == ["defaultvpn", "amneziavpn", "amneziawg", "wireguard", "mcrf", "rawline", "wingsv"], m8 and m8.groups())
check("DefaultVPN in WG_APPS on iOS only, its App Store page the one sub.js names",
      list((WG.get("defaultvpn") or {}).get("platforms") or {}) == ["ios"]
      and '"' + WG["defaultvpn"]["platforms"]["ios"]["store"] + '"' in sub, WG.get("defaultvpn"))
wgfn = sub[sub.index("  var WG_CLIENTS = {"):sub.index("  // Real Safari on iOS/iPadOS specifically")] \
    + sub[sub.index("  function wgAppList("):sub.index("  var AMNEZIA_VPN = {")]
JSW = r"""
const BRAND_SVG = {}, svgUri = () => "", urlFileName = () => "", t = k => k === "dlNotesWg" ? {} : k;
let os_, pick_ = ""; const subOs = () => os_, appPick = () => pick_, _lastData = { wg_catalog: JSON.parse(process.argv[1]) };
""" + wgfn + r"""
const g20 = { Jc: 4, H1: 1 }, g31 = { Jc: 4, HeaderProtectionKey: "k" }, ids = (ty, a) => wgAppList(ty, a).map(x => x.cid), o = {};
for (os_ of ["ios", "android", "macos", "windows", "linux"]) o[os_] = { a20: ids("awg", g20), a31: ids("awg", g31), wg: ids("wg", {}), none: ids("awg") };
os_ = "ios"; const dv = wgAppList("awg", g20)[0]; o.dv = [dv.how, dv.file];
pick_ = "amneziavpn"; o.kept = wgGetApp("awg", g20).cid; pick_ = "defaultvpn"; o.pick31 = wgGetApp("awg", g31).cid;
console.log(JSON.stringify(o));
"""
prw = subprocess.run(["node", "-e", JSW, json.dumps(WG)], capture_output=True, text=True, timeout=60)
try:
    ow = json.loads(prw.stdout.strip().splitlines()[-1])
except Exception:
    ow = {}
check("sub.js's wgAppList ran", bool(ow), prw.stderr[-300:])
if ow:
    check("iPhone: DefaultVPN first on an AmneziaWG 2.0 and a WireGuard card, its vpn:// link pasted, Start's page its App Store one",
          ow["ios"]["a20"] == ow["ios"]["none"] == ["defaultvpn", "amneziavpn", "amneziawg"] and ow["ios"]["wg"] == ["defaultvpn", "amneziavpn", "amneziawg", "wireguard"]
          and ow["dv"] == ["apPaste", "https://apps.apple.com/app/defaultvpn/id6744725017"], [ow["ios"], ow["dv"]])
    check("…and not on an AmneziaWG 3.1 card, picked before or not", ow["ios"]["a31"] == ["amneziavpn", "amneziawg"] and ow["pick31"] == "amneziavpn", [ow["ios"], ow["pick31"]])
    check("…a visitor who picked AmneziaVPN keeps it", ow["kept"] == "amneziavpn", ow["kept"])
    check("every other OS: no DefaultVPN, AmneziaVPN first, 3.1 or not",
          all(v[0] == "amneziavpn" and "defaultvpn" not in v for o_ in ("android", "macos", "windows", "linux") for v in ow[o_].values()), ow)
JS8 = r"""
global.window = global; require(process.argv[1]); const T = global.SWGTurn, zlib = require("zlib");
const conf = "[Interface]\nPrivateKey = yAnz5TF+lXXJte14tji3zlMNq+hd2rYUIgJBgB3fBmk=\nAddress = 10.8.0.5/32\nDNS = 1.1.1.1\n\n[Peer]\n" +
  "PublicKey = xTIBA5rboUvnH4htodjb6e697QjLERt1NAB4mZqp8Dg=\nAllowedIPs = 0.0.0.0/0, ::/0\nEndpoint = 203.0.113.7:51820\n";
const aconf = conf.replace("DNS = 1.1.1.1\n", "DNS = 1.1.1.1\nJc = 4\nJmin = 40\nJmax = 70\nI1 = <b 0xdeadbeef>\n");
function rd(b) { const o = {}; let i = 0; const v = () => { let r = 0, s = 0, x; do { x = b[i++]; r += (x & 127) * 2 ** s; s += 7; } while (x & 128); return r; };
  while (i < b.length) { const k = v(), f = Math.floor(k / 8); if ((k & 7) === 0) o[f] = v(); else { const n = v(); o[f] = b.slice(i, i + n); i += n; } } return o; }
const dec = l => { const b = Buffer.from(l.slice(9).replace(/-/g, "+").replace(/_/g, "/"), "base64"); return b[0] === 0x12 ? rd(zlib.inflateSync(b.slice(1))) : null; };
(async () => {
  const w = dec(await T.wingsvDirect(conf, false, "Anna · msk")), a = dec(await T.wingsvDirect(aconf, true, "Anna · msk"));
  const wg = rd(w[4]), ep = rd(wg[3]), aw = rd(a[7]);
  console.log(JSON.stringify({ w: [w[1], w[2], w[5], !!w[3]], ep: [Buffer.from(ep[1]).toString(), ep[2]], wt: Buffer.from(wg[4]).toString(), wkey: wg[1].length > 0,
    a: [a[1], a[2], a[5], !!a[3], !!a[4]], aconf: Buffer.from(aw[1]).toString() === aconf, at: Buffer.from(aw[2]).toString() }));
})().catch(e => { console.log(JSON.stringify({ err: String(e) })); });
"""
with tempfile.TemporaryDirectory() as td:   # the source as planted, as [6] runs it
    ta = os.path.join(td, "turn-artifacts.js")
    open(ta, "w", encoding="utf-8").write(source("turn-artifacts.js"))
    pr8 = subprocess.run(["node", "-e", JS8, ta], capture_output=True, text=True, timeout=60)
try:
    o8 = json.loads(pr8.stdout.strip().splitlines()[-1])
except Exception:
    o8 = {"err": pr8.stderr[-300:]}
check("WINGS V, WireGuard: ver 1, type VK (1), backend WIREGUARD (4), no turn", o8.get("w") == [1, 1, 4, False], o8)
check("…its endpoint is the server's, and the profile is titled", o8.get("ep") == ["203.0.113.7", 51820] and o8.get("wt") == "Anna · msk" and o8.get("wkey"), o8)
check("WINGS V, AmneziaWG: ver 1, type AMNEZIAWG (3), backend AMNEZIAWG_TL (8), no turn, no wg", o8.get("a") == [1, 3, 8, False, False], o8)
check("…carrying the whole .conf, titled", o8.get("aconf") is True and o8.get("at") == "Anna · msk", o8)

print()
if PERTURB:
    ok = bool(FAILS)
    print(("PERTURB OK — %d check(s) went red under %s" % (len(FAILS), " ".join(PERTURB))) if ok
          else "PERTURB FAILED — %s planted and every check still passed" % " ".join(PERTURB))
    sys.exit(0 if ok else 1)
print(("FAILED: " + ", ".join(FAILS)) if FAILS else "ALL PASS")
sys.exit(1 if FAILS else 0)
