/* Self-test: activity rows read in Russian — the ones the panel writes now, and the ones already on disk.
 *
 * The log is never rewritten, so rows written before a verb or a prose detail had its key keep their English for
 * good: "Deleted peer · 1 target", "VK pool changed — reassigned 3 user(s)", "Updated user · expiry, note", a
 * Settings save's "Display, Network". Found in the 1.8.8 qualification's Russian pass. The browser recognises
 * those few shapes — each only under the verb that wrote it — and new rows travel as keys (ev_append).
 * "Reset learned IPs" is also a button: its catalog entry is the imperative, so the log reads its own key.
 * A peer with no title and no owner is logged under the stand-in "unassigned peer" (peer_label in the panel): that
 * NAME is a phrase, not a name, and read «unassigned peer» on the Russian activity screen until the Russian sweep.
 *
 * The real js/i18n.js with the real Russian catalog (localStorage says "ru" before the module loads).
 *
 * Run: node tests/spa_activity_i18n_selftest.mjs
 *      --perturb           the legacy-detail lookup taken out → RED
 *      --perturb-stand-in  the "unassigned peer" stand-in no longer translated → RED
 *      --perturb-shown     a device's stored verbs shown as stored («Пир создан») → RED
 *      --perturb-noun      the panel's counted nouns ("peer", "target") declined as they come → RED
 *      --perturb-detail    a keyed detail's stored words shown as stored (srvDetail's lookup in shown() taken out) → RED
 */
import fs from "node:fs";
import path from "node:path";
import { check, done, ROOT } from "./spa_env.mjs";

const STAND_IN = process.argv.includes("--perturb-stand-in"), SHOWN = process.argv.includes("--perturb-shown"), NOUN = process.argv.includes("--perturb-noun");
const DETAIL = process.argv.includes("--perturb-detail");
const PERTURB = process.argv.includes("--perturb") || STAND_IN || SHOWN || NOUN || DETAIL;
globalThis.localStorage = { getItem: k => (k === "swg-lang" ? "ru" : null), setItem: () => {}, removeItem: () => {} };
let file = path.join(ROOT, "js", "i18n.js");
if (PERTURB) {
  const src = fs.readFileSync(file, "utf8");
  const a = STAND_IN ? '  if (e && e.kind === "peer" && n === "unassigned peer") return T("unassigned device");\n'
    : SHOWN ? "  if (shown()[v]) return shown()[v]();\n"
    : NOUN ? 'SRV_NOUN[v.noun] || v.noun'
    : DETAIL ? 'const f = shown()[e.detail_key]; return f ? f(srvVars(e.detail_vars), e.detail_vars || {}) : '
    : "  for (const [re, f] of (d && LEGACY_DETAIL[e.verb]) || []) { const m = re.exec(d); if (m) return f(m); }\n";
  if (src.split(a).length !== 2) { console.log("ANCHOR MISSING — would FALSE-PASS"); process.exit(1); }
  file = path.join(ROOT, "js", ".i18n-perturbed.mjs");
  fs.writeFileSync(file, src.replace(a, NOUN ? "v.noun" : DETAIL ? "return " : ""));
  process.on("exit", () => { try { fs.unlinkSync(file); } catch (_) { /* gone */ } });
}
const I = await import(new URL("file://" + file).href);
await I.loadLang();
const { srvVerb, srvDetail, srvName, lang } = I;
check("the Russian catalog is loaded", lang() === "ru" && srvVerb("Deleted peer") !== "Deleted peer", srvVerb("Deleted peer"));

console.log("\n[rows already on disk — English detail, no key]");
const old = [
  [{ verb: "Deleted peer", detail: "1 target" }, "1 подключение"],
  [{ verb: "Deleted peer", detail: "3 targets" }, "3 подключения"],
  [{ verb: "Unassigned peer", detail: "was anna" }, "был у anna"],
  [{ verb: "Assigned peer", detail: "fresh key issued" }, "выдан новый ключ"],
  [{ verb: "Interface came back different from the request", detail: "awg0: listen_port" }, "awg0: порт прослушивания"],
  [{ verb: "Reclaimed a wdtt server", detail: "2 user(s) kept" }, "сохранено: 2 устройства"],
  [{ verb: "Reclaimed a csqtt server", detail: "no users in its store" }, "в его хранилище нет устройств"],
  [{ verb: "Updated user", detail: "expiry, note" }, "Срок действия подписки, Заметка"],
  [{ verb: "Updated panel settings", detail: "Display, Network" }, "Отображение, Сеть"],
];
for (const [e, want] of old) check(`${e.verb} · "${e.detail}" → "${want}"`, srvDetail(e) === want, srvDetail(e));

console.log("\n[two rows once carried their prose in the NAME]");
check("Update requested · name \"with the panel\"", srvName({ verb: "Update requested", name: "with the panel" }) === "вместе с панелью",
      srvName({ verb: "Update requested", name: "with the panel" }));
check("Starting interface · name \"wg0 (automatic, attempt 2 of 5)\"",
      srvName({ verb: "Starting interface", name: "wg0 (automatic, attempt 2 of 5)" }) === "wg0 (автоматически, попытка 2 из 5)",
      srvName({ verb: "Starting interface", name: "wg0 (automatic, attempt 2 of 5)" }));
check("any other name renders as it is", srvName({ verb: "Created user", name: "with the panel" }) === "with the panel");
check("a device logged under the stand-in \"unassigned peer\" reads «устройство без пользователя»",
      srvName({ kind: "peer", verb: "Created peer", name: "unassigned peer" }) === "устройство без пользователя",
      srvName({ kind: "peer", verb: "Created peer", name: "unassigned peer" }));
check("…a USER of that name stays as it is", srvName({ kind: "user", verb: "Created user", name: "unassigned peer" }) === "unassigned peer");

console.log("\n[a device's stored verbs and details read in the words every screen uses (1.8.12 item 25)]");
for (const [v, want] of [["Created peer", "Устройство создано"], ["Unassigned peer", "Устройство отвязано"], ["Added deployment", "Добавлено подключение"],
                         ["Changed deployment speed limit", "Изменено ограничение скорости подключения"]])
  check(`verb "${v}" → «${want}»`, srvVerb(v) === want, srvVerb(v));
check("detail_key \"peers kept on {v1}; copies removed: {v2}\" → «устройства остались на …»",
      srvDetail({ verb: "Detached a failover node", detail_key: "peers kept on {v1}; copies removed: {v2}", detail_vars: { v1: "a", v2: "b" } })
        === "устройства остались на a; копии удалены: b");

check("a counted \"peer\" the panel sends (Deleted user · {count} unassigned, rows on disk too) reads «отвязано: 3 устройства»",
      srvDetail({ verb: "Deleted user", detail: "3 peers unassigned", detail_key: "{count} unassigned", detail_vars: { count: { n: 3, noun: "peer" } } }) === "отвязано: 3 устройства");
for (const [d, want] of [[{ detail_key: "{count} kept", detail_vars: { count: { n: 2, noun: "user" } } }, "сохранено: 2 устройства"],
                         [{ detail_key: "no users in its store" }, "в его хранилище нет устройств"]])
  check(`a reclaimed server's keyed detail "${d.detail_key}" → «${want}»`, srvDetail({ verb: "Reclaimed a WDTT server", ...d }) === want,
        srvDetail({ verb: "Reclaimed a WDTT server", ...d }));

console.log("\n[a value is never mistaken for one of those phrases]");
check("a user named \"1 target\" under another verb stays as it is", srvDetail({ verb: "Created user", detail: "1 target" }) === "1 target");
check("a bare node/iface detail stays as it is", srvDetail({ verb: "Added deployment", detail: "msk-main/wg1" }) === "msk-main/wg1");

console.log("\n[verbs with a value inside them, and the button-shaped one]");
check("VK pool changed — reassigned 3 user(s)", srvVerb("VK pool changed — reassigned 3 user(s)") === "Пул VK изменён — переназначено пользователей: 3", srvVerb("VK pool changed — reassigned 3 user(s)"));
check("VK links per new user: 1 → 2", srvVerb("VK links per new user: 1 → 2") === "VK-ссылок новому пользователю: 1 → 2", srvVerb("VK links per new user: 1 → 2"));
check("Reclaimed a wdtt server", srvVerb("Reclaimed a wdtt server") === "Возвращён сервер WDTT", srvVerb("Reclaimed a wdtt server"));
check("the log's \"Reset learned IPs\" says what happened, not the button's imperative",
      srvVerb("Reset learned IPs") === "Выученные IP сброшены", srvVerb("Reset learned IPs"));

console.log("\n[rows the panel writes now — keys, counted nouns, nested phrases]");
check("Deleted peer → {count} with a counted target, read as connections", srvDetail({ verb: "Deleted peer", detail: "2 targets", detail_key: "{count}", detail_vars: { count: { n: 2, noun: "target" } } }) === "2 подключения");
check("VK pool changed → reassigned {count}", srvVerb("VK pool changed") === "Пул VK изменён"
      && srvDetail({ verb: "VK pool changed", detail_key: "reassigned {count}", detail_vars: { count: { n: 5, noun: "user" } } }) === "переназначено: 5 пользователей");
check("Starting interface → the iface as the name, the attempt as a keyed detail",
      srvName({ verb: "Starting interface", name: "wg0" }) === "wg0"
      && srvDetail({ verb: "Starting interface", detail_key: "automatic, attempt {v1} of {v2}", detail_vars: { v1: "2", v2: "5" } }) === "автоматически, попытка 2 из 5");
check("a phrase nested with perr() is translated in place",
      srvDetail({ verb: "Interface came back different from the request", detail_key: "{v1}: {v2}",
                  detail_vars: { v1: "wg1", v2: { error: "listen port", error_key: "act|listen port", error_vars: {} } } }) === "wg1: порт прослушивания");

console.log("\n[a deployment is named by its node, not the node's id]");
const { Store } = await import(new URL("file://" + path.join(ROOT, "js", "store.js")).href);
const { evDecorate } = await import(new URL("file://" + path.join(ROOT, "js", "views.js")).href);
Store.fleet = [{ id: "ebc7097094ab", name: "msk-main" }];
const cp = evDecorate({ verb: "Created peer", kind: "peer", name: "qa-peer", detail: "1 target · ebc7097094ab/wgq", detail_key: "{count} · {where}",
                        detail_vars: { count: { n: 1, noun: "target" }, where: "ebc7097094ab/wgq" } }, 0);
check("Created peer's `where` reads msk-main/wgq", srvDetail(cp) === "1 подключение · msk-main/wgq", srvDetail(cp));
const ad = evDecorate({ verb: "Added deployment", kind: "peer", name: "p", detail: "ebc7097094ab/awg2" }, 1);
check("an unkeyed deployment detail too", srvDetail(ad) === "msk-main/awg2", srvDetail(ad));
check("an id the store does not know stays as it is", srvDetail(evDecorate({ verb: "Added deployment", kind: "peer", detail: "0138f33f65c3/wg0" }, 2)) === "0138f33f65c3/wg0");

// The stored verbs' Russian is the screen's Russian too, so the map shows in ENGLISH: a second instance of the module, read in English.
globalThis.localStorage = { getItem: k => (k === "swg-lang" ? "en" : null), setItem: () => {}, removeItem: () => {} };
const E = await import(new URL("file://" + file + "?en").href);
await E.loadLang();
check("English: the stored \"Created peer\" reads \"Created device\", \"Added deployment\" reads \"Added connection\"",
      E.lang() === "en" && E.srvVerb("Created peer") === "Created device" && E.srvVerb("Added deployment") === "Added connection",
      [E.lang(), E.srvVerb("Created peer"), E.srvVerb("Added deployment")]);
check("English: the stored stand-in \"unassigned peer\" reads \"unassigned device\"", E.srvName({ kind: "peer", verb: "Created peer", name: "unassigned peer" }) === "unassigned device");

done(PERTURB, STAND_IN ? "stand-in translation removed" : SHOWN ? "the stored verbs shown as stored" : NOUN ? "the panel's nouns declined as stored" : DETAIL ? "a keyed detail's stored words shown as stored" : "legacy-detail lookup removed");
