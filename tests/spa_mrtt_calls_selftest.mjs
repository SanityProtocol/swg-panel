/* Self-test: MRTT calls from the server in the browser (js/mrtt-calls.js, docs/PANEL.md).
 *
 * [1] the draft: what the server's sheet sends is what it was given — an absent setting is «own calls», the drawing ids stay home
 * [2] the question: only the panel's «this moves devices» opens one; «no» sends nothing, «yes» sends the same body once more, confirmed
 * [3] the Overview: a working setup that broke is critical, a failover node's is a warning and opens the primary's sheet; a setup
 *     still being made, or one nobody uses, is no line; another reason or more devices is a new line for whoever dismissed the first;
 *     only the chosen nodes
 * [4] the doors (read as shipped): every save that can move devices goes through mcSend
 * [5] Russian: every string of the module has a Russian line
 *
 * Run: node tests/spa_mrtt_calls_selftest.mjs      --perturb ids|always|noask|sev|unused|key|filter|door|ru
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, spa, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const M = "js/mrtt-calls.js";
const PLANTS = {
  ids: [M, "except: v.except.map(({ who, calls }) => ({ who, calls }))", "except: v.except"],                         // [1]
  always: [M, "  return yes ? call({ ...body, confirm_calls: true })", "  return true ? call({ ...body, confirm_calls: true })"],   // [2]
  noask: [M, 'if (!r || r.code !== "mrtt_calls_move") return r;', "return r;"],                                       // [2]
  sev: [M, 'sev: n.failover_of ? "warn" : "critical"', 'sev: "critical"'],                                            // [3]
  unused: [M, " && v && v.live && v.n && ", " && v && v.live && "],                                                   // [3]
  key: [M, '(y.error_key || y.error) + ":" + v.n', '""'],                                                             // [3]
  filter: [M, "(!sel || sel.has(n.failover_of || n.id)) && ", "true && "],                                            // [3]
  door: ["js/peer-ui.js", "mcSend(b => api.groupDelete(b), { id: g.id })", "api.groupDelete({ id: g.id })"],          // [4]
  ru: ["js/lang/ru.js", '  "Name for the calls": ', '  "Name for the calls!": '],                                     // [5]
};
if (MODE && !PLANTS[MODE]) { console.log("no such plant: " + MODE); process.exit(2); }
const read = f => { const s = fs.readFileSync(path.join(ROOT, f), "utf8");
  if (!MODE || PLANTS[MODE][0] !== f) return s;
  const [, a, b] = PLANTS[MODE]; if (s.split(a).length !== 2) { console.log("plant anchor matched " + (s.split(a).length - 1) + " times"); process.exit(2); }
  return s.replace(a, () => b); };

// the module under test, planted when asked: a copy beside the originals' names, importing the real modules
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "spa-mcalls-"));
const js = pathToFileURL(path.join(ROOT, "js") + "/").href;
fs.writeFileSync(path.join(tmp, "m.mjs"), read(M).replace(/from "\.\//g, () => 'from "' + js));
const mc = await import(pathToFileURL(path.join(tmp, "m.mjs")).href);
fs.rmSync(tmp, { recursive: true, force: true });
const { Store } = await spa("store.js"), ui = await spa("ui.js");

let STACK = []; ui.setModalRenderer(s => { STACK = s; });
globalThis.requestAnimationFrame = () => 0;

console.log("[1] the draft");
let n = 0; const id = () => "i" + (++n);
const stored = { def: "server", except: [{ who: { groups: ["g1"] }, calls: "own" }] };
check("a stored setting comes back as it was", JSON.stringify(mc.mcBody(mc.mcInit({ mrtt_calls: stored }, id))) === JSON.stringify(stored), mc.mcBody(mc.mcInit({ mrtt_calls: stored }, id)));
check("none is own calls for everybody", JSON.stringify(mc.mcBody(mc.mcInit({}, id))) === '{"def":"own","except":[]}');

console.log("[2] the question");
const move = { ok: false, code: "mrtt_calls_move", data: { to: 2, off: 0, names: ["Ann"] } };
const run = async (answers, press) => { const sent = []; const p = mc.mcSend(async b => { sent.push(b); return answers[sent.length - 1]; }, { a: 1 });
  let asked = false;
  for (let i = 0; i < 20 && !asked; i++) { await new Promise(r => setTimeout(r, 1)); asked = ui.modalDepth() > 0; }
  if (asked) { const v = STACK[STACK.length - 1]; if (press === "yes") v.props.onConfirm(); else v.props.back(); }
  const r = await p; ui.closeAllModals(); return { sent, r, asked }; };
let x = await run([{ ok: true }]);
check("a save that moves nobody asks nothing", !x.asked && x.sent.length === 1 && x.r.ok, x);
x = await run([{ ok: false, code: "bad_request" }]);
check("another refusal is not a question", !x.asked && x.sent.length === 1 && x.r.code === "bad_request", x);
x = await run([move, { ok: true }], "yes");
check("yes: the same body once more, confirmed", x.asked && x.r.ok && JSON.stringify(x.sent) === '[{"a":1},{"a":1,"confirm_calls":true}]', x.sent);
x = await run([move, { ok: true }], "no");
check("no: nothing more is sent, and the sheet is told", x.asked && x.sent.length === 1 && x.r.cancelled && !!x.r.error, x);

console.log("[3] the Overview");
const why = { vk: { error: "no VK account yet", error_key: "no VK account yet" } };
Store.nodes = [{ id: "a", name: "a", mrtt_srv: { live: "t.x.y", n: 2, why } }, { id: "b", name: "b", failover_of: "a", mrtt_srv: { live: "t.x.y", n: 2, why } },
  { id: "c", name: "c", mrtt_srv: { live: "", n: 0, why } }, { id: "d", name: "d", mrtt_srv: { live: "t.x.z", n: 0, why } }, { id: "e", name: "e", mrtt_srv: { live: "t.x.w", n: 3 } }, { id: "f", name: "f" }];
const is = mc.mcIssues();
check("one line for the broken one, one for its failover node, none for the rest", is.length === 2, is);
check("critical, and a warning that opens the primary's sheet", (is[0] || {}).sev === "critical" && (is[1] || {}).sev === "warn" && (is[1] || {}).id === "a", is);
const k1 = is[0].key; Store.nodes[0].mrtt_srv.n = 40; const k2 = mc.mcIssues()[0].key;
Store.nodes[0].mrtt_srv.why = { vk: { error: "this node cannot reach VK" } }; const k3 = mc.mcIssues()[0].key;
check("more devices, or another reason, is not the line dismissed before", new Set([k1, k2, k3]).size === 3, [k1, k2, k3]);
check("only the chosen nodes", mc.mcIssues(new Set(["a"])).length === 2 && mc.mcIssues(new Set(["c"])).length === 0);

console.log("[4] the doors");
const T = read("js/turn.js"), PU = read("js/peer-ui.js");
check("the server's two sheets: who gets them, and its address", /mcSend\(b => api\.csqttSet\(b\), \{ node, iface, listen: oldListen/.test(T) && /mcSend\(b => \{ sent\+\+; return api\.csqttSet\(b\); \}, \{ node, iface, listen: newListen/.test(T));
check("every group write", !/[^>] api\.group(Update|Delete)\(\{/.test(PU) && (PU.match(/mcSend\(b => api\.group(Update|Delete)\(b\)/g) || []).length === 4, PU.match(/.{20}api\.group(Update|Delete)\(.{20}/g));

console.log("[5] Russian");
const ru = new Set([...read("js/lang/ru.js").matchAll(/^\s*("(?:[^"\\]|\\.)*"):/gm)].map(m => JSON.parse(m[1])));
const said = [...read(M).matchAll(/\bT(?:rich)?\(("(?:[^"\\]|\\.)*")/g)].map(m => JSON.parse(m[1]));
check("every string has its line", said.length > 40 && !said.filter(s => !ru.has(s)).length, said.filter(s => !ru.has(s)));
done(MODE, MODE || "");
