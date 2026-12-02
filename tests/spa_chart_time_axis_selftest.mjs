/* Self-test: a history chart's x axis is linear in TIME — an outage is a gap, never spliced out (card 16c, 2026-12-02).
 *
 * A user's report: the panel's own server was cut off for four hours (the nodes went on working), and on a node's week
 * chart the line ran straight on from 21:00 to 01:00 — the axis was not linear. Every history chart placed its points index
 * after index, right-pinned (js/charts.js MiniArea / ThroughputChart / TrendArea), while the server drops a missed bucket:
 * an outage vanished on every window, and on the day chart its 48 missing slots piled up as blank space at the LEFT.
 * xMap() now places each point by its time over the window ending at the newest point and breaks the line at a hole.
 *   [1] a day series of 5-min buckets with a 4-hour hole: two runs, the hole's width on the axis = 4 h of the 24 h window
 *   [2] a contiguous series: one run, even spacing (step / window), the newest point at the right edge
 *   [3] a custom window (no named range): the window is cap × the series' step
 *   [4] "live" (one sample per sync) and a series without times keep the right-pinned index slots of `cap`
 *   [5] linePath / areaPath draw a subpath per run (the line breaks; the area closes down to the floor per run)
 *   [6] hover: at(px) is the nearest plotted point, and never one left of the axis
 *
 * Run: node tests/spa_chart_time_axis_selftest.mjs                 (0 = pass)
 *      node tests/spa_chart_time_axis_selftest.mjs --plant <name>  exits 0 only if a check went red. plants: index nobreak
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, FAILS } from "./spa_env.mjs";

const PLANT = process.argv.includes("--plant") ? process.argv[process.argv.indexOf("--plant") + 1] : "";
const PLANTS = {   // name: [file, anchor, replacement]
  index: ["charts.js", `if (range !== "live" && n > 1 && t.length === n && t.every(Number.isFinite)) {`, `if (false) {`],
  nobreak: ["charts.js", `if (i === n || d[i - 1] > 2 * step) {`, `if (i === n) {`],
};
const written = [];
function load(file) {   // a planted module is a sibling copy in js/ (relative imports keep working) — removed at the end
  const p = PLANTS[PLANT];
  if (!p || p[0] !== file) return import(pathToFileURL(path.join(ROOT, "js", file)).href);
  const src = fs.readFileSync(path.join(ROOT, "js", file), "utf8");
  if (src.split(p[1]).length !== 2) { console.log("PLANT ANCHOR MISSING — this run would FALSE-PASS: " + p[1]); process.exit(1); }
  const out = path.join(ROOT, "js", ".plant_" + file.replace(/\.js$/, ".mjs"));
  fs.writeFileSync(out, src.replace(p[1], p[2]));
  written.push(out);
  return import(pathToFileURL(out).href);
}

const near = (a, b, e = 0.01) => Math.abs(a - b) <= e;
try {
  const C = await load("charts.js");
  const W = 100, STEP = 300, DAY = 86400, T0 = 1764633600;   // 5-min buckets; any epoch

  console.log("[1] a day series with a 4-hour hole");
  const t1 = []; for (let s = T0; s < T0 + DAY - 4 * 3600; s += STEP) { if (s >= T0 + 10 * 3600 && s < T0 + 14 * 3600) continue; t1.push(s); }
  const X1 = C.xMap(t1, t1.length, W, "day", C.RANGE_CAP.day);
  const k = t1.findIndex(s => s >= T0 + 14 * 3600);   // the first point after the hole
  check("two runs, broken at the hole", X1.runs.length === 2 && X1.runs[0][1] === k - 1 && X1.runs[1][0] === k, JSON.stringify(X1.runs));
  check("the hole spans its 4 h on the axis (≈ 16.7 of 100, plus one step)", near(X1.x(k) - X1.x(k - 1), (4 * 3600 + STEP) / DAY * W), X1.x(k) - X1.x(k - 1));
  check("the newest point sits at the right edge", near(X1.x(t1.length - 1), W), X1.x(t1.length - 1));

  console.log("\n[2] a contiguous series");
  const t2 = []; for (let s = T0; s < T0 + 6 * 3600; s += STEP) t2.push(s);
  const X2 = C.xMap(t2, t2.length, W, "day", C.RANGE_CAP.day);
  check("one run", X2.runs.length === 1, JSON.stringify(X2.runs));
  check("even spacing = step / window", t2.every((_, i) => !i || near(X2.x(i) - X2.x(i - 1), STEP / DAY * W)), "");
  check("6 h of data covers the right quarter of the day", near(X2.x(t2.length - 1) - X2.x(0), (6 * 3600 - STEP) / DAY * W), X2.x(t2.length - 1) - X2.x(0));

  console.log("\n[3] a custom window");
  const X3 = C.xMap(t2, t2.length, W, "custom:20261201-20261202", 576);   // 2 days of 5-min slots
  check("the window is cap × step (2 days)", near(X3.x(1) - X3.x(0), STEP / (576 * STEP) * W), X3.x(1) - X3.x(0));

  console.log("\n[4] live and a series without times keep the index slots");
  const X4 = C.xMap(t1, t1.length, W, "live", 200), X5 = C.xMap([], 10, W, "day", 300);
  check("live: right-pinned slots of cap, one run", near(X4.x(t1.length - 1), W) && near(X4.x(t1.length - 2), W - W / 199) && X4.runs.length === 1, X4.x(t1.length - 2));
  check("no times: right-pinned slots of cap", near(X5.x(9), W) && near(X5.x(8), W - W / 299), X5.x(8));

  console.log("\n[5] the paths");
  const y = () => 10, lp = C.linePath(X1, y), ap = C.areaPath(X1, y, 40);
  check("the line is one subpath per run", (lp.match(/M/g) || []).length === 2, lp.slice(0, 80));
  check("the area closes each run down to the floor", (ap.match(/Z/g) || []).length === 2 && (ap.match(/,40/g) || []).length === 4, ap.slice(0, 80));

  console.log("\n[6] hover");
  check("at() finds the nearest plotted point", X1.at(X1.x(k) + 0.01) === k && X1.at(X1.x(k - 1) - 0.01) === k - 1, "");
  const t6 = t2.map(s => s - 2 * DAY).concat(t2);   // points older than the window sit left of the axis
  const X6 = C.xMap(t6, t6.length, W, "day", 300);
  check("…never a point left of the axis", X6.at(0) >= t2.length && X6.x(X6.at(0)) >= 0, X6.at(0));
} finally {
  for (const f of written) try { fs.unlinkSync(f); } catch (_) { /* gone */ }
}

console.log("");
if (PLANT) {
  console.log("PLANT " + PLANT + ": " + (FAILS.length ? "CAUGHT — " + FAILS.join(" · ") : "NOT CAUGHT (every check passed with the defect in)"));
  process.exit(FAILS.length ? 0 : 1);
}
console.log(FAILS.length ? "FAIL: " + FAILS.join(", ") : "ALL PASS");
process.exit(FAILS.length ? 1 : 0);
