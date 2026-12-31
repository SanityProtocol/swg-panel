/* turn-artifacts.js — shared, buildless, dependency-free.
 *
 * Builds the per-fork CLIENT import artifact for a peer deployed behind a vk-turn-proxy, from a plain
 * WireGuard/AmneziaWG .conf string. Loaded as a classic script by BOTH the admin SPA (index.html →
 * app.js) and the public subscription page (sub.html → sub.js), so the fork wire-formats live in ONE
 * place — there is exactly one copy to keep in step when a fork changes its format.
 *
 * SECURITY: this file holds NO secrets and does NO I/O. It is pure encoding: it takes a config the
 * caller already has (the private key comes from the caller — in the subscription page, decrypted
 * client-side from the URL fragment) and returns text/links. It never reads state, never talks to a
 * server, and is identical whether it runs in the operator's browser or a subscriber's phone.
 *
 * FORMAT SYNC (checked 2026-07): only anton48 ships an actual generator (quick_link.py, git-only, not a
 * release asset), so reimplementing the documented, versioned formats here is equivalent and simpler.
 * Schema versions targeted (bump deliberately on a fork's major release — the update flow only pulls a
 * newer server binary, it can't change these):
 *   • anton48   vkturnproxy:// JSON  "version": 1
 *   • samosvalishe freeturn:// JSON "v": 1 — the free-turn-proxy server (vk-turn-proxy is archived); the
 *                 link embeds the WG config + rtpopus obf key. Imported by turn-proxy-android + the CLI.
 *   • WINGS-N   wingsv:// = 0x12 ‖ zlib(protobuf Config); hand-encoded. Config.ver = 1.
 */
(function (root) {
  // How many of a user's VK links each client actually carries. These are the encoders' OWN limits, asserted
  // right where they are applied below — the panel shows them so an operator can see that a 5th link on a WDTT
  // user is inert. Anything not listed takes only the primary.
  var VK_LINK_CAPS = { wdtt: 4, csqtt: 6 };

  "use strict";

  // A call link's KIND (card calls, docs/CALLS-PLAN.md §2.1) — the panel's _call_kind, twin held by
  // tests/cross_language_twins_selftest.py [7]. A VK call's hash goes into a link's `hashes`; a VK Teams call and a Dion room
  // are carried WHOLE, only to the apps that read them. The Teams and Dion rules are our csqtt app's (CallLinks.kt). VK_CALL_RE
  // is js/peer-ui.js's _VK_CALL_RE, word for word ([6]). A bare VK hash is its link (normVkLink) before it is asked here.
  var VK_CALL_RE = /^https:\/\/(?:[\w.-]+\.)?vk(?:ontakte)?\.(?:com|ru)\/call\/join\/[\w-]+\/?(?:\?\S*)?$/i;
  var TEAMS_CALL_RE = /^https:\/\/calls\.myteam\.mail\.ru\/join\/[A-Za-z0-9_-]{16,128}$/;
  var DION_CALL_RE = /^https:\/\/dion\.vc\/event\/[A-Za-z0-9_-]{4,64}$/;
  var VK_HASH_ONLY_RE = /^[A-Za-z0-9_-]{16,}$/;
  function callKind(s) {
    s = String(s || "").trim();
    if (VK_HASH_ONLY_RE.test(s)) return "vk";   // a bare hash: its link is a VK one (normVkLink)
    var m = /^([A-Za-z][A-Za-z0-9+.-]*:\/\/[^\/?#]*)([\s\S]*)$/.exec(s);
    var low = m ? m[1].toLowerCase() + m[2] : s;
    if (TEAMS_CALL_RE.test(low)) return "teams";
    if (DION_CALL_RE.test(low)) return "dion";
    return VK_CALL_RE.test(s) ? "vk" : "";
  }
  function linksOf(list, kind) {   // a user's links of one kind, in their order, each once
    var seen = {};
    return (Array.isArray(list) ? list : (list ? [list] : [])).map(function (s) { return String(s || "").trim(); })
      .filter(function (s) { if (!s || seen[s] || callKind(s) !== kind) return false; seen[s] = 1; return true; });
  }

  var AWG_ORDER = ["Jc", "Jmin", "Jmax", "S1", "S2", "S3", "S4", "H1", "H2", "H3", "H4", "I1", "I2", "I3", "I4", "I5",
    "HeaderProtectionKey", "RandomTrailers", "ContentPaddingAddition", "RekeyAfterTime", "RekeyTimeout", "RejectAfterTime", "KeepaliveTimeout", "MaxHandshakeAttempts", "DisableCookies"];   // + AmneziaWG 3.x; twin of js/crypto.js AWG_ORDER

  // ── byte helpers ──
  function b64ToBytes(b64) {
    try { var s = atob(String(b64 || "").trim()); var a = new Uint8Array(s.length); for (var i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a; }
    catch (_) { return new Uint8Array(0); }
  }
  function hexToBytes(h) { h = String(h || "").replace(/[^0-9a-fA-F]/g, ""); var a = new Uint8Array(h.length >> 1); for (var i = 0; i < a.length; i++) a[i] = parseInt(h.substr(i * 2, 2), 16); return a; }
  function ipToBytes(addr) {
    addr = String(addr || "").trim();
    if (addr.indexOf(":") >= 0) {                                    // IPv6 (handles :: expansion)
      var parts = addr.split("::");
      var head = parts[0], tail = parts[1];
      var h = head ? head.split(":").filter(Boolean) : [], t = tail ? tail.split(":").filter(Boolean) : [];
      var groups = addr.indexOf("::") >= 0 ? h.concat(Array(Math.max(0, 8 - h.length - t.length)).fill("0"), t) : addr.split(":");
      var b = new Uint8Array(16); groups.slice(0, 8).forEach(function (g, i) { var v = parseInt(g || "0", 16) || 0; b[i * 2] = v >> 8; b[i * 2 + 1] = v & 0xff; }); return b;
    }
    var p = addr.split("."), bb = new Uint8Array(4); for (var i = 0; i < 4; i++) bb[i] = (+p[i]) || 0; return bb;
  }

  // ── protobuf primitives (hand-serialize, no lib) ──
  function pbVarint(n) { var o = [], v = Math.floor(n); while (v > 127) { o.push((v % 128) | 0x80); v = Math.floor(v / 128); } o.push(v & 0x7f); return o; }
  function pbKey(f, w) { return pbVarint((f << 3) | w); }
  function pbLen(f, arr) { return pbKey(f, 2).concat(pbVarint(arr.length), arr); }          // length-delimited (string / bytes / message)
  function pbVar(f, n) { return pbKey(f, 0).concat(pbVarint(n)); }                           // varint (uint / bool / enum)
  function pbStr(f, s) { return pbLen(f, [].slice.call(new TextEncoder().encode(String(s)))); }
  function pbBin(f, u8) { return pbLen(f, [].slice.call(u8)); }
  function epBytes(hostport) { var s = String(hostport || ""); var i = s.lastIndexOf(":"); if (i < 0) return null; return pbStr(1, s.slice(0, i)).concat(pbVar(2, +s.slice(i + 1) || 0)); }

  // ── descriptor-driven protobuf encoder (WINGS-N C path) ──
  // WINGSV_SCHEMA mirrors WINGS-N/WINGSV_DeX external/wingsv-proto/wingsv.proto (the schema shared by the WINGS V
  // app + wingsv-panel): each message is its field list {name, num, type, opt?, repeated?, msg?}. A generic walker
  // (pbEncodeMsg) turns a plain JS object into proto3 wire bytes, so tracking a proto change = editing this table,
  // not hand-positioning field numbers in code. Enums are encoded as their integer varint. Only the fields we
  // populate for a VK_TURN_PROFILE share link are listed; numbers are verbatim from the .proto.
  //   type: "uint32" | "bool" | "string" | "bytes" | "enum" (varint) | "msg" (length-delimited sub-message)
  //   opt:  proto3 explicit-presence — emit whenever the object carries the key (even at the zero value).
  //   (non-opt scalars follow proto3 default-omission: a zero/false/""/empty value is left off the wire.)
  var WINGSV_SCHEMA = {
    Endpoint:  [{ name: "host", num: 1, type: "string" }, { name: "port", num: 2, type: "uint32" }],
    Cidr:      [{ name: "addr", num: 1, type: "bytes" }, { name: "prefix", num: 2, type: "uint32" }],
    Interface: [{ name: "private_key", num: 1, type: "bytes" }, { name: "addrs", num: 2, type: "string", repeated: true },
                { name: "dns", num: 3, type: "string", repeated: true }, { name: "mtu", num: 4, type: "uint32", opt: true }],
    Peer:      [{ name: "public_key", num: 1, type: "bytes" }, { name: "preshared_key", num: 2, type: "bytes" },
                { name: "allowed_ips", num: 3, type: "msg", msg: "Cidr", repeated: true }],
    WireGuard: [{ name: "iface", num: 1, type: "msg", msg: "Interface" }, { name: "peer", num: 2, type: "msg", msg: "Peer" },
                { name: "endpoint", num: 3, type: "msg", msg: "Endpoint" }, { name: "title", num: 4, type: "string" }],
    AmneziaWG: [{ name: "awg_quick_config", num: 1, type: "string" }, { name: "title", num: 2, type: "string" }],
    Turn:      [{ name: "endpoint", num: 1, type: "msg", msg: "Endpoint" }, { name: "link", num: 2, type: "string" },
                { name: "threads", num: 3, type: "uint32", opt: true }, { name: "use_udp", num: 4, type: "bool", opt: true },
                { name: "no_obfuscation", num: 5, type: "bool", opt: true }, { name: "local_endpoint", num: 6, type: "msg", msg: "Endpoint" },
                { name: "session_mode", num: 9, type: "enum" }, { name: "links", num: 10, type: "string", repeated: true },
                { name: "creds_group_size", num: 12, type: "uint32", opt: true },
                { name: "manual_captcha", num: 13, type: "bool", opt: true }, { name: "captcha_auto_solver", num: 14, type: "string" },
                { name: "restart_on_network_change", num: 15, type: "bool", opt: true }, { name: "runtime_mode", num: 16, type: "enum" },
                { name: "user_dns", num: 17, type: "string", repeated: true },
                { name: "tunnel_mode", num: 18, type: "enum" }, { name: "wrap_mode", num: 19, type: "enum" },
                { name: "wrap_key", num: 20, type: "bytes" }, { name: "wrap_ciphers", num: 21, type: "enum", repeated: true },
                { name: "wrap_key_delivery", num: 22, type: "enum" }, { name: "title", num: 23, type: "string" },
                { name: "browser_fingerprint", num: 27, type: "string" }],
    Config:    [{ name: "ver", num: 1, type: "uint32" }, { name: "type", num: 2, type: "enum" }, { name: "turn", num: 3, type: "msg", msg: "Turn" },
                { name: "wg", num: 4, type: "msg", msg: "WireGuard" }, { name: "backend", num: 5, type: "enum" }, { name: "awg", num: 7, type: "msg", msg: "AmneziaWG" }]
  };
  function pbIsDefault(t, v) { return t === "bool" ? !v : t === "string" ? String(v) === "" : t === "bytes" ? (!v || !v.length) : (+v || 0) === 0; }
  function pbFieldBytes(d, v) {
    if (d.type === "msg") return pbLen(d.num, pbEncodeMsg(d.msg, v));
    if (d.type === "string") return pbStr(d.num, String(v));
    if (d.type === "bytes") return pbBin(d.num, v);
    return pbVar(d.num, d.type === "bool" ? (v ? 1 : 0) : Math.floor(+v || 0));   // uint32 / enum / bool → varint
  }
  function pbEncodeMsg(msgName, obj) {
    var schema = WINGSV_SCHEMA[msgName], out = [];
    for (var i = 0; i < schema.length; i++) {
      var d = schema[i], v = obj[d.name];
      if (v === undefined || v === null) continue;                         // field not set on this object
      if (d.repeated) { for (var j = 0; j < v.length; j++) out = out.concat(pbFieldBytes(d, v[j])); continue; }
      if (d.type === "msg") { out = out.concat(pbFieldBytes(d, v)); continue; }   // present sub-message → emit
      if (!d.opt && pbIsDefault(d.type, v)) continue;                      // proto3 scalar default-omission
      out = out.concat(pbFieldBytes(d, v));                               // opt → emit even at zero (explicit presence)
    }
    return out;
  }

  // ── client (app) settings — admin-chosen values fed into config/QR/link generation (the SETTINGS SPLIT) ──
  // These are the app-DEDICATED knobs (connection count, streams, transport toggle…); server + coupled settings
  // come from tp/the .conf. Values arrive as `cs` (from panel_settings.turn_client_settings[fork]); each reader
  // falls back to the fork's authoritative default so a config is correct even before the admin touches anything.
  function csNum(cs, key, dflt) { var v = (cs || {})[key]; return (v === undefined || v === null || v === "" || isNaN(+v)) ? dflt : Math.floor(+v); }
  function csBool(cs, key, dflt) { var v = (cs || {})[key]; return (v === undefined || v === null || v === "") ? dflt : (v === true || v === "true" || v === 1 || v === "1"); }
  function csEnum(cs, key, map, dflt) { var v = (cs || {})[key]; if (v === undefined || v === null || v === "") return dflt; return map[String(v)] != null ? map[String(v)] : dflt; }
  function splitList(s) { return String(s || "").split(",").map(function (x) { return x.trim(); }).filter(Boolean); }

  // Canonical JSON matching Python's json.dumps(sort_keys=True, separators=(",",":")) — keys sorted at every
  // level, no whitespace. Lets the anton48 C-path encoder reproduce the app's own quick_link.py output BYTE for
  // byte (our field values are ASCII: base64/hex/IPs/URLs, so ensure_ascii vs JSON.stringify never diverges).
  function sortedCanonical(v) {
    if (Array.isArray(v)) return v.map(sortedCanonical);
    if (v && typeof v === "object") { var o = {}; Object.keys(v).sort().forEach(function (k) { o[k] = sortedCanonical(v[k]); }); return o; }
    return v;
  }
  function jsonSortedCompact(obj) { return JSON.stringify(sortedCanonical(obj)); }

  // Parse a client .conf back into fields (the private key lives only in the caller's config).
  function parseFullConf(text) {
    var m = function (re) { return (text.match(re) || [])[1]; };
    var dnsLine = m(/DNS\s*=\s*(.+)/);
    var awg = {};
    for (var i = 0; i < AWG_ORDER.length; i++) { var k = AWG_ORDER[i]; var v = m(new RegExp("^" + k + "\\s*=\\s*(\\S+)", "m")); if (v != null) awg[k] = v; }
    return {
      privkey: m(/PrivateKey\s*=\s*(\S+)/) || "",
      address: m(/Address\s*=\s*(.+)/) || "",
      dns: dnsLine ? dnsLine.split(",").map(function (s) { return s.trim(); }).filter(Boolean) : [],
      mtu: m(/MTU\s*=\s*(\d+)/) || 1280,
      awg_params: awg,
      server_pubkey: m(/PublicKey\s*=\s*(\S+)/) || "",
      psk: m(/PresharedKey\s*=\s*(\S+)/) || "",
      allowed: m(/AllowedIPs\s*=\s*(.+)/) || "0.0.0.0/0, ::/0",
      endpoint: m(/Endpoint\s*=\s*(\S+)/) || "",
      keepalive: m(/PersistentKeepalive\s*=\s*(\d+)/) || 25
    };
  }

  // ── a fork's NAME for an end user ({fork} in a server-name template): each page hands its catalog's (q189 HE-8 —
  // "samosvalishe 56005" was the raw id of a fork renamed hackdiaz). Identity until a page sets it.
  var forkName = function (f) { return f; };
  // ── the CLI builds a fork's catalog offers (its cli_authors, native first) — each page hands its own; none = the table ──
  var cliAuthorsOf = function () { return null; };

  // ── fork id from a service name (vk-turn-proxy-<fork>-<port>) ──
  function label(service) {
    var s = (service || "turn-proxy").replace(/^vk-turn-proxy-?/, "") || "turn";
    s = s.replace(/-\d+$/, "") || "turn";
    return s === "main" ? "cacggghp" : s;             // legacy "main" services still display as cacggghp
  }

  // ── WINGS-N wingsv:// link ── wingsv:// + base64url( 0x12 ‖ zlib( proto.Marshal(wingsv.Config) ) ).
  // C path: build the wingsv.Config as a plain object and marshal it through the schema-driven encoder above, so
  // the wire format stays pinned to wingsv.proto (the app + wingsv-panel share it). A VK_TURN_PROFILE (type 10)
  // carries its tunnel type in Turn.tunnel_mode plus the embedded wg/awg sub-config; backend = VK_TURN (7).
  var WINGSV_SESSION_MODES = { mainline: 2, mux: 3 };                     // TurnSessionMode (auto omitted → field absent = the app's default)
  var WINGSV_RUNTIME_MODES = { vpn: 1, proxy: 2 };                        // ProxyRuntimeMode (auto/UNSPECIFIED=0 omitted → app default)
  function wingsvConfigBytes(cf, tp, vk, rawConf, cs, title) {
    var LOCAL_HOST = "127.0.0.1", LOCAL_PORT = 9000;
    var isAwg = !!(cf.awg_params && Object.keys(cf.awg_params).length);   // AmneziaWG interface → awg transport
    var lp = String(tp.listen || ""), ci = lp.lastIndexOf(":");
    var turn = {
      endpoint: { host: ci >= 0 ? lp.slice(0, ci) : lp, port: ci >= 0 ? (+lp.slice(ci + 1) || 0) : 0 },   // public proxy ip:listen
      local_endpoint: { host: LOCAL_HOST, port: LOCAL_PORT },             // where the app's local turn client listens
      use_udp: csBool(cs, "useUDP", true),                                // admin-set; default true (unchanged)
      tunnel_mode: isAwg ? 2 : 1                                          // AMNEZIAWG : WIREGUARD
    };
    var vkList = Array.isArray(vk) ? vk.map(function (s) { return (s || "").trim(); }).filter(Boolean) : ((vk || "").trim() ? [(vk || "").trim()] : []);
    if (vkList.length > 1) turn.links = vkList;                           // MULTIPLE VK links → the app's link pool (Turn.links, repeated #10) — each its own stream pool
    else if (vkList.length === 1) turn.link = vkList[0];                  // single → legacy Turn.link (#2); empty → omitted (recipient adds their VK link in-app)
    if ((cs || {}).threads) turn.threads = csNum(cs, "threads", 24);       // -n worker count — omitted → app default
    var sm = csEnum(cs, "sessionMode", WINGSV_SESSION_MODES, 0); if (sm) turn.session_mode = sm;
    var bf = (cs || {}).browserFingerprint; if (bf && bf !== "auto") turn.browser_fingerprint = String(bf);   // TLS-imitation family
    if (title) turn.title = String(title);   // the connection's title names the VK TURN profile (WingsImportParser parseTurn); none → the app's «<host> #N»
    var cg = csNum(cs, "credsGroupSize", 0); if (cg) turn.creds_group_size = cg;
    // ⚠️ AN OPTIONAL BOOL IS STATED EITHER WAY, NEVER ONLY WHEN TRUE. Writing one only when it is on makes
    // it a ONE-WAY SWITCH: with the setting off the field vanishes from the link, and an absent field cannot
    // clear what the device already stored — the app updates its existing profile in place and keeps the old
    // value, so no number of re-imports can turn it back off and the panel has no way to reach it. Measured
    // in the field 2026-09-16: a peer on an AWG interface behind a WINGS proxy carried no traffic for hours
    // because the app was still obfuscation-off from a link issued while the setting was on, and therefore
    // sending PLAIN WireGuard — which a wg interface happily accepts and an awg interface drops in silence,
    // so it read as "the proxy cannot reach AWG". Nothing server-side names the flag; only the link can.
    // `opt: true` is proto3 explicit presence and `pbEncodeMsg` already emits those at their zero value, so
    // stating them costs one assignment. `use_udp` (num 4) has always been written this way — same rule.
    // The same lesson is already recorded one fork over, on the anton48 branch: "emitted explicitly (even
    // false) so the link fully defines the mode". It applies to every `opt: true` bool in Turn.
    turn.manual_captcha = csBool(cs, "manualCaptcha", false);                            // num 13
    var cas = (cs || {}).captchaSolver; if (cas && cas !== "auto") turn.captcha_auto_solver = String(cas); // v2/v1/bypass; auto → app default (Enhanced), field omitted
    turn.restart_on_network_change = csBool(cs, "restartOnNetworkChange", false);        // num 15
    turn.no_obfuscation = csBool(cs, "noObfuscation", false);                            // num 5
    var rmode = csEnum(cs, "runtimeMode", WINGSV_RUNTIME_MODES, 0); if (rmode) turn.runtime_mode = rmode;   // VPN vs local PROXY
    var udns = splitList((cs || {}).userDns); if (udns.length) turn.user_dns = udns;     // custom DNS resolvers (comma-separated)
    if (tp.wrap_key) { turn.wrap_mode = 2; turn.wrap_key = hexToBytes(tp.wrap_key); }   // WRAP_MODE_PREFERRED + key
    var config = { ver: 1, type: 10, backend: 7, turn: turn };            // VK_TURN_PROFILE + VK_TURN backend
    if (isAwg) {
      config.awg = { awg_quick_config: String(rawConf || "").replace(/^([ \t]*Endpoint[ \t]*=).*$/m, "$1 " + LOCAL_HOST + ":" + LOCAL_PORT) };
    } else {
      config.wg = wingsvWg(cf, { host: LOCAL_HOST, port: LOCAL_PORT });   // WG dials the local turn client
    }
    return new Uint8Array(pbEncodeMsg("Config", config));
  }
  function wingsvWg(cf, endpoint) {   // a wingsv.WireGuard from a parsed .conf
    var iface = { private_key: b64ToBytes(cf.privkey), addrs: splitList(cf.address), dns: (cf.dns || []).slice() };
    if (cf.mtu) iface.mtu = +cf.mtu || 1280;
    var peer = { public_key: b64ToBytes(cf.server_pubkey) };
    if (cf.psk) peer.preshared_key = b64ToBytes(cf.psk);
    peer.allowed_ips = splitList(cf.allowed).map(function (c) {
      var sp = c.split("/"), a = sp[0], pfx = sp[1];
      return { addr: ipToBytes(a), prefix: pfx != null ? +pfx : (a.indexOf(":") >= 0 ? 128 : 32) };
    });
    return { iface: iface, peer: peer, endpoint: endpoint };
  }
  // A DIRECT WG / AWG profile for WINGS V (no turn hop; 1.8.12 item 24), as the app's own share links build one
  // (WingsImportParser buildWireGuardProfileLink / buildAmneziaProfileLink): WireGuard = type VK (1) + backend WIREGUARD (4)
  // + wg with the server's endpoint (split at the last ':', as the app's parseEndpoint does); AmneziaWG = type AMNEZIAWG (3)
  // + backend AMNEZIAWG_TL (8) + the whole .conf. `title` names the profile.
  function wingsvDirect(baseConf, awg, title) {
    var cf = parseFullConf(baseConf), ep = String(cf.endpoint || ""), i = ep.lastIndexOf(":");
    var config = awg ? { ver: 1, type: 3, backend: 8, awg: { awg_quick_config: String(baseConf || ""), title: title || "" } }
      : { ver: 1, type: 1, backend: 4, wg: wingsvWg(cf, { host: i >= 0 ? ep.slice(0, i) : ep, port: i >= 0 ? (+ep.slice(i + 1) || 0) : 0 }) };
    if (!awg) config.wg.title = title || "";
    return wingsvPack(new Uint8Array(pbEncodeMsg("Config", config)));
  }
  function wingsvLink(baseConf, tp, vk, clientSettings, title) {
    return wingsvPack(wingsvConfigBytes(parseFullConf(baseConf), tp, vk, baseConf, clientSettings, title));   // vk = the VK-link list (or string); wingsvConfigBytes normalizes → Turn.links[] / Turn.link (empty → omitted)
  }
  function wingsvPack(proto) {   // wingsv:// + base64url(0x12 ‖ zlib(proto))
    if (typeof CompressionStream === "undefined") return Promise.reject(new Error("this browser can't build a wingsv:// link (no CompressionStream) — copy the fields into the WINGS V app manually"));
    var stream = new CompressionStream("deflate"); var w = stream.writable.getWriter(); w.write(proto); w.close();
    return new Response(stream.readable).arrayBuffer().then(function (buf) {
      var comp = new Uint8Array(buf);
      var payload = new Uint8Array(1 + comp.length); payload[0] = 0x12; payload.set(comp, 1);
      var s = ""; for (var i = 0; i < payload.length; i++) s += String.fromCharCode(payload[i]);
      return "wingsv://" + btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    });
  }

  // ── samosvalishe freeturn:// link ── `freeturn://` + base64url(JSON), matching turn-proxy-android's
  // FreeturnLink (which mirrors free-turn-proxy docs/uri.md, v1). The WG config rides in the "wg" field
  // (comments + MTU stripped, Endpoint → the app's local turn listen 127.0.0.1:9000); the VK call link is
  // NOT included — the recipient supplies their own in the app. Obfuscation is rtpopus and its key MUST
  // match the free-turn-proxy server's -obf-profile/-obf-key on the node.
  function b64urlUtf8(s) {
    return b64Utf8(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
  }
  // Standard alphabet, padded — what Go's base64.StdEncoding reads. The url-safe variant above would hand a
  // decoder '-'/'_' where it expects '+'/'/', so anything Go-side must use THIS one.
  function b64Utf8(s) {
    var bytes = new TextEncoder().encode(String(s)), bin = "";
    for (var i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
    return btoa(bin);
  }
  // Strip comments, blank lines and any MTU line (MTU rides in its own link field) — shorter link, denser
  // QR. Mirrors ShareLinkBuilder.normalizeConf so our links look like the app's own.
  // A ranged keepalive (an AmneziaWG 3.1 interface's `k-(k+10)`) goes as its `k`: FreeTurn 4.3.0 pins free-turn-proxy core
  // 3.2.0, which reads PersistentKeepalive with Atoi and rejects the range (docs/AWG3-PLAN.md §3). A 2.0 config has none.
  function freeturnConf(conf) {
    return String(conf || "").split("\n").map(function (l) {
      return l.trim().replace(/^(PersistentKeepalive\s*=\s*)(\d+)\s*-\s*\d+$/i, "$1$2");
    }).filter(function (l) {
      if (!l || l.charAt(0) === "#" || l.charAt(0) === ";") return false;
      if (/^MTU/i.test(l) && l.indexOf("=") >= 0) return false;
      return true;
    }).join("\n");
  }
  function freeturnLink(tp, rawConf, vkLinks, cs, fork, title) {
    return "freeturn://" + b64urlUtf8(JSON.stringify(freeturnPayload(tp, rawConf, vkLinks, cs, fork, title)));
  }
  function freeturnPayload(tp, rawConf, vkLinks, cs, fork, title) {
    var wg = freeturnConf(String(rawConf || "").replace(/^([ \t]*Endpoint[ \t]*=).*$/m, "$1 127.0.0.1:9000"));
    var cf = parseFullConf(rawConf);
    var o = { v: 1, provider: "vk", peer: tp.listen || "" };        // key order matches FreeturnLink.encode()
    // Carry the VK links IN the freeturn:// link, matching the CLI's flags: `link` = the primary (one URL, like
    // -link) and `links` = all URLs comma-joined (like -links, each its own stream pool). The Android app's current
    // share parser (FreeturnLink.parse) reads a fixed key set that DOESN'T include these, so an older app silently
    // ignores them — but the app shares the CLI core that DOES honour -link/-links, so this is worth testing on the app.
    // `vk` carries the VK call link. We used to write `link` + `links`, mirroring the CLI's -link/-links —
    // the app's share parser reads NEITHER, so the call link never arrived and the call dropped (issue #5).
    // `vk` is what the client actually reads; confirmed on a real samosvalishe relay before changing this.
    // ALL of the user's links, comma-joined. The core copies `vk` into -links (internal/config/raw.go applyURI) and
    // splits it on commas (normalizeVKLinks), and every link gets its own pool of -n streams — so one link was a
    // third of the throughput for a user holding three. The Android app keeps `vk` as its one callLink string and
    // hands it to the core as relay.links=[callLink], which the core joins and splits the same way.
    var vks = (vkLinks || []).map(function (s) { return (s || "").trim(); }).filter(Boolean);
    if (vks.length) o.vk = vks.join(",");
    // Client (app) knobs — omitted when default/blank so the link stays minimal (empty/default keys are dropped, per uri.md).
    var n = csNum(cs, "n", 0); if (n > 0) o.n = n;                   // parallel TURN streams (-n); omit → app default (10)
    var spc = csNum(cs, "spc", 0); if (spc > 0) o.spc = spc;        // streams per cached credential (-streams-per-cred); omit → default (10)
    var transport = String((cs || {}).transport || "").trim(); if (transport && transport !== "auto") o.transport = transport;   // -transport tcp|udp to the TURN relay (v2.1); auto → app default (udp)
    // `mode` selects what the tunnel CARRIES — `udp` = WireGuard, `tcp` = Xray/sing-box — and `kcp` tunes the
    // ARQ that only tcp mode uses. Both are read off the RUNNING PROXY's own flags, exactly like the obfuscation
    // profile above: a link naming a different mode than the server runs connects and then carries nothing, the
    // same silent failure. Absent from the server's params → absent from the link, where the client's own default
    // (udp) is already right for every WireGuard deployment we make, so our ordinary relays are unchanged.
    // (These were dropped once on a note that upstream had removed -mode/-bond. `-mode` and all eight `-kcp-*`
    // are present in the fork's own `-h`, which the node reports — so the note was wrong about `mode`. `bond`
    // really is gone and stays gone.)
    var srvParams = String((tp && tp.params) || "");
    var srvMode = (srvParams.match(/-mode\s+(\S+)/) || [])[1];
    if (srvMode && srvMode !== "udp") {
      o.mode = srvMode;
      var kcp = {};   // only meaningful under tcp; mirrored so the client's ARQ matches the relay's
      srvParams.replace(/-kcp-([a-z]+)\s+(\S+)/g, function (_m, k, v) { kcp[k] = /^-?\d+$/.test(v) ? +v : v; return ""; });
      if (Object.keys(kcp).length) o.kcp = kcp;
    }
    var dnsMode = String((cs || {}).dns || "").trim(); if (dnsMode && dnsMode !== "auto") o.dns = dnsMode;   // plain|doh (auto = default → omit)
    var dnss = String((cs || {}).dnss || "").trim(); if (dnss) o.dnss = dnss;   // custom DNS servers (-dns-servers)
    var key = (tp.wrap_key || "").trim();
    if (key) { o.obf = obfProfileOf(cs, tp); o.key = key; }             // omitted → server must also run obf none
    // Stable per-peer Client ID for attribution. We run the server OPEN (no clients.json), so cid never gates auth;
    // deriving it from the peer's tunnel IP keeps it stable across regenerations and allowlist-ready for later.
    // `name` labels the profile in the app's own list, exactly as the other forks' profiles are labelled —
    // so it comes from the SAME per-(fork, OS) server-name setting rather than a second source; blank → the connection's
    // title (connTitle, the operator 2026-12-15: «Per-app name, else title»); neither → omitted.
    var nm = expandServerName(String((cs || {}).serverName || "").trim(), fork, tp.listen || "") || String(title || "");
    if (nm) o.name = nm;
    var addr = String(cf.address || "").split("/")[0];
    o.cid = "swg-" + (addr || (tp.listen || "")).replace(/[^0-9A-Za-z]+/g, "-");
    o.wg = wg;
    return o;
  }
  // Rawline / RawlineMobile in VK Teams mode (1.8.14; the operator, 2026-12-16: by default). Their setting for how a relay gets
  // its TURN is «Аккаунт VK» out of the box, and no link of theirs says otherwise — only a profile does (`prefer_teams`), and
  // rawline://add/ takes one on both (as the MRTT branch of csqttArtifact). So a link for them is the profile their importer
  // makes of the plain link (freeturn.cpp, wdttplus.cpp, csqtt.cpp; Freeturn.kt, WdttPlus.kt, Csqtt.kt), value for value. The
  // VK calls stay in FreeTurn's and WDTT's: this mode passes over them, and a version older than Rawline 1.2.5 / RawlineMobile
  // 1.2.6, which does not know `prefer_teams`, needs them as before. A csqtt profile that brings its own calls takes them
  // INSTEAD of VK Teams (csqtt.cpp Prepare ownHashes, CarrierPlan.kt ownsCsqttAccess) — so it carries none.
  function rawlineLink(prof) {
    prof.prefer_teams = true;
    return "rawline://add/" + b64urlUtf8(JSON.stringify(prof));   // a field left undefined is not written
  }

  // ── MYSOREZ / cacggghp VKTGZ profile ── the MYSOREZ VK TURN Proxy Android app (MYSOREZ/vk-turn-proxy-android)
  // imports a shareable profile string: "VKTGZ:" + base64( gzip( Gson-JSON of a ProxyProfile ) ). The app strips the
  // prefix, base64-decodes, gunzips and gson.fromJson's it (it also accepts plain base64 / raw JSON without the
  // prefix). We drive the cacggghp CORE, so config mirrors AppPreferences.createDefaultConfig(): the five built-in
  // customFlags (UDP on, VLESS, --manual-captcha, -no-dtls, -debug) — each ENABLED flag's `argument` is appended to
  // the client command. serverAddress = the proxy endpoint, vkLink = the VK call link, localPort = the WG dial target
  // (127.0.0.1:9000). Base64 is STANDARD (NO_WRAP, padded) — not url-safe — since it is not a URL. Async (gzip).
  // The VK TURN Proxy app is a generic core-launcher: it runs `<imported core> -peer <ip> <linkArg> <vk> -listen
  // 127.0.0.1:9000 [-n N]` plus each enabled customFlag. So the SAME app drives a DIFFERENT core per server fork, and
  // the customFlags/linkArg must match THAT core's wire — cacggghp (plain), MYSOREZ (its own mzrtp, -password + captcha),
  // or a rtpopus core loaded as a universal launcher (Moroka8 -wrap-key / samosvalishe -obf-key). See the compat matrix.
  function vktgzCoreFlags(fork, key, cs, tp) {
    var f = [], la = String((cs || {}).linkArgument || "").trim();
    if (fork === "MYSOREZ") {                     // MYSOREZ CORE v1.5.x (-vk/-password RTP-AEAD): VK-Calls anon bypass + VK-ID smart-captcha auto-solver. Needs the LATEST core (≤v1.4.2 is the old cacggghp-family -vk-link binary that can't pass VK-ID). NO cacggghp flags.
      la = la || "-vk";
      if (key) f.push({ id: "flag-pw", label: "Password", argument: "-password " + key, enabled: true, deletable: true });
      f.push({ id: "flag-anon", label: "VK bypass",    argument: "-vk-anon-path " + (String((cs || {}).vkAnonPath || "").trim() || "vkcalls"), enabled: true, deletable: true });   // v1.5.x primary anon path (api.vk.me) — usually avoids the captcha entirely
      f.push({ id: "flag-cap",  label: "Captcha mode", argument: "-captcha-mode " + (String((cs || {}).captchaMode || "").trim() || "auto"),   enabled: true, deletable: true });   // auto = Go v2 smart-captcha solver (the app doesn't feed a stdin token, so DON'T use wv)
      f.push({ id: "flag-auth", label: "VK auth",      argument: "-vk-auth "      + (String((cs || {}).vkAuth || "").trim()      || "anonymous"), enabled: true, deletable: true });
      var dev = String((cs || {}).deviceId || "").trim(); if (dev) f.push({ id: "flag-dev", label: "Device ID", argument: "-device-id " + dev, enabled: true, deletable: true });
    } else if (fork === "Moroka8") {              // Moroka8 CORE (rtpopus v1) loaded into the app: -wrap -wrap-key <K>
      la = la || "-vk-link";
      if (key) f.push({ id: "flag-wrap", label: "Wrap", argument: "-wrap -wrap-key " + key, enabled: true, deletable: true });
    } else if (fork === "samosvalishe") {         // free-turn CORE (rtpopus) loaded into the app: -obf-profile rtpopus -obf-key <K> (its link flag is -links; -link is deprecated)
      la = la || "-links";
      if (key) f.push({ id: "flag-obf", label: "Obfuscation", argument: "-obf-profile " + obfProfileOf(cs, tp) + " -obf-key " + key, enabled: true, deletable: true });
    } else {                                      // cacggghp CORE (plain) — the app's five built-in customFlags (AppPreferences.createDefaultConfig)
      la = la || "-vk-link";
      f = [{ id: "flag-udp",     label: "UDP",            argument: "-udp",             enabled: csBool(cs, "udp", true),            deletable: false },
           { id: "flag-vless",   label: "VLESS",          argument: "-vless",           enabled: false,                              deletable: false },
           { id: "flag-captcha", label: "Manual Captcha", argument: "--manual-captcha", enabled: csBool(cs, "manualCaptcha", false), deletable: false },
           { id: "flag-nodtls",  label: "Disable DTLS",   argument: "-no-dtls",         enabled: false,                              deletable: false },
           { id: "flag-debug",   label: "Debug",          argument: "-debug",           enabled: csBool(cs, "debug", false),         deletable: false }];
      if (key) f.push({ id: "flag-wrap", label: "Wrap key", argument: "-wrap-key " + key, enabled: true, deletable: true });
    }
    return { flags: f, linkArgument: la };
  }
  function vktgzProfile(cf, tp, vkList, cs, fork, title) {
    var listen = tp.listen || "";
    var addr = String(cf.address || "").split("/")[0];
    var core = vktgzCoreFlags(fork, (tp.wrap_key || "").trim(), cs, tp);
    var flags = core.flags;
    String((cs || {}).rawFlags || "").split(/[\r\n]+/).map(function (s) { return s.trim(); }).filter(Boolean)   // admin-added raw args (the app's Raw-mode flags box)
      .forEach(function (f, i) { flags.push({ id: "flag-raw-" + i, label: "Custom", argument: f, enabled: true, deletable: true }); });
    // The app passes vkLink to the core as ONE argv token after linkArgument (ProxyService), no shell. The MYSOREZ
    // core's -vk and the free-turn core's -links both take a comma list (one stream pool per call); -vk-link (cacggghp,
    // Moroka8) and free-turn's deprecated -link take exactly one (they split it on "join/"), so those get the primary.
    // Keyed on the flag actually sent, not the fork: the admin can override linkArgument.
    var la = String(core.linkArgument || "").replace(/^-+/, "");   // Go's flag package takes -links and --links alike
    var multi = (la === "links" || la === "vk");
    var vkArg = multi ? (vkList || []).join(",") : ((vkList && vkList[0]) || "");
    var config = { serverAddress: listen, vkLink: vkArg, linkArgument: core.linkArgument,
      localPort: "127.0.0.1:9000", isRawMode: false, rawCommand: "", customFlags: flags };
    var threads = csNum(cs, "threads", 0); if (threads > 0) config.threads = threads;   // -n; omitted → the app's own default (8)
    return { id: "swg-" + (addr || listen).replace(/[^0-9A-Za-z]+/g, "-"), name: String(title || "") || "SWG " + (addr || listen), isDefault: false, config: config };
  }
  function vktgzLink(baseConf, tp, vkList, cs, fork, title) {
    if (typeof CompressionStream === "undefined") return Promise.reject(new Error("this browser can't build a VKTGZ profile (no CompressionStream) — enter the fields into the MYSOREZ app manually"));
    var json = new TextEncoder().encode(JSON.stringify(vktgzProfile(parseFullConf(baseConf), tp, vkList, cs, fork, title)));
    var stream = new CompressionStream("gzip"); var w = stream.writable.getWriter(); w.write(json); w.close();
    return new Response(stream.readable).arrayBuffer().then(function (buf) {
      var comp = new Uint8Array(buf), s = "";
      for (var i = 0; i < comp.length; i++) s += String.fromCharCode(comp[i]);
      return "VKTGZ:" + btoa(s);   // standard base64 (Android Base64.NO_WRAP — padded, no line breaks)
    });
  }

  // ── Amnezia VPN vpn:// deep link (WG/AWG configs) ── `vpn://` + base64url( qCompress( raw .conf ) ). Amnezia's
  // importer (client/core/controllers/selfhosted/importController.cpp: strip "vpn://" → fromBase64(Base64UrlEncoding|
  // OmitTrailingEquals) → qUncompress → checkConfigFormat) accepts a RAW WireGuard/AmneziaWG .conf as the payload —
  // it detects [Interface]/[Peer] and builds its own amnezia-awg / amnezia-wireguard container. The AWG obfuscation
  // params ride in the .conf under their standard names (Amnezia's configKeys ARE Jc/Jmin/Jmax/S1..S4/H1..H4/I1..),
  // so an AWG peer imports fully obfuscated; a plain WG peer imports as WireGuard. Qt qCompress = a 4-byte BIG-ENDIAN
  // uncompressed length prefixed to a standard zlib stream — CompressionStream("deflate") produces exactly that zlib
  // stream (RFC 1950), which Qt's qUncompress (zlib inflate) reads. Async (needs zlib), like wingsv://.
  //
  // WITH A TITLE the payload is the app's own JSON config instead: a .conf has no field for a name (the app then calls the
  // server by its own next free name), while the JSON's `description` IS the name. amneziaVpnJson builds the object the
  // importer itself makes of a .conf (extractWireGuardConfig), value for value; every version read takes it (4.7.0.0 to
  // 5.1.1.10, and DefaultVPN's public source). No title → the bare .conf, byte for byte the link it was.
  // Some AmneziaWG fields but not all nine of AV_AWG_NEEDS (an interface with fields set to none) → the bare .conf too: up to
  // 5.0.0.5, and in DefaultVPN, the importer takes such a .conf as plain WireGuard, while an AmneziaWG container without
  // one of the nine is refused at connect (4.8.21.0's Android code: "Parameter s1 is undefined"). Later versions take any
  // field, but which version opens the link is not known here.
  // Two costs, known and accepted for every link (operator, 2026-12-25):
  //  · MTU: from 4.8.2 up to 5.1.0.6 (2026-11-02), and in DefaultVPN, a JSON config's MTU is overwritten with the app's
  //    default — 1280 on phones (ours too), 1376 on computers. 5.1.0.6 and later keep ours.
  //  · plain WireGuard: the import page's «Enable WireGuard obfuscation» checkbox shows for a bare .conf only.
  var AV_AWG_NEEDS = ["Jc", "Jmin", "Jmax", "S1", "S2", "H1", "H2", "H3", "H4"];
  function amneziaVpnJson(conf, title) {
    var m = {};
    conf.split("\n").forEach(function (l) { var i = l.indexOf("="); if (i > 0) m[l.slice(0, i).trim()] = l.slice(i + 1).trim(); });
    var ep = String(m.Endpoint || "").match(/^(?:\[([^\]]+)\]|([^:]+)):(\d+)$/);
    if (!ep || !m.PrivateKey || !m.Address || !m.PublicKey) return null;   // what the importer refuses too → the bare .conf, and the app says so itself
    var host = ep[1] || ep[2], isAwg = AWG_ORDER.some(function (k) { return m[k]; }), proto = isAwg ? "awg" : "wireguard";
    if (isAwg && !AV_AWG_NEEDS.every(function (k) { return m[k]; })) return null;
    var last = { config: conf, hostName: host, port: parseInt(ep[3], 10), client_priv_key: m.PrivateKey, client_ip: m.Address, server_pub_key: m.PublicKey,
      allowed_ips: String(m.AllowedIPs || "").split(/\s*,\s*/).filter(Boolean) };
    if (m.PresharedKey) last.psk_key = m.PresharedKey;
    if (m.MTU) last.mtu = m.MTU;
    if (m.PersistentKeepalive) last.persistent_keep_alive = m.PersistentKeepalive;
    AWG_ORDER.forEach(function (k) { if (m[k]) last[k] = m[k]; });
    var srv = { last_config: JSON.stringify(last), isThirdPartyConfig: true, port: ep[3], transport_proto: "udp" };
    // 4.8.12 to 5.0.0 write it beside an AmneziaWG config, for the version shown after the protocol's name; later ones work it out
    var v = m.S3 && m.S4 ? "2" : !m.S3 && !m.S4 && (m.I1 || m.I2 || m.I3 || m.I4 || m.I5) ? "1.5" : "";
    if (isAwg && v) srv.protocol_version = v;
    var c = { container: "amnezia-" + proto }; c[proto] = srv;
    var out = { containers: [c], defaultContainer: c.container, description: title, hostName: host };
    var dns = conf.match(/DNS = (\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b).*(\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b)/);   // the importer's own pattern: two addresses or none
    if (dns) { out.dns1 = dns[1]; out.dns2 = dns[2]; }
    return JSON.stringify(out);
  }
  function amneziaVpnLink(baseConf, title) {
    if (typeof CompressionStream === "undefined") return Promise.reject(new Error("this browser can't build a vpn:// link (no CompressionStream) — scan the QR or import the .conf into Amnezia VPN instead"));
    var conf = String(baseConf || "");
    var data = new TextEncoder().encode((title && amneziaVpnJson(conf, String(title))) || conf);
    var stream = new CompressionStream("deflate"); var w = stream.writable.getWriter(); w.write(data); w.close();
    return new Response(stream.readable).arrayBuffer().then(function (buf) {
      var comp = new Uint8Array(buf), n = data.length;
      var out = new Uint8Array(4 + comp.length);
      out[0] = (n >>> 24) & 0xff; out[1] = (n >>> 16) & 0xff; out[2] = (n >>> 8) & 0xff; out[3] = n & 0xff;   // qCompress length header
      out.set(comp, 4);
      var s = ""; for (var i = 0; i < out.length; i++) s += String.fromCharCode(out[i]);
      return "vpn://" + btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
    });
  }

  // A server's NATIVE client encoder (the app built for that fork).
  // Returns an ENCODER id (matches swg-panel-server TURN_CLIENTS[*].encoder, which the SPA passes as `asClient`).
  function nativeEncoder(fork) {
    return ({ "WINGS-N": "wingsv", "anton48": "anton48",
      "samosvalishe": "freeturn", "MYSOREZ": "vktgz", "cacggghp": "vktgz" })[fork] || "sidecar";
  }
  // The fork (turn-proxy server) a client encoder is NATIVE to — the canonical publisher, reverse of nativeEncoder.
  // Lets the UI colour a cross-fork pairing: the SERVER used vs the fork the chosen app belongs to.
  function encoderFork(enc) {
    return ({ wingsv: "WINGS-N", anton48: "anton48", freeturn: "samosvalishe", vktgz: "MYSOREZ" })[enc] || "";
  }
  // A stable per-peer id (attribution / allowlist-ready), derived from the peer's tunnel IP so it survives regen.
  function stableCid(cf, tp) { return "swg-" + String(String(cf.address || "").split("/")[0] || (tp.listen || "")).replace(/[^0-9A-Za-z]+/g, "-"); }

  // App name / platform / author per client encoder — for the "<server> via <app> (<platform>) by <author>" label.
  var CLIENT_META = {
    wingsv:   { app: "WINGS V",        platform: "Android", author: "WINGS-N" },
    anton48:  { app: "VK TURN Proxy",  platform: "iOS",     author: "anton48" },
    freeturn: { app: "FreeTurn",       platform: "Android", author: "samosvalishe" },   // a fork id, as the others: artLabel names it (forkLabel)
    rawline:  { app: "Rawline",        platform: "Windows · Linux · macOS · Android", author: "ttrroyy" },   // Rawline + RawlineMobile; OS names need no translation
    vktgz:    { app: "VK TURN Proxy",  platform: "Android", author: "MYSOREZ" }
  };
  // A server name may be a TEMPLATE. The sheet that sets it is per (fork, OS), so one literal string names every
  // proxy of that fork identically — and a fleet running one fork on several nodes is the ordinary topology here,
  // not an edge case. {fork} {host} {port} are filled in per proxy from what this encoder already holds, so the
  // one setting can still produce a distinct name per server. {host} is the one that always separates two nodes:
  // they can just as easily run the same fork on the same port.
  // Anything else in braces is left EXACTLY as typed — an unrecognised brace is far more likely part of somebody's
  // name than a mistyped placeholder, and silently blanking it would file the server under a mangled name.
  // The admin-set obfuscation profile for a WRAP-S (free-turn) server. `auto`/blank = the client's own
  // default (rtpopus); newer relays run rtpopus2/rtpopus3. ONE declaration, read by the link, the flag chip
  // and the CLI command alike: this used to be honoured only for the Android app profile and hardcoded
  // "rtpopus" in the other three, so a server running rtpopus3 handed its client a link saying rtpopus and
  // the client de-obfuscated with the wrong profile (issue #5).
  function obfProfileOf(cs, tp) {
    // THE SERVER'S OWN LAUNCH FLAGS ARE THE AUTHORITY. A client that de-obfuscates with a different
    // profile than the server obfuscates with still completes its TURN allocations and brings the tunnel
    // up — and then passes no traffic, which reads as "connects, but no internet" and blames everything
    // except the profile. Reading `-obf-profile` straight off the running proxy makes the link incapable
    // of disagreeing with the server it points at.
    // `cs.obfProfile` remains the fallback for a proxy whose params we cannot see (one this panel did not
    // launch, or a snapshot old enough to predate params); blank/auto → the client's own default.
    var m = String((tp && tp.params) || "").match(/-obf-profile\s+([A-Za-z0-9._-]+)/);
    if (m) return m[1];
    var o = String((cs || {}).obfProfile || "").trim();
    return (o && o !== "auto") ? o : "rtpopus";
  }

  function expandServerName(tpl, fork, listen) {
    if (!tpl) return "";
    var l = String(listen || ""), host = l, port = "";
    var m = l.match(/^\[(.*)\]:(\d+)$/);                   // [2001:db8::1]:56005 — bracketed IPv6 + port
    if (m) { host = m[1]; port = m[2]; }
    else {                                                  // host:port only when there is ONE colon: a bare IPv6
      var i = l.lastIndexOf(":");                           // address is all colons and has no port to split off.
      if (i > 0 && l.indexOf(":") === i) { host = l.slice(0, i); port = l.slice(i + 1); }
    }
    return tpl.replace(/\{(fork|host|port)\}/g, function (_m, k) {
      return k === "fork" ? String(forkName(String(fork || "")) || fork || "") : (k === "host" ? host : port);
    }).trim();
  }

  function clientLabel(fork, enc, mode) {
    var m = CLIENT_META[enc];
    return m ? (fork + " via " + m.app + " (" + m.platform + (mode || "") + ") by " + m.author) : (fork + " · CLI client (desktop)");
  }

  // Build the client-import artifact for a peer deployed BEHIND a turn-proxy. `asClient` (an encoder id) selects which
  // client app to target; omitted → the server's native client. ONE server can offer several apps (multi-client); a
  // A cross-fork client (asClient !== native) drives this server through a shared-ancestor wire format.
  // Returns a descriptor:
  // { fork, label, ext, qr, hint, uri?, cmd?, text? OR buildAsync } — `text` ready, `buildAsync` a
  // promise (wingsv://, VKTGZ need compression). `qr` = the client imports via a scannable QR.
  /* The VK TURN Proxy import hint, as four finished sentences — see the note at its use below for why it is
     a table and not a ternary. Index: launcher ? 0 : 2, plus vkMissing ? 0 : 1. */
  var VKTGZ_HINTS = [
    { hint: "Import the {v1} core (client-android-arm64 from the {v1} releases) into the VK TURN Proxy app — it runs as a launcher for that core, then scan the QR (Profiles → Import) or paste the VKTGZ: text — the VK call link + endpoint ride inside once you add a VK link." },
    { hint: "Import the {v1} core (client-android-arm64 from the {v1} releases) into the VK TURN Proxy app — it runs as a launcher for that core, then scan the QR (Profiles → Import) or paste the VKTGZ: text — the VK call link + endpoint ride inside." },
    { hint: "Import the {v1} core (client-android-arm64 from the {v1} releases) into the VK TURN Proxy app, then scan the QR (Profiles → Import) or paste the VKTGZ: text — the VK call link + endpoint ride inside once you add a VK link." },
    { hint: "Import the {v1} core (client-android-arm64 from the {v1} releases) into the VK TURN Proxy app, then scan the QR (Profiles → Import) or paste the VKTGZ: text — the VK call link + endpoint ride inside." },
  ];

  // The address a client dials for this proxy is `tp.listen` — what the operator entered, which the node binds when it
  // lands on the box and otherwise listens on every address for. A WILDCARD there (a proxy set up on 0.0.0.0) names no
  // host at all, so the host comes from the interface's own Endpoint instead — the one its plain WireGuard config
  // carries (interface override → the node's ingress address → its reported IP), with the proxy's port. With no usable
  // Endpoint the listen is left as it is.
  var DIAL_WILD = ["", "0.0.0.0", "::", "[::]", "*"];
  function dialListen(tp, baseConf) {
    var l = String((tp && tp.listen) || ""), i = l.lastIndexOf(":");
    if (i < 0 || DIAL_WILD.indexOf(l.slice(0, i)) < 0) return tp;
    var ep = (String(baseConf || "").match(/^[ \t]*Endpoint[ \t]*=[ \t]*(\S+)/m) || [])[1] || "";
    var j = ep.lastIndexOf(":"), eh = j >= 0 ? ep.slice(0, j) : ep;
    if (DIAL_WILD.indexOf(eh) >= 0) return tp;
    var o = {};
    for (var k in tp) if (Object.prototype.hasOwnProperty.call(tp, k)) o[k] = tp[k];
    o.listen = eh + ":" + l.slice(i + 1);
    return o;
  }

  // `title` — the connection's title (connTitle): it names the connection in every app with a field for one, after the app's
  // own per-(fork, OS) server name where it has that setting (the operator, 2026-12-15: «Per-app name, else title»).
  function artifact(baseConf, tp, vkLink, cs, vkLinks, asClient, title) {
    tp = dialListen(tp, baseConf);
    var fork = label(tp.service);
    var enc = asClient || nativeEncoder(fork);            // which client app's encoder to run
    cs = cs || {};                                        // client (app) settings for THIS client (admin-chosen; defaults applied per reader)
    var listen = tp.listen || "";
    // The user's VK call links — an ordered list (primary first). vkLink is the legacy single (= primary). Each fork
    // uses what its app supports: WINGS embeds all (Turn.links[]), anton48 all (multiline vkLink), freeturn all
    // (comma-joined `vk`), VKTGZ + CLI all where the core takes a list (free-turn, MYSOREZ); the cacggghp and Moroka8
    // cores take exactly one link, so they get the primary.
    // Card calls: a user's list holds VK, VK Teams and Dion links. A VK-only app takes the VK ones (a Teams code read as a hash
    // breaks it); the iPhone app reads a Teams link whole, FIRST (its anonymous mode joins line 1); FreeTurn and the free-turn
    // CLI join Teams links in their WorkSpace guest mode (one alone, or all with -provider workspace). Dion: none of these.
    var allLinks = (Array.isArray(vkLinks) && vkLinks.length ? vkLinks : (vkLink ? [vkLink] : []));
    var vkList = linksOf(allLinks, "vk"), teamsList = linksOf(allLinks, "teams");
    var vkRaw = vkList[0] || "";                          // the PRIMARY VK call link — empty when unset
    var vkText = vkRaw || "<PASTE VK CALL LINK>";          // placeholder ONLY in plain-text configs (a visible fill-in line the user edits)
    var vkMissing = vkList.length === 0;                   // every fork reports this so the UI can flag "create a VK link"
    var callMissing = vkMissing && teamsList.length === 0;   // …and the apps that also join a Teams link: neither kind
    var cf = parseFullConf(baseConf);
    if (enc === "wingsv") {
      // qr:true — the WINGS V app scans a QR of the SAME wingsv:// string it imports from a link/paste
      // (WINGSV WingsImportParser.parseFromText: one entry point for scan, paste and deep-link). Long link →
      // the sub/panel QR renderer falls back to text if it can't encode.
      return { fork: fork, app: "WINGS V", label: clientLabel(fork, "wingsv"), ext: "txt", uri: true, qr: true, vkMissing: vkMissing, enc: enc,
        hint: "Scan the QR with the WINGS V app, or paste the wingsv:// link (Settings → import from link).",
        buildAsync: function () { return wingsvLink(baseConf, tp, vkList, cs, title); } };   // pass ALL VK links → Turn.links[]; empty omitted
    }
    if (enc === "anton48") {
      // C path — a faithful port of the app's own generator (anton48/vk-turn-proxy-ios/quick_link.py, build_link):
      // JSON with sort_keys + compact separators, then URL-SAFE base64 WITHOUT padding. The url-safe alphabet is
      // not cosmetic: standard btoa can emit "+", which a URL query parser turns into a space and corrupts the link.
      // Field values + mode logic verified against quick_link.py AND the server's flag help (srtp-build146):
      //  • -srtp server  → useSrtp=true, useWrap=false                (plain DTLS-SRTP transport)
      //  • -wrap-srtp -wrap-key K → useWrap=true, wrapKeyHex=K, useSrtp=false   (WRAP+SRTP-mimic; server help says so)
      //  • useUDP default FALSE (TCP-control bypasses VK's per-cred allocation-rate throttle).
      //  • useWrapA/useWrapS emitted explicitly (even false) so the link fully defines the mode — omitting useWrapA
      //    can't switch a device OUT of SRTP-WRAP-A (stale useWrapA=true wins useWrapA>useSrtp>useWrap precedence).
      //  • allowedIPs is NOT emitted (removed iOS build 160 — the app pins 0.0.0.0/0 under includeAllNetworks).
      // CROSS-FORK: this app also drives OTHER servers. Moroka8 (-wrap + hex -wrap-key) → the plain
      // useWrap+wrapKeyHex path below already matches. samosvalishe/free-turn (rtpopus SRTP + -obf-key + client-id)
      // → WRAP-S mode: useWrapS=true, obfProfile=rtpopus, the obf key in wrapKeyHex, and an allowlist-ready clientID.
      var isWrapS = (fork === "samosvalishe") || csBool(cs, "useWrapS", false);
      // vkturnproxy obfuscates ONLY on its native/friendly pairings: anton48 (native — bare -srtp = SRTP, -wrap-srtp = SRTP+WRAP),
      // Moroka8 (-wrap = SRTP+WRAP), samosvalishe (rtpopus = WRAP-S). Every PLAIN pairing — cacggghp (no obf) AND
      // MYSOREZ/WINGS-N (whose native wrap the vkturnproxy app can't ride) — connects bare DTLS+WG → Legacy: all obf modes off,
      // no wrap key (never carry the server's own -password/-wrap key here — it isn't an anton48 SRTP-WRAP key). See compat matrix.
      var vkObf = (fork === "anton48" || fork === "Moroka8" || fork === "samosvalishe");
      var dnsOverride = String((cs || {}).dnsServers || "").trim();      // admin override → else the peer's own DNS → else 1.1.1.1
      var s = { privateKey: cf.privkey, peerPublicKey: cf.server_pubkey, presharedKey: cf.psk || "",   // emit even when empty → deterministically clears any stale device PSK (our PSK is panel-owned + consistent)
        tunnelAddress: cf.address,
        dnsServers: dnsOverride || (cf.dns && cf.dns.length ? cf.dns.join(",") : "1.1.1.1"),
        peerAddress: listen, vkLink: teamsList.concat(vkList).join("\n"), numConnections: csNum(cs, "numConnections", 30),   // one link per line (the app's vkLink is a multiline string): VK Teams links first, whole — its anonymous mode joins line 1 (card calls) — then the VK links; empty → ""
        useDTLS: true, useSrtp: (vkObf && !isWrapS && !tp.wrap_key), useUDP: csBool(cs, "useUDP", false),
        useWrap: (vkObf && !isWrapS && !!tp.wrap_key), wrapKeyHex: vkObf ? (tp.wrap_key || "") : "",
        useWrapA: csBool(cs, "useWrapA", false), useWrapS: isWrapS,   // WRAP-A = amurcanov (future); WRAP-S = free-turn cross-drive. Emitted explicitly (mode precedence useWrapA>useSrtp>useWrap)
        obfProfile: obfProfileOf(cs, tp),   // read off the running proxy's own -obf-profile; admin setting is the fallback
        clientID: isWrapS ? stableCid(cf, tp) : "" };   // WRAP-S needs an allowlist-ready client-id; free-turn runs open so it is attribution-only
      // Keys the app's parser accepts but quick_link.py's CONFIG omits — emitted only when set (empty would clobber a device value):
      var wrapApw = String((cs || {}).wrapAPassword || "").trim(); if (wrapApw) s.wrapAPassword = wrapApw;   // amurcanov WRAP-A secret (future)
      // serverName IS in quick_link.py's CONFIG, but it is emitted the same conditional way and for the same reason:
      // build 179+ keeps a SET of named servers and an import adds one under this name, so an empty value would file
      // the connection under a blank name. Omitted → the app assigns "ServerN" itself (older builds ignore it).
      var srvName = expandServerName(String((cs || {}).serverName || "").trim(), fork, listen) || String(title || "");   // blank → the title
      if (srvName) s.serverName = srvName;
      var turnOv = String((cs || {}).turnServerOverride || "").trim(); if (turnOv) s.turnServerOverride = turnOv;   // pin fresh conns to a specific TURN relay
      if (csBool(cs, "vkAuth", false)) s.vkAuth = true;                  // VK cookie-auth path (instead of anon PoW)
      var uri = "vkturnproxy://import?data=" + b64urlUtf8(jsonSortedCompact({ version: 1, type: "connection", settings: s }));
      return { fork: fork, app: "VK TURN Proxy", label: clientLabel(fork, "anton48", isWrapS ? " · WRAP-S" : ""), labelMode: (isWrapS ? " · WRAP-S" : ""), ext: "txt", uri: true, qr: false, vkMissing: callMissing, enc: enc,
        hint: "Open the link on the iPhone (or the app's Settings → Import from connection link) to import into the VK TURN Proxy app.",
        text: uri };
    }
    if (enc === "vktgz") {
      // The VK TURN Proxy Android app is a core-launcher: it imports a VKTGZ: profile AND runs a user-imported core.
      // Which core depends on the SERVER fork — its own (cacggghp/MYSOREZ) or, as a universal launcher, an rtpopus
      // fork's core (Moroka8 / samosvalishe). The profile's customFlags/linkArg (vktgzCoreFlags) match that core's wire.
      var coreName = ({ MYSOREZ: "MYSOREZ", Moroka8: "Moroka8", samosvalishe: "free-turn", cacggghp: "cacggghp" })[fork] || fork;
      var launcher = (fork === "Moroka8" || fork === "samosvalishe");   // the app hosts ANOTHER fork's core (universal launcher)
      return { fork: fork, app: "VK TURN Proxy", label: clientLabel(fork, "vktgz"), ext: "txt", qr: true, wrap: true, vkMissing: vkMissing, enc: enc,
        vk: true, vkLinks: vkList,
        /* ⚠️ FOUR WHOLE SENTENCES, NOT ONE BUILT FROM FIVE PIECES. This was assembled with `+` around the
           core name and two conditional clauses, and the panel renders it through `T(a.hint)` — so the only
           thing the extractor could ever see was the literal `"Import the "`, no key could match the
           finished sentence, and it was the last untranslated string in the panel for that reason alone. A
           message catalog wants complete sentences: a translator cannot reorder around a fragment, and
           Russian needs to. The core name stays a slot because it is a proper noun that never changes shape.

           ⚠️ AND THEY LIVE IN `VKTGZ_HINTS`, ONE `hint:` LITERAL PER ENTRY, ON PURPOSE. Written as a ternary
           straight into the returned object they compiled and rendered perfectly — and the audit went from
           "1 still English" to "✓ every message translated", because `hint:` was no longer followed by a
           quote and the extractor simply stopped seeing them. That is a worse bug than the one being fixed:
           an untranslated string the gate reports as translated. Keep the literals where the audit looks. */
        hint: VKTGZ_HINTS[(launcher ? 0 : 2) + (vkMissing ? 0 : 1)].hint,
        hintArgs: { v1: coreName },
        buildAsync: function () { return vktgzLink(baseConf, tp, vkList, cs, fork, title); } };
    }
    if (enc === "freeturn") {
      // samosvalishe now = free-turn-proxy server (the old standalone vk-turn-proxy server is archived). Its
      // clients (turn-proxy-android + free-turn-proxy CLI) import a freeturn:// link — one scannable QR that
      // carries the proxy endpoint, the rtpopus obfuscation key, and the whole WG config.
      // card calls: a user with a VK Teams link gets it ALONE in `vk` — FreeTurn 6.x joins it as a guest (its WorkSpace mode,
      // ClientConfig.withCallLink), no account; a comma list holding one fails its path rule. Else the VK links as before.
      var ftLinks = teamsList.length ? teamsList.slice(0, 1) : vkList;
      return { fork: fork, app: "FreeTurn", label: clientLabel(fork, "freeturn"), ext: "txt", uri: true, qr: true, vkMissing: callMissing, enc: enc,
        vk: true, vkLinks: ftLinks, vkEmbedded: true,   // the freeturn:// link CARRIES the call link in `vk` (verified on a live relay), so the sub must not ask the reader to paste it too
        hint: "Scan the QR with the FreeTurn app (hackdiaz-dev/turn-proxy-android), or paste the freeturn:// link — it carries the VK call link and the whole config.",
        text: freeturnLink(tp, baseConf, ftLinks, cs, fork, title) };
    }
    if (enc === "rawline") {
      // Rawline (desktop) / RawlineMobile (ttrroyy) read every key of the freeturn:// link (freeturn.cpp, Freeturn.kt ParseFromLink)
      // — but one with no `transport` puts their relay on tcp, where the FreeTurn app's default is udp. So nothing saved (the sub
      // page hands only saved values) or "auto" → udp (operator, 2026-11-24); a saved tcp stays tcp.
      var csR = {}; for (var ck in cs) if (Object.prototype.hasOwnProperty.call(cs, ck)) csR[ck] = cs[ck];
      if (!csR.transport || csR.transport === "auto") csR.transport = "udp";
      var fp = freeturnPayload(tp, baseConf, vkList, csR, fork, title), at = /^\[?(.*?)\]?:(\d+)$/.exec(fp.peer) || [];
      return { fork: fork, app: "Rawline", label: clientLabel(fork, "rawline"), ext: "txt", uri: true, qr: true, vkMissing: false, enc: enc,
        hint: "Open the link in Rawline / RawlineMobile, or scan the QR.",
        text: rawlineLink({ type: "freeturn", name: fp.name, server: at[1] || fp.peer, server_port: +at[2] || 56000, provider: fp.provider,
          relay_transport: fp.transport, tunnel_mode: fp.mode, obf_profile: fp.obf, obf_key: fp.key, client_id: fp.cid, dns_mode: fp.dns,
          dns_servers: fp.dnss, threads: fp.n, streams_per_cred: fp.spc, kcp: fp.kcp, links: fp.vk, wg_config: fp.wg }) };
    }
    // sidecar forks (cacggghp / Moroka8 / unknown): WG dials the local client on :9000
    var sidecar = baseConf.replace(/^([ \t]*Endpoint[ \t]*=).*$/m, "$1 127.0.0.1:9000");
    sidecar = /^[ \t]*MTU[ \t]*=/m.test(sidecar) ? sidecar.replace(/^([ \t]*MTU[ \t]*=).*$/m, "$1 1280")
      : sidecar.replace(/^([ \t]*Address[ \t]*=.*)$/m, "$1\nMTU = 1280");
    // The CLI binaries that can drive THIS fork's server, NATIVE (the fork's own build) first. The rtpopus pair share a
    // wire, but the native build is the better pick: independent release cadence (one project going stale doesn't strand
    // you), and samosvalishe's -obf-profile even reaches rtpopus2/3 relays the Moroka8 CLI (v1 -wrap only) can't. Each
    // author carries the command in ITS OWN flag syntax; a plain fork (empty key) just drops the obf flag. Compat matrix.
    var rawExtra = String((cs || {}).rawFlags || "").split(/[\r\n]+/).map(function (s) { return s.trim(); }).filter(Boolean).join(" ");   // admin-added extra CLI flags
    // the page's catalog decides (its cli_authors: a hidden fork's build is withdrawn from the visible forks — operator,
    // 2026-10-14); this table is only the fallback for a page without one
    var served = cliAuthorsOf(fork);
    var authorForks = (Array.isArray(served) && served.length) ? served : (({ Moroka8: ["Moroka8", "samosvalishe"], samosvalishe: ["samosvalishe", "Moroka8"],
      anton48: ["samosvalishe", "Moroka8"], MYSOREZ: ["MYSOREZ"] })[fork] || ["samosvalishe"]);   // plain forks + WINGS: the universal free-turn CLI (plain)
    function authorCmd(a) {
      var link = (a === "MYSOREZ") ? " -vk " : (a === "samosvalishe") ? " -links " : " -vk-link ", obf = "";
      if (tp.wrap_key) {
        if (a === "Moroka8") obf = " -wrap -wrap-key " + tp.wrap_key;
        else if (a === "samosvalishe") obf = " -obf-profile " + obfProfileOf(cs, tp) + " -obf-key " + tp.wrap_key;
        else if (a === "MYSOREZ") obf = " -password " + tp.wrap_key + " -vk-anon-path vkcalls -captcha-mode auto -vk-auth anonymous";
      }
      // card calls: free-turn (v5.1) joins VK Teams links as a guest with -provider workspace, and then ALL must be Teams
      // (validate.go validateProvider) — no cookies. A user with Teams links gets that; else the VK command as before.
      if (a === "samosvalishe" && teamsList.length)
        return "./client -listen 127.0.0.1:9000 -peer " + listen + " -provider workspace -links " + teamsList.join(",") + obf + (rawExtra ? " " + rawExtra : "");
      // free-turn's -links and MYSOREZ's -vk take every call comma-joined (a stream pool each); Moroka8's -vk-link takes one.
      var vkArg = (a === "samosvalishe" || a === "MYSOREZ") && vkList.length ? vkList.join(",") : vkText;
      // free-turn (v5) joins a vk.ru call only with a VK web session and will not start without one: the command names
      // the file it reads it from — the browser's Cookie line for vk.ru; the CLI writes renewed cookies back into it
      // (cmd/client/main.go resolveVKSession). The flag outranks VK_COOKIES and a saved session; a WorkSpace link ignores it.
      var cookies = (a === "samosvalishe") ? " -vk-cookies-file ./vk-cookies.txt" : "";
      return "./client -listen 127.0.0.1:9000 -peer " + listen + link + vkArg + cookies + obf + (rawExtra ? " " + rawExtra : "");
    }
    // each build's own warning (card calls): free-turn joins a VK Teams link too, the others want a VK one — a page that shows
    // ONE build (the admin's pick) reads that build's, not the first's (review F15)
    var authors = authorForks.map(function (a) { return { fork: a, cmd: authorCmd(a), native: (a === fork), vkMissing: a === "samosvalishe" ? callMissing : vkMissing }; });
    return { fork: fork, app: fork, label: clientLabel(fork, "sidecar"), ext: "conf", qr: true, vkMissing: authors[0].vkMissing, enc: enc,
      hint: "This server needs a separate client binary. Scan the QR or import .conf into WireGuard/AmneziaWG, then run the client alongside it:",
      cmd: authors[0].cmd, cliAuthors: authors,   // authors[0] = the native/preferred build (backward-compatible single cmd)
      text: sidecar };
  }

  // ── WDTT (amurcanov/proxy-turn-vk-android) client artifact ───────────────────────────────────────────────
  // A WDTT server owns its WireGuard interface and MINTS the client keypair via GETCONF, so the client link carries
  // NO WG keys — only the WRAP password + VK link + the server's DTLS endpoint (unlike every -connect fork above,
  // which carries the panel's WG config). Two client forms, selected by `asClient`:
  //   • "anton48" (iOS, default) → VK TURN Proxy in WRAP-A mode. vkturnproxy://import?data=<b64url(JSON)>, where
  //     the app's REQUIRED_WRAPA set is exactly {wrapAPassword, vkLink, peerAddress} + useWrapA:true (byte-format
  //     matches quick_link.py build_link: version/type envelope, sort_keys, compact, url-safe base64 no padding).
  //   • "wdtt" (Android/desktop) → the native WDTT app / qWDTT / PWDTT deep-link, verbatim db.go:
  //     wdtt://<ip>:<dtlsPort>:<wgPort>:<tunPort>:<password>:<vkHash>.
  // w = { password, endpoint_host, dtls_port, wg_port, tun_port?, vk_links[], vk_hash?, dk?, name? } — `name` the connection's title (connTitle), written by every encoder that has a field for it.
  function stripVkUrl(u) {   // full VK call link → bare hash (mirrors the WDTT server's stripVkUrl)
    u = String(u || "").trim();
    if (u.indexOf("/") >= 0) u = u.slice(u.lastIndexOf("/") + 1);
    if (u.indexOf("?") >= 0) u = u.slice(0, u.indexOf("?"));
    return u.trim();
  }
  // A device's own VK hash as a WDTT link carries it, "" when it does not: shorter than 16, or with a space or a comma in it (a
  // re-adopted server's comma-joined record) — the panel's _wdtt_vk_hashes rule.
  function wdttOwnHash(v) { var h = stripVkUrl(String(v || "").trim()); return h.length < 16 || /[\s,]/.test(h) ? "" : h; }
  // Per-CLIENT link encoders for the WDTT family. The servers are wire-identical; the CLIENTS diverge in link
  // format, so `asClient` (the chosen client's `encoder`, from the catalog) selects the scheme:
  //   "qwdtt"                        → qwdtt://config?…&pass=<pw last>   (qWDTT / PWDTT — password can't be misread)
  //   "anton48" | "vkturnproxy"      → vkturnproxy://import?data=<b64url> (anton48 iOS, WRAP-A)
  //   else ("wdtt"/app/pwdtt/…)       → colon wdtt://ip:dtls:wg:tun:pw:hash  (amurcanov app, PWDTT/luminescq, iOS colon mode)
  // 6-FIELD RULE: the colon form ALWAYS emits 6 colon fields with a NON-EMPTY hash slot — qWDTT & iOS hard-require
  // parts.size>=6 with a hash at index 5, and a 5-field link (no hash) silently loses the password on those clients
  // ("Пароль не указан"). When there's no VK hash we still keep the 6th field present (empty) AND, more importantly,
  // route qWDTT to its native qwdtt:// scheme where the password lives in `pass=`, so it's never misread.
  // `cid` is the catalog client id: an encoder can serve two apps (qwdtt = qWDTT and qWDTT Legacy, wdttplus = TARVIS and
  // MCRF) that differ in what they need. `vkMissing` is always the fact (no VK hash at all); `vkOptional` says this app needs none — the caller
  // then shows no VK warning or note for it.
  function wdttArtifact(w, asClient, cid) {
    w = w || {};
    // card calls: VK links only become hashes (a Teams code stripped to its last segment read as one); the iPhone takes the
    // Teams links too, whole and first
    var vkList = linksOf(w.vk_links, "vk"), teamsList = linksOf(w.vk_links, "teams");
    // the device's own hash first, then the user's VK links (with none, the fallback the panel added) — the panel's record
    // (_wdtt_vk_hashes) in the same order, so a fallback never displaces the device's own (verify F30); an own hash the
    // record leaves out the link leaves out too (verify F39)
    var vkHashes = [], seenH = {}, own = wdttOwnHash(w.vk_hash);
    [own].concat(vkList.map(stripVkUrl)).forEach(function (h) {
      if (h && !seenH[h]) { seenH[h] = 1; vkHashes.push(h); } });
    var vkMissing = vkHashes.length === 0;
    var host = (w.endpoint_host || "").trim();
    var dtls = String(w.dtls_port || 56000), wg = String(w.wg_port || 56001), tun = String(w.tun_port || 9000);
    var pass = (w.password || "");
    var enc = asClient || "anton48";
    if (enc === "wdttplus") {
      // TARVIS (ex WDTT-Plus) clickable link: a VALID URI (authority="connect" + query string), NOT the colon form. The colon
      // `wdtt://ip:dtls:wg:tun:pass:hash` has five colons in its authority, which the OS rejects as an "unsupported
      // link" before it can reach the app — so a click does nothing. TARVIS's parser reads v/host/dtls/wg/local/
      // password/hashes from the query (and still accepts the colon form on paste), so the query form both clicks AND pastes.
      var wp = ["v=1", "host=" + encodeURIComponent(host), "dtls=" + encodeURIComponent(dtls),
                "wg=" + encodeURIComponent(wg), "local=" + encodeURIComponent(tun),
                "password=" + encodeURIComponent(pass)];
      if (vkHashes.length) wp.push("hashes=" + encodeURIComponent(vkHashes.join(",")));
      if (w.name) wp.push("name=" + encodeURIComponent(w.name));
      var uriW = "wdtt://connect?" + wp.join("&");
      // No VK warning for the TARVIS app from v22 on (operator, 2026-12-09): a new install takes its TURN from VK Teams, where
      // the link's hashes are ignored; they stay in the link for its other modes. The same rule as qWDTT's below — `w.version`
      // is the release of the app handed out (the sub page's pin, the device card's running build; none = the latest) —
      // but TARVIS versions are whole numbers (v20, 22-1): read the major alone. MCRF shares this encoder and keeps the warning.
      var tv = /^(?:windows-)?v?(\d+)/.exec(String(w.version || "").trim());   // its Windows app's tags read windows-v22.0.0
      return { fork: "WDTT", app: "TARVIS", label: "WDTT via TARVIS (wdtt://connect)", ext: "txt", uri: true, qr: true, vkMissing: vkMissing,
        vkOptional: cid === "wdttplus" && (!tv || +tv[1] >= 22), enc: enc,
        hint: "Scan the QR or open the wdtt:// link in TARVIS.", text: uriW };
    }
    if (enc === "qwdtt") {
      // qWDTT native: query params, password appended LAST and unencoded (so & / @ in a password survive). peer=host:dtls.
      var q = ["peer=" + encodeURIComponent(host + ":" + dtls)];
      if (w.name) q.push("name=" + encodeURIComponent(w.name));
      if (vkHashes.length) q.push("hashes=" + encodeURIComponent(vkHashes.join(",")));
      if (w.workers) q.push("workers=" + encodeURIComponent(w.workers));
      // The server's diagnostics key (qWDTT 1.5.1 SubscriptionImport reads `dk`): a probe under it is answered even for a
      // password the server refuses, with the reason. Panel-owned (gen_wdtt_diag_key); only a qWDTT server's record sends it.
      if (w.dk) q.push("dk=" + encodeURIComponent(w.dk));
      // Deliberately NO raw port here. Neither importer reads one (SubscriptionImport and ProfilesTab take
      // name/peer/hashes/workers/port/pass, plus dtls_port|server_port), the connect path resolves it from an
      // app-wide preference whose default IS the port we fix RAW at, and a longer payload only makes the QR
      // denser. There is nothing for the link to say.
      q.push("port=" + encodeURIComponent(tun));
      var uriq = "qwdtt://config?" + q.join("&") + "&pass=" + pass;
      // No VK warning for the qWDTT app (operator, 2026-12-09): since 1.5.0 it takes its TURN from VK Teams by default and
      // its VK hashes are optional («VK-хеши (не обязательны)»). The hashes stay in the link for its «Ссылки VK» mode.
      // qWDTT Legacy (1.4.3, the same encoder) has no such mode and keeps the warning. So does a qWDTT app of a 1.4 release:
      // `w.version` names the release of the app handed out — on the sub page its pin (a qWDTT server still on 1.4, a rollback
      // hold or before its update, pins the 1.4 app), on the device card a running qWDTT server's build. None → the latest app.
      var qv = /^v?(\d+)\.(\d+)/.exec(String(w.version || "").trim());
      var teams = !qv || +qv[1] > 1 || (+qv[1] === 1 && +qv[2] >= 5);
      return { fork: "WDTT", app: "qWDTT", label: "WDTT via qWDTT (Android · qwdtt://)", ext: "txt", uri: true, qr: true, vkMissing: vkMissing, vkOptional: cid === "qwdtt" && teams, enc: enc,
        hint: "Scan the QR or open the qwdtt:// link in the qWDTT app (Android) or PWDTT (desktop).", text: uriq };
    }
    if (enc === "anton48" || enc === "vkturnproxy") {
      var s = { useWrapA: true, wrapAPassword: pass, peerAddress: host + ":" + dtls, vkLink: teamsList.concat(vkList).join("\n") };
      if (w.name) s.serverName = String(w.name);   // the connection's title names the server the import adds (csqttArtifact's rule)
      var uri2 = "vkturnproxy://import?data=" + b64urlUtf8(jsonSortedCompact({ version: 1, type: "connection", settings: s }));
      return { fork: "WDTT", app: "VK TURN Proxy", label: "WDTT via VK TURN Proxy (iOS · WRAP-A) by anton48", ext: "txt", uri: true, qr: false, vkMissing: vkMissing && !teamsList.length, enc: enc,
        hint: "Open the link on the iPhone (or VK TURN Proxy → Settings → Import from connection link) to import in WRAP-A mode.", text: uri2 };
    }
    if (enc === "pwdttilg") {
      // ildarmaga's PWDTT build (released from ildarmaga/pwdtt-client; its June build in ildarmaga/wdtt
      // DROPPED the colon form — pkg/sharelink/codec.go Decode() rejected any wdtt:// payload containing ':' as
      // "устаревший colon-формат", which is why users saw "Ссылка wdtt:// повреждена — нет ip/порта/пароля
      // внутри" for a link that is perfectly valid for every other WDTT app). Its import is a base64 JSON
      // payload (backend/subscription.go parseJSONWdtt; a colon-SHAPED payload is read as colon again since 0.3.352). Note what is NOT in it: no wg port and no tun port — this client
      // derives RAW as dtls+3 unless `raw` overrides, so sending them would be meaningless.
      // Encode() requires ip, pass and dtls>0; base64 is StdEncoding, and its Decode accepts the unpadded form too.
      var pl = { ip: host, dtls: parseInt(dtls, 10) || 56000, pass: pass };
      var rawp = parseInt(w.raw_port, 10) || 0;
      if (rawp && rawp !== (parseInt(dtls, 10) || 56000) + 3) pl.raw = rawp;   // 0/omitted = the client's own dtls+3
      if (w.name) pl.name = String(w.name);
      // Their vkhash.Max is 4 — a longer list is truncated by the client anyway. Omitted when empty: their own
      // builder substitutes a literal "VK_HASH" placeholder there, which is a prompt, not a credential.
      if (vkHashes.length) pl.hash = vkHashes.slice(0, VK_LINK_CAPS.wdtt).join(",");
      var uriI = "wdtt://" + b64Utf8(JSON.stringify(pl));
      return { fork: "WDTT", app: "PWDTT", label: "WDTT via PWDTT (desktop · wdtt:// base64) by ildarmaga", ext: "txt",
        uri: true, qr: false, vkMissing: vkMissing, enc: enc,
        hint: "Paste the wdtt:// link into PWDTT — «Добавление VK профиля».", text: uriI };
    }
    if (enc === "rawline")   // `legacy` = the plain WDTT profile their colon link makes; the title is its name
      return { fork: "WDTT", app: "Rawline", label: "WDTT via Rawline (rawline://add)", ext: "txt", uri: true, qr: true, vkMissing: vkMissing, vkOptional: true, enc: enc,
        hint: "Open the link in Rawline / RawlineMobile, or scan the QR.",
        text: rawlineLink({ type: "wdttplus", legacy: true, tag: w.name ? String(w.name) : undefined, server: host, server_port: +dtls,
          wg_port: +wg, local_port: +tun, password: pass, hashes: vkHashes.join(",") }) };
    // colon wdtt:// — ALWAYS 6 fields (host:dtls:wg:tun:password:hash). Multiple hashes join with a comma at index 5.
    var vkh = vkHashes.join(",");
    var uri = "wdtt://" + host + ":" + dtls + ":" + wg + ":" + tun + ":" + pass + ":" + vkh;
    return { fork: "WDTT", app: "WDTT", label: "WDTT via WDTT app (Android · WRAP)", ext: "txt", uri: true, qr: true, vkMissing: vkMissing, enc: enc,
      hint: "Scan the QR or open the wdtt:// link in the WDTT app (Android) or PWDTT (desktop).", text: uri };
  }

  // ── csqtt (amurcanov/csqtt) client link — the CSQTT Android app imports `csqtt://connect?v=2&host=&peer=&password=&hashes=`.
  // Format is authoritative from the app's own CsqttLinkTest.kt: host = server IP (IPv6 gets bracketed by the app on
  // read, so we just URL-encode it), peer = the DTLS listen port, password URL-encoded, hashes = VK call hashes joined
  // by '+' (a literal '+' inside a hash is %2B-escaped), max 6, omitted when there are none. `c` = {host,port,password,hashes[],
  // name} — `name` the connection's title (connTitle below; "" = none, and then the link is byte for byte what it was).
  // The panel writes no `hashes` into a csqtt:// link (the operator, 2026-12-03), nor into an mrtt:// one (MRTT 1.3's app
  // drops them on import, LegacyMrttLink.kt); only the iPhone import carries the user's links, as its vkLink.
  // ── csqtt 2.5+ link: the same connect payload, SEALED. The 2.5 app accepts only this form (it rejects the plain
  // csqtt://connect?… link 2.1 takes): csqtt:// + base64url(iv ‖ AES-256-GCM(payload) ‖ tag), the key SHA-256 of a fixed
  // seed, the iv the first 12 bytes of HMAC-SHA256(key, payload) — so one payload is one link. Mirrors the 2.5 server's
  // own encrypt_csqtt_link (rust-server/web_panel.rs) and the app's decoder ("csqtt-chiper-key", AES/GCM/NoPadding).
  // The payload's escaping is the server's url_encode: everything but A–Z a–z 0–9 - _ . ~ as %XX (encodeURIComponent
  // would leave !'()* bare). Web Crypto is async, so this artifact is a buildAsync one.
  var CSQTT_LINK_SEED = "csqtt-chiper-key";   // sic — the authors' spelling, byte for byte
  // MRTT (csqtt line `mrtt`): the same seal under its own seed and scheme, read by the MRTT app (LegacyMrttLink.kt; v=2 =
  // host, peer, password). A csqtt:// link means nothing to it.
  var MRTT_LINK_SEED = "mrtt-chiper-key";
  // ── A connection's title (card connection-titles; CSQTT-APP-PLAN S11 / W14). ONE maker for both pages: the device screen
  // and the subscription page hand it the panel's template (`conn_title`: absent = "{device}", "" = no title) and the names
  // of one deployment, and each link that can carry a name gets the result. Tokens: {device} — the device's title, else its
  // user's name — {user}, {iface}, {node}; any other brace stays as typed (expandServerName's rule: an unknown brace is
  // likelier part of a name than a typo). Then whitespace runs, line breaks too, become one space BEFORE control characters
  // go (the other order glues «a\nb» into «ab»); the ends lose spaces and separators; the title is cut to 40 code points and
  // its ends trimmed again. "" → no key in any link. MCRF's plain-link reader refuses a whole link whose name is longer than
  // 256 or holds a control character (SwgProfile.kt:139), so neither can reach it. The csqtt fork's own panel and app follow
  // these same rules (its card p3-link-titles).
  var CONN_TITLE_DEFAULT = "{device}", CONN_TITLE_MAX = 40;
  var CONN_TITLE_ENDS = /^[\s·\-–—|\/,:]+|[\s·\-–—|\/,:]+$/g;
  function connTitle(tpl, f) {
    f = f || {};
    var val = { device: f.device || f.user, user: f.user, iface: f.iface, node: f.node };
    var t = (tpl == null ? CONN_TITLE_DEFAULT : String(tpl)).replace(/\{(device|user|iface|node)\}/g, function (_m, k) {
      return val[k] == null ? "" : String(val[k]);
    });
    t = t.replace(/\s+/g, " ").replace(/[\u0000-\u001f\u007f-\u009f]/g, "").replace(CONN_TITLE_ENDS, "");
    var cp = Array.from(t);   // code points: a cut never splits a surrogate pair
    return cp.length > CONN_TITLE_MAX ? cp.slice(0, CONN_TITLE_MAX).join("").replace(CONN_TITLE_ENDS, "") : t;
  }
  function csqttUrlEnc(v) {
    var b = new TextEncoder().encode(String(v == null ? "" : v)), out = "";
    for (var i = 0; i < b.length; i++) {
      var x = b[i];
      out += ((x >= 48 && x <= 57) || (x >= 65 && x <= 90) || (x >= 97 && x <= 122) || x === 45 || x === 95 || x === 46 || x === 126)
        ? String.fromCharCode(x) : "%" + (x < 16 ? "0" : "") + x.toString(16).toUpperCase();
    }
    return out;
  }
  function csqttSeal(payload, mrtt) {
    var sub = typeof crypto !== "undefined" && crypto.subtle;
    if (!sub) return Promise.reject(new Error("this browser can't build " + (mrtt ? "an MRTT" : "a csqtt 2.5") + " link (no Web Crypto — open the page over HTTPS)"));
    var enc = new TextEncoder(), pt = enc.encode(payload);
    return sub.digest("SHA-256", enc.encode(mrtt ? MRTT_LINK_SEED : CSQTT_LINK_SEED)).then(function (kh) {
      return Promise.all([sub.importKey("raw", kh, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]),
                          sub.importKey("raw", kh, { name: "AES-GCM" }, false, ["encrypt"])]);
    }).then(function (ks) {
      return sub.sign("HMAC", ks[0], pt).then(function (mac) {
        var iv = new Uint8Array(mac).slice(0, 12);
        return sub.encrypt({ name: "AES-GCM", iv: iv }, ks[1], pt).then(function (ct) {
          var all = new Uint8Array(12 + ct.byteLength); all.set(iv); all.set(new Uint8Array(ct), 12);
          var bin = ""; for (var i = 0; i < all.length; i++) bin += String.fromCharCode(all[i]);
          return (mrtt ? "mrtt://" : "csqtt://") + btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
        });
      });
    });
  }
  // `line` — the csqtt line the server runs ("" / "2.1" = the plain link every 2.1 app takes; 2.5 = the sealed one).
  // A 2.1-line build → the MCRF Windows engine that speaks it (mcrf-desktop CsqttGenerations: 2.0, 2.1.5, 2.1.9); no version
  // known = the 2.1.9 the panel installs; any other build → none (the app asks rather than dial the wrong wire).
  function mcrfGeneration(ver) {
    var v = String(ver || "").trim();
    if (!v || /^2\.1\.9([.-]|$)/.test(v)) return "2.1.9";
    if (/^2\.1\.5([.-]|$)/.test(v)) return "2.1.5";
    if (/^2\.0([.-]|$)/.test(v)) return "2.0";
    return null;
  }
  // Our csqtt app (the catalog's `csqttapp` on line 2.5 — the SanityProtocol build): the one csqtt client that reads a link's
  // `calls`, `teams`, `dion` and `prov` (fork UiUtils.kt parseCsqttV2). MCRF Android REFUSES a link with any key it does not
  // know (CsqttLinkQuery.kt: v host peer password hashes token workers name) — so every other app's link carries none of them.
  var CSQTT_OWN_APP = "csqttapp", CSQTT_OWN_LINE = "2.5", CSQTT_PER_KIND = 6;
  var VK_HASH_OK = /^[A-Za-z0-9_-]{16,}$/;   // a hash our app and MCRF take — the panel's _csqtt_vk_hashes rule (its _VK_HASH_RE)
  function csqttArtifact(c, asClient, line, cid) {
    c = c || {};
    // VK call hashes: the peer's own vk_hash + every VK call link on the user (each stripped to its bare hash), deduped — back
    // in every csqtt:// link since card calls (1.8.13): MCRF Android 2.1.1 refuses a link with none (item 28, 1.8.12, took
    // them out when VK closed guest entry). VK links only: a VK Teams link or a Dion room is carried whole, never as a hash.
    // One place — both the operator app and the sub page pass raw {vk_hash, vk_links} and get identical links. A caller may
    // still pass a pre-built `hashes` array (tests / advanced) to override.
    var hs = c.hashes;
    if (!hs) {
      hs = [];
      if (c.vk_hash && callKind(c.vk_hash) !== "teams" && callKind(c.vk_hash) !== "dion") hs.push(stripVkUrl(c.vk_hash));
      linksOf(c.vk_links, "vk").forEach(function (l) { var h = stripVkUrl(l); if (h) hs.push(h); });
    }
    hs = hs.map(function (s) { return String(s || "").trim(); }).filter(Boolean);
    var seen = {}; hs = hs.filter(function (h) { if (seen[h]) return false; seen[h] = 1; return true; });
    // The server's own VK Teams links and Dion room (a csqtt 2.6 server's store: kept under «По ссылкам», the room while it
    // holds a Dion account) go FIRST — the server checks them hourly — then the user's own of each kind. ONLY while the server
    // runs «По ссылкам» (the fork's teams_links::link_calls): its store keeps the last ones after the way changes, unchecked.
    var calls = String(c.calls || ""), srvOn = calls === "hashes";
    var both = function (srv, kind) { var o = [], sn = {};
      (Array.isArray(srv) ? srv : (srv ? [srv] : [])).concat(linksOf(c.vk_links, kind)).forEach(function (u) {
        u = String(u || "").trim(); if (u && !sn[u] && callKind(u) === kind) { sn[u] = 1; o.push(u); } });
      return o; };
    var teams = both(srvOn ? c.srv_teams : null, "teams"), dion = both(srvOn ? c.srv_dion : null, "dion");
    if (asClient === "anton48" || asClient === "vkturnproxy") {
      // anton48's iOS VK TURN Proxy reads a csqtt:// link too, but its parser (BackupManager.parseCsqttLink) keeps
      // only the FIRST hash, and the import then OVERWRITES the app's global call-link list with that one link.
      // Its own vkturnproxy:// link carries vkLink whole: the app stores it verbatim as a multiline string, one
      // call per line (TunnelManager splits on newlines; line one is the anonymous-mode call, VKAuth mode spreads
      // across them all). useCsqtt + csqttPassword + peerAddress is quick_link.py's REQUIRED_CSQTT set. No cap:
      // the 6 is the CSQTT app's, not this one's. No device id: quick_link.py leaves it out of a link, and the
      // app mints one on import.
      var s = { useCsqtt: true, csqttPassword: String(c.password || ""),
        peerAddress: String(c.host || "") + ":" + (parseInt(c.port, 10) || ""),
        vkLink: teams.concat(hs.map(function (h) { return "https://vk.ru/call/join/" + h; })).join("\n") };   // card calls: Teams first (anonymous mode joins line 1), whole
      // The title names the server the import adds (build 179+ reads this field; a clash gets « 2»). None → the app's «ServerN».
      if (c.name) s.serverName = String(c.name);
      // A 2.5 server (2.6 is its wire) is named by its generation, build 486+: a link that names none is a 2.1.9 server to the app
      // (ServerProfile.swift), and a server answers the other protocol with silence.
      var gen25 = line === CSQTT_OWN_LINE;
      if (gen25) s.csqttGeneration = "2.5";
      var uriA = "vkturnproxy://import?data=" + b64urlUtf8(jsonSortedCompact({ version: 1, type: "connection", settings: s }));
      return { fork: "csqtt", app: "VK TURN Proxy", label: "CSQTT via VK TURN Proxy (iOS) by anton48", ext: "txt", uri: true, qr: false,
        // card calls: nothing to join at all — no Teams link for its anonymous mode, no VK link for its account
        vkMissing: !teams.length && !hs.length, enc: asClient, hint: gen25 ? "Open the link on the iPhone (or VK TURN Proxy → Settings → Import from connection link) to import in csqtt mode. It needs VK TURN Proxy build 486 or newer — an older build adds it as a csqtt 2.1 server, which does not connect."
          : "Open the link on the iPhone (or VK TURN Proxy → Settings → Import from connection link) to import in csqtt mode. It needs VK TURN Proxy build 364 or newer — an older build imports it as a WireGuard server without keys.", text: uriA };
    }
    // a csqtt:// link carries 1–6, each ≥ 16 with no space or comma: our app refuses the WHOLE link over one shorter hash
    // (UiUtils.kt parseLinkHashes), and the panel's own record keeps the same ones (_csqtt_vk_hashes). The iPhone (above) takes all.
    hs = (c.hashes ? hs : hs.filter(function (h) { return VK_HASH_OK.test(h); })).slice(0, CSQTT_PER_KIND);   // a caller's own list as given
    // MCRF refuses a csqtt link with no hash and no token at import (Csqtt25Profile.kt fromJson); every other csqtt app connects
    // without one (its own call, an account, or VK Teams) — so only MCRF's link warns.
    var vkMissing = asClient === "wdttplus" && hs.length === 0;
    var ours = cid === CSQTT_OWN_APP && line === CSQTT_OWN_LINE;
    if (line && line !== "2.1") {
      // 2.5 (and mrtt): the sealed link, and a QR — the 2.5 app scans one. `src` is the payload it seals: what the link IS,
      // for a caller that must tell two links apart before the async seal resolves. mrtt seals the same base and title under
      // its own seed and scheme (MRTT_LINK_SEED), no hashes — before 2.5's, since every line but 2.1 lands here.
      var pBase = "connect?v=2&host=" + csqttUrlEnc(c.host) + "&peer=" + (parseInt(c.port, 10) || 46000)
        + (c.password ? "&password=" + csqttUrlEnc(c.password) : "");
      var pName = c.name ? "&name=" + csqttUrlEnc(c.name) : "";   // the title, escaped as the rest (a space → %20); `src` holds it, so a rename re-seals
      var prov = calls === "server" ? "" : String(c.prov || "");   // link_calls: no provider under «С сервера»
      // csqttPanel's order (web_panel.rs make_client_link): hashes, calls, teams, dion, prov, name. The server's way and its
      // provider as its store says (what it RUNS); "Свой звонок" and VK are said by nothing.
      var p25 = pBase + (hs.length ? "&hashes=" + hs.map(csqttUrlEnc).join("+") : "")
        + (ours && (calls === "hashes" || calls === "server") ? "&calls=" + calls : "")
        + (ours && teams.length ? "&teams=" + teams.slice(0, CSQTT_PER_KIND).map(csqttUrlEnc).join("+") : "")
        + (ours && dion.length ? "&dion=" + dion.slice(0, CSQTT_PER_KIND).map(csqttUrlEnc).join("+") : "")
        + (ours && prov === "dion" ? "&prov=dion" : "") + pName;
      // MRTT calls from the server: `sa` (the panel's mcalls_sa, taken as it is) makes the app ask OUR server for its call. No `sa` =
      // byte for byte the link every other MRTT device has.
      var sa = line === "mrtt" ? String(c.sa || "") : "";
      var pm = pBase + (sa ? "&sa=" + csqttUrlEnc(sa) : "") + pName;
      if (line === "mrtt" && asClient === "rawline") {
        // Rawline (≥ 1.2.3) / RawlineMobile (≥ 1.2.0) take an mrtt:// link too, but give it the TURN of a VK account unless
        // the user switched their «MRTT: вход» setting to VK Teams (Rawline mrtt.cpp ParseFromLink, RawlineMobile Mrtt.kt) —
        // so an imported link would ask for an account. Their native profile carries the provider, and rawline://add/ takes
        // one on both (a JSON object there is a profile: SubscriptionParser.cpp Parser::json, ProfileImport.kt document()):
        // VK Teams, no account, as the MRTT app does by default. `tag` = the name the mrtt:// import would give it: the
        // connection's title (connTitle, already trimmed and cut to 40), else «MRTT <host>» (mrtt.cpp, Mrtt.kt). An older
        // Rawline knows no "teams" provider and refuses the import rather than make a profile that cannot connect.
        var prof = { type: "mrtt", tag: String(c.name || "") || "MRTT " + String(c.host || ""), server: String(c.host || ""),
          server_port: parseInt(c.port, 10) || 46000, password: String(c.password || ""), provider: sa ? "vk" : "teams" };
        if (sa) { prof.server_access = sa; prof.use_server = true; }
        return { fork: "csqtt", app: "Rawline", label: "MRTT via Rawline (rawline://add)", ext: "txt", uri: true, qr: true,
          vkMissing: false, hint: "Open the link in Rawline / RawlineMobile, or scan the QR.",
          text: "rawline://add/" + b64urlUtf8(JSON.stringify(prof)) };
      }
      if (asClient === "rawline")
        return { fork: "csqtt", app: "Rawline", label: "CSQTT via Rawline (rawline://add)", ext: "txt", uri: true, qr: true,
          vkMissing: false, hint: "Open the link in Rawline / RawlineMobile, or scan the QR.",
          text: rawlineLink({ type: "csqtt", csqtt_version: "2.5.0", tag: c.name ? String(c.name) : undefined, server: String(c.host || ""),
            server_port: parseInt(c.port, 10) || 46000, password: String(c.password || "") }) };
      if (line === "mrtt") {
        // `src` names the scheme too: a sheet that caches the sealed link by `src` (js/peer-ui.js useCsqttCfg) seals again when
        // its server moves between 2.5 and MRTT — the payload alone is the same on both.
        // No VK-link warning: the MRTT app takes its TURN itself — VK Teams by default since its 1.6, no call link, no sign-in.
        return { fork: "csqtt", app: "MRTT", label: "MRTT (mrtt://)", ext: "txt", uri: true, qr: true,
          vkMissing: false, hint: "Open the mrtt:// link in the MRTT app, or scan the QR.", src: "mrtt:" + pm,
          buildAsync: function () { return csqttSeal(pm, true); } };
      }
      return { fork: "csqtt", app: "CSQTT", label: "CSQTT (csqtt://connect)", ext: "txt", uri: true, qr: true,
        vkMissing: vkMissing, hint: "Open the csqtt:// link in your csqtt app, or paste it in.", src: p25,
        buildAsync: function () { return csqttSeal(p25); } };
    }
    var qp = ["v=2", "host=" + encodeURIComponent(String(c.host || "")),
              "peer=" + (parseInt(c.port, 10) || ""), "password=" + encodeURIComponent(String(c.password || ""))];
    if (hs.length) qp.push("hashes=" + hs.map(function (h) { return h.replace(/\+/g, "%2B"); }).join("+"));   // back since card calls (as before item 28)
    // MCRF (its encoder is wdttplus — no TARVIS app speaks csqtt): its Windows app asks which csqtt generation a plain link
    // is unless the link says (mcrf-desktop CsqttGenerations.Hint); its Android app reads a plain link as 2.1.9 and ignores it.
    // The generation is the build the server runs (mcrfGeneration); a build it has no engine for names none, so the app asks.
    if (asClient === "wdttplus") { var mg = mcrfGeneration(c.version); if (mg) qp.push("mcrf_generation=" + mg); }
    if (c.name) qp.push("name=" + encodeURIComponent(String(c.name)));   // the title: a space is %20 (MCRF's plain reader keeps a '+')
    var uri = "csqtt://connect?" + qp.join("&");
    // qr:false — the CSQTT app has no scanner yet, so a QR is a dead end for the user. Link only until it does.
    // ⚠️ THE LABEL NAMED A PLATFORM, AND THERE ARE SEVERAL. This link serves the CSQTT app (Android) and
    // La Lune (Android + desktop), and anton48's iOS VK TURN Proxy still reads it when pasted (build 364+,
    // BackupManager.parseCsqttLink) — though the panel hands that app its own vkturnproxy:// link (the branch
    // above), since it keeps only the first hash of this one. So the label must not say "Android". The platform comes out; the app family and
    // the scheme stay, which is the shape every other artifact label here has. (A bare "csqtt://connect"
    // was tried and reverted: `artLabel` runs this through T(), and a URL scheme is not a sentence anyone
    // can translate — it would be catalogue noise for a string that is a literal in every language.)
    return { fork: "csqtt", app: "CSQTT", label: "CSQTT (csqtt://connect)", ext: "txt", uri: true, qr: false,
      vkMissing: vkMissing, hint: "Open the csqtt:// link in your csqtt app, or paste it in.", text: uri };
  }

  // The label is composed here as English prose ("<fork> via <app> (<platform>) by <author>"), which no catalog
  // key can match — the fork and author are proper nouns. Expose the PARTS so the panel can put them through a
  // placeholder string instead, the way it already does for every other composed sentence.
  function clientMeta(enc) { var m = CLIENT_META[enc]; return m ? { app: m.app, platform: m.platform, author: m.author } : null; }
  root.SWGTurn = { setForkLabel: function (fn) { if (typeof fn === "function") forkName = fn; },
    setCliAuthors: function (fn) { if (typeof fn === "function") cliAuthorsOf = fn; }, vkLinkCaps: VK_LINK_CAPS, artifact: artifact, clientMeta: clientMeta, fork: label, label: label, nativeEncoder: nativeEncoder, encoderFork: encoderFork, amneziaVpn: amneziaVpnLink, wingsvDirect: wingsvDirect, wdttArtifact: wdttArtifact, csqttArtifact: csqttArtifact, connTitle: connTitle, connTitleDefault: CONN_TITLE_DEFAULT, stripVkUrl: stripVkUrl,
    callKind: callKind, linksOf: linksOf, wdttOwnHash: wdttOwnHash, csqttOwnApp: CSQTT_OWN_APP };
})(typeof window !== "undefined" ? window : this);
