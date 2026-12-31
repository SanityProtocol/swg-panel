/* SPA self-test — csqtt 2.6's two protections and «Calls» on the panel (card csqtt-26; js/csqtt-guard.js).
 *
 *  [1] shown     the section, the card row and the (i) lists exist only on a server that RUNS csqtt 2.6+ (the row's
 *                `version`): 2.5.3, an unread version and none read as «no»
 *  [2] lines     each line says what the SERVER runs (the store's switches), by the plan's words: on with devices cut — «N
 *                can't connect over DTLS/WRAP»; off with devices — «won't be able to» / «WRAP works: used by N»; none
 *                — the unknown count / «No old apps» / «Nobody connected over WRAP» / «WRAP works; nobody…»; a device is
 *                counted under DTLS for an old app or a clock off, under WRAP for WRAP; names come from the roster (title)
 *  [3] row       the node page's card row is ONE short line (the operator, 2026-12-15): «off» / «on» / «partly», and the count
 *                only when devices ARE cut, never a sentence — the sentence is its tooltip
 *  [4] ask       a switch turned ON asks first when devices are listed or the count is under 7 days old (right after the
 *                update the lists are empty) or not reported at all (review F5); turned on with nobody listed after a week, or
 *                turned off: saved at once. A question is a confirm pushed (the modal stack is watched, nothing swallowed —
 *                review F20); two questions come one at a time, each closed before the next (review F11)
 *  [5] names     a line reads as its build (the operator: «Version must read 2.6»): line 2.5 offered as «csqtt 2.6» once the
 *                panel's build is 2.6 (Store.csqttLineNames), MRTT stays MRTT; the create switches only on a node whose noded
 *                writes the protections (review F13); the fork's own name carries no number
 *                (the operator, 2026-12-15 12:19 UTC: «just SanityProtocol» — tests/spa_fork_badge_selftest.mjs [2])
 *  [6] words     every T() key csqtt-guard.js uses has its Russian in js/lang/ru.js (the `one|` singular too)
 *  [7] author    the CSQTT app reads «by SanityProtocol» on a 2.5 server and «by amurcanov» on 2.1 (the operator, 2026-12-15:
 *                «2.5 ours, 2.1 his»): the catalog's author_by_line, read where the server's line is known
 *  [8] ru apps   App routing's Russian apps switch (the operator, 2026-12-15: «A: a switch», off by default): a new rule has
 *                it off and sends no key; on with «except» it is sent as the panel stores it (`template_apps: true`), with
 *                «only» or «every app» never; a stored one round-trips the form; an exception's own rule with only the switch
 *                is a rule, not «No App routing»; the switch sits under the «except» box for csqtt AND MRTT (the panel adds
 *                the apps, unlike the domains' list); its words have their Russian
 *  [9] sheet     the draft holds only what the operator changed (review F4): a change saved elsewhere is no edit here, a save
 *                sends only the changed keys, a value set back is none; «Applying on the node…» compares the RECORD with what
 *                the server runs, never the unsaved draft (review F10); no lines from a store not reported (review F5); the
 *                create words only while the switch is on (review F16)
 *  [10] updates  csqtt's update target is per node (§2.3), so the header bubble prints a version only where every node of a
 *                fork agrees, and the Server updates sheet prints each node's own (review F12)
 *
 * Run: node tests/spa_csqtt_guard_selftest.mjs     --perturb <shown|lineon|rowshort|rowcut|askyoung|askrows|names|
 *                                                             rubody|ruinit|ruon|ruswitch|askfresh|askclose|c26node|
 *                                                             heldonly|guardbody|applyrec|linesrep|createhint|bubble|sheetrow>
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  shown: ["csqtt-guard.js", "  return !!m && (+m[1] > 2 || (+m[1] === 2 && +m[2] >= 6));", "  return !!m;"],
  lineon: ["csqtt-guard.js", "    lockOn: st.ice_lock === true, dtlsOn: st.dtls_only === true,", "    lockOn: true, dtlsOn: st.dtls_only === true,"],
  rowshort: ["csqtt-guard.js", '<span class="guard-cut"><${Ic} i="warn"/>${cut}</span>', '<span class="guard-cut">${Tn("{v1} can\'t connect", cut)}</span>'],
  rowcut: ["csqtt-guard.js", "  const cut = (v.lockOn ? v.dtls.length : 0)", "  const cut = (v.dtls.length)"],
  askyoung: ["csqtt-guard.js", "  if (now.lock && !was.lock && (v.dtls.length || fresh)) asks.push(\"dtls\");", "  if (now.lock && !was.lock && v.dtls.length) asks.push(\"dtls\");"],
  askrows: ["csqtt-guard.js", "  if (now.lock && !was.lock && (v.dtls.length || fresh)) asks.push(\"dtls\");", "  if (now.lock && !was.lock && fresh) asks.push(\"dtls\");"],
  askfresh: ["csqtt-guard.js", "  const fresh = v.young || !v.since;", "  const fresh = v.young;"],
  askclose: ["csqtt-guard.js", "onConfirm=${() => { closeModal(); return step(i + 1); }}", "onConfirm=${() => step(i + 1)}"],
  c26node: ["csqtt-guard.js", ' && !!(Store.stats[node] || {}).csqtt_switches;', ";"],
  heldonly: ["turn.js", "  const [held, setHeld] = useState({});   // {lock?, dtls?, calls?}", "  const [held, setHeld] = useState(() => ({ lock: !!cfg.ice_lock, dtls: !!cfg.dtls_only }));"],
  guardbody: ["csqtt-guard.js", '  body: { ...("lock" in draft ? { ice_lock: lock } : {}), ...("dtls" in draft ? { dtls_only: dtls } : {}),',
              '  body: { ...(Object.keys(draft).length ? { ice_lock: lock, dtls_only: dtls } : {}),'],
  applyrec: ["csqtt-guard.js", "(v.lockOn !== !!was.lock || v.dtlsOn !== !!was.dtls)", "(v.lockOn !== !!lock || v.dtlsOn !== !!dtls)"],
  linesrep: ["csqtt-guard.js", "  const lines = v && v.reported ? guardLines(v) : [null, null];", "  const lines = v ? guardLines(v) : [null, null];"],
  createhint: ["csqtt-guard.js", 'create && lock ? T("DTLS check: scanner protection will be on', 'create ? T("DTLS check: scanner protection will be on'],
  bubble: ["screen-nodes.js", '    if (g.latest !== r.latest) g.latest = g.same = "";', ""],
  sheetrow: ["turn.js", "pair(r.installed, r.latest)", "pair(r.installed, g.latest)"],
  names: ["turn.js", "return (Store.csqttLineNames || {})[line] || line; };", "return line; };"],
  rubody: ["turn.js", '...(a.apps_mode === "except" && a.template_apps ? { template_apps: true } : {})', '...(a.template_apps ? { template_apps: true } : {})'],
  ruinit: ["turn.js", "template_domains: !!a.template_domains, template_apps: !!a.template_apps,", "template_domains: !!a.template_domains, template_apps: false,"],
  ruon: ["turn.js", '  if (a.apps_mode === "except" && a.template_apps) on.push(T("Russian apps"));', ""],
  ruswitch: ["turn.js", '${a.apps_mode === "except" ? html`<div style="display:flex;align-items:center;gap:10px;margin-top:8px">',
             '${tpl && a.apps_mode === "except" ? html`<div style="display:flex;align-items:center;gap:10px;margin-top:8px">'],
};
const made = [];
async function load(name) {
  if (!MODE || PLANTS[MODE][0] !== name) return import(pathToFileURL(path.join(ROOT, "js", name)).href);
  const [, old, nu] = PLANTS[MODE];
  const src = fs.readFileSync(path.join(ROOT, "js", name), "utf8");
  if (src.split(old).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
  const p = path.join(ROOT, "js", "__perturbed_" + process.pid + "_" + name); fs.writeFileSync(p, src.replace(old, nu)); made.push(p);
  return import(pathToFileURL(p).href);
}
const text = v => v == null || v === false ? "" : typeof v === "string" || typeof v === "number" ? String(v)
  : Array.isArray(v) ? v.map(text).join("") : v.props ? text(v.props.children) : "";
let G, TU, ST;
try {
  G = await load("csqtt-guard.js");
  TU = await load("turn.js");
  var TSRC_G = fs.readFileSync(path.join(ROOT, "js", "turn.js"), "utf8");
  ST = await import(pathToFileURL(path.join(ROOT, "js", "store.js")).href);
  const UT = await import(pathToFileURL(path.join(ROOT, "js", "util.js")).href);
  const now = UT.panelNowS();
  ST.Store.recon = ST.Store.recon || {};
  ST.Store.recon.peers = [{ title: "Alina · phone", name: "Alina", csqtt_password: "pwA" }, { title: "Boris · laptop", name: "Boris", csqtt_password: "pwB" },
                          { title: "Vera · phone", name: "Vera", csqtt_password: "pwC" }, { title: "Lev · phone", name: "Lev", csqtt_password: "pwD" }];
  const row = (lock, dtls, ice, extra = {}) => ({ iface: "csqtt1", version: "2.6.0", line: "2.5",
    store: { ice_lock: lock, dtls_only: dtls, since: now - 9 * 86400, unknown: 37, ...extra },
    passwords: Object.fromEntries(Object.entries(ice).map(([pw, t]) => [pw, { ice: t }]).concat([["pwX", {}]])) });
  const ICE = { pwA: [now - 3600, null, null], pwB: [now - 7200, null, now - 7200], pwC: [null, now - 86400, null], pwD: [null, null, now - 600] };

  // [1]
  check("[1] shown from 2.6 on, by what the server runs", G.csqttAtLeast26("2.6.0") && G.csqttAtLeast26("3.0") && !G.csqttAtLeast26("2.5.3")
        && !G.csqttAtLeast26("") && !G.csqttAtLeast26("csqtt") && G.csqttGuardShown({ version: "2.6.0" }) && !G.csqttGuardShown({ version: "2.5.3" }));

  // [2]
  const L = (lock, dtls, ice, extra) => G.guardLines(G.csqttGuardView(row(lock, dtls, ice, extra))).map(l => l.t);
  const offRows = L(false, false, ICE), onRows = L(true, true, ICE), offNone = L(false, false, {}), onNone = L(true, true, {});
  check("[2] off, devices: «3 devices won't be able to connect over DTLS» · «WRAP works: used by 2 devices»",
        offRows[0] === "3 devices won't be able to connect over DTLS" && offRows[1] === "WRAP works: used by 2 devices", offRows);
  check("[2] …and one device reads right in English too: «WRAP works: used by 1 device» (review F17)",
        L(false, false, { pwD: ICE.pwD })[1] === "WRAP works: used by 1 device", L(false, false, { pwD: ICE.pwD }));
  check("[2] on, devices: «3 devices can't connect over DTLS» · «2 devices can't connect over WRAP»",
        onRows[0] === "3 devices can't connect over DTLS" && onRows[1] === "2 devices can't connect over WRAP", onRows);
  check("[2] none: the unknown count / «Nobody…» when on; «No old apps» / «WRAP works; nobody…» when off",
        onNone[0] === "Unknown addresses refused: 37" && onNone[1] === "Nobody connected over WRAP"
        && offNone[0] === "No old apps" && offNone[1] === "WRAP works; nobody connected over it", [onNone, offNone]);
  const v = G.csqttGuardView(row(false, false, ICE));
  check("[2] the lists: DTLS = old app or clock off, WRAP = WRAP; named by the roster's title, newest first",
        JSON.stringify(v.dtls.map(d => d.title)) === '["Alina · phone","Boris · laptop","Vera · phone"]'
        && JSON.stringify(v.wrap.map(d => d.title)) === '["Lev · phone","Boris · laptop"]', [v.dtls, v.wrap]);
  check("[2] the lines follow the SERVER's switches (the store), not the sheet's draft", L(true, false, ICE)[0] === "3 devices can't connect over DTLS");

  // [3]
  const rowText = r => text(G.csqttGuardRow(r));
  const rOff = rowText(row(false, false, ICE)), rOn = rowText(row(true, true, {})), rCut = rowText(row(true, false, ICE));
  check("[3] the row: «Protection off» with no count while off (an off protection cuts nobody)", rOff === "Protectionoff", rOff);
  check("[3] on, nobody cut: «on», no count", rOn === "Protectionon", rOn);
  check("[3] partly, devices cut: «partly · 3», a count and no sentence", rCut === "Protectionpartly · 3", rCut);
  const vn = G.csqttGuardRow(row(true, false, ICE));
  const val = (vn.props.children || []).find(c => c && c.props && /guard-val/.test(c.props.class || ""));
  check("[3] …the sentence is its tooltip", !!val && val.props.title === "3 devices can't connect", val && val.props.title);
  check("[3] a server before 2.6 has no row", G.csqttGuardRow({ version: "2.5.3", store: {} }) == null);

  // [4]
  // the modal stack, watched: a question is a confirm pushed, and an exception is the gate's, never swallowed (review F20)
  const UI = await import(pathToFileURL(path.join(ROOT, "js", "ui.js")).href);
  let STACK = [];
  UI.setModalRenderer(st => { STACK = st; });
  globalThis.requestAnimationFrame = globalThis.requestAnimationFrame || (() => 0);   // closeModal's focus drop; no frames here
  let went = 0;
  const ask = (r, was, nowv) => { ST.Store.stats = { n1: { csqtt: [r] } }; UI.closeAllModals(); went = 0;
    G.askCsqttGuard("n1", "csqtt1", was, nowv, () => { went++; }); return STACK.length ? "asks" : went === 1 ? "saved" : "nothing"; };
  const OFF = { lock: false, dtls: false };
  check("[4] turned on with devices listed: asks (a confirm, not saved)", ask(row(false, false, ICE), OFF, { lock: true, dtls: false }) === "asks" && went === 0);
  check("[4] turned on with nobody listed and counting under 7 days: asks", ask(row(false, false, {}, { since: now - 86400 }), OFF, { lock: true, dtls: false }) === "asks");
  check("[4] turned on with nobody listed after a week: saved at once", ask(row(false, false, {}), OFF, { lock: true, dtls: true }) === "saved");
  check("[4] turned off: saved at once", ask(row(true, true, ICE), { lock: true, dtls: true }, OFF) === "saved");
  check("[4] a server before 2.6: saved at once", ask({ iface: "csqtt1", version: "2.5.3" }, OFF, { lock: true, dtls: true }) === "saved");
  // review F5: no counting start reported — nobody was counted, so it asks, and says so (never «since 1 January 1970»)
  const noCount = ask({ iface: "csqtt1", version: "2.6.0", line: "2.5", passwords: {} }, OFF, { lock: true, dtls: false });
  const ncBody = STACK.length ? String(STACK[0].props.body) : "";
  check("[4] a store with no counting start (not reported): asks, and says the server hasn't counted yet",
        noCount === "asks" && ncBody.startsWith("The server hasn't counted devices yet"), [noCount, ncBody]);
  // review F11: two questions, one at a time — the first closes before the second opens, the save after the last
  ask(row(false, false, {}, { since: now - 86400 }), OFF, { lock: true, dtls: true });
  const q1 = STACK.length === 1 && STACK[0].props.title;
  await STACK[0].props.onConfirm();
  const q2 = STACK.length === 1 && STACK[0].props.title;
  if (STACK.length) await STACK[STACK.length - 1].props.onConfirm();
  check("[4] both turned on: «Turn on «Only apps that pass the check»?», then «Turn WRAP off?» alone on top, then the save with none left open",
        q1 === "Turn on «Only apps that pass the check»?" && q2 === "Turn WRAP off?" && STACK.length === 0 && went === 1, [q1, q2, STACK.length, went]);

  // [5]
  ST.Store.csqttLineNames = { "2.5": "2.6" };
  check("[5] line 2.5 offered as «csqtt 2.6» once the panel's build is 2.6", TU.csqttLineName("2.5") === "csqtt 2.6" && TU.csqttLineTag("2.5") === "2.6");
  check("[5] MRTT stays MRTT; 2.1 offered as csqtt 2.1", TU.csqttLineTag("mrtt") === "MRTT" && TU.csqttLineName("2.1") === "csqtt 2.1");
  ST.Store.stats = { n1: { csqtt_switches: 1 }, n0: {} };
  check("[5] the create sheets show the switches once a new server gets 2.6 — on a node whose noded writes them",
        G.csqttCreates26("n1") === true);
  check("[5] …and not on a node whose noded doesn't (it gets 2.5.3; review F13)", G.csqttCreates26("n0") === false && G.csqttCreates26("nX") === false);
  ST.Store.csqttLineNames = {};
  check("[5] with no 2.6 listed, line 2.5 is csqtt 2.5, and the create sheets show no switches",
        TU.csqttLineName("2.5") === "csqtt 2.5" && G.csqttCreates26("n1") === false);

  // [7] the CSQTT app's author by line (the operator, 2026-12-15: «2.5 ours, 2.1 his»)
  const TC = await import(pathToFileURL(path.join(ROOT, "js", "turn-catalog.js")).href);
  ST.Store.turnCatalog = { servers: [], clients: { csqttapp: { name: "CSQTT", author: "amurcanov", author_by_line: { "2.5": "SanityProtocol" },
    platforms: { android: { github: "https://github.com/amurcanov/csqtt/releases" } } } } };
  const au = l => (TC.turnClientAuthor("csqttapp", l) || {}).fork;
  check("[7] the CSQTT app: by SanityProtocol on 2.5, by amurcanov on 2.1 and where no line is known",
        au("2.5") === "SanityProtocol" && au("2.1") === "amurcanov" && au(undefined) === "amurcanov", [au("2.5"), au("2.1"), au()]);
  const SUB = fs.readFileSync(path.join(ROOT, "sub.js"), "utf8"), PUI = fs.readFileSync(path.join(ROOT, "js", "peer-ui.js"), "utf8");
  check("[7] …and the subscription page, the device's csqtt card and the per-line app picker read it by the server's line",
        SUB.includes('var byLine = forkId === "csqtt" && (cl.author_by_line || {})[line || "2.1"];') && SUB.includes("author: byLine || cl.author")
        && PUI.includes('turnClientAuthor(id, cs ? (rb.line || "2.1") : undefined)') && TSRC_G.includes("pickerEntries(f, o, isCsq ? line : undefined)"));

  // [8] App routing's Russian apps switch
  const TSRC8 = fs.readFileSync(made.find(p => p.endsWith("_turn.js")) || path.join(ROOT, "js", "turn.js"), "utf8");   // the planted copy when one is
  const f8 = TU.arInit({}), on8 = { ...f8, apps_mode: "except", template_apps: true };
  check("[8] off by default: a new rule has it off and sends no key", f8.template_apps === false && !("template_apps" in TU.arBody(f8)));
  check("[8] on with «except»: sent as the panel stores it", JSON.stringify(TU.arBody(on8)) === JSON.stringify({ apps_mode: "except", packages: [],
        domains_mode: "direct", domains: [], template_domains: false, ips_mode: "direct", ips: [], template_apps: true }), TU.arBody(on8));
  check("[8] with «only» or «every app»: never sent", !("template_apps" in TU.arBody({ ...on8, apps_mode: "only", packages: "com.a" }))
        && !("template_apps" in TU.arBody({ ...on8, apps_mode: "all" })));
  const rec8 = { apps_mode: "except", packages: ["com.a"], domains_mode: "direct", domains: [], template_domains: false, ips_mode: "direct", ips: [], template_apps: true };
  check("[8] a stored rule with it round-trips the form", JSON.stringify(TU.arBody(TU.arInit({ app_routing: rec8 }))) === JSON.stringify(rec8));
  check("[8] an exception's own rule with only the switch is a rule, not «No App routing»",
        JSON.stringify(TU.arxEntry({ users: ["u1"] }, true, on8).app_routing) === JSON.stringify(TU.arBody(on8)));
  check("[8] the switch sits under the «except» box for csqtt and MRTT alike",
        TSRC8.includes('${a.apps_mode === "except" ? html`<div style="display:flex;align-items:center;gap:10px;margin-top:8px">')
        && TSRC8.includes('<${Switch} on=${!!a.template_apps} onChange=${v => set("template_apps", v)}/>'));
  const RU8 = (await import(pathToFileURL(path.join(ROOT, "js", "lang", "ru.js")).href)).STR;
  const k8 = ["Also the built-in list of Russian apps (about 60 apps)", "Apps that usually work better directly: Russian banks, maps, shops, government services.", "Russian apps"];
  check("[8] its words have their Russian", k8.every(k => k in RU8 && TSRC8.includes('T("' + k + '")')), k8.filter(k => !(k in RU8)));

  // [9] the sheet's draft and what it shows
  const S0 = { ice_lock: false, dtls_only: false };
  const moved = G.csqttGuardState({ ice_lock: true, dtls_only: false }, {});
  check("[9] a change saved elsewhere (the record moved, nothing changed here): no edit, nothing sent (review F4)",
        moved.lock === true && moved.dirty === false && JSON.stringify(moved.body) === "{}", moved);
  const one = G.csqttGuardState({ ice_lock: true, dtls_only: false }, { dtls: true });
  check("[9] a save sends only the keys changed here — never the other switch back over a newer record",
        JSON.stringify(one.body) === '{"dtls_only":true}' && JSON.stringify(one.draft) === '{"dtls":true}', one.body);
  const back = G.csqttGuardState(S0, { lock: false, calls: "own" });
  check("[9] a value set back to the record's is no change", back.dirty === false && JSON.stringify(back.body) === "{}", back);
  const calls9 = G.csqttGuardState(S0, { calls: "own" }), calls9b = G.csqttGuardState({ ...S0, vk_calls: "hashes" }, { calls: "own" });
  check("[9] «Calls» back to «Own call» is sent as \"\"", calls9.dirty === false && JSON.stringify(calls9b.body) === '{"vk_calls":""}', calls9b.body);
  const TSRC9 = fs.readFileSync(made.find(p => p.endsWith("_turn.js")) || path.join(ROOT, "js", "turn.js"), "utf8");
  check("[9] the sheet's hook holds only what is changed there (never seeded from the record)",
        TSRC9.includes("  const [held, setHeld] = useState({});   // {lock?, dtls?, calls?}") && TSRC9.includes("const s = csqttGuardState(cfg, held);"));
  const walk = (vn, out = []) => { if (Array.isArray(vn)) vn.forEach(x => walk(x, out)); else if (vn && vn.props) { out.push(vn); walk(vn.props.children, out); } return out; };
  const fields = (r, lock, dtls, was) => { ST.Store.stats = { n1: { csqtt: [r] } }; return G.CsqttGuardFields({ node: "n1", iface: "csqtt1", lock, dtls, was, setLock() {}, setDtls() {} }); };
  const busy = (r, lock, was) => text(fields(r, lock, false, was)).includes("Applying on the node…");
  const runsOff = row(false, false, ICE);
  check("[9] a switch flipped and not saved: no «Applying on the node…» (review F10)", !busy(runsOff, true, { lock: false, dtls: false }));
  check("[9] saved ON, the server still OFF: «Applying on the node…»", busy(runsOff, true, { lock: true, dtls: false }));
  check("[9] saved ON and flipped back in the draft: still applying — the save is what the node applies", busy(runsOff, false, { lock: true, dtls: false }));
  const nLines = r => walk(fields(r, false, false, { lock: false, dtls: false })).filter(x => x.props && "l" in x.props).length;
  check("[9] a store not reported: the switches with no lines (review F5); a reported one: a line under each",
        nLines({ iface: "csqtt1", version: "2.6.0", line: "2.5", passwords: {} }) === 0 && nLines(runsOff) === 2,
        [nLines({ iface: "csqtt1", version: "2.6.0", passwords: {} }), nLines(runsOff)]);
  const cr = lock => text(G.CsqttGuardFields({ create: true, lock, dtls: true, setLock() {}, setDtls() {} }));
  check("[9] create: «Scanner protection will be on» only while the switch is on; off, the switch's own words (review F16)",
        cr(true).includes("scanner protection will be on") && !cr(false).includes("scanner protection will be on")
        && cr(false).includes("over DTLS the server answers only apps with the check."), [cr(true), cr(false)]);

  // [10] updates: per-node targets
  const SN = await load("screen-nodes.js");
  const U = (node, installed, latest) => ({ fork: "csqtt", kind: "csqtt", node, installed, latest, ids: ["csqtt1"], line: "2.5" });
  ST.Store.turnUpdates = [U("n1", "2.5.3", "2.6.0"), U("n2", "2.5.3", "2.5.3x")];
  const b2 = SN.turnUpdBubbleHtml();
  ST.Store.turnUpdates = [U("n1", "2.5.3", "2.6.0"), U("n2", "2.5.3", "2.6.0")];
  const b1 = SN.turnUpdBubbleHtml();
  check("[10] the bubble: nodes that get different builds — no one version claimed for both; nodes that agree — «2.5.3 → 2.6.0»",
        !b2.includes("2.6.0") && !b2.includes("2.5.3x") && b1.includes(">2.5.3<") && b1.includes(">2.6.0<"), [b2, b1]);
  check("[10] the sheet: each node line prints its own target, the head only one every node shares",
        TSRC9.includes("pair(r.installed, r.latest)") && TSRC9.includes("g.latest = g.rows.every(r => r.latest === g.rows[0].latest) ? g.rows[0].latest : \"\";"));
  ST.Store.turnUpdates = [];

  // [6]
  const GSRC = fs.readFileSync(path.join(ROOT, "js", "csqtt-guard.js"), "utf8");
  const RU = (await import(pathToFileURL(path.join(ROOT, "js", "lang", "ru.js")).href)).STR;
  const keys = new Set([...GSRC.matchAll(/\bT\("((?:[^"\\]|\\.)+)"/g)].map(m => m[1]));
  for (const m of GSRC.matchAll(/\bTn\("((?:[^"\\]|\\.)+)"/g)) { keys.add(m[1]); keys.add("one|" + m[1]); }
  const miss = [...keys].filter(k => !(k in RU));
  check("[6] every key csqtt-guard.js uses has its Russian", keys.size > 30 && !miss.length, miss);
} finally {
  for (const p of made) fs.rmSync(p, { force: true });
}
done(!!MODE, MODE);
