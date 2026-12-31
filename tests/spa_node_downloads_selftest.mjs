// Self-test — a slow program download on the panel's screens (1.8.14 card 17; the words: the operator, 24 December 2026).
//   [1] the tag   «downloading» while it comes, «download failed» with why; both in Russian as the operator chose them, no «программа»
//   [2] cards     WDTT, csqtt and a new proxy carry it: a server that runs is not dimmed, a stopped one says stopped, a deleted one deleting
//   [3] sheet     «Server updates»: a server whose program still downloads is not «updated»; a version undone there still says so
//   [4] pages     the server's page and the node's cards ask the same field, before «not reported», «failed» and «starting»
//   [5] Start     pressed on a server whose program is on its way: never «timed out»
// Run: node tests/spa_node_downloads_selftest.mjs   (--perturb NAME: that defect planted → its check goes RED)
import fs from "node:fs"; import path from "node:path"; import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";
const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  twodots: ["turn.js", '  f = f && f.replace(/[.\\s]+$/, "");', ""],
  forkbeside: ["screen-nodes.js", '${cdl === undefined ? html`<${ServerForkTag} kind="csqtt"', '${true ? html`<${ServerForkTag} kind="csqtt"'],
  failgone: ["turn.js", 'label=${T("tag|download failed")} msg=${f}', 'label=${T("tag|download failed")}'],
  newold: ["turn.js", "  : fresh ? T(\"The node is downloading this server.", "  : !fresh ? T(\"The node is downloading this server."],
  wdtt: ["turn.js", "  const dl = wstopped ? undefined : fetchOf(nrec, w.iface);", "  const dl = undefined;"],
  csqtt: ["turn.js", "  const dl = cstopped ? undefined : fetchOf(nrec, c.iface);", "  const dl = undefined;"],
  wstop: ["turn.js", "  const dl = wstopped ? undefined : fetchOf(nrec, w.iface);", "  const dl = fetchOf(nrec, w.iface);"],
  sheet: ["turn.js", "const dl = dlOf(r); if (dl !== undefined && !failedOf(r))", "const dl = dlOf(r); if (false)"],
  undone: ["turn.js", "const dl = dlOf(r); if (dl !== undefined && !failedOf(r))", "const dl = dlOf(r); if (dl !== undefined)"],
  oldnode: ["turn.js", "((nrec || {}).fetch || {})[key];", "((nrec || {}).fetch || {})[key] || \"\";"],
  cardtake: ["screen-nodes.js", "${taking && fetchOf(nrec, c.iface) !== undefined ? html`", "${false ? html`"],
  rowtake: ["screen-nodes.js", "${_cAdopting.has(ifn) && fetchOf(nrec, ifn) === undefined ? html`", "${_cAdopting.has(ifn) ? html`"],
  timedout: ["ui.js", 'if ((notup || !_wSnap) && op.verb !== "stop" && (nrec.fetch || {})[iface] !== undefined)', "if (false)"],
  timedfail: ["ui.js", "(nrec.fetch || {})[iface] !== undefined) { delete", '(nrec.fetch || {})[iface] === "") { delete'],
  opruns: ["ui.js", "if ((notup || !_wSnap) && op.verb", "if (op.verb"],
  ownhid: ["turn.js", "    : own && fresh ? html`", "    : false ? html`"],
  ownruns: ["turn.js", "    : own && fresh ? html`", "    : own ? html`"],
  ownnone: ["turn.js", " own=${startErr(nrec, c.iface)}/>`", "/>`"],
  undoneline: ["turn.js", "  const dl = cstopped ? undefined : fetchOf(nrec, c.iface);", "  const dl = cstopped ? undefined : fetchOf(nrec, c.iface); if (dl !== undefined) sw.failed = null;"],
  comingtarget: ["sheets-crud.js", "...(coming.includes(iface) ? { coming: true } : {})", ""],
  wforkbeside: ["screen-nodes.js", ": html`<${ForkTag} fork=${fork}/><${StatusTag}", ": html`<${StatusTag}"],
  heldwhy: ["iface.js", "(isCsq ? !awaiting : dlWait || !missing)", "isCsq && !awaiting"],
  comingrow: ["sheets-crud.js", "all.filter(t => !t.coming || (initial", "all.filter(t => !t.coming || ([]"],
  comingseen: ["sheets-crud.js", "if (all.some(t => t.coming && ", "if (all.some(t => false && "],
  comingadd: ["iface.js", 'disabled=${blocked || adopting} title=', 'disabled=${blocked} title='],
  wcardfail: ["screen-nodes.js", ": startErr(nrec, w.iface) ? html`<${StatusTag}", ": false ? html`<${StatusTag}"],
  wturnfail: ["turn.js", ": startErr(nrec, w.iface) ? html`<${StatusTag}", ": false ? html`<${StatusTag}"],
};
const SRC = f => { let s = fs.readFileSync(path.join(ROOT, "js", f), "utf8");
  if (MODE && PLANTS[MODE][0] === f) { if (s.split(PLANTS[MODE][1]).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
    s = s.replace(PLANTS[MODE][1], () => PLANTS[MODE][2]); } return s; };
let made = null, TU, UI, SC;
try {
  if (MODE) { made = path.join(ROOT, "js", "__perturbed_" + process.pid + "_" + PLANTS[MODE][0]); fs.writeFileSync(made, SRC(PLANTS[MODE][0])); }
  const at = f => pathToFileURL(MODE && PLANTS[MODE][0] === f ? made : path.join(ROOT, "js", f)).href;
  TU = await import(at("turn.js")); UI = await import(at("ui.js")); SC = await import(at("sheets-crud.js"));
} finally { if (made) fs.rmSync(made, { force: true }); }
const UI0 = await import(pathToFileURL(path.join(ROOT, "js", "ui.js")).href);
const { Store } = await import(pathToFileURL(path.join(ROOT, "js", "store.js")).href);
const RU = (await import(pathToFileURL(path.join(ROOT, "js", "lang", "ru.js")).href)).STR;
const { options } = await import("preact");
const render = (C, props) => { if (options.__r) options.__r({ __c: { setState() {}, props } }); return C(props); };
// a card's tags: what each StatusTag / FetchTag in it says
const tags = v => { const out = []; const w = x => { if (!x || typeof x !== "object") return; if (Array.isArray(x)) return x.forEach(w); if (!x.props) return;
  if (x.type === TU.FetchTag) return w(TU.FetchTag(x.props));
  if (x.type === UI0.StatusTag) { out.push({ label: x.props.label, msg: x.props.msg, title: x.props.title }); return; }
  if (typeof x.props.class === "string" && /\btg-off\b/.test(x.props.class)) out.push({ label: "off" });
  w(x.props.children); }; w(v); return out; };
const labels = v => tags(v).map(t => t.label);

// [1]
const NEW = "The node is downloading the new version. Until then the server runs the old one and clients stay connected.",
  FIRST = "The node is downloading this server. It starts by itself when the download is done.";
let t = tags(TU.FetchTag({ f: "", fresh: false }))[0] || {};
check("[1] a server that runs: «downloading», it runs the old one until then", t.label === "downloading" && t.title === NEW && !t.msg, t);
t = tags(TU.FetchTag({ f: "", fresh: true }))[0] || {};
check("[1] a new one starts by itself", t.label === "downloading" && t.title === FIRST, t);
t = tags(TU.FetchTag({ f: "curl: (28) timed out" }))[0] || {};
check("[1] a failed one: «download failed», with the node's reason", t.label === "download failed" && t.msg === "curl: (28) timed out", t);
const said = v => { if (typeof v === "string") return v; if (Array.isArray(v)) return v.map(said).join(""); return v && v.props ? said(v.props.children) : ""; };
t = said(TU.FetchNote({ f: "set SWG_TURN_MIRROR to a proxy you trust." }));
check("[1] …on the server's page the reason ends with one full stop", t.includes("a proxy you trust") && !t.includes(".."), t);
check("[1] nothing on its way: no tag", TU.FetchTag({ f: undefined }) === null);
check("[1] the operator's words", RU["tag|downloading"] === "скачивается" && RU["tag|download failed"] === "не скачалось"
  && RU[NEW] === "Нода скачивает новую версию. До тех пор сервер работает на прежней, клиенты остаются на связи."
  && RU[FIRST] === "Нода скачивает этот сервер. Он запустится сам, когда скачивание закончится.", [RU[NEW], RU[FIRST]]);
check("[1] …no «программа» in any of them", [NEW, FIRST, "The node could not download the new version: *{err}*. It tries again every 5 minutes.",
  "The node could not download this server: *{err}*. It tries again every 5 minutes.", "The node is downloading this proxy. It starts by itself when the download is done."]
  .every(k => typeof RU[k] === "string" && !/программ/i.test(RU[k])));

// [2]
Store.turnCatalog = { servers: [{ id: "amurcanov", label: "amurcanov", kind: "wdtt" }, { id: "csqtt", label: "SanityProtocol", kind: "csqtt" }] };
Store.recon = Object.assign(Store.recon || {}, { peers: [] });
const N1 = { id: "n1", name: "n1", wdtt_cfg: { w1: { fork: "amurcanov" }, w2: { fork: "amurcanov", stopped: true } }, csqtt_cfg: { c1: { line: "2.5" } }, fetch: { w1: "", w2: "", c1: "" }, cmd_errors: {} };
Store.nodes = [N1]; Store.stats = { n1: { generated_at: Math.floor(Date.now() / 1000), wdtt_forks: ["amurcanov"], csqtt_lines: ["2.1", "2.5"],
  wdtt: [{ iface: "w1", fork: "amurcanov", active: "active" }, { iface: "w2", fork: "amurcanov", active: "inactive" }], csqtt: [{ iface: "c1", line: "2.5", active: "active", version: "2.5.3" }] } };
const W = i => render(TU.WdttCard, { node: "n1", w: Store.stats.n1.wdtt[i] }), C = () => render(TU.CsqttCard, { node: "n1", c: Store.stats.n1.csqtt[0] });
check("[2] a WDTT server that runs: «downloading», not dimmed", labels(W(0)).includes("downloading") && !/\bdown\b/.test(W(0).props.class), [labels(W(0)), W(0).props.class]);
check("[2] a stopped one says stopped", !labels(W(1)).includes("downloading") && labels(W(1)).includes("off"), labels(W(1)));
check("[2] a csqtt server the same", labels(C()).includes("downloading") && !/\bdown\b/.test(C().props.class), [labels(C()), C().props.class]);
N1.fetch.c1 = "no route"; N1.cmd_errors.c1 = "couldn't fetch the csqtt binary";
check("[2] …and «download failed» when it failed, never «failed»", labels(C()).includes("download failed") && !labels(C()).includes("failed"), labels(C()));
N1.cmd_errors.c1 = "address already in use"; Store.stats.n1.csqtt[0].active = "inactive";
t = tags(C()).filter(x => /fail/.test(x.label));
check("[2] one that is down for a reason of its own says that, once, whatever its download does", t.length === 1 && t[0].label === "failed" && t[0].msg === "address already in use", t);
Store.stats.n1.csqtt[0].active = "active";
{ const row = Store.stats.n1.csqtt[0], want = TU.csqttSwitchState("n1", "c1").want; row.line_failed = { line: want, why: "undone there" };
  check("[2] a switch that was undone is said before a download", labels(C())[0] !== "download failed" && !labels(C()).includes("download failed"), [want, tags(C())]);
  delete row.line_failed; }
Store.ifaceGone["n1|w1"] = { at: Date.now() };
check("[2] one being deleted says deleting", labels(W(0)).includes("deleting") && !labels(W(0)).includes("downloading"), labels(W(0)));
delete Store.ifaceGone["n1|w1"];
{ const f = N1.fetch; delete N1.fetch; const row = Store.stats.n1.csqtt[0], line = row.line; row.active = "inactive"; row.line = TU.csqttSwitchState("n1", "c1").want; N1.cmd_errors = { c1: "couldn't fetch the csqtt binary" };
  check("[2] a 1.8.13 node sends no such field: its servers read as before, «failed» with the node's own words, never «downloading»",
    labels(C()).includes("failed") && ![...labels(C()), ...labels(W(0))].some(x => /^download/.test(x)), [labels(C()), labels(W(0))]);
  N1.fetch = f; row.active = "active"; row.line = line; N1.cmd_errors = {}; }
const TS = SRC("turn.js");
check("[2] a new proxy's card, the one just added and the one asked for, reads the same field",
  TS.split("<${FetchTag} f=${fetchOf(nrec, svc)} turn=${true}/>").length === 2 && TS.split("<${FetchTag} f=${fetchOf(nrec, s)} turn=${true}/>").length === 2);

// [3]
N1.fetch = { w1: "" }; N1.cmd_errors = {};
Store.turnUpdates = [{ fork: "amurcanov", kind: "wdtt", node: "n1", installed: "1.4.1", latest: "1.4.2", ids: ["w1"] },
  { fork: "csqtt", kind: "csqtt", node: "n1", installed: "2.5.2", latest: "2.5.3", ids: ["c1"], line: "2.5" }];
let sh = tags(render(TU.TurnUpdateSheet, {}).props.children).map(x => x.label);
check("[3] the row whose program downloads says so, the other does not", sh.filter(x => x === "downloading").length === 1, sh);
N1.fetch = { c1: "" }; Store.stats.n1.csqtt[0].ver_failed = { ver: "2.5.3", why: "x" };
sh = tags(render(TU.TurnUpdateSheet, {}).props.children).map(x => x.label);
check("[3] a version undone there still says that", !sh.includes("downloading"), sh);
delete Store.stats.n1.csqtt[0].ver_failed;

// [4]
const IS = SRC("iface.js"), NS = SRC("screen-nodes.js");
check("[4] the server's page says it for a new server, one that runs, and a take-over", IS.includes('${dl !== undefined ? html`<${FetchNote} f=${dl} fresh=${!active}/>`\n    : never ?'));
check("[4] …beside the server's own error, never in its place; a WDTT server that is reported and not up says its error, one that waits for Restore too",
  IS.includes("(isCsq ? !awaiting : dlWait || !missing) ? startErr(nrec, iface)") && IS.indexOf("    ${notStarted ? html`") < IS.indexOf("    ${dl !== undefined ? html`<${FetchNote}") && IS.indexOf("    ${notStarted ? html`") > 0);
const before = (s, a, b) => s.includes(a) && s.indexOf(b, s.indexOf(a)) > s.indexOf(a);
check("[4] a new WDTT server the node does not report yet is no «not reported» card", before(NS, "if (dl !== undefined) return html", "const nerr = (nrec.cmd_errors || {})[ifn]"));
check("[4] both server cards ask it before «running», «failed» and «starting»", before(NS, ": wdl !== undefined ? html`<${FetchTag} f=${wdl}", ": wcfg.stopped ?")
  && before(NS, ": cdl !== undefined ? html`<${FetchTag} f=${cdl}", ": startErr(nrec, c.iface)")
  && NS.includes("const wdl = wcfg.stopped || wwork ? undefined : fetchOf(nrec, w.iface);") && NS.includes("const cdl = ccfg.stopped || cwork ? undefined : fetchOf(nrec, c.iface);"));
check("[4] …and leave the fork's tag out beside it: with both, the server's name has no room", NS.includes('${wdl === undefined ? html`<${ServerForkTag} kind="wdtt"')
  && NS.includes('${cdl === undefined ? html`<${ServerForkTag} kind="csqtt"') && !/<\$\{ForkTag\}[^\n]*<\$\{FetchTag\}/.test(NS));

check("[4] …a WDTT server being taken over: its card keeps the fork's tag while nothing downloads", before(NS, "const wacard = ", ': html`<${ForkTag} fork=${fork}/><${StatusTag} cls="tg-busy" icon="clock" label=${T("tag|adopting")}'));
const nodes0 = Store.nodes; Store.nodes = [{ id: "n1", wdtt_cfg: { w1: {}, w2: {} }, csqtt_cfg: { c1: {}, c2: {} }, wdtt_adopting: ["w1"], csqtt_adopting: ["c1"] }];
const at4 = SC.allTargets().filter(t => t.node === "n1"), names = l => l.map(t => t.iface).join(); Store.nodes = nodes0;
check("[4] a server still being taken over is not offered for a device: given up, it would leave the device on that name", names(SC.offeredTargets(at4)) === "w2,c2", at4);
check("[4] …a device that is on it already keeps its row, never «missing»", names(SC.offeredTargets(at4, [{ node: "n1", iface: "w1" }])) === "w1,w2,c2", at4);
const CR = SRC("sheets-crud.js");
check("[4] …it is not picked unseen from the devices' filter, and its page's «Add device» waits as its other controls do",
  before(CR, "if (prefill && prefill.node && prefill.iface) {", "if (all.some(t => t.coming && t.node === prefill.node && t.iface === prefill.iface)) return;")
  && IS.includes('disabled=${blocked || adopting} title=${adopting ? T("The node applies the take-over on its next sync") : blocked ? offWhy : ""}'));
check("[4] a WDTT server that could not start: both its cards say «failed» with why, after stopped and before starting", before(NS, ": wcfg.stopped ?", ": startErr(nrec, w.iface) ? html`<${StatusTag}")
  && before(NS, ": startErr(nrec, w.iface) ? html`<${StatusTag}", ': html`<span class="tg tg-busy"><${Ic} i="clock"/>${T("tag|starting")}')
  && before(SRC("turn.js"), ': wstopped ? html`<span class="tg-off"', ": startErr(nrec, w.iface) ? html`<${StatusTag}"));
check("[4] a csqtt server being taken over: its card says «downloading», or why it failed, not only «adopting»",
  before(NS, '${taking && fetchOf(nrec, c.iface) !== undefined ? html`<${FetchTag} f=${fetchOf(nrec, c.iface)} fresh=${true} own=${startErr(nrec, c.iface)}/>`', ": taking")
  && before(NS, "${_cAdopting.has(ifn) && fetchOf(nrec, ifn) === undefined ? html`", ": fetchOf(nrec, ifn) !== undefined ? html`<${FetchTag}"));

// [5]
N1.fetch = { c1: "" }; Store.stats.n1.csqtt[0].active = "inactive";
Store.ifaceOp["n1|c1"] = { phase: "busy", verb: "start", started: Date.now() - 70000 };
UI.trackIfaceOps();
check("[5] Start on a server whose program is on its way ends without «timed out»", !Store.ifaceOp["n1|c1"], Store.ifaceOp["n1|c1"]);
const pressed = (verb, f, active) => { N1.fetch = { c1: f }; Store.stats.n1.csqtt[0].active = active; Store.ifaceOp["n1|c1"] = { phase: "busy", verb, started: Date.now() - 1000 }; UI.trackIfaceOps();
  const op = Store.ifaceOp["n1|c1"]; delete Store.ifaceOp["n1|c1"]; return op; };
check("[5] …nor on one whose download failed: the card says that at once", !pressed("start", "no route", "inactive") && !pressed("restart", "no route", "inactive"));
check("[5] …a server that runs keeps its Restart's own word", !!pressed("restart", "", "active"));
done(MODE, MODE || "");