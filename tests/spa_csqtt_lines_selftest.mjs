/* Self-test — csqtt version LINES in the SPA (docs/CSQTT-LINES-PLAN.md §4.4).
 *
 *  [1] one line on offer (the default, no stand-in): no Version control anywhere — a 2.1-only panel looks exactly
 *      as it did
 *  [2] two lines, a node that can run both: the select lists csqtt 2.1 and csqtt 2.5, and the hint says what the
 *      chosen version means to the people on it, by its build's name and with no product named
 *  [3] two lines, an older node: 2.5 is offered but REFUSED with the reason (update the node), and the hint says so
 *      — never a silent disabled row the operator cannot explain
 *  [4] the switch as the node reports it: steady, switching (asked ≠ running, no failure), failed (the node's
 *      line_failed for the line the panel asks) — and a failure for ANOTHER line is not this switch's failure
 *
 *  [5] a record carried to a node that cannot run its version reads "update the node", never "switching" for ever
 *  [6] one line on offer but a server already runs another: the field stays, with that version selectable
 *  [7] q189 SPA-11 — a record naming a line the panel no longer offers (a stand-in line taken away) reads as the panel reads
 *      it (_csqtt_line_of: 2.1, what the node is sent): the card is not "switching" for ever; with the line back on offer
 *      the same record is a switch again
 *  [8] csqttRunLine: the line the server RUNS (the fork it runs follows from it), and 2.1 for a node that reports no
 *      line — what MRTT's own panel reads. The fork BADGE shows the saved line at once since 1.8.13 item 14 (forkBadge,
 *      tests/spa_fork_badge_selftest.mjs)
 *  [9] App routing (2.5): the sheet's form → the record the panel stores — the built-in list is a direct list (dropped in
 *      tunnel mode), lists split on whitespace or commas; a stored rule round-trips the form ("every app" ignoring the
 *      app list is the panel's: csqtt_app_routing [1])
 *  [10] the server's window offers the Version (operator, 2026-10-17) under its fork, saved after its questions (askCsqttLine,
 *      both branches run here off the real modal stack), and App routing follows the picked line; the window holds only a
 *      PICK (useCsqttPick): untouched, the field follows the polled record and nothing is sent
 *
 *  [11] App routing exceptions: a row stores null for "No App routing" (an own rule that sets nothing included) and only the
 *      kinds it names; the save sends the rows in order without the sheet's keys, only on 2.5 and only when the list or the
 *      rule changed (another tab's newer list is not overwritten by an untouched copy); the switch questions read the sheet's
 *      draft — a 2.1 switch with exceptions alone asks, one whose exceptions were all removed does not; Rule settings hands
 *      the picker its search guard and its device column
 *
 *  [12] a csqtt take-over in flight (the panel's csqtt_adopting — cleared on the snapshot that first reports the server, so
 *      only the not-yet-reported card and page ever see it): the node page's pending card says "adopting", not "starting",
 *      and is skipped while the foreign server's own card still shows the take-over; the server's page reads the csqtt list,
 *      so it shows the take-over notice instead of "missing" with Recreate, and a failed attempt is not "never created"
 *      (seen live on swgt, 10-24). Read from the source: both are components with hooks, not rendered here
 *
 *  [14] 1.8.12 item 28 — 2.1 is not offered for a NEW server: the create sheets offer every served line but 2.1 and
 *      start on 2.5 (CSQTT_CREATE_LINE) — one version, so no Version field shows (the operator, 2026-12-16); an existing 2.1 server's field still lists 2.1
 *      and 2.5. The user's VK field shows for a csqtt or MRTT device as before (targetsWantVk) but warns only for a turn proxy
 *      or a WDTT server (targetsWarnVk), and every place that shows it passes that warning
 *
 *  [15] 1.8.14 mrtt-gone-release: a server its node could not start says so with the node's reason, on its card and its page, instead
 *      of «starting» for ever; while the node downloads MRTT it still reads as starting; a removed MRTT version in Russian
 *
 * Run: node tests/spa_csqtt_lines_selftest.mjs     --perturb <errcard|errhead|errturn|errpage|errbusy|errgone|iphone|onever|noteraw|pick25|cqadopt|cqtwice|ifadopt|ifnever|dlnever|dlgone|dlwords|adopterr|hide|refuse|failed|blocked|unoffered|stale|runline|runseen|ifver|oneway|iosback|ifold|old21|oldgone|oldrun|oldwant|oldunseen|ifline|askgo|pickdirty|picksame|ardrop|artpl|arxnull|arxkeys|arx21|arxempty|axalways|arondraft|aronoff|rswho|lineof|forkleave|verhide|forksave|forkref|setfork|adoptmrtt|stopped|stoptomrtt|stopfrommrtt|vlines|createline|createlist|warnwdtt|warncsq|warnsite|runfork|runcard> plants one regression, expects RED.
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  vlines: ["turn.js", "  const offer = lines || Store.csqttLines || [];\n", "  const offer = Store.csqttLines || [];\n"],
  createline: ["iface.js", "useState(CSQTT_CREATE_LINE);", "useState(CSQTT_DEFAULT_LINE);"],
  createlist: ["iface.js", " lines=${(Store.csqttLines || []).filter(l => l !== CSQTT_DEFAULT_LINE)}/>", "/>"],
  warnwdtt: ["peer-ui.js", '  return (targets || []).some(t => targetType(t) === "wdtt" || (targetType(t) === "csqtt" && csqttCardNeedsVk(t)));\n', "  return false;\n"],
  warncsq: ["peer-ui.js", '  return (targets || []).some(t => targetType(t) === "wdtt" || (targetType(t) === "csqtt" && csqttCardNeedsVk(t)));\n', "  return (targets || []).some(isSelfContainedTgt);\n"],
  warnword: ["peer-ui.js", 'rb.line || "", csqttGuarded(rb, t.bind));\n  const cid', 'rb.line || "", csqttGuarded(rb));\n  const cid'],
  warnsite: ["peer-ui.js", "<${VkLinkField} user=${user} warn=${peers.some(peerWarnsVk)}/>", "<${VkLinkField} user=${user} warn=${true}/>"],
  stopped: ["turn.js", "  const stopped = !!(cfg && cfg.stopped);\n  const own = ", "  const stopped = false;\n  const own = "],
  stoptomrtt: ["turn.js", '<p class="hint">${to === "mrtt" ? T("Passwords stay the same for its {v1}', '<p class="hint">${false ? T("Passwords stay the same for its {v1}'],
  stopfrommrtt: ["turn.js", '      : from === "mrtt" ? T("Passwords stay the same for its {v1}', '      : false ? T("Passwords stay the same for its {v1}'],
  iphone: ["turn.js", "    : !n || to !== \"mrtt\" ? null : html`", "    : !n ? null : html`"],
  onever: ["turn.js", "  if (ids.length < 2) return null;\n", ""],
  noteraw: ["turn.js", "{ v1: csqttLineTag(l), v2: csqttLineTag(CSQTT_DEFAULT_LINE) });", "{ v1: l, v2: CSQTT_DEFAULT_LINE });"],
  pick25: ["turn.js", 'T("The apps {v1} servers hand out.', 'T("The apps 2.5 servers hand out.'],
  hide: ["turn.js", "export const csqttLinesOn = () => (Store.csqttLines || []).length > 1;", "export const csqttLinesOn = () => true;"],
  blocked: ["turn.js", "  const blocked = moving && !csqttNodeLines(node).includes(want);", "  const blocked = false;"],
  unoffered: ["turn.js", "  if (!csqttLinesOn() && value === CSQTT_DEFAULT_LINE) return null;", "  if (!csqttLinesOn()) return null;"],
  refuse: ["turn.js", "    ...(id !== value && !can.includes(id) ? {", "    ...(false ? {"],
  failed: ["turn.js", "  const failed = c.line_failed && c.line_failed.line === want ? c.line_failed : null;", "  const failed = c.line_failed || null;"],
  runline: ["turn.js", "  return seen ? s.run : s.want;", "  return s.want;"],
  ardrop: ["turn.js", "export const csqttArDropAsk = (cfg, line) => !csqttArLine(line) && !!(cfg && (cfg.app_routing || (cfg.app_routing_except || []).length));",
    "export const csqttArDropAsk = (cfg, line) => false;"],
  artpl: ["turn.js", "template_domains: a.domains_mode === \"direct\" && !!a.template_domains,", "template_domains: !!a.template_domains,"],
  runseen: ["turn.js", "  return seen ? s.run : s.want;", "  return s.run;"],
  ifver: ["turn.js", "        <${CsqttVersionField} node=${node} value=${line} onChange=${setLine} lines=${csqttEditLines(node, iface)}/>\n", ""],
  iosback: ["turn.js", "${oneWay ? T(\"The iPhone app", "${false ? T(\"The iPhone app"],
  oneway: ["turn.js", " && to !== CSQTT_DEFAULT_LINE;   // csqttEditLines", " && false;   // csqttEditLines"],
  ifold: ["turn.js", "onChange=${setLine} lines=${csqttEditLines(node, iface)}/>", "onChange=${setLine}/>"],
  old21: ["turn.js", "filter(l => l !== CSQTT_DEFAULT_LINE || its.includes(l));", "filter(l => l);"],
  oldgone: ["turn.js", "filter(l => l !== CSQTT_DEFAULT_LINE || its.includes(l));", "filter(l => l !== CSQTT_DEFAULT_LINE);"],
  oldrun: ["turn.js", "  const its = [csqttSwitchState(node, iface).want, csqttRunLine(node, iface)];", "  const its = [csqttSwitchState(node, iface).want];"],
  oldwant: ["turn.js", "  const its = [csqttSwitchState(node, iface).want, csqttRunLine(node, iface)];", "  const its = [csqttRunLine(node, iface)];"],
  oldunseen: ["turn.js", "  const its = [csqttSwitchState(node, iface).want, csqttRunLine(node, iface)];", "  const its = Object.values(csqttSwitchState(node, iface));"],
  ifline: ["turn.js", ", ...(lineDirty ? { line, fork: csqttForkOfLine(line) } : {}),", ","],
  arxnull: ["turn.js", "  app_routing: own && arOn(ar).length ? arBody(ar) : null });", "  app_routing: arBody(ar) });"],
  arxempty: ["turn.js", "  app_routing: own && arOn(ar).length ? arBody(ar) : null });", "  app_routing: own ? arBody(ar) : null });"],
  axalways: ["turn.js", "...(is25 && axDirty ?", "...(is25 ?"],
  arondraft: ["turn.js", "  const arOn = csqttArDropAsk(cfg, CSQTT_DEFAULT_LINE);",
              "  const arOn = csqttArDropAsk((((Store.nodes || []).find(x => x.id === node) || {}).csqtt_cfg || {})[iface], CSQTT_DEFAULT_LINE);"],
  aronoff: ["turn.js", "  const arOn = csqttArDropAsk(cfg, CSQTT_DEFAULT_LINE);", "  const arOn = csqttArDropAsk({}, CSQTT_DEFAULT_LINE);"],
  cqadopt: ["screen-nodes.js", "            ${_cAdopting.has(ifn) && fetchOf(nrec, ifn) === undefined ? html`<${StatusTag} cls=\"tg-busy\" icon=\"clock\" label=${T(\"tag|adopting\")}", "            ${false ? html`<${StatusTag} cls=\"tg-busy\" icon=\"clock\" label=${T(\"tag|adopting\")}"],
  cqtwice: ["screen-nodes.js", "\n                             && !(_cAdopting.has(ifn) && (nrec.csqtt_candidates || []).some(c => c && c.iface === ifn)))", ")"],
  adopterr: ["iface.js", "    ${adopting && failErr   /*", "    ${false && failErr   /*"],
  ifnever: ["iface.js", "  const never = !adopting && !dlWait && !!missing", "  const never = !dlWait && !!missing"],
  dlnever: ["iface.js", "  const never = !adopting && !dlWait && !!missing", "  const never = !adopting && !!missing"],
  dlgone: ["iface.js", "  const awaiting = !adopting && !dlWait && !nrec.work && (", "  const awaiting = !adopting && !nrec.work && ("],
  dlwords: ["iface.js", "(nrec.cmd_errors || {})[iface] === MRTT_DL_BUSY ?", "(nrec.cmd_errors || {})[iface] === \"downloading MRTT\" ?"],
  errcard: ["screen-nodes.js", "                : startErr(nrec, c.iface) ? html`", "                : false ? html`"],
  errpage: ["iface.js", "    ${notStarted ? html`<div", "    ${false ? html`<div"],
  errhead: ["iface.js", " : notStarted ? html`<span class=\"nstat down\">", " : false ? html`<span class=\"nstat down\">"],
  errturn: ["turn.js", "    : startErr(nrec, c.iface) ? html`", "    : false ? html`"],
  errbusy: ["turn.js", 'return e === MRTT_DL_BUSY ? "" : nodeErrText(e); };', "return nodeErrText(e); };"],
  errgone: ["turn.js", "export const nodeErrText = e => e === MRTT_GONE ? T(", "export const nodeErrText = e => false ? T("],
  ifadopt: ["iface.js", "  const adopting = ((isCsq ? nrec.csqtt_adopting : nrec.wdtt_adopting) || []).includes(iface);",
            "  const adopting = !isCsq && (nrec.wdtt_adopting || []).includes(iface);"],
  rswho: ["routing.js", " here=${here} onTyped=${typedOnly} cell=${e => html`<${WhoDevices} rep=${rep} e=${e} node=${node}/>`}", " here=${here}"],
  arxkeys: ["turn.js", "export const arxSend = ax => ax.map(({ who, app_routing }) => ({ who, app_routing }));", "export const arxSend = ax => ax;"],
  arx21: ["turn.js", "...(is25 && axDirty ? { app_routing_except", "...(axDirty ? { app_routing_except"],
  picksame: ["turn.js", "export const csqttPickOf = (v, cfg) => (v && v !== csqttLineOf(cfg) ? v : null);", "export const csqttPickOf = (v, cfg) => v || null;"],
  pickdirty: ["turn.js", "line = picked || cur; return { line, lineDirty: line !== cur }; };", "line = picked || cur; return { line, lineDirty: !!picked }; };"],
  lineof: ["turn.js", "return ((Store.csqttLines || []).includes(l) || csqttFixedLines().includes(l)) ? l : CSQTT_DEFAULT_LINE; };", "return (Store.csqttLines || []).includes(l) ? l : CSQTT_DEFAULT_LINE; };"],
  forkleave: ["turn.js", 'onChange(csqttForkLine(id) || (id === cur ? value : "2.5"))', "onChange(csqttForkLine(id) || value)"],
  verhide: ["turn.js", "  if (csqttFixedLines().includes(value)) return null;   // a fork with its own line (MRTT) has no Version to pick\n", ""],
  forksave: ["turn.js", "...(lineDirty ? { line, fork: csqttForkOfLine(line) } : {}),", "...(lineDirty ? { line } : {}),"],
  forkref: ["turn.js", 'f.id !== cur && f.line && !can.includes(f.line) ? T(', 'false ? T('],
  askgo: ["turn.js", "      body=${T(\"Its App routing is removed: {v1} has none.\", { v1: csqttLineName(line) })} onConfirm=${go}/>`);",
          "      body=${T(\"Its App routing is removed: {v1} has none.\", { v1: csqttLineName(line) })} onConfirm=${() => {}}/>`);"],
  setfork: ["screen-settings.js", ' && (c.fork || "csqtt") === fid && !csqttOtherLine(c)) all.push(', " && !csqttOtherLine(c)) all.push("],
  adoptmrtt: ["iface.js", '${csqttForkOfLine(c.line) !== "csqtt"   //', '${false   //'],
  runfork: ["peer-ui.js", "  if (byLine) return byLine.id;\n", ""],
  runcard: ["peer-ui.js", 'const ca = cardApp(csqttRunFork(rb), rb.line || "", csqttGuarded(rb, bindWord(peer, t.node, t.iface)));   //', 'const ca = cardApp(rb.fork || "csqtt", rb.line || "", csqttGuarded(rb, bindWord(peer, t.node, t.iface)));   //'],
  stale: ["turn.js", "export const csqttLineOf = cfg => { const l = String((cfg && cfg.line) || \"\").trim(); return ((Store.csqttLines || []).includes(l) || csqttFixedLines().includes(l)) ? l : CSQTT_DEFAULT_LINE; };",
          "export const csqttLineOf = cfg => (cfg && cfg.line) || CSQTT_DEFAULT_LINE;"],
};
const made = [];
async function load(name) {
  if (!MODE || PLANTS[MODE][0] !== name) return import(pathToFileURL(path.join(ROOT, "js", name)).href);
  const [, old, nu] = PLANTS[MODE];
  const src = fs.readFileSync(path.join(ROOT, "js", name), "utf8");
  if (src.split(old).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
  // one file per run (the plant runner runs this gate's plants two at a time in one tree); `__perturbed_` stays its prefix
  const p = path.join(ROOT, "js", "__perturbed_" + process.pid + "_" + name); fs.writeFileSync(p, src.replace(old, nu)); made.push(p);
  return import(pathToFileURL(p).href);
}
let TU, ST, TSRC, RSRC, ISRC, NSRC, SSRC, PU, PSRC, TC;
try { TU = await load("turn.js"); TSRC = fs.readFileSync((MODE && PLANTS[MODE][0] === "turn.js" && made[0]) || path.join(ROOT, "js", "turn.js"), "utf8");
  PU = await load("peer-ui.js"); PSRC = fs.readFileSync((MODE && PLANTS[MODE][0] === "peer-ui.js" && made[0]) || path.join(ROOT, "js", "peer-ui.js"), "utf8");
  TC = await import(pathToFileURL(path.join(ROOT, "js", "turn-catalog.js")).href);
  ST = await import(pathToFileURL(path.join(ROOT, "js", "store.js")).href);
  RSRC = fs.readFileSync(path.join(ROOT, "js", "routing.js"), "utf8");   // read only (Rule settings is not rendered here)
  ISRC = fs.readFileSync(path.join(ROOT, "js", "iface.js"), "utf8");     // read only (the interface page has hooks)
  NSRC = fs.readFileSync(path.join(ROOT, "js", "screen-nodes.js"), "utf8");   // read only (the node page has hooks)
  SSRC = fs.readFileSync(path.join(ROOT, "js", "screen-settings.js"), "utf8");   // read only (Settings has hooks)
  for (const [f, get, set] of [["iface.js", () => ISRC, v => { ISRC = v; }], ["screen-nodes.js", () => NSRC, v => { NSRC = v; }],
                               ["screen-settings.js", () => SSRC, v => { SSRC = v; }]])
    if (MODE && PLANTS[MODE][0] === f) {
      if (get().split(PLANTS[MODE][1]).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
      set(get().replace(PLANTS[MODE][1], PLANTS[MODE][2]));
    }
  if (MODE && PLANTS[MODE][0] === "routing.js") {
    if (RSRC.split(PLANTS[MODE][1]).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
    RSRC = RSRC.replace(PLANTS[MODE][1], PLANTS[MODE][2]);
  } }
finally { for (const p of made) fs.rmSync(p, { force: true }); }
const { Store } = ST;

const walk = (n, pick) => { const out = []; const w = x => { if (Array.isArray(x)) x.forEach(w);
  else if (x && typeof x === "object" && x.props) { const r = pick(x); if (r !== undefined) out.push(r); w(x.props.children); } }; w(n); return out; };
const dropdown = n => walk(n, x => (x.props && Array.isArray(x.props.options)) ? x.props : undefined)[0];
const hint = n => walk(n, x => x.type === "div" && x.props.class === "hint" ? [].concat(x.props.children).join("") : undefined)[0] || "";

// [1]
Store.csqttLines = ["2.1"];
Store.stats = { nnew: { csqtt_lines: ["2.1", "2.5"] }, nold: {} };
check("[1] one line: csqttLinesOn is false", TU.csqttLinesOn() === false);
check("[1] one line: the Version field renders nothing", TU.CsqttVersionField({ node: "nnew", value: "2.1", onChange: () => {} }) === null);

// [2]
Store.csqttLines = ["2.1", "2.5"];
const f2 = TU.CsqttVersionField({ node: "nnew", value: "2.1", onChange: () => {} });
const d2 = dropdown(f2) || { options: [] };
check("[2] two lines: the select lists csqtt 2.1 and csqtt 2.5", JSON.stringify(d2.options.map(o => o.label)) === '["csqtt 2.1","csqtt 2.5"]', d2.options);
check("[2] a capable node: nothing is refused", d2.options.every(o => !o.refuse), d2.options);
check("[2] the hint for 2.1 says it is stable", /Stable/.test(hint(f2)), hint(f2));
const h25 = () => hint(TU.CsqttVersionField({ node: "nnew", value: "2.5", onChange: () => {} }));
check("[2] the hint for 2.5 says which app it needs and that 2.1's do not connect, naming no product",
      h25() === "Needs the csqtt 2.5 app on every device. Apps for 2.1 do not connect to it." && !/iPhone/.test(hint(f2)), [h25(), hint(f2)]);
Store.csqttLineNames = { "2.5": "2.6" };
check("[2] …and follows the build as the select does: csqtt 2.6 in both (the operator, 2026-12-16)",
      h25() === "Needs the csqtt 2.6 app on every device. Apps for 2.1 do not connect to it."
      && JSON.stringify((dropdown(TU.CsqttVersionField({ node: "nnew", value: "2.5", onChange: () => {} })) || { options: [] }).options.map(o => o.label)) === '["csqtt 2.1","csqtt 2.6"]', h25());
Store.csqttLineNames = {};
const says25 = fs.readdirSync(path.join(ROOT, "js")).filter(f => f.endsWith(".js") && !f.startsWith("__")).flatMap(f =>   // not another run's planted copy
  [...(f === "turn.js" ? TSRC : fs.readFileSync(path.join(ROOT, "js", f), "utf8")).matchAll(/\bT(?:rich|n)?\("((?:[^"\\]|\\.)*)"/g)].filter(m => /\b2\.5\b/.test(m[1])).map(m => f + ": " + m[1]));
check("[2] no text of the panel names 2.5 itself: a line is named by its build", says25.length === 0, says25);

// [3]
const f3 = TU.CsqttVersionField({ node: "nold", value: "2.1", onChange: () => {} });
const d3 = dropdown(f3) || { options: [] };
const o25 = d3.options.find(o => o.value === "2.5") || {};
check("[3] an older node: 2.5 is refused with the reason", /Update this node/.test(o25.refuse || ""), o25);
check("[3] …2.1 stays choosable", !(d3.options.find(o => o.value === "2.1") || {}).refuse);
check("[3] …and the hint tells the operator to update the node", /Update this node/.test(hint(f3)), hint(f3));

// [4]
Store.nodes = [{ id: "nnew", csqtt_cfg: { a: {}, b: { line: "2.5" }, c: { line: "2.5" }, d: { line: "2.1" } } }];
Store.stats.nnew.csqtt = [
  { iface: "a", line: "2.1" },
  { iface: "b", line: "2.1" },
  { iface: "c", line: "2.1", line_failed: { line: "2.5", ver: "2.1.9-3", why: "the server exited" } },
  { iface: "d", line: "2.1", line_failed: { line: "2.5", ver: "x", why: "old" } }];
const s = i => TU.csqttSwitchState("nnew", i);
check("[4] steady: asked 2.1, runs 2.1", s("a").want === "2.1" && !s("a").switching && !s("a").failed, s("a"));
check("[4] switching: asked 2.5, runs 2.1, no failure", s("b").switching && !s("b").failed, s("b"));
check("[4] failed: the node's line_failed for 2.5", !!s("c").failed && !s("c").switching && s("c").failed.why === "the server exited", s("c"));
check("[4] a failure for another line is not this one's (asked 2.1 again)", !s("d").failed && !s("d").switching, s("d"));

// [5]
Store.nodes.push({ id: "nold", csqtt_cfg: { e: { line: "2.5" } } });
Store.stats.nold = { csqtt: [{ iface: "e", line: "" }] };
const so = TU.csqttSwitchState("nold", "e");
check("[5] a 2.5 record on a node that cannot run it is blocked, not switching", so.blocked && !so.switching, so);
check("[5] …while on a capable node the same request is switching", s("b").switching && !s("b").blocked, s("b"));

// [6]
Store.csqttLines = ["2.1"];
const f6 = TU.CsqttVersionField({ node: "nnew", value: "2.5", onChange: () => {} });
const d6 = dropdown(f6) || { options: [] };
check("[6] one line on offer, a server on 2.5: the field still shows", f6 !== null, f6);
check("[6] …listing 2.1 and the 2.5 it runs", JSON.stringify(d6.options.map(o => o.value)) === '["2.1","2.5"]', d6.options);

// [7] q189 SPA-11
Store.csqttLines = ["2.1"];
Store.nodes = [{ id: "nnew", csqtt_cfg: { s: { line: "2.5" } } }];
Store.stats = { nnew: { csqtt_lines: ["2.1", "2.5"], csqtt: [{ iface: "s", line: "2.1" }] } };
const s7 = TU.csqttSwitchState("nnew", "s");
check("[7] a record naming 2.5 when only 2.1 is offered: asked 2.1 (what the node is sent), runs 2.1 — not switching for ever",
      s7.want === "2.1" && !s7.switching && !s7.blocked, s7);
check("[7] …and csqttLineOf reads it as the panel does", TU.csqttLineOf({ line: "2.5" }) === "2.1" && TU.csqttLineOf({}) === "2.1", TU.csqttLineOf({ line: "2.5" }));
Store.csqttLines = ["2.1", "2.5"];
const s7b = TU.csqttSwitchState("nnew", "s");
check("[7] with 2.5 back on offer, the same record is a switch again", s7b.want === "2.5" && s7b.switching, s7b);

// [8]
Store.nodes = [{ id: "nnew", csqtt_cfg: { r: { line: "2.5" }, m: { line: "2.5" } } }];
Store.stats = { nnew: { csqtt_lines: ["2.1", "2.5"], csqtt: [{ iface: "r", line: "2.5" }, { iface: "m", line: "2.1" }, { iface: "o" }] } };
check("[8] a server on 2.5: its badge says 2.5", TU.csqttRunLine("nnew", "r") === "2.5", TU.csqttRunLine("nnew", "r"));
check("[8] mid-switch (asked 2.5, runs 2.1): what runs, 2.1", TU.csqttRunLine("nnew", "m") === "2.1", TU.csqttRunLine("nnew", "m"));
check("[8] a node that reports no line: 2.1", TU.csqttRunLine("nnew", "o") === "2.1", TU.csqttRunLine("nnew", "o"));
Store.nodes[0].csqtt_cfg.g = { line: "2.5" };   // configured 2.5, not in the node's report (awaiting restore, a stale node)
check("[8] a 2.5 server the node does not report: its configured 2.5, never 2.1", TU.csqttRunLine("nnew", "g") === "2.5", TU.csqttRunLine("nnew", "g"));

// [9]
const f9 = { apps_mode: "all", packages: "com.a", domains_mode: "tunnel", domains: "a.ru\n b.ru ,c.ru", template_domains: true, ips_mode: "direct", ips: "" };
const b9 = TU.arBody(f9);
check("[9] the built-in list is dropped in tunnel mode", b9.template_domains === false, b9);
check("[9] lists split on lines and commas, trimmed", JSON.stringify(b9.domains) === '["a.ru","b.ru","c.ru"]', b9.domains);
const rec9 = { apps_mode: "except", packages: ["org.telegram.messenger"], domains_mode: "direct", domains: ["ya.ru"], template_domains: true, ips_mode: "direct", ips: ["10.0.0.0/8"] };
check("[9] a stored rule round-trips the form", JSON.stringify(TU.arBody(TU.arInit({ app_routing: rec9 }))) === JSON.stringify(rec9), TU.arBody(TU.arInit({ app_routing: rec9 })));
check("[9] a stored punycode domain is shown as typed (and saves back the same)", TU.arInit({ app_routing: { domains: ["xn--c1aapkosapc.xn--p1ai"] } }).domains === "госуслуги.рф");
check("[9] whitespace splits a list as the app does", JSON.stringify(TU.arBody({ ...TU.arInit({}), domains: "ya.ru vk.com\tok.ru" }).domains) === '["ya.ru","vk.com","ok.ru"]');
check("[9] \";\" separates entries too", JSON.stringify(TU.arBody({ ...TU.arInit({}), domains: "ya.ru;vk.com" }).domains) === '["ya.ru","vk.com"]');
check("[9] back to the 2.1 that runs with a stored rule: asked (the rule goes)", TU.csqttArDropAsk({ app_routing: { domains: ["ya.ru"] } }, "2.1") === true
      && TU.csqttArDropAsk({}, "2.1") === false && TU.csqttArDropAsk({ app_routing: {} }, "2.5") === false);
check("[9] App routing is every line's but 2.1's (as the panel stores it)", TU.csqttArLine("2.5") && !TU.csqttArLine("2.1") && !TU.csqttArLine(undefined));
check("[9] no stored rule: every app, direct, empty", JSON.stringify(TU.arBody(TU.arInit({}))) === JSON.stringify({ apps_mode: "all", packages: [], domains_mode: "direct", domains: [], template_domains: false, ips_mode: "direct", ips: [] }));

// [10] — read from the source the run loaded (a sheet with hooks is not rendered here)
const sheet = (TSRC.split("export function CsqttServerSheet(")[1] || "").split("\nexport function ")[0];
check("[10] the server's window exists where this gate looks", sheet.length > 500, sheet.length);
check("[10] the Version stands right under the fork, in the Server group", (sheet.split('{ id: "server"')[1] || "").split('{ id: "calls"')[0].includes("<${CsqttForkField} node=${node} value=${line} onChange=${setLine}/>\n        <${CsqttVersionField} node=${node} value=${line} onChange=${setLine}"));
check("[10] a changed version is sent with the save, with its fork", sheet.includes("...(lineDirty ? { line, fork: csqttForkOfLine(line) } : {})"));
check("[10] …after its questions, which read the window's own draft, and the address's question after them", sheet.includes("if (lineDirty && askCsqttLine(sw, node, iface, next, line, endpointDirty ? () => { closeModal(); askEndpoint(); } : go)) return;")
      && sheet.includes("const next = { ...cfg, ...(ownDirty ? own.next : {}), ...(csDirty ? { client_set: cs.next } : {}), app_routing: arOn(ar).length ? arBody(ar) : null, app_routing_except: ax };"));
check("[10] the window holds a pick, not a copy of the record", sheet.includes("  const { line, setLine, lineDirty } = useCsqttPick(cfg);   // the csqtt version"));
// the pick against the record, as the hook reads it on every render (csqttPickState; the hook adds only the state)
Store.csqttLines = ["2.1", "2.5"];
const p1 = TU.csqttPickState(null, { line: "2.5" });
check("[10] untouched, the record moved to 2.5 by the poll: the field shows 2.5 and nothing is sent", p1.line === "2.5" && !p1.lineDirty, p1);
const p2 = TU.csqttPickState("2.1", { line: "2.5" });
check("[10] 2.1 picked over a 2.5 record: shown and sent", p2.line === "2.1" && p2.lineDirty, p2);
const p3 = TU.csqttPickState("2.5", { line: "2.5" });
check("[10] picked what the record already says (another tab got there first): nothing to send", p3.line === "2.5" && !p3.lineDirty, p3);
// the sequence, as the hook runs it: a pick is stored through csqttPickOf, then the poll moves the record
const after = (rec0, v, rec1) => TU.csqttPickState(TU.csqttPickOf(v, { line: rec0 }), { line: rec1 });
const q1 = after("2.1", "2.1", "2.5");
check("[10] the selected 2.1 clicked again, then another tab moves the record to 2.5: shows 2.5, sends nothing", q1.line === "2.5" && !q1.lineDirty, q1);
const q2 = after("2.1", "2.5", "2.1");
check("[10] …while a real pick of 2.5 over 2.1 still stands and is sent", q2.line === "2.5" && q2.lineDirty, q2);
check("[10] picking the version the record already says is no pick at all", TU.csqttPickOf("2.5", { line: "2.5" }) === null && TU.csqttPickOf(null, {}) === null);
check("[10] …and the node's notices about the last switch", sheet.includes("<${CsqttLineNotices} sw=${sw} dirty=${lineDirty}/>"));
check("[10] App routing follows the picked line", sheet.includes("const want = lineDirty ? line : cfg.line;") && sheet.includes("is25 = csqttArLine(want)"));
Store.nodes = [{ id: "nnew", csqtt_cfg: { q: { line: "2.5", app_routing: { domains: ["ya.ru"] } }, z: {} } }];
Store.stats = { nnew: { csqtt_lines: ["2.1", "2.5"], csqtt: [{ iface: "q", line: "2.5" }, { iface: "z", line: "2.1" }] } };
const UI = await import(pathToFileURL(path.join(ROOT, "js", "ui.js")).href);
let top = null; UI.setModalRenderer(st => { top = st[st.length - 1] || null; });
const ask = (iface, cfg, line) => { UI.clearModalStack(); top = null; let went = 0;
  const asked = TU.askCsqttLine(TU.csqttSwitchState("nnew", iface), "nnew", iface, cfg, line, () => went++);
  const p = (top && top.props) || {}; if (p.onConfirm) p.onConfirm(); return { asked, title: p.title, went, note: !!p.note, body: String(p.body || ""),
    noteText: walk(p.note, x => x.type === "p" ? [].concat(x.props.children).join("") : undefined).join(" ") }; };
const a1 = ask("z", {}, "2.1");
check("[10] picking what already runs, nothing to drop: no question, nothing saved by it", !a1.asked && !a1.title && a1.went === 0, a1);
const a2 = ask("q", Store.nodes[0].csqtt_cfg.q, "2.1");
check("[10] a switch away from what runs is confirmed, and confirming saves", a2.asked && a2.title === "Switch to csqtt 2.1?" && a2.went === 1, a2);
check("[10] …promising the way back the node takes by itself", /puts the server back on/.test(a2.body), a2.body);
const BACK = "The panel offers no way back to csqtt 2.1 afterwards.";
const b1 = ask("z", {}, "2.5"), b2 = ask("z", {}, "mrtt"), b3 = ask("q", Store.nodes[0].csqtt_cfg.q, "mrtt");
check("[10] a move off 2.1 says that the panel offers no way back; a switch from 2.6 says nothing of it", b1.noteText.includes(BACK) && b2.noteText.includes(BACK) && b3.asked && !b3.noteText.includes(BACK), [b1.noteText, b2.noteText, b3.noteText]);
const recon1 = Store.recon, IOS = "iPhone users lose access"; Store.recon = { ...(recon1 || {}), peers: ["z", "q"].map(iface => ({ targets: [{ node: "nnew", iface }] })) };
const b4 = ask("z", {}, "mrtt"), b5 = ask("q", Store.nodes[0].csqtt_cfg.q, "mrtt");
check("[10] …to MRTT with devices the iPhone sentence speaks of no switch back; from 2.6 it does", b4.noteText.includes(IOS + ".") && b4.noteText.includes(BACK) && !/until you switch back/.test(b4.noteText) && b5.noteText.includes(IOS + " until you switch back."), [b4.noteText, b5.noteText]);
Store.recon = recon1;
Store.nodes[0].csqtt_cfg.s = { line: "2.1", stopped: true }; Store.stats.nnew.csqtt.push({ iface: "s", line: "2.1" });
const a2s = ask("s", Store.nodes[0].csqtt_cfg.s, "2.5");
check("[10] a stopped server: it moves now and starts on the new line when started — no promise of a check it never gets",
      a2s.asked && /The server is stopped/.test(a2s.body) && !/puts the server back/.test(a2s.body), a2s.body);
const recon0 = Store.recon; Store.recon = { ...(recon0 || {}), peers: [1, 2].map(() => ({ targets: [{ node: "nnew", iface: "s" }] })) };
const a2m = ask("s", Store.nodes[0].csqtt_cfg.s, "mrtt");
check("[10] …a stopped server with users, switched to MRTT, still names the apps for MRTT (the MRTT app, RawlineMobile, Rawline: 1.8.13) and a new link (review F7), and no sign-in (its 1.6+ app takes VK Teams with none)",
      a2m.asked && /The server is stopped/.test(a2m.body) && /needs an MRTT app \(the MRTT app or RawlineMobile on Android, Rawline on a computer\) and a new link\./.test(a2m.noteText)
      && !/sign|VK or MAX/.test(a2m.noteText), [a2m.body, a2m.noteText]);
const a2u = ask("s", Store.nodes[0].csqtt_cfg.s, "2.5");
check("[10] …switched to 2.5 with users, it says each device needs its app and nothing of iPhones losing access (that app speaks 2.5 since its build 486); to MRTT it still does",
      a2u.asked && /each needs an app for csqtt 2\.5 and a new link\./.test(a2u.noteText) && !/iPhone/.test(a2u.body + a2u.noteText) && /iPhone/.test(a2m.noteText), [a2u.noteText, a2m.noteText]);
Store.recon = { ...(recon0 || {}), peers: [1, 2].map(() => ({ targets: [{ node: "nnew", iface: "q" }] })) };
const a2r = ask("q", Store.nodes[0].csqtt_cfg.q, "mrtt");
check("[10] …a running one with users, switched to MRTT: each device needs an MRTT app and a new link (review F7)",
      a2r.asked && /needs an MRTT app \(the MRTT app or RawlineMobile on Android, Rawline on a computer\) and a new link\. If MRTT won't start/.test(a2r.body), a2r.body);
const a2d = ask("q", Store.nodes[0].csqtt_cfg.q, "2.1");
check("[10] …a running one between 2.5 and 2.1: an app for it and a new link — an old link names the other protocol (D9 review F4)",
      a2d.asked && /each needs an app for csqtt 2\.1 and a new link: the csqtt 2\.5 link does not connect to it\./.test(a2d.body), a2d.body);
Store.recon = { ...(recon0 || {}), peers: [1, 2].map(() => ({ targets: [{ node: "nnew", iface: "s" }] })) };
Store.nodes[0].csqtt_cfg.s = { line: "mrtt", stopped: true }; Store.stats.nnew.csqtt.find(c => c.iface === "s").line = "mrtt";
const a2f = ask("s", Store.nodes[0].csqtt_cfg.s, "2.5");
check("[10] …and switched away from MRTT, still says every device needs a new link",
      a2f.asked && /The server is stopped/.test(a2f.body) && /and a new link: the MRTT app cannot connect/.test(a2f.noteText), [a2f.body, a2f.noteText]);
Store.recon = recon0; Store.nodes[0].csqtt_cfg.s = { line: "2.1", stopped: true }; Store.stats.nnew.csqtt.find(c => c.iface === "s").line = "2.1";
Store.stats.nnew.csqtt[0].line = "2.1";   // q now runs 2.1, its record still holds a 2.5 rule
const a3 = ask("q", Store.nodes[0].csqtt_cfg.q, "2.1");
check("[10] back to the 2.1 that runs with a rule: asked to remove it, and confirming goes on to the caller's next step", a3.asked && a3.title === "Remove App routing?" && a3.went === 1, a3);

// [11] App routing exceptions (docs/CSQTT-APP-ROUTING-WHO-PLAN.md §5): what a row stores and what the save sends
const sel11 = { users: ["u1"], groups: [], peers: ["p2", "p3"] };
const e11 = TU.arxEntry(sel11, false, TU.arInit({}));
check("[11] \"No App routing\" stores null (the panel sends the server's \"no rule\" for it)", e11.app_routing === null, e11);
check("[11] the row names only the kinds it holds", JSON.stringify(e11.who) === '{"users":["u1"],"peers":["p2","p3"]}', e11.who);
const o11 = TU.arxEntry(sel11, true, { ...TU.arInit({}), domains: "ya.ru vk.com" });
check("[11] an own rule is stored as the form reads it", JSON.stringify(o11.app_routing) === JSON.stringify(TU.arBody({ ...TU.arInit({}), domains: "ya.ru vk.com" })), o11);
const s11 = TU.arxSend([{ ...e11, _id: "arx1" }, { ...o11, _id: "arx2" }]);
check("[11] the save sends the rows in order, without the sheet's keys", JSON.stringify(s11) === JSON.stringify([e11, o11]), s11);
check("[11] an own rule that sets nothing is no App routing (the panel stores it so; the row says so from the start)",
      TU.arxEntry(sel11, true, TU.arInit({})).app_routing === null);
check("[11] the save sends the rule and the list only on 2.5, and only when they changed (an untouched copy never goes back over a newer one)",
      sheet.includes("...(is25 && arDirty ? { app_routing: arBody(ar) } : {}), ...(is25 && axDirty ? { app_routing_except: arxSend(ax) } : {})")
      && sheet.includes("arDirty = arNow !== useOpened(arNow), axDirty = axNow !== useOpened(axNow)"));
check("[11] …and the draft is what the discard guard watches", sheet.includes("apps: (is25 && (arDirty || axDirty)) ||") && sheet.includes("dirtyRef.current = anyEdit;") && sheet.includes("dirtyRef=${dirtyRef}"));
Store.stats.nnew.csqtt[0].line = "2.5";   // q runs 2.5 again; its record holds a rule, and a switch to 2.1 asks
const a4 = ask("q", { line: "2.5" }, "2.1");
check("[11] the switch reads the sheet's draft: rule cleared and no exceptions → no App routing note", a4.title === "Switch to csqtt 2.1?" && !a4.note, a4);
const a5 = ask("q", { line: "2.5", app_routing_except: [e11] }, "2.1");
check("[11] …exceptions alone in the draft → the note says App routing is removed", a5.title === "Switch to csqtt 2.1?" && a5.note, a5);
check("[11] Rule settings hands the shared picker its search guard and its device column",
      RSRC.includes("<${WhoPicker} sel=${sel} setSel=${setSel} here=${here} onTyped=${typedOnly} cell=${e => html`<${WhoDevices} rep=${rep} e=${e} node=${node}/>`}"));
check("[11] back to 2.1 with exceptions only (no server rule): asked, they go",
      TU.csqttArDropAsk({ app_routing_except: [e11] }, "2.1") === true && TU.csqttArDropAsk({ app_routing_except: [] }, "2.1") === false);
check("[11] the exceptions sit in the App routing fold, under the server's rule",
      sheet.includes("<${AppRoutingFields} value=${ar} onChange=${setAr} tpl=${arTpl} why=${arWhy(node, iface, arTpl)}/>\n        <${ArExceptions} node=${node} iface=${iface} value=${ax} onChange=${setAx} tpl=${arTpl}/>"));

// [12] a csqtt take-over in flight — read from the source (the node page and the server's page have hooks)
const cm12 = NSRC.slice(NSRC.indexOf("const cmcard = (ifn, cc) =>"), NSRC.indexOf("const csqCard = c =>"));
check("[12] the pending csqtt card says adopting during a take-over, ahead of stopped/starting, unless its program downloads",
      /\$\{_cAdopting\.has\(ifn\) && fetchOf\(nrec, ifn\) === undefined \? html`<\$\{StatusTag\} cls="tg-busy" icon="clock" label=\$\{T\("tag\|adopting"\)\}[^\n]*\n\s*: cc\.stopped \?[^\n]*\n\s*: fetchOf\(nrec, ifn\) !== undefined \?[^\n]*\n\s*: html`<\$\{StatusTag\} cls="tg tg-pending" icon="clock" label="starting"/.test(cm12));
check("[12] …and is skipped while the foreign server's own card still shows the take-over (one card per server)",
      cm12.includes(".filter(([ifn]) => !csqttIfaces.some(c => c.iface === ifn) && !pending.includes(ifn)\n                             && !(_cAdopting.has(ifn) && (nrec.csqtt_candidates || []).some(c => c && c.iface === ifn)))"));
check("[12] …the set it reads is the panel's csqtt_adopting", NSRC.includes("const _cAdopting = new Set(nrec.csqtt_adopting || []);"));
check("[12] the server's page reads the csqtt take-over list (adopting wins over missing)",
      ISRC.includes("const adopting = ((isCsq ? nrec.csqtt_adopting : nrec.wdtt_adopting) || []).includes(iface);")
      && ISRC.includes("const awaiting = !adopting && !dlWait && !nrec.work && (!!w.await_restore || !!missing);"));
check("[12] …and a take-over's failed attempt is not \"never created\" with a live Remove", ISRC.includes("  const never = !adopting && !dlWait && !!missing && !!failErr"));
check("[12] a new server whose program its node downloads (1.8.14 card 17; a 1.8.13 node says it of MRTT alone, by MRTT_DL_BUSY): «downloading», never «never created» with a live Remove, nor «gone from the box»",
      ISRC.includes('const dl = cfg.stopped ? undefined : isCsq && (nrec.cmd_errors || {})[iface] === MRTT_DL_BUSY ? "" : fetchOf(nrec, iface);')
      && ISRC.includes("const dlWait = !adopting && !active && dl !== undefined;")
      && ISRC.includes("  const never = !adopting && !dlWait && !!missing") && ISRC.includes("  const awaiting = !adopting && !dlWait && !nrec.work && (")
      && ISRC.includes('${dl !== undefined ? html`<${FetchNote} f=${dl} fresh=${!active}/>`\n    : never ? '));
check("[12] …the node's words, the same constant (swg-noded MRTT_DL_BUSY = js/turn.js MRTT_DL_BUSY; tests/mrtt_upstream_node_selftest.py [1b] holds the two equal)",
      typeof TU.MRTT_DL_BUSY === "string" && TU.MRTT_DL_BUSY.startsWith("downloading MRTT from GitHub"));
check("[12] …it says why it failed and how it ends, in the take-over notice itself (the node's error, the 5-minute give-up)",
      /\$\{adopting && failErr[^\n]*\n\s*\? html`<div class="notice warn">[^\n]*\$\{!isCsq && missing [^\n]*\n\s*\? Trich\([^\n]*You do not need to stop it[^\n]*\n\s*: Trich\("The node couldn't take this server over yet: \*\{err\}\*[^\n]*\{ err: failErr \}\)\}<\/span><\/div>`\n\s*: adopting \? /.test(ISRC));

// [15] 1.8.14 mrtt-gone-release: a server the node could not start says so — its card and its page read «starting» for ever, with the
// node's reason nowhere on them
const nrE = { cmd_errors: { a: "bad params", b: TU.MRTT_DL_BUSY, c: TU.MRTT_GONE } };
check("[15] why a server does not start: the node's error as it wrote it, nothing without one, nothing while its node downloads MRTT",
      TU.startErr(nrE, "a") === "bad params" && TU.startErr(nrE, "z") === "" && TU.startErr({}, "a") === "" && TU.startErr(nrE, "b") === "", TU.startErr(nrE, "b"));
check("[15] …the card says «failed» with it, after stopped and before starting",
      /ccfg\.stopped \?[^\n]*\n\s*: startErr\(nrec, c\.iface\) \? html`<\$\{StatusTag\}[^\n]*T\("tag\|failed"\)\} msg=\$\{startErr\(nrec, c\.iface\)\}[^\n]*\n\s*: html`<span class="tg tg-busy">/.test(NSRC));
check("[15] …its second card, under Turn proxies, says it too", /: cstopped \?[^\n]*\n\s*: startErr\(nrec, c\.iface\) \? html`<\$\{StatusTag\}[^\n]*T\("tag\|failed"\)[^\n]*\n\s*: html`[^\n]*label="starting"/.test(TSRC));
check("[15] …and the page's header, not «starting» beside the reason", ISRC.includes(' : notStarted ? html`<span class="nstat down"><${Ic} i="warn"/> ${T("tag|failed")}</span>` : dlWait ? html`<span class="nstat stale">'));
check("[15] …and the server's page says it, for a server that is reported, not up and not stopped",
      ISRC.includes("const notStarted = !active && !stopped && !adopting && !never && (isCsq ? !awaiting : dlWait || !missing) ? startErr(nrec, iface)")
      && ISRC.includes('    ${notStarted ? html`<div class="notice warn">'));
{ const I18 = await import(pathToFileURL(path.join(ROOT, "js", "i18n.js")).href), RU = (await import(pathToFileURL(path.join(ROOT, "js", "lang", "ru.js")).href)).STR;
  check("[15] …the removed version's words are said in Russian", typeof RU[TU.MRTT_GONE] === "string" && /удалил/.test(RU[TU.MRTT_GONE]) && !!I18.T);
  check("[15] …through the catalog, not as the node's English", TSRC.includes("export const nodeErrText = e => e === MRTT_GONE ? T(" + JSON.stringify(TU.MRTT_GONE) + ") : e;")); }

// [13] MRTT is a csqtt FORK, not a version (operator 2026-11-25): it runs one fixed line; a line reads whole; the Fork field
// drives that line (MRTT → its line, leaving it → 2.5) and refuses MRTT on a node that cannot run it; the Version hides on
// MRTT; a recorded MRTT line stays MRTT; the saves carry the fork; every badge names the fork from the catalog
ST.Store.turnCatalog = { ...(ST.Store.turnCatalog || {}), servers: [{ id: "csqtt", label: "amurcanov", kind: "csqtt" },
  { id: "mrtt", label: "ttrroyy", product: "MRTT", kind: "csqtt", line: "mrtt" }] };
ST.Store.csqttLines = ["2.1", "2.5"];
ST.Store.panelSettings = { ...(ST.Store.panelSettings || {}), enabled_turn_forks: ["csqtt", "mrtt"] };
check("[13] a line reads whole — csqtt 2.5, MRTT (never \"csqtt MRTT\") — and short on a badge (2.5, MRTT)",
      TU.csqttLineName("2.5") === "csqtt 2.5" && TU.csqttLineName("mrtt") === "MRTT" && TU.csqttLineTag("2.5") === "2.5" && TU.csqttLineTag("mrtt") === "MRTT");
check("[13] the fork MRTT runs the line mrtt; amurcanov's csqtt has no fixed line",
      TU.csqttForkLine("mrtt") === "mrtt" && TU.csqttForkLine("csqtt") === "" && TU.csqttForkOfLine("mrtt") === "mrtt" && TU.csqttForkOfLine("2.5") === "csqtt");
// …and a device's card, its app list and its Alternatives take the apps of the fork whose line RUNS, as the user's page does
// (sub.js csqttRunFork): mid-switch, or after a switch the node undid, the row names the asked fork beside the running line (review F3)
const rf = [{ fork: "csqtt", line: "mrtt" }, { fork: "mrtt", line: "2.5" }, { fork: "mrtt" }, {}, { fork: "csqtt", line: "2.5" }].map(r => PU.csqttRunFork(r));
check("[13] a device card's csqtt fork is the running line's: csqtt asked over a running MRTT → mrtt, MRTT asked over a running 2.5 → csqtt; no line → the row's",
      JSON.stringify(rf) === '["mrtt","csqtt","mrtt","csqtt","csqtt"]', rf);
check("[13] …the card, its app list and its Alternatives all read it",
      PSRC.includes('const ca = cardApp(csqttRunFork(rb), rb.line || "", csqttGuarded(rb, bindWord(peer, t.node, t.iface)));   // the app the user') && PSRC.includes("return wdttClientIds(csqttRunFork(rb)).filter(")
      && PSRC.includes('const fork = cs ? csqttRunFork(rb) : (rb.fork || "amurcanov");'));
check("[13] a server recorded on MRTT's line reads MRTT, not 2.1 (the Version list has no mrtt); an unknown line is still 2.1",
      TU.csqttLineOf({ line: "mrtt" }) === "mrtt" && TU.csqttLineOf({ line: "9.9" }) === "2.1", [TU.csqttLineOf({ line: "mrtt" }), TU.csqttLineOf({ line: "9.9" })]);
const ddOf = vn => walk(vn, x => x.props && Array.isArray(x.props.options) && typeof x.props.onChange === "function" ? x.props : undefined)[0] || null;
Store.stats = { ...(Store.stats || {}), nmr: { csqtt_lines: ["2.1", "2.5", "mrtt"] }, nno: { csqtt_lines: ["2.1", "2.5"] } };
const got13 = [];
const dd1 = ddOf(TU.CsqttForkField({ node: "nmr", value: "2.5", onChange: v => got13.push(v) }));
const dd2 = ddOf(TU.CsqttForkField({ node: "nmr", value: "mrtt", onChange: v => got13.push(v) }));
if (dd1) dd1.onChange("mrtt"); if (dd2) dd2.onChange("csqtt");
check("[13] the Fork field: amurcanov's csqtt and MRTT; picking MRTT sets its line, leaving it lands on 2.5",
      !!dd1 && !!dd2 && JSON.stringify(dd1.options.map(o => o.value)) === '["csqtt","mrtt"]' && dd1.value === "csqtt" && dd2.value === "mrtt"
      && JSON.stringify(got13) === '["mrtt","2.5"]', [dd1 && dd1.options, got13]);
const dd3 = ddOf(TU.CsqttForkField({ node: "nno", value: "2.5", onChange: () => {} }));
check("[13] …on a node that cannot run MRTT, it is offered greyed, saying to update the node",
      !!dd3 && (dd3.options.find(o => o.value === "mrtt") || {}).disabled === true, dd3 && dd3.options);
check("[13] the Version hides on MRTT (a fork's line is no version); it shows on amurcanov's 2.5",
      TU.CsqttVersionField({ node: "nmr", value: "mrtt", onChange: () => {} }) === null && TU.CsqttVersionField({ node: "nmr", value: "2.5", onChange: () => {} }) !== null);
check("[13] both csqtt sheets and the create body send the fork with the line",
      TSRC.split("...(lineDirty ? { line, fork: csqttForkOfLine(line) } : {})").length === 2 && TSRC.includes("fork: csqttForkOfLine(line), line,"));   // csqtt-26: the create sheet names its line (never 2.1: the operator, 2026-12-15)
check("[13] the node page's badge and the csqtt card name the fork from the catalog (ttrroyy for MRTT), its line beside it",
      NSRC.includes('<${ServerForkTag} kind="csqtt" node=${name} iface=${c.iface}/>')
      && TSRC.includes('<span class="r">${(b => forkLabel(b.fork) + b.suffix)(forkBadge("csqtt", node, c.iface))}</span>') && !TSRC.includes("csqttLineAuthor"));
// mrtt-fork review F1 / F6 — read from the source (Settings and the adopt sheet have hooks)
check("[13] Settings' Update on a csqtt fork's row releases only that fork's servers' holds (MRTT's never a 2.1 server's)",
      SSRC.includes('for (const c of (snap.csqtt || [])) if (c && c.iface && (c.fork || "csqtt") === fid && !csqttOtherLine(c)) all.push('));
check("[13] a found MRTT server's adopt sheet says it can't be taken over, never \"a version this panel doesn't run\"",
      ISRC.includes('${csqttForkOfLine(c.line) !== "csqtt"   //') && ISRC.includes("This server runs {v1}, which can't be taken over: create one from the panel instead."));

// [14] 1.8.12 item 28
Store.csqttLines = ["2.1", "2.5"];
Store.stats = { ...(Store.stats || {}), nnew: { csqtt_lines: ["2.1", "2.5"] } };
const createVer = ISRC.match(/<\$\{CsqttVersionField\} node=\$\{node\} value=\$\{cline\} onChange=\$\{setCline\}( lines=\$\{\(Store\.csqttLines \|\| \[\]\)\.filter\(l => l !== CSQTT_DEFAULT_LINE\)\})?\/>/);
const createInit = /const \[cline, setCline\] = useState\(CSQTT_CREATE_LINE\);/.test(ISRC) ? TC.CSQTT_CREATE_LINE : TC.CSQTT_DEFAULT_LINE;
// the create sheet's field, rendered with what the sheet passes it (read from its source) and its untouched value
const f14 = TU.CsqttVersionField({ node: "nnew", value: createInit, onChange: () => {},
  ...(createVer && createVer[1] ? { lines: (Store.csqttLines || []).filter(l => l !== TC.CSQTT_DEFAULT_LINE) } : {}) });
check("[14] the create sheet passes its one version, so no Version field shows (the operator, 2026-12-16)", !!createVer && !!createVer[1] && f14 === null,
      [!!createVer, f14]);
check("[14] …nor in the turn-proxy create sheet, which passes the same",
      TSRC.includes("<${CsqttVersionField} node=${node} value=${line} onChange=${setLine} lines=${(Store.csqttLines || []).filter(l => l !== CSQTT_DEFAULT_LINE)}/>"));
check("[14] …the create line is 2.5, the read default still 2.1", TC.CSQTT_CREATE_LINE === "2.5" && TC.CSQTT_DEFAULT_LINE === "2.1", [TC.CSQTT_CREATE_LINE, TC.CSQTT_DEFAULT_LINE]);
const f14o = TU.CsqttVersionField({ node: "nold", value: createInit, onChange: () => {},
  ...(createVer && createVer[1] ? { lines: (Store.csqttLines || []).filter(l => l !== TC.CSQTT_DEFAULT_LINE) } : {}) });
check("[14] …on a node that can't run 2.5 neither (the save's refusal names it: /api/csqtt/set, node_too_old — csqtt26_selftest [2])", f14o === null, f14o);
const f14e = dropdown(TU.CsqttVersionField({ node: "nnew", value: "2.1", onChange: () => {} })) || { options: [] };
// 1.8.14: an existing server's window, the field rendered with what the window passes it (read from the source)
const pass15 = [["the server's window", sheet]].map(([w, s]) =>
  [w, /<\${CsqttVersionField} node=\${node} value=\${line} onChange=\${setLine}( lines=\${csqttEditLines\(node, iface\)})?\/>/.exec(s)]);
Store.nodes = [{ id: "n15", csqtt_cfg: { new: { line: "2.5" }, old: { line: "2.1" }, up: { line: "2.5" }, fail: { line: "2.5" }, back: { line: "2.1" }, quiet: { line: "2.5" }, mr: { line: "mrtt" } } }];
Store.stats.n15 = { csqtt_lines: ["2.1", "2.5", "mrtt"], csqtt: [{ iface: "new", line: "2.5" }, { iface: "old", line: "2.1" }, { iface: "up", line: "2.1" },
  { iface: "fail", line: "2.1", line_failed: { line: "2.5", why: "x" } }, { iface: "back", line: "2.5" }, { iface: "mr", line: "mrtt" }] };   // quiet: not reported
for (const [w, m] of pass15) {
  const at = (iface, value) => { const d = dropdown(TU.CsqttVersionField({ node: "n15", value, onChange: () => {}, ...(m && m[1] ? { lines: TU.csqttEditLines("n15", iface) } : {}) })); return d ? d.options.map(o => o.value).join() : ""; };
  const none = { new: at("new", "2.5"), quiet: at("quiet", "2.5"), mr: at("mr", "mrtt"), left: at("mr", "2.5") }, both = { old: at("old", "2.1"), moved: at("old", "2.5"), up: at("up", "2.5"), fail: at("fail", "2.5"), back: at("back", "2.1") };
  check("[14] " + w + ": no Version field on a server of 2.6, reported or not, nor on MRTT or leaving it", !!m && Object.values(none).every(x => x === ""), none);
  check("[14] " + w + ": 2.1 and 2.6 while the server runs 2.1 or is recorded on it, a move up running or failed too", !!m && Object.values(both).every(x => x === "2.1,2.5"), both);
}
check("[14] an existing 2.1 server's sheet still lists 2.1 and 2.5", JSON.stringify(f14e.options.map(o => o.value)) === '["2.1","2.5"]', f14e.options);
Store.panelSettings = {}; Store.describe = Store.describe || {};
Store.stats.nnew.interfaces = { awg0: { meta: { listen_port: 51820 } }, awg1: { meta: { listen_port: 51821 } } };
Store.stats.nnew.turn_proxies = [{ service: "vk-turn-proxy-cacggghp-57000", listen: "0.0.0.0:57000", connect: "127.0.0.1:51820" }];
const T14 = { csqtt: [{ node: "nnew", iface: "csqtt1", type: "csqtt" }], mrtt: [{ node: "nnew", iface: "csqtt9", type: "csqtt" }],
  wdtt: [{ node: "nnew", iface: "wdtt1", type: "wdtt" }], turn: [{ node: "nnew", iface: "awg0", type: "awg" }], plain: [{ node: "nnew", iface: "awg1", type: "awg" }] };
const want14 = Object.fromEntries(Object.entries(T14).map(([k, t]) => [k, PU.targetsWantVk(t)]));
const warn14 = Object.fromEntries(Object.entries(T14).map(([k, t]) => [k, PU.targetsWarnVk(t)]));
check("[14] the VK field shows for csqtt and MRTT devices as before (and for a turn proxy or WDTT; not for a plain interface)",
      JSON.stringify(want14) === '{"csqtt":true,"mrtt":true,"wdtt":true,"turn":true,"plain":false}', want14);
check("[14] …but warns only for a turn proxy or a WDTT server", JSON.stringify(warn14) === '{"csqtt":false,"mrtt":false,"wdtt":true,"turn":true,"plain":false}', warn14);
check("[14] …a csqtt device beside a turn-proxied one: it warns", PU.targetsWarnVk([...T14.csqtt, ...T14.turn]) === true);
Store.panelSettings = { turn_enabled: false };
check("[14] …turn proxies off panel-wide: a fronted interface no longer warns", PU.targetsWarnVk(T14.turn) === false && PU.targetsWarnVk(T14.wdtt) === true);
Store.panelSettings = {};
// the card's app follows the device's own word on binding: MCRF, the default here, can't be bound and won't import a link without a VK one
{ const real = {}; new Function("window", fs.readFileSync(path.join(ROOT, "turn-artifacts.js"), "utf8"))(real);   // what each app needs: the shipped file
  const W0 = globalThis.SWGTurn; globalThis.SWGTurn = real.SWGTurn;
  const C0 = Store.turnCatalog, G0 = Store.groupsByUser, srv = on => { Store.nodes = [{ id: "nw", csqtt_cfg: { c: { line: "2.5" } } }];
    Store.stats.nw = { csqtt_owner: 2, csqtt: [{ iface: "c", line: "2.5", version: "2.6.2", store: { bind_devices: on } }] }; };
  Store.groupsByUser = () => [];
  Store.turnCatalog = { ...C0, clients: { mcrf: { name: "MCRF", encoder: "wdttplus", csqtt_lines: ["2.5"], platforms: { android: { release: true } } },
    csqttapp: { name: "CSQTT", encoder: "csqtt", csqtt_lines: ["2.5"], csqtt_guarded: true, csqtt_word: true, platforms: { android: { release: true } } } },
    servers: [{ id: "csqtt", label: "amurcanov", kind: "csqtt", compat: { mcrf: "friendly", csqttapp: "native" } }] };
  Store.panelSettings = { turn_client_default: { "csqtt@2.5": { android: "mcrf" } } };
  const dev = w => ({ targets: [{ node: "nw", iface: "c", type: "csqtt" }], ...(w ? { csqtt_bind: w } : {}) }), at = on => { srv(on); return ["", "on", "off"].map(w => PU.peerWarnsVk(dev(w))); };
  const open14 = at(false), binds14 = at(true);
  check("[14] …and goes by the device's own word on binding where it has one, else by the server's", JSON.stringify([open14, binds14]) === "[[true,false,true],[false,false,true]]", [open14, binds14, TU.appEntries("csqtt", "2.5", "android", "")]);
  Store.turnCatalog = C0; Store.groupsByUser = G0; globalThis.SWGTurn = W0; Store.panelSettings = {}; }
// the three places that show the field pass the warning (components with hooks: read from the source the run loaded)
check("[14] every place that shows the VK field passes that warning (peerWarnsVk) for the same devices it shows the field for",
      PSRC.includes("${!hideVk && vkUser && targetsWantVk(peer.targets) ? html`<${VkLinkField} user=${vkUser} warn=${peerWarnsVk(peer)}/>` : null}")
      && PSRC.includes("${anyTurn ? html`<${VkLinkField} user=${user} warn=${peers.some(peerWarnsVk)}/>` : null}")
      && PSRC.includes("${showVk ? html`<${VkLinkField} user=${user} warn=${Store.peersOfUser(user.id).some(peerWarnsVk)}/>` : null}")
      && (PSRC.match(/<\$\{VkLinkField\} /g) || []).length === 3);

done(!!MODE, MODE || "");
