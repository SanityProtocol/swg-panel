/* SPA self-test — card vk-url (1.8.13): the easy VK sign-in for a csqtt 2.6 server's own account (js/csqtt-guard.js).
 * The operator, 2026-12-16: «paste the entire URL», as csq-socks; layout B; «make that link clickable»; «mention that if the link
 * has the temp token you need to open the URL one more time; the expected URL must start with access_token».
 *
 *  [1] parse     vkSignIn reads a paste by the fork server's rules (vk_server pasted_token; csq-socks link.py `token`) — the same
 *                table as the fork's own test: a bare vk1.a.… token, the whole oauth.vk.ru/blank.html#access_token=… address
 *                (wrapped, URL-encoded, with no expires_in), a silent_token address (→ open again), a term (→ refused), anything
 *                else refused; a refusal never repeats the paste
 *  [2] link      the sign-in is csq-socks' own address, linked (never text to copy) and opened apart: target _blank, rel
 *                noopener noreferrer — on the paste box's step 1 and in the (i)
 *  [3] line      a refused server account says why in VK's terms (API 18 deleted/banned, 5/1116/«токен устарел» no longer taken,
 *                17 confirm, else VK's own words), and a captcha says when VK asked (amber), never on a working line without one
 *  [4] give      only the token leaves the browser: a sign-in paste is parsed and sent as { token }, a refusal is a toast with
 *                nothing sent, a Cookie header goes as before
 *  [5] words     every key the sign-in uses — the parser's refusals, the steps (Tsplit keys with their {link}), the lines —
 *                has its Russian, and the Russian keeps the marker
 *
 * Run: node tests/spa_vk_signin_selftest.mjs     --perturb <wrap|silent|term|shape|noreferrer|reason|captcha|daydate|webaddr|
 *                                                            giveraw|ruword>
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

const MODE = (process.argv.find(a => a.startsWith("--perturb=")) || "").slice(10)
  || (process.argv.includes("--perturb") ? process.argv[process.argv.indexOf("--perturb") + 1] : "");
// name: [file, anchor, replacement] — each must turn its section red
const PLANTS = {
  wrap: ["js/csqtt-guard.js", 'const t = String(text || "").replace(/\\s+/g, "");', 'const t = String(text || "").trim();'],
  silent: ["js/csqtt-guard.js", 'unpct(t).includes("silent_token")', "false"],
  term: ["js/csqtt-guard.js", '/^\\d+$/.test(q.expires_in || "") && +q.expires_in > 0', "false"],
  shape: ["js/csqtt-guard.js", "if (!VK_TOKEN.test(q.access_token)) return", "if (!q.access_token) return"],
  noreferrer: ["js/csqtt-guard.js", 'target="_blank" rel="noopener noreferrer">${label}</a>', 'target="_blank">${label}</a>'],
  reason: ["js/csqtt-guard.js", '  if (code === "18") return T(', '  if (code === "x18") return T('],
  captcha: ["js/csqtt-guard.js", "  if (!at) return \"\";\n", "  return \"\";\n"],
  daydate: ["js/csqtt-guard.js", 'when.toDateString() === new Date().toDateString() ? T("at {v1}"', 'true ? T("at {v1}"'],
  webaddr: ["js/csqtt-guard.js", "|silent_token|^https?:\\/\\//.test(", "|silent_token/.test("],
  giveraw: ["js/csqtt-guard.js", "    send(kind, { token: got.token });", "    send(kind, { token: raw });"],
  ruword: ["js/lang/ru.js", '"Откройте {link}, войдите аккаунтом для сервера и разрешите доступ."', '"Откройте вход VK, войдите аккаунтом для сервера и разрешите доступ."'],
};
if (MODE && !PLANTS[MODE]) { console.log("unknown plant: " + MODE); process.exit(2); }
const made = [];
// A planted copy beside the real file; ru.js is read by ITS path, so its plant swaps the file the module imports.
async function load(rel) {
  const real = path.join(ROOT, rel);
  if (!MODE || PLANTS[MODE][0] !== rel) return { mod: rel.endsWith("ru.js") ? null : await import(pathToFileURL(real).href), src: fs.readFileSync(real, "utf8") };
  const [, old, nu] = PLANTS[MODE];
  const src = fs.readFileSync(real, "utf8");
  if (src.split(old).length !== 2) throw new Error("plant anchor did not match exactly once — this run would measure nothing");
  const p = path.join(path.dirname(real), "__perturbed_" + process.pid + "_" + path.basename(real));
  fs.writeFileSync(p, src.replace(old, nu)); made.push(p);
  return { mod: rel.endsWith("ru.js") ? null : await import(pathToFileURL(p).href), src: src.replace(old, nu) };
}

// csq-socks (branch csq-socks-26) VKURL, proven live with the fork server 2026-12-16
const VKURL = "https://oauth.vk.ru/authorize?client_id=7793118&scope=1073737727&redirect_uri=https%3A%2F%2Foauth.vk.ru%2Fblank.html&display=page&response_type=token&revoke=1&v=5.199";
try {
  const { mod: G, src: GSRC } = await load("js/csqtt-guard.js");
  const { src: RUSRC } = await load("js/lang/ru.js");

  // [1] — the fork's table (vk_server tests a_pasted_vk_sign_in_is_read_as_csq_socks_reads_it)
  const token = "vk1.a." + "AbC-d_e.f0".repeat(3);
  const address = `https://oauth.vk.ru/blank.html#access_token=${token}&expires_in=0&user_id=1107426886`;
  const errs = new Set();                        // every refusal the parser gave, for [5]
  const sign = paste => { const r = G.vkSignIn(paste); if (r.err) errs.add(r.err); return r; };
  const ok = (paste, why) => check("[1] " + why, sign(paste).token === token, G.vkSignIn(paste));
  ok(token, "a bare token");
  ok(`  ${token}\n`, "spaces around it");
  ok(address, "the whole address");
  ok(address.slice(0, 60) + "\n  " + address.slice(60), "an address wrapped over two lines");
  ok(address.replace("vk1.a.", "vk1%2Ea%2E"), "URL-encoded");
  ok(`https://oauth.vk.ru/blank.html#access_token=${token}&user_id=1`, "no expires_in: permanent, as csq-socks reads it");
  ok(`https://oauth.vk.ru/blank.html#access_token=${token}&access_token=vk1.a.${"z".repeat(30)}&expires_in=0`, "the first access_token, as the fork");
  check("[4] a web address with no token is a sign-in paste (its refusal says what the address must be), a Cookie header is not",
        GSRC.includes("const isVkSignIn = text => /^vk1\\.a\\.|access_token=|silent_token|^https?:\\/\\//.test("));
  const silent = sign("https://oauth.vk.ru/blank.html#payload=%7B%22type%22%3A%22silent_token%22%2C%22token%22%3A%22x%22%7D");
  check("[1] a silent_token address: open the sign-in again", !silent.token && /silent_token/.test(silent.err) && /again/.test(silent.err), silent);
  const expiring = sign(address.replace("expires_in=0", "expires_in=86400"));
  check("[1] a sign-in with a term is refused", !expiring.token && /permanent/.test(expiring.err), expiring);
  for (const bad of ["", "vk1.a.short", "https://oauth.vk.ru/blank.html", "https://oauth.vk.ru/blank.html#access_token=abc&expires_in=0",
                     "https://oauth.vk.ru/blank.html#error=access_denied", "remixsid=s; p=x"]) {
    const r = sign(bad);
    check("[1] refused, saying what the address starts with: " + JSON.stringify(bad), !r.token && r.err.includes("https://oauth.vk.ru/blank.html#access_token="), r);
  }
  check("[1] a refusal never repeats the paste", !(expiring.err || "").includes(token) && !(silent.err || "").includes("payload"));

  // [2]
  check("[2] the sign-in is csq-socks' address", G.VK_SIGN_IN === VKURL, G.VK_SIGN_IN);
  check("[2] linked, opened apart (noopener noreferrer)",
        GSRC.includes('html`<a class="acct-link" href=${VK_SIGN_IN} target="_blank" rel="noopener noreferrer">${label}</a>`'));
  check("[2] on the paste box's step 1 and in the (i)",
        GSRC.includes('withVkLink("Open the {link}, sign in with the account for the server and allow access.", T("VK sign-in") + " ↗")')
        && GSRC.includes('[T("Through the VK sign-in — the easiest."), withVkLink("Open the {link}, sign in with the account for the server and allow access (if your own VK is open'));
  check("[2] no copy of the address to copy by hand", GSRC.split("oauth.vk.ru/authorize").length === 2);

  // [3]
  const line = a => G.csqttAcctLine("vk", { state: "broken", user_id: "1", ...a }, "");
  check("[3] API 18: deleted or banned, sign in with another", /deleted or banned \(API 18\)/.test(line({ refused: "API 18: User was deleted or banned" }).text));
  for (const why of ["API 5: User authorization failed", "API 1116: Invalid token", "токен устарел"])
    check("[3] no longer taken: " + why, /no longer takes this sign-in/.test(line({ refused: why }).text), line({ refused: why }));
  check("[3] API 17: confirm the account", /confirm the account \(API 17\)/.test(line({ refused: "API 17: Validation required" }).text));
  const other = line({ refused: "API 27: Group authorization failed" });
  check("[3] anything else: VK's own words", other.text.endsWith("(API 27: Group authorization failed)") && other.tone === "err", other);
  const at = Math.floor(Date.now() / 1000) - 3 * 86400;     // another day, whatever the clock (a fixed time read «today» once its day came)
  const cap = G.csqttAcctLine("vk", { state: "ok", user_id: "1107426886", guests: "closed", captcha: at }, "");
  const hhmm = new Date(at * 1000).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });
  check("[3] a captcha of another day says its date and time, amber", cap.tone === "warn"
        && cap.text.includes("VK asked for a captcha on " + new Date(at * 1000).toLocaleDateString("en-GB", { day: "numeric", month: "long" }) + " at " + hhmm), cap);
  const nowS = Math.floor(Date.now() / 1000);
  const today = G.csqttAcctLine("vk", { state: "ok", user_id: "1", guests: "ok", captcha: nowS }, "");
  check("[3] today's captcha says only its time", today.text.includes("VK asked for a captcha at " + new Date(nowS * 1000).toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" }) + " —"), today);
  const work = G.csqttAcctLine("vk", { state: "ok", user_id: "1107426886", guests: "ok" }, "");
  check("[3] a working line with no captcha stays green and says none", work.tone === "ok" && !/captcha/.test(work.text), work);

  // [4]
  const give = (GSRC.split("  const give = kind => {")[1] || "").split("\n  };")[0];
  check("[4] a sign-in paste goes as its token only; a refusal is a toast and nothing sent; a cookie as before",
        give.includes("if (kind !== \"vk\" || !isVkSignIn(raw)) return send(kind, { cookies: raw });")
        && give.includes("const got = vkSignIn(raw);") && give.includes("if (got.err) { toast(T(got.err), \"err\"); return; }")
        && give.includes("    send(kind, { token: got.token });") && !give.includes("token: raw"), give);

  // [5]
  const RU = (await import(pathToFileURL(MODE === "ruword" ? made[made.length - 1] : path.join(ROOT, "js", "lang", "ru.js")).href)).STR;
  const keys = new Set(errs);
  for (const m of GSRC.matchAll(/withVkLink\("((?:[^"\\]|\\.)+)"/g)) keys.add(m[1]);
  for (const m of GSRC.matchAll(/\bT\("((?:[^"\\]|\\.)+)"/g)) if (/VK|captcha|vk1|sign-in|Another way|address/.test(m[1])) keys.add(m[1]);
  const miss = [...keys].filter(k => !(k in RU));
  check("[5] every sign-in key has its Russian (the parser's 4 refusals among them)", errs.size === 4 && keys.size >= 18 && !miss.length, { errs: errs.size, size: keys.size, miss });
  const marker = [...GSRC.matchAll(/withVkLink\("((?:[^"\\]|\\.)+)"/g)].map(m => m[1]).filter(k => !(RU[k] || "").includes("{link}"));
  check("[5] the Russian keeps the link's {link}", !marker.length, marker);
  check("[5] the Russian says the expected start and silent_token by the field",
        (RU["The address must start with https://oauth.vk.ru/blank.html#access_token=. If it has silent_token, open the VK sign-in again in the same browser. A vk1.a.… token or the Cookie header work too — other ways under the (i)."] || "")
          .startsWith("Адрес должен начинаться с https://oauth.vk.ru/blank.html#access_token=. Если в нём silent_token, откройте вход VK ещё раз"));
  void RUSRC;
} finally {
  for (const p of made) fs.rmSync(p, { force: true });
}
done(!!MODE, MODE);
