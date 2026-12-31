/* Self-test — when a device was last online (1.8.14, cards csqtt-last-online-1814 and wg-last-online-1814; the node's half:
 * tests/last_online_node_selftest.py). The operator, 2026-12-23: a user ONLINE through csqtt read «2d» in the Users list — the
 * age of the device's WireGuard config — and the csqtt device's own row could only say «0s» or «—». Three places read the age
 * three ways; now ONE reader (reconcile.js targetSeenAge) is behind the device's «Online» cell, the user's row and the online
 * lists, and a keyless device's age is the one its node measured (seen_age).
 *
 *  [1] the reader, a device's row: wg/awg = the handshake's age; a csqtt / WDTT device = the node's seen_age — online (3 s),
 *      offline (5 min, 2 h), never seen (nothing); the screens' name for it (model.js tgtSeenAge) is that same function
 *  [2] the user's row: the freshest of ALL the user's devices, whatever their kind — online through csqtt beside a WireGuard
 *      config 2 days old reads «3s», not «2d»; a user with only an offline csqtt device reads its age, not «Never»; the
 *      Users list sorts by it
 *  [3] the online lists (a peer's lastHandshakeAge): the same age, in the fleet's list, a node's, a csqtt server's
 *  [4] a node too old to send the age: today's display — «0s» while online, nothing otherwise
 *  [5] a failover pair: the fresher of its two members' ages — online on the failover node, or just gone offline there, a device
 *      does not jump to the primary's older time (review F3); the rest of its row stays the serving member's; while only ONE
 *      member is updated, a device online on the other reads «0s», never the updated member's old time (the verify's F5)
 *  [6] a value that is not a whole age (a string, negative, NaN) never counts
 *  [7] a node that stopped reporting: its figure stopped with it, so the time since its last report is added — a device seen
 *      3 s before the node died two days ago reads «2d», not «3s» (review F1); with no report time at all: nothing
 *  [8] wg/awg by the same rule (card wg-last-online-1814): a dead node's frozen «20s» reads «2d»; the time the node kept when
 *      WireGuard lost its own (seen_age) is shown and decides nothing — status, Restricted and online read the handshake; a pair
 *      takes the fresher member; the device sheet's «handshake» row reads the same function
 *
 * Run: node tests/spa_last_online_selftest.mjs
 *        --perturb <reader|oldnode|model|userrow|lists|pair|stale|badvalue|wgtoday|wgkept|wgpair|wgverdict|sheet> → RED
 *      (oldnode also breaks [5]'s last two checks: a pair with ONE member updated — the verify's F5)
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  // the node's age is not read: a keyless device's row is today's «0s» or «—»
  reader: ["reconcile.js", "  return t && t.seenAge != null ? t.seenAge : null;\n}", "  return !t ? null : t.observed ? t.seenAge : (t.kwXfer && t.online) ? 0 : null;\n}"],
  // a member too old to send an age says nothing, online or not
  oldnode: ["reconcile.js", "    return d && d.online && nodeStatus[n] === \"live\" ? 0 : null;\n", "    return null;\n"],
  // the screens keep a reader of their own
  model: ["js/model.js", "export const tgtSeenAge = targetSeenAge;",
          "export const tgtSeenAge = t => (t && t.observed) ? t.observed.handshake_age : ((t && t.kwXfer && t.online) ? 0 : null);"],
  // the user's row reads the handshake off the traffic record: a keyless device never counts
  userrow: ["js/views.js", "    const a = tgtSeenAge(t);   // the freshest of the user's devices, whatever their kind — the device rows' own reader\n"
            + "    if (a != null) last = (last == null) ? a : Math.min(last, a);\n    const o = tgtXfer(t); if (!o) continue;\n",
            "    const o = tgtXfer(t); if (!o) continue;\n    if (o.handshake_age != null) last = (last == null) ? o.handshake_age : Math.min(last, o.handshake_age);\n"],
  // the online lists fold WireGuard handshakes only
  lists: ["reconcile.js", "      const a = targetSeenAge(d);\n", "      const a = d.observed ? targetSeenAge(d) : null;\n"],
  // on a pair the age is the serving member's alone
  pair: ["reconcile.js", "const seenAge = freshest((smb ? [t.node, smb] : [t.node]).map(", "const seenAge = freshest([ssn].map("],
  // a node that stopped reporting keeps its last figure as it was
  stale: ["reconcile.js", "return nodeLag[n] != null ? a + nodeLag[n] : null;\n", "return nodeLag[n] != null ? a : null;\n"],
  badvalue: ["reconcile.js", "find(v => Number.isFinite(v) && v >= 0)", "find(v => v != null)"],
  // wg/awg as before the card: the serving member's handshake as it stands
  wgtoday: ["reconcile.js", "seenAge: freshest((mb ? [t.node, mb] : [t.node]).map(n => ageOn(n, observed[n + \"|\" + t.iface + \"|\" + pubkey]))),", "seenAge: obs && obs.handshake_age != null ? obs.handshake_age : null,"],
  // the time the node kept is not read for a wg/awg peer
  wgkept: ["reconcile.js", "ageOn(n, observed[n + \"|\" + t.iface + \"|\" + pubkey])", "ageOn(n, { ...observed[n + \"|\" + t.iface + \"|\" + pubkey], seen_age: null })"],
  wgpair: ["reconcile.js", "seenAge: freshest((mb ? [t.node, mb] : [t.node]).map(", "seenAge: freshest([sn].map("],
  // a kept time clears the «never got in» verdict
  wgverdict: ["reconcile.js", "&& obs.handshake_age == null && (now", "&& obs.handshake_age == null && obs.seen_age == null && (now"],
  sheet: ["js/peer-ui.js", "seen(tgtSeenAge(lt))", "lt.observed ? seen(lt.observed.handshake_age) : \"—\""],
};
if (MODE && !PLANTS[MODE]) { console.log("unknown --perturb " + MODE); process.exit(2); }
// a plant edits a COPY beside the original, imported in its place
const made = [];
async function mod(rel) {
  const real = path.join(ROOT, rel);
  if (!MODE || PLANTS[MODE][0] !== rel) return import(pathToFileURL(real).href);
  const [, old, nu] = PLANTS[MODE];
  const s = fs.readFileSync(real, "utf8");
  if (s.split(old).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
  const copy = path.join(path.dirname(real), "__perturbed_lo_" + process.pid + "_" + path.basename(real));   // per process: plant runs go side by side
  fs.writeFileSync(copy, s.replace(old, () => nu)); made.push(copy);
  return import(pathToFileURL(copy).href);
}
let R, M, V;
try { R = await mod("reconcile.js"); M = await mod("js/model.js"); V = await mod("js/views.js"); } finally { made.forEach(p => fs.rmSync(p, { force: true })); }
const { Store } = await import(pathToFileURL(path.join(ROOT, "js", "store.js")).href);
const U = await import(pathToFileURL(path.join(ROOT, "js", "util.js")).href);
const REAL = await import(pathToFileURL(path.join(ROOT, "reconcile.js")).href);   // the tree's own, whatever is planted
const reader = R.targetSeenAge || (() => "this tree has no targetSeenAge");   // today's code: the checks go red one by one

// ── the fleet: n1 with its failover node n2 (both current), n3 a node too old to send the age ──────────────────────────────
const NOW = 1798000000000, S = NOW / 1000, DAY2 = 172800;
const wg = (key, age, on = false) => ({ public_key: key, online: on, handshake_age: age, endpoint: "198.51.100.7:4500", allowed_ips: "10.8.0.2/32" });
const pw = (on, age, o = {}) => ({ online: on, ip: "10.66.67.9", up_bytes: 10, down_bytes: 20, rx_speed: 0, tx_speed: 0, ...(age === undefined ? {} : { seen_age: age }), ...o });
const stats = {
  n1: { generated_at: S, interfaces: { awg0: { peers: [wg("K-anna", DAY2), wg("K-gleb", 86400)] } },
        csqtt: [{ iface: "csqtt1", active: "active", passwords: { cAnna: pw(true, 3), cBoris: pw(false, 300), cVera: pw(false), cEgor: pw(false, 9000), cFedor: pw(false, 600),
                                                                   cKira: pw(false, 9000), cLev: pw(true),   // Kira, Lev: the OTHER member answers as a node too old to send an age
                                                                   cBad1: pw(false, "12"), cBad2: pw(false, -5), cBad3: pw(true, NaN) } }],
        wdtt: [{ iface: "wdtt1", active: "active", passwords: { wGleb: pw(false, 7200) } }] },
  n2: { generated_at: S, csqtt: [{ iface: "csqtt1", active: "active", passwords: { cEgor: pw(true, 4), cFedor: pw(false, 50), cKira: pw(true), cLev: pw(false, 7000) } }] },
  n3: { generated_at: S, csqtt: [{ iface: "csqtt1", active: "active", passwords: { cDina: pw(true), cDina2: pw(false) } }] },
  n4: { generated_at: S - DAY2, csqtt: [{ iface: "csqtt1", active: "active", passwords: { cGone: pw(true, 3) } }] },   // died two days ago, mid-session
  n5: { csqtt: [{ iface: "csqtt1", active: "active", passwords: { cLost: pw(false, 40) } }] },                           // nothing says when it last reported
};
const users = Object.fromEntries(["Anna", "Boris", "Vera", "Gleb", "Dina", "Egor", "Fedor", "Bad", "Zina", "Yuri", "Kira", "Lev"].map((n, i) => ["u" + (i + 1), { id: "u" + (i + 1), name: n }]));
const cq = (node, o = {}) => ({ node, iface: "csqtt1", ip: "", type: "csqtt", ...o });
const peer = (id, uid, o) => ({ id, user_id: uid, title: id, pubkey: o.key || "", created_at: S - 9e6, csqtt_password: o.c || "", wdtt_password: o.w || "", targets: o.targets });
const roster = { users, peers: Object.fromEntries([
  peer("anna", "u1", { key: "K-anna", c: "cAnna", targets: [{ node: "n1", iface: "awg0", ip: "10.8.0.2", type: "awg" }, cq("n1")] }),   // the operator's case
  peer("boris", "u2", { c: "cBoris", targets: [cq("n1")] }),
  peer("vera", "u3", { c: "cVera", targets: [cq("n1")] }),
  peer("gleb-wg", "u4", { key: "K-gleb", targets: [{ node: "n1", iface: "awg0", ip: "10.8.0.3", type: "awg" }] }),
  peer("gleb-wdtt", "u4", { w: "wGleb", targets: [{ node: "n1", iface: "wdtt1", ip: "", type: "wdtt" }] }),
  peer("dina", "u5", { c: "cDina", targets: [cq("n3")] }),
  peer("dina2", "u5", { c: "cDina2", targets: [cq("n3")] }),
  peer("egor", "u6", { c: "cEgor", targets: [cq("n1")] }),      // online on the failover node n2
  peer("fedor", "u7", { c: "cFedor", targets: [cq("n1")] }),    // offline on both
  peer("bad1", "u8", { c: "cBad1", targets: [cq("n1")] }), peer("bad2", "u8", { c: "cBad2", targets: [cq("n1")] }), peer("bad3", "u8", { c: "cBad3", targets: [cq("n1")] }),
  peer("zina", "u9", { c: "cGone", targets: [cq("n4")] }), peer("yuri", "u10", { c: "cLost", targets: [cq("n5")] }),
  peer("kira", "u11", { c: "cKira", targets: [cq("n1")] }), peer("lev", "u12", { c: "cLev", targets: [cq("n1")] }),
].map(p => [p.id, p])) };
Store.roster = roster; Store.stats = stats;
Store.recon = R.reconcile(roster, stats, NOW, { nodeSeen: { n1: S, n2: S, n3: S, n4: S - DAY2 }, mirrors: { n1: "n2" } });
const P = id => Store.recon.peers.find(p => p.id === id);
const tgt = (id, iface) => P(id).targets.find(t => t.iface === iface);
const age = (id, iface) => M.tgtSeenAge(tgt(id, iface));
const both = (id, iface, want) => age(id, iface) === want && reader(tgt(id, iface)) === want;   // the screens' name and reconcile's own

// [1]
check("[1] the screens' reader IS reconcile's (one function)", !!REAL.targetSeenAge && M.tgtSeenAge === REAL.targetSeenAge);
check("[1] wg/awg: the handshake's age", both("anna", "awg0", DAY2), age("anna", "awg0"));
check("[1] csqtt, online: the node's age (3 s)", both("anna", "csqtt1", 3), age("anna", "csqtt1"));
check("[1] csqtt, went offline 5 min ago: «5m», not «—»", both("boris", "csqtt1", 300)
  && U.seen(age("boris", "csqtt1")) === "5m", [age("boris", "csqtt1"), U.seen(age("boris", "csqtt1"))]);
check("[1] WDTT, offline for 2 h: «2h»", both("gleb-wdtt", "wdtt1", 7200) && U.seen(age("gleb-wdtt", "wdtt1")) === "2h", age("gleb-wdtt", "wdtt1"));
check("[1] never seen: nothing («—»)", both("vera", "csqtt1", null) && U.seen(age("vera", "csqtt1")) === "—", age("vera", "csqtt1"));
check("[1] no target: nothing", reader(null) === null && reader(undefined) === null);

// [2]
const last = uid => V.userStats(uid).last;
check("[2] online through csqtt beside a WireGuard config 2 days old: the user's row reads «3s», not «2d»", last("u1") === 3 && U.seen(last("u1")) === "3s", [last("u1"), U.seen(last("u1"))]);
check("[2] only an offline csqtt device: its age, not «Never»", last("u2") === 300, last("u2"));
check("[2] a device that was never seen: «Never»", last("u3") === null, last("u3"));
check("[2] a WDTT device 2 h ago beside a WireGuard one a day ago: the fresher", last("u4") === 7200, last("u4"));
check("[2] the row's traffic figures are untouched", V.userStats("u1").rxb === 10 && V.userStats("u1").txb === 20, V.userStats("u1"));
const order = ["u1", "u2", "u3", "u4"].map(id => Store.recon.users.find(u => u.id === id)).sort((a, b) => V.USER_SORT.last(a) - V.USER_SORT.last(b)).map(u => u.name);
check("[2] the Users list sorts by it", order.join() === "Anna,Boris,Gleb,Vera", order);

// [3]
check("[3] a peer's own «last seen» is the freshest of its deployments", P("anna").lastHandshakeAge === 3 && P("boris").lastHandshakeAge === 300 && P("vera").lastHandshakeAge === null
  && P("gleb-wg").lastHandshakeAge === 86400, [P("anna").lastHandshakeAge, P("boris").lastHandshakeAge, P("vera").lastHandshakeAge]);
const row = (rows, title) => (rows.find(r => r.title === title) || {}).lastAge;
check("[3] the fleet's online devices: Anna's reads 3", row(V.onlinePeerRows(null), "anna") === 3, V.onlinePeerRows(null).map(r => [r.title, r.lastAge]));
check("[3] the node's online devices", row(V.onlinePeerRows("n1"), "anna") === 3, V.onlinePeerRows("n1").map(r => [r.title, r.lastAge]));
check("[3] the csqtt server's own list", row(V.wdttConnRows("n1", "csqtt1"), "anna") === 3, V.wdttConnRows("n1", "csqtt1").map(r => [r.title, r.lastAge]));
const ur = V.onlineUserRows(null).find(r => r.name === "Anna");
check("[3] the online users: Anna reads 3", ur && ur.lastAge === 3, ur);

// [4]
check("[4] an older node, online: «0s» as today", both("dina", "csqtt1", 0) && U.seen(age("dina", "csqtt1")) === "0s", age("dina", "csqtt1"));
check("[4] an older node, offline: nothing, as today", both("dina2", "csqtt1", null), age("dina2", "csqtt1"));
check("[4] …and its user's row counts the online one", last("u5") === 0, last("u5"));

// [5]
check("[5] a pair: online on the failover node → that member's age (4), not the primary's (9000)", tgt("egor", "csqtt1").served === "n2" && both("egor", "csqtt1", 4),
  [tgt("egor", "csqtt1").served, age("egor", "csqtt1")]);
check("[5] a pair: offline on both → the fresher of the two (50 on the failover node, not the primary's 600); the row stays the primary's",
  tgt("fedor", "csqtt1").served === "n1" && both("fedor", "csqtt1", 50), [tgt("fedor", "csqtt1").served, age("fedor", "csqtt1")]);
check("[5] ONE member updated: online on the member that sends no age → «0s», not the other's 9000", tgt("kira", "csqtt1").served === "n2" && tgt("kira", "csqtt1").online
  && both("kira", "csqtt1", 0) && last("u11") === 0 && P("kira").lastHandshakeAge === 0, [tgt("kira", "csqtt1").served, age("kira", "csqtt1"), last("u11")]);
check("[5] …and with the roles swapped", tgt("lev", "csqtt1").served === "n1" && tgt("lev", "csqtt1").online && both("lev", "csqtt1", 0), [tgt("lev", "csqtt1").served, age("lev", "csqtt1")]);

// [6]
check("[6] a string, a negative: never an age", both("bad1", "csqtt1", null) && both("bad2", "csqtt1", null), [age("bad1", "csqtt1"), age("bad2", "csqtt1")]);
check("[6] NaN on an online device: the old rule («0s»), never NaN", both("bad3", "csqtt1", 0), age("bad3", "csqtt1"));

// [7]
check("[7] a node that died two days ago mid-session: «2d», not the «3s» it last said", tgt("zina", "csqtt1").status === "unknown" && both("zina", "csqtt1", DAY2 + 3)
  && U.seen(age("zina", "csqtt1")) === "2d", [tgt("zina", "csqtt1").status, age("zina", "csqtt1")]);
check("[7] …its user's row and the device's own «last seen» say the same", last("u9") === DAY2 + 3 && P("zina").lastHandshakeAge === DAY2 + 3, [last("u9"), P("zina").lastHandshakeAge]);
check("[7] a node with no report time at all: nothing", both("yuri", "csqtt1", null) && last("u10") === null, [age("yuri", "csqtt1"), last("u10")]);

// [8]
const wk = (key, age, kept, o = {}) => ({ ...wg(key, age), endpoint: null, rx_bytes: 0, ...(kept === undefined ? {} : { seen_age: kept }), ...o });
const on1 = node => [{ node, iface: "awg0", ip: "10.8.0.9", type: "awg" }];
const wstats = {
  n1: { generated_at: S, interfaces: { awg0: { peers: [wk("reb", null, 7200), wk("near", null, 20), wk("dpi", null, 20, { endpoint: "198.51.100.7:1", rx_bytes: 900 }), wk("never", null),
          wk("both", 9000), wk("onfo", 9000), wk("pkept", null, 400), wk("back", 5, 7200, { online: true })] } } },
  n2: { generated_at: S, interfaces: { awg0: { peers: [wk("both", 200), wk("onfo", 4, undefined, { online: true }), wk("pkept", null, 90000)] } } },
  n4: { generated_at: S - DAY2, interfaces: { awg0: { peers: [wk("dead", 20, undefined, { online: true })] } } },
};
const wids = ["reb", "near", "dpi", "never", "both", "onfo", "pkept", "back", "dead"];
Store.roster = { users: Object.fromEntries(wids.map(i => ["w-" + i, { id: "w-" + i, name: i }])),
  peers: Object.fromEntries(wids.map(i => [i, peer(i, "w-" + i, { key: i, targets: on1(i === "dead" ? "n4" : "n1") })])) };
Store.stats = wstats;
Store.recon = R.reconcile(Store.roster, wstats, NOW, { nodeSeen: { n1: S, n2: S, n4: S - DAY2 }, mirrors: { n1: "n2" } });
const w = id => tgt(id, "awg0"), wgIs = (id, want) => both(id, "awg0", want) && last("w-" + id) === want && P(id).lastHandshakeAge === want;
check("[8] a WireGuard device on a node that died two days ago: «2d», not the «20s» it last said — its row, its user's, the lists", wgIs("dead", DAY2 + 20)
  && U.seen(age("dead", "awg0")) === "2d" && w("dead").status === "unknown", [age("dead", "awg0"), last("w-dead")]);
check("[8] WireGuard lost its time with the interface: the one the node kept, «2h»", wgIs("reb", 7200) && U.seen(age("reb", "awg0")) === "2h", [age("reb", "awg0"), last("w-reb")]);
check("[8] …and it decides nothing: kept 20 s ago, the device is «ready», not online", wgIs("near", 20) && w("near").status === "ready" && !w("near").online && !P("near").online, w("near"));
check("[8] …one whose packets arrive with no handshake is still Restricted", w("dpi").status === "blocked" && w("dpi").fault === "nohs", [w("dpi").status, w("dpi").fault]);
check("[8] a real handshake beside a kept time: the handshake's", wgIs("back", 5), age("back", "awg0"));
check("[8] no handshake and nothing kept (never connected, or an older node): nothing, as today", wgIs("never", null), age("never", "awg0"));
check("[8] a pair: offline on both → the fresher (200 on the failover node, not the primary's 9000); the row stays the primary's", wgIs("both", 200) && w("both").served === "n1",
  [age("both", "awg0"), w("both").served]);
check("[8] a pair: online on the failover node → its 4", wgIs("onfo", 4) && w("onfo").served === "n2", [age("onfo", "awg0"), w("onfo").served]);
check("[8] a pair, both interfaces made anew: the fresher of the two kept times", wgIs("pkept", 400), age("pkept", "awg0"));
const sheet = MODE === "sheet" ? fs.readFileSync(path.join(ROOT, PLANTS.sheet[0]), "utf8").replace(PLANTS.sheet[1], () => PLANTS.sheet[2]) : fs.readFileSync(path.join(ROOT, "js/peer-ui.js"), "utf8");
check("[8] (source) the device sheet's «handshake» row reads the one reader", /T\("row\|handshake"\)\}<\/span><span class="vv">\$\{seen\(tgtSeenAge\(lt\)\)\}/.test(sheet));

done(!!MODE, MODE || "");
