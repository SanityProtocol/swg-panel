// The pool editor's loader and the Check pulse's colour (js/screen-settings.js, S12b) — extracted from the source and run
// against a fake api/bus, as panel_twin_selftest.mjs does (the module imports preact through the importmap).
//   [1] a pool answer older than the one held never replaces it (a GET served before a save, answered after it)
//   [2] a failed fetch is asked again at the next poll — and not at once (no emit, so no render loop)
//   [3] a pool fetch in flight does not swallow a results fetch: each kind has its own
//   [4] an answer is shown only on the row that still holds the URL it was about, and only for its hour
//   [5] a row with no id yet is never "being asked" through the run's current link
//   [6] the provider filter (1.8.14): it shows one provider's links, falls back to all when that provider's last link is gone,
//       a pick returns to the first page, adding links returns to all, and the sheet's two "Remove …" buttons, which act on
//       the whole pool, stand only under all
//   [7] a VK row does not look checked while no csqtt server can ask (a dash, no Check button, though an answer is held), has the
//       button while one can, and one an earlier version's check
//       marked dead is marked alive by hand
//   [8] links added while the pool changed elsewhere (a link made here arrives by itself) go on top of the changed pool, once;
//       any other save, and one with another queued behind it, is refused as before
// Run: node tests/vk_pool_spa_selftest.mjs            (exit 0 = all pass)
//      node tests/vk_pool_spa_selftest.mjs --perturb  plants each defect in turn; every one must go RED
import { readFileSync } from "fs";
const SRC = readFileSync(new URL("../js/screen-settings.js", import.meta.url), "utf8");
const PLANTS = {
  "take-older": ["if (Array.isArray(d.pool) && (VKP.rev === null || (d.rev || 0) >= VKP.rev))", "if (Array.isArray(d.pool))"],
  "fail-keeps-mark": ["() => { VKP.busy[k] = false; VKP.asked[k] = undefined; });", "() => { VKP.busy[k] = false; });"],
  "fail-emits": ["() => { VKP.busy[k] = false; VKP.asked[k] = undefined; });", "() => { VKP.busy[k] = false; VKP.asked[k] = undefined; bus.emit(); });"],
  "one-busy": ["  if (VKP.busy[k]) return Promise.resolve();", "  if (VKP.busy.pool || VKP.busy.res) return Promise.resolve();"],
  "any-url": ["if (r && r.url === e.url && panelNowS() - r.at < VK_CHECK_FRESH) return r.v;", "if (r && panelNowS() - r.at < VK_CHECK_FRESH) return r.v;"],
  "no-hour": ["if (r && r.url === e.url && panelNowS() - r.at < VK_CHECK_FRESH) return r.v;", "if (r && r.url === e.url) return r.v;"],
  "filter-stuck": ['const kind = want && n[want] ? want : "";', "const kind = want;"],
  "filter-page": ["pick: k => { setWant(k); setPage(0); }", "pick: k => { setWant(k); }"],
  "filter-add": ['add: list => { setWant(""); P.addMany(list); }', "add: list => { P.addMany(list); }"],
  "filter-remove": ["${P.pool.length && !F.kind ? html`<button class=\"btn btn-ghost btn-mini danger\"", "${P.pool.length ? html`<button class=\"btn btn-ghost btn-mini danger\""],
  "vk-looks-checked": ["callChecked(kind) ? html`<${VkCheckBtn}", "true ? html`<${VkCheckBtn}"],
  "vk-never-checked": ['(kind === "vk" && vkChecker())', "false"],
  "old-mark-stuck": ["${notCall ? null : html`<button class=${\"btn btn-ghost btn-mini iconbtn vkpool-dead\"", "${notCall || e.dead_by === \"check\" ? null : html`<button class=${\"btn btn-ghost btn-mini iconbtn vkpool-dead\""],
  "old-mark-kept": ["{ ...x, dead: !x.dead, dead_by: undefined }", "{ ...x, dead: !x.dead }"],
  "add-lost": ["if (redo && n === last.current &&", "if (false && n === last.current &&"],
  "add-old-list": ["next = redo(r.data.pool); setLocal(next);", "setLocal(next);"],
  "add-behind": ["if (redo && n === last.current &&", "if (redo &&"],
  "add-twice": ["p === pool || !p.some(e => e.url === u)", "true"],
  "idless-busy": ["(e.id && ((Store.panelSettings || {}).call_check || {}).cur === e.id)", "(((Store.panelSettings || {}).call_check || {}).cur === e.id)"],
};

function build(src) {
  const pick = re => { const m = src.match(re); if (!m) throw new Error("anchor missing: " + re); return m[0]; };
  return pick(/const VKP = \{[^\n]*\n/) + pick(/function vkpTake\(d\) \{[\s\S]*?\n\}\n/) + pick(/function vkpLoad\(what, mark\) \{[\s\S]*?\n\}\n/)
    + pick(/const VK_CHECK_FRESH = [^\n]*\n/) + pick(/function vkCheckTone\(P, e\) \{[\s\S]*?\n\}\n/);
}

async function run(src) {
  const fails = [];
  const check = (name, ok, d) => { console.log((ok ? "  PASS " : "  FAIL ") + name + (ok ? "" : "  — " + JSON.stringify(d))); if (!ok) fails.push(name); };
  let now = 1_800_000_000, emits = 0;
  const calls = [];
  const pending = {};                            // what → resolver of the call in flight
  const api = {
    vkPoolGet: () => new Promise(res => { calls.push("pool"); pending.pool = res; }),
    vkPoolResults: () => new Promise(res => { calls.push("res"); pending.res = res; }),
  };
  const bus = { emit: () => { emits++; } };
  const Store = { panelSettings: { call_check: {} } };
  const panelNowS = () => now;
  const f = new Function("api", "bus", "Store", "panelNowS", build(src) + "return { VKP, vkpTake, vkpLoad, vkCheckTone };");
  const { VKP, vkpTake, vkpLoad, vkCheckTone } = f(api, bus, Store, panelNowS);
  const tick = () => new Promise(r => setTimeout(r, 0));

  // [1]
  vkpTake({ pool: [{ id: "a", url: "u7" }], rev: 7 });
  vkpTake({ pool: [{ id: "a", url: "u6" }], rev: 6 });
  check("[1] an older pool answer does not replace a newer one", VKP.rev === 7 && VKP.pool[0].url === "u7", [VKP.rev, VKP.pool]);
  // [2]
  emits = 0;
  const p = vkpLoad("pool", 8); pending.pool({ ok: false }); await p; await tick();
  check("[2] a failed fetch is asked again at the next poll", VKP.asked.pool === undefined && !VKP.busy.pool, VKP.asked);
  check("[2] …and not at once (no emit)", emits === 0, emits);
  const p2 = vkpLoad("pool", 8); pending.pool({ ok: true, data: { pool: [], rev: 8, res: {} } }); await p2; await tick();
  check("[2] a fetch that succeeds re-renders once", emits === 1 && VKP.rev === 8, [emits, VKP.rev]);
  // [3]
  calls.length = 0; delete pending.res;
  vkpLoad("pool", 9); vkpLoad("res", 3);
  check("[3] a pool fetch in flight does not swallow a results fetch", calls.join(",") === "pool,res", calls);
  pending.pool({ ok: true, data: { pool: [], rev: 9 } }); if (pending.res) pending.res({ ok: true, data: { res: {} } }); await tick(); await tick();
  // [4]
  const P = { checking: new Set(), res: { a: { at: now - 60, v: "alive", url: "u1" } } };
  check("[4] an answer shows on the row that holds its URL", vkCheckTone(P, { id: "a", url: "u1" }) === "alive");
  check("[4] …not on the row once its URL changed", vkCheckTone(P, { id: "a", url: "u2" }) === "", vkCheckTone(P, { id: "a", url: "u2" }));
  now += 3601;
  check("[4] …and not after its hour", vkCheckTone(P, { id: "a", url: "u1" }) === "", vkCheckTone(P, { id: "a", url: "u1" }));
  // [5]
  Store.panelSettings = { call_check: { cur: undefined } };
  check("[5] a row with no id is not the run's current link", vkCheckTone(P, { url: "u9" }) === "", vkCheckTone(P, { url: "u9" }));
  // [6]
  const ff = src.match(/function useKindFilter\(P, setPage\) \{[\s\S]*?\n\}\n/);
  let want = "", page = 3, added = null;
  const V = "https://vk.ru/call/join/a", D = "https://dion.vc/event/b", X = "old";
  const callKind = u => u === V ? "vk" : u === D ? "dion" : "";
  const use = new Function("callKind", "useState", ff[0] + "return useKindFilter;")(callKind, () => [want, x => { want = x; }]);
  const at = pool => use({ pool, addMany: l => { added = l; } }, p => { page = p; });
  const pool = [{ url: V }, { url: D }, { url: X }], urls = f => f.pool.map(e => e.url).join(",");
  check("[6] all: every row, one that is no call link too, and each provider's count", urls(at(pool)) === [V, D, X].join(",")
    && JSON.stringify(at(pool).n) === '{"vk":1,"teams":0,"dion":1}', at(pool));
  at(pool).pick("dion");
  check("[6] a provider: its links only, from the first page", urls(at(pool)) === D && at(pool).kind === "dion" && page === 0, [at(pool), page]);
  check("[6] …its last link gone: back to all", urls(at([pool[0], pool[2]])) === [V, X].join(",") && at([pool[0], pool[2]]).kind === "", at([pool[0], pool[2]]));
  at(pool).add(["n"]);
  check("[6] adding links goes back to all and adds them", want === "" && added && added[0] === "n", [want, added]);
  check("[6] the sheet's «Remove dead» and «Remove all» stand only under all", src.includes("${deadN && !F.kind ? html`<button")
    && src.includes("${P.pool.length && !F.kind ? html`<button class=\"btn btn-ghost btn-mini danger\""));
  // [7]
  const rf = src.match(/function VkPoolRows\(\{[\s\S]*?\n\}\n/)[0] + src.match(/const callChecked = [^\n]*\n/)[0];
  let can = false;
  const html = (s, ...v) => { const show = x => Array.isArray(x) ? x.map(show).join("") : typeof x === "function" ? x.name : x == null || x === false ? "" : typeof x === "object" ? "" : String(x);
    return s.reduce((o, t, i) => o + t + (i < v.length ? show(v[i]) : ""), ""); };
  const C = n => ({ [n]() {} })[n];
  const Rows = new Function("html", "useState", "T", "Ic", "KindChip", "VkCheckBtn", "callKind", "normVkLink", "ago", "vkChecker", rf + "return VkPoolRows;")
    (html, x => [x, () => {}], x => x, C("Ic"), C("KindChip"), C("VkCheckBtn"), callKind, x => x, () => "now", () => can);
  const row = e => Rows({ P: { holders: () => 0, res: { a: { url: e.url, v: "alive", at: now } }, toggleDead: C("toggleDead"), remove: C("remove") }, rows: [e] });
  const rv = row({ id: "a", url: V, dead: false }), rd = row({ id: "a", url: D, dead: false }), rg = row({ id: "a", url: V, dead: true, dead_by: "check" });
  check("[7] a VK row shows a dash and no Check button, a Dion row the button", !rv.includes("VkCheckBtn") && />—<\/span>\s*<button class=btn btn-ghost btn-mini iconbtn vkpool-dead/.test(rv) && rd.includes("VkCheckBtn"), rv);
  check("[7] a VK row an earlier check marked dead offers «Mark as alive»", rg.includes("Mark as alive — hand it out again") && rg.includes("The check found this link no longer exists") && !rg.includes("VkCheckBtn"), rg);
  can = true;
  const cv = row({ id: "a", url: V, dead: false }), cg = row({ id: "a", url: V, dead: true, dead_by: "check" }); can = false;
  check("[7] …while a csqtt server can ask, a VK row has the button, and one marked dead says to check it again", cv.includes("VkCheckBtn") && !cv.includes("vkpool-nochk") && cg.includes("Check it again"), [cv, cg]);
  const tg = src.match(/toggleDead: (e => send\([^\n]*\)),\n/)[1]; let sent = null;
  new Function("send", "pool", "T", "return " + tg)(p => { sent = p; }, [{ id: "a", url: V, dead: true, dead_by: "check" }], x => x)({ id: "a", dead: true });
  check("[7] …which clears the earlier check's mark with it", sent && sent[0].dead === false && sent[0].dead_by === undefined, sent);
  // [8]
  const sf = src.match(/  const send = \(next, okMsg[^)]*\) => \{[\s\S]*?\n  \};\n/)[0], af = src.match(/addMany: (\(list\) =>[\s\S]*?),\n    \/\/ dead_by/)[1];
  const pressed = async (press, fresh, refuse = 1) => {
    const saves = [], toasts = [], ref = v => ({ current: v });
    const api2 = { vkPool: async (p, rev) => { saves.push([p.map(e => e.url).join(), rev]); await tick();
      return saves.length <= refuse ? { ok: false, code: "conflict", data: { pool: fresh, rev: 9 } } : { ok: true, data: { pool: p, rev: rev + 1 } }; } };
    const io = new Function("api", "pool", "revRef", "wantRev", "chain", "gen", "last", "setLocal", "vkpTake", "VKP", "bus", "Store", "toast", "srvText", "T", "plural", sf + "return { send, addMany: " + af + " };")(
      api2, [{ id: "a", url: "u1" }], ref(7), ref(0), ref(Promise.resolve()), ref(0), ref(0), () => {}, () => {}, { asked: {} }, { emit() {} }, { poll: async () => {}, configEpoch: 0 },
      (t, k) => toasts.push(k), () => "", x => x, () => "");
    await press(io);
    return { saves, toasts };
  };
  const came = [{ id: "a", url: "u1" }, { id: "b", url: "made" }];
  const a1 = await pressed(io => io.addMany(["p1", "p2"]), came);
  check("[8] pasted links are kept when a link made meanwhile came first: saved again on top of it", JSON.stringify(a1) === '{"saves":[["u1,p1,p2",7],["u1,made,p1,p2",9]],"toasts":["ok"]}', a1);
  const a2 = await pressed(io => io.addMany(["made", "p1"]), came);
  check("[8] …one of them there already: once", (a2.saves[1] || [])[0] === "u1,made,p1", a2);
  const a3 = await pressed(io => io.addMany(["p1"]), came, 2);
  check("[8] …once only: refused again, it is said", a3.saves.length === 2 && a3.toasts.join() === "err", a3);
  const a4 = await pressed(io => io.send([], "removed"), came);
  check("[8] any other save is refused as before", a4.saves.length === 1 && a4.toasts.join() === "err", a4);
  const a5 = await pressed(io => { io.addMany(["p1"]); return io.send([], "removed"); }, came);
  check("[8] …and so is one with another queued behind it, which stood on the old list", a5.saves.length === 1 && a5.toasts.join() === "err", a5);
  return fails;
}

if (process.argv.includes("--perturb")) {
  const missed = [];
  for (const [name, [a, b]] of Object.entries(PLANTS)) {
    if (SRC.split(a).length !== 2) { console.log(`PLANT ${name.padEnd(16)} anchor missing — fix the plant`); missed.push(name); continue; }
    let f;
    try { f = await run(SRC.replace(a, b)); } catch (e) { f = []; console.log("  (crashed: " + e.message + ")"); }
    console.log(`PLANT ${name.padEnd(16)} ${f.length ? "RED  (" + f[0] + ")" : "GREEN — NOT CAUGHT"}`);
    if (!f.length) missed.push(name);
  }
  console.log("perturb:", missed.length ? "MISSED " + missed.join(", ") : "all caught");
  process.exit(missed.length ? 1 : 0);
}
const f = await run(SRC);
console.log(f.length ? `\n${f.length} FAILED` : "\nALL PASS");
process.exit(f.length ? 1 : 0);
