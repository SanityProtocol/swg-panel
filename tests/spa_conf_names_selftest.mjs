/* Self-test — a downloaded config's file name (js/peer-ui.js wgTunnelName / confBase; the operator 2026-12-02: «User +
 * device, all sheets», then «a 15-char name» for a WireGuard tunnel).
 *
 * A .conf a WireGuard / AmneziaWG app imports becomes the tunnel's name there, and wg-quick (and the Android app, by the
 * same pattern) takes only letters, digits and _ = + . -, at most 15 characters — wg-quick refuses a longer file outright.
 * "anna-iPhone-msk-main" (20) was refused; 1.8.11's "anna-fra-edge-01" (16) already was.
 *
 * [1] A tunnel file's name: always [A-Za-z0-9_.-]{1,15} (long, short and odd node names); "<node>-<octet>", the node's part
 *     cut to fit and the octet kept whole; a node named in other letters reads "swg"; no tunnel IP → the node alone.
 * [2] Two devices on one node download different tunnel names; the same device's turn sidecar (tagged with the proxy's listen
 *     port) differs from its WireGuard file and still fits, and two proxies' sidecar files of one device differ (verify F10).
 *     A turn proxy's text file: confBase, the fork, the port.
 * [3] A text file's name says whose it is: user, title, node, octet — two same-titled devices of one user differ; a device
 *     with no user goes by its title, one with neither by "device".
 * [4] The call sites: the WireGuard card's Config goes through wgTunnelName, a turn proxy's download through turnFileName with
 *     the sheet's names; the turn and WDTT / csqtt sheets' text files through confBase with the device's IP.
 * [5] Every name a download handler in peer-ui.js uses is in scope where it runs (verify F9 F12: the turn sheet's handler used
 *     `t`, its CALLER's variable, and threw ReferenceError on the click while [4]'s text check passed). For each downloadConf(…)
 *     call: the enclosing function's parameters, its locals and arrow parameters above the call, the module's top-level names
 *     and imports, and the JS globals — any other name is red.
 *
 * Run: node tests/spa_conf_names_selftest.mjs
 *      --perturb <nocut | nooctet | notag | wgsite | turnsite | txtoct | turnscope>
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
  notag: ['wgTunnelName(names.node, names.ip, port || "t")', 'wgTunnelName(names.node, names.ip, "t")'],
  wgsite: ["downloadConf(conf, wgTunnelName(dnode, t.ip))", "downloadConf(conf, confBase(peer, dnode, t.ip))"],
  turnsite: ["downloadConf(text, turnFileName(a, tp, names), a.ext)", "downloadConf(text, names.base, a.ext)"],
  turnscope: ["downloadConf(text, turnFileName(a, tp, names), a.ext)",           // round 2's bug: the caller's `t` in the handler
              "downloadConf(text, turnFileName(a, tp, { ...names, ip: t.ip }), a.ext)"],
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
const { wgTunnelName, confBase, turnFileName } = M;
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
const names = { base: "anna-iPhone-hetzner-helsinki-2-3", node: "hetzner-helsinki-2", ip: "10.21.0.3" };
const conf = { ext: "conf", fork: "samosvalishe" }, link = { ext: "txt", fork: "samosvalishe" };
const side = turnFileName(conf, { listen: "0.0.0.0:3478" }, names), side2 = turnFileName(conf, { listen: "0.0.0.0:56000" }, names);
check("[2] two devices on one node: different tunnel names", a !== b, [a, b]);
check("[2] the same device's turn sidecar differs from its WireGuard file, carries the proxy's port and still fits",
      side !== a && WG.test(saved(side)) && side.endsWith("-3-3478"), [a, side]);
check("[2] one device's sidecar files from two proxies on one node differ (verify F10), both fit",
      side !== side2 && WG.test(saved(side2)) && side2.endsWith("-3-56000"), [side, side2]);
check("[2] msk-main · .3 · port 3478 → msk-main-3-3478; a proxy with no port → \"t\"",
      turnFileName(conf, { listen: ":3478" }, { ...names, node: "msk-main" }) === "msk-main-3-3478"
      && turnFileName(conf, { listen: "" }, { ...names, node: "msk-main" }) === "msk-main-3-t",
      [turnFileName(conf, { listen: ":3478" }, { ...names, node: "msk-main" }), turnFileName(conf, { listen: "" }, { ...names, node: "msk-main" })]);
const txt = turnFileName(link, { listen: "0.0.0.0:3478" }, names);
check("[2] a turn proxy's text file: confBase, the fork, the port", txt.startsWith(names.base + "-") && txt.endsWith("-3478"), txt);

// [3] a text file's name
const t1 = confBase({ name: "anna", title: "iPhone" }, "msk-main", "10.21.0.3"), t2 = confBase({ name: "anna", title: "iPhone" }, "msk-main", "10.21.0.4");
check("[3] user, title, node, octet: anna-iPhone-msk-main-3", t1 === "anna-iPhone-msk-main-3", t1);
check("[3] two same-titled devices of one user differ", t1 !== t2, [t1, t2]);
check("[3] no user → its title; neither → device",
      confBase({ title: "gw" }, "msk-main", "10.21.0.9") === "gw-msk-main-9" && confBase({}, "msk-main", "") === "device-msk-main",
      [confBase({ title: "gw" }, "msk-main", "10.21.0.9"), confBase({}, "msk-main", "")]);

// [4] the call sites (the source is what runs; a revert to another name at a call site turns this RED)
check("[4] the WireGuard card's Config is named by wgTunnelName", src.includes("downloadConf(conf, wgTunnelName(dnode, t.ip))"));
check("[4] a turn proxy's download by turnFileName with the sheet's names",
      src.includes("downloadConf(text, turnFileName(a, tp, names), a.ext)")
      && src.includes("const names = { base: confBase(peer, Store.nodeName(t.node), t.ip), node: Store.nodeName(t.node), ip: t.ip };"));
check("[4] the WDTT / csqtt sheet's text files by confBase with the device's IP",
      src.includes("const base = confBase(peer, Store.nodeName(t.node), t.ip);"));

// [5] the names each download handler uses are in scope where it runs
const GLOBALS = new Set("undefined null true false NaN Infinity Math String Number Boolean JSON Object Array Date Promise window document navigator console encodeURIComponent".split(" "));
const IDENT = /(?<![.\w$])[A-Za-z_$][\w$]*/g;
const stripStr = x => x.replace(/"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|`(?:[^`\\]|\\.)*`/g, '""');
const idents = x => new Set((stripStr(x).match(IDENT) || []));
const modNames = new Set();
for (const m of src.matchAll(/^(?:export )?(?:async )?function\*? ([\w$]+)/gm)) modNames.add(m[1]);
for (const m of src.matchAll(/^(?:export )?(?:const|let|var) ([\w$]+)/gm)) modNames.add(m[1]);
for (const m of src.matchAll(/^import\s*\{([^}]*)\}\s*from/gm)) for (const n of m[1].split(",")) { const k = n.trim().split(/\s+as\s+/).pop(); if (k) modNames.add(k); }
for (const m of src.matchAll(/^import ([\w$]+) from/gm)) modNames.add(m[1]);
const KEYWORDS = new Set("const let var function return new typeof instanceof in of if else await async this".split(" "));
const sites = [...src.matchAll(/downloadConf\(/g)].map(m => m.index);
const outOfScope = [];
for (const at of sites) {
  let depth = 0, end = at + "downloadConf".length;          // the call's own text, to its closing parenthesis
  for (; end < src.length; end++) { const c = src[end]; if (c === "(") depth++; else if (c === ")" && --depth === 0) break; }
  const call = src.slice(at, end + 1);
  const fnAt = Math.max(...[...src.slice(0, at).matchAll(/\n(?:export )?function [\w$]+\(/g)].map(m => m.index));
  const before = src.slice(fnAt, at);
  const local = idents((before.match(/^\n(?:export )?function [\w$]+\(([^)]*)\)/) || [])[1] || "");
  // A local or an arrow's parameter counts only while its block or call is still open at the call: from where it is
  // declared to the call, the brackets never close below their level there ("then(t => …)" above the call is not in scope).
  const flat = before.replace(/"(?:[^"\\]|\\.)*"/g, q => '"' + " ".repeat(q.length - 2) + '"');
  const open = p => { let d = 0; for (let i = p; i < flat.length; i++) { const c = flat[i];
    if (c === "(" || c === "[" || c === "{") d++; else if ((c === ")" || c === "]" || c === "}") && --d < 0) return false; } return true; };
  const add = (m, names) => { if (open(m.index)) for (const n of names) local.add(n); };
  for (const m of flat.matchAll(/\b(?:const|let|var)\s+([^;=]+?)\s*=/g)) add(m, idents(m[1]));
  for (const m of flat.matchAll(/,\s*([\w$]+)\s*=(?![=>])/g)) add(m, [m[1]]);    // const a = …, b = …
  for (const m of flat.matchAll(/\(([^()]*)\)\s*=>/g)) add({ index: m.index + 1 }, idents(m[1]));
  for (const m of flat.matchAll(/([\w$]+)\s*=>/g)) add(m, [m[1]]);
  const keyed = new Set([...stripStr(call).matchAll(/[{,]\s*([\w$]+)\s*:/g)].map(m => m[1]));   // { v1: … } keys are not names
  for (const n of idents(call)) if (!local.has(n) && !modNames.has(n) && !GLOBALS.has(n) && !KEYWORDS.has(n) && !keyed.has(n))
    outOfScope.push(src.slice(0, at).split("\n").length + ": " + n);
}
check("[5] every name the " + sites.length + " download handlers in peer-ui.js use is in scope where they run", sites.length >= 4 && !outOfScope.length, outOfScope);

done(MODE, MODE || "");
