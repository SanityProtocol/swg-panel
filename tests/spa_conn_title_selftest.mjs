/* Self-test: a connection's title in its link (1.8.13 card connection-titles; docs/CONNECTION-TITLES-PLAN.md, CSQTT-APP-PLAN
 * S11 / W14).
 *
 * The panel has ONE «Connection title» template (`conn_title`: absent = "{device}", "" = none) and ONE maker,
 * turn-artifacts.js connTitle, which both pages call — the device screen (js/peer-ui.js connTitleOf → csqttArtInput /
 * wdttArtInput) and the subscription page (sub.js makeCell). Every link that has a field for a name carries the result;
 * with no title every link is byte for byte what it was before the card.
 *
 * What this drives, through the REAL encoder and the REAL panel helpers:
 *   [1] connTitle's rules: the default template, {device} falling back to the user's name, the four tokens, an unknown
 *       brace kept as typed, whitespace (line breaks too) squeezed BEFORE control characters go, separators trimmed from
 *       both ends, the 40-code-point cut (never splitting a surrogate pair) trimmed again, "" → ""
 *   [2] csqtt links: the plain 2.1 one (a space as %20 — MCRF's plain reader keeps a '+'; after mcrf_generation for MCRF), the
 *       sealed 2.5 and MRTT ones (opened here with the seal's own key: `&name=` escaped as the rest, the seal key `src` moves
 *       with it), the iPhone import's `serverName` — and with no title each is byte for byte today's
 *   [3] WDTT links: TARVIS / MCRF `name=`, qWDTT `name=` with `pass=` still last, PWDTT's JSON `name`, the iPhone import's
 *       `serverName`; the colon wdtt:// form has no field and stays as it was
 *   [4] the device screen's helpers: the panel's saved template (absent / "" / custom) over the live peer, its user and the
 *       node's name reach csqttArtInput / wdttArtInput — so the card, «Другие варианты» and the sub page agree
 *   [5] every other app with a name field (the operator, 2026-12-15: «… to any other app that supports it»; «Per-app name,
 *       else title»): VK TURN Proxy's serverName and FreeTurn's / Rawline's freeturn:// `name` take the app's own «Server name»
 *       when it is set, else the title; vktgz's profile and WINGS V's VK TURN profile (Turn.title, proto field 23) the title;
 *       Rawline's colon wdtt:// link `#<title>`, its own MRTT profile's `tag` (none: «MRTT <host>», as its mrtt:// import
 *       names it; 1.8.13 card apps); with no title each is byte for byte what it was
 *   [6] the Settings screen (source): the field starts from the stored template (absent → the maker's default, read from
 *       the maker) and is set from the stored one again after a save — the panel stores a tab as a space and drops control
 *       characters, so the typed text can differ from what was kept, and the section would stay "unsaved" for ever. It is
 *       read from the save's OWN reply, never from the poll after it: that poll can still carry the settings from before
 *       the save (a state build that read them first is kept as fresh), and the field would take the old title back
 *
 * Run: node tests/spa_conn_title_selftest.mjs
 *      --perturb-order   drops control characters BEFORE squeezing whitespace — expects RED in [1]
 *      --perturb-cap     cuts at 40 UTF-16 units instead of code points — expects RED in [1]
 *      --perturb-seal    leaves the title out of the sealed payload — expects RED in [2]
 *      --perturb-helper  csqttArtInput stops passing the title — expects RED in [4]
 *      --perturb-turn    VK TURN Proxy's server name ignores the title — expects RED in [5]
 *      --perturb-rltag   Rawline's MRTT profile names itself «MRTT <host>» whatever the title — expects RED in [5]
 *      --perturb-reseed  Settings does not read the stored template back after a save — expects RED in [6]
 *      --perturb-poll    …reads it from the poll after the save instead of the save's reply — expects RED in [6]
 */
import { readFileSync } from "node:fs";
import { createHash, createDecipheriv } from "node:crypto";
import path from "node:path";
import vm from "node:vm";
import { spa, check, done, ROOT } from "./spa_env.mjs";

const P = { order: process.argv.includes("--perturb-order"), cap: process.argv.includes("--perturb-cap"),
            seal: process.argv.includes("--perturb-seal"), helper: process.argv.includes("--perturb-helper"),
            turn: process.argv.includes("--perturb-turn"), reseed: process.argv.includes("--perturb-reseed"),
            poll: process.argv.includes("--perturb-poll"), rltag: process.argv.includes("--perturb-rltag") };
const PERTURBED = Object.values(P).some(Boolean);
const plant = (src, anchor, repl, what) => {
  // ⚠️ A plant whose anchor has drifted proves nothing and reports green.
  if (src.split(anchor).length - 1 !== 1) { console.log("PLANT ANCHOR MISSING OR NOT UNIQUE (" + what + ") — this run would FALSE-PASS"); process.exit(1); }
  return src.replace(anchor, repl);
};

let src = readFileSync(path.join(ROOT, "turn-artifacts.js"), "utf8");
if (P.order) src = plant(src, 't = t.replace(/\\s+/g, " ").replace(/[\\u0000-\\u001f\\u007f-\\u009f]/g, "")',
  't = t.replace(/[\\u0000-\\u001f\\u007f-\\u009f]/g, "").replace(/\\s+/g, " ")', "order");
if (P.cap) src = plant(src, "    var cp = Array.from(t);", "    var cp = t.split(\"\");", "cap");
if (P.seal) src = plant(src, '        + (c.name ? "&name=" + csqttUrlEnc(c.name) : "");', '        + "";', "seal");
if (P.turn) src = plant(src, 'fork, listen) || String(title || "");   // blank → the title', 'fork, listen);', "turn");
if (P.rltag) src = plant(src, 'tag: String(c.name || "") || "MRTT " + String(c.host || ""),', 'tag: "MRTT " + String(c.host || ""),', "rltag");
vm.runInThisContext(src, { filename: "turn-artifacts.js" });
const SWGTurn = globalThis.SWGTurn;
const ct = SWGTurn.connTitle;

console.log("[1] connTitle's rules");
check("no template → the device's title", ct(undefined, { device: "Телефон Марии", user: "Мария" }) === "Телефон Марии");
check("null template → the same default", ct(null, { device: "Phone" }) === "Phone");
check("an untitled device → its user's name", ct(undefined, { device: "", user: "Мария" }) === "Мария");
check("an untitled device with no user → no title", ct(undefined, { device: "", user: "" }) === "");
check("\"\" → no title, whatever the names", ct("", { device: "Phone", user: "U", iface: "csqtt1", node: "msk" }) === "");
check("the four tokens", ct("{device}/{user}/{iface}/{node}", { device: "D", user: "U", iface: "I", node: "N" }) === "D/U/I/N",
      ct("{device}/{user}/{iface}/{node}", { device: "D", user: "U", iface: "I", node: "N" }));
check("an unknown brace stays as typed", ct("{device} {host} {x", { device: "D" }) === "D {host} {x");
check("a line break becomes a space (squeezed BEFORE control characters go)", ct("a\nb\t\tc", {}) === "a b c", JSON.stringify(ct("a\nb\t\tc", {})));
check("…a name holding one too", ct(undefined, { device: "Мой\nтелефон" }) === "Мой телефон", JSON.stringify(ct(undefined, { device: "Мой\nтелефон" })));
check("other control characters are dropped", ct("a\u0001b\u007fc\u0085d", {}) === "abcd", JSON.stringify(ct("a\u0001b\u007fc\u0085d", {})));
check("separators and spaces trimmed at both ends (an empty token's leftovers)", ct("{device} · {iface}", { iface: "csqtt1" }) === "csqtt1"
      && ct(" — {device} | ", { device: "X" }) === "X" && ct("{user}: {device}", { device: "P" }) === "P");
check("a middle empty token leaves its separators (the stated trade-off)", ct("{device} · {user} · {iface}", { device: "P", iface: "I" }) === "P · · I");
const long = "x".repeat(39) + " · y";
check("cut at 40, the end trimmed again", ct(long, {}) === "x".repeat(39), JSON.stringify(ct(long, {})));
check("41 Cyrillic letters → 40", ct("Ж".repeat(41), {}) === "Ж".repeat(40));
const emo = ct("😀".repeat(41), {});
check("40 code points, never half a surrogate pair", Array.from(emo).length === 40 && emo === "😀".repeat(40), [Array.from(emo).length, emo.length]);

console.log("\n[2] csqtt links");
const INP = { host: "1.2.3.4", port: 46000, password: "p@ss" };
const NAME = "Телефон Марии · csqtt1";
const ENC = "%D0%A2%D0%B5%D0%BB%D0%B5%D1%84%D0%BE%D0%BD%20%D0%9C%D0%B0%D1%80%D0%B8%D0%B8%20%C2%B7%20csqtt1";
const PLAIN = "csqtt://connect?v=2&host=1.2.3.4&peer=46000&password=p%40ss";
check("2.1, no title: today's link", SWGTurn.csqttArtifact(INP, "csqtt", "2.1").text === PLAIN);
check("2.1, \"\" as the title: today's link", SWGTurn.csqttArtifact({ ...INP, name: "" }, "csqtt", "2.1").text === PLAIN);
check("2.1 with a title: &name= last, a space as %20", SWGTurn.csqttArtifact({ ...INP, name: NAME }, "csqtt", "2.1").text === PLAIN + "&name=" + ENC,
      SWGTurn.csqttArtifact({ ...INP, name: NAME }, "csqtt", "2.1").text);
const mc = SWGTurn.csqttArtifact({ ...INP, name: "a+b c", version: "2.1.9" }, "wdttplus", "2.1").text;
check("MCRF's plain link: after mcrf_generation, '+' and ' ' escaped", mc === PLAIN + "&mcrf_generation=2.1.9&name=a%2Bb%20c", mc);
// The seal opened with its own key (turn-artifacts.js csqttSeal: AES-256-GCM, the key SHA-256 of the seed, iv ‖ ct ‖ tag).
const open = (link, seed) => {
  const raw = Buffer.from(link.replace(/^[a-z]+:\/\//, ""), "base64url");
  const d = createDecipheriv("aes-256-gcm", createHash("sha256").update(seed).digest(), raw.subarray(0, 12));
  d.setAuthTag(raw.subarray(raw.length - 16));
  return Buffer.concat([d.update(raw.subarray(12, raw.length - 16)), d.final()]).toString("utf8");
};
const BASE25 = "connect?v=2&host=1.2.3.4&peer=46000&password=p%40ss";
for (const [line, seed, label] of [["2.5", "csqtt-chiper-key", "csqtt 2.5"], ["mrtt", "mrtt-chiper-key", "MRTT"]]) {
  const a0 = SWGTurn.csqttArtifact(INP, "csqtt", line), a1 = SWGTurn.csqttArtifact({ ...INP, name: NAME }, "csqtt", line);
  let p0 = "", p1 = "";
  try { p0 = open(await a0.buildAsync(), seed); p1 = open(await a1.buildAsync(), seed); } catch (e) { p1 = String(e); }
  check(label + ", no title: today's payload", p0 === BASE25, p0);
  check(label + " with a title: &name= last, escaped as the rest", p1 === BASE25 + "&name=" + ENC, p1);
  check(label + ": the seal's cache key moves with the title (a rename re-seals)", a0.src !== a1.src && a1.src.endsWith("&name=" + ENC), [a0.src, a1.src]);
}
const iosSet = a => JSON.parse(Buffer.from(a.text.split("data=")[1], "base64url").toString("utf8")).settings;
const ios0 = SWGTurn.csqttArtifact(INP, "anton48"), ios1 = SWGTurn.csqttArtifact({ ...INP, name: NAME }, "anton48");
check("iPhone (csqtt), no title: no serverName", !("serverName" in iosSet(ios0)), iosSet(ios0));
check("iPhone (csqtt) with a title: settings.serverName, the rest unchanged",
      iosSet(ios1).serverName === NAME && JSON.stringify({ ...iosSet(ios1), serverName: undefined }) === JSON.stringify(iosSet(ios0)), iosSet(ios1));

console.log("\n[3] WDTT links");
const W = { password: "pw&x", endpoint_host: "5.6.7.8", dtls_port: "56000", wg_port: "56001", tun_port: "9000", vk_hash: "H" };
const tv0 = SWGTurn.wdttArtifact(W, "wdttplus", "wdttplus").text, tv1 = SWGTurn.wdttArtifact({ ...W, name: NAME }, "wdttplus", "wdttplus").text;
check("TARVIS / MCRF: name= when titled, nothing else moves", tv1 === tv0 + "&name=" + encodeURIComponent(NAME), [tv0, tv1]);
const q1 = SWGTurn.wdttArtifact({ ...W, name: NAME }, "qwdtt", "qwdtt").text, q0 = SWGTurn.wdttArtifact(W, "qwdtt", "qwdtt").text;
check("qWDTT: name= in, pass= still last", q1.includes("&name=" + encodeURIComponent(NAME) + "&") && q1.endsWith("&pass=pw&x") && !q0.includes("name="), [q0, q1]);
const pj = a => JSON.parse(Buffer.from(a.text.slice("wdtt://".length), "base64").toString("utf8"));
check("PWDTT: the JSON's name", pj(SWGTurn.wdttArtifact({ ...W, name: NAME }, "pwdttilg")).name === NAME && !("name" in pj(SWGTurn.wdttArtifact(W, "pwdttilg"))));
check("iPhone (WDTT): settings.serverName", iosSet(SWGTurn.wdttArtifact({ ...W, name: NAME }, "anton48")).serverName === NAME
      && !("serverName" in iosSet(SWGTurn.wdttArtifact(W, "anton48"))));
check("the colon wdtt:// form has no field: unchanged", SWGTurn.wdttArtifact({ ...W, name: NAME }, "wdtt").text === SWGTurn.wdttArtifact(W, "wdtt").text);

console.log("\n[4] the device screen's helpers");
let pu = readFileSync(path.join(ROOT, "js/peer-ui.js"), "utf8");
const { Store } = await spa("store.js");
Store.nodes = [{ id: "n1", name: "msk-main" }]; Store.fleet = [{ id: "n1", name: "msk-main" }];   // nodeName reads the fleet projection
Store.stats = { n1: { csqtt: [{ iface: "csqtt1", listen: "0.0.0.0:46000", line: "2.5" }], wdtt: [{ iface: "wdtt1", listen: "0.0.0.0:56000" }], node_ips: ["5.6.7.8"] } };
Store.roster = { users: { u1: { name: "Мария" } } };
const peer = { id: "p1", user_id: "u1", title: "Телефон", csqtt_password: "x", wdtt_password: "y" };
let mod;
if (P.helper) {
  // the helper's own module, planted, loaded from a copy next to it (its relative imports resolve the same)
  const anchor = 'line: rb.line || "", version: rb.version || "", name: connTitleOf(peer, user, t) };';
  const { writeFileSync, unlinkSync } = await import("node:fs");
  const tmp = path.join(ROOT, "js", "peer-ui.plant-conn-title.js");
  writeFileSync(tmp, plant(pu, anchor, 'line: rb.line || "", version: rb.version || "" };', "helper"));
  try { mod = await import(new URL("file://" + tmp).href); } finally { unlinkSync(tmp); }
} else mod = await spa("peer-ui.js");
const t1 = { node: "n1", iface: "csqtt1" }, tw = { node: "n1", iface: "wdtt1" };
Store.panelSettings = {};
check("no saved template: the device's title", mod.csqttArtInput(peer, t1).name === "Телефон", mod.csqttArtInput(peer, t1).name);
check("…an untitled device: its user's name", mod.csqttArtInput({ ...peer, title: "" }, t1).name === "Мария");
Store.panelSettings = { conn_title: "" };
check("saved \"\": no title on the card's link", mod.csqttArtInput(peer, t1).name === "" && mod.wdttArtInput(peer, tw).name === "");
Store.panelSettings = { conn_title: "{device} · {node} · {iface}" };
check("a custom template over the node's name and the interface", mod.csqttArtInput(peer, t1).name === "Телефон · msk-main · csqtt1", mod.csqttArtInput(peer, t1).name);
check("…the WDTT input too", mod.wdttArtInput(peer, tw).name === "Телефон · msk-main · wdtt1", mod.wdttArtInput(peer, tw).name);
check("connTitleOf is the maker the inputs use", mod.connTitleOf(peer, { name: "Мария" }, t1) === "Телефон · msk-main · csqtt1");

console.log("\n[5] every other app with a name field");
const { gunzipSync, inflateSync } = await import("node:zlib");
const CONF = "[Interface]\nPrivateKey = cGFuZWwtdGVzdC1wcml2YXRlLWtleS0wMDAwMDAwMDA=\nAddress = 10.8.0.5/32\nDNS = 1.1.1.1\n\n[Peer]\n"
  + "PublicKey = c2VydmVyLXB1YmxpYy1rZXktMDAwMDAwMDAwMDAwMDA=\nAllowedIPs = 0.0.0.0/0\nEndpoint = 203.0.113.7:51820\n";
const TP = { service: "vk-turn-proxy-anton48-56005", listen: "203.0.113.7:56005", connect: "127.0.0.1:51820", wrap_key: "" };
const TPF = { service: "vk-turn-proxy-samosvalishe-56009", listen: "203.0.113.7:56009", connect: "127.0.0.1:51820", wrap_key: "k" };
const T1 = "Телефон Марии";
const art = (tp, enc, cs, title) => SWGTurn.artifact(CONF, tp, "", cs || {}, [], enc, title);
const ios = (a) => JSON.parse(Buffer.from(a.text.split("data=")[1], "base64url").toString("utf8")).settings;
check("VK TURN Proxy: blank server name → the title", ios(art(TP, "anton48", {}, T1)).serverName === T1, ios(art(TP, "anton48", {}, T1)));
check("…its own server name wins", ios(art(TP, "anton48", { serverName: "Frankfurt {port}" }, T1)).serverName === "Frankfurt 56005");
check("…no title, no name: as before", !("serverName" in ios(art(TP, "anton48", {}, ""))) && art(TP, "anton48", {}, "").text === art(TP, "anton48", {}).text);
const ft = a => JSON.parse(Buffer.from(a.text.slice("freeturn://".length), "base64url").toString("utf8"));
check("FreeTurn: blank server name → the title", ft(art(TPF, "freeturn", {}, T1)).name === T1, ft(art(TPF, "freeturn", {}, T1)).name);
check("…its own server name wins", ft(art(TPF, "freeturn", { serverName: "Own" }, T1)).name === "Own");
check("…no title: byte for byte as before", art(TPF, "freeturn", {}, "").text === art(TPF, "freeturn", {}).text && !("name" in ft(art(TPF, "freeturn", {}))));
const rlp = a => JSON.parse(Buffer.from(a.text.slice("rawline://add/".length), "base64url").toString("utf8"));
check("Rawline (its FreeTurn profile): the title", rlp(art(TPF, "rawline", {}, T1)).name === T1 && !("name" in rlp(art(TPF, "rawline", {}))));
const vk = async a => JSON.parse(gunzipSync(Buffer.from((await a.buildAsync()).slice("VKTGZ:".length), "base64")).toString("utf8"));
const TPM = { service: "vk-turn-proxy-MYSOREZ-56007", listen: "203.0.113.7:56007", connect: "127.0.0.1:51820", wrap_key: "" };
check("vktgz: the profile's name is the title", (await vk(art(TPM, "vktgz", {}, T1))).name === T1);
check("…none: «SWG <address>» as before", (await vk(art(TPM, "vktgz", {}, ""))).name === "SWG 10.8.0.5");
// WINGS V: wingsv:// = base64url(0x12 ‖ zlib(Config)); Config.turn = field 3, Turn.title = field 23
const pb = b => { const o = {}; let i = 0; const vi = () => { let r = 0, m = 1, x; do { x = b[i++]; r += (x & 0x7f) * m; m *= 128; } while (x & 0x80); return r; };
  while (i < b.length) { const k = vi(), f = Math.floor(k / 8), w = k & 7; if (w === 0) o[f] = vi(); else if (w === 2) { const n = vi(); o[f] = b.subarray(i, i + n); i += n; } else break; } return o; };
const wturn = async a => { const raw = Buffer.from((await a.buildAsync()).slice("wingsv://".length), "base64url"); return pb(pb(inflateSync(raw.subarray(1)))[3]); };
const TPW = { service: "vk-turn-proxy-WINGS-N-56011", listen: "203.0.113.7:56011", connect: "127.0.0.1:51820", wrap_key: "" };
const wt1 = await wturn(art(TPW, "wingsv", {}, T1)), wt0 = await wturn(art(TPW, "wingsv", {}, ""));
check("WINGS V: its VK TURN profile's Turn.title (field 23) is the title", wt1[23] && Buffer.from(wt1[23]).toString("utf8") === T1, wt1[23] && Buffer.from(wt1[23]).toString("utf8"));
check("…none: no field 23", !(23 in wt0));
const W2 = { password: "pw", endpoint_host: "5.6.7.8", dtls_port: "56000", wg_port: "56001", tun_port: "9000", vk_hash: "H" };
const rw = rlp(SWGTurn.wdttArtifact({ ...W2, name: T1 }, "rawline"));
check("Rawline's WDTT profile: its tag is the title; none: no tag", rw.tag === T1 && !("tag" in rlp(SWGTurn.wdttArtifact(W2, "rawline"))), rw);
const rc = rlp(SWGTurn.csqttArtifact({ ...INP, name: T1 }, "rawline", "2.5"));
check("Rawline's csqtt profile: the same", rc.tag === T1 && !("tag" in rlp(SWGTurn.csqttArtifact(INP, "rawline", "2.5"))), rc);
check("…the same link for the WDTT app keeps no fragment", !SWGTurn.wdttArtifact({ ...W2, name: T1 }, "wdtt").text.includes("#"));
// Rawline on an MRTT server gets its own profile (rawline://add/ + JSON, 1.8.13 card apps), named as its mrtt:// import
// names one: the link's name, else «MRTT <host>» (Rawline mrtt.cpp, RawlineMobile Mrtt.kt)
const rl1 = rlp(SWGTurn.csqttArtifact({ ...INP, name: T1 }, "rawline", "mrtt")), rl0 = rlp(SWGTurn.csqttArtifact(INP, "rawline", "mrtt"));
check("Rawline's MRTT profile: its tag is the title", rl1.tag === T1, rl1);
check("…none: «MRTT <host>», and nothing else in the profile moves", rl0.tag === "MRTT 1.2.3.4"
      && JSON.stringify({ ...rl1, tag: rl0.tag }) === JSON.stringify(rl0), [rl0, rl1]);

console.log("\n[6] the Settings screen (source)");
const RESEED = '      if (typeof (r.data || {}).conn_title === "string") setConnTpl(r.data.conn_title);';
let ss = readFileSync(path.join(ROOT, "js/screen-settings.js"), "utf8");
if (P.reseed) ss = plant(ss, RESEED, "", "reseed");
if (P.poll) ss = plant(plant(ss, RESEED, "", "poll"), "    await Store.poll();\n    // Re-seed the scan-guard allowlist",
  "    await Store.poll();\n    setConnTpl(connOf(Store.panelSettings || {}));\n    // Re-seed the scan-guard allowlist", "poll");
check("the field starts from the stored template, absent → the maker's own default",
  ss.includes('  const connOf = s => s.conn_title == null ? (typeof SWGTurn !== "undefined" ? SWGTurn.connTitleDefault : "") : s.conn_title;')
  && ss.includes("  const connSaved = connOf(ps);\n  const [connTpl, setConnTpl] = useState(connSaved);"));
const saveFn = ss.slice(ss.indexOf("  const save = async () => {\n    // Progress lives on the confirm-modal button"));
const saveBody = saveFn.slice(0, saveFn.indexOf("\n  };\n"));
check("…and is set from the stored one after a save (a tab stored as a space would leave it «unsaved» for ever)",
  saveBody.includes('      if (!r.ok) return setMsg({ ok: false, t: srvText(r) || T("Failed to save.") });\n'
    + "      // The title as the panel stored it") && saveBody.includes(RESEED));
check("…from the save's own reply, never from a poll (the poll after a save can still be the old settings)",
  (ss.match(/setConnTpl\(/g) || []).length === 1 && saveBody.indexOf("setConnTpl(") > -1
    && saveBody.indexOf("setConnTpl(") < saveBody.indexOf("await Store.poll()"),
  (ss.match(/setConnTpl\(/g) || []).length + " setConnTpl call(s); in save() at " + saveBody.indexOf("setConnTpl(") + ", its first poll at " + saveBody.indexOf("await Store.poll()"));

done(PERTURBED, Object.keys(P).filter(k => P[k]).join(","));
