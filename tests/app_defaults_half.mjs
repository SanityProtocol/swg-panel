/* The SPA's half of tests/app_defaults_selftest.py (not a selftest by itself: it needs that gate's input file).
 *
 * The CSQTT app's API proposes a new csqtt server's name, host, port and subnet, and creates it with a body of its own making
 * (swg-panel-server _app_csqtt_defaults, _app_csqtt_body). Both are a SECOND COPY of what the create sheet does here, in
 * the browser. This prints what the sheet's own functions answer for the same state — the panel's /api/state and
 * /api/block-catalog, as the Python half read them — so the two copies are held to one answer.
 *
 * usage: node tests/app_defaults_half.mjs <input.json>     → one JSON object on stdout: {<node id>: {...}}
 */
import fs from "node:fs";
import { spa } from "./spa_env.mjs";

const inp = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const { Store } = await spa("store.js");
const M = await spa("model.js"), R = await spa("routing.js"), T = await spa("turn.js"), U = await spa("util.js");
// what Store.applyState does with the bundle (js/store.js): the fields the three suggesters and the sheet read
Store.nodes = inp.state.nodes || [];
Store.stats = inp.state.snapshots || {};
Store.describe = inp.state.describe || {};
Store.panelSettings = inp.state.panel_settings || {};
Store.turnCatalog = inp.state.turn_catalog || null;
Store.blockCatalog = inp.catalog || null;

const out = {};
for (const node of inp.nodes) {
  const subnet = M.suggestSubnet(node);
  const forks = T.enabledTurnForks().filter(f => f.kind === "csqtt");
  out[node] = {
    iface: M.nextCsqttName(node), port: M.suggestPort(node, "turn"), subnet,
    // the sheet's host: the first its picker offers (NewIfaceSheet `hostSel`), else every address (its save's `_lHost`)
    host: U.ipChoices((Store.nodes || []).find(n => n.id === node) || {})[0] || "0.0.0.0",
    // the sheet's untouched state (js/iface.js NewIfaceSheet): its fork, its filters, its access level, its routing
    tun_addr: M.subnetServerAddr(subnet), fork: (forks[0] || {}).id || "csqtt", fork_line: T.csqttForkLine((forks[0] || {}).id || "csqtt"),
    block: R.defaultBlockFor(node), reach: ((Store.panelSettings || {}).interface_defaults || {}).reach || "user",
    egress: R.egressBody(R.egressInit({})),
  };
}
process.stdout.write(JSON.stringify(out));
