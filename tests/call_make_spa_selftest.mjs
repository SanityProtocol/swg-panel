/* Self-test: «Create link» in the browser (js/call-make.js, docs/CREATE-LINKS-1814-DESIGN.md).
 *
 * [1] the list: VK Teams always, a row per server that can make a VK link and per server that can make a Dion room, a server that cannot now off with its reason, and one
 *     off row when no server has such an account; what VK may do is said only beside a VK row that can be pressed; a node with two servers names the interface
 * [2] what became of a wish is said in the place it was asked from and nowhere else; Dion's «wait» is a refusal, not a waiting
 * [3] a link that arrives while a user's sheet is open joins its rows: unsaved edits stay, nothing else is joined
 * [4] the press: what is sent, and the button is off while VK Teams is being asked (this place only)
 *     a save while a room is being made looks once first and joins the room that came
 * [5] the doors (read as shipped): both places draw the button and the line; the sheet's save looks first, «Add link» sends no list
 * [6] Russian: every string of the module has a Russian line
 *
 * Run: node tests/call_make_spa_selftest.mjs      --perturb account|reason|none|iface|vkmute|vkrisk|vkkind|vksay|place|wait|edits|blank|other|off|early|look|late|saves|add|line|ru
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, spa, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const M = "js/call-make.js";
const PLANTS = {
  account: [M, 'r.no !== "version" && r.no !== "account"', 'r.no !== "version"'],                                                            // [1]
  reason: [M, "off: !!r.no || busy,", "off: busy,"],                                                     // [1]
  none: [M, "return l.length ? l : [", "return true ? l : ["],                                              // [1]
  vkmute: [M, 'r.vk ?? "account"', 'r.vk ?? ""'],                                                         // [1]
  vkrisk: [M, 'rows.some(c => c.kind === "vk" && !c.off) ?', "false ?"],                                  // [1]
  vkkind: [M, 'k=${w.kind || "dion"}/> ${w.kind === "vk" ?', 'k="dion"/> ${false ?'],                     // [2]
  vksay: [M, 'if (w.kind === "vk") return vkText(w);', ""],                                               // [2]
  iface: [M, 'rs.length > 1 ? " · " + iface : ""', '""'],                                                 // [1]
  place: [M, 'r.wish && (r.uid || "") === uid', "r.wish"],                                                // [2]
  wait: [M, ': w.wish === "wait" ? T("The room', ': w.wish === "never" ? T("The room'],                                         // [2]
  edits: [M, "...(rows.some(r => r.url.trim()) ? rows : [])", "...was.map(url => ({ url }))"],            // [3]
  blank: [M, "rows.some(r => r.url.trim()) ? rows : []", "rows"],                                         // [3]
  other: [M, " || was.some((u, i) => now[i] !== u)", ""],                                                 // [3]
  off: [M, "if (teams) { asking.add(uid); bus.emit(); }", "bus.emit();"],                                 // [4]
  early: [M, "  await Store.poll().catch(() => {});                  // the new link", "  asking.delete(uid); await Store.poll().catch(() => {}); // the new link"],   // [4]
  look: [M, "if (callBusy(uid) || ", "if ("],                                                             // [4]
  late: [M, ' || callWishes(uid).some(w => w.wish === "late")', ""],                                      // [4]
  saves: ["js/peer-ui.js", "await rowsBeforeSave(user.id, rows, seeded.current, () => held(live()))", "[rows, seeded.current]"],   // [5]
  add: ["js/peer-ui.js", "api.userUpdate({ id: user.id, vk_link: v })", "api.userUpdate({ id: user.id, vk_links: [v, ...all], vk_link: v })"],   // [5]
  line: ["js/peer-ui.js", "<${CallMakeLine} uid=${user.id}/>", ""],                                         // [5]
  ru: ["js/lang/ru.js", '  "Create link": ', '  "Create link!": '],                                       // [6]
};
if (MODE && !PLANTS[MODE]) { console.log("no such plant: " + MODE); process.exit(2); }
const read = f => { const s = fs.readFileSync(path.join(ROOT, f), "utf8");
  if (!MODE || PLANTS[MODE][0] !== f) return s;
  const [, a, b] = PLANTS[MODE]; if (s.split(a).length !== 2) { console.log("plant anchor matched " + (s.split(a).length - 1) + " times"); process.exit(2); }
  return s.replace(a, () => b); };

const { Store, api } = await spa("store.js");
await spa("peer-ui.js");                               // the cycle, loaded from the side the panel loads it from
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "spa-cmake-"));
const js = pathToFileURL(path.join(ROOT, "js") + "/").href;
fs.writeFileSync(path.join(tmp, "m.mjs"), read(M).replace(/from "\.\//g, () => 'from "' + js));
const cm = await import(pathToFileURL(path.join(tmp, "m.mjs")).href);
fs.rmSync(tmp, { recursive: true, force: true });

const nodes = (...l) => { Store.nodes = l.map(([id, call_rooms]) => ({ id, call_rooms })); };
const text = v => v == null || typeof v === "boolean" ? "" : Array.isArray(v) ? v.map(text).join("") : typeof v === "object" ? text((v.props || {}).children) : String(v);

console.log("[1] the list");
nodes(["a", { c1: { why: "" } }], ["b", { c1: { why: "offline" } }], ["d", { c1: { why: "node_update" } }], ["e"], ["f", { c1: { why: "account", wish: "sign_in", uid: "" } }]);
let l = cm.callChoices();
check("VK Teams first, then the servers with a Dion account", l.map(c => c.kind + (c.off ? " off" : "")).join() === "teams,vk off,dion,dion off,dion off", l);
check("each named, the two that cannot now with their own reason", /“a”/.test(l[2].label) && /“b” is offline/.test(l[3].label) && /update the node “d”/.test(l[4].label) && l[2].node === "a" && l[2].iface === "c1", l);
nodes(["e"], ["f", { c1: { why: "account", wish: "sign_in", uid: "" } }]); l = cm.callChoices();
check("no server that can: one row of each kind, off, that says what it takes", l.length === 3 && l[1].off === true && /2\.6\.1.*VK/.test(l[1].label) && l[2].off === true && /2\.6\.1.*Dion/.test(l[2].label), l);
nodes(["a", { c1: { why: "" }, c2: { why: "", wish: "making", uid: "u1" } }]); l = cm.callChoices();
check("two servers on one node: the interface tells them apart; the one that makes a room is off", /a · c1/.test(l[2].label) && /a · c2/.test(l[3].label) && !l[2].off && l[3].off === true, l);
nodes(["a", { c1: { why: "account", vk: "" } }], ["b", { c1: { why: "", vk: "offline" } }], ["d", { c1: { why: "" } }]); l = cm.callChoices();
check("a VK link: a row for each server that says it can, by its own account; one that says nothing has none", l.map(c => c.kind + (c.off ? " off" : "") + (c.node || "")).join() === "teams,vka,vk offb,dionb,diond"
  && /“a” with its own VK account/.test(l[1].label) && /“b” is offline/.test(l[2].label), l);
nodes(["a", { c1: { why: "", vk: "", wish: "making", uid: "", kind: "vk" } }]); l = cm.callChoices();
check("a server that makes a VK link is off for both kinds", l.map(c => !!c.off).join() === "false,true,true" && /already making a link/.test(l[2].label), l);
check("what VK may do to the account is said beside a VK row that can be pressed, and only then", /rows\.some\(c => c\.kind === "vk" && !c\.off\) \? html/.test(read(M)));

console.log("[2] what became of a wish");
const line = uid => text(cm.CallMakeLine({ uid }));
nodes(["a", { c1: { why: "" }, c2: { why: "", wish: "making", uid: "u1" } }]);
check("said where it was asked from", /“a · c2”/.test(line("u1")) && line("") === "" && line("u2") === "", [line("u1"), line("")]);
const say = wish => { nodes(["a", { c1: { why: "", wish, uid: "" } }]); return line(""); };
const words = ["making", "no_answer", "wait", "sign_in", "refused", "restarted", "no_disk", "late"].map(say);
check("every word has a sentence of its own", new Set(words).size === 8, words);
check("Dion's «wait» is a refusal", /Dion asks to wait/.test(say("wait")) && /^Waiting/.test(say("making").trim()), say("wait"));
const sayVk = wish => { nodes(["a", { c1: { why: "", vk: "", wish, uid: "", kind: "vk" } }]); return line(""); };
const vw = ["making", "account", "confirm", "no_answer", "wait", "refused", "restarted", "no_disk", "late"].map(sayVk);
check("a VK link's words are its own: nine sentences, no room and no Dion in them", new Set(vw).size === 9 && !vw.some(s => /room|Dion/.test(s)) && /did not accept/.test(vw[1]), vw);
check("a word this browser does not know reads as a refusal", say("later") === say("refused"));

console.log("[3] a link that arrives while the sheet is open");
const J = "https://vk.ru/call/join/", D = "https://dion.vc/event/", r = (...u) => u.map(url => ({ url }));
const urls = x => x && x.map(y => y.url).join();
check("joins at the end, unsaved edits stay", urls(cm.rowsJoined(r(J + "one", J + "typed"), [J + "one"], [J + "one", D + "new"])) === [J + "one", J + "typed", D + "new"].join());
check("a row removed and not saved stays removed", urls(cm.rowsJoined(r(J + "one"), [J + "one", J + "two"], [J + "one", J + "two", D + "new"])) === [J + "one", D + "new"].join());
check("an empty sheet gives its blank row up", urls(cm.rowsJoined(r(""), [], [D + "new"])) === D + "new");
check("one typed by hand meanwhile is there once", urls(cm.rowsJoined(r(D + "new"), [], [D + "new"])) === D + "new");
check("a list changed another way is not joined, nor one that did not grow", cm.rowsJoined(r(J + "one"), [J + "one"], [J + "other", D + "new"]) === null
  && cm.rowsJoined(r(J + "one"), [J + "one"], [J + "one"]) === null && cm.rowsJoined(r(J + "one"), [J + "one"], []) === null);

console.log("[4] the press");
const sent = []; let answer;
api.callMake = b => { sent.push(b); return new Promise(ok => { answer = ok; }); };
let during = null;
Store.poll = async () => { during = button("u1"); };
const button = uid => cm.callBusy(uid);
nodes(["a", { c1: { why: "" } }]);
let made = 0; const p = cm.callMake("u1", cm.callChoices()[0], () => made++);
check("VK Teams for one user; that place is busy, the pool is not", JSON.stringify(sent[0]) === '{"kind":"teams","user":"u1"}' && button("u1") === true && button("") === false, [sent, button("u1"), button("")]);
answer({ ok: true, data: { url: "x" } }); await p;
check("…until the list with the new link is read, and free then", during === true && button("u1") === false && made === 1, [during, button("u1")]);
const q = cm.callMake("", cm.callChoices().find(c => c.kind === "dion"), () => made++); answer({ ok: true, data: { pending: true } }); await q;
check("a Dion room names its server, and nothing is said to be made yet", JSON.stringify(sent[1]) === '{"kind":"dion","node":"a","iface":"c1"}' && made === 1, sent[1]);

let held = [J + "one"], polls = 0;
Store.poll = async () => { polls++; held = [J + "one", D + "new"]; };
nodes(["a", { c1: { why: "", wish: "making", uid: "u1" } }]);
const [bs, on] = await cm.rowsBeforeSave("u1", r(J + "one", J + "typed"), [J + "one"], () => held);
check("a save while a room is being made looks once first: the room that came is kept, and so is what was typed", polls === 1
  && urls(bs) === [J + "one", J + "typed", D + "new"].join() && on.join() === held.join(), [polls, bs, on]);
held = [J + "one"]; nodes(["a", { c1: { why: "", wish: "late", uid: "u1" } }]);
const [ls] = await cm.rowsBeforeSave("u1", r(J + "one"), [J + "one"], () => held);
check("…so it does for a room that may still come", polls === 2 && urls(ls) === [J + "one", D + "new"].join(), [polls, ls]);
const mine = r(J + "one"), [as, still] = await cm.rowsBeforeSave("u2", mine, [J + "one"], () => [J + "one"]);
check("…and with nothing being made for the user it asks nothing", polls === 2 && as === mine && still.join() === J + "one", [polls, as]);

console.log("[5] the doors");
const PU = read("js/peer-ui.js"), SS = read("js/screen-settings.js");
check("a user's links", /<\$\{CallMakeButton\} uid=\$\{user\.id\}/.test(PU) && /<\$\{CallMakeLine\} uid=\$\{user\.id\}\/>/.test(PU));
check("a user's save goes through the look", /await rowsBeforeSave\(user\.id, rows, seeded\.current/.test(PU));
check("«Add link» in the profile sends the typed link alone, never the list of the last poll", PU.includes("await api.userUpdate({ id: user.id, vk_link: v });"));
check("the pool", /<\$\{CallMakeButton\} cls=" btn-mini"/.test(SS) && /<\$\{CallMakeLine\}\/>/.test(SS));

console.log("[6] Russian");
const ru = new Set([...read("js/lang/ru.js").matchAll(/^\s*("(?:[^"\\]|\\.)*"):/gm)].map(m => JSON.parse(m[1])));
const said = [...read(M).matchAll(/\bT\(("(?:[^"\\]|\\.)*")/g)].map(m => JSON.parse(m[1]));
check("every string has its line", said.length >= 31 && !said.filter(s => !ru.has(s)).length, said.filter(s => !ru.has(s)));
done(MODE, MODE || "");
