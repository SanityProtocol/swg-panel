/* Self-test — a downloaded config's file name (js/peer-ui.js wgTunnelName / confBase; the operator 2026-12-02: «User +
 * device, all sheets», then «a 15-char name» for a WireGuard tunnel).
 *
 * A .conf a WireGuard / AmneziaWG app imports becomes the tunnel's name there, and wg-quick (and the Android app, by the
 * same pattern) takes only letters, digits and _ = + . -, at most 15 characters — wg-quick refuses a longer file outright.
 * "anna-iPhone-msk-main" (20) was refused; 1.8.11's "anna-fra-edge-01" (16) already was.
 *
 * [1] A tunnel file's name: always [A-Za-z0-9_.-]{1,15} (long, short and odd node names); "<node>-<octet>", the node's part
 *     cut to fit, a cut one ending in a 2-character checksum of the whole name (two similar nodes stay apart, verify F15),
 *     and the octet kept whole; a node named in other letters reads "swg"; no tunnel IP → the node alone.
 * [2] Two devices on one node download different tunnel names; the same device's turn sidecar (tagged with the proxy's listen
 *     port) differs from its WireGuard file and still fits, and two proxies' sidecar files of one device differ (verify F10).
 *     A turn proxy's text file: confBase, the fork, the port.
 * [3] A text file's name says whose it is: user, title, node, octet — two same-titled devices of one user differ; a device
 *     with no user goes by its title, one with neither by "device".
 * [4] The call sites: the WireGuard card's Config goes through wgTunnelName, a turn proxy's download through turnFileName with
 *     the sheet's names; the turn and WDTT / csqtt sheets' text files through confBase with the device's IP.
 * [6] A device's two WireGuard / AmneziaWG configs on one node (the octet is the device's on every interface): each tagged
 *     with the port its config dials ("q-node-2-51820", "q-node-2-51830"); one config on a node, or a twin on another node,
 *     untagged; a csqtt / WDTT target never counts (review F1 of card1-screens: both saved "q-node-2.conf").
 * [5] The turn sheet's Download, clicked (verify F9 F12: its handler used `t`, its CALLER's variable, and threw ReferenceError
 *     on the click while [4]'s text check passed): the real TurnCfgItem with a sidecar's and a link's artifact, its own
 *     onClick run, the saved name read back — no error, the names turnFileName gives, a Primary and a Backup apart (F15).
 * [7] The same sheet's «No VK call link set» goes by the chosen app: with no link, FreeTurn's says it, Rawline's does not.
 *
 * Run: node tests/spa_conf_names_selftest.mjs
 *      --perturb <nocut | nosum | nooctet | notag | wgsite | turnsite | txtoct | turnscope | notwin | liveport | vknote>
 */
import fs from "node:fs";
import vm from "node:vm";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const F = "js/peer-ui.js";
const PLANTS = {   // [anchor, what it becomes]
  nocut: ["const head = clean.length <= room ? ", "const head = true ? "],
  nosum: ['clean.slice(0, room - 2).replace(/[-_.]+$/, "") + nameSum(node)', 'clean.slice(0, room).replace(/[-_.]+$/, "")'],
  nooctet: ['const oct = ipOctet(ip), tail = (oct ? "-" + oct : "") + (tag ? "-" + tag : ""), room = 15 - tail.length;',
            'const oct = ipOctet(ip), tail = (tag ? "-" + tag : ""), room = 15 - tail.length;'],
  notag: ['wgTunnelName(names.node, names.ip, port || "t")', 'wgTunnelName(names.node, names.ip, "t")'],
  wgsite: ["downloadConf(conf, wgTunnelName(dnode, t.ip, wgTwinTag(peer, t, twinPort(t, conf))))", "downloadConf(conf, confBase(peer, dnode, t.ip))"],
  liveport: ["const twinPort = (t, conf) => (/:(\\d+)$/.exec(String((Store.ifaceMeta(t.node, t.iface) || {}).endpoint || \"\")) || [])[1] || confPort(conf);",
             "const twinPort = (t, conf) => confPort(conf);"],
  notwin: ["&& ipOctet(x.ip) === ipOctet(t.ip)).length > 1 ? String(port || \"\") : \"\";", "&& ipOctet(x.ip) === ipOctet(t.ip)).length > 1 ? \"\" : \"\";"],
  turnsite: ["downloadConf(text, turnFileName(a, tp, names), a.ext)", "downloadConf(text, names.base, a.ext)"],
  turnscope: ["downloadConf(text, turnFileName(a, tp, names), a.ext)",           // round 2's bug: the caller's `t` in the handler
              "downloadConf(text, turnFileName(a, tp, { ...names, ip: t.ip }), a.ext)"],
  vknote: ["html`${a.vkMissing ? html", "html`${!vk ? html"],               // the notice from the user's links, not from the chosen app
  txtoct: ['"-" + node + (oct ? "-" + oct : "");', '"-" + node;'],
};
if (MODE && !PLANTS[MODE]) { console.log("unknown perturbation " + MODE); process.exit(2); }
let src = fs.readFileSync(path.join(ROOT, F), "utf8");
let file = path.join(ROOT, F);
if (MODE) {
  if (src.split(PLANTS[MODE][0]).length !== 2) { console.log("PLANT ANCHOR MISSING — this run would measure nothing: " + MODE); process.exit(1); }
  src = src.replace(PLANTS[MODE][0], PLANTS[MODE][1]);
  // each run its own copy: the card's plants run side by side in one tree, and a shared name let one run import another
  // plant's copy (card1-screens: notag read GREEN beside wgsite, whose change no runtime check reads)
  file = path.join(ROOT, "js", "__perturbed_peer-ui." + process.pid + ".js");
  fs.writeFileSync(file, src);
  process.on("exit", () => { try { fs.unlinkSync(file); } catch (_) { /* gone */ } });
}
const M = await import(pathToFileURL(file).href);
const { wgTunnelName, confBase, turnFileName, wgTwinTag, confPort, twinPort } = M;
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
const hh1 = wgTunnelName("hetzner-helsinki-1", "10.21.0.143"), hh2 = wgTunnelName("hetzner-helsinki-2", "10.21.0.143");
check("[1] a long node is cut, ends in a 2-character checksum of its whole name, the octet kept whole: hetzner-helsinki-2 · .143 → hetzner-h??-143",
      /^hetzner-h[0-9a-z]{2}-143$/.test(hh2), hh2);
check("[1] two nodes cut to the same letters keep different names (a device's Primary and Backup share its octet, verify F15)",
      hh1 !== hh2 && wgTunnelName("fra-edge-01", "10.21.0.123", "56002") !== wgTunnelName("fra-edge-02", "10.21.0.123", "56002"),
      [hh1, hh2, wgTunnelName("fra-edge-01", "10.21.0.123", "56002"), wgTunnelName("fra-edge-02", "10.21.0.123", "56002")]);
check("[1] a name that fits stays whole, no checksum: msk-main · .3 · 3478 → msk-main-3-3478",
      wgTunnelName("msk-main", "10.21.0.3", "3478") === "msk-main-3-3478", wgTunnelName("msk-main", "10.21.0.3", "3478"));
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
check("[4] the WireGuard card's Config is named by wgTunnelName, tagged when the device has a twin config on the node",
      src.includes("downloadConf(conf, wgTunnelName(dnode, t.ip, wgTwinTag(peer, t, twinPort(t, conf))))"));

// [6] twin configs on one node
const TW = { targets: [{ node: "n1", iface: "awg0", type: "awg", ip: "10.8.0.2/32" }, { node: "n1", iface: "wg0", type: "wg", ip: "10.7.0.2/32" },
                       { node: "n1", iface: "csqtt1", type: "csqtt" }, { node: "n2", iface: "awg0", type: "awg", ip: "10.8.0.2/32" },
                       { node: "n1", iface: "awg1", type: "awg", ip: "10.9.0.7/32" }] };
const cf = p => "[Interface]\nPrivateKey = a\nAddress = 10.8.0.2/32\n\n[Peer]\nPublicKey = b\nEndpoint = 203.0.113.7:" + p + "\nAllowedIPs = 0.0.0.0/0\n";
const tw = TW.targets.map(t => wgTunnelName("q-node", t.ip, wgTwinTag(TW, t, confPort(cf(t.iface === "wg0" ? 51830 : 51820)))));
check("[6] a device's two configs on one node: q-node-2-51820 and q-node-2-51830, by the port each config dials",
      tw[0] === "q-node-2-51820" && tw[1] === "q-node-2-51830", tw);
check("[6] …its config on another node, and its one config on another interface (another octet), keep the short name",
      tw[3] === "q-node-2" && tw[4] === "q-node-7", tw);
const { Store: ST } = await import(path.join(ROOT, "js", "store.js"));
ST.describe = { n1: { wg0: { endpoint: "203.0.113.7:51832" } } };
const lp = [twinPort({ node: "n1", iface: "wg0" }, cf(51830)), twinPort({ node: "n1", iface: "awg0" }, cf(51820))];
ST.describe = {};
check("[6] the port is the interface's live endpoint, as the subscription page reads it (a stale config line loses, review F5); the config's own Endpoint line without one",
      lp[0] === "51832" && lp[1] === "51820", lp);
check("[6] confPort reads the Endpoint's port (IPv6 in brackets too); a config without one gives no tag",
      confPort(cf(51830)) === "51830" && confPort("[Peer]\nEndpoint = [2001:db8::1]:443\n") === "443" && confPort("[Interface]\n") === "", [confPort(cf(51830))]);
check("[4] a turn proxy's download by turnFileName with the sheet's names",
      src.includes("downloadConf(text, turnFileName(a, tp, names), a.ext)")
      && src.includes("const names = { base: confBase(peer, Store.nodeName(t.node), t.ip), node: Store.nodeName(t.node), ip: t.ip };"));
check("[4] the WDTT / csqtt sheet's text files by confBase with the device's IP",
      src.includes("const base = confBase(peer, Store.nodeName(t.node), t.ip);"));

// [5] the turn sheet's Download, clicked: TurnCfgItem rendered as the sheet renders it (its hooks run outside a DOM — preact's
// render hook given a bare component), a sidecar's artifact and a link's from turn-artifacts.js, the button's own onClick run,
// and the name downloadConf gives the <a> read back. A name the handler cannot reach throws here, as it did on the click.
vm.runInThisContext(fs.readFileSync(path.join(ROOT, "turn-artifacts.js"), "utf8"), { filename: "turn-artifacts.js" });
const { options } = await import("preact");
const got = [];
const mkCE = document.createElement;
document.createElement = tag => tag === "a" ? { click() { got.push(this.download); } } : mkCE(tag);
const buttons = (v, out = []) => { if (!v || typeof v !== "object") return out; if (Array.isArray(v)) { v.forEach(x => buttons(x, out)); return out; }
  if (v.props) { if (v.type === "button" && typeof v.props.onClick === "function") out.push(v); buttons(v.props.children, out); } return out; };
const CONF = "[Interface]\nPrivateKey = aaaa\nAddress = 10.21.0.123/32\n[Peer]\nPublicKey = bbbb\nEndpoint = 203.0.113.9:51820\nAllowedIPs = 0.0.0.0/0\n";
function clickDownload(tp, client, names) {
  const props = { conf: CONF, tp, vk: "https://vk.com/call/join/abc", vkLinks: ["https://vk.com/call/join/abc"], names, client, os: "linux" };
  if (options.__r) options.__r({ __c: { setState() {}, props } });
  const dl = buttons(M.TurnCfgItem(props)).filter(b => String(b.props.onClick).includes("downloadConf"));
  got.length = 0;
  try { dl.forEach(b => b.props.onClick()); } catch (e) { return { buttons: dl.length, error: String(e && e.message || e) }; }
  return { buttons: dl.length, names: [...got] };
}
const N1 = { base: "anna-iPhone-fra-edge-01-123", node: "fra-edge-01", ip: "10.21.0.123/32" };
const sc1 = clickDownload({ service: "vk-turn-proxy-Moroka8-56002", listen: "0.0.0.0:56002" }, { encoder: "sidecar" }, N1);
check("[5] a sidecar's Download .conf, clicked: no error, one file named by turnFileName — fra-edge-01 · .123 · :56002",
      sc1.buttons === 1 && !sc1.error && sc1.names.length === 1 && sc1.names[0] === turnFileName({ ext: "conf" }, { listen: ":56002" }, N1) + ".conf"
      && WG.test(sc1.names[0].replace(/\.conf$/, "")), sc1);
const sc2 = clickDownload({ service: "vk-turn-proxy-Moroka8-56002", listen: "0.0.0.0:56002" }, { encoder: "sidecar" }, { ...N1, node: "fra-edge-02" });
check("[5] …the same device's Backup on fra-edge-02 (same octet, same port) downloads another name (verify F15)",
      sc2.names && sc1.names && sc2.names[0] !== sc1.names[0], [sc1, sc2]);
const tx = clickDownload({ service: "vk-turn-proxy-samosvalishe-56005", listen: "0.0.0.0:56005", wrap_key: "k".repeat(64) }, undefined, N1);
check("[5] a link's Download (a text file), clicked: no error, named confBase · fork · port",
      tx.buttons === 1 && !tx.error && tx.names.length === 1 && tx.names[0].startsWith(N1.base + "-") && /-56005\.\w+$/.test(tx.names[0]), tx);

// [7] the sheet's notice about a missing call link
const warned = (enc, vkLinks) => {
  const props = { conf: CONF, tp: { service: "free-turn-56009", listen: "0.0.0.0:56009", wrap_key: "ab".repeat(32), params: "-obf-profile rtpopus" }, vk: "", vkLinks, names: N1, client: { encoder: enc }, os: "android" };
  if (options.__r) options.__r({ __c: { setState() {}, props } });
  const find = v => !!v && typeof v === "object" && (Array.isArray(v) ? v.some(find) : !!v.props && (v.props.class === "notice warn" || find(v.props.children)));
  return find(M.TurnCfgItem(props));
};
const vkn = [warned("freeturn", []), warned("rawline", []), warned("freeturn", ["https://calls.myteam.mail.ru/join/AbCdEfGhIjKlMnOp12"])];
check("[7] no call link: FreeTurn's config says so, Rawline's (VK Teams, no link needed) and FreeTurn's with a Teams link do not",
      vkn.join() === "true,false,false", vkn);

done(MODE, MODE || "");
