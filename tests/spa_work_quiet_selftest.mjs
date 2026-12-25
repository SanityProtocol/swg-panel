/* Self-test: the operator app while a server is being worked on (card quiet-work-1814).
 *
 * The panel puts one word on a node's record while its box is updated, re-installed, converted or uninstalled, and for two
 * minutes after a good end (`work`, tests/work_quiet_panel_selftest.py). This gates what the app makes of it: the warnings the
 * work causes give way to one calm line, and nothing else does.
 *
 *  [1] devices   not seen on a server being worked on = "working", never missing / restricted / misplaced / unknown; one that is
 *                seen keeps its word; its other server speaks for it; without the word everything is as before
 *  [2] lines     servers doing the same share one line, each word has its sentence, what runs goes first; "starting", a failed
 *                update and a server at rest have none; every sentence is in the Russian catalog
 *  [3] health    CPU, memory and load are the work's; a full disk is not
 *  [4] mesh      a link with either end worked on is connecting, not down; the other links are not touched
 *  [5] cards     the tag while it runs; none after it, none for "starting"
 *  [6] services  no reading of the panel's own services is not "all well": a silenced warning stays silenced
 *
 * Run: node tests/spa_work_quiet_selftest.mjs      --perturb <x> → RED:
 *     hides rollup other always split first starting english disk load meshdown meshall settag unsilence nullwell
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {   // name: [file, anchor, replacement]
  hides: ["reconcile.js", "const WORK_HIDES = { unknown: 1, dangling: 1,", "const WORK_HIDES = { unknown: 1,"],
  rollup: ["reconcile.js", 'targets.every(d => d.status === "working") ? "working" : "unknown"', 'false ? "working" : "unknown"'],
  other: ["reconcile.js", '=== "live" && d.status !== "working");', '=== "live");'],
  always: ["reconcile.js", "(cfg.work && cfg.work[n] && WORK_HIDES[st])", "(WORK_HIDES[st])"],
  split: ["js/ui.js", 'k = first ? n.id : workKey(w);', 'k = n.id;'],
  first: ["js/ui.js", ".sort((a, b) => inProc(b[1].w) - inProc(a[1].w))", ".sort((a, b) => inProc(a[1].w) - inProc(b[1].w))"],
  starting: ["js/util.js", 'n.work !== "starting"', "true"],
  english: ["js/lang/ru.js", '  "*{v1}* are being updated.": "*{v1}* обновляются.",\n', ""],
  disk: ["js/screen-nodes.js", "export function healthAlerts(health, work) {\n", "export function healthAlerts(health, work) {\n  if (work) return [];\n"],
  load: ["js/screen-nodes.js", "  if (work) return out;\n  const ncpu", "  const ncpu"],
  meshdown: ["js/views.js", 'coming && s === "down" ? "connecting" : s', "s"],
  meshall: ["js/views.js", "const coming = eitherWork(nodeId, peer)", "const coming = true"],
  unsilence: ["js/screen-overview.js", "  if (Store.servicesHeld) return;", "  if (false) return;"],
  nullwell: ["js/store.js", "this.servicesHeld = d.panel_services === null;", "this.servicesHeld = false;"],
  unlock: ["js/store.js", 'hooks.vaultKeyCached && hooks.vaultKeyCached() ? "|open" : ""', '""'],
  keyread: ["js/crypto.js", "(n.missing_ifaces || {})[ifn] || (n.work_keys || {})[ifn];", "(n.missing_ifaces || {})[ifn];"],
  settag: ["js/ui.js", "export const workRuns = n => inProc(workWord(n));", "export const workRuns = n => !!workWord(n);"],
};
if (MODE && !PLANTS[MODE]) { console.log("unknown perturbation " + MODE); process.exit(2); }
// A copy of the app, so a plant reaches every module that imports the planted one.
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "work-quiet-"));
process.on("exit", () => fs.rmSync(dir, { recursive: true, force: true }));
for (const f of ["js", "reconcile.js", "vendor"]) fs.cpSync(path.join(ROOT, f), path.join(dir, f), { recursive: true });
if (MODE) {
  const [f, a, b] = PLANTS[MODE], p = path.join(dir, f), s = fs.readFileSync(p, "utf8");
  if (s.split(a).length !== 2) { console.log("PLANT ANCHOR MISSING — this run would measure nothing: " + a); process.exit(1); }
  fs.writeFileSync(p, s.replace(a, () => b));
}
globalThis.localStorage = { getItem: k => (k === "swg-lang" ? "ru" : null), setItem: () => {}, removeItem: () => {} };
const mod = f => import(pathToFileURL(path.join(dir, f)).href);
const I = await mod("js/i18n.js"); await I.loadLang();
const { Store } = await mod("js/store.js");
const { reconcile } = await mod("reconcile.js");
const U = await mod("js/ui.js"), V = await mod("js/views.js"), N = await mod("js/screen-nodes.js");
const flat = x => Array.isArray(x) ? x.map(flat).join("") : x && typeof x === "object" && x.props
  ? (typeof x.type === "function" && x.type === U.WorkLine ? flat(U.WorkLine(x.props)) : flat(x.props.children)) : x == null || x === true || x === false ? "" : String(x);

console.log("[1] devices");
const now = Date.now(), S = Math.floor(now / 1000);
const T1 = { node: "n1", iface: "wg0", ip: "10.9.0.2/32", type: "wg" }, T2 = { node: "n2", iface: "wg0", ip: "10.8.0.2/32", type: "wg" };
const seenPeer = { public_key: "PK", online: true, handshake_age: 5, allowed_ips: "10.9.0.2/32", rx: 1, tx: 1 };
const run = ({ targets = [T1], n1 = [], n2 = [], sub = "10.9.0.1/24", age = 0, work }) => reconcile(
  { version: 1, users: { u: { id: "u", name: "Ann" } }, peers: { p: { id: "p", user_id: "u", pubkey: "PK", created_at: S - 3600, targets } } },
  { n1: { generated_at: S - age, interfaces: n1 === null ? {} : { wg0: { meta: { address: sub, subnet: sub }, peers: n1 } } },
    n2: { generated_at: S, interfaces: { wg0: { meta: { address: "10.8.0.1/24" }, peers: n2 } } } },
  now, { nodeSeen: { n1: S - age, n2: S }, ...(work ? { work: { n1: work } } : {}) }).peers[0];
const st = p => p.status + "/" + p.targets.map(t => t.status).join();
check("(fixture) at rest: missing, and unknown when the server is silent", st(run({})) === "dangling/dangling" && st(run({ age: 90 })) === "unknown/unknown", [st(run({})), st(run({ age: 90 }))]);
check("not on its interface while the server is worked on: waiting", st(run({ work: "updating" })) === "working/working", st(run({ work: "updating" })));
check("…its interface gone too", st(run({ n1: null, work: "converting-docker" })) === "working/working", st(run({ n1: null, work: "converting-docker" })));
check("…the server silent", st(run({ age: 90, work: "updating" })) === "working/working", st(run({ age: 90, work: "updating" })));
check("…and the reason says so, in Russian", /сервер обновляется или переносится/.test(run({ work: "updating" }).reason || ""), run({ work: "updating" }).reason);
check("one that is seen keeps its word", st(run({ n1: [seenPeer], work: "updating" })) === st(run({ n1: [seenPeer] })) && !/working/.test(st(run({ n1: [seenPeer], work: "updating" }))), st(run({ n1: [seenPeer], work: "updating" })));
const two = w => run({ targets: [T1, T2], n2: [{ ...seenPeer, allowed_ips: "10.8.0.2/32" }], work: w });
check("(fixture) on two servers, missing on one: partial", two().status === "partial", st(two()));
check("its other server speaks for it: not partial while the first is worked on", two("updating").status === "online" && two("updating").targets[0].status === "working", st(two("updating")));

console.log("\n[2] lines");
const n = (id, work, extra) => ({ id, name: id, status: "online", ...(work ? { work } : {}), ...extra });
const lines = (...ns) => U.workLines(ns).map(flat);
const L = lines(n("hel", "updated"), n("msk", "updating"), n("rest"), n("spb", "updating"), n("new", "starting"));
check("one line for the two that update, one for the one that is done; the running one first", L.length === 2 && L[0].startsWith("msk, spb обновляются.") && L[1].startsWith("hel обновлён."), L);
check("the approved words", lines(n("msk", "updating"))[0] === "msk обновляется. Соединения через этот сервер могут ненадолго прерываться." && lines(n("msk", "updated"))[0] === "msk обновлён. Проверяем, что всё снова работает.", [lines(n("msk", "updating")), lines(n("msk", "updated"))]);
check("nothing for \"starting\", for a server at rest, for none", !lines(n("a", "starting"), n("b")).length && !lines().length, lines(n("a", "starting"), n("b")));
const WORDS = ["updating", "reinstalling", "converting-docker", "converting-bare", "uninstalling", "updated", "reinstalled", "reinstalled-updated", "converted-docker", "converted-bare"];
for (const w of WORDS) { const one = lines(n("aa", w)), many = lines(n("aa", w), n("bb", w));
  check("\"" + w + "\": a sentence for one server and for two, all of it Russian", one.length === 1 && many.length === 1 && many[0].startsWith("aa, bb ") && !/[A-Za-z]{3,}/.test((one[0] + many[0]).replace(/Docker/g, "")), [one, many]); }
const fresh = lines(n("aa", "reinstalling", { status: "dangling" }));
check("a server that never reported is being installed, and nothing is said of its connections", fresh.length === 1 && fresh[0] === "aa устанавливается.", fresh);
check("an uninstall promises nothing", lines(n("aa", "uninstalling"))[0] === "aa удаляется.", lines(n("aa", "uninstalling")));

console.log("\n[3] health");
const G = 1e9, H = { ncpu: 1, load1: 9, load5: 9, load15: 9, load: [9, 9, 9], cpu_pct: 99, mem: { total: G, used: 0.99 * G }, disk: [{ mount: "/", total: G, used: 0.99 * G }] };
const al = w => N.healthAlerts(H, w).length;
check("(fixture) at rest: more than the disk", al() > 1, N.healthAlerts(H));
check("while it is worked on: the disk alone", al("updating") === 1, N.healthAlerts(H, "updating"));

console.log("\n[4] mesh");
Store.nodes = ["a", "b", "c"].map(id => ({ id, name: id, status: "online", mesh_peers: ["a", "b", "c"].filter(x => x !== id).map(peer => ({ peer, iface: "m" + peer })) }));
Store.describe = Object.fromEntries(["a", "b", "c"].map(id => [id, Object.fromEntries(["a", "b", "c"].filter(x => x !== id).map(x => ["m" + x, { handshake_age: 10 }]))]));
Store.recon = { ...(Store.recon || {}), nodeStatus: { a: "live", b: "stale", c: "stale" }, peers: [], users: [] };
const link = (id, peer) => { const p = V.meshHealth(id).peers.find(x => x.peer === peer); return p.in + "/" + p.out; };
check("(fixture) at rest: down with a silent end", link("a", "b") === "down/down" && link("a", "c") === "down/down", [link("a", "b"), link("a", "c")]);
Store.nodes[1].work = "updating";
check("its server being worked on: connecting, from either end", link("a", "b") === "connecting/connecting" && link("b", "a") === "connecting/connecting", [link("a", "b"), link("b", "a")]);
check("…the link to the other silent server is still down", link("a", "c") === "down/down", link("a", "c"));

console.log("\n[5] cards");
check("a tag while it runs, none after it or at the panel's start", !!U.workTag(n("a", "updating")) && !!U.workTag(n("a", "converting-bare")) && U.workTag(n("a", "updated")) === null && U.workTag(n("a", "starting")) === null && U.workTag(n("a")) === null, null);

console.log("\n[6] services");
const O = await mod("js/screen-overview.js"); let kept = '["sub:down"]';
globalThis.localStorage = { getItem: k => (k === "swg-lang" ? "ru" : k === "swg-svc-silence" ? kept : null), setItem: (k, v) => { if (k === "swg-svc-silence") kept = v; }, removeItem: () => {} };
O.setAppReady(true); Store.panelServices = {}; Store.datapath = {};
Store.servicesHeld = true; O.maybeAlertServices();
check("no reading while the panel's box is worked on: the silence stays", kept === '["sub:down"]', kept);
Store.servicesHeld = false; O.maybeAlertServices();
check("a reading without the incident: it cleared, and so does its silence", kept === "[]", kept);
check("null is no reading, an empty object is one", fs.readFileSync(path.join(dir, "js", "store.js"), "utf8").includes("this.servicesHeld = d.panel_services === null;"), null);

check("unlocking the vault hands the waited-for keys over: the hand-over's signature has it", fs.readFileSync(path.join(dir, "js", "store.js"), "utf8").includes('hooks.vaultKeyCached && hooks.vaultKeyCached() ? "|open" : ""'), null);
check("the key of an interface the node waits for is read while the server is worked on too", fs.readFileSync(path.join(dir, "js", "crypto.js"), "utf8").includes("(n.missing_ifaces || {})[ifn] || (n.work_keys || {})[ifn];"), null);

const IS = fs.readFileSync(path.join(dir, "js", "iface.js"), "utf8");
check("the interface page's \"down\" is the node's reason, not a yes: the notice prints it", IS.includes("const idown = !istopped && !work && istate.down;"), null);

done(MODE, MODE || "");
