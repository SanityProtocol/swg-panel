/* Self-test — live streams in the list a server's online count opens (1.8.13 card 7, docs/ONLINE-STREAMS-PLAN.md §4; the
 * node's half: tests/online_streams_node_selftest.py). The cards keep today's count; the list (hover bubble, a phone's sheet)
 * gets the server's total in its header, each device's streams on its row, the devices with streams it did not list, and
 * «other clients» for the rest.
 *
 *  [1] WDTT / csqtt (selfStreams): a device's streams by its password, from the card's OWN row; a device online through the
 *      failover mirror reads «—» on the primary's card (its streams are the mirror's); an idle device with streams here is
 *      added, one that is cut off (blocked, or expired) is not: its streams stay «other clients»; a password the roster does not hold, and the owner's, stay «other clients»; bad values never count; a node
 *      that is not live: null (its last report is not now)
 *  [2] MRTT: the total alone — the rows are today's, no device number, no «other clients»
 *  [3] a server that says nothing (no key, a wrong type): null — the list as today
 *  [4] hackdiaz (turnStreams): by the device's address on the interface the proxy forwards to; "other" and unknown addresses
 *      stay «other clients»; the 30-minute note
 *  [5] the bubble (OnlPop), English and Russian: the header's total, a number or «—» per row, «other clients», the note; with
 *      no streams it is today's (no column, no class)
 *  [6] the phone's sheet: the title's total, each device's streams in place of «how long ago», «other clients» in the list
 *  [7] the cards: the corner keeps today's count, the list gets the streams; a node not live: today's list; the failover
 *      mirror's card has no list (every target names the primary)
 *  [8] a busy server: the bubble draws today's first 10 and then the added devices (up to 10, the rest as «and N more»),
 *      the phone's sheet its first 20 and then them; the bubble's «view all» counts today's rows, the sheet's «and N more»
 *      every row not drawn
 *
 * Run: node tests/spa_online_streams_selftest.mjs
 *        --perturb <ownrow|union|cutoff|mrtt|other|header|sheet|count|absent|stale|cap|footer|addcut> → RED
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { spawnSync } from "node:child_process";
import { ROOT, check, done } from "./spa_env.mjs";

// The language is picked when i18n.js is imported: the Russian checks run in a child started with --ru.
const RU = process.argv.includes("--ru");
if (RU) globalThis.localStorage.getItem = k => (k === "swg-lang" ? "ru" : null);
const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  // the list reads every failover member's report for the interface, not the card's own
  ownrow: ["views.js", '  const idx = streamIdx(), key = kind === "csqtt" ? "csqtt_password" : "wdtt_password", pws = row.passwords || {};',
           '  const idx = streamIdx(), key = kind === "csqtt" ? "csqtt_password" : "wdtt_password", pws = Object.assign({}, ...Object.values(Store.stats).flatMap(x => (x[kind] || []).filter(e => e.iface === row.iface).map(e => e.passwords || {})));'],
  union: ["views.js", "    if (!add) continue;\n    seen.add(k);\n    rows.push(", "    if (!add || true) continue;\n    seen.add(k);\n    rows.push("],
  // a blocked device's streams, still open on the server, get a row with its name
  cutoff: ["views.js", "return p && !p.disabled && !p.expired ? { p, ip:", "return p ? { p, ip:"],
  mrtt: ["views.js", '  if (kind === "csqtt" && row.line === "mrtt") return', '  if (false) return'],
  other: ["views.js", "other: Math.max(0, total - listed), perDev: true", "other: 0, perDev: true"],
  header: ["views.js", '${title} · ${n}${st ? " · " + plural(st.total, "stream") : null} →', "${title} · ${n} →"],
  sheet: ["views.js", '    : st && st.perDev ? (r.streams ? plural(r.streams, "stream") : "—")\n', ""],
  count: ["turn.js", 'rows=${s ? s.rows : conn} count=${conn.length} st=${s ? s.st : undefined} trigger=${c => html`<b class="oncount on">${c}</b>`}/>`; })()}',
          'rows=${s ? s.rows : conn} st=${s ? s.st : undefined} trigger=${c => html`<b class="oncount on">${c}</b>`}/>`; })()}'],
  absent: ["views.js", "  if (!_isCount(total)) return null;\n  if (kind", "  if (!_isCount(total)) return { rows: conn, st: { total: 0, other: 0, perDev: true, note: false } };\n  if (kind"],
  // a node that is not live still lends its last report to the list
  stale: ["views.js", "  if (nodeStale(node)) return null;\n", ""],
  // the added devices cut off behind a busy server's own rows
  cap: ["views.js", "return add.length ? rows.filter(r => !r.added).slice(0, cap).concat(add.slice(0, cap)) : rows.slice(0, cap); };",
        "return rows.slice(0, cap); };"],
  // the bubble's «view all» counts the added devices too
  // the added devices past the bubble's 10 are cut with nothing said
  addcut: ["views.js", "    ${addCut ? html`<div class=\"onrow faint\">${T(\"and {n} more\", { n: addCut })}</div>` : null}\n", ""],
  footer: ["views.js", "${today.length > 10 ? html`<a class=\"onpop-viewall\" href=\"#/connections\" onClick=${openLiveTab(tab)}>${T(\"view all {n} connections →\", { n: today.length })}",
           "${rows.length > 10 ? html`<a class=\"onpop-viewall\" href=\"#/connections\" onClick=${openLiveTab(tab)}>${T(\"view all {n} connections →\", { n: rows.length })}"],
};
// a plant edits a COPY beside the original, imported in its place; turn.js imports ./views.js, so a views plant copies both
const made = [];
async function mod(name) {
  if (!MODE) return import(pathToFileURL(path.join(ROOT, "js", name)).href);
  const [file, old, nu] = PLANTS[MODE];
  const tag = "__perturbed_ost_" + process.pid + "_";   // per process: the plant runs go side by side in one tree
  const copy = (f, edit) => { let s = fs.readFileSync(path.join(ROOT, "js", f), "utf8"); s = edit(s);
    const p = path.join(ROOT, "js", tag + f); fs.writeFileSync(p, s); made.push(p); return p; };
  const plant = s => { if (s.split(old).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing"); return s.replace(old, nu); };
  const vp = copy("views.js", s => file === "views.js" ? plant(s) : s);
  if (name === "views.js") return import(pathToFileURL(vp).href);
  const tp = copy("turn.js", s => { s = s.split('from "./views.js"').join('from "./' + tag + 'views.js"'); return file === "turn.js" ? plant(s) : s; });
  return import(pathToFileURL(tp).href);
}
let V, TU;
try { V = await mod("views.js"); TU = await mod("turn.js"); } finally { made.forEach(p => fs.rmSync(p, { force: true })); }
const { Store } = await import(pathToFileURL(path.join(ROOT, "js", "store.js")).href);
const UI = await import(pathToFileURL(path.join(ROOT, "js", "ui.js")).href);
const I = await import(pathToFileURL(path.join(ROOT, "js", "i18n.js")).href);
if (RU) await I.loadLang();
const { options } = await import(pathToFileURL(path.join(ROOT, "vendor", "preact.module.js")).href);

document.documentElement.dataset = { ui: "" };
const ck = RU ? () => {} : check;   // the child reports only its Russian checks
const render = (C, props) => { if (options.__r) options.__r({ __c: { setState() {}, props } }); return C(props); };
const text = v => { const out = []; const w = x => { if (x == null || x === false || x === true) return; if (Array.isArray(x)) return x.forEach(w);
  if (typeof x === "object") { if (x.props) w(x.props.children); return; } out.push(String(x)); }; w(v); return out.join(""); };
const find = (v, pick, out = []) => { if (!v || typeof v !== "object") return out; if (Array.isArray(v)) { v.forEach(x => find(x, pick, out)); return out; }
  if (v.props) { if (pick(v)) out.push(v); find(v.props.children, pick, out); } return out; };
const cls = v => (v.props && (v.props.class || v.props.className)) || "";

// ── the fleet: n1 runs a WDTT, a csqtt, an MRTT and a hackdiaz proxy on awg0; n1's WDTT has a failover mirror on n2 ──
const SVC = "vk-turn-proxy-samosvalishe-56009";
const wt = (ip, on, o = {}) => ({ node: "n1", iface: "wdtt1", ip, online: on, type: "wdtt", ...o });
const P = (id, title, name, o) => ({ id, title, name, unassigned: false, lastHandshakeAge: o.age ?? null, targets: o.targets, ...o.x });
Store.recon = { peers: [
  P("p1", "Anna's phone", "Anna", { age: 5, x: { wdtt_password: "pwA" }, targets: [wt("10.66.66.2", true)] }),
  P("p2", "Dmitry's laptop", "Dmitry", { age: 10, x: { wdtt_password: "pwB" }, targets: [wt("10.66.66.5", true)] }),
  P("p3", "Olga's phone", "Olga", { x: { wdtt_password: "pwC" }, targets: [wt("10.66.66.9", false)] }),             // idle: not online, streams here
  P("p4", "Gleb's phone", "Gleb", { age: 20, x: { wdtt_password: "pwD" }, targets: [wt("10.66.66.4", true)] }),     // online, no stream reported
  P("p5", "Boris's phone", "Boris", { x: { wdtt_password: "pwE", disabled: true }, targets: [wt("10.66.66.10", false)] }),   // blocked: its app still holds streams
  P("p6", "Zoya's phone", "Zoya", { x: { wdtt_password: "pwG", expired: true }, targets: [wt("10.66.66.11", false)] }),     // its access date passed: the same
  P("pf", "Vera's phone", "Vera", { age: 3, x: { wdtt_password: "pwF" }, targets: [wt("10.66.66.7", true, { served: "n2" })] }),   // online on the mirror
  P("q1", "Maria's phone", "Maria", { age: 4, x: { csqtt_password: "cA" }, targets: [{ node: "n1", iface: "csqtt1", ip: "10.66.67.3", online: true, type: "csqtt" }] }),
  P("m1", "Lena's phone", "Lena", { age: 4, x: { csqtt_password: "mA" }, targets: [{ node: "n1", iface: "mrtt1", ip: "10.66.68.2", online: true, type: "csqtt" }] }),
  P("h1", "Ksenia's phone", "Ksenia", { age: 2, targets: [{ node: "n1", iface: "awg0", ip: "10.8.0.5/32", online: true, viaTurn: SVC }] }),
  P("h2", "Kirill's laptop", "Kirill", { age: 8, targets: [{ node: "n1", iface: "awg0", ip: "10.8.0.14/32", online: true, viaTurn: SVC }] }),
  P("h3", "Artem's phone", "Artem", { targets: [{ node: "n1", iface: "awg0", ip: "10.8.0.11/32", online: false }] }),   // not seen via the proxy, streams there
] };
const W1 = { iface: "wdtt1", active: "active", streams: 25, passwords: { pwA: { streams: 12 }, pwB: { streams: 5 }, pwC: { streams: 3, ip: "10.66.66.9" },
  pwD: {}, pwX: { streams: 1 }, pwE: { streams: 2 }, pwG: { streams: 1 }, pwBad: { streams: "9" } } };   // pwX: listed, in no roster device · owner's 1: only in the total
const W2 = { iface: "wdtt1", active: "active", streams: 4, passwords: { pwF: { streams: 4 } } };   // the mirror's own report
const C1 = { iface: "csqtt1", line: "2.5", streams: 7, passwords: { cA: { streams: 7 } } };
const M1 = { iface: "mrtt1", line: "mrtt", streams: 14, passwords: { mA: {} } };
const TP = { service: SVC, connect: "127.0.0.1:51820", streams_by: { "10.8.0.5": 16, "10.8.0.11": 8, "10.9.9.9": 1, other: 4, bad: -2 } };

Store.stats = { n1: { wdtt: [W1], csqtt: [C1, M1], turn_proxies: [TP] }, n2: { wdtt: [W2] } };   // n2: n1's failover mirror
Store.recon.nodeStatus = { n1: "live", n2: "live" };

// [1]
const connW = V.wdttConnRows("n1", "wdtt1");
const sW = V.selfStreams("wdtt", "n1", W1, connW);
const by = r => Object.fromEntries(((r && r.rows) || []).map(x => [x.title, x.streams]));
ck("[1] today's rows keep their order, each with its streams", sW && sW.rows.slice(0, connW.length).map(r => r.title).join() === connW.map(r => r.title).join()
  && by(sW)["Anna's phone"] === 12 && by(sW)["Dmitry's laptop"] === 5, by(sW));
ck("[1] online, no stream reported here: null («—»)", sW && by(sW)["Gleb's phone"] === null, by(sW));
ck("[1] online through the mirror: «—» on the primary's card (its streams are the mirror's)", sW && by(sW)["Vera's phone"] === null, by(sW));
ck("[1] an idle device with streams here is added, last", sW && sW.rows.length === connW.length + 1 && sW.rows[sW.rows.length - 1].title === "Olga's phone"
  && sW.rows[sW.rows.length - 1].streams === 3 && sW.rows[sW.rows.length - 1].ip === "10.66.66.9", sW && sW.rows.map(r => [r.title, r.streams]));
ck("[1] a blocked or expired device whose streams are still open gets no row", sW && !sW.rows.some(r => /Boris|Zoya/.test(r.title)), sW && sW.rows.map(r => r.title));
ck("[1] the rest of the total is «other clients» (a password no device holds, a cut-off device's, the owner's, never a bad value)",
  sW && sW.st.total === 25 && sW.st.other === 5 && sW.st.perDev && !sW.st.note, sW && sW.st);
const sC = V.selfStreams("csqtt", "n1", C1, V.wdttConnRows("n1", "csqtt1"));
ck("[1] csqtt 2.6: by its csqtt password", sC && by(sC)["Maria's phone"] === 7 && sC.st.other === 0, sC);

// [2]
const connM = V.wdttConnRows("n1", "mrtt1");
const sM = V.selfStreams("csqtt", "n1", M1, connM);
ck("[2] MRTT: the total alone; the rows are today's", sM && sM.st.total === 14 && !sM.st.perDev && sM.st.other === 0 && sM.rows === connM, sM);

// [3]
ck("[3] no `streams`: null", V.selfStreams("wdtt", "n1", { passwords: { pwA: { streams: 3 } } }, connW) === null);
ck("[3] a wrong type: null", V.selfStreams("wdtt", "n1", { streams: "25", passwords: {} }, connW) === null
  && V.turnStreams("n1", "awg0", { streams_by: [1] }, []) === null && V.turnStreams("n1", "awg0", { service: SVC }, []) === null);

// [4]
const connH = V.turnConnRows("n1", "awg0", SVC);
const sH = V.turnStreams("n1", "awg0", TP, connH);
ck("[4] by address (the /32 left off): a device's streams, «—» for one with none", sH && by(sH)["Ksenia's phone"] === 16 && by(sH)["Kirill's laptop"] === null, by(sH));
ck("[4] a device on the interface with streams the list did not name: added", sH && by(sH)["Artem's phone"] === 8, by(sH));
ck("[4] other and an address no device holds: «other clients»; the note", sH && sH.st.total === 29 && sH.st.other === 5 && sH.st.note === true, sH && sH.st);

// [5] the bubble
const T = I.T;
const pop = (rows, st, count) => render(V.OnlPop, { peer: true, title: T("Connected to this WDTT server"), rows, count, st, cls: "ifc-conn", trigger: c => c });
let b = pop(sW.rows, sW.st, connW.length);
let tx = text(b.props.children);
ck("[5] EN header: today's count, then the server's streams", tx.includes("Connected to this WDTT server · 4 · 25 streams →"), tx.slice(0, 120));
ck("[5] EN rows: «12 streams», «—»", tx.includes("12 streams") && tx.includes("—") && tx.includes("3 streams"), tx);
ck("[5] EN «other clients · 5 streams»", tx.includes("other clients") && tx.includes("5 streams"), tx);
ck("[5] the bubble carries the column's class", b.props.popCls === "st", b.props.popCls);
const bh = pop(sH.rows, sH.st, connH.length);
ck("[5] hackdiaz: the 30-minute note", text(bh.props.children).includes("hackdiaz holds a dropped stream for up to 30 min"), text(bh.props.children));
const bm = pop(sM.rows, sM.st, connM.length);
const tm = text(bm.props.children);
ck("[5] MRTT: the header's total, no number on a row, no «other clients»", tm.includes("· 1 · 14 streams →") && !find(bm.props.children, v => cls(v).includes("on-ct")).length
  && !tm.includes("other clients"), tm);
const b0 = pop(connW, undefined, connW.length);
ck("[5] no streams: today's list — no column, no class, no total", b0.props.popCls === undefined && !find(b0.props.children, v => cls(v).includes("on-ct")).length
  && text(b0.props.children).includes("Connected to this WDTT server · 4 →"), [b0.props.popCls, text(b0.props.children)]);

// [6] the phone's sheet
document.documentElement.dataset.ui = "m";
let opened = null;
UI.setModalRenderer(stack => { opened = stack[stack.length - 1]; });
const sheetOf = (rows, st, count) => { const tap = pop(rows, st, count); tap.props.onClick({ stopPropagation() {}, preventDefault() {} });
  return opened ? render(opened.type, opened.props) : null; };
let sh = sheetOf(sW.rows, sW.st, connW.length);
let side = sh ? find(sh.props.children, v => cls(v) === "onsheet-side").map(text) : [];
ck("[6] the sheet's title: today's count and the streams", sh && sh.props.title === "Connected to this WDTT server · 4 · 25 streams", sh && sh.props.title);
ck("[6] each device's streams in place of how long ago; «—»; «other clients» in the list",
  side.includes("12 streams") && side.includes("—") && side.includes("5 streams") && text(sh.props.children).includes("other clients"), side);
const shm = sheetOf(sM.rows, sM.st, connM.length);
ck("[6] MRTT: the title's total, the rows as today (how long ago)", shm && shm.props.title.endsWith("· 1 · 14 streams")
  && !text(shm.props.children).includes("streams"), shm && [shm.props.title, text(shm.props.children)]);
document.documentElement.dataset.ui = "";

// Russian (the child)
if (RU) {
  b = pop(sW.rows, sW.st, connW.length);
  tx = text(b.props.children);
  check("[5] RU header and rows: «25 потоков», «12 потоков», «5 потоков», «3 потока», «другие клиенты»",
    tx.includes("· 4 · 25 потоков →") && tx.includes("12 потоков") && tx.includes("5 потоков") && tx.includes("3 потока") && tx.includes("другие клиенты"), tx);
  check("[5] RU hackdiaz note", text(pop(sH.rows, sH.st, connH.length).props.children).includes("У hackdiaz оборванный поток держится до 30 мин"),
    text(pop(sH.rows, sH.st, connH.length).props.children));
  document.documentElement.dataset.ui = "m";
  sh = sheetOf(sW.rows, sW.st, connW.length);
  check("[6] RU sheet title", sh && sh.props.title === "Подключены к этому серверу WDTT · 4 · 25 потоков", sh && sh.props.title);
  process.exit(0);
}
const kid = spawnSync(process.execPath, [new URL(import.meta.url).pathname, "--ru", ...(MODE ? ["--perturb", MODE] : [])], { encoding: "utf8" });
const kidLines = (kid.stdout || "").split("\n").filter(l => l.startsWith("  PASS ") || l.startsWith("  FAIL "));
kidLines.forEach(l => console.log(l));
check("[5] the Russian run ran", kid.status === 0 && kidLines.length === 3, (kid.stderr || "").slice(0, 300));
kidLines.filter(l => l.startsWith("  FAIL ")).forEach(l => check("(RU) " + l.slice(7, 90), false));

// [7] the cards: the corner keeps today's count, the list gets the streams
Store.recon.nodeStatus = { n1: "live", n2: "live" };
Store.nodes = [{ id: "n1", turn_manage: true, wdtt_cfg: { wdtt1: {} }, csqtt_cfg: { csqtt1: {} } }];
Store.stats = { n1: { wdtt: [W1], csqtt: [C1], turn_proxies: [TP] } };
Store.describe = { n1: { awg0: { listen_port: 51820 } } };
let card = null;
try { card = render(TU.WdttCard, { node: "n1", w: W1, reorder: null }); } catch (e) { ck("[7] the WDTT card renders", false, String(e && e.stack || e).slice(0, 300)); }
const onl = card ? find(card, v => v.type === V.OnlPop)[0] : null;
ck("[7] WDTT card: the corner is today's count (4), its list has the added device and the streams",
  !!onl && onl.props.count === 4 && onl.props.rows.length === 5 && onl.props.st && onl.props.st.total === 25, onl && { count: onl.props.count, rows: onl.props.rows.length, st: onl.props.st });
let ccard = null;
try { ccard = render(TU.CsqttCard, { node: "n1", c: C1, reorder: null }); } catch (e) { ck("[7] the csqtt card renders", false, String(e && e.stack || e).slice(0, 300)); }
const conl = ccard ? find(ccard, v => v.type === V.OnlPop)[0] : null;
ck("[7] csqtt card: its own row's streams", !!conl && conl.props.st && conl.props.st.total === 7 && conl.props.count === 1, conl && conl.props.st);
// a node that is not live: its last report is not now — while the mirror serves its devices, the primary's card still counts
// them, and its list must not take the dead box's streams
Store.recon.nodeStatus = { n1: "stale", n2: "live" };
ck("[7] a node not live: no streams from its last report", V.selfStreams("wdtt", "n1", W1, connW) === null
  && V.selfStreams("csqtt", "n1", M1, connM) === null && V.turnStreams("n1", "awg0", TP, connH) === null);
let scard = null;
try { scard = render(TU.WdttCard, { node: "n1", w: W1, reorder: null }); } catch (e) { ck("[7] the WDTT card renders (node not live)", false, String(e && e.stack || e).slice(0, 300)); }
const sonl = scard ? find(scard, v => v.type === V.OnlPop)[0] : null;
ck("[7] …its card: today's list", !!sonl && sonl.props.st === undefined && sonl.props.count === 4 && sonl.props.rows.length === 4, sonl && { st: sonl.props.st, rows: sonl.props.rows.length });
Store.recon.nodeStatus = { n1: "live", n2: "live" };
// the mirror's own card: every target names the primary, so it has no online count and no list (plan §12 note 2)
Store.nodes = Store.nodes.concat([{ id: "n2", turn_manage: true, wdtt_cfg: { wdtt1: {} } }]);
Store.describe.n2 = { awg0: { listen_port: 51820 } };
let mcard = null;
try { mcard = render(TU.WdttCard, { node: "n2", w: W2, reorder: null }); } catch (e) { ck("[7] the mirror's WDTT card renders", false, String(e && e.stack || e).slice(0, 300)); }
ck("[7] the mirror's card: no list (as today)", !!mcard && !find(mcard, v => v.type === V.OnlPop).length);

// [8] a busy server: today's first rows as today, the added devices after them, never cut off
const today = k => Array.from({ length: k }, (_, i) => ({ title: "dev" + i, user: "u" + i, ip: "10.66.66." + (20 + i), lastAge: i, streams: 1 }));
const added = k => Array.from({ length: k }, (_, i) => ({ title: "idle" + i, user: "v" + i, ip: "10.66.66." + (100 + i), lastAge: null, streams: 3, added: true }));
const ST = (rows) => ({ total: rows.reduce((a, r) => a + r.streams, 0), other: 0, perDev: true, note: false });
const drawn = v => find(v.props.children, x => cls(x) === "onrow" || cls(x) === "onrow un").map(text);
let r8 = today(12).concat(added(1));
let b8 = pop(r8, ST(r8), 12);
let d8 = drawn(b8);
ck("[8] 12 online + 1 added: the bubble draws today's first 10, then the added device", d8.length === 11 && d8[10].startsWith("idle0") && d8[9].startsWith("dev9"), d8.map(x => x.slice(0, 8)));
ck("[8] …«view all» counts today's 12", text(b8.props.children).includes("view all 12 connections"), text(b8.props.children).slice(-80));
r8 = today(10).concat(added(2));
b8 = pop(r8, ST(r8), 10);
ck("[8] 10 online + 2 added: all 12 drawn, no «view all» (as today for 10)", drawn(b8).length === 12 && !text(b8.props.children).includes("view all"),
  [drawn(b8).length, text(b8.props.children).slice(-80)]);
r8 = today(3).concat(added(13));
b8 = pop(r8, ST(r8), 3);
ck("[8] 3 online + 13 added (e.g. devices that left a hackdiaz proxy, its streams held 30 min): 3 + 10 drawn, «and 3 more»",
  drawn(b8).length === 13 && text(b8.props.children).includes("and 3 more") && !text(b8.props.children).includes("view all"),
  [drawn(b8).length, text(b8.props.children).slice(-80)]);
document.documentElement.dataset.ui = "m";
r8 = today(25).concat(added(1));
const sh8 = sheetOf(r8, ST(r8), 25);
const rows8 = sh8 ? find(sh8.props.children, v => cls(v).startsWith("onsheet-row")).map(text) : [];
ck("[8] the phone's sheet: its first 20, then the added device, «and 5 more»", rows8.length === 21 && rows8[20].includes("idle0")
  && text(sh8.props.children).includes("and 5 more"), [rows8.length, sh8 && text(sh8.props.children).slice(-60)]);
document.documentElement.dataset.ui = "";

done(MODE, MODE);
