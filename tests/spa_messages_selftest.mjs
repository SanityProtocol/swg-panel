/* SPA self-test — messages to the users of csqtt servers (1.8.13 card messages; js/messages.js, docs/MESSAGES-PLAN.md §2.4–2.5).
 *
 *  [1] list      the live messages only (an expired one is gone), newest first, then by id — the panel's own order
 *  [2] reaches   who a message reaches through a server (the TWIN of swg-panel-server csqtt_notices_for): everyone; the server
 *                named whole; the device named; its user; a group its user is in — and nobody else
 *  [3] index     a server takes messages when its row reports `store.notices` (an empty map too); a failover copy's row speaks
 *                for its primary's server; a password's ack counts only at the rev the confirming server holds
 *  [4] counts    M = live devices reached through a server that takes messages (a blocked or expired one is out); N = those
 *                with the message at its CURRENT rev (an old rev's ack never counts); a device reached only on a server without
 *                messages is not in M but named (`off`, `offOnly`); the server list leaves a failover node's copies out; a
 *                server only a blocked or expired device reaches is counted nowhere (review F8)
 *  [5] text      half of an emoji (a lone surrogate) is refused, a whole one is not (review F1);
 *                line ends made "\n" and the trailing whitespace trimmed as the server does (Rust's White_Space: U+00A0 and
 *                U+3000 go, U+FEFF stays); the length in characters as the server counts (an emoji is one); a tab or another control is
 *                refused, a line end is not
 *  [6] words     every T() key messages.js uses has its Russian in js/lang/ru.js, and the two nouns it counts with
 *  [7] textarea  the text box is the panel's themed `textarea.ta` (the operator, 2026-12-16: «should not be white in dark mode»);
 *                the messages tab has its selected look (review F7) and the tablist's name says «messages» only when it is there (F18)
 *
 * Run: node tests/spa_messages_selftest.mjs     --perturb <reachgroup|reachserver|mirror|ackrev|blocked|offonly|ctrl|ta|len|ws|offblocked|broken|undone>
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  reachgroup: ["messages.js", "((w.users || []).includes(uid) || (w.groups || []).some(g => (groupUsers(g) || []).includes(uid)))",
               "((w.users || []).includes(uid))"],
  reachserver: ["messages.js", "if ((w.servers || []).includes(sid) || (w.peers || []).includes(p.id)) return true;",
                "if ((w.peers || []).includes(p.id)) return true;"],
  mirror: ["messages.js", "takes.add((primaryOf[nid] || nid) + \"|\" + r.iface);", "takes.add(nid + \"|\" + r.iface);"],
  ackrev: ["messages.js", "if (msg.id && (idx.acked.get(pw) || new Set()).has(msg.id + \":\" + msg.rev)) N++;",
           "if (msg.id && [...(idx.acked.get(pw) || [])].some(k => k.startsWith(msg.id + \":\"))) N++;"],
  blocked: ["messages.js", "if (!reach || p.disabled || p.expired) continue;", "if (!reach) continue;"],
  offonly: ["messages.js", "if (!taken) { offOnly++; continue; }", "if (!taken) { offOnly++; }"],
  ctrl: ["messages.js", "export const msgHasControl = t => /[\\u0000-\\u0009\\u000b-\\u001f\\u007f-\\u009f]/.test(t);",
         "export const msgHasControl = t => /[\\u0000-\\u0008\\u000b-\\u001f]/.test(t);"],
  ta: ["messages.js", "<textarea class=\"ta msg-ta\"", "<textarea class=\"msg-ta\""],
  offblocked: ["messages.js", "      if (idx.takes.has(sid)) taken = true;\n      sids.push(sid);",
               "      if (idx.takes.has(sid)) { taken = true; on.add(sid); } else off.add(sid);\n      sids.push(sid);"],
  broken: ["messages.js", "export const msgHasBroken = t => /[\\ud800-\\udfff]/u.test(t);", "export const msgHasBroken = t => /[\\ud800-\\udfff]/.test(t);"],
  undone: ["messages.js", "      if (r.version && !csqttAtLeast26(r.version)) continue;", ""],
  len: ["messages.js", "export const msgTextLen = t => [...t].length;", "export const msgTextLen = t => t.length;"],
  ws: ["messages.js", ".replace(/[\\t\\n\\v\\f\\r \\u0085\\u00a0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000]+$/u, \"\")",
       ".replace(/[\\s\\u0085]+$/u, \"\")"],
};
if (MODE && !PLANTS[MODE]) { console.log("unknown perturbation " + MODE); process.exit(2); }
const made = [];
async function load(name) {
  if (!MODE || PLANTS[MODE][0] !== name) return import(pathToFileURL(path.join(ROOT, "js", name)).href);
  const [, old, nu] = PLANTS[MODE];
  const src = fs.readFileSync(path.join(ROOT, "js", name), "utf8");
  if (src.split(old).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
  const p = path.join(ROOT, "js", "__perturbed_" + process.pid + "_" + name); fs.writeFileSync(p, src.replace(old, nu)); made.push(p);
  return import(pathToFileURL(p).href);
}

try {
  const M = await load("messages.js");
  const SRC = fs.readFileSync(MODE && PLANTS[MODE][0] === "messages.js" ? made[0] : path.join(ROOT, "js", "messages.js"), "utf8");
  const NOW = 1_800_000_000;

  // [1]
  const roster = { messages: {
    a1: { text: "old", rev: 1, created_at: NOW - 900, expires_at: NOW + 100, who: "all" },
    b2: { text: "new", rev: 2, created_at: NOW - 100, expires_at: NOW + 100, who: "all" },
    a0: { text: "same time", rev: 1, created_at: NOW - 100, expires_at: NOW + 100, who: "all" },
    zz: { text: "gone", rev: 1, created_at: NOW - 999, expires_at: NOW, who: "all" } } };
  const L = M.msgList(roster, NOW).map(m => m.id);
  check("[1] the live ones, newest first, then by id; an expired one is gone", JSON.stringify(L) === '["a0","b2","a1"]', L);
  check("[1] no messages key → none", M.msgList({}, NOW).length === 0 && M.msgList(null, NOW).length === 0);

  // [2]
  const groups = { g1: ["u1"] }, gu = g => groups[g] || [];
  const p1 = { id: "p1", user_id: "u1" }, p2 = { id: "p2", user_id: "u2" }, p3 = { id: "p3", user_id: "" };
  const R = (who, p, sid = "A|csqtt0") => M.msgReaches({ who }, p, sid, gu);
  check("[2] everyone reaches every device", R("all", p1) && R("all", p3));
  check("[2] a server named whole reaches every device there, and none elsewhere",
        R({ servers: ["A|csqtt0"] }, p2) && !R({ servers: ["A|csqtt0"] }, p2, "B|csqtt0"));
  check("[2] a device named reaches it alone", R({ peers: ["p3"] }, p3) && !R({ peers: ["p3"] }, p1));
  check("[2] a user named reaches their devices", R({ users: ["u2"] }, p2) && !R({ users: ["u2"] }, p1));
  check("[2] a group reaches its members' devices, as they are now", R({ groups: ["g1"] }, p1) && !R({ groups: ["g1"] }, p2) && !R({ groups: ["g1"] }, p3));
  check("[2] a device with no user is reached by no user or group", !R({ users: [""], groups: ["g1"] }, p3));

  // [3]
  const nodes = [{ id: "A", csqtt_cfg: { csqtt0: {}, csqtt1: {} } }, { id: "B", failover_of: "A", csqtt_cfg: { csqtt0: {} } },
                 { id: "C", csqtt_cfg: { csqtt0: {} } }];
  const stats = {
    A: { csqtt: [{ iface: "csqtt0", store: { notices: { m1: 2 } }, passwords: { pw1: { na: ["m1"] }, pw2: {} } },
                 { iface: "csqtt1", store: { ice_lock: true }, passwords: { pw1: { na: ["m1"] } } }] },
    B: { csqtt: [{ iface: "csqtt0", store: { notices: { m1: 2 } }, passwords: { pw2: { na: ["m1"] } } }] },
    C: { csqtt: [{ iface: "csqtt0", store: { notices: {} }, passwords: { pw4: { na: ["m1"] } } }] },
  };
  const X = M.msgIndex(stats, nodes);
  check("[3] a row that reports store.notices takes messages, an empty map too; one without does not",
        X.takes.has("A|csqtt0") && X.takes.has("C|csqtt0") && !X.takes.has("A|csqtt1"), [...X.takes]);
  check("[3] a failover copy's row speaks for its primary's server", X.takes.has("A|csqtt0") && !X.takes.has("B|csqtt0"), [...X.takes]);
  check("[3] an ack counts at the rev its server holds; a server holding no such message lends none",
        (X.acked.get("pw1") || new Set()).has("m1:2") && (X.acked.get("pw2") || new Set()).has("m1:2") && !X.acked.has("pw4"),
        Object.fromEntries([...X.acked].map(([k, v]) => [k, [...v]])));
  const U = M.msgIndex({ A: { csqtt: [{ ...stats.A.csqtt[0], version: "2.5.3-1" }] }, C: { csqtt: [{ ...stats.C.csqtt[0], version: "2.6.0" }] } }, nodes);
  check("[3] a server undone to 2.5 takes none, though its store kept 2.6's table; one on 2.6 does", !U.takes.has("A|csqtt0") && U.takes.has("C|csqtt0") && !U.acked.has("pw1"), [...U.takes]);
  check("[3] the servers an addressee can name: every csqtt server, a failover node's copies left out",
        JSON.stringify(M.msgServerIds(nodes, new Set(["B"]))) === '["A|csqtt0","A|csqtt1","C|csqtt0"]', M.msgServerIds(nodes, new Set(["B"])));

  // [4]
  const peers = [
    { id: "d1", user_id: "u1", targets: [{ node: "A", iface: "csqtt0" }] },                           // acked on A at rev 2
    { id: "d2", user_id: "u2", targets: [{ node: "A", iface: "csqtt0" }] },                           // acked on the failover copy B
    { id: "d3", user_id: "u3", targets: [{ node: "A", iface: "csqtt0" }], disabled: true },          // blocked: out
    { id: "d4", user_id: "u4", targets: [{ node: "A", iface: "csqtt1" }] },                           // only on a server without messages
    { id: "d5", user_id: "u5", targets: [{ node: "A", iface: "csqtt0" }], expired: true },           // expired: out
    { id: "d6", user_id: "u6", targets: [{ node: "A", iface: "wg0" }] },                              // not a csqtt target
    { id: "d7", user_id: "u7", targets: [{ node: "C", iface: "csqtt0" }] },                           // its ack: C holds no m1
  ];
  const PW = { d1: "pw1", d2: "pw2", d3: "pw3", d4: "pw5", d5: "pw6", d6: "pw7", d7: "pw4" };
  const ids = M.msgServerIds(nodes, new Set(["B"]));
  const C = (m) => M.msgCounts(m, peers, pid => PW[pid] || "", ids, X, gu);
  const all = C({ id: "m1", rev: 2, who: "all" });
  check("[4] everyone: M = the live devices on servers that take messages (blocked and expired out), N = those with rev 2",
        all.m === 3 && all.n === 2 && all.servers === 2, all);
  check("[4] a device reached only on a server without messages is out of M, and named", JSON.stringify(all.off) === '["A|csqtt1"]' && all.offOnly === 1, all);
  const old = C({ id: "m1", rev: 3, who: "all" });
  check("[4] after an edit (rev 3) the old rev's acks count for nothing", old.m === 3 && old.n === 0, old);
  const one = C({ id: "m1", rev: 2, who: { users: ["u2"] } });
  check("[4] one user: their device, delivered through the failover copy", one.m === 1 && one.n === 1 && one.servers === 1, one);
  const draft = C({ id: "", rev: 1, who: { servers: ["A|csqtt1"] } });
  check("[4] a draft to a server without messages: nobody in M, the server named", draft.m === 0 && draft.offOnly === 1 && draft.off[0] === "A|csqtt1", draft);
  const peers2 = [
    { id: "e1", user_id: "v1", targets: [{ node: "A", iface: "csqtt0" }] },                           // live, on a server with messages
    { id: "e2", user_id: "v2", targets: [{ node: "C", iface: "csqtt0" }], disabled: true },          // blocked, alone on C
    { id: "e3", user_id: "v3", targets: [{ node: "A", iface: "csqtt1" }], expired: true },           // expired, alone on a server without
  ];
  const lone = M.msgCounts({ id: "m9", rev: 1, who: "all" }, peers2, pid => "q" + pid, ids, X, gu);
  check("[4] a server only a blocked or expired device reaches counts nowhere: 1 device on 1 server, no server «needs 2.6»",
        lone.m === 1 && lone.servers === 1 && lone.off.length === 0 && lone.offOnly === 0, lone);

  // [5]
  check("[5] half of an emoji (a lone surrogate) is refused; a whole emoji is not",
        M.msgHasBroken("Скидка \ud83d") && M.msgHasBroken("a\ude00b") && !M.msgHasBroken("Скидка 😀") && !M.msgHasBroken(""));
  check("[5] line ends made \\n, the trailing whitespace trimmed", M.msgTextClean("a\r\nb\rc \t\n ") === "a\nb\nc");
  check("[5] the server's whitespace trimmed (U+00A0, U+2028, U+3000), U+FEFF kept (no White_Space)",
        M.msgTextClean("a\u00a0\u2028\u3000") === "a" && M.msgTextClean("a\ufeff") === "a\ufeff" && M.msgTextClean(" \u2029\u205f") === "");
  check("[5] the length in characters, as the server counts: 1 000 emoji are 1 000",
        M.msgTextLen("😀".repeat(1000)) === 1000 && M.msgTextLen("ab") === 2 && M.msgTextLen("") === 0);
  check("[5] an inner tab or another control is refused; a line end is not",
        M.msgHasControl("a\tb") && M.msgHasControl("a\u0085b") && M.msgHasControl("a\u0000") && !M.msgHasControl("a\nb"));

  // [6]
  const ru = await import(pathToFileURL(path.join(ROOT, "js", "lang", "ru.js")).href);
  const STR = ru.default || ru.STR || {};
  const keys = [...new Set([...SRC.matchAll(/\bT\("((?:[^"\\]|\\.)*)"/g)].map(m => m[1]))];
  const miss = keys.filter(k => !(k in STR));
  check("[6] every T() key messages.js uses has its Russian", keys.length > 30 && !miss.length, miss);
  check("[6] the nouns it counts with: day, on|server (after «на»)", !!(ru.PLURALS.day && ru.PLURALS["on|server"]
        && ru.PLURALS["on|server"][1] === "серверах"));

  // [7]
  check("[7] the text box is the panel's themed textarea.ta, never a bare one", /<textarea class="ta msg-ta"/.test(SRC)
        && !/<textarea(?![^>]*class="ta[ "])/.test(SRC));
  const CSS = fs.readFileSync(path.join(ROOT, "app.css"), "utf8"), ROST = fs.readFileSync(path.join(ROOT, "js", "screen-roster.js"), "utf8");
  check("[7] the messages tab has its selected look, as the users and groups tabs", /\.pm-msgs\.on\{background:/.test(CSS));
  check("[7] the tablist says «messages» only when the messages tab is there",
        ROST.includes('(msgShown() ? T("Users, groups or messages") : T("Users or groups"))'));
} catch (e) {
  check("the self-test ran", false, String(e && e.stack || e));
} finally {
  for (const p of made) fs.rmSync(p, { force: true });
}
done(!!MODE, MODE || "");
