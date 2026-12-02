/* Self-test — a downloaded config's file name (js/peer-ui.js wgTunnelName / confBase; the operator 2026-12-02: «User +
 * device, all sheets», then «a 15-char name» for a WireGuard tunnel).
 *
 * A .conf a WireGuard / AmneziaWG app imports becomes the tunnel's name there, and wg-quick (and the Android app, by the
 * same pattern) takes only letters, digits and _ = + . -, at most 15 characters — wg-quick refuses a longer file outright.
 * "anna-iPhone-msk-main" (20) was refused; 1.8.11's "anna-fra-edge-01" (16) already was.
 *
 * [1] A tunnel file's name: always [A-Za-z0-9_.-]{1,15} (long, short and odd node names); "<node>-<octet>", the node's part
 *     cut to fit and the octet kept whole; a node named in other letters reads "swg"; no tunnel IP → the node alone.
 * [2] Two devices on one node download different tunnel names; the same device's turn sidecar ("-t") differs from its
 *     WireGuard file and still fits.
 * [3] A text file's name says whose it is: user, title, node, octet — two same-titled devices of one user differ; a device
 *     with no user goes by its title, one with neither by "device".
 * [4] The call sites: the WireGuard card's Config and a turn proxy's .conf go through wgTunnelName; the turn and WDTT /
 *     csqtt sheets' text files through confBase with the device's IP.
 *
 * Run: node tests/spa_conf_names_selftest.mjs
 *      --perturb <nocut | nooctet | notag | wgsite | turnsite | txtoct>
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const F = "js/peer-ui.js";
const PLANTS = {   // [anchor, what it becomes]
  nocut: ['.replace(/[^A-Za-z0-9_.-]+/g, "").slice(0, 15 - tail.length)', '.replace(/[^A-Za-z0-9_.-]+/g, "")'],
  nooctet: ['const oct = ipOctet(ip), tail = (oct ? "-" + oct : "") + (tag ? "-" + tag : "");',
            'const oct = ipOctet(ip), tail = (tag ? "-" + tag : "");'],
  notag: ['wgTunnelName(Store.nodeName(t.node), t.ip, "t")', 'wgTunnelName(Store.nodeName(t.node), t.ip)'],
  wgsite: ["downloadConf(conf, wgTunnelName(dnode, t.ip))", "downloadConf(conf, confBase(peer, dnode, t.ip))"],
  turnsite: ['a.ext === "conf" ? wgTunnelName(', 'false ? wgTunnelName('],
  txtoct: ['"-" + node + (oct ? "-" + oct : "");', '"-" + node;'],
};
if (MODE && !PLANTS[MODE]) { console.log("unknown perturbation " + MODE); process.exit(2); }
let src = fs.readFileSync(path.join(ROOT, F), "utf8");
let file = path.join(ROOT, F);
if (MODE) {
  if (src.split(PLANTS[MODE][0]).length !== 2) { console.log("PLANT ANCHOR MISSING — this run would measure nothing: " + MODE); process.exit(1); }
  src = src.replace(PLANTS[MODE][0], PLANTS[MODE][1]);
  file = path.join(ROOT, "js", "__perturbed_peer-ui.js");
  fs.writeFileSync(file, src);
  process.on("exit", () => { try { fs.unlinkSync(file); } catch (_) { /* gone */ } });
}
const M = await import(pathToFileURL(file).href);
const { wgTunnelName, confBase } = M;
const WG = /^[A-Za-z0-9_=+.-]{1,15}$/;                     // wg-quick's interface-name rule (the file name before .conf)
const saved = b => b.replace(/[^\w.-]+/g, "_");             // what downloadConf keeps of a name (crypto.js)

// [1] a tunnel file's name
const nodes = ["fra-edge-01", "msk-main", "hetzner-helsinki-2", "a", "Москва", "node with spaces", "x".repeat(40), "n-01."];
const ips = ["10.21.0.3", "10.21.0.143", "10.99.3.43/32", "", "fd00::7"];
const all = [];
for (const n of nodes) for (const ip of ips) for (const tag of [undefined, "t"]) all.push([n, ip, tag, saved(wgTunnelName(n, ip, tag))]);
const bad = all.filter(([, , , w]) => !WG.test(w));
check("[1] every tunnel name is letters, digits, _ . - and at most 15 characters (" + all.length + " node × IP × tag)", !bad.length, bad.slice(0, 4));
check("[1] \"<node>-<octet>\": fra-edge-01 · 10.21.0.3 → fra-edge-01-3", wgTunnelName("fra-edge-01", "10.21.0.3") === "fra-edge-01-3",
      wgTunnelName("fra-edge-01", "10.21.0.3"));
check("[1] a long node is cut, the octet kept whole: hetzner-helsinki-2 · .143 → hetzner-hel-143",
      wgTunnelName("hetzner-helsinki-2", "10.21.0.143") === "hetzner-hel-143", wgTunnelName("hetzner-helsinki-2", "10.21.0.143"));
check("[1] a node named in other letters reads swg; no tunnel IP → the node alone",
      wgTunnelName("Москва", "10.21.0.3") === "swg-3" && wgTunnelName("msk-main", "") === "msk-main", [wgTunnelName("Москва", "10.21.0.3"), wgTunnelName("msk-main", "")]);

// [2] tunnel names apart
const a = wgTunnelName("hetzner-helsinki-2", "10.21.0.3"), b = wgTunnelName("hetzner-helsinki-2", "10.21.0.4");
const side = wgTunnelName("hetzner-helsinki-2", "10.21.0.3", "t");
check("[2] two devices on one node: different tunnel names", a !== b, [a, b]);
check("[2] the same device's turn sidecar differs from its WireGuard file, and still fits", side !== a && WG.test(side) && side.endsWith("-3-t"), [a, side]);

// [3] a text file's name
const t1 = confBase({ name: "anna", title: "iPhone" }, "msk-main", "10.21.0.3"), t2 = confBase({ name: "anna", title: "iPhone" }, "msk-main", "10.21.0.4");
check("[3] user, title, node, octet: anna-iPhone-msk-main-3", t1 === "anna-iPhone-msk-main-3", t1);
check("[3] two same-titled devices of one user differ", t1 !== t2, [t1, t2]);
check("[3] no user → its title; neither → device",
      confBase({ title: "gw" }, "msk-main", "10.21.0.9") === "gw-msk-main-9" && confBase({}, "msk-main", "") === "device-msk-main",
      [confBase({ title: "gw" }, "msk-main", "10.21.0.9"), confBase({}, "msk-main", "")]);

// [4] the call sites (the source is what runs; a revert to another name at a call site turns this RED)
check("[4] the WireGuard card's Config is named by wgTunnelName", src.includes("downloadConf(conf, wgTunnelName(dnode, t.ip))"));
check("[4] a turn proxy's .conf (the sidecar's tunnel file) too, tagged t",
      src.includes('a.ext === "conf" ? wgTunnelName(Store.nodeName(t.node), t.ip, "t")'));
check("[4] the turn and WDTT / csqtt sheets' text files by confBase with the device's IP",
      src.split("const base = confBase(peer, Store.nodeName(t.node), t.ip);").length === 3);

done(MODE, MODE || "");
