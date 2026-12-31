/* Self-test: the line that says a server should be restarted (1.8.14 card 20), the browser's side.
 *
 *  [1] words     each reason has its sentence, in English and in Russian; the server is named before the command; what goes away for a
 *                minute is said as it is: connections, the panel too, or only the panel
 *  [2] level     a warning only when something does not work without the restart
 *  [3] first     no advice while one of the panel's own services would not start again, or while there is no reading of them
 *  [4] places    a server's page, never beside the work's own line; the Overview; the AmneziaWG window gives the command
 *
 * Run: node tests/spa_restart_notice_selftest.mjs      --perturb <x> → RED:
 *     english unnamed samedrop withnode allwarn unsure held beside overview empty window
 */
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : null;
const PLANTS = {   // name: [file, anchor, replacement]
  english: ["js/lang/ru.js", '  "System updates take effect after a restart.": "Обновления системы заработают после перезагрузки.",\n', ""],
  unnamed: ["js/ui.js", 'name ? T("On the server {v1}, run:", { v1: name }) :', "false ? null :"],
  samedrop: ["js/ui.js", ': !name || local ? T("Connections through this server and the panel', ': !name ? T("Connections through this server and the panel'],
  withnode: ["js/ui.js", 'const drop = !name && !r.node ?', 'const drop = !name ?'],
  allwarn: ["js/ui.js", '"rst" + (r.down ? " warn" : "")', '"rst warn"'],
  unsure: ["js/views.js", 'serviceIssues().some(i => i.kind === "disabled");', "false;"],
  held: ["js/views.js", "export const bootUnsure = () => Store.servicesHeld ||", "export const bootUnsure = () =>"],
  beside: ["js/screen-nodes.js", ': nrec.reboot && !(nrec.local && bootUnsure()) ?', ': nrec.reboot ?'],
  overview: ["js/screen-overview.js", "Store.hostReboot && !bootUnsure() ?", "Store.hostReboot ?"],
  empty: ["js/screen-overview.js", '<div class="screen">${rst}<div class="nonodes">', '<div class="screen"><div class="nonodes">'],
  window: ["js/screen-overview.js", "<code>sudo reboot</code>", "<code>uname -r</code>"],
};
if (MODE && !PLANTS[MODE]) { console.log("unknown perturbation " + MODE); process.exit(2); }
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "restart-notice-"));
process.on("exit", () => fs.rmSync(dir, { recursive: true, force: true }));
for (const f of ["js", "reconcile.js", "vendor"]) fs.cpSync(path.join(ROOT, f), path.join(dir, f), { recursive: true });
for (const [n, [f, a]] of Object.entries(PLANTS)) if (fs.readFileSync(path.join(ROOT, f), "utf8").split(a).length !== 2) { console.log("PLANT ANCHOR MISSING: " + n); process.exit(1); }
if (MODE) { const [f, a, b] = PLANTS[MODE], p = path.join(dir, f); fs.writeFileSync(p, fs.readFileSync(p, "utf8").replace(a, () => b)); }
let LANG = "ru";
globalThis.localStorage = { getItem: k => (k === "swg-lang" ? LANG : null), setItem: () => {}, removeItem: () => {} };
const mod = f => import(pathToFileURL(path.join(dir, f)).href);
const I = await mod("js/i18n.js"); await I.loadLang();
const { Store } = await mod("js/store.js");
const U = await mod("js/ui.js"), V = await mod("js/views.js");
const flat = x => Array.isArray(x) ? x.map(flat).join("") : x && typeof x === "object" && x.props ? (x.type === "button" ? " " : "") + flat(x.props.children) + (x.type === "span" ? " " : "") :   // two blocks of the line, a gap between them
   x == null || x === true || x === false ? "" : String(x);
const say = (r, name, local) => flat(U.RestartLine({ r, name, local })).replace(/\s+/g, " ").trim();
const cls = r => U.RestartLine({ r, name: "msk" }).props.class;
const K = "6.8.0-155-generic", awg = { why: "awg", kernel: K }, down = { ...awg, down: true }, kern = { why: "kernel", kernel: K }, sys = { why: "system" };

console.log("[1] words");
const RUN = " На сервере msk выполните: sudo reboot", DROP = " Соединения через этот сервер прервутся на минуту-две.";
const is = (n, got, want) => check(n, got === want, got);
is("a kernel", say(kern, "msk"), "Рекомендуется перезагрузить сервер. Установлено новое ядро системы (" + K + "), оно заработает после перезагрузки." + DROP + RUN);
is("the system", say(sys, "msk"), "Рекомендуется перезагрузить сервер. Обновления системы заработают после перезагрузки." + DROP + RUN);
is("AmneziaWG slower", say(awg, "msk"), "Рекомендуется перезагрузить сервер. До этого AmneziaWG работает медленнее: его модуль готов только для нового ядра системы (" + K + ")." + DROP + RUN);
is("AmneziaWG down", say(down, "msk"), "Нужно перезагрузить сервер. До этого интерфейсы AmneziaWG не поднимутся: их модуль готов только для нового ядра системы (" + K + ")." + DROP + RUN);
is("the panel is on that server too", say(sys, "msk", true), "Рекомендуется перезагрузить сервер. Обновления системы заработают после перезагрузки. Соединения через этот сервер и панель прервутся на минуту-две." + RUN);
is("the panel's own server, a node on it that does not say it", say({ ...sys, node: true }), "Рекомендуется перезагрузить сервер панели. Обновления системы заработают после перезагрузки. Соединения через этот сервер и панель прервутся на минуту-две. На сервере панели выполните: sudo reboot");
is("the panel's own server", say(sys), "Рекомендуется перезагрузить сервер панели. Обновления системы заработают после перезагрузки. Панель и подписки будут недоступны минуту-две. На сервере панели выполните: sudo reboot");

console.log("\n[2] level");
check("a warning only when something does not work", cls(down) === "rst warn" && [kern, sys, awg].every(r => cls(r) === "rst"), [down, kern, sys, awg].map(cls));

console.log("\n[3] first");
const unit = enabled => ({ present: true, active: "active", enabled });
Store.servicesHeld = false; Store.panelServices = { panel: unit("enabled") }; Store.datapath = {};
check("all will start again: the advice stands", V.bootUnsure() === false, V.bootUnsure());
Store.panelServices = { panel: unit("disabled") };
check("the panel itself would not: none", V.bootUnsure() === true, V.bootUnsure());
Store.panelServices = {}; Store.servicesHeld = true;
check("no reading now: none", V.bootUnsure() === true, V.bootUnsure());

console.log("\n[4] places");
const src = f => fs.readFileSync(path.join(dir, f), "utf8"), NS = src("js/screen-nodes.js"), OS = src("js/screen-overview.js");
check("a server's page: the work's line, else this one, and not while a service of the panel on it would not start again",
  /\$\{workWord\(nrec\) \? html`<\$\{WorkLine\}[^\n]*\n\s*: nrec\.reboot && !\(nrec\.local && bootUnsure\(\)\) \? html`<\$\{RestartLine\}/.test(NS), null);
check("the Overview: under the list, not one of its rows", OS.includes("Store.hostReboot && !bootUnsure() ?") && OS.includes("</div>`}${rst}`}"), null);
check("…and on the page of a panel with no nodes yet", OS.includes('<div class="screen">${rst}<div class="nonodes">'), null);
check("the AmneziaWG window gives the command", /i\.kind === "reboot" \? html`<div class="svc-cmd"><code>sudo reboot<\/code>/.test(OS), null);

done(MODE, MODE || "");
