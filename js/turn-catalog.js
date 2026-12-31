/* turn-catalog.js — which turn-proxy forks exist, and what each one is.
 *
 * LAYER 1 (see docs/APP-JS-SPLIT-PLAN.md). Imports store + theme.
 *
 * Both halves of the catalog live here: the boot/offline FALLBACK data, and the accessors that prefer the
 * SERVED catalog (Store.turnCatalog) over it. They were split across 6,000 lines of app.js — the fallback
 * const near the top and the accessors down in the turn UI — which is what forced turnOwner's hand-rolled
 * TDZ guard. One module, one answer to "what is this fork".
 *
 * It started as a layer-0 leaf holding only the data; the accessors read Store, so bringing them here
 * moves the whole module up a layer rather than leaving the catalog answerable from two places.
 */

import { Store } from "./store.js";
import { pickThemed } from "./theme.js";

// `turnForks()` returns the served catalog mapped to the shape the SPA has always used ({id,label,owner,wrap,
// keyflag,color,colorL,protocols}); this array is only the boot/offline FALLBACK (and a mixed-version safety
// net if the panel predates the catalog). Keep it in step with TURN_SERVERS. `protocols` (a fork missing "awg"
// is WireGuard-only) supersedes the old TURN_WG_ONLY set. See docs/TURN-PROXY-OVERHAUL-PLAN.md.
// WireGuard-only rationale: anton48 (iOS) has no AmneziaWG fields. samosvalishe (hackdiaz) carries AmneziaWG since
// free-turn-proxy v3.2.0, as TURN_SERVERS says. WINGS-N is app-integrated but DOES support awg; the sidecar forks relay UDP transparently.
// Order mirrors the panel's TURN_SERVER_ORDER (cacggghp + WINGS-N pinned, then by server+app stars). This is
// only the boot/offline fallback; the served catalog is authoritative.
export const TURN_FORKS_FALLBACK = [
  { id: "cacggghp", label: "cacggghp", owner: "cacggghp/vk-turn-proxy", wrap: "", keyflag: "-wrap-key", color: "#5FB0E0", colorL: "#2C7EC0", protocols: ["wg", "awg"], hidden: true },
  { id: "WINGS-N", label: "WINGS-N", owner: "WINGS-N/vk-turn-proxy", wrap: "-wrap-mode on", color: "#C98BE0", colorL: "#9B4FC7", protocols: ["wg", "awg"] },
  { id: "MYSOREZ", label: "MYSOREZ", owner: "MYSOREZ/vk-turn-proxy", wrap: "", keyflag: "-wrap-key", color: "#4FC7B4", colorL: "#12897A", protocols: ["wg", "awg"], hidden: true },
  { id: "samosvalishe", label: "hackdiaz", owner: "hackdiaz-dev/free-turn-proxy", wrap: "-obf-profile rtpopus", keyflag: "-obf-key", color: "#E0A85F", colorL: "#C07A1E", protocols: ["wg", "awg"] },
  { id: "anton48", label: "anton48", owner: "anton48/vk-turn-proxy", wrap: "-wrap-srtp", color: "#D9CF5F", colorL: "#8E8420", protocols: ["wg"] },
  { id: "Moroka8", label: "Moroka8", owner: "Moroka8/vk-turn-proxy", wrap: "-wrap", color: "#E07A9A", colorL: "#C24468", protocols: ["wg", "awg"], hidden: true },
];

// turn-proxy display label: strip the vk-turn-proxy- prefix and render as name:port (a "-NNNN"
// suffix in the service name becomes ":NNNN"; otherwise the listen port is appended).
export function turnLabel(service, port) {   // just the fork name — the port shows in the Listen row
  let s = (service || "turn-proxy").replace(/^vk-turn-proxy-?/, "") || "turn";   // i18n-keys: internal fork/service id
  s = s.replace(/-\d+$/, "") || "turn";
  return s === "main" ? "cacggghp" : s;   // legacy "main" services (pre-rename) still display as cacggghp
}
// the fork id baked into a service name (vk-turn-proxy-<fork>-<port>) → its owner repo (for version/update checks)
export function turnFork(svc) { return turnLabel(svc, ""); }
// The csqtt version a server runs when its record or report names none (docs/CSQTT-LINES-PLAN.md). Here, not in turn.js, so
// ui.js (below turn.js) reads the same constant; turn.js re-exports it.
// The WDTT forks whose server can carry the networks behind a device (KEYLESS_NET_FORKS, the panel's); of csqtt, the 2.5/2.6 line
export const NET_FORKS = ["qwdtt", "wdttplus", "ildarmaga"];
export const CSQTT_DEFAULT_LINE = "2.1";
// The version a NEW csqtt server is created on (the create sheet's own default and list: 2.1 is not offered for a new
// server). Not the read default above: a record with no line stays 2.1. The panel's twin is APP_LINE (/api/csqtt/set).
export const CSQTT_CREATE_LINE = "2.5";
export function turnOwner(svc) {
  const f = turnFork(svc); const fk = turnForkList().find(x => x.id === f);
  return fk ? fk.owner : (f && f !== "turn" ? f + "/vk-turn-proxy" : "");
}

// the installable turn-proxy forks (owner repo + the fork's obfuscation flags — the node appends a
// fresh -wrap-key). Mirrors the installer's turn_wrap_flags.
// each fork has a dark-mode `color` and a deeper `colorL` (light-mode default, legible on white).
// The turn fork registry is now SERVER-OWNED (swg-panel-server TURN_SERVERS → /api/state.turn_catalog).
// the live fork list — served catalog mapped to the SPA shape, else the fallback (mixed-version safe).
// (named turnForkList, not turnForks — the Settings card has a local `turnForks` Set for the picker toggles.)
export function turnForkList() {
  const cat = Store.turnCatalog;
  if (cat && Array.isArray(cat.servers) && cat.servers.length)
    return cat.servers.map(s => ({ id: s.id, label: s.label || s.id, product: s.product || "", raw: !!s.raw, owner: s.owner || "", kind: s.kind || "turn",
      wrap: s.wrap || "", keyflag: s.keyflag, color: (s.color || {}).dark, colorL: (s.color || {}).light, hidden: !!s.hidden,
      protocols: (Array.isArray(s.protocols) && s.protocols.length) ? s.protocols : ["wg", "awg"],
      settings: Array.isArray(s.settings) ? s.settings : [], client_settings: Array.isArray(s.client_settings) ? s.client_settings : [], clients: s.clients || [], compat: s.compat || {}, client_schemas: s.client_schemas || {},
      wdtt_versions: Array.isArray(s.wdtt_versions) ? s.wdtt_versions : [],   // published builds; EMPTY = nothing a node could install yet
      reach_vouched: s.reach_vouched === true,   // DEVICE ACCESS §11.2 F4: the build a create installs proves a device's owner (else the create sheet warns)
      awg3: s.awg3 !== false,   // can its app carry AmneziaWG 3.1? The catalog says false for WINGS-N only; absent = yes (docs/AWG3-PLAN.md D-apps)
      client_dns: s.client_dns || "",   // the DNS a WDTT / csqtt server hands its clients when the panel sets none (docs/DNS-SETTINGS-PLAN.md §3.3)
      line: s.line || "",   // csqtt: a fork that is its own product runs one fixed line of the node's machinery (MRTT → "mrtt")
      cli_authors: Array.isArray(s.cli_authors) ? s.cli_authors : ["samosvalishe"] }));
  return TURN_FORKS_FALLBACK;
}
// Operator-facing fork list — the full catalog MINUS hidden/dead forks (cacggghp). Lookups (turnColor/
// turnFork label) use the FULL turnForkList() so a deployed hidden-fork instance still resolves; only the pickers/
// toggles/dropdowns use this filtered view.
export function turnForksVisible() { return turnForkList().filter(f => !f.hidden); }
// Dropdown options for a list of forks — the "Server fork" picker, which the interface sheets ask for five
// times over (WDTT create/adopt/edit, csqtt create, the fork row). Five hand-written option lists were five
// chances to label the same fork differently; `forkPickLabel` was already the one name, this is the one list.
export const forkOpts = (forks, off = null) => (forks || []).map(f => {
  const why = off ? off(f) : "";      // a reason this fork cannot be picked, or "" — the row greys and says it
  return { value: f.id, label: forkPickLabel(f.id) + (why ? " — " + why : ""), disabled: !!why };
});
// A fork's OPERATOR-FACING name (the catalog label), never the internal id. They differ for every fork whose author
// name isn't its id — Ivan4537/wdttplus, XXcipherX/xxcipherx, SpaceNeuroX/qwdtt, amurcanov/csqtt — and the id leaking
// into a label position is a recurring drift (see ForkTag). One lookup, so there is a single place to be right.
export function forkLabel(fork) { return (turnForkList().find(f => f.id === fork) || {}).label || fork || ""; }
// A fork has TWO names and they are not interchangeable: `label` is the AUTHOR (SpaceNeuroX) and `product` is the
// server software they ship (qWDTT). Author identifies who maintains it — the fork tag, the settings row, the
// version board; product identifies what is running — the Listen row of an interface card. The picker needs both,
// because "SpaceNeuroX" alone doesn't say it's a qWDTT server and "qWDTT" alone doesn't say whose.
export function forkProduct(fork) {
  const f = turnForkList().find(x => x.id === fork) || {};
  return f.product || (f.kind === "wdtt" ? "WDTT" : f.label) || fork || "";
}
// ONE NAME PER FORK FOR A LIST OF THEM SIDE BY SIDE — a legend, a ring: the author, as everywhere, except where two listed
// forks share an author, and then "author · product". amurcanov ships both a WDTT and a CSQTT server, and the Overview's
// turn-proxy rings drew them as two rows both reading "amurcanov" (1.8.8 qualification, O1). Only the colliding rows grow.
export function forkNames(forks) {
  const n = {}, out = {};
  (forks || []).forEach(fk => { const l = forkLabel(fk); n[l] = (n[l] || 0) + 1; });
  (forks || []).forEach(fk => { out[fk] = n[forkLabel(fk)] > 1 ? forkPickLabel(fk) : forkLabel(fk); });
  return out;
}
export function forkPickLabel(fork) {   // fork dropdowns: "author · product" (author alone where there is no product)
  const f = turnForkList().find(x => x.id === fork) || {};
  const lbl = f.label || fork || "";
  return f.product ? lbl + " · " + f.product : lbl;
}
// Can this fork's app carry an AmneziaWG 3.1 interface? The catalog says `awg3: false` for WINGS-N only (its app, WINGS V,
// parses AmneziaWG 2.0); unknown → yes, the panel refuses what it has to (docs/AWG3-PLAN.md D-apps).
export function forkSupportsAwg3(fork) {
  const f = turnForkList().find(x => x.id === fork);
  return !f || f.awg3 !== false;
}
export function forkSupportsAwg(fork) {
  const f = turnForkList().find(x => x.id === fork);
  return f ? (f.protocols || ["wg", "awg"]).includes("awg") : true;   // unknown fork → assume awg-capable (permissive, matches prior default)
}
// stable colour for a turn-proxy fork in the ACTIVE mode (peers connected via it get their badge tinted this);
// a Panel-settings override (turn_fork_colors[id] = {dark,light}) wins over the fork's catalog default.
export function turnColor(label) {
  const ov = (Store.panelSettings && Store.panelSettings.turn_fork_colors) || {};
  const fk = turnForkList().find(x => x.id === label);
  return pickThemed(ov[label], (fk && fk.color) || "#8FA8C0", (fk && fk.colorL) || "#5E7085");
}
// A client app's colour = its NATIVE fork's turn-proxy server colour (a cross-fork app still shows its
// HOME server's colour). null for the generic CLI (no native fork) — callers fall back to the current fork's colour.
export function turnClientColor(clientId) {
  const c = ((Store.turnCatalog && Store.turnCatalog.clients) || {})[clientId] || {};
  if (c.color) return pickThemed(c.color, c.color.dark, c.color.light);   // explicit app colour (author isn't a fork, e.g. SpaceNeuroX/luminescq)
  return c.native_fork ? turnColor(c.native_fork) : null;
}
// The app's author = its NATIVE fork (who makes it). null for the generic CLI (no native fork). `owner` is that
// fork's GitHub owner/repo, so callers can link "by <author>" to the source.
export function turnClientAuthor(clientId, line) {
  const c = ((Store.turnCatalog && Store.turnCatalog.clients) || {})[clientId] || {};
  // a csqtt line's own builder (author_by_line — the csqtt app: 2.5's is SanityProtocol's build, 2.1's amurcanov's): the
  // name alone — its download is not the platform's repo, so no owner link (csqtt-26, the operator: «2.5 ours, 2.1 his»)
  const byLine = line && (c.author_by_line || {})[line];
  if (byLine) return { fork: byLine, owner: "" };
  // an explicit `author` (real app author — may not be a server fork, e.g. SpaceNeuroX/luminescq) wins over the
  // native_fork (which is only for schema sharing). owner links "by <author>" to the app's own repo.
  if (c.author) {
    const p = ((c.platforms && Object.values(c.platforms)[0]) || {}).github || "";
    const m = p.match(/github\.com\/([^/]+\/[^/]+)/);
    return { fork: c.author, owner: m ? m[1] : "" };
  }
  if (!c.native_fork) return null;
  const f = turnForkList().find(x => x.id === c.native_fork) || {};
  return { fork: c.native_fork, owner: f.owner || "" };
}
