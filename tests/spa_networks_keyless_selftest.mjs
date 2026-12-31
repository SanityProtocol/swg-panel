/* Self-test: the networks behind a csqtt / WDTT device in the browser (1.8.14).
 *
 * [1] whether anybody carries them: the server's word of the router, also of one that nobody uses; WireGuard first, one connection a node
 * [2] what the connection test says of a device that is off; a csqtt that no update of teaches it
 * [3] switching a server to a version without networks names the devices that lose theirs, not those with WireGuard beside
 * [4] the builds are the panel's list; Russian for every string of the window
 *
 * Run: node tests/spa_networks_keyless_selftest.mjs     --perturb idle|first|move|today|sleeps|silence|waits|dead|stop|beside
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, spa, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const SC = "js/sheets-crud.js", TU = "js/turn.js", RE = "reconcile.js";
const PLANTS = {   // name: [file, anchor, replacement]
  idle: [RE, "(dev.online || (inst.nets[pass] || {}).by || (inst.nets[pass] || {}).dev)", "dev.online"],   // [1]
  first: [SC, "l.find(t => !isSelfContainedKind(targetType(t))) || l.find(t => t.nets_on)", "l.find(t => t.nets_on)"],   // [1]
  silence: [SC, 'srv && !srv.online && (v.result || {}).verdict === "no_answer" ? { ...v.result, verdict: "gateway_offline" }', "false ? null"],   // [2]
  waits: [SC, 'if (srv && srv.online) return ["off"', 'if (false) return ["off"'],   // [2]
  move: [SC, "isSelfContainedKind(targetType(t)) && t.nets_on)", "false)"],   // [1]
  today: [SC, "|| !!row(t).nets;", "|| !!row(t).iface;"],   // [1]
  sleeps: [SC, "(holds(t) || sleeps(t))", "holds(t)"],   // [1]
  dead: [SC, '/^2\\.1\\./.test(r.addr || "")', "false"],   // [2]
  stop: [TU, "filter(p => (p.routes || []).length", "filter(p => true"],   // [3]
  beside: [TU, "t.node === node && !isSelfContainedKind(targetType(t))", "false"],   // [3]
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
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "spa-nets-")); made.push(dir);
  const base = pathToFileURL(path.join(ROOT, path.dirname(file)) + path.sep).href, out = path.join(dir, "m.mjs");
  fs.writeFileSync(out, source(file).replace(/(\bfrom\s*)(["'])(\.\.?\/[^"']+)/g, (m, f, q, rel) => f + q + new URL(rel, base).href));
  return import(pathToFileURL(out).href);
}
const words = v => v == null || v === false ? "" : typeof v === "string" || typeof v === "number" ? String(v) : Array.isArray(v) ? v.map(words).join("") : words(v.props && v.props.children);

try {
  const { Store } = await spa("store.js"), RU = (await spa("lang/ru.js")).STR, M = await load(SC), TN = await load(TU), R = await load(RE);
  const panel = fs.readFileSync(path.join(ROOT, "swg-panel-server"), "utf8"), HOME = "192.168.1.0/24", now = Math.floor(Date.now() / 1000);

  console.log("\n[1] whether anybody carries them");
  const on = (nets, online) => {
    const row = { iface: "csqtt0", active: "active", passwords: { pw: { ip: "10.66.67.5", online } } }; if (nets) row.nets = nets;
    const p = R.reconcile({ users: {}, peers: { p1: { id: "p1", csqtt_password: "pw", routes: [HOME], targets: [{ node: "n1", iface: "csqtt0", type: "csqtt", ip: "" }] } } },
      { n1: { generated_at: now, interfaces: {}, csqtt: [row] } }, Date.now(), { nodeSeen: { n1: now } }).peers.find(x => x.id === "p1");
    return p && p.targets[0].nets_on;
  };
  check("the router moves something", on({ pw: { held: [HOME], by: "10.66.67.5" } }, true) === true);
  check("a router nobody uses is there all the same", on({ pw: { held: [HOME], by: "10.66.67.5" } }, false) === true);
  check("the router is off", on({ pw: { held: [HOME], by: "" } }, false) === false);
  check("a server without networks carries none, whoever is connected", on(null, true) === false);
  Store.nodes = [{ id: "n1", csqtt_cfg: { csqtt0: { line: "2.5" }, mr: { line: "mrtt" } }, wdtt_cfg: { wdtt0: { fork: "qwdtt" }, wa: { fork: "amurcanov" } } }];
  const t = (iface, type, more) => ({ node: "n1", iface, type, ...more });
  const carry = (...ts) => M.netCarriers(ts).map(x => x.iface).join();
  check("WireGuard first, as the panel picks", carry(t("csqtt0", "csqtt", { nets_on: true }), t("wg0", "wg")) === "wg0", carry(t("csqtt0", "csqtt", { nets_on: true }), t("wg0", "wg")));
  check("then the server that has the router", carry(t("wdtt0", "wdtt"), t("csqtt0", "csqtt", { nets_on: true })) === "csqtt0");
  check("one that can never carry is none", carry(t("mr", "csqtt"), t("wa", "wdtt")) === "");
  check("one a node", M.netCarriers([t("wg0", "wg"), t("wg1", "wg"), { ...t("wg0", "wg"), node: "n2" }]).length === 2);

  const moves = (...have) => M.netsMoving(have, [{ node: "n1", iface: "wg0" }]).join();
  check("WireGuard added beside a csqtt connection that carries them: they move", moves(t("csqtt0", "csqtt", { nets_on: true })) === "n1");
  check("…nothing to move: a WireGuard one carries them already, or nobody does", moves(t("csqtt0", "csqtt", { nets_on: true }), t("wg1", "wg")) === "" && moves(t("csqtt0", "csqtt")) === "" && moves() === "");

  Store.stats = { n1: { csqtt: [{ iface: "csqtt0", nets: {} }, { iface: "csOld", active: "active" }, { iface: "csDown", active: "failed" }], wdtt: [{ iface: "wdtt0", nets: {} }] } };
  const wg = t("wg0", "wg"), cs = t("csqtt0", "csqtt"), csOld = t("csOld", "csqtt"), wd = t("wdtt0", "wdtt"), csDown = t("csDown", "csqtt");
  const ch = (have, added, removed) => { const c = M.netsChange(have, added, removed); return c.opens + " " + c.gone.map(x => x.iface).join(); };
  check("WireGuard added where the csqtt server waits for an update: the node is opened to them", ch([csOld], [wg], []) === "true ", ch([csOld], [wg], []));
  check("…where it carries them already: nothing new", ch([cs], [wg], []) === "false ");
  check("WireGuard removed, the csqtt server waits for an update: they stop", ch([wg, csOld], [], [wg]) === "false wg0", ch([wg, csOld], [], [wg]));
  check("…it can carry them: they go on", ch([wg, cs], [], [wg]) === "false ");
  check("WireGuard swapped for a csqtt server that can, or that for a WDTT one: they go on", ch([wg], [cs], [wg]) === "false " && ch([cs], [wd], [cs]) === "false ", ch([wg], [cs], [wg]));
  check("…for one that waits for an update: they stop", ch([wg], [csOld], [wg]) === "false wg0");
  check("a csqtt server that doesn't run at the moment removed: they stop, unless another connection there carries them", ch([csDown], [], [csDown]) === "false csDown" && ch([csDown, wd], [], [csDown]) === "false ", ch([csDown], [], [csDown]));
  check("a connection that carried nothing removed: nothing stops", ch([csOld], [], [csOld]) === "false " && ch([wg, cs], [], [cs]) === "false ");

  console.log("\n[2] what the window says");
  const say = (verdict, srv) => M.netProbeSays({ addr: "192.168.1.10", result: { verdict } }, "srv-1", srv)[1];
  check("silence from a device that is off: it is off", say("no_answer", { online: false }) === say("gateway_offline") && say("no_answer", { online: true }) !== say("gateway_offline") && say("no_answer") !== say("gateway_offline"), say("no_answer", { online: false }));
  check("connected, and no router carries them: not «isn't connected»", say("gateway_offline", { online: true }) !== say("gateway_offline", { online: false }) && /connected, but/.test(say("gateway_offline", { online: true })));
  const old = a => M.netWhy({ why: "server_too_old", addr: a }, "srv-1");
  check("csqtt 2.1 is not told to update: it needs another version", /2\.6/.test(old("2.1.9")) && old("2.6.0") !== old("2.1.9").replace("2.1.9", "2.6.0") && !/Update it/.test(old("2.1.9")) && /Update it/.test(old("2.6.0")), old("2.1.9"));

  console.log("\n[3] switching the server");
  const dev = (id, routes, ...targets) => ({ id, routes, targets });
  Store.recon = { peers: [dev("a", [HOME], t("csqtt0", "csqtt")), dev("b", [HOME], t("csqtt0", "csqtt"), t("wg0", "wg")), dev("c", [], t("csqtt0", "csqtt")), dev("d", [HOME], t("wdtt0", "wdtt"))] };
  const lose = words(TN.netsStop("n1", "csqtt0", "MRTT"));
  check("the one device that loses them, by number", /MRTT/.test(lose) && /: 1\.$/.test(lose), lose);
  check("nobody loses any: nothing is said", TN.netsStop("n1", "wa", "amurcanov") === null);

  console.log("\n[4] the panel's list, Russian");
  const forks = JSON.parse("[" + /KEYLESS_NET_FORKS = \(([^)]*)\)/.exec(panel)[1] + "]");
  check("the builds that carry networks", JSON.stringify((await spa("turn-catalog.js")).NET_FORKS) === JSON.stringify(forks), forks);
  const sc = source(SC), a = sc.indexOf("export const openLanCmd"), keys = [...sc.slice(a, sc.indexOf("// ── ", a + 10)).matchAll(/\bT\("((?:[^"\\]|\\.)+)"/g)].map(m => m[1]);
  const missing = keys.filter(k => !RU[k]);
  check("a line for each string of the device's side", keys.length > 20 && !missing.length, [keys.length, missing]);
} finally {
  for (const d of made) fs.rmSync(d, { recursive: true, force: true });
}
done(!!MODE, MODE);
