/* Self-test — a fork switch shows on the server's badge at once (1.8.13 item 14 — the operator, 2026-12-12: «make it
 * optimistic»; the mark inside the badge, a tap for its words: the operator's pick, 2026-12-15).
 *
 *  [1] forkBadge, WDTT: steady → what runs, no mark; switching → the SAVED fork, marked; failed (the node put it back) → what
 *      runs, marked; blocked (this node can't run the saved one) → what runs, marked; a server with no record (unclaimed) on
 *      another fork → what runs and never a mark; one the node does not report yet → the saved fork, no mark
 *  [2] forkBadge, csqtt: the fork from the shown LINE — «ttrroyy MRTT» at once, and never the node record's fork beside the
 *      running line («ttrroyy 2.1» half-way); failed / blocked → the running line; not reported → the saved line; the csqtt
 *      fork's name carries NO number (the operator, 2026-12-15 12:19 UTC: «just SanityProtocol»), MRTT keeps «MRTT»
 *  [3] the mark's words: a line (the tooltip, the sheet's title) and the edit sheet's own sentence — switching names what
 *      still runs, failed carries the node's reason, blocked says to update the node; a failover copy's WDTT failure says
 *      when it retries (it has no Restart)
 *  [4] the marked badge: an icon inside, the line as its title, tappable — its tap stays the badge's (the card around it is
 *      a link) and opens the words; an unmarked badge is the plain one, not clickable
 *  [5] every place reads it: the WDTT and csqtt cards (Nodes), the server page's header and its «Fork» field, the
 *      Turn-proxies rows' fork lines (read from the source: those screens have hooks)
 *
 * Run: node tests/spa_fork_badge_selftest.mjs     --perturb <showrun|norecord|notseen|csqnum|snapfork|tapleak|tapnone|noreason|nocopy|cardold|csqold|headold|fieldold|rowold>
 *        plants one regression, expects RED.
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {
  showrun: ["turn.js", "  const id = st === \"switching\" || !seen ? sw.want : sw.run;", "  const id = !seen ? sw.want : sw.run;"],
  norecord: ["turn.js", "  const st = !has ? \"\" : sw.switching ?", "  const st = sw.switching ?"],
  notseen: ["turn.js", "  const id = st === \"switching\" || !seen ? sw.want : sw.run;", "  const id = st === \"switching\" ? sw.want : sw.run;"],
  csqnum: ["turn.js", 'suffix: csqttFixedLines().includes(id) ? " " + csqttLineTag(id) : ""', 'suffix: " " + csqttLineTag(id)'],
  snapfork: ["turn.js", "  return csq ? { fork: csqttForkOfLine(id),",
             "  return csq ? { fork: (((Store.stats[node] || {}).csqtt || []).find(x => x && x.iface === iface) || {}).fork || csqttForkOfLine(id),"],
  tapleak: ["turn.js", "onClick=${e => { e.preventDefault(); e.stopPropagation(); if (onOpen) onOpen(); }}", "onClick=${e => { if (onOpen) onOpen(); }}"],
  tapnone: ["turn.js", "onClick=${e => { e.preventDefault(); e.stopPropagation(); if (onOpen) onOpen(); }}", "onClick=${e => { e.preventDefault(); e.stopPropagation(); }}"],
  noreason: ["turn.js", "  const why = b.st === \"failed\" ? (b.sw.failed.why || T(\"it did not start\")) : \"\";", "  const why = b.st === \"failed\" ? T(\"it did not start\") : \"\";"],
  nocopy: ["turn.js", "      : foRoWhy(node)\n      ? T(\"wdtt|Switching to {v1} failed on this copy", "      : false\n      ? T(\"wdtt|Switching to {v1} failed on this copy"],
  cardold: ["screen-nodes.js", "<${ServerForkTag} kind=\"wdtt\" node=${name} iface=${w.iface}/>", "<${ForkTag} fork=${w.fork || \"amurcanov\"}/>"],
  csqold: ["screen-nodes.js", "<${ServerForkTag} kind=\"csqtt\" node=${name} iface=${c.iface}/>", "<${ForkTag} fork=${c.fork || \"csqtt\"}/>"],
  headold: ["iface.js", "<span class=${\"iftype \" + (isCsq ? \"csqtt\" : \"wdtt\")}>${kindLabel}</span><${ServerForkTag} kind=${kind} node=${node} iface=${iface}/>",
            "<span class=${\"iftype \" + (isCsq ? \"csqtt\" : \"wdtt\")}>${kindLabel}</span><${ForkTag} fork=${w.fork}/>"],
  fieldold: ["iface.js", "<span class=\"ig-v\"><${ServerForkTag} kind=${kind} node=${node} iface=${iface}/></span>", "<span class=\"ig-v\"><${ForkTag} fork=${w.fork}/></span>"],
  rowold: ["turn.js", "<span class=\"r\">${forkLabel(forkBadge(\"wdtt\", node, w.iface).fork)}</span>", "<span class=\"r\">${forkLabel(w.fork || \"amurcanov\")}</span>"],
};
const SRC = {};
for (const f of ["turn.js", "screen-nodes.js", "iface.js"]) SRC[f] = fs.readFileSync(path.join(ROOT, "js", f), "utf8");
let TU, made = null;
try {
  if (MODE) {
    const [f, old, nu] = PLANTS[MODE];
    if (SRC[f].split(old).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
    SRC[f] = SRC[f].replace(old, nu);
  }
  let p = path.join(ROOT, "js", "turn.js");
  if (MODE && PLANTS[MODE][0] === "turn.js") { made = p = path.join(ROOT, "js", "__perturbed_fb_" + process.pid + "_turn.js"); fs.writeFileSync(p, SRC["turn.js"]); }
  TU = await import(pathToFileURL(p).href);
} finally { if (made) fs.rmSync(made, { force: true }); }
const { Store } = await import(pathToFileURL(path.join(ROOT, "js", "store.js")).href);

const srv = (id, kind, o = {}) => ({ id, kind, label: o.label || id, line: o.line || "", wdtt_versions: o.v || [] });
Store.turnCatalog = { servers: [srv("amurcanov", "wdtt", { v: ["1.2.4-3"] }), srv("ildarmaga", "wdtt", { v: ["1.5.0-4"] }),
  srv("wdttplus", "wdtt", { label: "Ivan4537", v: ["20-1"] }), srv("csqtt", "csqtt", { label: "amurcanov" }),
  srv("mrtt", "csqtt", { label: "ttrroyy", line: "mrtt" })] };
Store.csqttLines = ["2.1", "2.5"];
Store.nodes = [
  { id: "n1", wdtt_cfg: { w1: { fork: "amurcanov" }, w2: { fork: "wdttplus" }, w3: { fork: "wdttplus" }, w4: { fork: "ildarmaga" }, w6: { fork: "wdttplus" } },
    csqtt_cfg: { c1: { line: "2.1" }, c2: { line: "mrtt", fork: "mrtt" }, c3: { line: "2.1" }, c4: { line: "mrtt", fork: "mrtt" }, c6: { line: "2.5" },
                c7: { line: "mrtt", fork: "mrtt" } } },
  { id: "n2", csqtt_cfg: { c5: { line: "mrtt", fork: "mrtt" } } },
  { id: "nb", failover_of: "n1", wdtt_cfg: { w3: { fork: "wdttplus" } } }];
Store.stats = {
  n1: { wdtt_forks: ["amurcanov", "wdttplus"], csqtt_lines: ["2.1", "2.5", "mrtt"],
        wdtt: [{ iface: "w1", fork: "amurcanov" }, { iface: "w2", fork: "amurcanov" },
               { iface: "w3", fork: "amurcanov", fork_failed: { fork: "wdttplus", why: "the server exited within seconds of starting" } },
               { iface: "w4", fork: "amurcanov" }, { iface: "w5", fork: "wdttplus" }],
        csqtt: [{ iface: "c1", fork: "csqtt", line: "2.1" }, { iface: "c2", fork: "csqtt", line: "2.1" }, { iface: "c3", fork: "mrtt", line: "2.1" },
                { iface: "c4", fork: "csqtt", line: "2.1", line_failed: { line: "mrtt", why: "the server is running but never brought up its tunnel c4" } }] },
  n2: { csqtt_lines: ["2.1", "2.5"], csqtt: [{ iface: "c5", fork: "csqtt", line: "2.1" }] },
  nb: { wdtt_forks: ["amurcanov", "wdttplus"],
        wdtt: [{ iface: "w3", fork: "amurcanov", fork_failed: { fork: "wdttplus", why: "the server exited within seconds of starting" } }] },
};
Store.isMirror = id => id === "nb";
const B = (k, n, i) => { const b = TU.forkBadge(k, n, i); return [b.fork, b.suffix, b.st]; };
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);

// [1]
check("[1] WDTT steady: what runs, no mark", eq(B("wdtt", "n1", "w1"), ["amurcanov", "", ""]), B("wdtt", "n1", "w1"));
check("[1] switching: the SAVED fork at once, marked", eq(B("wdtt", "n1", "w2"), ["wdttplus", "", "switching"]), B("wdtt", "n1", "w2"));
check("[1] failed — the node put it back: what runs again, marked", eq(B("wdtt", "n1", "w3"), ["amurcanov", "", "failed"]), B("wdtt", "n1", "w3"));
check("[1] blocked — this node can't run the saved fork: what runs, marked", eq(B("wdtt", "n1", "w4"), ["amurcanov", "", "blocked"]), B("wdtt", "n1", "w4"));
check("[1] a server with no record (unclaimed) on another fork: what runs, never a mark", eq(B("wdtt", "n1", "w5"), ["wdttplus", "", ""]), B("wdtt", "n1", "w5"));
check("[1] not reported yet: the saved fork, no mark", eq(B("wdtt", "n1", "w6"), ["wdttplus", "", ""]), B("wdtt", "n1", "w6"));

// [2]
check("[2] csqtt steady on 2.1: the fork's name alone, no number (the operator, 2026-12-15: «just SanityProtocol»)", eq(B("csqtt", "n1", "c1"), ["csqtt", "", ""]), B("csqtt", "n1", "c1"));
check("[2] switching to MRTT: «ttrroyy MRTT» at once, marked", eq(B("csqtt", "n1", "c2"), ["mrtt", " MRTT", "switching"]), B("csqtt", "n1", "c2"));
check("[2] the fork follows the shown line, never the node record's fork beside the running line (no «ttrroyy 2.1»)",
      eq(B("csqtt", "n1", "c3"), ["csqtt", "", ""]), B("csqtt", "n1", "c3"));
check("[2] failed: the running line's fork, marked", eq(B("csqtt", "n1", "c4"), ["csqtt", "", "failed"]), B("csqtt", "n1", "c4"));
check("[2] blocked (a node that can't run MRTT): the running line's fork, marked", eq(B("csqtt", "n2", "c5"), ["csqtt", "", "blocked"]), B("csqtt", "n2", "c5"));
check("[2] not reported yet: the saved line's fork, no number", eq(B("csqtt", "n1", "c6"), ["csqtt", "", ""]), B("csqtt", "n1", "c6"));
check("[2] not reported yet, saved MRTT: «ttrroyy MRTT», never the default line it is not running yet", eq(B("csqtt", "n1", "c7"), ["mrtt", " MRTT", ""]), B("csqtt", "n1", "c7"));

// [3]
const W = (k, n, i) => TU.forkMarkWords(k, n, TU.forkBadge(k, n, i));
let w = W("wdtt", "n1", "w2");
check("[3] switching: the line names the saved fork, the sentence what still runs",
      w[0] === "Moving to Ivan4537 on the node's next sync" && w[1] === "The server runs amurcanov until the node moves it.", w);
w = W("wdtt", "n1", "w3");
check("[3] failed: the node's reason, where it is back, what to do",
      w[0] === "Switch to Ivan4537 failed" && w[1].includes("the server exited within seconds of starting") && w[1].includes("The server is back on amurcanov")
      && w[1].includes("Restart the service to try again"), w);
w = W("wdtt", "nb", "w3");
check("[3] …on a failover copy (no Restart there): when it tries again", w[1].includes("failed on this copy") && w[1].includes("when a new build is published")
      && w[1].includes("the server exited within seconds of starting"), w);
w = W("wdtt", "n1", "w4");
check("[3] blocked: update the node", w[0] === "This node can't run ildarmaga — update the node" && w[1].includes("so the server stays on amurcanov"), w);
w = W("csqtt", "n1", "c4");
check("[3] csqtt failed: its lines by name and the node's reason", w[0] === "Switch to MRTT failed" && w[1].includes("never brought up its tunnel c4")
      && w[1].includes("The server is back on csqtt 2.1"), w);
w = W("csqtt", "n1", "c2");
check("[3] csqtt switching: what still runs", w[1] === "The server runs csqtt 2.1 until the node moves it.", w);

// [4]
const sft = TU.ServerForkTag({ kind: "wdtt", node: "n1", iface: "w2" });
check("[4] a marked badge: a clock inside, its line as the title, a tap that opens the words",
      sft.type === TU.ForkTag && sft.props.mark === "clock" && sft.props.title === "Moving to Ivan4537 on the node's next sync" && typeof sft.props.onOpen === "function", sft.props);
check("[4] failed / blocked: a warning inside", TU.ServerForkTag({ kind: "csqtt", node: "n1", iface: "c4" }).props.mark === "warn"
      && TU.ServerForkTag({ kind: "wdtt", node: "n1", iface: "w4" }).props.mark === "warn");
const plain = TU.ServerForkTag({ kind: "wdtt", node: "n1", iface: "w1" });
check("[4] no mark: the plain badge", plain.type === TU.ForkTag && !plain.props.mark && !plain.props.onOpen, plain.props);
let opened = 0; const ev = { pd: 0, sp: 0, preventDefault() { this.pd++; }, stopPropagation() { this.sp++; } };
const span = TU.ForkTag({ fork: "wdttplus", mark: "clock", title: "x", onOpen: () => opened++ });
span.props.onClick(ev);
check("[4] the tap stays the badge's (not the card's link) and opens the words", opened === 1 && ev.pd === 1 && ev.sp === 1, { opened, ev });
check("[4] …it reads as tappable, the icon inside", /\btg-click\b/.test(span.props.class) && JSON.stringify(span.props.children).includes('"i":"clock"'), span.props);
const span0 = TU.ForkTag({ fork: "wdttplus" });
check("[4] an unmarked badge is not clickable", !span0.props.onClick && !/tg-click/.test(span0.props.class), span0.props);

// [5]
check("[5] the WDTT and csqtt cards on the Nodes screen read it",
      SRC["screen-nodes.js"].includes("<${ServerForkTag} kind=\"wdtt\" node=${name} iface=${w.iface}/>")
      && SRC["screen-nodes.js"].includes("<${ServerForkTag} kind=\"csqtt\" node=${name} iface=${c.iface}/>"));
check("[5] the server page's header and its «Fork» field read it",
      SRC["iface.js"].includes("${kindLabel}</span><${ServerForkTag} kind=${kind} node=${node} iface=${iface}/>")
      && SRC["iface.js"].includes("<span class=\"ig-v\"><${ServerForkTag} kind=${kind} node=${node} iface=${iface}/></span>"));
check("[5] the Turn-proxies rows' fork lines read it",
      SRC["turn.js"].includes("<span class=\"r\">${forkLabel(forkBadge(\"wdtt\", node, w.iface).fork)}</span>")
      && SRC["turn.js"].includes("<span class=\"r\">${(b => forkLabel(b.fork) + b.suffix)(forkBadge(\"csqtt\", node, c.iface))}</span>"));

done(MODE, MODE || "");
