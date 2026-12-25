/* Self-test: open ports in the browser (1.8.14) — a port of the server that leads to a device.
 *
 * [1] carried: reconcile.js keeps a device's `forwards` — the whitelist would drop it, and Peer targets could not say which ports close
 * [2] how a row stands: a sentence for every state the panel sends; «anyone» is never plain green; a node that cannot say reads as
 *     unknown, never as open; a failover node's failure is added
 * [3] the ports named when they are open to everyone
 * [4] the doors (read as shipped): Edit device shows the section for a WireGuard / AmneziaWG device; the window sends one row with
 *     the row it replaces, keeps itself open after a save, and its fields are tracked; closing asks first; Peer targets names the
 *     ports a removed connection takes with it
 * [5] Russian: a line for every string of the screens and of the panel's answers, «нода» for the server
 *
 * Run: node tests/spa_port_forward_selftest.mjs     --perturb carry|anygreen|oursname|offopen|mirror|section|was|wholerow|gone|track|confirm|own|noanswer|firstnode|private|named
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, spa, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const SC = "js/sheets-crud.js";
const PLANTS = {   // name: [file, anchor, replacement]
  carry: ["reconcile.js", "      forwards: Array.isArray(p.forwards) ? p.forwards : [],", "      forwards: [],"],   // [1]
  anygreen: [SC, 'T("Open on the server to anyone on the internet.") + mir, true]', 'T("Open on the server to anyone on the internet.") + mir, false]'],   // [2]
  oursname: [SC, 'const ours = r.st === "own" || r.st === "taken" ? portOurs(r.by) : "";', 'const ours = "";'],   // [2]
  offopen: [SC, 'case "offline": return ["blocked",', 'case "offline": return ["on",'],   // [2]
  mirror: [SC, "const mirs = (l, say) => (l || []).length ?", "const mirs = (l, say) => false ?"],   // [2]
  own: [SC, "to: f.net ? f.to.trim() : owns.length > 1 ? own : \"\"", "to: f.net ? f.to.trim() : \"\""],   // [4]
  wholerow: [SC, "proto: was.proto, to: was.to || \"\", to_port: was.to_port, src: was.src }", "proto: was.proto }"],   // [4]
  noanswer: [SC, "      const k = mine((await load() || {}).rows);", "      const k = null;"],   // [4]
  firstnode: [SC, "const nid = f.node || first.current;", "const nid = f.node || (nodes[0] || {}).node || \"\";"],   // [4]
  private: [SC, "${priv && (live.forwards || []).length ?", "${false ?"],   // [4]
  named: ["js/peer-actions.js", '_netsLost(peer) + _portsNamed([peer]),', '_netsLost(peer),'],   // [4]
  section: [SC, "    ${hasKeyed ? html`<${PortsField} pid=${peer.id}/>` : null}\n", ""],   // [4]
  was: [SC, "forward: { was: wasKey, row: next } }", "forward: { was: null, row: next } }"],   // [4]
  gone: [SC, "  const portsGone = (peer.forwards || []).filter(", "  const portsGone = [].filter("],   // [4]
  track: [SC, '<div class="field portfield" data-tracked><label>${T("Who may connect")}', '<div class="field portfield"><label>${T("Who may connect")}'],   // [4]
  confirm: [SC, 'disabled=${busy} onClick=${shut}>', 'disabled=${busy} onClick=${send}>'],   // [4]
};
if (MODE && !PLANTS[MODE]) { console.log("unknown plant " + MODE); process.exit(1); }
const made = [];
const source = file => {
  const s = fs.readFileSync(path.join(ROOT, file), "utf8"), p = MODE && PLANTS[MODE];
  if (!p || p[0] !== file) return s;
  if (s.split(p[1]).length !== 2) { console.log("PERTURB FAILED — anchor missing for " + MODE); process.exit(1); }
  return s.replace(p[1], () => p[2]);
};
async function load(file) {   // a planted module is a copy in a directory of its own, its imports pointed at the real ones
  if (!MODE || PLANTS[MODE][0] !== file) return import(pathToFileURL(path.join(ROOT, file)).href);
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "spa-ports-")); made.push(dir);
  const base = pathToFileURL(path.join(ROOT, path.dirname(file)) + path.sep).href;
  const out = path.join(dir, "m.mjs");
  fs.writeFileSync(out, source(file).replace(/(\bfrom\s*)(["'])(\.\.?\/[^"']+)/g, (m, f, q, rel) => f + q + new URL(rel, base).href));
  return import(pathToFileURL(out).href);
}

try {
  const RU = (await spa("lang/ru.js")).STR, M = await load(SC), R = await load("reconcile.js");
  const src = source(SC), panel = fs.readFileSync(path.join(ROOT, "swg-panel-server"), "utf8");
  const between = (s, a, b) => { const i = s.indexOf(a); return i < 0 ? "" : s.slice(i, s.indexOf(b, i + a.length)); };
  const ports = between(src, "// ── OPEN PORTS", "// ── the far side");

  console.log("\n[1] carried");
  const row = { node: "n1", port: 8081, proto: "tcp", to: "", to_port: 80, src: ["192.0.2.9"] };
  const now = Math.floor(Date.now() / 1000);
  const got = R.reconcile({ users: {}, peers: { p1: { id: "p1", pubkey: "K", targets: [{ node: "n1", iface: "wg0", ip: "10.9.0.2" }], forwards: [row] } } },
    { n1: { generated_at: now, interfaces: { wg0: { meta: {}, peers: [] } } } }, Date.now(), { nodeSeen: { n1: now } }).peers.find(p => p.id === "p1");
  check("a device's rows reach the screens", !!got && JSON.stringify(got.forwards) === JSON.stringify([row]), got && got.forwards);

  console.log("\n[2] how a row stands");
  const say = (st, more) => M.portSays({ ...row, st, ...more });
  const states = ["open", "taken", "failed", "cut", "not_carried", "dup", "old", "bridge", "offline", "opening", "down", "no_route"];
  const all = states.map(st => say(st, { by: "nginx" }));
  check("a sentence of its own for every state", all.every(s => s[1] && s.length === 3) && new Set(all.map(s => s[1])).size === states.length, all);
  check("only «open» is lit", all.filter(s => s[0] === "on").length === 1 && all[0][0] === "on", all);
  check("open to anyone is amber, to a list is not", say("open", { src: "any" })[2] === true && say("open")[2] === false);
  check("a taken port with no name still says so", /another program/.test(say("taken")[1]) && /nginx/.test(say("taken", { by: "nginx" })[1]));
  const words = [["taken", "swg-sub", "the subscription page"], ["taken", "swg-panel-server", "the panel"], ["own", { error: "the panel", error_key: "the panel", error_vars: {} }, "the panel"], ["own", "wg7", "wg7"]];
  check("a port of ours names its owner in words, and nobody is told to free it", words.every(([st, by, w]) => { const s = say(st, { by })[1]; return s.includes(w) && !/swg-|object|Free it/.test(s); }), words.map(([st, by]) => say(st, { by })[1]));
  check("a failover node that could not open it is added", /n3/.test(say("open", { mirror: ["n3"] })[1]) && say("open", { mirror: ["n3"] })[2] === true);
  check("one where it is open while the server itself has not opened it, too", /n3/.test(say("taken", { mirror_open: ["n3"] })[1]) && !/n3/.test(say("taken")[1]));
  check("a server that isn't syncing is a warning, not a quiet «unknown»: what was open may still be", say("offline")[2] === true && say("offline")[0] === "blocked");

  console.log("\n[3] the ports named");
  check("remote desktop, SSH, shared folders, databases; not a web page", [3389, 5900, 21118, 22, 23, 139, 445, 1433, 3306, 5432, 6379, 27017].every(p => M.portRisk(p)) && !M.portRisk(80) && !M.portRisk(443));

  console.log("\n[4] the doors");
  const ep = between(src, "export function EditPeerSheet(", "\nfunction ");
  check("Edit device has the section, for a device with a WireGuard / AmneziaWG connection", src.includes("${hasKeyed ? html`<${PortsField} pid=${peer.id}/>` : null}"));
  check("a save sends the row it replaces", ports.includes("forward: { was: wasKey, row: next } }") && ports.includes("forward: { was: wasKey, row: null } }"));
  check("…whole, so a window left open cannot put an old address back", ports.includes('to: was.to || "", to_port: was.to_port, src: was.src }'));
  check("…and leaves the window open, on the stored row", ports.includes("if (kept) saved(kept);") && /const saved = k => \{ setWas\(k\); setF\(from\(k\)\);/.test(ports) && !/const saved = [^\n]*closeModal/.test(ports));
  check("no answer: the list is asked whether it was saved before anything is said", /catch \(_\) \{[^\n]*\n\s*const k = mine\(\(await load\(\)/.test(ports));
  check("the server chosen when the window opened stays chosen", ports.includes("const nid = f.node || first.current;"));
  check("a device with two connections to the server: the chosen one's address goes with the row", ports.includes('owns.length > 1 ? own : ""') && ports.includes("owns.length > 1 ? pick("));
  check("«Private» says open ports let others in all the same", src.includes("${priv && (live.forwards || []).length ?"));
  const pa = source("js/peer-actions.js");
  check("deleting, blocking, unassigning and handing over a device name its ports", (pa.match(/_portsNamed\(\[peer\], "keep"\)/g) || []).length === 2 && pa.includes("_netsLost(peer) + _portsNamed([peer]),")
    && pa.includes('_portsNamed([peer], "block")') && pa.includes('_portsNamed(Store.peersOfUser(user.id), "block")'));
  check("closing a port asks first", ports.includes("disabled=${busy} onClick=${shut}>") && /const shut = \(\) => pushModal\(html`<\$\{ConfirmSheet\}/.test(ports));
  check("each group of fields is tracked", (ports.match(/<div class="field portfield" data-tracked>/g) || []).length === 4, (ports.match(/portfield" data-tracked/g) || []).length);
  check("the list is asked for only while a sheet shows it", ports.includes("return () => clearInterval(h);"));
  check("Peer targets names the ports a removed connection takes", /const portsGone = \(peer\.forwards \|\| \[\]\)\.filter\(/.test(src) && src.includes('T("Open ports that close with this: {list}."'));

  console.log("\n[5] Russian");
  const keys = new Set([...ports.matchAll(/\bT\("((?:[^"\\]|\\.)+)"/g)].map(m => m[1]));
  const py = between(panel, "def _fwd_own(", "def _fwd_holder(") + between(panel, "def _fwd_claims(", "def _snap_local(") + between(panel, "def forward_clean(", "def _fwd_at(");
  for (const m of py.matchAll(/(?:perr\(|no\("\w+", |no\(k, |"error": )"((?:[^"\\]|\\.)+)"/g)) keys.add(m[1]);
  for (const k of ["Opened a port", "Changed an open port", "Closed a port", "Tested an open port", "Open ports that close with this: {list}.", "Open ports that stay closed until it's unblocked: {list}.",
    "Its open ports stay open and lead to this device whoever holds it: {list}.", "It has open ports, and those let others in all the same: {list}."]) keys.add(k);
  const missing = [...keys].filter(k => !RU[k]);
  check("a line for each of " + keys.size + " strings", keys.size > 60 && missing.length === 0, missing);
  const srv = [...keys].filter(k => /сервер/i.test(RU[k] || ""));
  check("the panel's word for the server", srv.length === 0, srv.map(k => RU[k]));
} finally {
  for (const d of made) fs.rmSync(d, { recursive: true, force: true });
}
done(!!MODE, MODE);
