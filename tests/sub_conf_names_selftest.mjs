/* Self-test — the subscription page's WireGuard file name (sub.js tunName; docs PRE-RELEASE §T, 1.8.12).
 *
 * The app that imports a .conf names the tunnel after the file, and wg-quick and WireGuard for Android (TunnelManager.create →
 * Tunnel.isNameInvalid) take only [A-Za-z0-9_=+.-], at most 15 characters. The sub page named a device's .conf
 * "<node>_<port>_<octet>", so "msk-shadow_51820_143" (20) was refused. It now names it by the panel's rule — js/peer-ui.js
 * wgTunnelName, gated by tests/spa_conf_names_selftest.mjs — so a device's file reads the same from the panel and its page.
 *
 * [1] the panel's rule: sub.js tunName gives what wgTunnelName gives, for every node × tunnel IP × kind (a device's own
 *     .conf, a turn proxy's sidecar tagged with its listen port, a proxy with no port) — long, short, cut, odd, non-Latin and
 *     astral-plane node names, IPv4 and IPv6, with and without a prefix length
 * [2] every name fits: [A-Za-z0-9_=+.-]{1,15}; msk-shadow · .143 → msk-shadow-143; a sidecar on :3478 → msk-shadow-143-3478
 *     cut to fit, the octet and the port whole
 * [3] the call sites: every .conf the page saves or shares is named by tunName (a cell's `tun`, or dlBase for an extension
 *     known only at the click), never the long name; the import steps name the same file ("Pick <tun>.conf in Downloads")
 * [4] a text file (a link, a WDTT / csqtt payload) and a QR picture keep the long name: dlBase gives `base` for anything but
 *     .conf, and fileName is what it was
 * [5] a device's two WireGuard / AmneziaWG configs on one node (swg-sub marks them `twin`, tests/sub_twin_selftest.py) are
 *     tagged with the port of their endpoint, as the panel's wgTwinTag / twinPort tag them (review F1: both saved
 *     "q-node-2.conf"; F5: the panel reads the interface's live endpoint, as the page does); a turn sidecar's tag is the
 *     panel's portOf of its listen address, "t" without one — never the service name's digits (review F2)
 *
 * Run: node tests/sub_conf_names_selftest.mjs
 *      --perturb <nosum | notag | confbase | steps | notwin | svcport>
 */
import fs from "node:fs";
import vm from "node:vm";
import path from "node:path";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {   // [anchor in sub.js, what it becomes]
  nosum: ['clean.slice(0, room - 2).replace(/[-_.]+$/, "") + nameSum(node)', 'clean.slice(0, room).replace(/[-_.]+$/, "")'],
  notag: ['if (mode === "turn") { var l = String((tp || {}).listen || "")', 'if (false) { var l = String((tp || {}).listen || "")'],
  notwin: ['return tgt.twin ? ((/:(\\d+)$/', 'return false ? ((/:(\\d+)$/'],
  svcport: ['return (i < 0 ? "" : l.slice(i + 1)) || "t"; }', 'return turnPort(tp) || "t"; }'],
  confbase: ['else if (c.view === "config" && c.wgConf) download(c.wgConf, c.tun, "conf");',
             'else if (c.view === "config" && c.wgConf) download(c.wgConf, c.base, "conf");'],
  steps: ['t("liConf3").replace("{file}", ctrl.tun + ".conf")', 't("liConf3").replace("{file}", ctrl.base + ".conf")'],
};
if (MODE && !PLANTS[MODE]) { console.log("unknown perturbation " + MODE); process.exit(2); }
let SUB = fs.readFileSync(path.join(ROOT, "sub.js"), "utf8");
if (MODE) {
  if (SUB.split(PLANTS[MODE][0]).length !== 2) { console.log("PLANT ANCHOR MISSING — this run would measure nothing: " + MODE); process.exit(1); }
  SUB = SUB.replace(PLANTS[MODE][0], PLANTS[MODE][1]);
}
const { wgTunnelName, turnFileName, wgTwinTag, twinPort } = await import(path.join(ROOT, "js", "peer-ui.js"));
const { Store } = await import(path.join(ROOT, "js", "store.js"));

// sub.js is one IIFE: its naming functions are read out of the source (turnPort … dlBase) and run on their own
const a = SUB.indexOf("  function turnPort(tp) {"), b = SUB.indexOf("\n", SUB.indexOf("  function dlBase(c, ext)"));
check("the naming functions are locatable in sub.js (turnPort … dlBase)", a > 0 && b > a, [a, b]);
const S = {};
vm.runInNewContext(SUB.slice(a, b) + "\nS.turnPort = turnPort; S.fileName = fileName; S.nameSum = nameSum; S.tunName = tunName; S.tunTag = tunTag; S.dlBase = dlBase;", { S });
const subName = (tgt, mode, tp) => S.tunName(tgt, S.tunTag(tgt, mode, tp));   // a device with this one config (no twin mark)
const WG = /^[A-Za-z0-9_=+.-]{1,15}$/;

// [1] the panel's rule
const nodes = ["fra-edge-01", "fra-edge-02", "msk-main", "msk-shadow", "hetzner-helsinki-2", "a", "Москва", "node with spaces", "x".repeat(40),
               "n-01.", "😀-relay-node-01", "Ёлка-yolka-node", ""];
const ips = ["10.21.0.3", "10.21.0.143/32", "10.99.3.43/32", "", "fd00::7", "fd00::7/128"];
const kinds = [["wg", null], ["turn", { listen: "0.0.0.0:3478" }], ["turn", { listen: "0.0.0.0:56002" }], ["turn", { listen: "" }],
               ["turn", { listen: "", service: "vk-turn-proxy-Moroka8-56010" }], ["turn", { listen: "3478" }], ["turn", { listen: "[::]:56005" }]];
const diff = [];
let n = 0;
for (const node of nodes) for (const ip of ips) for (const [mode, tp] of kinds) {
  const got = subName({ node_name: node, node: "n1", ip }, mode, tp);
  const want = mode === "turn" ? turnFileName({ ext: "conf" }, tp, { node: node || "n1", ip, base: "x" }) : wgTunnelName(node || "n1", ip);
  n++;
  if (got !== want) diff.push({ node, ip, mode, got, want });
}
check("[1] sub.js names a WireGuard file as the panel does (wgTunnelName; a sidecar by turnFileName — its listen port read the panel's way), "
      + n + " node × IP × kind", !diff.length, diff.slice(0, 4));

// [2] every name fits
const all = [];
for (const node of nodes) for (const ip of ips) for (const [mode, tp] of kinds) all.push(subName({ node_name: node, ip }, mode, tp));
check("[2] every name is letters, digits, _ . - and at most 15 characters (" + all.length + ")", all.every(x => WG.test(x)), all.filter(x => !WG.test(x)).slice(0, 4));
const sh = subName({ node_name: "msk-shadow", ip: "10.21.0.143/32", endpoint: "203.0.113.5:51820" }, "awg");
const shT = subName({ node_name: "msk-shadow", ip: "10.21.0.143/32" }, "turn", { listen: "0.0.0.0:3478" });
check("[2] msk-shadow · .143: msk-shadow-143 (the page's old msk-shadow_51820_143 was refused)", sh === "msk-shadow-143", sh);
check("[2] …its sidecar on :3478 is cut to fit, the octet and the port whole, the cut node ending in its checksum: msk??-143-3478",
      /^msk[0-9a-z]{2}-143-3478$/.test(shT) && shT.slice(3, 5) === S.nameSum("msk-shadow"), shT);
check("[2] two nodes cut to the same letters stay apart (a device's Primary and Backup share its octet)",
      subName({ node_name: "hetzner-helsinki-1", ip: "10.1.0.9" }, "wg") !== subName({ node_name: "hetzner-helsinki-2", ip: "10.1.0.9" }, "wg"));

// [3] the call sites
const code = SUB.replace(/^\s*\/\/.*$/gm, "");
const ARG = String.raw`((?:[^,()]|\([^()]*\))+)`;   // one argument, a call inside it allowed
const calls = [...code.matchAll(new RegExp(String.raw`\bdownload\(` + ARG + String.raw`,\s*` + ARG + String.raw`,\s*` + ARG + String.raw`\)`, "g"))]
  .map(m => [m[1].trim(), m[2].trim(), m[3].trim()]);
const confNamed = calls.filter(([, , ext]) => ext === '"conf"');
const extNamed = calls.filter(([, , ext]) => /c\.ext \|\| "conf"/.test(ext));
check("[3] the page's downloads are found (" + calls.length + ")", calls.length >= 6, calls);
check("[3] every .conf download is named by the cell's tunnel name", confNamed.length >= 3 && confNamed.every(([, nm]) => nm === "c.tun"), confNamed);
check("[3] a download whose extension is the payload's goes through dlBase", extNamed.length >= 3 && extNamed.every(([, nm]) => /^dlBase\(c, c\.ext \|\| "conf"\)$/.test(nm)), extNamed);
check("[3] a shared file is named the same way", code.includes('nm = dlBase(c, ext) + "." + ext;'));
check("[3] a cell carries both names: fileName's and tunName's, tagged by tunTag",
      code.includes("base: fileName(tgt, mode, it.tp), tun: tunName(tgt, tunTag(tgt, mode, it.tp)),"));
check("[3] the import steps name the file the Start saved: \"Pick <tun>.conf in Downloads\"",
      code.includes('t("liConf3").replace("{file}", ctrl.tun + ".conf")') && code.includes('if (c.confStart) { download(c.payload, c.tun, "conf");'));

// [4] text files keep the long name
const cell = { base: "msk-shadow_51820_143", tun: "msk-shadow-143" };
check("[4] dlBase: a .conf is the tunnel name, a .txt (or anything else) the long one",
      S.dlBase(cell, "conf") === cell.tun && S.dlBase(cell, "txt") === cell.base && S.dlBase(cell, "png") === cell.base);
check("[4] fileName is what it was: msk-shadow_51820_143, a turn file by its proxy's port, a csqtt one by its server's",
      S.fileName({ node_name: "msk-shadow", ip: "10.21.0.143/32", endpoint: "203.0.113.5:51820" }, "awg") === "msk-shadow_51820_143"
      && S.fileName({ node_name: "msk-shadow", ip: "10.21.0.143/32" }, "turn", { listen: "0.0.0.0:3478" }) === "msk-shadow_3478_143"
      && S.fileName({ node_name: "msk-shadow", ip: "10.66.0.7/32", type: "csqtt", csqtt: { port: 46000 } }, "csqtt") === "msk-shadow_46000_7",
      [S.fileName({ node_name: "msk-shadow", ip: "10.21.0.143/32", endpoint: "203.0.113.5:51820" }, "awg"),
       S.fileName({ node_name: "msk-shadow", ip: "10.21.0.143/32" }, "turn", { listen: "0.0.0.0:3478" })]);

// [5] twins and the sidecar's port, against the panel's own functions
const TW = { targets: [{ node: "n1", node_name: "q-node", iface: "awg0", type: "awg", ip: "10.8.0.2/32", endpoint: "203.0.113.7:51820" },
                       { node: "n1", node_name: "q-node", iface: "wg0", type: "wg", ip: "10.7.0.2/32", endpoint: "203.0.113.7:51830" },
                       { node: "n1", node_name: "q-node", iface: "csqtt1", type: "csqtt" },
                       { node: "n2", node_name: "q-node2", iface: "awg0", type: "awg", ip: "10.8.0.2/32", endpoint: "198.51.100.1:51820" },
                       { node: "n1", node_name: "q-node", iface: "awg1", type: "awg", ip: "10.9.0.7/32", endpoint: "203.0.113.7:51821" }] };
// the page gets swg-sub's mark (tests/sub_twin_selftest.py holds swg-sub's count); the panel counts the roster itself
const MARK = { "awg0@n1": true, "wg0@n1": true };
const subTw = TW.targets.filter(t => t.type !== "csqtt").map(t => S.tunName(t, S.tunTag({ ...t, twin: !!MARK[t.iface + "@" + t.node] }, t.type)));
const conf = t => "[Peer]\nEndpoint = 192.0.2.1:9\n";   // a stale line: the panel reads the interface's endpoint first (F5)
Store.describe = Object.fromEntries(["n1", "n2"].map(n => [n, Object.fromEntries(TW.targets.filter(t => t.node === n && t.endpoint).map(t => [t.iface, { endpoint: t.endpoint }]))]));
const panTw = TW.targets.filter(t => t.type !== "csqtt").map(t => wgTunnelName(t.node_name, t.ip, wgTwinTag(TW, t, twinPort(t, conf(t)))));
Store.describe = {};
const fb = wgTunnelName("q-node", "10.8.0.2/32", wgTwinTag(TW, TW.targets[0], twinPort(TW.targets[0], "[Peer]\nEndpoint = 203.0.113.7:51899\n")));
check("[5] the panel tags a twin by its interface's live endpoint (a stale config line loses, F5) — its own Endpoint line only when the panel has none",
      panTw[0] === "q-node-2-51820" && fb === "q-node-2-51899", [panTw[0], fb]);
check("[5] a device's two configs on one node: q-node-2-51820 and q-node-2-51830 (review F1: both were q-node-2)",
      subTw[0] === "q-node-2-51820" && subTw[1] === "q-node-2-51830", subTw);
check("[5] …its config on another node, and one on another interface with another octet, keep the short name",
      subTw[2] === "q-node2-2" && subTw[3] === "q-node-7", subTw);
check("[5] …every one of them named as the panel names it (wgTwinTag, the port from its config's Endpoint)",
      JSON.stringify(subTw) === JSON.stringify(panTw), { sub: subTw, panel: panTw });
const sv = subName({ node_name: "msk-main", ip: "10.21.0.3" }, "turn", { listen: "", service: "vk-turn-proxy-Moroka8-56010" });
const nc = subName({ node_name: "msk-main", ip: "10.21.0.3" }, "turn", { listen: "3478" });
check("[5] a sidecar whose proxy reports no listen port is tagged t, as on the panel — not by its service name (review F2)",
      sv === "msk-main-3-t" && nc === "msk-main-3-t", [sv, nc]);

done(MODE, MODE || "");
