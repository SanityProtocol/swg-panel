/* Self-test: a transferred node's users' keys are taken over by the panel they moved to (docs/TRANSFER-KEYS-PLAN.md).
 * Two real vaults in one process, real WebCrypto (AES-GCM, X25519): panel A's browser seals, panel B's browser takes over.
 * The panel's half (what lands, the compare-and-swap) is tests/transfer_selftest.py [5]; here the stub of the settle endpoint
 * applies the same compare-and-swap, so a browser that sends the wrong wrap fails here the way it would there.
 *
 *  [1] A seals each moved user's unlock key and link token to B's vault public key: only B's vault opens it, it names the
 *      user, and a slot A itself cannot open is left out (it goes the paste way)
 *  [2] B takes over by itself: the slot and the token re-wrapped under B's key, the same unlock key (its configs open), the
 *      arrival's note gone; a slot B minted is never touched, even with an arrival note and a sealed copy beside it; a link
 *      rotated on B since the transfer keeps B's token; a sealed key that does not open the user's config, or a copy made
 *      for another user, takes nothing over; what is left is counted for the screens
 *  [3] the unassigned devices: B's own orphan key stays, the configs that came with the transfer are re-encrypted under it,
 *      and a failed write keeps the arrival's key (the only one that opens what is left); an ASSIGNED device's config still
 *      in that bucket moves into its user's bucket, and the arrival stays while that user's key is sealed elsewhere; with
 *      no orphan key here and two arrivals, the slot is taken over first (proved on a config it opens) and the second's
 *      configs move under it, and the pass does not throw
 *  [4] the paste: a key that opens nothing says so; a non-key is refused; the sending panel's key takes over a slot that
 *      came with no note at all (a transfer made on 1.8.12 — the client's case) and its token; nothing is left after; on a
 *      panel no node came to by a transfer, such a slot is its own under a replaced key, not another panel's
 *  [5] the sending panel's pre-flight: the users' keys row is in «What moves» when they can go, and in «Worth knowing», with
 *      the reason, when the other panel's certificate is self-signed, it has no vault, is older, or is reached over plain
 *      HTTP; the links users already hold are re-sent only if the other panel's subscription address differs
 *  [6] the heal after an unlock reads the users once — the take-over pass's read — and again only after a take-over
 *  [7] around a pass: users that could not be read are not «a key that opens nothing», and the sending side stops; a
 *      publish waits for a pass in flight; a device made for a moved user before the take-over is stored by it; a big pass
 *      logs ten users by name and the rest as one row, which opens Users; a vault with no key pair gets one at unlock, and
 *      one that has a pair is left alone; with config storage off nothing is taken over or announced
 *  [8] a link changed on the other panel: set here when the arrival holds the user's own key (sealed copy, or the pasted key),
 *      with the slot or beside this vault's own; forgotten when it holds another key or the link was changed here since;
 *      turned off as it was there; with neither source the user is listed for the paste, the key taken over all the same;
 *      a link changed here takes the user off that list
 *
 * Run: node tests/spa_transfer_keys_selftest.mjs
 *      --perturb-ownguard  a slot B's own key opens is taken over too                     → RED [2]
 *      --perturb-tokenrule the token is re-wrapped even when B's key opens it              → RED [2]
 *      --perturb-proof     a sealed key is not proved on the user's stored config          → RED [2]
 *      --perturb-uid       a sealed copy is taken for whichever user holds it              → RED [2]
 *      --perturb-orphanfail the orphan arrival is forgotten though a config failed to move → RED [3]
 *      --perturb-paste     the pasted key is never tried                                   → RED [4]
 *      --perturb-row       the keys row stays in «Worth knowing» whatever the target        → RED [5]
 *      --perturb-oneread   the heal reads the users again after the take-over pass          → RED [6]
 *      --perturb-assigned  the orphan bucket's own list of configs is not read (unassigned only) → RED [3]
 *      --perturb-orphanlast the orphan bucket is not taken last                             → RED [3]
 *      --perturb-ownkey    the orphan key just taken over is not used for the next arrival   → RED [3]
 *      --perturb-userkey   a user just taken over is not the key an assigned config moves under → RED [3]
 *      --perturb-noteless  any slot this vault cannot open counts as another panel's         → RED [4]
 *      --perturb-verified  the keys go to a self-signed certificate too                     → RED [5]
 *      --perturb-unread    users not read look like a key that opens nothing                → RED [7]
 *      --perturb-waitpass  a publish does not wait for a pass in flight                     → RED [7]
 *      --perturb-pending   a publish blocked by a sealed key is not kept for the take-over   → RED [7]
 *      --perturb-summary   every user of a big pass gets its own row                        → RED [7]
 *      --perturb-tokenwas  the token goes without the wrap it replaces                      → RED [2]
 *      --perturb-mint      a vault with no key pair gets none at unlock                      → RED [7]
 *      --perturb-evclick   the big pass's one row reveals a user with no id                  → RED [7]
 *      --perturb-storeoff  a pass runs with config storage off, and announces sealed users  → RED [7]
 *      --perturb-linkproof a changed link is set whatever key the arrival holds             → RED [8]
 *      --perturb-linkhash  a token is taken without checking it is the link noted           → RED [8]
 *      --perturb-linklate  a link older than the one here is still applied                  → RED [8]
 *      --perturb-linkholds a newer link that cannot be opened holds back the user's key     → RED [8]
 *      --perturb-linkrow   a link rotated here is still shown as changed elsewhere           → RED [8]
 */
import fs from "node:fs";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { ROOT, check, done } from "./spa_env.mjs";

// Keyed by the whole flag, written out: runperturb.py finds a gate's plants by their quoted flags — one list, no twin.
const _flag = process.argv.find(a => a.startsWith("--" + "perturb"));
const PLANTS = {
  "--perturb-ownguard": ["crypto.js", "    if (!ownBytes && (slotX || arrivedHere)) cands.push(", "    if ((slotX || arrivedHere)) cands.push("],
  "--perturb-tokenrule": ["crypto.js", "if (rec.token_by_sk && !(await _opens(sk, rec.token_by_sk))) {", "if (rec.token_by_sk) {"],
  "--perturb-proof": ["crypto.js", "if (sealed) { const pr = await _proveOnBlob(uid, rec, key);", "if (false) { const pr = await _proveOnBlob(uid, rec, key);"],
  "--perturb-uid": ["crypto.js", "j && j.v === 1 && j.uid === uid && typeof j.u", "j && j.v === 1 && typeof j.u"],
  "--perturb-orphanfail": ["crypto.js", "  return failed === 0;\n}", "  return true;\n}"],
  "--perturb-paste": ["crypto.js", "if (pasted) { const u = await _opens(pasted, c.by);", "if (false) { const u = await _opens(pasted, c.by);"],
  "--perturb-row": ["sheets-crud.js", "const keysGo = esc.length && vp && trusted;", "const keysGo = false;"],
  "--perturb-verified": ["sheets-crud.js", "const trusted = https && !!(d.target || {}).verified;", "const trusted = https;"],
  "--perturb-assigned": ["crypto.js", "uid === SUB_ORPHAN && Array.isArray(rec && rec.blob_peers) ? rec.blob_peers", "uid === SUB_ORPHAN && false ? rec.blob_peers"],
  "--perturb-orphanlast": ["crypto.js", ".sort(([a], [b]) => (a === SUB_ORPHAN) - (b === SUB_ORPHAN));", ";"],
  "--perturb-userkey": ["crypto.js", "if (uid === SUB_ORPHAN) ownKey = k; else ukeys.set(uid, k);", "if (uid === SUB_ORPHAN) ownKey = k;"],
  "--perturb-ownkey": ["crypto.js", "if (uid === SUB_ORPHAN) ownKey = k; else ukeys.set(uid, k);", "if (false) ownKey = k; else ukeys.set(uid, k);"],
  "--perturb-noteless": ["crypto.js", "    if (!ownBytes && (slotX || arrivedHere)) cands.push(", "    if (!ownBytes) cands.push("],
  "--perturb-unread": ["crypto.js", "return { took: 0, opened: 0, unread: true };", "return { took: 0, opened: 0 };"],
  "--perturb-waitpass": ["crypto.js", "    await _takeChain;                                      // a take-over in flight", "    // a take-over in flight"],
  "--perturb-pending": ["crypto.js", "if (sealedElsewhere(uid)) _pendingPublish.set(peerId, { userId, privkey, psk });", ""],
  "--perturb-summary": ["crypto.js", "const quiet = b.user_id !== SUB_ORPHAN && named >= TAKE_LOG_NAMED;", "const quiet = false;"],
  "--perturb-tokenwas": ["crypto.js", " body.token_arrived = rec.token_by_sk; }", " }"],
  "--perturb-mint": ["crypto.js", "if (_subSK && v && v.data && v.data.exists && !v.data.ivk_pub) await api.post(", "if (false) await api.post("],
  "--perturb-evclick": ["views.js", 'if (item === "User") return gone || !e.id ? { href: "#/users" }', 'if (item === "User") return gone ? { href: "#/users" }'],
  "--perturb-storeoff": ["crypto.js", '  if (Store.storeMode !== "encrypted") return { took: 0, opened: 0 };\n', ""],
  "--perturb-linkproof": ["crypto.js", "if (b64(u) === b64(owned)) {", "if (true) {"],
  "--perturb-linkhash": ["crypto.js", "if (t && await sha256hex(t) === link.sha) return t;", "if (t) return t;"],
  "--perturb-linklate": ["crypto.js", "(+x.link.at || 0) > _linkAt(rec) ? x.link : null", "true ? x.link : null"],
  "--perturb-linkholds": ["crypto.js", "      if (link && !waits) {", "      if (waits) { stays(uid, c.x); continue; }\n      if (link) {"],
  "--perturb-linkrow": ["crypto.js", "T(\"couldn't rotate the URL\"));\n  _linkIsHere(uid);", "T(\"couldn't rotate the URL\"));"],
  "--perturb-oneread": ["crypto.js", "    const users = await subUsersMap();\n    if (users === SUB_USERS_UNREAD) return;",
                       "    const users = await subUsersMap(true);\n    if (users === SUB_USERS_UNREAD) return;"],
};
if (_flag && !PLANTS[_flag]) { console.log("unknown plant " + _flag); process.exit(2); }
const PLANT = _flag || "";
const made = [];
// A perturbed copy sits beside the original so its relative imports resolve, named for this process: the plant runner runs a
// gate's plants side by side, and one shared name let a plant import — or delete — another plant's copy. The sheets import
// the original crypto.js; only [5] reads them, and nothing there runs the take-over.
const perturbed = name => {
  const [, a, b] = PLANTS[PLANT];
  const s = fs.readFileSync(path.join(ROOT, "js", name), "utf8");
  if (!s.includes(a)) { console.log("ANCHOR MISSING: " + a); process.exit(1); }
  const f = path.join(ROOT, "js", "__perturb_xkeys_" + process.pid + "_" + name);
  fs.writeFileSync(f, s.replace(a, b)); made.push(f);
  return f;
};
let C, SC, V, Store, api;
try {
  const cf = PLANT && PLANTS[PLANT][0] === "crypto.js" ? perturbed("crypto.js") : path.join(ROOT, "js", "crypto.js");
  C = await import(pathToFileURL(cf).href);
  ({ Store, api } = await import(pathToFileURL(path.join(ROOT, "js", "store.js")).href));
  SC = await import(pathToFileURL(PLANT && PLANTS[PLANT][0] === "sheets-crud.js" ? perturbed("sheets-crud.js")
                                                                                 : path.join(ROOT, "js", "sheets-crud.js")).href);
  V = await import(pathToFileURL(PLANT && PLANTS[PLANT][0] === "views.js" ? perturbed("views.js") : path.join(ROOT, "js", "views.js")).href);
} finally { for (const f of made) fs.unlinkSync(f); }

const enc = new TextEncoder(), dec = new TextDecoder();
const rnd = () => crypto.getRandomValues(new Uint8Array(32));
const b64 = u => Buffer.from(u).toString("base64");
const aes = u => crypto.subtle.importKey("raw", u, { name: "AES-GCM" }, false, ["encrypt", "decrypt"]);
const opens = async (k, w) => { try { return await C.subDec(k, w); } catch (_) { return null; } };
const same = (a, b) => !!a && !!b && b64(a) === b64(b);

// ── the two vaults
const SKA = rnd(), SKB = rnd(), kA = await aes(SKA), kB = await aes(SKB);
const ivk = await crypto.subtle.generateKey({ name: "X25519" }, true, ["deriveBits"]);
const ivkPub = b64(new Uint8Array(await crypto.subtle.exportKey("raw", ivk.publicKey)));
const ivkPriv = new Uint8Array(await crypto.subtle.exportKey("pkcs8", ivk.privateKey)).slice(-32);
let VAULT = { exists: true };                       // a vault from before sk_verify: any key unlocks it — the stub only
let ESC = {}, BLOBS = {};                          // escrow records as the panel serves them; peer id -> {sec, user_id}
let blobFail = new Set(), SETTLED = [], QUIET = [], SUMMARY = [], BODIES = {}, LINKED = {};
Object.assign(api, {
  subVault: async () => ({ ok: true, data: VAULT }),
  subUsers: async () => ({ ok: true, data: { users: JSON.parse(JSON.stringify(ESC)) } }),
  subBlobGet: async pid => ({ ok: true, data: { sec: (BLOBS[pid] || {}).sec || "", user_id: (BLOBS[pid] || {}).user_id || "" } }),
  subBlob: async b => { if (blobFail.has(b.peer_id)) return { ok: false, error: "disk full" };
                        // the panel's rule: an assigned device's config only in its user's bucket, an unassigned one's in the orphan bucket
                        const p = (Store.recon.peers || []).find(x => x.id === b.peer_id);
                        if (p && (p.user_id || "_orphan") !== b.user_id) return { ok: false, code: "not_assigned" };
                        BLOBS[b.peer_id] = { sec: b.sec, user_id: b.user_id }; return { ok: true }; },
  // the panel's own rule (swg-panel-server /api/sub/escrow/settle): compare-and-swap on `arrived`, drop the arrival's note
  subSettle: async b => {
    if ("summary" in b) { SUMMARY.push(b.summary); return { ok: true }; }
    SETTLED.push(b.user_id); BODIES[b.user_id] = b; if (b.quiet) QUIET.push(b.user_id);
    const r = ESC[b.user_id]; if (!r || b.user_id.startsWith("_x_")) return { ok: false, code: "not_found" };
    // the token only beside the slot, in place of the wrap the browser examined
    const link = b.link && ((r.xfer || []).find(x => x.by_sk === b.arrived) || {}).link;
    if (link && link.sha && !b.token_by_sk) return { ok: false, code: "bad_request" };
    if (!b.link && b.token_by_sk != null && (b.unlock_by_sk == null || !b.token_arrived || !r.token_by_sk)) return { ok: false, code: "bad_request" };
    if (b.unlock_by_sk != null) { if (r.unlock_by_sk !== b.arrived) return { ok: false, code: "changed" }; r.unlock_by_sk = b.unlock_by_sk; }
    if (!b.link && b.token_by_sk != null && r.token_by_sk === b.token_arrived) r.token_by_sk = b.token_by_sk;
    if (link && link.at > Math.max(r.rotated || 0, r.disabled_at || 0)) {
      if (link.sha) { r.token_by_sk = b.token_by_sk; r.rotated = link.at; } else { delete r.token_by_sk; r.disabled_at = link.at; }
      LINKED[b.user_id] = link.sha;
    }
    const nl = ((r.xfer || []).find(x => x.by_sk === b.arrived) || {}).link;       // the slot without its newer link: the note stays
    const kept = b.unlock_by_sk != null && !b.link && nl && nl.at > Math.max(r.rotated || 0, r.disabled_at || 0);
    r.xfer = (r.xfer || []).filter(x => kept || x.by_sk !== b.arrived); if (!r.xfer.length) delete r.xfer;
    return { ok: true };
  },
});
const peers = [];
Object.defineProperty(Store, "recon", { value: { peers, users: [] }, writable: true, configurable: true });
Store.storeMode = "encrypted";
Store.nodes = [{ id: "n1", transferred_from: { url: "https://a.example" } }];
const tick = () => new Promise(ok => setTimeout(ok, 30));
const blob = async (unlock, secret) => C.subEnc(await aes(unlock), enc.encode(JSON.stringify(secret)));

console.log("[1] panel A seals the moved users' keys for panel B's vault");
const U1 = rnd(), T1 = "token-one-" + b64(rnd()).slice(0, 12), U9 = rnd();
ESC = { u1: { unlock_by_sk: await C.subEnc(kA, U1), token_by_sk: await C.subEnc(kA, enc.encode(T1)) },
        u9: { unlock_by_sk: await C.subEnc(kB, U9) } };              // came to A by a transfer, never taken over there
await C.subUnlockWithKey(b64(SKA)); await tick();
const SEALED = await C.sealUsersFor(ivkPub, ["u1", "u9"]);
check("a sealed copy for each user A can open — and none for one it cannot", Object.keys(SEALED).join() === "u1", Object.keys(SEALED));
const o1 = JSON.parse(dec.decode(await C.ivkUnseal(ivkPriv, SEALED.u1)));
check("…it opens with B's vault key to the user's unlock key and link token, and names the user",
      o1.v === 1 && o1.uid === "u1" && o1.u === b64(U1) && o1.t === T1, o1);
const other = await crypto.subtle.generateKey({ name: "X25519" }, true, ["deriveBits"]);
const otherPriv = new Uint8Array(await crypto.subtle.exportKey("pkcs8", other.privateKey)).slice(-32);
let foreignOpens = true; try { await C.ivkUnseal(otherPriv, SEALED.u1); } catch (_) { foreignOpens = false; }
check("…and no other vault key opens it", !foreignOpens);
C.subForget();

console.log("\n[2] panel B takes them over by itself at its unlock");
VAULT = { exists: true, ivk_pub: ivkPub, ivk_priv_by_sk: await C.subEnc(kB, ivkPriv) };
const wA = async u => C.subEnc(kA, u), wB = async u => C.subEnc(kB, u);
const U3 = rnd(), U5 = rnd(), T5A = "token-five-old", T5B = "token-five-rotated-on-b", U6 = rnd(), U7 = rnd(), U8 = rnd(), U8x = rnd(), U4 = rnd(), T4 = "token-four";
const seal = async (uid, u, t = "") => C.ivkSeal(ivkPub, enc.encode(JSON.stringify({ v: 1, uid, u: b64(u), t })));
const arr = async (by, sealed) => ({ from: "https://a.example", by_sk: by, ...(sealed ? { sealed } : {}) });
const s1 = await wA(U1), s5 = await wA(U5), s6 = await wA(U6), s7 = await wA(U7), s4 = await wA(U4), s8 = await wB(U8), s3 = await wB(U3);
ESC = {
  u1: { unlock_by_sk: s1, token_by_sk: await wA(enc.encode(T1)), xfer: [await arr(s1, SEALED.u1)] },
  u3: { unlock_by_sk: s3 },                                                                   // B's own: never touched
  u5: { unlock_by_sk: s5, token_by_sk: await wB(enc.encode(T5B)), xfer: [await arr(s5, await seal("u5", U5, T5A))] },
  u6: { unlock_by_sk: s6, xfer: [await arr(s6, await seal("u6", rnd()))] },                     // a sealed key that is not the user's
  u7: { unlock_by_sk: s7, xfer: [await arr(s7, await seal("u1", U7))] },                       // a copy made for another user
  u8: { unlock_by_sk: s8, xfer: [await arr(s8, await seal("u8", U8x))] },                      // B's own, with a note beside it
  u4: { unlock_by_sk: s4, token_by_sk: await wA(enc.encode(T4)) },                             // came on 1.8.12: no note at all
  _x_n1: { unlock_by_sk: await wA(rnd()) },                                                    // a router-key bucket: never
};
peers.length = 0;
peers.push({ id: "p1", user_id: "u1", targets: [{ node: "n1" }] }, { id: "p6", user_id: "u6", targets: [{ node: "n1" }] },
           { id: "p4", user_id: "u4", targets: [{ node: "n1" }] });
BLOBS = { p1: { sec: await blob(U1, { k: "PRIV1" }), user_id: "u1" }, p6: { sec: await blob(U6, { k: "PRIV6" }), user_id: "u6" },
          p4: { sec: await blob(U4, { k: "PRIV4" }), user_id: "u4" } };
const s3before = ESC.u3.unlock_by_sk, x1 = ESC._x_n1.unlock_by_sk, t1before = ESC.u1.token_by_sk;
await C.subUnlockWithKey(b64(SKB));
await C.subTakeOver();
check("the moved user's slot is re-wrapped under B's key — the SAME unlock key, so its stored config opens",
      same(await opens(kB, ESC.u1.unlock_by_sk), U1) && !!(await opens(await aes(await opens(kB, ESC.u1.unlock_by_sk) || rnd()), BLOBS.p1.sec)), ESC.u1);
check("…its link token too, in place of the exact wrap it read, and the arrival's note is gone",
      dec.decode(await opens(kB, ESC.u1.token_by_sk) || new Uint8Array()) === T1 && (BODIES.u1 || {}).token_arrived === t1before
      && !ESC.u1.xfer, ESC.u1);
check("a slot B minted is untouched", ESC.u3.unlock_by_sk === s3before && !ESC.u3.xfer, ESC.u3);
check("⚠️ …even with an arrival note and a sealed copy beside it: its key stays, only the note goes",
      same(await opens(kB, ESC.u8.unlock_by_sk), U8) && !ESC.u8.xfer, ESC.u8);
check("a link rotated on B since the transfer keeps B's token — the older one does not come back over it",
      same(await opens(kB, ESC.u5.unlock_by_sk), U5) && dec.decode(await opens(kB, ESC.u5.token_by_sk) || new Uint8Array()) === T5B, ESC.u5);
check("a sealed key that does not open the user's stored config takes nothing over", ESC.u6.unlock_by_sk === s6 && !!ESC.u6.xfer, ESC.u6);
check("a sealed copy made for another user takes nothing over", ESC.u7.unlock_by_sk === s7 && !!ESC.u7.xfer, ESC.u7);
check("a router-key bucket is never even asked about", !SETTLED.includes("_x_n1") && ESC._x_n1.unlock_by_sk === x1);
check("what is left is counted for the screens — the unproved, the miss-addressed and the one with no note",
      [...C.takeOver.left].sort().join() === "u4,u6,u7" && C.sealedElsewhere("u4") && !C.sealedElsewhere("u1"), C.takeOver);
// the node record names another address here, so only the arrivals' own `from` can give this answer
const nodesWas = Store.nodes; Store.nodes = [{ id: "n1", transferred_from: { url: "https://node-record.example" } }];
check("…naming the panel they came from", C.takeOverFrom().join() === "https://a.example", C.takeOverFrom());
Store.nodes = nodesWas;

console.log("\n[3] the unassigned devices: their configs move under B's own orphan key");
const OB = rnd(), OA = rnd();
const so = await wA(OA);
ESC = { _orphan: { unlock_by_sk: await wB(OB), xfer: [await arr(so, await seal("_orphan", OA))] } };
peers.length = 0;
peers.push({ id: "q1", unassigned: true, targets: [{ node: "n1" }] }, { id: "q2", unassigned: true, targets: [{ node: "n1" }] },
           { id: "q3", unassigned: true, targets: [{ node: "n1" }] });
BLOBS = { q1: { sec: await blob(OA, { k: "Q1" }), user_id: "_orphan" }, q2: { sec: await blob(OA, { k: "Q2" }), user_id: "_orphan" },
          q3: { sec: await blob(OB, { k: "Q3" }), user_id: "_orphan" } };
blobFail = new Set(["q2"]);
await C.subTakeOver();
const kOB = await aes(OB);
check("a config that moved is re-encrypted under B's orphan key", !!(await opens(kOB, BLOBS.q1.sec)));
check("⚠️ …and with one write failed, the arrival's key is KEPT — it is the only one that opens what is left",
      !!ESC._orphan.xfer && !(await opens(kOB, BLOBS.q2.sec)) && C.takeOver.orphan, ESC._orphan);
blobFail = new Set();
await C.subTakeOver();
check("the next pass finishes it, and the note goes; B's own key never changed", !!(await opens(kOB, BLOBS.q2.sec)) && !ESC._orphan.xfer
      && same(await opens(kB, ESC._orphan.unlock_by_sk), OB) && !C.takeOver.orphan, ESC._orphan);
// An ASSIGNED device's config stays in the orphan bucket until it moves (sub_gc_orphan keeps it): the panel lists the bucket's
// configs, and that one moves into its user's bucket — here only once the user's own key is this vault's.
const OB2 = rnd(), OA2 = rnd(), UA = rnd(), sOA2 = await wA(OA2), sUA = await wA(UA);
ESC = { _orphan: { unlock_by_sk: await wB(OB2), blob_peers: ["r1", "r2", "r3"], xfer: [await arr(sOA2)] },
        uA: { unlock_by_sk: sUA, xfer: [await arr(sUA)] } };
Store.recon = { peers: [{ id: "r1", unassigned: true }, { id: "r2", user_id: "uA" }, { id: "r3", user_id: "uA" }], users: [] };
BLOBS = { r1: { sec: await blob(OA2, { k: "R1" }), user_id: "_orphan" }, r2: { sec: await blob(OA2, { k: "R2", p: "P2" }), user_id: "_orphan" },
          r3: { sec: await blob(OA2, { k: "R3" }), user_id: "_orphan" } };
await C.subTakeOver();
check("⚠️ an assigned device's config in the orphan bucket, its user's key still sealed elsewhere: the arrival is KEPT",
      !!ESC._orphan.xfer && C.takeOver.orphan && BLOBS.r2.user_id === "_orphan", ESC._orphan);
let readsA = 0; const _suA = api.subUsers; api.subUsers = async () => { readsA++; return _suA(); };
const rA = await C.subTakeOver(b64(SKA));
api.subUsers = _suA;
const r2s = BLOBS.r2.user_id === "uA" && await opens(await aes(UA), BLOBS.r2.sec);
check("…the paste takes the user over first, then the configs move into the user's bucket under the user's key, and the note goes",
      rA.took === 2 && !!r2s && JSON.parse(dec.decode(r2s)).k === "R2" && BLOBS.r3.user_id === "uA" && !ESC._orphan.xfer
      && !!(await opens(await aes(OB2), BLOBS.r1.sec)), { rA, o: ESC._orphan, r2: BLOBS.r2.user_id });
check("…from the pass's one read of the users — none per device", readsA === 1, readsA);
// No orphan key here, and two arrivals in the bucket: A's (its slot) and C's beside it, both with sealed copies.
const OAx = rnd(), OCx = rnd(), sOAx = await wA(OAx), sOCx = await C.subEnc(await aes(rnd()), OCx);
ESC = { _orphan: { unlock_by_sk: sOAx, blob_peers: ["t2", "t1"],
                   xfer: [await arr(sOAx, await seal("_orphan", OAx)),
                          { from: "https://c.example", by_sk: sOCx, sealed: await seal("_orphan", OCx) }] } };
Store.recon = { peers: [{ id: "t1", unassigned: true }, { id: "t2", unassigned: true }], users: [] };
BLOBS = { t1: { sec: await blob(OAx, { k: "T1" }), user_id: "_orphan" }, t2: { sec: await blob(OCx, { k: "T2" }), user_id: "_orphan" } };
let threw = null; try { await C.subTakeOver(); } catch (e) { threw = e; }
check("two arrivals and no orphan key here: the pass does not throw", !threw, threw && threw.message);
check("…the slot is taken over (proved on a config it opens, not merely the first listed), then the second arrival's configs move under it",
      same(await opens(kB, ESC._orphan.unlock_by_sk), OAx) && !!(await opens(await aes(OAx), BLOBS.t2.sec)) && !ESC._orphan.xfer
      && !C.takeOver.orphan, ESC._orphan);
Store.recon = { peers, users: [] };

console.log("\n[4] the paste: the sending panel's key, once");
ESC = { u4: { unlock_by_sk: s4, token_by_sk: await wA(enc.encode(T4)) }, u3: { unlock_by_sk: s3 } };
peers.length = 0; peers.push({ id: "p4", user_id: "u4", targets: [{ node: "n1" }] });
BLOBS = { p4: { sec: await blob(U4, { k: "PRIV4" }), user_id: "u4" } };
Store.nodes = [];
await C.subTakeOver();
check("on a panel no node came to by a transfer, a slot its key cannot open is its own under a replaced key — not another panel's",
      !C.takeOver.left.length && ESC.u4.unlock_by_sk === s4, C.takeOver);
Store.nodes = nodesWas;
await C.subTakeOver();
check("a slot with no note (moved on 1.8.12) is counted, not touched", C.takeOver.left.join() === "u4" && ESC.u4.unlock_by_sk === s4);
const wrong = await C.subTakeOver(b64(rnd()));
check("a key that opens nothing says so, and changes nothing", wrong.opened === 0 && ESC.u4.unlock_by_sk === s4, wrong);
let refused = false; try { await C.subTakeOver("my panel password"); } catch (_) { refused = true; }
check("…a password is not taken for a key", refused);
const r4 = await C.subTakeOver(b64(SKA));
check("the sending panel's key takes it over: B's key now opens the same unlock key, and its config", r4.opened === 1
      && same(await opens(kB, ESC.u4.unlock_by_sk), U4) && !!(await opens(await aes(U4), BLOBS.p4.sec)), ESC.u4);
check("…and its token", dec.decode(await opens(kB, ESC.u4.token_by_sk) || new Uint8Array()) === T4);
check("…nothing is left, and B's own slot never moved", !C.takeOver.left.length && ESC.u3.unlock_by_sk === s3);

console.log("\n[5] the sending panel's pre-flight row");
const rowsOf = d => {
  const out = { kept: [], lost: [] };
  const walk = (v, box) => {
    if (v == null || typeof v !== "object") return;
    if (Array.isArray(v)) return v.forEach(x => walk(x, box));
    const cls = (v.props && v.props.class) || "";
    const b = /notice ok/.test(cls) ? "kept" : /notice warn/.test(cls) ? "lost" : box;
    if (/ifrow/.test(cls)) { const l = ((v.props.children || [])[0] || {}).props; out[b].push(String((l && l.children) || "")); }
    walk(v.props && v.props.children, b);
  };
  walk(SC.TransferOutcome({ d, preview: true }), "");
  return out;
};
const base = { escrow: ["u1", "u2"], users: ["u1", "u2"], peers: 2, blobs: 2 };
const go = rowsOf({ ...base, target: { url: "https://b.example", vault_pub: "VP", verified: true } });
check("the other panel has a vault and is reached over HTTPS with a publicly trusted certificate: the keys row is in «What moves»",
      go.kept.some(t => /encryption keys/.test(t)) && !go.lost.some(t => /encryption keys/.test(t)), go);
for (const [why, tgt, re] of [["has a self-signed certificate", { url: "https://b.example", vault_pub: "VP" }, /self-signed/],
                              ["has no vault, or one not unlocked since its update", { url: "https://b.example", vault_pub: "", verified: true }, /isn't set up, or hasn't been unlocked/],
                              ["is older", { url: "https://b.example", vault_pub: null, verified: true }, /is older/],
                              ["is reached over plain HTTP", { url: "http://b.example", vault_pub: "VP" }, /plain HTTP/]]) {
  const r = rowsOf({ ...base, target: tgt });
  check(`…it ${why}: the row is in «Worth knowing», saying so`, r.lost.some(t => re.test(t)) && !r.kept.some(t => /encryption keys/.test(t)), r);
}
const sl = rowsOf({ ...base, sub_links: ["u1"], target: { url: "https://b.example", vault_pub: "VP" } });
check("the links users already hold (operator, 12-16): «Worth knowing» says to re-send them only if the other panel's address differs, or to point this one there",
      sl.lost.some(t => /already hold/.test(t) && /If the other panel's is different/.test(t) && /old links keep working/.test(t))
      && !sl.kept.some(t => /subscription address/.test(t)), sl);
const tails = d => { const out = []; const walk = v => { if (v == null || typeof v !== "object") return; if (Array.isArray(v)) return v.forEach(walk);
  for (const c of [].concat((v.props && v.props.children) || [])) if (typeof c === "string" && /keeps running throughout/.test(c)) out.push(c);
  walk(v.props && v.props.children); }; walk(SC.TransferOutcome({ d, preview: true })); return out.join(" "); };
check("…and then «What moves» promises only the configs, not that nothing has to be re-sent; with no links, the line is as before",
      /configs your users hold don't have to be re-sent/.test(tails({ ...base, sub_links: ["u1"], target: { url: "https://b.example", vault_pub: "VP" } }))
      && /nothing your users hold has to be re-sent/.test(tails({ ...base, target: { url: "https://b.example", vault_pub: "VP" } })));
const none = rowsOf({ ...base, escrow: [], target: { url: "https://b.example", vault_pub: "VP" } });
check("no keys to move: no row either way", ![...none.kept, ...none.lost].some(t => /encryption keys/.test(t)), none);

console.log("\n[6] the heal after an unlock: one read of the users, the take-over pass's");
let reads = 0;
const _su = api.subUsers;
api.subUsers = async () => { reads++; return _su(); };
VAULT = { exists: true, ivk_pub: ivkPub, ivk_priv_by_sk: await C.subEnc(kB, ivkPriv) };
ESC = { u10: { unlock_by_sk: await wB(rnd()) } };
peers.length = 0; BLOBS = {};
C.subForget(); await C.subUnlockWithKey(b64(SKB));
for (let i = 0; i < 10; i++) await tick();                     // the unlock's own heal, done
reads = 0; await C.subAutoHeal();
check("nothing to take over: the whole heal reads the users once", reads === 1, reads);
const U12 = rnd(), s12 = await wA(U12);
ESC.u12 = { unlock_by_sk: s12, xfer: [await arr(s12, await seal("u12", U12))] };
reads = 0; await C.subAutoHeal();
check("…one taken over: the heal reads them again after it, since the take-over changed them",
      reads === 2 && ESC.u12.unlock_by_sk !== s12 && !ESC.u12.xfer, { reads, u12: ESC.u12 });
api.subUsers = _su;

console.log("\n[7] around a pass");
api.subUsers = async () => null; C.subUsersForget();
const ru = await C.subTakeOver(b64(SKA));
check("the users could not be read: the pass says so — not «that key opens nothing»", ru.unread === true, ru);
let sealThrew = null; try { await C.sealUsersFor(ivkPub, ["u1"]); } catch (e) { sealThrew = e; }
check("…and the sending side stops rather than moving the node without the keys its check promised", !!sealThrew);
api.subUsers = _su;
const _apply = Store.apply; Store.apply = () => {};            // the row error is written to the Store; nothing to re-derive here
// a pass in flight: a publish waits for it, and finds the user's key this vault's
const US = rnd(), sUS = await wA(US);
ESC = { uS: { unlock_by_sk: sUS, xfer: [await arr(sUS, await seal("uS", US))] } };
Store.recon = { peers: [{ id: "s1", user_id: "uS" }], users: [] }; BLOBS = {};
const inFlight = C.subTakeOver();
const eS = await C.subMaybePublish("uS", "s1", "PRIVS", "");
await inFlight;
check("a publish made while a pass is taking the user over waits for it, and is stored under the user's key",
      !eS && BLOBS.s1 && JSON.parse(dec.decode(await opens(await aes(US), BLOBS.s1.sec) || enc.encode("{}"))).k === "PRIVS", { eS, b: BLOBS.s1 });
// a device made for a moved user before the take-over: not stored, and stored by the take-over (it waited in this tab)
const UM = rnd(), sUM = await wA(UM);
ESC = { uM: { unlock_by_sk: sUM, xfer: [await arr(sUM)] } };
Store.recon = { peers: [{ id: "m1", user_id: "uM" }], users: [] }; BLOBS = {};
await C.subTakeOver();
const eM = await C.subMaybePublish("uM", "m1", "PRIVM", "PSKM");
check("a device made for a moved user before the take-over is not stored, and its row says why", /still sealed/.test(eM || "") && !BLOBS.m1, eM);
await C.subTakeOver(b64(SKA));
for (let i = 0; i < 5; i++) await tick();
const m1 = BLOBS.m1 && await opens(await aes(UM), BLOBS.m1.sec);
check("…the take-over stores it", !!m1 && JSON.parse(dec.decode(m1)).k === "PRIVM", BLOBS.m1);
// a big pass: ten users by name, the rest as one row
ESC = {}; Store.recon = { peers: [], users: [] }; BLOBS = {}; QUIET = []; SUMMARY = [];
for (let i = 0; i < 12; i++) { const s = await wA(rnd()); ESC["b" + i] = { unlock_by_sk: s, xfer: [await arr(s)] }; }
const rb = await C.subTakeOver(b64(SKA));
check("a pass that takes over 12 users logs 10 by name and the other 2 as one row", rb.took === 12 && QUIET.length === 2
      && SUMMARY.join() === "2", { took: rb.took, quiet: QUIET.length, SUMMARY });
const ck = V.evClick({ kind: "user", id: "", verb: "Took over more users' encryption keys" });
check("…that row names no user: it opens Users, with no one to reveal", !!ck && ck.href === "#/users" && !ck.on, ck);
Store.apply = _apply; Store.recon = { peers, users: [] };
// a vault made before 1.4.0, interface-key escrow never on: no key pair for a transfer's keys to be sealed to — one at unlock
const MINTS = [], _post = api.post;
api.post = async (u, b) => { if (u === "/api/sub/ivk") { MINTS.push(b); return { ok: true, data: {} }; } return _post.call(api, u, b); };
VAULT = { exists: true };
C.subForget(); await C.subUnlockWithKey(b64(SKB)); await tick();
const m0 = MINTS[0] || {};
check("a vault with no key pair gets one at unlock — its private half sealed under the vault key, escrow left as it is",
      MINTS.length === 1 && m0.mint === true && !("enabled" in m0) && (await opens(kB, m0.ivk_priv_by_sk) || []).length === 32, MINTS);
VAULT = { exists: true, ivk_pub: ivkPub, ivk_priv_by_sk: await C.subEnc(kB, ivkPriv) };
C.subForget(); await C.subUnlockWithKey(b64(SKB)); await tick();
check("…and a vault that has one is left alone", MINTS.length === 1, MINTS.length);
api.post = _post;
// config storage off: no stored configs and no links (the panel refuses subscriptions without it) — nothing to take over for
const UO = rnd(), sUO = await wA(UO);
ESC = { uO: { unlock_by_sk: sUO, xfer: [await arr(sUO)] } };
Store.storeMode = "off";
const ro = await C.subTakeOver();
check("with config storage off a pass takes nothing over and announces no one as sealed by another panel",
      ro.took === 0 && !C.sealedElsewhere("uO") && !C.takeOver.left.length, { ro, left: C.takeOver.left });
Store.storeMode = "encrypted";
await C.subTakeOver();
check("…and with it on, the same arrival is announced", C.sealedElsewhere("uO"), C.takeOver.left);

console.log("\n[8] a link changed on the other panel after the user came here");
const L = {}, LW = {}, sha = t => C.sha256hex(t);
for (const u of ["k1", "k2", "k3", "k4", "k5", "k6", "k7", "k8"]) { L[u] = rnd(); LW[u] = await wA(L[u]); }
const link = async (t, at = 200) => ({ at, sha: await sha(t), enabled: true, token_by_sk: await wA(enc.encode(t)) });
const own = async (u, xfer, at = 100) => ({ unlock_by_sk: await wB(L[u]), token_by_sk: await wB(enc.encode("old-" + u)), rotated: at, xfer: [xfer] });
const setup = async () => { ESC = {
  k1: await own("k1", { ...await arr(LW.k1, await seal("k1", L.k1, "new-k1")), link: await link("new-k1") }),
  k2: { unlock_by_sk: LW.k2, token_by_sk: await wA(enc.encode("old-k2")), rotated: 100,
        xfer: [{ ...await arr(LW.k2, await seal("k2", L.k2, "new-k2")), link: await link("new-k2") }] },
  k3: await own("k3", { ...await arr(LW.k3, await seal("k3", rnd(), "forged")), link: await link("forged") }),           // another key
  k4: await own("k4", { ...await arr(LW.k4), link: await link("new-k4") }, 300),       // changed here since: nothing to open or to paste
  k5: await own("k5", { ...await arr(LW.k5, await seal("k5", L.k5)), link: { at: 200, sha: "" } }),                      // turned off there
  k6: await own("k6", { ...await arr(LW.k6), link: await link("new-k6") }),                                              // no sealed copy
  k7: await own("k7", { ...await arr(LW.k7, await seal("k7", L.k7, "not-the-noted-one")), link: await link("new-k7") }),
}; BLOBS = {}; LINKED = {}; };
Store.recon = { peers: [], users: [] };
await setup();
const tokenOf = async u => dec.decode(await opens(kB, (ESC[u] || {}).token_by_sk) || new Uint8Array());
await C.subTakeOver();
check("this vault's own slot: the changed link is set, its token under this vault's key, and the note goes",
      await tokenOf("k1") === "new-k1" && LINKED.k1 === await sha("new-k1") && !ESC.k1.xfer && same(await opens(kB, ESC.k1.unlock_by_sk), L.k1), ESC.k1);
check("…with its slot, when that is taken over in the same pass", await tokenOf("k2") === "new-k2" && LINKED.k2 === await sha("new-k2")
      && same(await opens(kB, ESC.k2.unlock_by_sk), L.k2), ESC.k2);
check("⚠️ an arrival that holds another key sets no link — only its note goes", await tokenOf("k3") === "old-k3" && !("k3" in LINKED) && !ESC.k3.xfer, ESC.k3);
check("⚠️ a link changed here since stays, and nobody is asked for a key for the older one", await tokenOf("k4") === "old-k4" && !("k4" in LINKED)
      && !ESC.k4.xfer && !C.linkElsewhere("k4"), ESC.k4);
check("a link turned off there goes off here", LINKED.k5 === "" && !ESC.k5.token_by_sk && !ESC.k5.xfer, ESC.k5);
check("with no sealed copy, or one that is not the link noted, nothing is set and the user is listed for the paste — not as sealed",
      await tokenOf("k6") === "old-k6" && await tokenOf("k7") === "old-k7" && C.takeOver.links.join() === "k6,k7" && C.linkElsewhere("k6")
      && !C.sealedElsewhere("k6") && !C.takeOver.left.length, C.takeOver);
const r8 = await C.subTakeOver(b64(SKA));
check("…the sending panel's key pasted sets both", r8.opened === 2 && r8.took === 2 && await tokenOf("k6") === "new-k6"
      && await tokenOf("k7") === "new-k7" && !C.takeOver.links.length, { r8, links: C.takeOver.links });
// back home, never taken over there, the link changed there: the slot is this vault's own wrap, the token is under the other's key
const s8h = await wB(L.k8);
ESC = { k8: { unlock_by_sk: s8h, token_by_sk: await wB(enc.encode("old-k8")), rotated: 100, xfer: [{ ...await arr(s8h), link: await link("new-k8") }] } };
await C.subTakeOver();
check("home again under this vault's own wrap: the changed link waits for the paste", C.linkElsewhere("k8") && !!ESC.k8.xfer, ESC.k8);
await C.subTakeOver(b64(SKA));
check("…and is set by it", await tokenOf("k8") === "new-k8" && !ESC.k8.xfer && !C.takeOver.links.length, ESC.k8);

// the key opens from the sealed copy, the newer link that came without one does not (its panel's vault was locked at the second transfer)
L.k9 = rnd(); LW.k9 = await wA(L.k9);
ESC = { k9: { unlock_by_sk: LW.k9, token_by_sk: await wA(enc.encode("old-k9")), rotated: 100,
              xfer: [{ ...await arr(LW.k9, await seal("k9", L.k9, "old-k9")), link: await link("new-k9") }] } };
await C.subTakeOver();
check("⚠️ a newer link that cannot be opened does not hold back the user's key: the key is taken over, the link waits for the paste",
      same(await opens(kB, ESC.k9.unlock_by_sk) || [], L.k9) && await tokenOf("k9") === "old-k9" && (ESC.k9.xfer || []).length === 1
      && C.linkElsewhere("k9") && !C.sealedElsewhere("k9"), { esc: ESC.k9, t: C.takeOver });
await C.subTakeOver(); check("…the next pass leaves it so", C.linkElsewhere("k9") && !!ESC.k9.xfer, C.takeOver);
await C.subTakeOver(b64(SKA));
check("…and the paste sets it", await tokenOf("k9") === "new-k9" && !ESC.k9.xfer && !C.takeOver.links.length, ESC.k9);

// the link row's own advice: change the link here instead
Object.assign(api, { subUserRotate: async () => ({ ok: true }), subUserEnable: async () => ({ ok: true }), subUserDisable: async () => ({ ok: true }) });
C.takeOver.links = ["r1", "r2", "r3", "r4"];
await C.subRotateUser("r1"); await C.subDisableUser("r2"); await C.subEnableUser("r3");
check("⚠️ a link rotated, turned off or made here is no longer shown as changed elsewhere (the row shows the new link)", C.takeOver.links.join() === "r4", C.takeOver.links);

done(!!PLANT, PLANT);
