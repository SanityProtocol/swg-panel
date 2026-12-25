/* crypto.js — key material, the encryption vault, and everything a client config is made of.
 *
 * LAYER 2 (see docs/APP-JS-SPLIT-PLAN.md). Imports util / store / ui / turn-catalog.
 *
 * The custody rule this module exists to keep: peer keypairs are generated HERE, in the browser. The
 * private key goes into the config and the QR and never reaches the panel — the server only ever sees a
 * public key, an assigned IP, and (when subscriptions are on) an AES-GCM blob it cannot read. Everything
 * that could break that rule is in this one file: genKeys, the subscription vault (PBKDF2 + AES-GCM), the
 * interface-key sealed box (X25519 -> HKDF -> keystream XOR + HMAC), config assembly and the QR encoder.
 *
 * VaultPromptSheet comes with it. ensureVaultUnlocked has to raise that prompt, so leaving the sheet in a
 * screen module would mean this layer importing upward — the vault's own UI belongs to the vault.
 */

import { b64, esc, url, tkey } from "./util.js";
import { T, Tsplit, srvText, plural } from "./i18n.js";
import { Store, api, bus } from "./store.js";
import { Ic, Sheet, Panel, toast, copy, closeModal, pushModal } from "./ui.js";
import { turnFork, turnForkList, forkLabel } from "./turn-catalog.js";
import { h, Fragment } from "preact";
import { useState, useEffect, useRef, useMemo } from "preact/hooks";
import htm from "htm";

const html = htm.bind(h);

// ───────────────────────── crypto + config (in-browser; private key never leaves) ─────────────────────────
// Web Crypto exists only in a SECURE CONTEXT — https://, or http:// on localhost/127.0.0.1. Anywhere else
// `crypto.subtle` is undefined, and every key operation below dies with a bare
// "can't access property generateKey, crypto.subtle is undefined", which reads as a panel bug rather than
// "you are on plain http". swgSub has guarded this since it shipped; the panel never did. One named check
// here covers every call site, because they all start by needing subtle.
export function cryptoReady() { return !!(window.crypto && window.crypto.subtle); }
export function assertCrypto() {
  if (!cryptoReady()) throw new Error(T("This panel needs a secure connection: your browser only provides the Web Crypto it uses to generate keys over https:// (or http://localhost). Reach the panel over https://, or tunnel it to http://127.0.0.1."));
}
export async function genKeys() {
  assertCrypto();
  const kp = await crypto.subtle.generateKey({ name: "X25519" }, true, ["deriveBits"]);
  const raw = new Uint8Array(await crypto.subtle.exportKey("raw", kp.publicKey));
  const pk8 = new Uint8Array(await crypto.subtle.exportKey("pkcs8", kp.privateKey));
  return { pub: b64(raw), priv: b64(pk8.slice(-32)) };
}
export function genPSK() { const b = new Uint8Array(32); crypto.getRandomValues(b); return b64(b); }

// ── subscription vault crypto — all client-side (AES-GCM + PBKDF2 via WebCrypto). The panel only ever
//    receives wrapped/ciphertext blobs it can't read. See swg-panel-server's subscriptions helper block. ──
export const SUB_CHECK = "swg-sub-v1";   // known plaintext → lets the browser verify it unwrapped the vault correctly
export async function subWrapKey(password, saltBytes) {   // password → AES key, via PBKDF2 (never leaves the browser)
  const base = await crypto.subtle.importKey("raw", new TextEncoder().encode(password), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", salt: saltBytes, iterations: 200000, hash: "SHA-256" },
    base, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}
export async function subEnc(key, bytes) {   // → base64( iv(12) ‖ ciphertext )
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, bytes));
  const out = new Uint8Array(12 + ct.length); out.set(iv); out.set(ct, 12); return b64(out);
}
export async function subDec(key, b64s) {    // base64(iv‖ct) → bytes; throws on wrong key / tamper (GCM auth)
  const all = _b64ToBytes(b64s); return new Uint8Array(await crypto.subtle.decrypt({ name: "AES-GCM", iv: all.slice(0, 12) }, key, all.slice(12)));
}
// Wrap the SK under a password → the request body for the vault's single keyslot.
export async function subSlotBody(password, skBytes) {
  const salt = crypto.getRandomValues(new Uint8Array(16));
  const wk = await subWrapKey(password, salt);
  return { salt: b64(salt), sk_by_pw: await subEnc(wk, skBytes),
           sk_check: await subEnc(wk, new TextEncoder().encode(SUB_CHECK)) };
}
// First-time setup: mint the Subscription Key, wrap it with the password (convenience cache), store the
// wrapped form + a verifier. Returns the SK (base64) to SHOW ONCE — it is never sent to the server in the clear.
// That shown key is the ONLY way back in if the password is ever reset outside the panel (swg-passwd), so it is
// surfaced on every path that creates a vault — and stays revealable from Settings while the vault is unlocked.
export async function subVaultCreate(password) {
  const sk = crypto.getRandomValues(new Uint8Array(32));
  const skKey = await _importAes(sk, ["encrypt", "decrypt"]);
  const r = await api.subVaultSet({ ...await subSlotBody(password, sk),
    fresh: true,   // a NEW SK → the server drops the now-undecryptable escrow keypair
    // SK self-verifier (encrypted UNDER the SK) so a cached SK can be validated against THIS vault on boot —
    // a stale cache left over from a previous (reset) vault is then detected + discarded, never trusted.
    sk_verify: await subEnc(skKey, new TextEncoder().encode(SUB_CHECK)) });
  if (!r || r.ok === false) throw new Error(srvText(r) || T("couldn't save the vault"));
  _subSK = skKey;                                          // unlock immediately with the NEW SK (replaces any stale cache)
  try { sessionStorage.setItem(_SK_CACHE, b64(sk)); } catch (_) {}
  try { await ivkSetEscrow(true); } catch (_) {}          // interface-key escrow ON by default — a fresh box vaults its interface keys from first setup
  return b64(sk);
}

// Two small subscription-aware view helpers. They live with the vault because both answer a question
// only this module can: is the subscription feature on, and what is this user's subscription record.
// A user's subscription record from the cached status map: undefined=loading · null=none/feature-off · object.
export function useSubRec(userId) {
  const [rec, setRec] = useState(undefined);
  useEffect(() => { let ok = true;
    if (!subFeatureOn() || !userId) { setRec(null); return; }
    subUsersMap().then(m => { if (ok) setRec(m[userId] || null); }).catch(() => { if (ok) setRec(null); });
    return () => { ok = false; }; }, [userId, Store.configEpoch]);
  return rec;
}
// Standout reassurance for "you'll need to re-distribute the configs" warnings: interface / turn-proxy
// IP/port/endpoint changes are NOT baked into the encrypted blob (only the private key + PSK are), so every
// subscription page re-renders the corrected config on its own. Renders nothing when subscriptions are off.
export function SubAutoNote() {
  if (!subFeatureOn()) return null;
  return html`<div class="sub-auto"><${Ic} i="check"/><span><b>${T("Subscribed users need nothing")}</b>${T(" — their subscription page serves the corrected config automatically; only manually-shared QR codes / configs need re-distributing.")}</span></div>`;
}


// ── Subscription Key session cache + the token/URL/blob operations that ride on it ──
// The Subscription Key (SK) is unwrapped from the vault ONCE per session with the login password
// (the "convenience cache") and held only in memory as an AES-GCM key — never persisted, never sent
// to the server. Every per-user secret (the unlock-key, the URL token, each peer's config) is wrapped
// with it in the browser; the panel only ever stores ciphertext it can't read.
export const b64url = u => b64(u).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
export async function sha256hex(s) {
  const d = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, "0")).join("");
}
const _importAes = (bytes, uses) => crypto.subtle.importKey("raw", bytes, { name: "AES-GCM" }, false, uses);

// ── interface-key vault (P4): X25519 sealed-box (ECDH → HKDF → keystream-XOR + HMAC), byte-identical to
//    swg-noded's pure-stdlib implementation, so a node seal opens here and a browser seal opens on the node.
//    Lets a FULLY-WIPED node restore its interface cleanly — the panel only ever relays ciphertext. ──
const _X25519_PKCS8 = new Uint8Array([0x30, 0x2e, 0x02, 0x01, 0x00, 0x30, 0x05, 0x06, 0x03, 0x2b, 0x65, 0x6e, 0x04, 0x22, 0x04, 0x20]);
async function _ivkHkdf(ikm, salt, infoStr, len) {
  const k = await crypto.subtle.importKey("raw", ikm, "HKDF", false, ["deriveBits"]);
  return new Uint8Array(await crypto.subtle.deriveBits({ name: "HKDF", hash: "SHA-256", salt, info: new TextEncoder().encode(infoStr) }, k, len * 8));
}
export async function ivkSeal(pubB64, plaintext) {   // seal bytes to an X25519 public key → {eph, ct, mac}
  const eph = await crypto.subtle.generateKey({ name: "X25519" }, true, ["deriveBits"]);
  const ephPub = new Uint8Array(await crypto.subtle.exportKey("raw", eph.publicKey));
  const pub = await crypto.subtle.importKey("raw", _b64ToBytes(pubB64), { name: "X25519" }, false, []);
  const shared = new Uint8Array(await crypto.subtle.deriveBits({ name: "X25519", public: pub }, eph.privateKey, 256));
  const ks = await _ivkHkdf(shared, ephPub, "swg-ivk-enc", plaintext.length);
  const mk = await _ivkHkdf(shared, ephPub, "swg-ivk-mac", 32);
  const ct = plaintext.map((b, i) => b ^ ks[i]);
  const mkKey = await crypto.subtle.importKey("raw", mk, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const macIn = new Uint8Array(ephPub.length + ct.length); macIn.set(ephPub); macIn.set(ct, ephPub.length);
  const mac = new Uint8Array(await crypto.subtle.sign("HMAC", mkKey, macIn));
  return { eph: b64(ephPub), ct: b64(ct), mac: b64(mac) };
}
export async function ivkUnseal(privRaw, blob) {     // open a {eph, ct, mac} blob with a raw 32-byte X25519 private key
  const pkcs8 = new Uint8Array(_X25519_PKCS8.length + 32); pkcs8.set(_X25519_PKCS8); pkcs8.set(privRaw, _X25519_PKCS8.length);
  const priv = await crypto.subtle.importKey("pkcs8", pkcs8, { name: "X25519" }, false, ["deriveBits"]);
  const ephPub = _b64ToBytes(blob.eph), ct = _b64ToBytes(blob.ct), mac = _b64ToBytes(blob.mac);
  const pub = await crypto.subtle.importKey("raw", ephPub, { name: "X25519" }, false, []);
  const shared = new Uint8Array(await crypto.subtle.deriveBits({ name: "X25519", public: pub }, priv, 256));
  const mk = await _ivkHkdf(shared, ephPub, "swg-ivk-mac", 32);
  const mkKey = await crypto.subtle.importKey("raw", mk, { name: "HMAC", hash: "SHA-256" }, false, ["verify"]);
  const macIn = new Uint8Array(ephPub.length + ct.length); macIn.set(ephPub); macIn.set(ct, ephPub.length);
  if (!(await crypto.subtle.verify("HMAC", mkKey, mac, macIn))) throw new Error(T("vault blob failed its integrity check"));
  const ks = await _ivkHkdf(shared, ephPub, "swg-ivk-enc", ct.length);
  return ct.map((b, i) => b ^ ks[i]);
}
// Enable / disable interface-key escrow. Enabling mints the vault X25519 keypair once (private half SK-wrapped)
// so nodes seal their interface keys PROACTIVELY — the key has to be escrowed BEFORE a wipe. Disabling keeps the
// keypair + blobs (so re-enabling reuses them) and just stops the panel handing nodes the vault key.
// A new vault X25519 key pair: the public half, and the private half wrapped under the SK — minted in the browser.
async function _ivkMint(sk) {
  const kp = await crypto.subtle.generateKey({ name: "X25519" }, true, ["deriveBits"]);
  const pubRaw = new Uint8Array(await crypto.subtle.exportKey("raw", kp.publicKey));
  const pk8 = new Uint8Array(await crypto.subtle.exportKey("pkcs8", kp.privateKey));
  return { ivk_pub: b64(pubRaw), ivk_priv_by_sk: await subEnc(sk, pk8.slice(-32)) };
}
// …and where a vault has none, one at unlock, escrow left as it is: a vault from before 1.4.0 whose interface-key escrow was never
// turned on has no key pair, and another panel seals a transfer's keys to it (docs/TRANSFER-KEYS-PLAN.md). Best-effort.
async function _ivkMintIfMissing(v) {
  try { if (_subSK && v && v.data && v.data.exists && !v.data.ivk_pub) await api.post("/api/sub/ivk", { mint: true, ...await _ivkMint(_subSK) }); } catch (_) {}
}
export async function ivkSetEscrow(enabled) {
  if (!enabled) { const r = await api.post("/api/sub/ivk", { enabled: false }); if (!r || !r.ok) throw new Error(srvText(r) || T("couldn't disable escrow")); return false; }
  const sk = subSKCached(); if (!sk) throw new Error(T("Unlock the Encryption Vault first."));
  let body = { enabled: true };
  const v = await api.subVault();
  if (!(v && v.ok && v.data && v.data.ivk_pub)) body = { ...body, ...await _ivkMint(sk) };   // first enable → mint the keypair in the browser
  const r = await api.post("/api/sub/ivk", body); if (!r || !r.ok) throw new Error(srvText(r) || T("couldn't enable escrow"));
  return true;
}
export async function ivkVaultPriv() {               // the vault X25519 private key (raw 32 bytes), unwrapped under the SK
  const sk = subSKCached(); if (!sk) throw new Error(T("Unlock the vault first."));
  const v = await api.subVault();
  if (!v || !v.ok || !v.data || !v.data.ivk_priv_by_sk) throw new Error(T("No interface-key vault is set up."));
  return await subDec(sk, v.data.ivk_priv_by_sk);
}
// For a vault-sourced missing interface: unseal the escrowed key and RE-seal it to the node's transport key, so
// the panel relays only ciphertext. Returns the sealed_key for /api/iface/recreate, or null if not a vault key.
export async function ivkResealForNode(node, mi) {
  if (!mi || mi.key_source !== "vault") return null;
  if (!subSKCached()) throw new Error(T("Unlock the Encryption Vault first."));
  if (!mi.key_blob) throw new Error(T("No escrowed key is stored for this interface."));
  const tpub = ((Store.stats[node] || {}).transport_pub) || "";
  if (!tpub) throw new Error(T("The node hasn't reported its transport key yet — try again in a few seconds."));
  return await ivkSeal(tpub, await ivkUnseal(await ivkVaultPriv(), mi.key_blob));
}
// ANY escrowed blob → unseal with the operator vault key, re-seal to the node's transport key, so a restore
// relays only ciphertext and the panel never holds the plaintext it is escrowing. This is the whole of the
// browser's role in the escrow: the one place that can open a blob is the one place holding the vault key.
// `missing` names what is absent, so the failure reads as the thing the operator was doing.
export async function ivkResealForNodeBlob(node, keyBlob, missing) {
  if (!subSKCached()) throw new Error(T("Unlock the Encryption Vault first."));
  if (!keyBlob || !keyBlob.ct) throw new Error(missing || T("No escrowed key is stored for this."));
  const tpub = ((Store.stats[node] || {}).transport_pub) || "";
  if (!tpub) throw new Error(T("The node hasn't reported its transport key yet — try again in a few seconds."));
  return await ivkSeal(tpub, await ivkUnseal(await ivkVaultPriv(), keyBlob));
}
// A WDTT server's escrowed identity (owner pw + wg-keys.dat). Same dance, its own sentence.
export async function wdttResealForNode(node, keyBlob) {
  return await ivkResealForNodeBlob(node, keyBlob, T("No escrowed identity is stored for this WDTT server."));
}

let _subSK = null;                       // the unwrapped encryption key (CryptoKey), cached for this session
const _SK_CACHE = "swg_ck";              // key-cache: sessionStorage always (tab-scoped); ALSO localStorage when the
const _SK_PERSIST = "swg_ck_keep";       // operator opts into "keep this device unlocked" (survives a browser restart).
export function subSKCached() { return _subSK; }
// Is device-persist opted in on THIS device? When on, the raw key also lives in localStorage so a cookie-only
// login (browser restart, no password typed) can restore it — the same convenience the auth cookie already gives,
// still 100% client-side (the server never receives the key; localStorage, unlike a cookie, is never transmitted).
export function subPersistOn() { try { return localStorage.getItem(_SK_PERSIST) === "1"; } catch (_) { return false; } }
export function subSetPersist(on) {
  try {
    if (on) { localStorage.setItem(_SK_PERSIST, "1"); const b = sessionStorage.getItem(_SK_CACHE); if (b) localStorage.setItem(_SK_CACHE, b); }
    else { localStorage.removeItem(_SK_PERSIST); localStorage.removeItem(_SK_CACHE); }
  } catch (_) {}
}
export function subForget() { _subSK = null; try { sessionStorage.removeItem(_SK_CACHE); localStorage.removeItem(_SK_CACHE); } catch (_) {} }   // drop the key from memory + both stores (logout / password change / lock)
// Operator-initiated lock (header padlock): drop the cached key so subscription-affecting actions prompt for it
// again — for re-locking on a shared machine, and to exercise the unlock prompt. Also turns OFF device-persist (an
// explicit lock means "stop keeping this device unlocked"), clears the heal skip-set so a later unlock re-checks
// every user, and bumps configEpoch so open QR views fall back to the unlock bar.
export function lockVault() {
  subForget();
  try { localStorage.removeItem(_SK_PERSIST); } catch (_) {}
  try { for (const k in _healTried) delete _healTried[k]; } catch (_) {}
  takeOver.left = []; takeOver.links = []; takeOver.orphan = false; takeOver.from = [];   // nothing to tell with a locked vault
  Store.configEpoch++; bus.emit();
  try { toast(T("Encryption Vault locked on this device."), "ok"); } catch (_) {}
}
// Restore the session convenience cache after a reload (login reloads the page). Raw key bytes live in
// sessionStorage — tab-scoped, cleared on logout, never sent to the server; the deliberate convenience-cache
// tradeoff so a normal login auto-unlocks config encryption without re-typing the password.
export async function subBootRestore() {
  if (_subSK) return;
  // localStorage first (device-persist survives a browser restart / cookie-only login), then sessionStorage (tab).
  let s = null; try { s = localStorage.getItem(_SK_CACHE) || sessionStorage.getItem(_SK_CACHE); } catch (_) {}
  if (!s) return;
  try { sessionStorage.setItem(_SK_CACHE, s); } catch (_) {}   // mirror into the tab cache so the rest of the code path is unchanged
  try {
    const key = await _importAes(_b64ToBytes(s), ["encrypt", "decrypt"]);
    const v = await api.subVault();
    if (!v || !v.ok || !v.data || !v.data.exists) { subForget(); return; }   // vault gone (reset) → the cache is stale
    if (v.data.sk_verify) {                                                    // validate the cache matches THIS vault's SK
      let ok = false;
      try { ok = new TextDecoder().decode(await subDec(key, v.data.sk_verify)) === SUB_CHECK; } catch (_) {}
      if (!ok) { subForget(); return; }                                       // stale SK (a different/reset vault) → discard, never trust
    }
    _subSK = key;
    _ivkMintIfMissing(v);
  } catch (_) { subForget(); }
}
// Unwrap the SK from the vault with the panel password → cache it.
export async function subUnlock(password) {
  const v = await api.subVault();
  if (!v || v.ok === false || !v.data || !v.data.exists) throw new Error(T("Config encryption isn't set up yet."));
  const wk = await subWrapKey(password, _b64ToBytes(v.data.salt));
  let skBytes;
  try {
    if (new TextDecoder().decode(await subDec(wk, v.data.sk_check)) !== SUB_CHECK) throw new Error("bad");
    skBytes = await subDec(wk, v.data.sk_by_pw);        // GCM auth fails here on a wrong password
  } catch (_) { throw new Error(T("That password didn't unlock the Encryption Vault.")); }
  _subSK = await _importAes(skBytes, ["encrypt", "decrypt"]);
  try { sessionStorage.setItem(_SK_CACHE, b64(skBytes)); if (subPersistOn()) localStorage.setItem(_SK_CACHE, b64(skBytes)); } catch (_) {}   // tab cache; also localStorage when device-persist is opted in
  // self-heal: give an older vault (pre-sk_verify) an SK self-verifier so a cached SK can be validated on boot.
  if (!v.data.sk_verify) {
    try { await api.subVaultSet({ salt: v.data.salt, sk_by_pw: v.data.sk_by_pw, sk_check: v.data.sk_check,
      sk_verify: await subEnc(_subSK, new TextEncoder().encode(SUB_CHECK)) }); } catch (_) {}   // the wrap is resent verbatim — the server merges, so the escrow keypair survives
  }
  _ivkMintIfMissing(v);
  const pass = subTakeOver(); pass.catch(() => {});   // a transfer's keys first: a publish below, or a transfer's sealing, waits for it
  try { subFlushPending(); } catch (_) {}   // save anything the operator skipped earlier this session (incl. overwriting a stale rotate blob)
  try { subAutoHeal(pass); } catch (_) {}   // key just became available → silently publish anything left unpublished while locked
  return _subSK;
}
// Re-wrap the vault under a NEW panel password so the convenience cache keeps auto-unlocking after a password
// change. The SK itself is unchanged, so every stored config, subscription link and escrowed key stays valid.
// Uses the raw SK from the session cache; returns false if it isn't cached (then the operator unlocks with the
// old password or their encryption key first). Best-effort.
export async function subRewrap(newPassword) {
  let skB64 = null; try { skB64 = sessionStorage.getItem(_SK_CACHE); } catch (_) {}
  if (!skB64 || !newPassword) return false;
  try {
    const v = await api.subVault(); if (!v || !v.ok || !v.data || !v.data.exists) return false;
    const r = await api.subVaultSet(await subSlotBody(newPassword, _b64ToBytes(skB64)));
    return !!(r && r.ok !== false);
  } catch (_) { return false; }
}
// The recovery path: unlock with the ENCRYPTION KEY itself (the value shown once at setup) instead of a password.
// The key IS the SK, so there's nothing to unwrap — it's validated against sk_verify, which is encrypted UNDER the
// SK, proving the pasted key belongs to THIS vault before anything trusts it. Used when the panel password was
// reset out of band (swg-passwd) and no password opens the vault any more.
export async function subUnlockWithKey(keyB64) {
  const raw = String(keyB64 || "").trim();
  let bytes; try { bytes = _b64ToBytes(raw); } catch (_) { throw new Error(T("That doesn't look like an encryption key.")); }
  if (bytes.length !== 32) throw new Error(T("That doesn't look like an encryption key."));
  const v = await api.subVault();
  if (!v || v.ok === false || !v.data || !v.data.exists) throw new Error(T("Config encryption isn't set up yet."));
  const key = await _importAes(bytes, ["encrypt", "decrypt"]);
  if (v.data.sk_verify) {   // vaults created before sk_verify existed can't be checked — accept, subAutoHeal sorts it out
    let ok = false;
    try { ok = new TextDecoder().decode(await subDec(key, v.data.sk_verify)) === SUB_CHECK; } catch (_) {}
    if (!ok) throw new Error(T("That key doesn't match this panel's Encryption Vault."));
  }
  _subSK = key;
  try { sessionStorage.setItem(_SK_CACHE, b64(bytes)); if (subPersistOn()) localStorage.setItem(_SK_CACHE, b64(bytes)); } catch (_) {}
  _ivkMintIfMissing(v);
  const pass = subTakeOver(); pass.catch(() => {});   // as subUnlock: a transfer's keys first
  try { subFlushPending(); } catch (_) {}
  try { subAutoHeal(pass); } catch (_) {}
  return _subSK;
}
// Does this string look like an encryption key (base64 of 32 bytes) rather than a password? Used by the prompts
// that accept either, so one field can take both without making the operator pick a mode.
export function looksLikeVaultKey(s) { return /^[A-Za-z0-9+/_-]{43}=?$/.test(String(s || "").trim()); }
// The cached encryption key, base64 — for showing it to the operator. Null when the vault is locked.
export function subKeyB64() { try { return subSKCached() ? sessionStorage.getItem(_SK_CACHE) : null; } catch (_) { return null; } }

// Enable a user's subscription: mint a fresh 256-bit URL token, and REUSE the user's existing unlock-key if
// they already hold one (their encrypted-config blobs are encrypted under it — minting a fresh key would orphan
// them); only mint a fresh unlock-key for a brand-new escrow. Returns {token, unlockKeyB64} for the URL. SK unlocked.
export async function subEnableUser(uid) {
  const sk = subSKCached(); if (!sk) throw new Error(T("Unlock the Encryption Vault first."));
  const token = b64url(crypto.getRandomValues(new Uint8Array(32)));   // the URL path segment (opaque, 256-bit)
  const rec = (await subUsersMap(true))[uid];
  let unlockBytes, unlock_by_sk;
  if (rec && rec.unlock_by_sk) { unlockBytes = await subDec(sk, rec.unlock_by_sk); unlock_by_sk = rec.unlock_by_sk; }
  else { unlockBytes = crypto.getRandomValues(new Uint8Array(32)); unlock_by_sk = await subEnc(sk, unlockBytes); }
  const r = await api.subUserEnable({
    user_id: uid, token_sha: await sha256hex(token),
    unlock_by_sk,
    token_by_sk: await subEnc(sk, new TextEncoder().encode(token)),
  });
  if (!r || r.ok === false) throw new Error(srvText(r) || T("couldn't enable the subscription"));
  _linkIsHere(uid);
  return { token, unlockKeyB64: b64url(unlockBytes) };
}

// If "auto-generate subscription links for new users" is on, mint the new user's link in the BACKGROUND so
// user creation stays instant. Silently defers when subscriptions are off or the encryption key isn't unlocked
// this session — the link is then created the next time the user is opened with the key unlocked.
export function subAutoGenIfEnabled(userId) {
  if (!userId || !subFeatureOn() || !subSKCached()) return;
  if (!(((Store.panelSettings || {}).subscriptions || {}).auto_generate)) return;
  (async () => { try { await subEnableUser(userId); subUsersForget(); Store.configEpoch++; bus.emit(); } catch (_) {} })();
}

// Rotate a user's URL (kill the old link): fresh token, SAME unlock-key, so existing ciphertext stays valid.
export async function subRotateUser(uid) {
  const sk = subSKCached(); if (!sk) throw new Error(T("Unlock the Subscription Key first."));
  const tokenBytes = crypto.getRandomValues(new Uint8Array(32));
  const token = b64url(tokenBytes);
  const r = await api.subUserRotate({
    user_id: uid, token_sha: await sha256hex(token),
    token_by_sk: await subEnc(sk, new TextEncoder().encode(token)),
  });
  if (!r || r.ok === false) throw new Error(srvText(r) || T("couldn't rotate the URL"));
  _linkIsHere(uid);
  return { token };
}
export async function subDisableUser(uid) { const r = await api.subUserDisable({ user_id: uid }); if (r && r.ok !== false) _linkIsHere(uid); return r; }

// Recover ONLY the unlock-key (CryptoKey, encrypt+decrypt) from a user's escrow — works for a plain
// encrypted-config user (no subscription token) as well as a subscribed one. Used to encrypt/decrypt blobs.
export async function subRecoverUnlock(escRec) {
  const sk = subSKCached(); if (!sk) throw new Error(T("Unlock the Encryption Vault first."));
  if (!escRec || !escRec.unlock_by_sk) throw new Error(T("no encryption key for this user"));
  return _importAes(await subDec(sk, escRec.unlock_by_sk), ["encrypt", "decrypt"]);
}

// Recover a user's {token, unlockKey(CryptoKey), unlockKeyB64} from their escrow record via the SK.
export async function subRecover(escRec) {
  const sk = subSKCached(); if (!sk) throw new Error(T("Unlock the Subscription Key first."));
  if (!escRec || !escRec.unlock_by_sk || !escRec.token_by_sk) throw new Error(T("no subscription for this user"));
  const unlockBytes = await subDec(sk, escRec.unlock_by_sk);
  const token = new TextDecoder().decode(await subDec(sk, escRec.token_by_sk));
  // encrypt (publish a peer's secret) AND decrypt (Show-QR reads the peer's blob back) — same key material.
  return { token, unlockKey: await _importAes(unlockBytes, ["encrypt", "decrypt"]), unlockKeyB64: b64url(unlockBytes) };
}

// The shareable URL base for a user. Canonical source is Access & TLS (access.sub.url); falls back to the
// legacy subscriptions.base_url. Blank → null (operator must set it in Access & TLS). When the public URL
// carries no explicit port, we append the sub's listen port so a directly-reached sub — or one behind
// Cloudflare on an alt HTTPS port like 8443 — links to the right place. 443/80 are scheme defaults → left
// implicit; a reverse proxy that remaps the port overrides this by putting an explicit port in the URL.
// Public URLs (panel / sub) are often typed without a scheme — store them WITH https:// so every link builds
// correctly (and the port logic in subBaseUrl can parse them).
export function normPublicUrl(s) {
  s = (s || "").trim().replace(/\/+$/, "");
  if (!s) return s;
  if (!/^https?:\/\//i.test(s)) s = "https://" + s;
  // drop the scheme-default port so the field shows "host", not "host:443" — the listen port is its own field
  return s.replace(/^(https:\/\/[^/:]+):443\b/i, "$1").replace(/^(http:\/\/[^/:]+):80\b/i, "$1");
}
// The URL always carries its port. In direct TLS the URL's port and the Port field are the SAME socket, so the two
// are kept in sync (typing in one updates the other). These helpers read/write the port in a URL's authority,
// hiding the scheme-default (443/80) so the URL reads clean when it's on the standard port.
export const urlPortOf = s => { const m = /^(?:https?:\/\/)?(?:\[[^\]]+\]|[^/:]+):(\d+)/i.exec((s || "").trim()); return m ? m[1] : ""; };
export function withUrlPort(url, port) {
  let s = (url || "").trim();
  const p = parseInt(port, 10);
  s = s.replace(/^(https?:\/\/)?(\[[^\]]+\]|[^/:]+):\d+/i, "$1$2");   // drop any existing port
  if (!p || p === 443 || p === 80) return s;                          // scheme-default → keep the URL portless
  return s.replace(/^((?:https?:\/\/)?(?:\[[^\]]+\]|[^/:]+))/i, "$1:" + p);
}
// Is an apply-redirect address actually reachable from THIS browser? Probed BEFORE we navigate the whole page
// to a new panel address, so a domain that isn't wired up (DNS / Cloudflare / firewall) doesn't strand the
// operator on a dead page with no feedback. no-cors: a genuine network failure throws; any served response
// (even an error page) resolves — enough to tell "the address exists" from "it doesn't answer at all".
// Build a copy-paste nginx `location` block for a reverse-proxy front end, from a section's public URL (its path
// is the mount) and the service's internal listen host:port (the proxy upstream). 0.0.0.0 bind → dial 127.0.0.1.
// A COMPLETE nginx server block for this service, derived from what's in the form: the public URL gives the
// server_name (domain), the external listen port (a :port in the URL, else 443/80), and the mount path (the
// location); the internal host:port is the proxy upstream. So the operator sees exactly what goes where — not just
// a fragment. `upstreamHost`/`upstreamPort` are the panel's/sub's internal listen (what nginx proxies TO).
export function nginxServerBlock(publicUrl, upstreamHost, upstreamPort) {
  let scheme = "https", domain = "", extPort = 0, path = "";
  try {
    const u = new URL(/^https?:\/\//i.test(publicUrl) ? publicUrl : "https://" + (publicUrl || ""));
    scheme = (u.protocol || "https:").replace(":", "");
    domain = u.hostname || "";
    extPort = u.port ? parseInt(u.port, 10) : 0;    // an explicit :port in the public URL = nginx's external listen port
    path = (u.pathname || "").replace(/\/+$/, "");
  } catch (_) {}
  const ssl = scheme === "https";
  const listenPort = extPort || (ssl ? 443 : 80);
  const loc = (path && path !== "/") ? path + "/" : "/";
  const up = (upstreamHost && upstreamHost.trim() && upstreamHost.trim() !== "0.0.0.0") ? upstreamHost.trim() : "127.0.0.1";
  const upPort = parseInt(upstreamPort, 10) || "";
  const dom = domain || "your.domain";
  const L = [];
  L.push("server {");
  L.push("    listen " + listenPort + (ssl ? " ssl" : "") + ";");   // i18n-keys: generated nginx — file text, copied verbatim
  L.push("    listen [::]:" + listenPort + (ssl ? " ssl" : "") + ";");   // i18n-keys: generated nginx — file text, copied verbatim
  L.push("    server_name " + dom + ";");   // i18n-keys: generated nginx — file text, copied verbatim
  if (ssl) {
    L.push("");
    L.push("    ssl_certificate     /etc/ssl/" + dom + "/fullchain.pem;   # your TLS cert covering " + dom);   // i18n-keys: generated nginx — file text, copied verbatim
    L.push("    ssl_certificate_key /etc/ssl/" + dom + "/privkey.pem;");   // i18n-keys: generated nginx — file text, copied verbatim
  }
  L.push("");
  L.push("    location " + loc + " {");   // i18n-keys: generated nginx — file text, copied verbatim
  L.push("        proxy_pass http://" + up + ":" + upPort + ";   # the panel's internal listen address");   // i18n-keys: generated nginx, not UI
  L.push("        proxy_set_header Host              $http_host;");   // $http_host keeps the PORT — $host strips it, and the address-change confirm compares Host against host:port
  L.push("        proxy_set_header X-Forwarded-For   $remote_addr;");
  L.push("        proxy_set_header X-Forwarded-Proto $scheme;");
  L.push("    }");
  L.push("}");
  return L.join("\n");
}
// ── NixOS: a working configuration for the address this panel is already running ────────────────
// On a declarative host Settings → Access is read-only, so the operator's next move is in another
// file. Showing the module options alone answers "where is this set" but not "what do I write" —
// these render the two arrangements that actually work, with THIS panel's domain, path and internal
// port already in them, so the block can be pasted rather than adapted. The generated Nix is file
// text, never UI copy: it is not translated, exactly like the nginx block above.
export function nixUpstream(host) {
  const h = String(host || "").trim();
  return (h && h !== "0.0.0.0" && h !== "::") ? h : "127.0.0.1";   // a wildcard bind is dialled on loopback
}
function _nixLoc(base) {
  const b = String(base || "").replace(/\/+$/, "");
  return (b && b !== "/") ? b + "/" : "/";
}
export function nixProxyBlock(kind, hosts) {
  // ONE block for however many virtual hosts this panel needs — the panel, and the subscription page
  // when it has an address of its own. Two separate blocks would each carry `services.nginx = { … }`
  // and `security.acme.acceptTerms`, and Nix REFUSES a second definition of the same attribute: an
  // operator pasting both would get an eval error out of a screen that said "a working configuration".
  const hs = (hosts || []).filter(h => h && h.domain);
  if (!hs.length) return "";
  const L = [];
  // A host we are SUGGESTING an address for (subscriptions are on, but nothing has published the
  // page yet) carries the module option that gives it one — a vhost for a domain the panel does not
  // advertise would be a proxy to a page whose links are still empty.
  const sug = hs.filter(h => h.suggest);
  if (sug.length) {
    for (const h of sug) L.push('services.swg-panel.sub.domain = "' + h.domain + '";');   // i18n-keys: generated Nix — file text, copied verbatim
    L.push("");
  }
  if (kind === "caddy") {
    L.push("services.caddy = {");   // i18n-keys: generated Nix — file text, copied verbatim
    L.push("  enable = true;");
    for (const h of hs) {
      const loc = _nixLoc(h.base);
      L.push('  virtualHosts."' + h.domain + '".extraConfig = ' + "''");
      L.push("    reverse_proxy " + (loc === "/" ? "" : loc + "* ") + nixUpstream(h.host) + ":" + (parseInt(h.port, 10) || 8443));
      L.push("  " + "'';");
    }
    L.push("};");
  } else {
    L.push("services.nginx = {");   // i18n-keys: generated Nix — file text, copied verbatim
    L.push("  enable = true;");
    L.push("  recommendedProxySettings = true;");
    for (const h of hs) {
      L.push('  virtualHosts."' + h.domain + '" = {');
      L.push("    enableACME = true;");
      L.push("    forceSSL = true;");
      L.push('    locations."' + _nixLoc(h.base) + '".proxyPass = "http://' + nixUpstream(h.host) + ":" + (parseInt(h.port, 10) || 8443) + '";');
      L.push("  };");
    }
    L.push("};");
  }
  L.push("");
  L.push("security.acme.acceptTerms = true;");
  L.push('security.acme.defaults.email = "you@example.org";');
  L.push("networking.firewall.allowedTCPPorts = [ 80 443 ];");
  return L.join("\n");
}
export function nixDirectTlsBlock(domain, port, base) {
  const dom = String(domain || "").trim() || "panel.example.org";
  const prt = parseInt(port, 10) || 8443;
  const b = String(base || "").replace(/\/+$/, "");
  const L = [];
  L.push("services.swg-panel = {");   // i18n-keys: generated Nix — file text, copied verbatim
  L.push('  host = "0.0.0.0";');
  L.push("  port = " + prt + ";");
  L.push('  domain = "' + dom + '";');
  if (b && b !== "/") L.push('  basePath = "' + b + '";');
  L.push('  useACMEHost = "' + dom + '";');
  L.push("};");
  L.push("");
  L.push("security.acme.acceptTerms = true;");
  L.push('security.acme.certs."' + dom + '" = { email = "you@example.org"; };');
  L.push("networking.firewall.allowedTCPPorts = [ " + prt + " ];");
  return L.join("\n");
}

export function subBaseUrl() {
  const ps = Store.panelSettings || {};
  const sub = (ps.access || {}).sub || {};
  const tlsMode = ((ps.access || {}).tls || {}).mode || "";
  const behindProxy = tlsMode === "" || tlsMode === "skip";   // plain HTTP → a reverse proxy fronts swg-sub on the public port
  let raw = String(sub.url || (ps.subscriptions || {}).base_url || "").trim().replace(/\/+$/, "");
  if (!raw) return "";
  // Re-derive host:port LIVE from the settings every time (only the token is stored), so a port/host change
  // flows into every link. The public URL is often typed WITHOUT a scheme ("sub.example.net") — default it,
  // otherwise new URL() throws and the configured listen port silently never gets appended.
  if (!/^https?:\/\//i.test(raw)) raw = "https://" + raw;
  try {
    const u = new URL(raw);
    const lp = parseInt(sub.port, 10);
    // append the sub's INTERNAL listen port only when it's reached DIRECTLY — behind a reverse proxy the public
    // URL already maps the public port (and may carry a subpath like /swgsub), so appending :8444 would break it.
    if (!behindProxy && !u.port && lp && !((u.protocol === "https:" && lp === 443) || (u.protocol === "http:" && lp === 80))) u.port = String(lp);
    return (u.origin + u.pathname).replace(/\/+$/, "");
  } catch (_) { return raw.replace(/\/+$/, ""); }
}
export const SUB_LANG_LIST = [["en", "English"], ["ru", "Русский"]];   // languages the swgSub page ships (must match swg-panel-server SUB_LANGS)
export async function subUrlFor(escRec) {
  const base = subBaseUrl(); if (!base) return null;
  const { token, unlockKeyB64 } = await subRecover(escRec);
  return base + "/" + token + "#" + unlockKeyB64;
}

// Encrypt one peer's secret (private key + PSK) under the user's unlock-key and store the ciphertext.
// This is the ONLY way a peer's key reaches the subscription page — encrypted here, decrypted only by
// whoever holds the URL fragment. Best-effort: callers must not let a failure here break peer creation.
export async function subEncryptPeer(uid, pid, privkey, psk, unlockKey) {
  const sec = await subEnc(unlockKey, new TextEncoder().encode(JSON.stringify({ k: privkey, p: psk || "" })));
  const r = await api.subBlob({ user_id: uid, peer_id: pid, sec });
  if (!r || r.ok === false) throw new Error(srvText(r) || T("couldn't store the subscription config"));
}

// Is the subscriptions feature switched on for this panel?
export function subFeatureOn() { return !!(((Store.panelSettings || {}).subscriptions || {}).enabled); }
// The per-user subscription records (enabled + the SK-wrapped escrow), briefly cached.
// A read that failed answers this: empty, so every caller reads "no record" as before, and its own object, so blobConfig can tell
// "couldn't ask" from "no record" — it said "No stored config — re-issue" about an intact key while the panel was unreachable.
const SUB_USERS_UNREAD = Object.freeze({});
let _subUsersCache = { at: 0, map: null };
export async function subUsersMap(force) {
  if (!force && _subUsersCache.map && Date.now() - _subUsersCache.at < 4000) return _subUsersCache.map;
  try { const r = await api.subUsers(); _subUsersCache = { at: Date.now(), map: r && r.ok && r.data ? (r.data.users || {}) : SUB_USERS_UNREAD }; }
  catch (_) { _subUsersCache = { at: Date.now(), map: SUB_USERS_UNREAD }; }
  return _subUsersCache.map;
}
export function subUsersForget() { _subUsersCache = { at: 0, map: null }; }
// Get a user's encryption unlock-key, minting an escrow entry (unlock-key wrapped by the SK) the first time
// they own an encrypted-stored peer. Idempotent: an existing key is returned as-is (every blob is encrypted
// under it), and the server returns the authoritative one so a race can't fork keys. null if the vault is locked.
export async function ensureUserUnlockKey(uid) {
  const sk = subSKCached(); if (!sk || !uid) return null;
  const rec = (await subUsersMap(true))[uid];
  if (rec && rec.unlock_by_sk) { try { return await subRecoverUnlock(rec); } catch (_) { return null; } }
  const unlockKeyBytes = crypto.getRandomValues(new Uint8Array(32));
  const r = await api.subEscrow({ user_id: uid, unlock_by_sk: await subEnc(sk, unlockKeyBytes) });
  if (!r || r.ok === false || !r.data || !r.data.unlock_by_sk) return null;
  subUsersForget();
  try { return await subRecoverUnlock(r.data); } catch (_) { return null; }
}
// Publish a peer's freshly-minted secret to the encrypted config store — the ONLY moment the browser holds the
// private key (create / rekey / reassign). In encrypted mode this IS the config store (and doubles as the
// subscription blob when the user is subscribed). Best-effort and silent: skips in "off" mode or while the
// vault is locked (then the peer publishes on a later rekey, or via the migration/encrypt-all pass). NEVER
// breaks peer creation.
// Reserved bucket for UNASSIGNED peers (mirrors SUB_ORPHAN on the server): their config is encrypted under a
// dedicated SK-escrowed key so it survives a reload just like an assigned peer's, and is re-keyed into the
// user's bucket on assignment.
export const SUB_ORPHAN = "_orphan";
export async function subMaybePublish(userId, peerId, privkey, psk) {
  try {
    if (Store.storeMode !== "encrypted" || !peerId || !subSKCached()) return;
    const uid = userId || SUB_ORPHAN;                      // unassigned → the orphan bucket
    await _takeChain;                                      // a take-over in flight (an unlock starts one) may be re-sealing this key
    const unlockKey = await ensureUserUnlockKey(uid);
    if (!unlockKey) {
      // NOT silent. This returns before anything throws, so it skipped the very reporting the catch below
      // exists for — the config is simply never stored, and the operator is told nothing. It is the path a
      // bucket whose unlock_by_sk predates the CURRENT encryption key falls down (ensureUserUnlockKey takes
      // its recovery branch *because* a key is present, fails to unwrap it, and returns null). Seen for real:
      // every rekey of an unassigned peer reported success while its config reached no store at all, and the
      // QR died with the tab that made it. Say so on the peer's row, like the sibling failure does.
      // A key still sealed by the panel it came from is taken over later in this tab, and the config is stored then: it waits
      // where a publish skipped while the vault was locked waits (subFlushPending runs after a pass that took something over).
      if (sealedElsewhere(uid)) _pendingPublish.set(peerId, { userId, privkey, psk });
      throw new Error(uid === SUB_ORPHAN && sealedElsewhere(uid)
        ? T("the unassigned devices' encryption key is still sealed by the panel they came from — take it over on the Users screen")
        : sealedElsewhere(uid)
        ? T("its user's encryption key is still sealed by the panel it came from — take it over on the Users screen")
        : T("its encryption bucket was sealed with a previous encryption key"));
    }
    await subEncryptPeer(uid, peerId, privkey, psk, unlockKey);
  } catch (e) {
    // Best-effort stays best-effort: the peer itself is fine and this must never break the flow. But swallowing
    // it ENTIRELY meant a rotate could report "keys changed" for every peer while the new config never reached
    // the subscription — the operator saw success, the user's page kept serving the old QR (or "Not ready yet"),
    // and nothing anywhere said otherwise. Seen for real: subs/blobs left un-writable by root-owned tooling, so
    // every publish 500'd and the only trace was a console line. Pin it to the peer's row — the same surface
    // rotatePeerKeys already uses for the failures it can name, auto-expiring like the rest.
    if (peerId) {
      const msg = T("its config wasn't published to the subscription — {v1}", { v1: String((e && e.message) || e) });
      Store.rowErrors["peer:" + peerId] = { msg, at: Date.now() };
      Store.apply();
      return msg;   // and to a caller that waits for it (a phone's Rotate, review F83); the row's copy may be swept by now
    }
  }
}
// Peers whose publish was SKIPPED while the vault was locked — peer_id → {userId, privkey, psk}. The private key
// lives ONLY in this tab (never on the server), so this is the one chance to still save it: unlocking the vault
// later in the SAME session flushes these into the vault, OVERWRITING any stale blob (the rotate case: the peer
// already has a blob with its OLD key, which a count-based heal can't spot). Cleared on reload, like every
// in-session key copy — after that the config is unrecoverable and the peer must be rekeyed.
const _pendingPublish = new Map();
export async function subFlushPending() {
  if (Store.storeMode !== "encrypted" || !subSKCached() || !(_pendingPublish.size || _pendingKeep.size)) return;
  let n = 0;
  for (const [peerId, p] of [..._pendingPublish]) {
    _pendingPublish.delete(peerId);   // one still waiting on a transfer's take-over puts itself back (subMaybePublish)
    try { await subMaybePublish(p.userId, peerId, p.privkey, p.psk); n++; } catch (_) {}
  }
  const tried = _pendingKeep.size;
  for (const a of [..._pendingKeep.values()]) if ((await exitKeepRouter(...a)) === true) n++;   // a dial-in router's key, the same way
  if (n || tried) bus.emit();      // a failed keep too: the open router sheet says why (s9c F60)
}
// Peers the backfill confirmed have NO recoverable config server-side (no session key, no stored plaintext, no
// blob) — the panel never held their private key, so it can't rebuild or publish them (key custody). Re-probing
// them just re-floods the console with 404s on every heal pass / reload. Remember them keyed by PUBKEY, so a
// rekey / re-issue (which changes the pubkey) transparently re-probes. Persisted so a reload doesn't repeat the
// whole sweep — the whole point is to stop the recurring flood, not just the in-session repeat.
// ⚠️ THE BACKFILL'S NOTE AND NOTHING ELSE. getConfig() used to read this map BEFORE it probed, so a wrong entry kept
// the QR blank for ever, cleared only by a pubkey change, i.e. by re-issuing the peer: the one destructive act the
// wrong message recommended. Wrong entries got in twice — a panel merely unreachable (until CONF_UNREACHABLE existed,
// v2) and one deployment's miss written against the whole peer (v3) — so getConfig() neither reads it nor adds to it
// (it only clears a note when it finds the config, since the backfill skips a noted peer), and each bump drops what
// the old code wrote. This is an optimisation cache, never truth — a peer that really has no config is simply
// re-marked on its next backfill, once.
const _NOCONF_V = "3";
try {
  if (localStorage.getItem("swg-sub-noconf-v") !== _NOCONF_V) {
    localStorage.removeItem("swg-sub-noconf");
    localStorage.setItem("swg-sub-noconf-v", _NOCONF_V);
  }
} catch (_) { /* private mode */ }
const _subNoConf = new Map((() => { try { return Object.entries(JSON.parse(localStorage.getItem("swg-sub-noconf") || "{}")); } catch (_) { return []; } })());
function _saveSubNoConf() { try { localStorage.setItem("swg-sub-noconf", JSON.stringify(Object.fromEntries(_subNoConf))); } catch (_) {} }
export function subNoConfSet(pid, pubkey) { if (_subNoConf.get(pid) !== pubkey) { _subNoConf.set(pid, pubkey); _saveSubNoConf(); } }
export function subNoConfClear(pid) { if (_subNoConf.delete(pid)) _saveSubNoConf(); }
export function subNoConfHas(pid, pubkey) { return !!pubkey && _subNoConf.get(pid) === pubkey; }
// Ensure the encryption vault is unlocked before an action that needs it. Resolves true when the key is
// available (already unlocked, or the operator just unlocked it) or not needed (store mode isn't encrypted);
// false when the operator chose to skip. Shows a modal (VaultPromptSheet) explaining the action + the cost of
// skipping. Never throws.
let _vaultPromptPending = null;   // the in-flight unlock promise while the modal is open — coalesces concurrent asks
export function ensureVaultUnlocked(opts) {
  // nothing is stored encrypted → no key needed; `always`: something kept while it was on is still read with the key
  if (Store.storeMode !== "encrypted" && !(opts && opts.always)) return Promise.resolve(true);
  if (subSKCached()) return Promise.resolve(true);                     // already unlocked this session
  if (_vaultPromptPending) return _vaultPromptPending;                 // a modal is already up → share it (one prompt for a burst of actions)
  _vaultPromptPending = new Promise(function (resolve) {
    pushModal(html`<${VaultPromptSheet} opts=${opts || {}} onDone=${v => { _vaultPromptPending = null; resolve(v); }}/>`);
  });
  return _vaultPromptPending;
}
// subMaybePublish, but if the vault is locked it PROMPTS the operator (instead of silently skipping) so they can
// unlock + publish or knowingly skip. Use for user-triggered actions (create / rekey / reassign a peer).
export async function subPublishOrPrompt(userId, peerId, privkey, psk) {
  if (Store.storeMode !== "encrypted" || !peerId) return;   // userId may be null → published to the orphan bucket
  if (!subSKCached()) {
    const ok = await ensureVaultUnlocked({
      title: T("Unlock to publish this config"),
      reason: T("This device's config is stored encrypted — only you can read it, with your encryption key. Unlock the key to publish this device now, so its QR appears on the user's subscription page and stays re-viewable in the panel later."),
      consequence: T("the device is created and works right away, but its config isn't published — its QR won't appear on the subscription page. You can still save it by unlocking the key in this browser tab before you reload; after a reload the key is gone from the browser (it was never on the server) and you'd have to rekey the device to re-issue it."),
    });
    if (!ok) { _pendingPublish.set(peerId, { userId, privkey, psk }); return; }   // skipped → remember, so a later in-session unlock still saves it (incl. overwriting a stale rotate blob)
  }
  _pendingPublish.delete(peerId);   // published → no longer pending (one waiting on a transfer's take-over puts itself back)
  return subMaybePublish(userId, peerId, privkey, psk);
}
// A subscription-affecting action that DOESN'T hand us a fresh private key (e.g. assigning an EXISTING peer to a
// user, which keeps its key) can still leave that user with an unpublished peer → an empty "Not ready yet" QR on
// their subscription page. Publish the user's recoverable-but-unpublished peers, PROMPTING for the key first if
// the vault is locked (Skip leaves them unpublished, as the modal warns). Only acts for a subscribed user with a
// real gap, so it never prompts pointlessly. Best-effort; never throws.
export async function subReconcileUser(userId) {
  if (Store.storeMode !== "encrypted" || !userId) return;
  let rec; try { rec = (await subUsersMap(true))[userId]; } catch (_) { return; }
  if (!rec || !rec.enabled) return;                              // not subscribed → no client QR to keep populated
  if ((rec.peers || 0) <= (rec.provisioned || 0)) return;        // already fully published → nothing to do
  if (!subSKCached()) {
    const ok = await ensureVaultUnlocked({
      title: T("Unlock to update this subscription"),
      reason: T("This user is subscribed, and this change left a device whose config isn't published yet. Unlock your encryption key to publish it now, so the device's QR appears on their subscription page."),
      consequence: T("the device works right away, but it shows “Not ready yet” (an empty QR) on the user's subscription page. Unlock the key in this browser tab before you reload and it publishes automatically; after a reload you'd have to rekey the device to re-issue it."),
    });
    if (!ok || !subSKCached()) return;                           // operator skipped
  }
  try { const k = await ensureUserUnlockKey(userId); if (k) { await subBackfillUser(userId, k); bus.emit(); } } catch (_) {}
}
// Peers whose encrypted blob we've already ensured this session (so viewing a multi-deployment peer's QRs
// doesn't re-encrypt the same blob repeatedly).
const _blobEnsured = new Set();
// Viewing a peer's QR/config with the vault unlocked PUBLISHES its blob if it's missing — this is the real
// "open the peer once to publish it" path for a peer created while the vault was locked (its config lives in
// this session or the plaintext store, but no blob was written). Idempotent + best-effort; never throws.
export async function ensurePeerBlob(peer, conf) {
  if (Store.storeMode !== "encrypted" || !subSKCached() || !peer || !peer.id || !conf) return;   // user_id optional (orphan bucket)
  if (_blobEnsured.has(peer.id)) return;
  _blobEnsured.add(peer.id);
  try {
    const g = await api.subBlobGet(peer.id);
    if (g && g.ok && g.data && g.data.sec) return;             // already published — nothing to do
    const parsed = parseFullConf(conf);
    if (parsed && parsed.privkey) await subMaybePublish(peer.user_id, peer.id, parsed.privkey, parsed.psk);
  } catch (_) { _blobEnsured.delete(peer.id); }                // let a later open retry
}

// Publish every EXISTING peer of a user to their (just-enabled) subscription — subMaybePublish only fires
// at peer creation, so without this a user's current peers would never reach the sub page. One blob per
// peer (the private key is shared across a peer's deployments). A peer whose config isn't available
// (store_configs off, or a pre-existing/imported peer with no stored key) can't be published — counted in
// `missing` so the caller can warn instead of leaving a silently-empty page. Best-effort per peer.
export async function subBackfillUser(uid, unlockKey) {
  const peers = Store.peersOfUser(uid);
  let published = 0, missing = 0; const missingPeers = [];
  for (const p of peers) {
    if (subNoConfHas(p.id, p.pubkey)) { missing++; missingPeers.push(p.id); continue; }   // known: no recoverable config for this key → don't re-probe (kills the 404 sweep on every heal pass / reload)
    let conf = anySessionConf(p.pubkey);                          // just-created config still in this session
    // the private key is the same on every deployment, so any target that has a stored config will do — try them
    // all. Only worth probing /api/config while legacy PLAINTEXT files still await migration; in the encrypted
    // steady state (0 plaintext) it just 404s, so skip it and rely on the blob check below.
    if (!conf && Store.configsPlaintext > 0) {
      for (const t of (p.targets || [])) {
        try { const r = await api.config(p.pubkey, t.node, t.iface); if (r && r.ok && r.data && r.data.config) { conf = r.data.config; break; } } catch (_) {}
      }
    }
    const parsed = conf ? parseFullConf(conf) : null;
    if (!parsed || !parsed.privkey) {
      // no readable plaintext config — but an encrypted blob may already cover it (idempotent resume), or it may
      // still sit in the ORPHAN bucket from when this peer was unassigned → re-key that into the user's bucket.
      try {
        const g = await api.subBlobGet(p.id);
        if (g && g.ok && g.data && g.data.sec) {
          if (g.data.user_id === uid) { subNoConfClear(p.id); published++; continue; }     // already in this user's bucket
          const srcRec = (await subUsersMap())[g.data.user_id];           // the bucket it's in now (e.g. orphan)
          if (srcRec && srcRec.unlock_by_sk) {
            const srcKey = await subRecoverUnlock(srcRec);
            const secret = JSON.parse(new TextDecoder().decode(await subDec(srcKey, g.data.sec)));
            if (secret && secret.k) { await subEncryptPeer(uid, p.id, secret.k, secret.p, unlockKey); subNoConfClear(p.id); published++; continue; }
          }
        }
      } catch (_) {}
      subNoConfSet(p.id, p.pubkey);                                 // remember: no recoverable config for this key → skip next time
      missing++; missingPeers.push(p.id); continue;                 // no key available → can't encrypt / flag for rekey
    }
    try {
      await subEncryptPeer(uid, p.id, parsed.privkey, parsed.psk, unlockKey);
      await captureOverridesFrom(p, parsed);                       // move the config's non-secret DNS/MTU/AllowedIPs into the roster
      subNoConfClear(p.id); published++;
    } catch (_) { missing++; missingPeers.push(p.id); }
  }
  return { published, missing, total: peers.length, missingPeers };
}

// Silent safety net: publish every subscription-enabled user whose LIVE peers outnumber their provisioned
// blobs — i.e. peers created/assigned while the vault was locked (possibly in another admin session), which
// would otherwise show "Not ready yet" on the subscription page. Runs only with the key already available
// (no prompt — the per-action subPublishOrPrompt owns the "ask for the password" flow); best-effort, never
// throws. Guarded against re-entrancy so overlapping polls/unlocks don't double-run. Idempotent.
let _autoHealRunning = false;
const _healTried = {};   // uid → the exact blob deficit we last attempted with the key available. Peers whose key
                         // can't be recovered (no session/plaintext config, no blob — they need a rekey) can't be
                         // published, so re-probing them every heal is wasted work + console 404 noise at fleet
                         // scale. Attempt a given gap once; retry only when the deficit changes (a peer added, or
                         // one got published elsewhere). Cleared for a user the moment they're fully covered.
/* ── T-22 · a migrated node heals its own identities ──────────────────────────────────────────────
   The owner's point, and it is the right one: needing to go and press Restore per interface after a
   migration contradicts what "migration" means. A migrated node should be a MIRROR, and an operator should
   not have to know that the server keypair is the one part of it that arrives by a different road.

   It cannot be done at ARM time — a sealed key is sealed to the NODE's transport key, which a brand-new
   box does not have until it first reports — so it is done at the first moment it CAN be: the node comes
   up, holds rather than minting (T-22 ①), and this puts the key back without anyone asking. G5's
   "one click from the user, the rest the panel does automatically (unless it needs to ask to unlock the
   vault)" — this is the half that never needed asking, when the vault is already open.

   Silent by design: no prompt, no toast on the ordinary path. If the vault is LOCKED this does nothing and
   the interface keeps its "needs the vault" card, which is the one click G5 allows for. Modelled on
   subAutoHeal down to the tried-map, so a node that cannot be healed is not re-probed on every poll. */
let _ikRunning = false;
const _ikTried = {};
/* ── ESCROW THE PANEL CANNOT VOUCH FOR ─────────────────────────────────────────────────────────
   A sealed interface key names the vault it opens with. A node too old to stamp one leaves the panel
   holding ciphertext it cannot classify — and it must not assume, because "matches the blessed key"
   is equally true of a blob left behind by a RESET vault, which opens for nobody. So the panel asks
   for a re-seal on every sync, the node obliges (with a fresh `eph` each time, so the ask never
   converges), and the operator is told to go and update a node by hand.

   Only the browser can settle it: the vault private key is here and nowhere else. Try the unseal. It
   succeeding is proof — nothing else could have opened it — and the panel records that this node seals
   to this vault, stamps what it holds, and stops asking. It failing is proof of the opposite, and the
   blob is left exactly as it was for the operator to deal with; we simply stop retrying this session.

   Silent and idempotent, like every other auto-heal here: no toast for something the operator never
   knew was broken. */
const _evTried = {};
let _evRunning = false;
export async function escrowAutoVerify() {
  if (_evRunning || !subSKCached()) return;        // vault locked → nothing to prove it with
  _evRunning = true;
  try {
    let priv = null;
    for (const n of (Store.nodes || [])) {
      /* Both families, because a WDTT server identity is escrowed exactly like an interface key. Leaving
         the twin out meant a node too old to stamp `vault` healed its interfaces and went on telling the
         operator its WDTT servers had "no usable escrow — recreating it re-keys every user", which is the
         same untrue sentence for the same reason. One list to walk instead of one. */
      const ifs = (Store.describe || {})[n.id] || {};
      const targets = [
        ...Object.entries(ifs).map(([ifn, m]) => [ifn, "iface", m && m.escrow_unverified]),
        ...Object.entries(n.wdtt_escrow_unverified || {}).map(([ifn, b]) => [ifn, "wdtt", b]),
      ];
      for (const [ifn, family, blob] of targets) {
        if (!blob || !blob.ct) continue;
        const k = n.id + "|" + family + "|" + ifn;
        if (_evTried[k]) continue;                 // one attempt per (node, instance) per session
        _evTried[k] = 1;
        try {
          if (!priv) priv = await ivkVaultPriv();
          const opened = await ivkUnseal(priv, blob);
          if (opened) await api.escrowVerified({ node: n.id, iface: ifn, family });
        } catch (_) {
          /* Either the blob is for a different vault (the honest answer — leave it, the panel keeps
             asking and the node keeps re-sealing, which is how it recovers) or the vault key was not
             readable yet. Both mean: do nothing, and do not retry this one this session. */
        }
      }
    }
  } finally { _evRunning = false; }
}

// The failover panel's Unlock vault (docs/FAILOVER-PLAN.md §4.7): the auto-restore is one attempt per interface a session,
// so a door the operator presses forgets that node's attempts first — or a key that failed once would never be tried again.
export function ifaceKeyRetry(nid) { for (const k of Object.keys(_ikTried)) if (k.startsWith(nid + "|")) delete _ikTried[k]; }
export async function ifaceKeyAutoRestore() {
  if (_ikRunning || !subSKCached()) return;      // vault locked → the card's button is the door
  _ikRunning = true;
  try {
    for (const n of (Store.nodes || [])) {
      for (const ifn of (n.awaiting_key || [])) {
        const k = n.id + "|" + ifn;
        if (_ikTried[k]) continue;               // one attempt per (node, iface) per session
        _ikTried[k] = 1;
        const mi = (n.missing_ifaces || {})[ifn] || (n.work_keys || {})[ifn];   // work_keys: the same record while the server is being worked on
        if (!mi || mi.key_source !== "vault" || !mi.key_blob) continue;
        try {
          const sealed = await ivkResealForNode(n.id, mi);
          if (sealed) await api.ifaceRecreate({ node: n.id, iface: ifn, sealed_key: sealed });
        } catch (_) { delete _ikTried[k]; }      // transport key not reported yet, say → let a later poll retry
      }
      /* …and the turn-family twin, which has HELD since long before interfaces did — and until now waited
         for a human to press its Restore button. Leaving that one manual would answer the owner's question
         with "a migrated node is a mirror, except for the WDTT server", which is not an answer. Same key
         material, same relay, same one-shot. */
      for (const w of ((Store.stats[n.id] || {}).wdtt || [])) {
        if (!w || !w.await_restore || !w.iface) continue;
        const k = n.id + "|wdtt|" + w.iface;
        if (_ikTried[k]) continue;
        _ikTried[k] = 1;
        const kb = (n.wdtt_vault || {})[w.iface];
        if (!kb || !kb.ct) continue;             // nothing escrowed → the operator must recreate it fresh
        try {
          const sealed = await wdttResealForNode(n.id, kb);
          if (sealed) await api.wdttRestore({ node: n.id, iface: w.iface, sealed_identity: sealed });
        } catch (_) { delete _ikTried[k]; }
      }
    }
  } finally { _ikRunning = false; }
}

/* ── A TRANSFER'S KEYS (docs/TRANSFER-KEYS-PLAN.md) ──────────────────────────────────────────────
   A node transferred from another panel brings its users' keys wrapped under THAT panel's vault key, which this one does
   not hold: their links keep opening, but here their stored configs never open and a new device's is never stored. This
   panel takes them over — the same unlock key, re-wrapped under this vault's key — from either of two sources:
     · the sealed copy the other panel's browser made for this vault at the transfer (nothing to paste), or
     · that panel's encryption key, pasted here once (a transfer made before this existed, or the other panel is gone).
   ONE RULE guards both: a slot is re-wrapped only when this vault's key does NOT open it — a slot this panel minted is
   never touched — and the key inside is proved: the pasted key opened the slot itself, or a sealed copy's key opens one of
   the user's stored configs. The server replaces only the exact wrap examined. The unlock key never changes, so every
   blob and every link under it stays valid. Nothing here leaves the browser but wraps under this vault's own key. */

// Seal each moved user's unlock key (and link token) to the far panel's vault PUBLIC key — the sending side, in this browser.
// Only that vault opens the result. A slot this vault cannot open itself (it came here by a transfer and was never taken
// over) is left out: it goes the paste way there. -> {uid: {eph, ct, mac}}
export async function sealUsersFor(vaultPub, uids) {
  const sk = subSKCached(); if (!sk || !vaultPub) return {};
  await _takeChain;                     // an unlock's take-over first: a slot it is re-sealing here can go sealed on
  const recs = await subUsersMap(true);
  // A read that failed is no answer: the caller stops rather than moving the node without the keys its check promised.
  if (recs === SUB_USERS_UNREAD) throw new Error(T("Couldn't read the users' keys just now — try again in a moment."));
  const out = {};
  for (const uid of uids || []) {
    const rec = recs[uid];
    if (!rec || !rec.unlock_by_sk) continue;
    let u;
    try { u = await subDec(sk, rec.unlock_by_sk); } catch (_) { continue; }
    if (u.length !== 32) continue;
    let t = "";
    if (rec.token_by_sk) { try { t = new TextDecoder().decode(await subDec(sk, rec.token_by_sk)); } catch (_) {} }
    try { out[uid] = await ivkSeal(vaultPub, new TextEncoder().encode(JSON.stringify({ v: 1, uid, u: b64(u), t }))); } catch (_) {}
  }
  return out;
}

// What the last pass could NOT take over — the screens read it: users whose key is still sealed by another panel, whether the
// unassigned devices' configs are, and the panels named by those arrivals. Empty while the vault is locked (nothing to tell
// with). `hidden`: the Users strip was put away for this page load.
// `links`: users whose link was changed on the other panel after they came here, while that could not be opened here yet.
export const takeOver = { left: [], links: [], orphan: false, from: [], hidden: false };
export function linkElsewhere(uid) { return takeOver.links.includes(uid); }
const _linkIsHere = uid => { takeOver.links = takeOver.links.filter(u => u !== uid); };   // made, rotated or turned off here: the noted one is the older now
export function sealedElsewhere(uid) { return takeOver.left.includes(uid) || (uid === SUB_ORPHAN && takeOver.orphan); }
// The panels to name: the arrivals' own, else every panel a node here came from.
export function takeOverFrom() {
  if (takeOver.from.length) return takeOver.from;
  return [...new Set((Store.nodes || []).map(n => (n.transferred_from || {}).url).filter(Boolean))];
}
const _opens = async (key, wrap) => { try { return await subDec(key, wrap); } catch (_) { return null; } };
async function _openArrival(priv, uid, box) {
  try {
    const j = JSON.parse(new TextDecoder().decode(await ivkUnseal(priv, box)));
    const u = j && j.v === 1 && j.uid === uid && typeof j.u === "string" ? _b64ToBytes(j.u) : null;
    return u && u.length === 32 ? { u, t: typeof j.t === "string" ? j.t : "" } : null;
  } catch (_) { return null; }
}
// The devices whose configs a bucket holds: a user's, or — for the orphan bucket — the ones the panel lists for it (an assigned
// device's config stays there until it moves to its user's bucket, so the unassigned list is not all of them).
const _bucketPeers = (uid, rec) => uid === SUB_ORPHAN && Array.isArray(rec && rec.blob_peers) ? rec.blob_peers
  : uid === SUB_ORPHAN ? Store.unassignedPeers().map(p => p.id) : Store.peersOfUser(uid).map(p => p.id);
// A sealed copy's key opens one of the bucket's stored configs: true; false = it opens none (never settled); null = a read
// failed (later); "none" = no stored config to lose. A user's configs share one key, so the first one answers; the orphan
// bucket's may be under several arrivals' keys, so any one it opens does.
async function _proveOnBlob(uid, rec, keyBytes) {
  const k = await _importAes(keyBytes, ["decrypt"]);
  let seen = false;
  for (const pid of _bucketPeers(uid, rec)) {
    let g; try { g = await api.subBlobGet(pid); } catch (_) { return null; }
    if (!g || g.ok === false) return null;
    if (!g.data || !g.data.sec || g.data.user_id !== uid) continue;
    if (await _opens(k, g.data.sec)) return true;
    seen = true;
    if (uid !== SUB_ORPHAN) return false;
  }
  return seen ? false : "none";
}
// The orphan bucket keeps a key of its own here (`own`, a CryptoKey): the configs that came under the arrived key are
// re-encrypted under it — an unassigned device's in this bucket, an assigned one's into its user's bucket, which is where it
// moves anyway (no link involved for the first; for the second `userKey(uid)` gives the user's key, null while it is still
// sealed elsewhere). True only when nothing the arrived key opens was left behind and no read or write failed, so a blip
// never drops the arrival's key, the only one that opens what is left.
async function _reencryptOrphan(own, rec, keyBytes, userKey) {
  const arrived = await _importAes(keyBytes, ["decrypt"]);
  let failed = 0;
  for (const pid of _bucketPeers(SUB_ORPHAN, rec)) {
    try {
      const g = await api.subBlobGet(pid);
      if (!g || g.ok === false) { failed++; continue; }
      const sec = g.data && g.data.sec;
      if (!sec || g.data.user_id !== SUB_ORPHAN || await _opens(own, sec)) continue;
      const plain = await _opens(arrived, sec);
      if (!plain) continue;                                            // another arrival's, or a key this vault replaced
      const p = Store.peer(pid);
      if (!p) { failed++; continue; }                                  // not in this tab's roster yet: a later pass
      if (!p.user_id) {
        const r = await api.subBlob({ user_id: SUB_ORPHAN, peer_id: pid, sec: await subEnc(own, plain) });
        if (!r || r.ok === false) failed++;
        continue;
      }
      const uk = await userKey(p.user_id);                             // its user's key still sealed elsewhere: a later pass
      const s = uk && JSON.parse(new TextDecoder().decode(plain));
      if (!s || !s.k) { failed++; continue; }
      await subEncryptPeer(p.user_id, pid, s.k, s.p, uk);
    } catch (_) { failed++; }
  }
  return failed === 0;
}
// When a user's link last changed here: made, rotated or turned off. An arrival's link (`link`, transfer_receive_links on the
// server) counts only while it is newer: one changed here since is the user's link, and the note is just forgotten.
const _linkAt = rec => Math.max(+rec.rotated || 0, +rec.disabled_at || 0);
const _liveLink = (rec, x) => x && x.link && typeof x.link === "object" && (+x.link.at || 0) > _linkAt(rec) ? x.link : null;
// The token of an arrived link, "" when none of the two sources gives it: the pasted key on its wrap, or the sealed copy's. Taken
// only when it IS the link the panel noted (its hash).
async function _linkToken(link, pasted, sealedToken) {
  const p = pasted && link.token_by_sk ? await _opens(pasted, link.token_by_sk) : null;
  for (const t of [p ? new TextDecoder().decode(p) : "", sealedToken || ""]) if (t && await sha256hex(t) === link.sha) return t;
  return "";
}
async function _settle(b) { try { const r = await api.subSettle(b); return !!(r && r.ok !== false); } catch (_) { return false; } }
// A pass logs the users it takes over by name up to this many; the rest are one row (the activity log keeps EVENTS_CAP in all).
const TAKE_LOG_NAMED = 10;
// One pass. `pastedB64`: the other panel's encryption key, from the screen; never kept. -> {took, opened, unread?} (opened:
// arrivals the pasted key opened; unread: the users could not be read, so nothing was tried). Throws only on a paste that is
// not a key.
async function _takeOverPass(pastedB64) {
  const sk = subSKCached(); if (!sk) return { took: 0, opened: 0 };
  // With config storage off there is nothing to take over for: no stored configs, and no links (the panel refuses
  // subscriptions without it). Nothing is announced; turning storage on starts the pass that takes the keys over.
  if (Store.storeMode !== "encrypted") return { took: 0, opened: 0 };
  let pasted = null;
  if (pastedB64 != null) {
    const raw = _b64ToBytes(String(pastedB64).trim());
    if (raw.length !== 32) throw new Error(T("That doesn't look like an encryption key."));
    pasted = await _importAes(raw, ["decrypt"]);
  }
  const recs = await subUsersMap(true);
  if (recs === SUB_USERS_UNREAD) return { took: 0, opened: 0, unread: true };   // learned nothing: the last answer stands
  // A slot this vault cannot open is another panel's only when it came by a transfer: noted so, or on a panel some node came
  // to by one (a transfer from before the notes). Anywhere else it is this panel's own under a key it replaced — the
  // «previous encryption key» case, which has its own advice.
  const arrivedHere = (Store.nodes || []).some(n => n && n.transferred_from);
  let priv;
  const vaultPriv = async () => (priv !== undefined ? priv : (priv = await ivkVaultPriv().catch(() => null)));
  const left = [], links = [], from = new Set();
  let orphan = false, relinked = 0, took = 0, opened = 0, named = 0, unnamed = 0;
  const stays = (uid, x) => { if (uid === SUB_ORPHAN) orphan = true; else if (!left.includes(uid)) left.push(uid); if (x && x.from) from.add(x.from); };
  const settleSlot = async b => {
    const quiet = b.user_id !== SUB_ORPHAN && named >= TAKE_LOG_NAMED;
    const ok = await _settle(quiet ? { ...b, quiet: true } : b);
    if (ok && b.user_id !== SUB_ORPHAN) { if (quiet) unnamed++; else named++; }
    return ok;
  };
  // The orphan bucket last: an assigned device's config in it moves to its user's bucket, whose key this pass may take over first.
  const ents = Object.entries(recs).sort(([a], [b]) => (a === SUB_ORPHAN) - (b === SUB_ORPHAN));
  // A user's key for such a config, from this pass's one read (no read per device): the one it took over, this vault's own,
  // null while still sealed elsewhere; a user with none yet gets one, as any user's first stored config does.
  const ukeys = new Map();
  const userKey = async uid => {
    if (!ukeys.has(uid)) {
      const r = recs[uid], u = r && r.unlock_by_sk ? await _opens(sk, r.unlock_by_sk) : null;
      ukeys.set(uid, u ? await _importAes(u, ["encrypt", "decrypt"]) : r && r.unlock_by_sk ? null : await ensureUserUnlockKey(uid));
    }
    return ukeys.get(uid);
  };
  for (const [uid, rec] of ents) {
    if (!rec || !rec.unlock_by_sk || uid.startsWith("_x_")) continue;    // a node's router keys never travel
    const xs = (rec.xfer || []).filter(x => x && typeof x.by_sk === "string");
    const ownBytes = await _opens(sk, rec.unlock_by_sk);
    if (ownBytes && !xs.length) continue;                                // this vault's own key, nothing arrived: the usual case
    const slotX = xs.find(x => x.by_sk === rec.unlock_by_sk);
    // the orphan bucket's own key, once this vault holds it: now, or from its slot taken over below
    let ownKey = ownBytes && uid === SUB_ORPHAN ? await _importAes(ownBytes, ["encrypt", "decrypt"]) : null;
    const cands = [];
    let owned = ownBytes;                                                // the user's unlock key, once this vault holds it
    if (!ownBytes && (slotX || arrivedHere)) cands.push({ by: rec.unlock_by_sk, slot: true, x: slotX });
    for (const x of xs) {
      if (x.by_sk === rec.unlock_by_sk) { if (ownBytes && !_liveLink(rec, x)) await _settle({ user_id: uid, arrived: x.by_sk }); }   // this vault's all along (a homecoming): forget the note
      else if (uid === SUB_ORPHAN) cands.push({ by: x.by_sk, slot: false, x });
    }
    for (const c of cands) {
      let key = null, token = "", sealed = false;
      if (pasted) { const u = await _opens(pasted, c.by); if (u && u.length === 32) { key = u; opened++; } }
      if (!key && c.x && c.x.sealed) { const p = await vaultPriv(); const o = p && await _openArrival(p, uid, c.x.sealed); if (o) { key = o.u; token = o.t; sealed = true; } }
      if (!key) { stays(uid, c.x); continue; }
      if (!c.slot) {                                                     // the orphan bucket's arrival beside a key of its own
        if (ownKey && await _reencryptOrphan(ownKey, rec, key, userKey) && await _settle({ user_id: uid, arrived: c.by })) took++;
        else stays(uid, c.x);
        continue;
      }
      if (sealed) { const pr = await _proveOnBlob(uid, rec, key); if (pr === false || pr === null) { stays(uid, c.x); continue; } }
      const body = { user_id: uid, arrived: c.by, unlock_by_sk: await subEnc(sk, key) };
      // the link token by the same rule, on its own: re-wrapped only while this vault cannot open it — a link rotated here
      // since the transfer is this vault's already, and the older token must not come back over it (nor over one rotated
      // while this pass runs: the server replaces only the wrap examined here)
      const link = _liveLink(rec, c.x);                                  // …unless a link changed there since came with it
      const lt = link && link.sha ? await _linkToken(link, pasted, token) : "";
      const waits = !!(link && link.sha && !lt);                         // the key opens, that link does not: the key alone, the link for the paste
      if (link && !waits) {
        body.link = true;
        if (lt) body.token_by_sk = await subEnc(sk, new TextEncoder().encode(lt));
      } else if (rec.token_by_sk && !(await _opens(sk, rec.token_by_sk))) {
        const tb = pasted ? await _opens(pasted, rec.token_by_sk) : null;
        const t = tb ? new TextDecoder().decode(tb) : token;
        if (t) { body.token_by_sk = await subEnc(sk, new TextEncoder().encode(t)); body.token_arrived = rec.token_by_sk; }
      }
      if (await settleSlot(body)) {
        took++; owned = key;
        const k = await _importAes(key, ["encrypt", "decrypt"]);
        if (uid === SUB_ORPHAN) ownKey = k; else ukeys.set(uid, k);
        if (waits) { links.push(uid); if (c.x.from) from.add(c.x.from); }
      }
      else stays(uid, c.x);
    }
    // A link changed on the other panel, for a user whose key this vault holds already (a second node of theirs, or one that
    // came home). ⚠️ Set only when the arrival holds this user's OWN unlock key: a node's token lets anyone push a link.
    for (const x of uid === SUB_ORPHAN || !owned ? [] : xs) {
      const link = _liveLink(rec, x);
      if (!x.link || (x === slotX && !(ownBytes && link))) continue;     // with its slot, or forgotten, above
      let u = x === slotX ? owned : null, token = "";
      if (pasted) { const p = await _opens(pasted, u ? link && link.token_by_sk : x.by_sk); if (p) { opened++; u = u || p; } }
      if (x.sealed) { const p = await vaultPriv(); const o = p && await _openArrival(p, uid, x.sealed); if (o) { u = u || o.u; token = o.t; } }
      const body = { user_id: uid, arrived: x.by_sk };
      if (link) {
        if (!u) { links.push(uid); if (x.from) from.add(x.from); continue; }
        if (b64(u) === b64(owned)) {
          const t = link.sha ? await _linkToken(link, pasted, token) : "";
          if (link.sha && !t) { links.push(uid); if (x.from) from.add(x.from); continue; }
          body.link = true;
          if (t) body.token_by_sk = await subEnc(sk, new TextEncoder().encode(t));
        }
      }
      if (await _settle(body)) { if (body.link) relinked++; }            // no link in it: another key's, or an older link — only forgotten
      else if (body.link) links.push(uid);
    }
  }
  if (unnamed) { try { await api.subSettle({ summary: unnamed }); } catch (_) {} }
  const was = JSON.stringify([takeOver.left, takeOver.links, takeOver.orphan, takeOver.from]);
  takeOver.left = left; takeOver.links = links; takeOver.orphan = orphan; takeOver.from = [...from];
  if (took) {
    subUsersForget(); Store.configEpoch++;
    _blobEnsured.clear();                          // a device whose config could not be stored is tried again on its next open,
    subFlushPending().catch(() => {});             // and one made in this tab while its key was sealed elsewhere is stored now
  }
  if (relinked && !took) { subUsersForget(); Store.configEpoch++; }
  if (took || relinked || JSON.stringify([left, links, orphan, takeOver.from]) !== was) bus.emit();   // a heal pass that changed nothing re-renders nothing
  if (took) { try { toast(T("Took over the encryption keys of {v1}.", { v1: plural(took, "user") }), "ok"); } catch (_) {} }
  return { took: took + relinked, opened };
}
// Passes run one after another: the screen's paste waits for a background pass instead of racing it.
let _takeChain = Promise.resolve();
export function subTakeOver(pastedB64) {
  const run = () => _takeOverPass(pastedB64);
  const p = _takeChain.then(run, run);
  _takeChain = p.catch(() => {});
  return p;
}

// `pass`: a take-over the caller already started (an unlock starts one before anything else reads the escrow).
export async function subAutoHeal(pass) {
  if (Store.storeMode !== "encrypted" || !subSKCached()) return;
  // A transfer's keys first. Queued even while a heal runs — passes run one after another — so an arrival that lands
  // mid-heal is not dropped.
  const p = pass || subTakeOver(); p.catch(() => {});
  if (_autoHealRunning) return;
  _autoHealRunning = true;
  try {
    try { await p; } catch (_) {}               // what it takes over, the heal below can publish into
    // The read the take-over pass just made (one /api/sub/users a pass, not two); one that took something over dropped it,
    // so this one reads again.
    const users = await subUsersMap();
    if (users === SUB_USERS_UNREAD) return;
    let healed = 0;
    for (const uid of Object.keys(users)) {
      const u = users[uid] || {};
      if (!u.enabled) { delete _healTried[uid]; continue; }        // only a live subscription renders "Not ready yet"
      const deficit = (u.peers || 0) - (u.provisioned || 0);
      if (deficit <= 0) { delete _healTried[uid]; continue; }       // every live peer already has a blob → nothing to do
      if (_healTried[uid] === deficit) continue;                    // this exact gap was already attempted → don't re-probe
      _healTried[uid] = deficit;
      try {
        const k = await ensureUserUnlockKey(uid);
        if (k) { const r = await subBackfillUser(uid, k); healed += (r.published || 0); if (r.published) delete _healTried[uid]; }
        else delete _healTried[uid];                                // couldn't get the key → let a later pass retry
      } catch (_) { delete _healTried[uid]; }
    }
    if (healed) bus.emit();   // refresh any open sub / QR views now that blobs exist
  } finally { _autoHealRunning = false; }
}

// Migrating a plaintext config → blob keeps ONLY {k,p}; its non-secret DNS/MTU/AllowedIPs/keepalive would be
// lost, so capture them into the roster (once — never clobber an existing override). Sparse vs the interface default.
export async function captureOverridesFrom(peer, parsed) {
  if (peer.overrides && Object.keys(peer.overrides).length) return;   // already has roster overrides
  const t0 = (peer.targets || [])[0]; if (!t0) return;
  const ov = configOverrides({ dns: (parsed.dns || []).join(", "), mtu: parsed.mtu, allowed: parsed.allowed, keepalive: parsed.keepalive },
                             Store.ifaceMeta(t0.node, t0.iface));
  if (Object.keys(ov).length) { try { await api.peerUpdate({ peer_id: peer.id, overrides: ov }); } catch (_) {} }
}

// The one-time migration pass. Touches ONLY the peers the server says still hold plaintext (O(plaintext), so a
// 1000-peer fleet isn't a full-fleet probe): encrypt each ASSIGNED one's config into its blob, capture non-secret
// overrides, then purge plaintext ONLY where a blob now exists (server re-checks) + clean orphan .conf files
// (dead keys, no live peer). Resumable — re-running does only the stragglers. `flagged` = peers that couldn't be
// encrypted (unassigned, or no stored/importable key) → the rekey affordance. Requires the vault unlocked.
export async function runConfigMigration() {
  if (!subSKCached()) throw new Error(T("Unlock the Encryption Vault first."));
  let list = [];
  try { const pp = await api.plaintextPeers(); list = (pp && pp.data && pp.data.peers) || []; } catch (_) {}
  let migrated = 0; const flagged = [];
  // group the assigned plaintext-holders by user (one unlock-key each); unassigned can't be encrypted → flag.
  const byUser = {};
  for (const it of list) {
    const p = (Store.recon.peers || []).find(x => x.id === it.peer_id);
    if (!p) continue;
    if (!p.user_id) { flagged.push(p.id); continue; }
    (byUser[p.user_id] = byUser[p.user_id] || []).push(p);
  }
  for (const uid of Object.keys(byUser)) {
    const unlockKey = await ensureUserUnlockKey(uid);
    if (!unlockKey) { byUser[uid].forEach(p => flagged.push(p.id)); continue; }
    for (const p of byUser[uid]) {
      let conf = anySessionConf(p.pubkey);
      if (!conf) for (const t of (p.targets || [])) {
        try { const r = await api.config(p.pubkey, t.node, t.iface); if (r && r.ok && r.data && r.data.config) { conf = r.data.config; break; } } catch (_) {}
      }
      const parsed = conf ? parseFullConf(conf) : null;
      if (!parsed || !parsed.privkey) { flagged.push(p.id); continue; }
      try { await subEncryptPeer(uid, p.id, parsed.privkey, parsed.psk, unlockKey); await captureOverridesFrom(p, parsed); migrated++; }
      catch (_) { flagged.push(p.id); }
    }
  }
  const pr = await api.purgePlaintext({ purge_orphans: true });    // blob-gated purge + orphan cleanup (dead keys)
  await Store.poll();                                              // refresh the plaintext count
  return { migrated, total: list.length, flagged: [...new Set(flagged)],
           purged: (pr && pr.data && pr.data.purged) || 0, orphansPurged: (pr && pr.data && pr.data.orphans_purged) || 0,
           remaining: (pr && pr.data && pr.data.remaining) || 0 };
}

export const AWG_ORDER = ["Jc", "Jmin", "Jmax", "S1", "S2", "S3", "S4", "H1", "H2", "H3", "H4", "I1", "I2", "I3", "I4", "I5",   // i18n-keys: AmneziaWG parameter names, as the protocol spells them
  "HeaderProtectionKey", "RandomTrailers", "ContentPaddingAddition", "RekeyAfterTime", "RekeyTimeout", "RejectAfterTime", "KeepaliveTimeout", "MaxHandshakeAttempts", "DisableCookies"];   // i18n-keys: AmneziaWG 3.x (docs/AWG3-PLAN.md §7.1); twins in the panel, node, agent, sub.js, turn-artifacts.js
// IPv6 leak-guard: a FULL v4 tunnel (AllowedIPs contains 0.0.0.0/0) MUST also capture v6 (::/0), else the client's
// IPv6 traffic escapes the tunnel over its real IP (the tunnels are v4-only, so captured v6 is dropped node-side and
// apps fall back to v4 — no leak). Append ::/0 when it's missing. Split-tunnel (specific v4 CIDRs, no 0.0.0.0/0) is
// left untouched — routing only some v4 is an explicit choice and v6 staying local is expected there.
export function guardAllowed(a) {
  const parts = ((a || "").trim() || "0.0.0.0/0, ::/0").split(",").map(s => s.trim()).filter(Boolean);
  if (parts.includes("0.0.0.0/0") && !parts.some(p => p.includes(":"))) parts.push("::/0");
  return parts.join(", ");
}
// The AmneziaWG lines of a client config (docs/AWG3-PLAN.md §7.5). A 3.x key is rendered only for a 3.1 interface — one
// whose dict holds a HeaderProtectionKey (§7.1) — because a 2.0 app refuses the whole config over any key it does not know,
// and on a 2.0 interface such a key can only be a one-sided server setting. RandomTrailers is written `1`, the one spelling
// every client parser takes (`on` fails free-turn 3.2.0, `true` fails the tools — §3); DisableCookies never (D-cookies).
// A 2.0 dict renders exactly as it always has. Twin: sub.js buildConf.
const AWG3_FROM = AWG_ORDER.indexOf("HeaderProtectionKey");
export function awgConfLines(awg) {
  awg = awg || {};
  const g31 = awg.HeaderProtectionKey != null && String(awg.HeaderProtectionKey).trim() !== "";
  const L = [];
  AWG_ORDER.forEach((k, i) => {
    if (awg[k] == null || (i >= AWG3_FROM && (!g31 || k === "DisableCookies"))) return;
    if (k === "RandomTrailers") { if (!/^\s*(0|off)\s*$/i.test(String(awg[k]))) L.push(k + " = 1"); return; }   // 0/off = unset, as on the node
    L.push(k + " = " + awg[k]);
  });
  return L;
}
// The client keepalive: on a 3.1 interface the integer the panel resolves is rendered `k-(k+10)` — Amnezia's own 3.1 default
// shape, 25 → 25-35 (D-scope) — derived here rather than stored, so every integer-only reader stays as it is. 0 stays off.
export function clientKeepalive(ka, awg) {
  const k = ka != null && ka !== "" ? ka : 25;
  const g31 = !!(awg && awg.HeaderProtectionKey != null && String(awg.HeaderProtectionKey).trim() !== "");
  return g31 && /^\s*\d+\s*$/.test(String(k)) && +k > 0 ? (+k) + "-" + (+k + 10) : k;
}
/* Builds a WireGuard .conf. Every line here is FILE TEXT the client parses — not one byte of it is UI,
   so nothing in this function is translated.   // i18n-keys */
export function buildConf(o) {
  const L = ["[Interface]", "PrivateKey = " + o.privkey, "Address = " + o.address];   // i18n-keys: generated WireGuard .conf — file text
  if (o.dns && o.dns.length) L.push("DNS = " + o.dns.join(", "));   // i18n-keys: generated WireGuard .conf — file text
  L.push("MTU = " + (o.mtu || 1280));   // i18n-keys: generated WireGuard .conf — file text
  L.push(...awgConfLines(o.awg_params));
  L.push("", "[Peer]", "PublicKey = " + o.server_pubkey);   // i18n-keys: generated WireGuard .conf — file text
  if (o.psk) L.push("PresharedKey = " + o.psk);   // i18n-keys: generated WireGuard .conf — file text
  L.push("AllowedIPs = " + guardAllowed(o.allowed), "Endpoint = " + o.endpoint,   // i18n-keys: generated WireGuard .conf — file text
    "PersistentKeepalive = " + clientKeepalive(o.keepalive, o.awg_params));   // i18n-keys: generated WireGuard .conf — file text
  return L.join("\n") + "\n";
}
// Full parse of a client config back into buildConf()'s shape — so an edit/copy can
// rebuild the config from the existing one (the only place the private key lives).
export function parseFullConf(text) {
  const m = re => (text.match(re) || [])[1];
  const dnsLine = m(/DNS\s*=\s*(.+)/);
  const awg = {};
  // To the end of the line: an I1–I5 value has spaces (`<b 0xc000000001><r 64><t>`), and stopping at the first one
  // re-emitted `I1 = <b`, which every AmneziaWG datapath refuses. Within the line: an empty `I2 = ` stays absent
  // rather than taking the next line as its value.
  for (const k of AWG_ORDER) { const v = m(new RegExp("^" + k + "[ \\t]*=[ \\t]*(.*\\S)", "m")); if (v != null) awg[k] = v; }
  return {
    privkey: m(/PrivateKey\s*=\s*(\S+)/) || "",
    address: m(/Address\s*=\s*(.+)/) || "",
    dns: dnsLine ? dnsLine.split(",").map(s => s.trim()).filter(Boolean) : [],
    mtu: m(/MTU\s*=\s*(\d+)/) || 1280,
    awg_params: awg,
    server_pubkey: m(/PublicKey\s*=\s*(\S+)/) || "",
    psk: m(/PresharedKey\s*=\s*(\S+)/) || "",
    allowed: m(/AllowedIPs\s*=\s*(.+)/) || "0.0.0.0/0, ::/0",
    endpoint: m(/Endpoint\s*=\s*(\S+)/) || "",
    keepalive: m(/PersistentKeepalive\s*=\s*(\d+)/) || 25,
  };
}
// Same config, Endpoint swapped to the turn-proxy's public listen address (import via turn-proxy).

// Sparse per-peer NON-secret overrides for the roster: only the fields the operator set to something
// OTHER than the interface's live default (so a peer left on defaults stores nothing and keeps tracking
// fleet-wide changes). `opts` = {dns (string), mtu, allowed, keepalive}; `meta` = the interface meta of the
// deployment being saved. The exact inverse of effectiveClientParams above (and of the server's
// clean_overrides), so panel + sub + roster agree: what this declines to store is what that one puts back.
// dns=[] is kept as an explicit "no DNS line" when the interface default is non-empty.
export function configOverrides(opts, meta) {
  const ov = {}; meta = meta || {};
  const dnsArr = String(opts.dns || "").split(",").map(s => s.trim()).filter(Boolean);
  const defDns = (meta.dns || []).map(String);
  if (JSON.stringify(dnsArr) !== JSON.stringify(defDns)) ov.dns = dnsArr;
  const mtu = String(opts.mtu || "").trim();
  if (mtu && mtu !== String(meta.mtu || 1280)) ov.mtu = +mtu;
  const allowed = String(opts.allowed || "").trim();
  if (allowed && guardAllowed(allowed) !== "0.0.0.0/0, ::/0") ov.allowed = allowed;
  const ka = String(opts.keepalive || "").trim();
  const defKa = String(meta.keepalive != null ? meta.keepalive : 25);
  if (ka !== "" && ka !== defKa) ov.keepalive = +ka;   // differs from the INTERFACE's, not from a fixed 25
  return ov;
}

export function downloadConf(text, base, ext) {
  // octet-stream (not text/plain) so the browser keeps the chosen name instead of appending .txt
  ext = String(ext || "conf").replace(/^\./, "");
  const blob = new Blob([text], { type: "application/octet-stream" });
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob);
  a.download = base.replace(/[^\w.-]+/g, "_").replace(/\.(conf|txt)$/i, "") + "." + ext; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// Turn-proxy client-artifact encoders live in the shared turn-artifacts.js (window.SWGTurn) so the
// admin app and the subscription page build byte-identical configs from ONE source. _b64ToBytes stays
// here (used beyond turn, e.g. subDec).
function _b64ToBytes(b64) { try { const s = atob(String(b64 || "").trim()); const a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a; } catch (_) { return new Uint8Array(0); } }

// Client-import artifact for a peer behind a turn-proxy — the per-fork wire formats live in the shared
// turn-artifacts.js (window.SWGTurn), loaded by both the admin app and the subscription page.
// `title` — the connection's title (js/peer-ui.js connTitleOf): the app's own per-(fork, OS) server name wins, else it names the connection.
export function turnArtifact(baseConf, tp, vkLink, vkLinks, asClient, os, title) {
  const fork = turnFork(tp.service);
  if (SWGTurn.setForkLabel) SWGTurn.setForkLabel(forkLabel);   // {fork} in a server name is the catalog's name (q189 HE-8)
  if (SWGTurn.setCliAuthors) SWGTurn.setCliAuthors(f => ((((Store.turnCatalog || {}).servers) || []).find(x => x.id === f) || {}).cli_authors);   // the served CLI builds
  // Every client (the server's own OR a cross-fork one) gets the admin's saved values for THIS (server, client, OS); the encoder
  // fills anything unset with the app's own default. `os` omitted → the client's primary platform (config-gen has
  // no device context yet; the sub page can pass the visitor's OS later).
  const native = (typeof SWGTurn.nativeEncoder === "function") ? SWGTurn.nativeEncoder(fork) : null;
  const cs = turnClientSettingsFor(fork, asClient || native, os);
  return SWGTurn.artifact(baseConf, tp, vkLink, cs, vkLinks, asClient, title);
}
// The client apps a server offers → {id, encoder, name, cls, plat, cross}, taken from the COMPAT MATRIX,
// which is the one authority on whether a (fork, app) pairing connects at all — a client absent from it has
// no usable connection and must never be offered. The per-fork `clients` list used to drive this, and drifted
// from the matrix twice (ildarmaga hid its own native app; samosvalishe hid a working obfuscated pairing), so
// membership now comes straight from the authority and the two can no longer disagree.
// Ordered the way the sub page ranks, so both surfaces agree: native apps, friendly apps, then each band's
// CLI, then plain last. The sort is stable, so within a band the catalog's authored order survives.
// `clients` remains ONLY as the fallback for a legacy catalog that predates `compat` (an old serve.json) —
// the same condition sub.js gates its own legacy fallback on.
export function turnClientsFor(fork) {
  const cmap = (Store.turnCatalog && Store.turnCatalog.clients) || {};
  const f = turnForkList().find(x => x.id === fork) || {};
  const compat = f.compat || {};
  const hasCompat = Object.keys(compat).length > 0;
  const ids = hasCompat ? Object.keys(compat) : (f.clients || []);
  const native = (typeof SWGTurn.nativeEncoder === "function") ? SWGTurn.nativeEncoder(fork) : null;
  const PL = { android: "Android", ios: "iOS", windows: "Windows", linux: "Linux", macos: "macOS" };
  const isCli = id => id === "sidecar" || (cmap[id] || {}).encoder === "sidecar";
  const rank = id => { const cl = compat[id], cli = isCli(id);   // mirrors sub.js's rank(): apps before sidecars in each band, plain last
    return cl === "native" ? (cli ? 3 : 1)
      : (cl === "friendly" || cl === "friendly_core") ? (cli ? 4 : 2)
      : cl === "plain" ? (cli ? 6 : 5) : 9; };
  const out = ids.map(id => {
    const c = cmap[id] || {}; const plat = Object.keys(c.platforms || {})[0];
    return { id, encoder: c.encoder || id, name: c.name || id, cls: compat[id] || "",
             plat: plat ? (PL[plat] || plat) : "", cross: (c.encoder || id) !== native };
  });
  // legacy catalog has no bands to rank by → keep the old "own app first" ordering
  return hasCompat ? out.sort((a, b) => rank(a.id) - rank(b.id))
                   : out.sort((a, b) => (a.cross ? 1 : 0) - (b.cross ? 1 : 0));
}
// A FUNCTION: a module-level T() is evaluated at import, before loadLang() resolves, and would freeze
// this warning in English for the life of the page (same rule as ui.js's label tables).
// the catalog client id whose encoder matches (clients map their own encoder; id==encoder for most)
function _clientIdForEncoder(encoder) {
  const cmap = (Store.turnCatalog && Store.turnCatalog.clients) || {};
  for (const cid in cmap) if ((cmap[cid].encoder || cid) === encoder) return cid;
  return encoder;
}
// merged client-app settings for (server, client, OS): the client's own schema defaults overlaid by the admin's
// saved values at panel_settings.turn_client_settings[fork][clientId][os]. `os` omitted → the client's primary
// platform. Fed into the config/QR/link encoder (the SETTINGS SPLIT). The SCHEMA is per-client (unchanged); this
// just selects WHICH saved value-set to apply.
export function turnClientSettingsFor(fork, encoder, os) {
  const cmap = (Store.turnCatalog && Store.turnCatalog.clients) || {};
  const cid = _clientIdForEncoder(encoder);
  const c = cmap[cid] || {};
  const srv = ((Store.turnCatalog || {}).servers || []).find(s => s.id === fork);   // the mysorez app's knobs depend on the fork's core → prefer the per-(fork,client) schema
  const schema = (srv && srv.client_schemas && srv.client_schemas[cid]) || c.settings || [];
  const useOs = os || Object.keys(c.platforms || {})[0] || "";
  const saved = (((((Store.panelSettings && Store.panelSettings.turn_client_settings) || {})[fork]) || {})[cid] || {})[useOs] || {};
  const out = {};
  for (const d of schema) { const v = saved[d.key]; out[d.key] = (v === undefined || v === null) ? d.default : v; }
  return out;
}

// ───────────────────────── QR ─────────────────────────
export function qrDataURL(text, targetPx) {
  const q = qrcode(0, "L");
  q.addData(text); q.make();
  const n = q.getModuleCount(), quiet = 4, total = n + quiet * 2;
  const cell = Math.max(3, Math.floor((targetPx || 360) / total));
  const size = total * cell;
  const c = document.createElement("canvas"); c.width = c.height = size;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, size, size);
  ctx.fillStyle = "#000";
  for (let r = 0; r < n; r++)
    for (let col = 0; col < n; col++)
      if (q.isDark(r, col)) ctx.fillRect((col + quiet) * cell, (r + quiet) * cell, cell, cell);
  return c.toDataURL("image/png");
}
/* "set one up in <a>Settings → …</a>" — the placeholder is a LINK, so the sentence cannot be one text node.
   Translated whole and split on its own marker, so each language keeps its word order around the link. */
function vaultMissing(onNav) {
  const [before, after] = Tsplit("No Encryption Vault is set up yet — set one up in {where}, then try again.", "where");
  return html`<${Fragment}>${before}<a href="#/panel/settings" onClick=${onNav}>${T("Settings → Client configs → Encryption")}</a>${after}<//>`;
}

// A sheet that re-renders on every poll (the router config's, while a keep may still land) shows the same config again
// without encoding it again (backlog C review F5) — memoised PER QR, so the image (it encodes a private key) goes with the
// QR that showed it: a module-wide cache kept up to 8 keys in the tab after the sheet closed and the vault locked (verify F7)
export function QR({ conf, label, px }) {
  const src = useMemo(() => { try { return qrDataURL(conf, px || 360); } catch (_) { return null; } }, [conf, px]);
  if (!src) return html`<div class="qr-fail">${T("config too large")}<br>${T("to encode as QR")}</div>`;
  return html`<div class="qr" title=${T("Tap to enlarge for scanning")} onClick=${() => qrZoom(conf, label)}>
    <img class="qrimg" alt=${T("config QR")} src=${src}/></div>`;
}
export let qrZoomEl = null;   // the open QR enlargement, if any — Esc collapses it (instead of closing the modal)
export function qrZoom(conf, label) {
  if (qrZoomEl) { try { qrZoomEl.remove(); } catch (_) {} qrZoomEl = null; }
  let img;
  try { img = `<img class="qrimg" alt="${esc(T("config QR"))}" src="${qrDataURL(conf, 920)}">`; }
  catch (e) { img = `<div class="qr-fail">${esc(T("config too large to encode"))}</div>`; }
  const ov = document.createElement("div");
  ov.className = "qr-overlay";
  ov.innerHTML = `<div class="qr-overlay-inner"><div class="qr-overlay-card">${img}</div>` +
    `<div class="qr-overlay-cap">${label || esc(T("Scan in WireGuard / AmneziaWG"))}</div></div>`;
  const onKey = e => { if (e.key === "Escape") { e.preventDefault(); e.stopImmediatePropagation(); close(); } };
  function close() { try { ov.remove(); } catch (_) {} if (qrZoomEl === ov) qrZoomEl = null; document.removeEventListener("keydown", onKey, true); }
  ov.onclick = close;
  document.addEventListener("keydown", onKey, true);
  qrZoomEl = ov;
  document.body.appendChild(ov);
}
export function dataUrlToBlob(url) {
  const comma = url.indexOf(","), meta = url.slice(0, comma), b64 = url.slice(comma + 1);
  const mime = (meta.match(/:(.*?);/) || [])[1] || "image/png";
  const bin = atob(b64), arr = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) arr[i] = bin.charCodeAt(i);
  return new Blob([arr], { type: mime });
}
// Copy the QR *image* (a PNG) to the clipboard — used when the QR is what's on screen, so Copy acts on
// what you see rather than the hidden config text. Mirrors sub.js copyImage.
export function copyQrImage(text, what) {
  let url; try { url = qrDataURL(text, 640); } catch (_) { toast(T("QR too large to copy as an image."), "err", 2200); return; }
  if (!window.ClipboardItem || !navigator.clipboard || !navigator.clipboard.write) { toast(T("This browser can't copy an image."), "err", 2200); return; }
  try {
    const blob = dataUrlToBlob(url), item = {}; item[blob.type] = blob;
    navigator.clipboard.write([new ClipboardItem(item)]).then(() => toast(T("{what} copied.", { what: what || "QR" }), "ok", 1500), () => toast(T("Copy failed."), "err", 2200));
  } catch (_) { toast(T("Copy failed."), "err", 2200); }
}

// resolve a per-target client config: session (built at creation) → stored → none
// Resolve a peer's config and RE-RENDER it on the fly: client-side fields (private key, address,
// DNS, MTU, AllowedIPs, keepalive, PSK) come from the stored/session source, but the server-facing
// fields (Endpoint, server PublicKey, AmneziaWG params) are rebuilt from the CURRENT interface
// metadata — so an interface endpoint change shows up in every config/QR without a re-issue.
export function rerenderConf(text, node, iface) {
  if (!text) return text;
  const meta = Store.ifaceMeta(node, iface);
  if (!meta) return text;
  // surgical in-place updates: swap the Endpoint line and refresh any existing AmneziaWG param
  // lines to the interface's current values — never rebuild the rest, so it can't be malformed.
  let out = text;
  if (meta.endpoint) out = out.replace(/^([ \t]*Endpoint[ \t]*=).*$/m, (m, p1) => p1 + " " + meta.endpoint);
  const awg = meta.awg_params || {};
  const lineRe = k => new RegExp("^([ \\t]*" + k + "[ \\t]*=).*$", "m");
  if (!Object.keys(awg).length) return out;   // no AWG dict to render from (a report without one): leave the block as it is
  // …and a 2.0 line the config has while the interface no longer does (a field set to none, docs/AWG-OMIT-AND-MESH-GEN-PLAN.md
  // A6) takes the same whole-block rebuild below: refreshing only the lines the meta has kept the removed one for ever.
  if (!AWG_ORDER.slice(AWG3_FROM).some(k => awg[k] != null || lineRe(k).test(out))
      && !AWG_ORDER.slice(0, AWG3_FROM).some(k => awg[k] == null && lineRe(k).test(out))) {
    for (const k of AWG_ORDER) {
      if (awg[k] == null) continue;
      const re = lineRe(k);
      if (re.test(out)) out = out.replace(re, (m, p1) => p1 + " " + awg[k]);
    }
    return out;
  }
  // …but where AmneziaWG 3.x is in play — the interface has a 3.x key, or this config was built while it did — the whole
  // AWG block and the keepalive are rebuilt from the live meta (docs/AWG3-PLAN.md §7.5, trap 9): refreshing only the lines
  // a config already has froze it at the generation it was built with, so one built before a switch to 3.1 never gained
  // the HeaderProtectionKey, and one built before a switch back kept it — neither connects. The block goes where it was
  // (or after MTU, where buildConf puts it); lines outside [Interface] are never touched.
  const L = out.split("\n");
  let end = L.findIndex(l => /^[ \t]*\[Peer\]/i.test(l));
  if (end < 0) end = L.length;
  const keep = [];
  let at = -1, mtuAt = -1;
  L.forEach((l, i) => {
    const m = i < end && l.match(/^[ \t]*([A-Za-z0-9]+)[ \t]*=/);
    if (m && AWG_ORDER.includes(m[1])) { if (at < 0) at = keep.length; return; }
    if (m && m[1] === "MTU") mtuAt = keep.length + 1;
    keep.push(l);
  });
  if (at < 0) at = mtuAt >= 0 ? mtuAt : keep.findIndex(l => /^[ \t]*\[Peer\]/i.test(l)) - 1;
  keep.splice(Math.max(at, 1), 0, ...awgConfLines(awg));
  return keep.join("\n").replace(/^([ \t]*PersistentKeepalive[ \t]*=[ \t]*)(\d+)(?:[ \t]*-[ \t]*\d+)?[ \t]*$/m,
    (m, p1, k) => p1 + clientKeepalive(k, awg));
}
// The four non-secret render parameters for ONE deployment of one peer (DNS / MTU / AllowedIPs / keepalive):
// the interface's LIVE defaults, under the peer-wide overrides, under THIS target's own. Byte-for-byte the
// same rule as swg-panel-server's effective_client_params — see that docstring for why the rule lives in one
// place and is copied rather than paraphrased. `target` is the peer's {node,iface,...} entry being rendered:
// this used to take only (peer, meta), so it could not do the per-target merge swg-sub does, and a peer with
// a per-target MTU rendered one config in this panel's QR and a different one on its own subscription page.
export function effectiveClientParams(peer, target, meta) {
  const pov = (peer && peer.overrides) || {}, tov = (target && target.overrides) || {};
  const ov = { ...pov, ...tov };                       // the deployment's own setting wins, field by field
  meta = meta || {};
  // no per-peer/per-deployment keepalive -> the interface's, else 25
  const ka = (typeof ov.keepalive === "number") ? ov.keepalive
           : ((typeof meta.keepalive === "number") ? meta.keepalive : 25);
  return {
    // dns=[] is meaningful — an explicit "no DNS line" — so the test is "is there a list", not "is it truthy"
    dns: Array.isArray(ov.dns) ? ov.dns.slice() : ((meta.dns || []).slice()),
    mtu: ov.mtu || meta.mtu || 1280,
    allowed: ov.allowed || "0.0.0.0/0, ::/0",
    keepalive: ka,
  };
}

// "We could not ask" — distinct from "we asked and there is none". Returned by blobConfig and consumed by
// getConfig, which must not record a miss for a peer it never reached.
export const CONF_UNREACHABLE = Symbol("conf-unreachable");
// The blob EXISTS and the panel served it — but the bucket key that opens it was sealed under a previous
// encryption key, so it can never be decrypted. Distinct from UNREACHABLE (a transport failure, retry later)
// and from null (no config stored): this one is permanent, and the only way back is to re-issue the peer.
export const CONF_SEALED_OLD = Symbol("conf-sealed-old");
const _confUnreach = new Map();
const _confSealed = new Map();   // pubkey|node|iface → seen-at; blob present but sealed under a replaced key   // "pubkey|node|iface" -> when the last lookup could not reach the panel
export function confWasUnreachable(pubkey, node, iface) { return _confUnreach.has(pubkey + "|" + node + "|" + iface); }
export function confWasSealedOld(pubkey, node, iface) { return _confSealed.has(pubkey + "|" + node + "|" + iface); }

// The ENCRYPTED-AT-REST config path: fetch the peer's ciphertext blob, decrypt it in-browser with the
// user's unlock-key (recovered from the vault), and rebuild the config LIVE from the decrypted {k,p} +
// the peer's overrides + the interface's current params. Returns null (caller falls back to plaintext /
// session) when the peer is unassigned, the vault is locked, or no blob exists yet. Never sends a key.
export async function blobConfig(peer, node, iface) {
  if (!peer || !subSKCached()) return null;                // user_id optional — unassigned peers use the orphan bucket
  const t = (peer.targets || []).find(x => x.node === node && x.iface === iface);
  const meta = Store.ifaceMeta(node, iface);
  if (!t || !meta) return null;
  let sec, unlockKey;
  try {
    const r = await api.subBlobGet(peer.id);
    // ⚠️ A TRANSPORT FAILURE IS NOT AN ANSWER. `r` is null/!ok when the panel could not be reached at all
    // (restarting, proxy blip, tab offline). Collapsing that into the same `null` as "this peer has no
    // blob" made the sheet state, flatly, "No stored config — re-issue this peer" for a peer whose
    // ciphertext was sitting on disk the whole time — and getConfig() then PERSISTED that verdict to
    // localStorage, so it survived a reload and was cleared only by a rekey, which is the very
    // destructive act the message recommends. Observed on a live panel mid-restart.
    if (!r || r.ok === false) return CONF_UNREACHABLE;
    if (!r.data || !r.data.sec) return null;
    sec = r.data.sec;
    const buid = r.data.user_id || peer.user_id || SUB_ORPHAN;   // decrypt with the key of the bucket the blob is IN
    const users = await subUsersMap();
    if (users === SUB_USERS_UNREAD) return CONF_UNREACHABLE;      // the records couldn't be read either: no answer, as above
    const rec = users[buid];
    if (!rec || !rec.unlock_by_sk) return null;
    // NOT inside the transport catch. Unwrapping is a CRYPTO step, and folding its failure into
    // CONF_UNREACHABLE told the operator "couldn't reach the panel — try again in a minute" about a blob the
    // panel had just served, for a key that will never open it however long they wait. Observed for real.
    try {
      unlockKey = await subRecoverUnlock(rec);   // unlock-key only (works whether or not the user is subscribed)
    } catch (_) {
      return CONF_SEALED_OLD;
    }
  } catch (_) { return CONF_UNREACHABLE; }     // fetch threw → we did not learn anything about this peer
  try {
    let secret;
    // GCM refuses a blob sealed under a key this bucket's unlock-key is not (one moved in from another bucket): the same
    // answer as an unwrap that fails above — not "no stored config", which recommends re-issuing as if nothing were there
    try { secret = JSON.parse(new TextDecoder().decode(await subDec(unlockKey, sec))); } catch (_) { return CONF_SEALED_OLD; }
    if (!secret || !secret.k) return null;
    return clientConf(peer, t, meta, secret.k, secret.p || peer.psk);
  } catch (_) { return null; }
}
// A deployment's client config from the peer's key, built one way: a first key's QR on the Targets sheet is then the QR this key
// rebuilds later from the store, field for field.
export function clientConf(peer, t, meta, privkey, psk) {
  const eff = effectiveClientParams(peer, t, meta);
  return buildConf({ privkey, address: (t.ip || "").split("/")[0] + "/32", dns: eff.dns, mtu: eff.mtu, awg_params: meta.awg_params,
    server_pubkey: meta.public_key, psk, endpoint: meta.endpoint, allowed: eff.allowed, keepalive: eff.keepalive });
}

// A dial-in exit's ROUTER key is kept in the same store (1.8.11 S9c), in its node's bucket (SUB_EXIT_PFX on the server):
// {k: the router's private key, n: the node's public key}, encrypted here under the bucket's unlock-key as a peer's {k, p}
// is. The config itself is never stored — it is rebuilt from the exit's stored profile each time it is shown.
export const exitBucket = nid => "_x_" + nid;
// Keeps skipped while the vault was locked — "node|exit" → exitKeepRouter's arguments. The router's private key lives only
// in this tab, so, as a peer's in _pendingPublish, unlocking later in the same session still keeps it (subFlushPending).
const _pendingKeep = new Map();
// "node|exit" → why the last try to keep a queued one failed (a flush after an unlock), so the open sheet can say it (s9c F60)
const _keepFail = new Map();
// What exitKeepRouter answers while the vault is locked: a sentinel, not a sentence — a sentence compared against T() stops
// matching after a language switch (s9d F10)
export const EXIT_KEEP_LOCKED = Symbol("exit-keep-locked");
// The keep of this exit's router key as this tab knows it: "queued" (waiting for an unlock), a sentence (its last try failed —
// still queued, or refused for good and dropped), or null (nothing waiting: kept). The router sheet reads it again after a
// flush (s9d F11).
export function exitKeepState(nid, exitId) {
  const pk = nid + "|" + exitId;
  return _keepFail.get(pk) || (_pendingKeep.has(pk) ? "queued" : null);
}
// → true (kept), false (the store is off), EXIT_KEEP_LOCKED, or a sentence saying why it was not kept. Never throws.
export async function exitKeepRouter(nid, exitId, routerPub, routerPriv, nodePub, nodePriv) {
  if (Store.storeMode !== "encrypted") return false;
  const pk = nid + "|" + exitId;
  try {
    if (!subSKCached()) { _pendingKeep.set(pk, [nid, exitId, routerPub, routerPriv, nodePub, nodePriv]); _keepFail.delete(pk); return EXIT_KEEP_LOCKED; }
    const uid = exitBucket(nid), unlockKey = await ensureUserUnlockKey(uid);
    // null is either a key this vault cannot open or a refused mint — the map ensureUserUnlockKey just read says which
    if (!unlockKey) {
      const sealed = !!((await subUsersMap())[uid] || {}).unlock_by_sk;
      const why = sealed ? T("its encryption bucket was sealed with a previous encryption key") : T("couldn't store the router config");
      // a queued keep says why it failed, as the request's own failures do — and a sealed bucket opens on no later unlock
      // either, so it is not re-tried on each one (backlog C review F1)
      if (_pendingKeep.has(pk)) { _keepFail.set(pk, why); if (sealed) _pendingKeep.delete(pk); }
      return why;
    }
    const sec = await subEnc(unlockKey, new TextEncoder().encode(JSON.stringify({ k: routerPriv, n: nodePub })));
    // the node key sealed inside, named by the digest the panel stamps from the record — a re-paste in between is refused
    const nkh = (await sha256hex(nodePriv)).slice(0, 16);
    const r = await api.subExitBlob({ node: nid, exit: exitId, pub: routerPub, nkh, sec });
    if (r && r.ok !== false) { _pendingKeep.delete(pk); _keepFail.delete(pk); return true; }   // only now: a failed keep stays queued
    const why = srvText(r) || T("couldn't store the router config");
    // …unless the panel refused it for good — the exit is gone, its keys changed since, the request is malformed: re-posting
    // that on every unlock would fail the same way for ever (s9c F57)
    if (_pendingKeep.has(pk)) _keepFail.set(pk, why);
    if (r && ["stale", "not_found", "bad_request"].includes(r.code)) _pendingKeep.delete(pk);   // its reason stays for the sheet
    return why;
  } catch (e) { const why = String((e && e.message) || e); if (_pendingKeep.has(pk)) _keepFail.set(pk, why); return why; }
}
// A kept key the vault is locked for: the caller asks to unlock (whatever the store's mode now) and reads again.
export const EXIT_LOCKED = Symbol("exit-locked");
// → {k, n, pub}; null when none is kept; EXIT_LOCKED; CONF_UNREACHABLE / CONF_SEALED_OLD as blobConfig says them. One request:
// the bucket's wrapped unlock-key comes with the ciphertext, so a blip in a second read cannot turn into "nothing kept".
export async function exitRouterKey(nid, exitId) {
  let r, unlockKey;
  try {
    r = await api.subExitBlobGet(nid, exitId);
    if (r && r.code === "not_found") return null;                 // no longer a dial-in exit here: nothing to show
    if (!r || r.ok === false || !r.data) return CONF_UNREACHABLE;
    if (!r.data.sec) return null;
    if (!subSKCached()) return EXIT_LOCKED;
    if (!r.data.unlock_by_sk) return CONF_SEALED_OLD;             // a key with no bucket key: nothing here opens it
    try { unlockKey = await subRecoverUnlock(r.data); } catch (_) { return CONF_SEALED_OLD; }
  } catch (_) { return CONF_UNREACHABLE; }
  try {
    const s = JSON.parse(new TextDecoder().decode(await subDec(unlockKey, r.data.sec)));
    return s && s.k && s.n ? { k: s.k, n: s.n, pub: r.data.pub || "" } : null;
  } catch (_) { return CONF_SEALED_OLD; }                         // GCM refused it: sealed under a key this vault does not hold
}

// A config the server currently can't build (e.g. the peer's interface is a ghost — gone with no key) returns
// EMPTY every time. Without a memory of that, a QR/config view re-requests it on every render/remount and floods
// the console + server with identical 404s. Remember an empty result per (pubkey,node,iface) and skip re-fetching
// it — invalidated by a configEpoch bump (an action that could change the answer: create / rekey / vault unlock)
// or a short TTL (so a restored interface self-heals without a manual refresh).
const _configMiss = new Map();   // "pubkey|node|iface" -> { epoch, at }
const _CONFIG_MISS_TTL = 30000;
function _configMissFresh(mk) {
  const m = _configMiss.get(mk);
  return !!(m && m.epoch === Store.configEpoch && (Date.now() - m.at) < _CONFIG_MISS_TTL);
}
export function getConfig(pubkey, node, iface) {
  const s = Store.sessionConfigs[pubkey];
  if (s && s[tkey(node, iface)]) return Promise.resolve(rerenderConf(s[tkey(node, iface)], node, iface));
  const peer = (Store.recon.peers || []).find(p => p.pubkey === pubkey);
  const mk = pubkey + "|" + node + "|" + iface;
  // An interface its node no longer reports leaves nothing to build a config from, which says nothing about the key: no lookup and
  // no miss. A miss outlived the interface's return by 30 s, and the card said "No stored config — re-issue" right after a Restore.
  if (!Store.ifaceMeta(node, iface)) return Promise.resolve(null);
  if (_configMissFresh(mk)) return Promise.resolve(null);   // known-empty this epoch → don't re-hammer the server
  // ⚠️ A MISS IS ONE DEPLOYMENT'S, NOT THE PEER'S, so it stays here and never reaches _subNoConf. A csqtt / WDTT
  // deployment has no config at all, an interface the node stopped reporting can't be built, a failed read of the
  // escrow is no answer — and each of those marked the WHOLE peer: its WireGuard config stopped being asked for, blob
  // and all, and the sheets said "private key isn't available" and "No stored config — re-issue" about a working key.
  const miss = () => { _configMiss.set(mk, { epoch: Store.configEpoch, at: Date.now() }); };
  const hit = () => { _configMiss.delete(mk); _confSealed.delete(mk); if (peer) subNoConfClear(peer.id); };   // an older «sealed» verdict too: a take-over since opens it
  // encrypted-at-rest blob first (assigned peer + vault unlocked); else the transitional plaintext store.
  return blobConfig(peer, node, iface).then(c => {
    if (c === CONF_UNREACHABLE) { _confUnreach.set(mk, Date.now()); return null; }   // learned nothing — do NOT miss()
    if (c === CONF_SEALED_OLD) {                // permanent: the key is gone, not the panel —
      _confSealed.set(mk, Date.now());
      // …but a panel still migrating may hold this peer's config in plaintext too, and that one still opens (backlog C review F2)
      if (!(Store.configsPlaintext > 0)) return null;
      // no copy either: asked once this epoch, not on every render (verify F8)
      const sealedMiss = () => { miss(); return null; };
      return api.config(pubkey, node, iface).then(r => {
        const conf = rerenderConf(r.ok ? r.data.config : null, node, iface);
        if (!conf) return sealedMiss();
        _confSealed.delete(mk); hit();
        return conf;
      }).catch(sealedMiss);
    }
    _confUnreach.delete(mk);
    if (c) { hit(); return c; }
    // /api/config is the LEGACY plaintext endpoint; in the (normal) encrypted-at-rest steady state there are no
    // plaintext files, so it 404s for every peer. Only probe it while legacy files still await migration —
    // otherwise skip it, which is what killed the recurring /api/config 404 flood.
    if (Store.configsPlaintext > 0) return api.config(pubkey, node, iface).then(r => {
      const conf = rerenderConf(r.ok ? r.data.config : null, node, iface);
      if (conf) hit(); else miss();
      return conf;
    }).catch(() => { miss(); return null; });
    miss();
    return null;
  });
}
export function anySessionConf(pubkey) {
  const s = Store.sessionConfigs[pubkey]; return s ? (Object.values(s)[0] || null) : null;
}



// A blocking prompt for a user-triggered action that needs the encryption key when it isn't unlocked this
// session. Explains WHY the key is needed and the cost of skipping; "Unlock & continue" proceeds, "Skip"
// continues without the encrypted step. Resolves the ensureVaultUnlocked() promise with true/false.
export function VaultPromptSheet({ opts, onDone }) {
  const [pw, setPw] = useState(""); const [busy, setBusy] = useState(false);
  const [keep, setKeep] = useState(subPersistOn());   // "keep this device unlocked" — device-persist opt-in
  const [exists, setExists] = useState(null);   // null = checking; whether an encryption vault is set up at all
  useEffect(() => { let ok = true; api.subVault().then(r => { if (ok) setExists(!!(r && r.ok && r.data && r.data.exists)); }).catch(() => { if (ok) setExists(false); }); return () => { ok = false; }; }, []);
  const done = v => { closeModal(); onDone(v); };
  const unlock = async () => {
    if (!pw || busy) return; setBusy(true);
    try { await subUnlock(pw); subSetPersist(keep); Store.configEpoch++; bus.emit(); setBusy(false); done(true); }
    catch (e) { setBusy(false); toast((e && e.message) || T("That password didn’t unlock the Encryption Vault."), "err"); }
  };
  return html`<${Sheet} title=${opts.title || T("Enter your password to continue")} width=${480} onClose=${() => done(false)}
    foot=${html`<${Fragment}><span class="grow"></span>
      <button class="btn btn-ghost btn-dismiss" disabled=${busy} onClick=${() => done(false)}>${T("Skip")}</button>
      <button class="btn btn-primary" disabled=${busy || !pw || exists === false} onClick=${unlock}>${busy ? T("Unlocking…") : T("Unlock vault")}</button></>`}>
    <div class="vaultprompt">
      <p class="vp-reason">${opts.reason || T("This action needs your Encryption Vault, which isn’t unlocked in this session.")}</p>
      ${exists === false
        ? html`<div class="notice err"><${Ic} i="warn"/><span>${vaultMissing(() => done(false))}</span></div>`
        : html`<${Fragment}><div class="field"><label>${T("Panel password")}</label>
            <input class="subpw" type="password" autofocus value=${pw} autocomplete="off" placeholder=${T("Panel password")}
              onKeyDown=${e => { if (e.key === "Enter") unlock(); }} onInput=${e => setPw(e.target.value)}/></div>
            <div class="vp-keep"><label class="vp-keep-row"><input type="checkbox" checked=${keep} onChange=${e => setKeep(e.target.checked)}/> <span>${T("Keep this device unlocked")}</span></label>
              <div class="hint">${T("Stay unlocked across restarts on this device — the key is stored only here, never sent to the server.")}</div></div><//>`}
      <div class="notice warn vp-skip"><${Ic} i="info"/><span><b>${T("If you skip:")}</b> ${opts.consequence || T("the action completes, but anything that needed the key won’t be saved.")}</span></div>
    </div>
  <//>`;
}

/* ── Taking over a transfer's keys: the screens (docs/TRANSFER-KEYS-PLAN.md §6, the operator's «A and C», 2026-12-16) ──
   Normally there is nothing to show: the keys arrive sealed for this vault and the take-over runs by itself at an unlock.
   These appear only for what it could not do alone — a transfer made before this existed (no sealed copies), the other
   panel gone, plain HTTP, or an unlock skipped there — and ask for that panel's encryption key once. The strip on Users
   covers every such user; the node's «Transferred here» sheet offers the same for its own users. */
export function takeOverCount() { return takeOver.left.length; }
const _fromText = () => takeOverFrom().join(", ") || T("from|another panel");   // after «from»: ru needs the genitive
export function TakeOverField({ onDone, from }) {
  const [k, setK] = useState(""); const [busy, setBusy] = useState(false); const [err, setErr] = useState("");
  const go = async () => {
    if (busy || !k.trim()) return;
    setBusy(true); setErr("");
    try {
      const r = await subTakeOver(k);
      if (r.unread) setErr(T("Couldn't read the users' keys just now — try again in a moment."));
      else if (!r.opened) setErr(T("That key doesn't open these users' keys — it needs the encryption key of the panel they came from ({v1}).", { v1: from || _fromText() }));
      else if (!r.took) setErr(T("The key fits, but the panel didn't save the keys just now — try again in a moment."));
      else if (onDone) onDone(r);
    } catch (e) { setErr(String((e && e.message) || e)); }
    setK(""); setBusy(false);   // the other panel's key leaves the page with the attempt, whatever it did
  };
  return html`<${Fragment}>
    <div class="field"><label>${from || takeOverFrom().length === 1 ? T("Encryption key of {v1}", { v1: from || takeOverFrom()[0] }) : T("The other panel's encryption key")}</label>
      <input type="password" value=${k} autocomplete="off" spellcheck="false" onInput=${e => setK(e.target.value)} onKeyDown=${e => { if (e.key === "Enter") go(); }}/>
      <div class="hint">${T("On that panel: Settings → Client configs → Encryption → «Show encryption key» → «Copy». The key is used only in this browser, only now, and is not kept anywhere.")}</div></div>
    <button class="btn btn-primary btn-mini" disabled=${busy || !k.trim()} onClick=${go}>${busy ? T("Taking over…") : T("Take over the keys")}</button>
    ${err ? html`<div class="formmsg err">${err}</div>` : null}
  <//>`;
}
function TakeOverSheet() {
  const n = takeOverCount(), links = !n && !takeOver.orphan && takeOver.links.length;   // only changed links: every key is this vault's
  return html`<${Sheet} title=${T("Take over keys from another panel")} width=${560} onClose=${closeModal}
    foot=${html`<${Fragment}><span class="grow"></span><button class="btn btn-ghost btn-dismiss" onClick=${closeModal}>${T("Close")}</button><//>`}>
    <p class="hint" style="margin:0 0 12px">${links
      ? T("Links changed on {v2}: {v1}. Paste that panel's encryption key once — this panel then goes by the links the users have now.", { v1: plural(links, "user"), v2: _fromText() })
      : n
      ? T("Moved here by a transfer from {v2}: {v1}. Paste that panel's encryption key once — this panel re-seals their keys with its own vault.", { v1: plural(n, "user"), v2: _fromText() })
      : T("Unassigned devices came here by a transfer from {v1}. Paste that panel's encryption key once — this panel re-seals their configs with its own vault.", { v1: _fromText() })}</p>
    <${TakeOverField} onDone=${() => closeModal()}/>
    <div class="notice ok" style="margin-top:12px"><${Ic} i="check"/><span>${links
      ? T("The links the users have now will open here; the ones they replaced stop opening.")
      : T("The users' keys don't change — only what they're sealed with. Their links and configs stay as they are.")}</span></div>
  <//>`;
}
export function KeysSealedBanner() {
  const n = takeOverCount(), links = !n && !takeOver.orphan && takeOver.links.length;
  if (!subSKCached() || takeOver.hidden || !(n || takeOver.orphan || links)) return null;
  return html`<div class="banner warn"><${Ic} i="warn"/><div class="banner-body">
    <b>${links ? T("Links changed on another panel: {v1}.", { v1: plural(links, "user") }) : n ? T("Encryption keys still sealed by another panel: {v1}.", { v1: plural(n, "user") }) : T("Unassigned devices' configs are still sealed by another panel.")}</b>
    ${" "}${links ? T("The links of these users were changed or turned off on {v1}. This panel still goes by the old ones, so the links the users have now may not open here.", { v1: _fromText() })
      : T("They came here by a transfer from {v1}. Until they are taken over, their stored configs don't open here and new devices' configs aren't stored. Nothing changes for the users themselves.", { v1: _fromText() })}
    <div class="chiprow" style="margin-top:9px">
      <button class="btn btn-primary btn-mini" onClick=${() => pushModal(html`<${TakeOverSheet}/>`)}>${T("Take over the keys…")}</button>
      <button class="btn btn-ghost btn-mini" onClick=${() => { takeOver.hidden = true; bus.emit(); }}>${T("Hide")}</button>
    </div></div></div>`;
}
