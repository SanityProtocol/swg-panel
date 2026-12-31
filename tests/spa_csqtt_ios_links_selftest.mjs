/* Self-test: an iPhone on a csqtt server is handed EVERY VK call link, not the first one.
 *
 * anton48's iOS VK TURN Proxy reads a csqtt:// link (BackupManager.parseCsqttLink), but it keeps only the
 * first hash of `hashes=a+b+c` — `split("+").first` — and the import then OVERWRITES the app's global call-link
 * list with that one link. So a user with three calls on the panel lost two of them on every import, silently:
 * the import succeeds, the list just shrinks. The app's own vkturnproxy:// link stores `vkLink` verbatim, and
 * the app keeps that as a multiline string, one call per line (TunnelManager splits on newlines). So the iOS
 * client is given that link instead, in csqtt mode — and the csqtt:// link every csqtt APP takes stays as it was.
 *
 * What this drives, through the REAL encoder and the REAL panel helper, against the REAL client catalog:
 *   [1] the vkturnproxy:// link carries every call, one per line, in csqtt mode — byte for byte what the app's
 *       own generator (quick_link.py build_link) emits for the same settings
 *   [2] no cap: the 6 is the CSQTT app's limit, not this app's
 *   [3] CONTROL: the csqtt:// link carries no VK hashes (item 28) — with no client, and with the csqtt encoder
 *   [4] the panel card's helper picks the link by the CLIENT's encoder, from the catalog the panel serves
 *   [5] the csqtt server's client list still offers the iOS app (so the card's Alternatives sheet can show it)
 *   [6] …but only apps of the server's csqtt LINE (2.1 and 2.5 do not speak to each other): a 2.5 server offers the CSQTT
 *       app alone, a 2.1 one every app of 2.1 (not FOCSQ: 2.5 only since its 2.0.0, 1.8.12 item 31a), and a node that
 *       reports no line (or no report yet) the 2.1 apps — no Rawline, no FOCSQ
 *   [7] a 2.5 server's link is SEALED, as the 2.5 app requires: the seal proven byte for byte against the 2.5 server's own
 *       make_client_link (vectors with hashes, 2026-10-16, csqtt-2.5 work repo branch linkcheck), its escaping the server's
 *       url_encode, applied to the same input with the hashes left out (item 28: the seal of the panel of 2026-12-03, which
 *       reproduced both proven vectors); it is a QR (the 2.5 app scans one); a 2.1 server's link is the plain one, no QR;
 *       and the panel card's helper hands the line through
 *
 * Run: node tests/spa_csqtt_ios_links_selftest.mjs
 *      --perturb   routes the iOS client back to the csqtt:// link — expects RED in [1] [2] [4].
 *      --perturb-line  serves a catalog whose apps declare no csqtt line — expects RED in [6].
 *      --perturb-seal  seals with encodeURIComponent's escaping (leaves !'()* bare) — expects RED in [7].
 *      --perturb-qros  serves a catalog whose MCRF Windows platform does not say it scans no QR — expects RED in [8].
 *      --perturb-own   every non-empty hash counts as the device's own — expects RED in [9].
 */
import { readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import path from "node:path";
import vm from "node:vm";
import { spa, check, done, ROOT } from "./spa_env.mjs";

const PERTURB_LINE = process.argv.includes("--perturb-line");
const PERTURB_SEAL = process.argv.includes("--perturb-seal");
const PERTURB_QROS = process.argv.includes("--perturb-qros");
const PERTURB_OWN = process.argv.includes("--perturb-own");
const PERTURB = process.argv.includes("--perturb") || PERTURB_LINE || PERTURB_SEAL || PERTURB_QROS || PERTURB_OWN;

let src = readFileSync(path.join(ROOT, "turn-artifacts.js"), "utf8");
const ANCHOR = '    if (asClient === "anton48" || asClient === "vkturnproxy") {\n      // anton48\'s iOS VK TURN Proxy reads a csqtt:// link too';
// ⚠️ A perturbation whose anchor has drifted proves nothing and reports green.
if (src.split(ANCHOR).length - 1 !== 1) {
  console.log("ANCHOR MISSING OR NOT UNIQUE — this run would FALSE-PASS");
  process.exit(1);
}
const SEAL_ANCHOR = "  function csqttUrlEnc(v) {\n";
if (src.split(SEAL_ANCHOR).length - 1 !== 1) { console.log("SEAL ANCHOR MISSING OR NOT UNIQUE — this run would FALSE-PASS"); process.exit(1); }
if (PERTURB_SEAL) src = src.replace(SEAL_ANCHOR, SEAL_ANCHOR + "    return encodeURIComponent(String(v == null ? \"\" : v));\n");
const OWN_ANCHOR = 'return h.length < 16 || /[\\s,]/.test(h) ? "" : h; }';
if (src.split(OWN_ANCHOR).length - 1 !== 1) { console.log("OWN ANCHOR MISSING OR NOT UNIQUE — this run would FALSE-PASS"); process.exit(1); }
if (PERTURB_OWN) src = src.replace(OWN_ANCHOR, "return h; }");
if (PERTURB && !PERTURB_LINE && !PERTURB_SEAL && !PERTURB_QROS && !PERTURB_OWN) src = src.replace(ANCHOR, '    if (false) {\n      //');
// turn-artifacts.js is a classic script: evaluate it into the SAME global the SPA modules read SWGTurn from.
vm.runInThisContext(src, { filename: "turn-artifacts.js" });
const SWGTurn = globalThis.SWGTurn;

// The catalog exactly as the panel serves it in /api/state.
const py = spawnSync("python3", ["-c", `
import types, json, sys
src = open(sys.argv[1], encoding="utf-8").read()
m = types.ModuleType("p"); m.__dict__.update({"__name__": "p", "__file__": sys.argv[1]})
exec(compile(src.split("\\nif __name__ ==")[0], "swg-panel-server", "exec"), m.__dict__)
print(json.dumps(m.turn_catalog_view()))`, path.join(ROOT, "swg-panel-server")], { encoding: "utf8" });
if (py.status !== 0) { console.log("could not load the catalog from swg-panel-server:\n" + py.stderr); process.exit(1); }
const { Store } = await spa("store.js");
Store.turnCatalog = JSON.parse(py.stdout);
if (PERTURB_LINE) Object.values(Store.turnCatalog.clients).forEach(c => { delete c.csqtt_lines; });
if (PERTURB_QROS) delete Store.turnCatalog.clients.mcrf.platforms.windows.qr;
const { csqttClientCfg, wdttClientCfg, wdttClientIds, csqttClientIds, vkOwnHash } = await spa("peer-ui.js");

const J = "https://vk.ru/call/join/";
const INP = { host: "1.2.3.4", port: 46000, password: "p@ss", vk_hash: "AAA",
  vk_links: ["https://vk.com/call/join/BBB", J + "AAA", J + "CCC?x=1", J + "D", J + "E", J + "F", J + "G"] };
const decode = uri => JSON.parse(Buffer.from(uri.split("data=")[1], "base64url").toString("utf8"));

console.log("[1] the iOS link carries every call, one per line, in csqtt mode");
const ios = SWGTurn.csqttArtifact(INP, "anton48");
check("it is a vkturnproxy:// link", /^vkturnproxy:\/\/import\?data=/.test(ios.text), ios.text);
const sIos = ios.text.startsWith("vkturnproxy://") ? decode(ios.text).settings : {};
check("csqtt mode + password + server", sIos.useCsqtt === true && sIos.csqttPassword === "p@ss" && sIos.peerAddress === "1.2.3.4:46000", sIos);
const lines = String(sIos.vkLink || "").split("\n");
check("every call, deduped, the peer's own hash first", lines.join(" ") === ["AAA", "BBB", "CCC", "D", "E", "F", "G"].map(h => J + h).join(" "), lines);
// quick_link.py build_link({csqttPassword, peerAddress, useCsqtt, vkLink}) for these values, captured from the script itself.
const QL = "vkturnproxy://import?data=eyJzZXR0aW5ncyI6eyJjc3F0dFBhc3N3b3JkIjoicEBzcyIsInBlZXJBZGRyZXNzIjoiMS4yLjMuNDo0NjAwMCIsInVzZUNzcXR0Ijp0cnVlLCJ2a0xpbmsiOiJodHRwczovL3ZrLnJ1L2NhbGwvam9pbi9BQUFcbmh0dHBzOi8vdmsucnUvY2FsbC9qb2luL0JCQlxuaHR0cHM6Ly92ay5ydS9jYWxsL2pvaW4vQ0NDIn0sInR5cGUiOiJjb25uZWN0aW9uIiwidmVyc2lvbiI6MX0";
check("byte-identical to quick_link.py", SWGTurn.csqttArtifact({ ...INP, vk_links: INP.vk_links.slice(0, 3) }, "vkturnproxy").text === QL);
check("no call → an empty vkLink the app will not write, and the UI is told (card calls: nothing for its anonymous mode or its account)", (() => {
  const a = SWGTurn.csqttArtifact({ host: "h", port: 1, password: "x" }, "anton48");
  return a.vkMissing === true && a.text.startsWith("vkturnproxy://") && decode(a.text).settings.vkLink === "";
})());

const g = line => { const t = SWGTurn.csqttArtifact(INP, "anton48", line).text || ""; return /data=/.test(t) ? decode(t).settings : {}; }, h = line => SWGTurn.csqttArtifact(INP, "anton48", line).hint;
check("a 2.5 server's import names its generation (build 486+ reads it; without it the app takes the server for 2.1.9), all else the same",
      g("2.5").csqttGeneration === "2.5" && JSON.stringify({ ...g("2.5"), csqttGeneration: undefined }) === JSON.stringify({ ...g("2.1"), csqttGeneration: undefined }), g("2.5"));
check("…a 2.1 server's, and one whose node reports no line, name none", !("csqttGeneration" in g("2.1")) && !("csqttGeneration" in g("")), [g("2.1"), g("")]);
check("…and each hint names the build its link needs", /build 486 or newer/.test(h("2.5")) && /build 364 or newer/.test(h("2.1")), [h("2.5"), h("2.1")]);

console.log("\n[2] no cap on the iOS link");
check("7 calls in, 7 carried", lines.length === 7, lines.length);

console.log("\n[3] CONTROL: the csqtt:// link carries no VK hashes");
const plain = SWGTurn.csqttArtifact(INP).text;
check("no client → csqtt://; these seven calls' short test hashes (< 16) are not carried — our app refuses a link over one (card calls)",
      plain === "csqtt://connect?v=2&host=1.2.3.4&peer=46000&password=p%40ss", plain);
check("csqtt encoder → the same link", SWGTurn.csqttArtifact(INP, "csqtt").text === plain);

console.log("\n[4] the panel card picks the link by the client's encoder");
check("VK TURN Proxy (iOS) → vkturnproxy://", String(csqttClientCfg(INP, "vkturnproxy").uri).startsWith("vkturnproxy://"), csqttClientCfg(INP, "vkturnproxy").uri);
for (const cid of ["csqttapp", "focsq", "lalune"]) check(cid + " → csqtt://", csqttClientCfg(INP, cid).uri === plain, csqttClientCfg(INP, cid).uri);

console.log("\n[5] the csqtt server offers the iOS app, its own app first");
const ids = wdttClientIds("csqtt");
check("CSQTT is the default", ids[0] === "csqttapp", ids);
check("VK TURN Proxy is an alternative", ids.includes("vkturnproxy"), ids);

console.log("\n[6] only apps of the server's csqtt line");
const ids25 = csqttClientIds({ fork: "csqtt", line: "2.5" });
check("a 2.5 server: its apps only — CSQTT, FOCSQ (since its 2.0.0, 1.8.12 item 31a), La Lune and csq-socks (S13a), MCRF and Rawline (1.8.12 items 9 + 10), and the iOS one (2.5 since its build 486)",
      JSON.stringify([...ids25].sort()) === JSON.stringify(["csqsocks", "csqttapp", "focsq", "lalune", "mcrf", "rawline", "vkturnproxy"]) && ids25[0] === "csqttapp", ids25);
check("a node whose row carries no line runs 2.1: Rawline and FOCSQ (2.5 only) not offered, the 2.1 apps are",
      !csqttClientIds({ fork: "csqtt", iface: "csqtt0" }).includes("rawline") && !csqttClientIds({ fork: "csqtt", iface: "csqtt0" }).includes("focsq")
      && csqttClientIds({ fork: "csqtt", iface: "csqtt0" }).includes("lalune"),
      csqttClientIds({ fork: "csqtt", iface: "csqtt0" }));
const ids21 = csqttClientIds({ fork: "csqtt", line: "2.1" });
check("a 2.1 server: every app of the line, the iOS one included — FOCSQ not (2.5 only since its 2.0.0)",
      ["csqttapp", "lalune", "vkturnproxy"].every(i => ids21.includes(i)) && !ids21.includes("focsq"), ids21);
check("no report yet (no row): a 2.1 server — the 2.1 apps, Rawline not (its link would be a 2.1 one)",
      !csqttClientIds({ fork: "csqtt" }).includes("rawline") && JSON.stringify(csqttClientIds({ fork: "csqtt" })) === JSON.stringify(ids.filter(i => i !== "rawline" && i !== "mrttapp" && i !== "focsq")),
      csqttClientIds({ fork: "csqtt" }));

console.log("\n[7] a 2.5 server's link is sealed, as the 2.5 app requires");
// The seal proven against the 2.5 server's make_client_link + decrypt_csqtt_link (a deterministic iv: one payload, one link), on
// these inputs with their hashes (2026-10-16) — the hashes back in every csqtt:// link since card calls (1.8.13), so the vectors are
// those proven ones again (item 28 had re-sealed them without).
const V25 = [
  [{ host: "201.24.126.212", port: 56020, password: "Y8LrRU5ECsKmJpzX", hashes: ["bAzVQ_7VfpGDMiHn3RprNsDm_wAg8bwyPE7DbnchMsE", "MkrZeEH8RkaEPtG2iDBcqS8Piiojx_cOfD-jCbNBWI0"] },
   "csqtt://wgM4Gob8TpOM29vlQ2Js3XB284EkSx7H5p_mdjcM93rfCL6fj0hLJWxLHkRqJRIjSEm4oyYkABntXK5hKHBkz-S8-_DRrDnvcWARflhJ6s-DfPzuChBg1B4YsBWL7BLJa32RQwfL9d8yG_TinJn5A5eRwa66jxbichBSyXxAWC-c_blcKKaoJdDxQEA0CGqtKC80g2BRm1-e9_ohzu0qwdeFTVORZVfwLuJGJkYTotvMyz0kND5mnSMST7DCiEU"],
  [{ host: "vpn.example.org", port: 46000, password: "p@ss w!rd(1)*~", hashes: ["a+b/c=", "x"] },
   "csqtt://flvgIOKGjo_6ixoQp5eOgdytX7XjRt6K29gzsOd-rICB1Snu7_rympiuXcalM2z9a3FYdoaGwdY3Hb5pM2_KrbrOrNdNg8FM_WVvjE95u14sOYOzDNB-uKnMo6t1xbct4dDSPMUHs9_RCbs-M0r3E2vjOGw-MI7ecKUl804uoG_f"],
];
for (const [inp, want] of V25) {
  const a = SWGTurn.csqttArtifact(inp, "csqtt", "2.5");
  let got = null; try { got = await a.buildAsync(); } catch (e) { got = String(e); }
  check("2.5 link for " + inp.host + " is the server's seal, byte for byte, with its hashes", got === want, got);
  check("…and a QR, with no plain text", a.qr === true && a.text == null, a);
}
const a21 = SWGTurn.csqttArtifact(V25[0][0], "csqtt", "2.1"), a00 = SWGTurn.csqttArtifact(V25[0][0], "csqtt", "");
check("2.1 (and a node that reports no line): the plain csqtt://connect link, no QR",
  /^csqtt:\/\/connect\?v=2&/.test(a21.text) && a21.qr === false && a00.text === a21.text, [a21.text, a00.text]);
const dc25 = csqttClientCfg({ ...V25[0][0], line: "2.5" }, "csqttapp");
check("the panel card's helper hands the line through (a sealed artifact, a QR)", dc25.qr === true && !!(dc25.art && dc25.art.buildAsync) && dc25.uri == null, dc25);

// [8] a platform's word on QR (card mcrf-win round 2, F7): MCRF's Windows app imports a pasted link only, so the panel's sheet
// opens it on the link and says so — on a csqtt 2.5 server and on a WDTT one; on Android MCRF scans, and no OS = the app's word
const W8 = { password: "p", endpoint_host: "1.2.3.4", vk_links: [J + "h1"] };
const q8 = { c25win: csqttClientCfg({ ...V25[0][0], line: "2.5" }, "mcrf", "windows").qr, c25and: csqttClientCfg({ ...V25[0][0], line: "2.5" }, "mcrf", "android").qr,
  wwin: wdttClientCfg(W8, "mcrf", "amurcanov", "windows").qr, wand: wdttClientCfg(W8, "mcrf", "amurcanov", "android").qr,
  c25none: csqttClientCfg({ ...V25[0][0], line: "2.5" }, "mcrf").qr };
check("[8] MCRF on Windows: the panel's sheet opens on the link (csqtt 2.5 and WDTT); on Android a QR; no OS = the app's own word",
  q8.c25win === false && q8.wwin === false && q8.c25and === true && q8.wand === true && q8.c25none === true, q8);

// [9] the card's «Using the panel's fallback VK call link» shows when the link carries only the fallback — also for a device whose own
// record the link leaves out: a re-adopted server's comma-joined hashes, or a short one
const H16 = "OwnHash_00000001", FB = J + "FallbackHash0001", linkOf = own => decodeURIComponent(wdttClientCfg({ ...W8, vk_hash: own, vk_links: [FB] }, "wdttapp", "wdttplus").uri || "");
const own9 = [H16, J + H16, H16 + ",OwnHash_00000002", "short", ""].map(o => [vkOwnHash({ vk_hash: o }, null), linkOf(o).includes("OwnHash_0")]);
check("[9] a device's own VK hash counts as its own exactly when its WDTT link carries it",
  JSON.stringify(own9) === JSON.stringify([[true, true], [true, true], [false, false], [false, false], [false, false]]), own9);
check("[9] …and a user's own VK link still counts, whatever the device's record holds", vkOwnHash({ vk_hash: "a,b" }, { vk_links: [J + H16] }) === true);

done(PERTURB, PERTURB_OWN ? "every non-empty hash counts as the device's own" : PERTURB_LINE ? "apps declare no csqtt line" : PERTURB_SEAL ? "sealed with encodeURIComponent" : PERTURB_QROS ? "MCRF's Windows platform says nothing of QR" : "iOS client routed back to csqtt://");
