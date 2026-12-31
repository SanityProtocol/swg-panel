/* Self-test — the Overview shows blocking a server could not load (card protection-status-1814).
 *
 * The Protection card and the settings read what the panel ASKED for, so blocking nft had refused went on looking as if it
 * worked. The node record now carries `block_err` while something is refused; this gates what the Overview makes of it.
 *
 * [1] blockFails: a server with a report is listed, split into not working / only the last change missing; one that is not
 *     heard, or not in the server filter, is not; a fleet with no report gives nothing
 * [2] the window, in Russian: the names, what to do on an ordinary server and on a Docker one, the server's own answer last
 * [3] an earlier table still in force: said as such, never as "not working"
 * [4] the Protection card: the chip of what does not work is marked, the others are not, and one line names the server
 * [5] a healthy fleet's card has no mark and no line
 *
 * Run: node tests/spa_block_err_selftest.mjs      --perturb <x> → RED:
 *     offline    a silent server's last word is shown as the present state                    [1]
 *     keptoff    a server whose earlier rules still work reads as not working                 [3]
 *     docker     a Docker server is told to update the machine                                [2]
 *     chips      the Protection card marks no chip                                            [4]
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  offline: [' || nodeStatusOf(n) !== "online") continue;', ") continue;"],
  keptoff: ["fams.filter(f => !!f.kept === kept)", "fams.filter(f => !kept)"],
  docker: ["${e.docker\n          ?", "${false\n          ?"],
  chips: ['(failed.has(m) ? " off" : "")', '""'],
};
if (MODE && !PLANTS[MODE]) { console.log("unknown perturbation " + MODE); process.exit(2); }
let SRC = fs.readFileSync(path.join(ROOT, "js", "screen-overview.js"), "utf8");
if (MODE) {
  if (SRC.split(PLANTS[MODE][0]).length !== 2) { console.log("PLANT ANCHOR MISSING — this run would measure nothing"); process.exit(1); }
  SRC = SRC.replace(PLANTS[MODE][0], () => PLANTS[MODE][1]);
}
globalThis.localStorage = { getItem: k => (k === "swg-lang" ? "ru" : null), setItem: () => {}, removeItem: () => {} };
const js = f => import(pathToFileURL(path.join(ROOT, "js", f)).href);
const I = await js("i18n.js"); await I.loadLang();
const { Store } = await js("store.js");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "block-err-")), made = path.join(dir, "screen-overview.mjs");
const JS_URL = pathToFileURL(path.join(ROOT, "js") + path.sep).href;
let O;
try {
  fs.writeFileSync(made, SRC.replace(/(\bfrom\s*)(["'])\.\//g, (m, f, q) => f + q + JS_URL));
  O = await import(pathToFileURL(made).href);
} finally { fs.rmSync(dir, { recursive: true, force: true }); }

const WHY = "Error: Could not process rule: Invalid argument";
const node = (id, extra) => ({ id, name: id, status: "online", kind: "baremetal", ...extra });
const PORTS = { ports: { ids: ["smtp", "quic", "portscan"], why: WHY } };
Store.recon = { ...(Store.recon || {}), nodeStatus: { a: "live", b: "live", c: "stale", d: "live" }, peers: [], users: [] };
Store.nodes = [node("a", { block_err: PORTS }), node("b", { kind: "docker", block_err: { ...PORTS, torrents: { ids: ["torrents"], why: WHY, kept: 1 } } }),
               node("c", { status: "offline", block_err: PORTS }), node("d")];

// every text of a vnode tree, and the props of the elements that match
const flat = x => Array.isArray(x) ? x.map(flat).join("") : x && typeof x === "object" && x.props
  ? flat(x.props.foot) + flat(x.props.title) + flat(x.props.children) : x == null || x === true || x === false ? "" : String(x);
const all = (x, cls, out = []) => { if (Array.isArray(x)) x.forEach(y => all(y, cls, out));
  else if (x && typeof x === "object" && x.props) { if (new RegExp("(^| )" + cls + "( |$)").test(String(x.props.class || ""))) out.push(x); all(x.props.children, cls, out); } return out; };

console.log("[1] which servers");
const F = O.blockFails();
check("[1] the two that are heard and report, not the silent one and not the healthy one", F.map(e => e.id).join() === "a,b", F);
check("[1] …what does not work apart from what only misses its last change",
      F[1] && F[1].off.join() === "smtp,quic,portscan" && F[1].kept.join() === "torrents", F[1]);
check("[1] the server filter holds", O.blockFails(new Set(["b", "d"])).map(e => e.id).join() === "b", null);

console.log("\n[2] the window");
const A = flat(O.BlockFailSheet({ e: F[0] })), B = flat(O.BlockFailSheet({ e: F[1] || F[0] }));
check("[2] names what does not work, in Russian", A.includes("Не работает: спам / SMTP, QUIC, сканы портов"), A);
check("[2] an ordinary server: the system updates", A.includes("Установите системные обновления") && A.includes("sudo apt update && sudo apt upgrade"), A);
check("[2] a Docker server: its own update, not the machine's", B.includes("берёт nftables из своего образа") && !B.includes("apt upgrade"), B);
check("[2] the server's own answer comes last", A.trim().endsWith(WHY), A.slice(-120));
check("[2] no English sentence is left", !/[a-z]{3,} [a-z]{3,} [a-z]{3,}/.test(A.replace(WHY, "").replace("sudo apt update && sudo apt upgrade", "")), A);

console.log("\n[3] the earlier rules");
const K = O.blockFails().map(e => ({ ...e, off: e.off.filter(x => x === "torrents") }))[1];
const KS = flat(O.BlockFailSheet({ e: K }));
check("[3] said as the last change", KS.includes("Не загрузилось последнее изменение: торренты"), KS);
check("[3] never as not working", !KS.includes("Не работает"), KS);

console.log("\n[4] the Protection card");
const bs = { range: "24h", data: { mech: 0, torrents: 1, scan: 0, reach: 0, blocked: 0,
  coverage: { ifaces: 4, mechanisms: { torrents: 4, smtp: 4, quic: 2, portscan: 4, doh: 2 } } } };
const card = O.Protection({ range: "24h", bs });
const chips = all(card, "prot-chip"), off = all(card, "off").map(flat);
check("[4] (fixture) five chips", chips.length === 5, chips.map(flat));
check("[4] the three that do not work somewhere are marked", off.length === 3 && !off.some(t => /Торренты|DoH/.test(t)), off);
const L = all(card, "prot-fail").map(flat);
check("[4] one line per server, naming it", L.length === 2 && L[0].includes("a, не работает: спам / SMTP, QUIC, сканы портов"), L);

Store.nodes = [node("a", { block_err: { ports: { ...PORTS.ports, kept: 1 } } })];
const KC = O.Protection({ range: "24h", bs }), KL = all(KC, "prot-fail").map(flat);
check("[4] only a missing change: its own line, and no chip marked as off",
      KL.length === 1 && KL[0].includes("не загрузилось последнее изменение блокировки (спам / SMTP, QUIC, сканы портов)") && !all(KC, "off").length, KL);

console.log("\n[5] a healthy fleet");
Store.nodes = [node("d")];
const H = O.Protection({ range: "24h", bs });
check("[5] no line, no mark, nothing listed", !all(H, "prot-fail").length && !all(H, "off").length && !O.blockFails().length, null);

done(MODE, MODE || "");
