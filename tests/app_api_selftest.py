#!/usr/bin/env python3
"""Self-test — the CSQTT app's API (1.8.12 item 27): /api/app/v1, its one-time code, and what an app's token can never do.

The phone app installs a master or a node over SSH and then asks its panel for four things: which record a box is, a
node's record, a csqtt server on it, and a device for the phone. Real panels (with a login), a node fed by hand, the real
`swg-app-code`.

  [1] pairing — a signed-in admin's code and a code root's tool signs are each exchanged for a token, ONCE; a code is
      refused after its time, with an expiry further than 15 minutes, with another key, after its record was revoked, and
      after the panel's key changed; a cookie is not a code and a code is not a cookie; one record per phone
  [2] the six calls — a node by id and by key, a node's record (again while never synced: the same record, a fresh
      token; once a node synced: refused), defaults, a csqtt server (created with the create sheet's untouched body;
      again: no second write; other values: `exists`), this phone's device (again: the same device) — and each refusal
      by its code and field
  [3] the panel changed between two calls — a device removed, a node removed, a device moved to another user: the next
      call makes it again / follows it; a panel that holds no report of a node answers `node_offline`, never "too old"
  [4] scope — an app token opens NOTHING else (every route the panel dispatches answers it as it answers nobody), a
      read-only token opens none of the six, the External API's switch does not govern apps, a node door serves the
      seven and still closes the console, and tells a caller with no access nothing of the panel; a body over 16 KiB or
      nested thousands deep is answered, never dropped
  [5] the record — the event log names the app; /api/state lists an app only while one is paired, and never its hash,
      its install id or what it made — nor does the settings save's reply, which answers the stored settings back
      (it handed out every read-only token's hash and every webhook's secret); a revoke ends the access and keeps
      what the app made, unseen — the same phone paired again goes on with it; a spent code leaves the settings at
      the first save after its time
  [6] `swg-app-code` — refuses without the key file; installed, refreshed, removed and listed wherever swg-passwd is
  [8] restart, delete and title (1.8.14) — a title is the panel's text and moves nothing else; any csqtt server of the node, whoever made it: a restart moves the restart mark and no
      setting of a 2.1, a 2.5, a 2.6 or an MRTT server; a delete drops that server and its devices only; the node's view
      counts each server's devices; an unknown server, a stopped one, a failover node and an offline node each say so
  [7] in-process: app_api refuses a call without access by itself (as under the lock); a caller with no access never waits
      on _api_lock, one with access does; a route that fails answers 500 in the app's shape, the why in the log only

Run: python3 tests/app_api_selftest.py      (0 = pass)
     --perturb [<name>]   each guard taken out of a copy of the panel (or the tool, or a packaging file) must turn ITS
                          check red; with a name, that plant alone
"""
import base64, gzip, hashlib, hmac, http.client, json, os, re, shutil, socket, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
FILES = {"PANEL": "swg-panel-server", "TOOL": "swg-app-code", "HOST": "install-host.sh", "UPDATE": "update.sh", "UNINSTALL": "uninstall.sh",
         "DOCKER": "install-docker.sh", "DOCKERFILE": "Dockerfile", "NIX": "nix/package.nix"}
PATHS = {k: os.environ.get("SWG_APPGATE_" + k) or os.path.join(ROOT, v) for k, v in FILES.items()}
SRC = {k: open(p, encoding="utf-8").read() for k, p in PATHS.items()}

# name → (file, anchor, replacement, the check that must go red)
PLANTS = {
    "title-door": ("PANEL", '{"node": nid, "iface": iface, "title": title})\n', '{"node": nid, "iface": iface, "title": title, "restart": True})\n',
     "[8] …nothing else moves, the restart mark included: the server is not restarted for it"),
    "title-makes": ("PANEL", '    if not isinstance(((nodes_load(deps["nodes_path"]).get(nid) or {}).get("csqtt") or {}).get(iface), dict):\n        return _app_no(deps, 404, "not_found", "unknown node or csqtt server")\n    title',
     "    title", "[8] …an unknown server or node 404, no text 400 by its field, a failover node 409, no access 401 — and no write"),
    "title-view": ("PANEL", '"title": str(rec.get("title") or ""), "state": state,', '"state": state,', "[8] …the node's view names every server's title, \"\" when it has none"),
    "title-long": ("PANEL", "    return strip_ctrl(t).strip()[:60] if isinstance(t, str) else None\n", "    return t if isinstance(t, str) else None\n",
     "[8] a title is set on any server, a stopped one too, cut to 60 characters and with no control characters, and \"\" takes it away"),
    "title-create": ("PANEL", '**({"title": title} if title else {})', "**{}", "[8] …a server created with a title has it from the start"),
    "no-token-check": ("PANEL", '    if rec is None:\n        return _app_no(deps, 401, "unauthorized", "this app has no access to this panel")\n',
     '    if rec is None:\n        rec = {"id": "x", "label": "x"}\n', "[7] app_api by itself (as under the lock) refuses no token, a wrong one and a read-only one on each of the six: 401"),
    "ro-opens-six": ("PANEL", "    rec = app_token_lookup(deps, tok)\n    if rec is None:", "    rec = app_token_lookup(deps, tok) or api_token_lookup(deps, tok)\n    if rec is None:",
     "[7] app_api by itself (as under the lock) refuses no token, a wrong one and a read-only one on each of the six: 401"),
    "app-opens-v1": ("PANEL", "    hit = None\n    for t in (a.get(\"tokens\") or []):\n        if hmac.compare_digest(str(t.get(\"hash\", \"\")), h):\n            hit = t\n    return hit\n",
     None, "[4] …nor a node's routes or the read-only API (with the External API on): 401 on each of"),
    "api-switch": ("PANEL", '    tok = (tok or "").strip()\n    if not tok.startswith(APP_TOKEN_PREFIX):\n        return None\n',
     '    tok = (tok or "").strip()\n    if not tok.startswith(APP_TOKEN_PREFIX) or not _api_settings(deps).get("enabled"):\n        return None\n',
     "[4] the External API off: the app still answers, and pairing did not turn it on"),
    "once": ("PANEL", '    if any(x[0] == nonce for x in spent):\n        return _app_no(deps, 409, "code_used", "this code was already used")\n', "",
     "[1] a code is exchanged once: again → 409 code_used"),
    "expiry": ("PANEL", '    if exp < int(nowv):\n        return None, (410, "code_expired")\n', "", "[1] after its time → 410 code_expired"),
    "far": ("PANEL", '    if exp > int(nowv) + APP_CODE_TTL:             # "15 minutes" holds whoever signed it\n        return None, (401, "code_invalid")\n', "",
     "[1] an expiry further than 15 minutes → 401 code_invalid, whoever signed it"),
    "own-key": ("PANEL", 'return hmac.new(hmac.new(secret, b"swg-app-code-v1", hashlib.sha256).digest(), payload, hashlib.sha256).digest()',
     "return hmac.new(secret, payload, hashlib.sha256).digest()", "[1] a cookie is not a code, and a code is not a cookie"),
    "revoke-reopens": ("PANEL", '            cur["api"] = a; _save_api(cur)\n            ev_append(roster_path, "panel", "integrations", "Revoked app access"',
     '            a.pop("app_spent", None)\n            cur["api"] = a; _save_api(cur)\n            ev_append(roster_path, "panel", "integrations", "Revoked app access"',
     "[5] a revoke ends the access at once, keeps what the app made, and does not reopen its code"),
    "revoke-forgets": ("PANEL", '                a["app_kept"] = {**(a.get("app_kept") if isinstance(a.get("app_kept"), dict) else {}), gone["install"]: _m}\n', "                pass\n",
     "[5] the same phone paired again after a revoke goes on with what it made: the same device, no second user, the same record"),
    "spent-stays": ("PANEL", '        keep = [x for x in (a.get("app_spent") or []) if isinstance(x, list) and len(x) == 2 and isinstance(x[1], int) and x[1] >= nowv]\n',
     '        keep = list(a.get("app_spent") or [])\n', "[5] a spent code leaves the settings at the first save after its time (a revoke keeps the live ones)"),
    "repair-same-time": ("PANEL", "hash=_app_token_hash(token), created=nowv)", "hash=_app_token_hash(token))",
     "[1] …and that pairing's own time: the code sheet sees it as new, Settings lists when it was"),
    "retry-old-values": ("PANEL", '        d, no = _app_door(deps, "/api/nodes/update", dict(upd, id=nid)) if upd else ({}, None)\n', "        d, no = {}, None\n",
     "[2] …and the retry's values win: its name and endpoint_host, on the same record"),
    "two-records": ("PANEL", '    i = next((n for n, r in enumerate(apps) if isinstance(r, dict) and r.get("install") == install), None)\n',
     "    i = None\n", "[1] the same phone again: one record, the same id, the old token dead"),
    "rotate-synced": ("PANEL", '        if nodes[nid].get("kind") or (deps.get("node_seen") or {}).get(nid):\n            return _app_no(deps, 409, "node_synced", "a node has already synced with this record")\n        upd = ',
     '        upd = ', "[2] POST nodes once a node has synced: 409 node_synced, its token untouched"),
    "delete-any": ("PANEL", '    if nid not in made["nodes"].values():\n        return _app_no(deps, 403, "not_yours", "this app did not add that node")\n', "",
     "[2] delete: not a node another app (or the admin) added, not one that has synced"),
    "edits": ("PANEL", '        return _app_no(deps, 409, "exists", "a csqtt server of that name is already on this node, with other settings")\n', "",
     "[2] POST csqtt with other values: 409 exists, the record as it was"),
    "rewrites": ("PANEL", '            return _app_ok(deps, _app_server_view(have, snaps.get(nid) or {}, iface))\n        return _app_no(deps, 409, "exists"',
     '            have = None\n    if isinstance(have, dict):\n        return _app_no(deps, 409, "exists"', "[2] POST csqtt again: the same answer, one record, ONE event"),
    "no-filters": ("PANEL", '            "block": [c.get("id") for c in cats.values() if isinstance(c, dict) and c.get("default_on") and c.get("enabled") is not False\n                      and (c.get("kind") == "mechanism" or nid in (c.get("enabled_nodes") or []))],\n',
     '            "block": [],\n', "[2] the server is the create sheet's: line 2.5, the default filters, direct routing, 500 passwords"),
    "offline": ("PANEL", '    if not (isinstance(snaps.get(nid), dict) and snaps.get(nid)):\n        # no report', '    if False:\n        # no report',
     "[3] a panel that holds no report of the node: 409 node_offline with `synced`, never csqtt_unavailable"),
    "full-first": ("PANEL", '        full = turn_full(nodes, snaps, roster, {"type": "csqtt", "node": nid, "iface": iface})\n        if full:\n            return _app_no(deps, 409, "server_full", str(full.get("error") or "this server is full"))\n',
     "", "[2] a full server: 409 server_full, and no user is left behind"),
    "second-device": ("PANEL", '    if not (p and on_srv(p)):\n        label = strip_ctrl', '    if True:\n        label = strip_ctrl', "[2] device again: the same device, no write"),
    "user-follows": ("PANEL", '        uid = max(mine, key=lambda q: q.get("created_at") or 0).get("user_id") if mine else \\\n            (made.get("user") if made.get("user") in roster["users"] else None)\n',
     '        uid = made.get("user") if made.get("user") in roster["users"] else None\n',
     "[3] a device moved to another user, then a second server: the new device follows it"),
    "body-cap": ("PANEL", "self._body_len(cap=APP_BODY_MAX, send=", "self._body_len(send=",
     "[4] an app call's body over 16 KiB is refused before it is read, and an empty one is answered as an app's call"),
    "user-unrecorded": ("PANEL", '            uid = made["user"] = u.get("id")\n            _app_save_made(deps, rec.get("id"), made)\n', '            uid = u.get("id")\n',
     "[3] a door that refuses after the phone's user was made: each retry finds that user, never a second one"),
    "system-late": ("PANEL", '        if is_system_iface(deps, nodes, nid, iface):\n            return _app_no(deps, 400, "system_iface"', '        if False:\n            return _app_no(deps, 400, "system_iface"',
     "[3] a server named as a mesh link: 400 system_iface, as the device door says it — and no user is left behind"),
    "links-everywhere": ("PANEL", "        if links and not mine:\n", "        if links:\n",
     "[3] …and the phone's own links go to a user made for it only: the user it already has keeps its links"),
    "holder-dict": ("PANEL", '% (port, _pc.get("error") if isinstance(_pc, dict) else _pc)', "% (port, _pc)",
     "[2] …a port whose holder is a phrase (RAW-IP's reserved one): that phrase in the sentence, never a Python dict"),
    "num-isdigit": ("PANEL", "return int(s) if s.isascii() and s.isdigit() and len(s) <= 12 else 0", "return int(s) if s.isdigit() else 0",
     "[2] odd inputs are refused by their field, never a 500"),
    "host-unicode": ("PANEL", "return bool(h) and h.isascii() and len(h) <= 253", "return bool(h) and len(h) <= 253", "[2] odd inputs are refused by their field, never a 500"),
    "id-newline": ("PANEL", "_APP_VPS_RE.fullmatch(vps)", "_APP_VPS_RE.match(vps)", "[2] odd inputs are refused by their field, never a 500"),
    "lines-type": ("PANEL", '(snap.get("csqtt_lines") if isinstance(snap.get("csqtt_lines"), list) else [])', '(snap.get("csqtt_lines") or [])',
     "[2] odd inputs are refused by their field, never a 500"),
    "bracket": ("PANEL", '    lh = lst[1:lst.find("]")] if lst[:1] == "[" and "]" in lst else lst.split(":")[0]', '    lh = lst.split(":")[0]',
     "[2] a listen in brackets: its IPv6 address whole, and `[::]` as every address (the node's endpoint)"),
    "fo-user": ("PANEL", "        if fo:\n            return _app_no(deps, fo[0], str(fo[1].get(\"code\") or \"refused\"), str(fo[1].get(\"error\") or \"refused\"))\n", "",
     "[3] a failover node: its view says whose mirror it is, a device there is refused as the door refuses it — and no user is left behind"),
    "act-makes": ("PANEL", '    if not isinstance(srv, dict):\n        return _app_no(deps, 404, "not_found", "unknown node or csqtt server")\n    if act == "restart"',
     '    srv = srv or {}\n    if act == "restart"', "[8] an unknown server or node: 404 not_found — a restart makes no server"),
    "act-stopped": ("PANEL", '    if act == "restart" and srv.get("stopped"):', '    if False:', "[8] a stopped server is not restarted: 409 stopped, its record as it was"),
    "act-edits": ("PANEL", '{"node": nid, "iface": iface, "restart": True})', '{"node": nid, "iface": iface, "restart": True, "block": srv.get("block") or [], "egress_mode": "direct"})',
     "[8] a restart moves the restart mark and nothing else: every setting of a 2.1, a 2.5, a 2.6 and an MRTT server byte for byte"),
    "act-no-mark": ("PANEL", '{"node": nid, "iface": iface, "restart": True})', '{"node": nid, "iface": iface})',
     "[8] …the answer is {iface, online}, and the node's next sync carries the mark"),
    "act-no-door": ("PANEL", '        _app_door(deps, "/api/csqtt/delete", {"node": nid, "iface": iface})\n', '        ({}, None)\n',
     "[8] a delete drops exactly this server: the others as they were, a device with another server keeps that one, users stay"),
    "act-online": ("PANEL", '"online": _fo_live(deps.get("node_seen"), nid, nowv)})', '"online": True})', "[8] …with the node offline the answer says so"),
    "act-refusal": ("PANEL", '        _app_door(deps, "/api/csqtt/delete", {"node": nid, "iface": iface})\n    if no:\n        return no\n',
     '        _app_door(deps, "/api/csqtt/delete", {"node": nid, "iface": iface})\n', "[8] a failover node: both refused as the panel's doors refuse them"),
    "act-count": ("PANEL", '"devices": turn_users(roster, nid, i)}', '"devices": len(roster["peers"])}',
     "[8] the node's view counts each server's devices (what a delete takes; an app reads there that this panel has restart and delete)"),
    "by": ("PANEL", '    if _by:\n        rec["by"] = _by\n', "", "[5] the event log names the app on what it did, and on nothing else"),
    "by-leaks": ("PANEL", '            _REQ.app_by = ""                      # a thread serves more than one request: the next is not the app\'s\n', "            pass\n",
     "[5] the event log names the app on what it did, and on nothing else"),
    "state-hash": ("PANEL", '    return [{"id": r.get("id"), "label": r.get("label"), "created": r.get("created")}\n            for r in (a.get("apps") or []) if isinstance(r, dict)]',
     '    return [dict(r) for r in (a.get("apps") or []) if isinstance(r, dict)]', "[5] /api/state lists the apps: id, label, created — never the hash, the install id or what an app made"),
    "echo-raw": ("PANEL", '                              **({"api": _api_public_view({"panel_settings": cur, "api_seen": deps.get("api_seen")})}\n                                 if isinstance(cur.get("api"), dict) else {}),\n', "",
     "[5] the settings save's reply carries `api` as /api/state does: no token's hash, no webhook's secret, no app's hash or install id, no spent codes"),
    "state-always": ("PANEL", '            **({"apps": _app_public_view(a)} if a.get("apps") else {})}', '            "apps": _app_public_view(a)}',
     "[5] …and has no `apps` key while no app is paired"),
    "door": ("PANEL", ' or (bool(path) and path.startswith(APP_API_PREFIX))\n    return True', '\n    return True',
     "[4] a node door serves the app's routes, and still closes the console and the two admin routes"),
    "lock-first": ("PANEL", "        if pre:\n            return self._app_reply(*pre, authed=False)\n", "",
     "[7] a caller with no access never waits on _api_lock (no token, a wrong code, a bad install id); one with access does"),
    "says-panel": ("PANEL", '        if not authed and not obj.get("ok") and _node_door_only():', "        if False:",
     "[4] on a node door, a caller with no access is told nothing of the panel: no `panel` in any refusal it gets"),
    "door-same": ("PANEL", "        if _node_door_only():                            # the panel's own login is not asked", "        if False:                            # the panel's own login is not asked",
     "[4] a node door answers every caller the same where nothing is served, whatever login it sends"),
    "recursion": ("PANEL", "            except (ValueError, RecursionError):  # RecursionError: a body", "            except ValueError:  # RecursionError: a body",
     "[4] a body nested thousands deep (under the 16 KiB) is answered 400 bad_request, never a dropped connection"),
    "500-says-why": ("PANEL", '_app_no(deps, 500, "internal", "the panel could not answer this request")', '(500, {"ok": False, "error": traceback.format_exc(), "code": "internal"})',
     "[7] a route that fails: 500 internal in the app's shape, `panel` in it, and the why only in the log"),
    "413-plain": ("PANEL", 'send=lambda c, o: no(c, o["code"], o["error"]))', "send=None)",
     "[4] an app call's body over 16 KiB is refused before it is read, and an empty one is answered as an app's call"),
    "key-is-sha": ("PANEL", '    return hashlib.sha256(("swg-app-node\\x00" + (token_sha or "")).encode()).hexdigest()', "    return token_sha or \"\"",
     "[2] a node by key: the key derived from its token, never the token's own sha256"),
    "tool-key": ("TOOL", 'key = hmac.new(secret, b"swg-app-code-v1", hashlib.sha256).digest()', "key = secret", "[1] a code root's tool signs is exchanged for a token"),
    "tool-fleet": ("TOOL", '            rp = json.load(f).get("roster_path")\n', "            rp = None\n",
     "[6] …it reads the key where the panel does — beside fleet.json's roster_path — with no SWG_PANEL_STATE (a NixOS stateDir)"),
    "tool-nokey": ("TOOL", "        return 1\n    if not secret:", "        secret = b'x'\n    if not secret:", "[6] swg-app-code refuses without the key file: status 1, nothing on stdout"),
    "update-refresh-only": ("UPDATE", '    if [ -f "$SRC/swg-app-code" ]; then\n      run cp "$SRC/swg-app-code" /usr/local/bin/swg-app-code',
     '    if [ -f /usr/local/bin/swg-app-code ] && [ -f "$SRC/swg-app-code" ]; then\n      run cp "$SRC/swg-app-code" /usr/local/bin/swg-app-code',
     "[6] an update INSTALLS the tool on a panel that had none (not only where it already is)"),
    "uninstall-leaves": ("UNINSTALL", "/var/www/acme /usr/local/bin/swg-passwd /usr/local/bin/swg-app-code\n", "/var/www/acme /usr/local/bin/swg-passwd\n",
     "[6] …and it is installed, removed and listed wherever swg-passwd is"),
}

if "--perturb" in sys.argv:
    # `--perturb <name>`: that plant alone — how the plant runner runs them, one per run (its 600 s bounds each run, and
    # sixty plants of ~17 s are past it in one); `--perturb` alone: every plant, one after another
    only = sys.argv[sys.argv.index("--perturb") + 1] if len(sys.argv) > sys.argv.index("--perturb") + 1 else ""
    if only and only not in PLANTS:
        print("no plant named %r" % only); sys.exit(2)
    bad = 0
    for name, (key, old, new, must) in PLANTS.items():
        if only and name != only:
            continue
        src = SRC[key]
        if new is None:                                 # app-opens-v1: the read-only lookup also takes an app's token
            new = old.replace("    return hit\n", "    return hit or app_token_lookup(deps, tok)\n")
        if src.count(old) != 1:
            print("  %-20s STALE ANCHOR (%d) — this plant would plant nothing" % (name, src.count(old))); bad += 1; continue
        d = tempfile.mkdtemp(prefix="appgate-plant-")
        f = os.path.join(d, os.path.basename(PATHS[key]))
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(src.replace(old, new))
        os.chmod(f, 0o755)
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, **{"SWG_APPGATE_" + key: f}), capture_output=True, text=True, timeout=600)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-20s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in (r.stderr + r.stdout) else "NOT CAUGHT")), flush=True)
        bad += not red
    n = 1 if only else len(PLANTS)
    print("%d plants, %d caught" % (n, n - bad))
    sys.exit(1 if bad else 0)

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:900]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


TMP = tempfile.mkdtemp(prefix="appgate-")
USER, PW = "adm", "correct horse battery"
ENV = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")}
b64u = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return p


class Panel:
    """A throwaway panel WITH a login (an app token must be seen to open nothing a session opens)."""

    def __init__(self, tag):
        self.d = os.path.join(TMP, tag)
        self.state = os.path.join(self.d, "state"); os.makedirs(self.state)
        self.stats = os.path.join(self.d, "stats"); os.makedirs(self.stats)
        json.dump({}, open(os.path.join(self.state, "nodes.json"), "w"))
        json.dump({"users": {}, "peers": {}, "groups": {}}, open(os.path.join(self.state, "users.json"), "w"))
        salt = os.urandom(16)
        with open(os.path.join(self.d, "auth"), "w") as f:
            f.write("%s:pbkdf2_sha256$1000$%s$%s\n" % (USER, base64.b64encode(salt).decode(),
                                                    base64.b64encode(hashlib.pbkdf2_hmac("sha256", PW.encode(), salt, 1000)).decode()))
        self.fleet = os.path.join(self.d, "fleet.json")
        json.dump({"nodes_path": os.path.join(self.state, "nodes.json"), "roster_path": os.path.join(self.state, "users.json"), "stats_dir": self.stats},
                  open(self.fleet, "w"))
        self.port, self.nport, self.p, self.cookie = free_port(), free_port(), None, ""
        self.start()

    def start(self):
        # Its port is picked free and bound by the panel a moment later: with gates side by side another one can take it
        # in between. Then the panel exits on its bind, and a /healthz on that port is ANOTHER gate's panel answering. So
        # the panel is up when its own log says it serves on its port; one that could not bind is started on new ports.
        for attempt in range(5):
            if getattr(self, "lg", None):
                self.lg.close()
            self.lg = open(os.path.join(self.d, "panel.log"), "a+")
            mark = os.path.getsize(self.lg.name)                 # bytes: the log carries non-ASCII words
            self.p = subprocess.Popen([sys.executable, PATHS["PANEL"]], stdout=self.lg, stderr=subprocess.STDOUT,
                                      env={**ENV, "SWG_PANEL_FLEET": self.fleet, "SWG_PANEL_WEB": ROOT, "SWG_PANEL_HOST": "127.0.0.1", "SWG_PANEL_PORT": str(self.port),
                                           "SWG_PANEL_AUTH": os.path.join(self.d, "auth"), "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0",
                                           "SWG_PANEL_NODE_PORT": str(self.nport), "SWG_PANEL_NODE_HOST": "127.0.0.1", "SWG_NO_REEXEC": "1"})
            up = ""
            for _ in range(400):
                since = open(self.lg.name, "rb").read()[mark:]
                own = ("swg-panel-server on http://127.0.0.1:%d" % self.port).encode() in since \
                    and ("node-only door on http://127.0.0.1:%d" % self.nport).encode() in since      # the node door runs on if it cannot bind
                if b"node door: could not bind" in since:
                    up = "exited"; break
                try:
                    if own and self.req("GET", "/healthz", cookie=False)[0] == 200:
                        up = "yes"; break
                except OSError:
                    pass
                if self.p.poll() is not None:
                    up = "exited"; break
                time.sleep(0.05)
            if up == "yes":
                break
            self.p.kill(); self.p.wait(5)
            out = open(self.lg.name, "rb").read()[mark:].decode("utf-8", "replace")
            if "Address already in use" not in out and "node door: could not bind" not in out:
                raise RuntimeError("the panel did not start: " + out[-3000:])
            with open(self.lg.name, "rb+") as f:              # its bind's traceback is no fault of the panel's
                f.truncate(mark)
            self.port, self.nport = free_port(), free_port()
        else:
            raise RuntimeError("no free port in five tries")
        st, _o, hdr = self.req("POST", "/api/login", {"username": USER, "password": PW}, cookie=False, headers_out=True)
        m = re.match(r"\s*(swgsess=[^;]+)", hdr.get("set-cookie") or "")
        assert st == 200 and m, (st, _o, hdr)
        self.cookie = m.group(1)

    def stop(self):
        if self.p and self.p.poll() is None:
            self.p.terminate()
            try:
                self.p.wait(8)
            except subprocess.TimeoutExpired:
                self.p.kill()

    def req(self, method, path, data=None, token=None, cookie=True, port=None, headers_out=False, raw_cookie=None):
        c = http.client.HTTPConnection("127.0.0.1", port or self.port, timeout=30)
        h = {"Content-Type": "application/json"}
        if token:
            h["Authorization"] = "Bearer " + token
        if raw_cookie or (cookie and self.cookie):
            h["Cookie"] = raw_cookie or self.cookie
        c.request(method, path, body=json.dumps(data).encode() if data is not None else None, headers=h)
        r = c.getresponse()
        out = r.read()
        if r.getheader("Content-Encoding") == "gzip":
            out = gzip.decompress(out)
        hdr = {k.lower(): v for k, v in r.getheaders()}
        c.close()
        try:
            obj = json.loads(out or b"{}")
        except ValueError:
            obj = {"raw": out[:200].decode("utf-8", "replace")}
        return (r.status, obj, hdr) if headers_out else (r.status, obj)

    def two(self, first, second):
        """Two requests on ONE connection (a reverse proxy's kept-alive upstream does this with different clients)."""
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        out = []
        for method, path, data, hdr in (first, second):
            c.request(method, path, body=json.dumps(data).encode(), headers={"Content-Type": "application/json", **hdr})
            r = c.getresponse(); r.read(); out.append(r.status)
        c.close()
        return out

    def admin(self, path, data=None):                   # a signed-in admin's call
        return self.req("POST" if data is not None else "GET", path, data)

    def app(self, method, path, data=None, token=None, port=None):   # the phone's call: its token, no cookie
        return self.req(method, "/api/app/v1/" + path, data if method == "POST" else None, token=token, cookie=False, port=port)

    def settings(self):
        try:
            return json.load(open(os.path.join(self.state, "panel-settings.json")))
        except (OSError, ValueError):
            return {}

    def nodes(self):
        return json.load(open(os.path.join(self.state, "nodes.json")))

    def roster(self):
        return json.load(open(os.path.join(self.state, "users.json")))

    def events(self):
        return self.admin("/api/events?limit=500")[1].get("data") or []

    def secret(self):
        return open(os.path.join(self.state, "session.key"), "rb").read().strip()

    def code(self):
        st, o = self.admin("/api/integrations/app-code", {})
        assert st == 200, (st, o)
        return o["data"]["code"], o["data"]["expires"]

    def pair(self, install, label="Pixel 8", code=None):
        return self.app("POST", "pair", {"code": code or self.code()[0], "install": install, "label": label})

    def sync(self, tok, **snap):
        base = {"hostname": "box", "generated_at": int(time.time()), "noded_version": "t", "kind": "bare", "interfaces": {},
                "turn_manage": True, "csqtt_lines": ["2.1", "2.5"], "node_ips": ["203.0.113.9"]}
        st, o = self.req("POST", "/api/node/sync", {"snapshot": {**base, **snap}}, token=tok, cookie=False)
        assert st == 200, (st, o)
        return o


def sign(secret, nonce, exp, key=None):
    """A code as the panel and the tool sign one — written out here, so the panel's reading is held to the scheme and not to
    its own writer. (The tool itself is run for real below.)"""
    payload = (nonce + "|" + str(exp)).encode()
    k = key if key is not None else hmac.new(secret, b"swg-app-code-v1", hashlib.sha256).digest()
    t = b64u(payload) + "." + b64u(hmac.new(k, payload, hashlib.sha256).digest())
    return "swga1_" + b64u(json.dumps({"u": "", "k": "", "t": t}, separators=(",", ":")).encode())


def raw(port, path, body):
    """A POST whose body is the bytes given (P.req sends JSON): (status, the answer) — or (0, the error) when the panel
    dropped the connection instead of answering."""
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
    try:
        c.request("POST", path, body=body, headers={"Content-Type": "application/json"})
        r = c.getresponse()
        out = r.read()
        try:
            return r.status, json.loads(out or b"{}")
        except ValueError:
            return r.status, {"raw": out[:200].decode("utf-8", "replace")}
    except (OSError, http.client.HTTPException) as e:
        return 0, {"error": repr(e)}
    finally:
        c.close()


def tool(state):
    return subprocess.run([sys.executable, PATHS["TOOL"]], env={**ENV, "SWG_PANEL_STATE": state}, capture_output=True, text=True, timeout=30)


INST = "install-0000000000000001"
INST2 = "install-0000000000000002"
P = None
try:
    P = Panel("main")
    now = int(time.time())
    st_t, o_t = P.admin("/api/integrations/token", {"label": "grafana"})      # a read-only token: the External API is on here throughout
    RO = (o_t.get("data") or {}).get("token") or ""

    # ── [1] pairing ──────────────────────────────────────────────────────────────────────────────────────────
    print("[1] pairing: one code, signed by the panel's own key")
    code, exp = P.code()
    check("[1] an admin's code: swga1_…, 15 minutes, and nothing is stored for a code that is only shown",
          code.startswith("swga1_") and 880 <= exp - now <= 905 and "app_spent" not in (P.settings().get("api") or {})
          and "apps" not in (P.settings().get("api") or {}), (code[:20], exp - now, P.settings().get("api")))
    env = json.loads(base64.urlsafe_b64decode(code[6:] + "=" * (-len(code[6:]) % 4)))
    check("[1] …it carries the address nodes dial and the served certificate's hash (none: this panel serves no TLS) beside the signed part",
          sorted(env) == ["k", "t", "u"] and env["k"] == "" and "." in env["t"], env)
    st, o = P.pair(INST, code=code)
    TOK = (o.get("data") or {}).get("token") or ""
    check("[1] the exchange answers a token (swgat_ + 48 hex) and the panel's version", st == 200 and re.match(r"^swgat_[0-9a-f]{48}$", TOK)
          and (o.get("panel") or {}).get("version"), (st, o))
    rec = ((P.settings().get("api") or {}).get("apps") or [{}])[0]
    check("[1] the record: id, label, install, hash, created, made — the token itself is kept nowhere",
          sorted(rec) == ["created", "hash", "id", "install", "label", "made"] and rec["hash"] == hashlib.sha256(("swg-app\x00" + TOK).encode()).hexdigest()
          and TOK not in json.dumps(P.settings()), rec)
    st, o = P.pair(INST2, code=code)
    check("[1] a code is exchanged once: again → 409 code_used", st == 409 and o.get("code") == "code_used" and (o.get("panel") or {}).get("version")
          and len((P.settings().get("api") or {}).get("apps") or []) == 1, (st, o))
    st, o = P.pair(INST2, code=code[:-3] + ("AAA" if not code.endswith("AAA") else "BBB"))
    check("[1] a code that was changed → 401 code_invalid", st == 401 and o.get("code") == "code_invalid", (st, o))
    sec = P.secret()
    st, o = P.pair(INST2, code=sign(sec, os.urandom(16).hex(), now + 600))
    TOK_B = (o.get("data") or {}).get("token") or ""
    check("[1] (control) a code signed here with the panel's scheme is accepted", st == 200 and TOK_B.startswith("swgat_"), (st, o))
    st, o = P.pair(INST2, code=sign(sec, os.urandom(16).hex(), now - 5))
    check("[1] after its time → 410 code_expired", st == 410 and o.get("code") == "code_expired", (st, o))
    st, o = P.pair(INST2, code=sign(sec, os.urandom(16).hex(), now + 3600))
    check("[1] an expiry further than 15 minutes → 401 code_invalid, whoever signed it", st == 401 and o.get("code") == "code_invalid", (st, o))
    st, o = P.pair(INST2, code=sign(b"another panel's key", os.urandom(16).hex(), now + 600))
    check("[1] signed with another key → 401 code_invalid", st == 401 and o.get("code") == "code_invalid", (st, o))
    # a cookie is `user|expiry` under the session secret itself; a code is `nonce|expiry` under a key DERIVED from it
    cookie_val = P.cookie.split("=", 1)[1]
    as_code = "swga1_" + b64u(json.dumps({"u": "", "k": "", "t": cookie_val}).encode())
    forged = sign(sec, os.urandom(16).hex(), now + 600, key=sec)          # a "code" signed as a cookie is: with the secret itself
    code2, _e = P.code()
    t2 = json.loads(base64.urlsafe_b64decode(code2[6:] + "=" * (-len(code2[6:]) % 4)))["t"]
    r1, r2, r3 = P.pair(INST2, code=as_code), P.pair(INST2, code=forged), P.req("GET", "/api/state", raw_cookie="swgsess=" + t2)
    check("[1] a cookie is not a code, and a code is not a cookie", r1[0] == 401 and r1[1].get("code") == "code_invalid" and r2[0] == 401 and r3[0] == 401,
          (r1, r2, r3[0]))
    for bad_inst in ("short", "has space 0000000000", "x" * 65, 12345678901234567, None):
        st, o = P.pair(bad_inst, code=sign(sec, os.urandom(16).hex(), now + 600))
        if not (st == 400 and o.get("code") == "invalid" and o.get("field") == "install"):
            break
    else:
        st = 0
    check("[1] an install id of another shape → 400 invalid, field install (and the code is not spent by it)", st == 0, (bad_inst, st, o))
    tc = tool(P.state)
    st, o = P.pair("install-tool-000000000001", code=tc.stdout.strip(), label="root's phone")
    TOK_T = (o.get("data") or {}).get("token") or ""
    check("[1] a code root's tool signs is exchanged for a token", tc.returncode == 0 and tc.stdout.startswith("swga1_") and st == 200 and TOK_T.startswith("swgat_"),
          (tc.returncode, tc.stdout[:60], tc.stderr[:200], st, o))
    before = [dict(r) for r in P.settings()["api"]["apps"]]
    time.sleep(1.1)                                     # `created` is in seconds: the second pairing must be in a later one
    st, o = P.pair(INST, label="Pixel 8 Pro")
    TOK2 = (o.get("data") or {}).get("token") or ""
    after = P.settings()["api"]["apps"]
    check("[1] the same phone again: one record, the same id, the old token dead",
          st == 200 and len(after) == len(before) and [r["id"] for r in after] == [r["id"] for r in before]
          and after[0]["label"] == "Pixel 8 Pro" and after[0]["made"] == before[0]["made"]
          and P.app("GET", "nodes/x", token=TOK)[0] == 401 and P.app("GET", "nodes/x", token=TOK2)[0] == 404, (st, [r["id"] for r in after], after[0]))
    check("[1] …and that pairing's own time: the code sheet sees it as new, Settings lists when it was",
          after[0]["created"] > before[0]["created"] and after[1:] == before[1:], (before[0]["created"], after[0]["created"]))
    TOK = TOK2
    spent = P.settings()["api"].get("app_spent") or []
    check("[1] the spent list holds only the codes exchanged, each with its expiry", len(spent) == 4 and all(isinstance(x, list) and len(x) == 2 and x[1] > now for x in spent), spent)

    # ── [2] the six calls ────────────────────────────────────────────────────────────────────────────────────
    print("\n[2] the six calls")
    VPS = "vps-000000000001"
    st, o = P.app("POST", "nodes", {"name": "box1", "vps": VPS, "endpoint_host": "203.0.113.9"}, TOK)
    n1 = o.get("data") or {}
    check("[2] POST nodes: a node's record — id, name, token and the channel the panel follows", st == 200 and sorted(n1) == ["id", "name", "ref", "token"]
          and n1["name"] == "box1" and n1["ref"] == "main" and n1["id"] in P.nodes() and P.nodes()[n1["id"]].get("endpoint_host") == "203.0.113.9", (st, o))
    NID = n1.get("id") or ""
    st, o = P.app("POST", "nodes", {"name": "box1", "vps": VPS}, TOK)
    n1b = o.get("data") or {}
    check("[2] POST nodes again while no node has synced: the same record, a fresh token",
          st == 200 and n1b.get("id") == NID and n1b.get("token") and n1b["token"] != n1["token"] and len(P.nodes()) == 1
          and P.nodes()[NID].get("endpoint_host") == "203.0.113.9", (st, o, len(P.nodes())))
    st, o = P.app("POST", "nodes", {"name": "box1b", "vps": VPS, "endpoint_host": "203.0.113.19"}, TOK)
    rec_c = P.nodes().get(NID) or {}
    st2, o2 = P.app("POST", "nodes", {"name": "box1", "vps": VPS, "endpoint_host": "203.0.113.9"}, TOK)
    check("[2] …and the retry's values win: its name and endpoint_host, on the same record",
          st == 200 and (o.get("data") or {}).get("name") == "box1b" and (rec_c.get("name"), rec_c.get("endpoint_host")) == ("box1b", "203.0.113.19")
          and st2 == 200 and (o2.get("data") or {}).get("id") == NID and (P.nodes()[NID].get("name"), P.nodes()[NID].get("endpoint_host")) == ("box1", "203.0.113.9")
          and len(P.nodes()) == 1, (st, o, rec_c.get("name"), rec_c.get("endpoint_host"), st2, o2))
    NTOK = (o2.get("data") or {}).get("token") or ""
    for body, field in (({"name": "box1", "vps": "short"}, "vps"), ({"name": "no spaces", "vps": "vps-000000000009"}, "name"),
                        ({"name": "b", "vps": "vps-000000000009", "endpoint_host": "not a host!"}, "endpoint_host")):
        st, o = P.app("POST", "nodes", body, TOK)
        if not (st == 400 and o.get("code") == "invalid" and o.get("field") == field):
            break
    else:
        st = 0
    check("[2] POST nodes: a wrong vps, name or endpoint_host → 400 invalid with its field, and no record", st == 0 and len(P.nodes()) == 1, (body, st, o))
    st, o = P.app("GET", "nodes/" + NID, token=TOK)
    v = o.get("data") or {}
    check("[2] a node never synced: not online, not synced, no lines and no `why`", st == 200 and v.get("online") is False and v.get("synced") is False
          and v.get("csqtt") == {"lines": []} and v.get("servers") == [] and v.get("endpoint_host") == "203.0.113.9", (st, o))
    st, o = P.app("POST", "nodes/%s/csqtt" % NID, {"iface": "csqtt1", "host": "203.0.113.9", "port": 56002, "subnet": "10.8.0.0/24"}, TOK)
    check("[2] POST csqtt before the node's first sync: 409 node_offline, synced false", st == 409 and o.get("code") == "node_offline" and o.get("synced") is False, (st, o))
    P.sync(NTOK)
    key = hashlib.sha256(("swg-app-node\x00" + hashlib.sha256(NTOK.encode()).hexdigest()).encode()).hexdigest()
    st, o = P.app("GET", "nodes?key=" + key, token=TOK)
    v = o.get("data") or {}
    r_sha = P.app("GET", "nodes?key=" + hashlib.sha256(NTOK.encode()).hexdigest(), token=TOK)
    check("[2] a node by key: the key derived from its token, never the token's own sha256",
          st == 200 and v.get("id") == NID and r_sha[0] == 404 and P.app("GET", "nodes?key=" + "0" * 64, token=TOK)[0] == 404
          and P.app("GET", "nodes?key=%D1%8F", token=TOK)[0] == 404 and P.app("GET", "nodes", token=TOK)[0] == 404, (st, o, r_sha))
    check("[2] the node's view: id, name, kind, online, synced, endpoint_host, csqtt {lines}, servers — and nothing more",
          sorted(v) == ["csqtt", "endpoint_host", "id", "kind", "name", "online", "servers", "synced"] and v.get("kind") == "bare" and v.get("online") is True
          and v.get("synced") is True and v.get("csqtt") == {"lines": ["2.1", "2.5"]}, v)
    tok_hash = P.nodes()[NID]["token_hash"]
    st, o = P.app("POST", "nodes", {"name": "box1", "vps": VPS}, TOK)
    check("[2] POST nodes once a node has synced: 409 node_synced, its token untouched", st == 409 and o.get("code") == "node_synced"
          and P.nodes()[NID]["token_hash"] == tok_hash, (st, o))
    # the gate by name
    for snap, why in (({"turn_manage": False}, "not_managed"), ({"turn_capable": False}, "arch"), ({"csqtt_lines": ["2.1"]}, "old")):
        P.sync(NTOK, **snap)
        st, o = P.app("GET", "nodes/" + NID, token=TOK)
        st2, o2 = P.app("POST", "nodes/%s/csqtt" % NID, {"iface": "csqtt1", "host": "203.0.113.9", "port": 56002, "subnet": "10.8.0.0/24"}, TOK)
        if not ((o.get("data") or {}).get("csqtt", {}).get("why") == why and "2.5" not in o["data"]["csqtt"]["lines"]
                and st2 == 409 and o2.get("code") == "csqtt_unavailable" and o2.get("why") == why):
            break
    else:
        why = ""
    check("[2] why no csqtt 2.5 server can be made here, by name: not_managed, arch, old — in the node's view and as the refusal", why == "", (why, o, o2))
    P.admin("/api/panel/settings", {"turn_enabled": False}); P.sync(NTOK)
    st, o = P.app("GET", "nodes/" + NID, token=TOK)
    P.admin("/api/panel/settings", {"turn_enabled": True})
    check("[2] …and `off`: the panel's own turn switch", (o.get("data") or {}).get("csqtt") == {"lines": [], "why": "off"}, o)
    P.sync(NTOK)
    st, o = P.app("GET", "nodes/%s/csqtt/defaults" % NID, token=TOK)
    dft = o.get("data") or {}
    check("[2] defaults: csqtt1, the node's endpoint, 56002, 10.8.0.0/24, line 2.5 at its current build",
          st == 200 and dft == {"iface": "csqtt1", "host": "203.0.113.9", "port": 56002, "subnet": "10.8.0.0/24", "line": "2.5", "build": dft.get("build")}
          and re.match(r"^2\.5\.\d", dft.get("build") or ""), (st, o))
    body = {"iface": dft.get("iface"), "host": dft.get("host"), "port": dft.get("port"), "subnet": dft.get("subnet")}
    for bad, field in ((dict(body, iface="bad name!"), "iface"), (dict(body, iface=""), "iface"), (dict(body, host="not a host!"), "host"), (dict(body, host=""), "host"),
                       (dict(body, port=0), "port"), (dict(body, port=70000), "port"), (dict(body, port=25000), "port"),
                       (dict(body, subnet="10.8.0.0/16"), "subnet"), (dict(body, subnet="999.8.0.0/24"), "subnet"), (dict(body, subnet="nope"), "subnet")):
        st, o = P.app("POST", "nodes/%s/csqtt" % NID, bad, TOK)
        if not (st == 400 and o.get("code") == "invalid" and o.get("field") == field):
            break
    else:
        st = 0
    check("[2] POST csqtt: a wrong name, host, port (out of range, the torrent pool) or subnet → 400 invalid with its field, and no server",
          st == 0 and not P.nodes()[NID].get("csqtt"), (bad, st, o))
    st, o = P.app("POST", "nodes/%s/csqtt" % NID, dict(body, port=56003), TOK)
    check("[2] …a port whose holder is a phrase (RAW-IP's reserved one): that phrase in the sentence, never a Python dict",
          st == 400 and o.get("field") == "port" and o.get("error") == "port 56003 is already used by RAW-IP (reserved) on this node", (st, o))
    ev0 = len(P.events())
    st, o = P.app("POST", "nodes/%s/csqtt" % NID, body, TOK)
    srv = (P.nodes()[NID].get("csqtt") or {}).get("csqtt1") or {}
    check("[2] POST csqtt: the server, starting", st == 200 and o.get("data") == {"iface": "csqtt1", "port": 56002, "line": "2.5", "build": "", "title": "", "state": "starting"}, (st, o))
    check("[2] the server is the create sheet's: line 2.5, the default filters, direct routing, 500 passwords",
          srv.get("line") == "2.5" and srv.get("listen") == "203.0.113.9:56002" and srv.get("tun_addr") == "10.8.0.1/24" and srv.get("fork") == "csqtt"
          and srv.get("max_passwords") == 500 and srv.get("egress_mode") == "direct" and isinstance(srv.get("block"), list) and len(srv["block"]) >= 1, srv)
    snap_before = json.dumps(P.nodes(), sort_keys=True)
    st, o = P.app("POST", "nodes/%s/csqtt" % NID, body, TOK)
    check("[2] POST csqtt again: the same answer, one record, ONE event", st == 200 and (o.get("data") or {}).get("iface") == "csqtt1"
          and json.dumps(P.nodes(), sort_keys=True) == snap_before and len(P.events()) == ev0 + 1, (st, o, len(P.events()) - ev0))
    st, o = P.app("POST", "nodes/%s/csqtt" % NID, dict(body, title="Another"), TOK)
    check("[2] …and again with a title: the server keeps its own", st == 200 and (o.get("data") or {}).get("title") == ""
          and json.dumps(P.nodes(), sort_keys=True) == snap_before, (st, o))
    st, o = P.app("POST", "nodes/%s/csqtt" % NID, dict(body, port=56010), TOK)
    check("[2] POST csqtt with other values: 409 exists, the record as it was", st == 409 and o.get("code") == "exists"
          and json.dumps(P.nodes(), sort_keys=True) == snap_before, (st, o))
    st, o = P.app("POST", "nodes/%s/csqtt" % NID, {"iface": "csqtt2", "host": "203.0.113.9", "port": 56002, "subnet": "10.9.0.0/24"}, TOK)
    st2, o2 = P.app("POST", "nodes/%s/csqtt" % NID, {"iface": "csqtt2", "host": "203.0.113.9", "port": 56004, "subnet": "10.8.0.0/24"}, TOK)
    check("[2] …and a port or a subnet another server holds → 400 invalid, port / subnet", st == 400 and o.get("field") == "port" and st2 == 400 and o2.get("field") == "subnet",
          (st, o, st2, o2))
    # the server's state, as the node reports it
    row = {"iface": "csqtt1", "service": "s", "active": "active", "listen": "203.0.113.9:56002", "tun_addr": "10.8.0.1/24", "kind": "csqtt", "fork": "csqtt",
           "version": "2.5.3", "line": "2.5", "stopped": False}
    states = []
    for snap in ({"csqtt": [row]}, {"csqtt": [dict(row, active="activating")]}, {"csqtt": [row], "cmd_errors": {"csqtt1": "the binary could not be fetched"}},
                 {"csqtt": [dict(row, line="2.1", line_failed={"line": "2.5", "ver": "2.5.3", "why": "no such build"})]}):
        P.sync(NTOK, **snap)
        s1 = ((P.app("GET", "nodes/" + NID, token=TOK)[1].get("data") or {}).get("servers") or [{}])[0]
        states.append((s1.get("state"), s1.get("build"), s1.get("reason")))
    check("[2] a server's state: running (active on the line asked), starting, failed with the node's sentence (its error, or the line's)",
          states == [("running", "2.5.3", None), ("starting", "2.5.3", None), ("failed", "2.5.3", "the binary could not be fetched"), ("failed", "2.5.3", "no such build")], states)
    P.sync(NTOK, csqtt=[row])
    st, o = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "Pixel 8", "hashes": ["AbCdEfGhIjKlMnOp12345", "https://vk.ru/call/join/ZyXwVuTsRqPoNmLk98765"]}, TOK)
    dev = o.get("data") or {}
    ros = P.roster()
    check("[2] the device: host, port, line, password, and its VK hashes — the phone's, as its csqtt:// link carries them (card calls, "
          "1.8.13: back after item 28; MCRF refuses a link without)",
          st == 200 and sorted(dev) == ["hashes", "host", "line", "password", "port"] and dev["host"] == "203.0.113.9" and dev["port"] == 56002 and dev["line"] == "2.5"
          and len(dev["password"]) >= 12 and dev["hashes"] == ["AbCdEfGhIjKlMnOp12345", "ZyXwVuTsRqPoNmLk98765"], (st, o))
    check("[2] …while the phone's own hashes go to the user made for it (W6)",
          [l.rsplit("/", 1)[-1] for l in (list(ros["users"].values())[0].get("vk_links") or [])][-2:] == ["AbCdEfGhIjKlMnOp12345", "ZyXwVuTsRqPoNmLk98765"],
          list(ros["users"].values())[0].get("vk_links"))
    check("[2] …one user named as the phone, one device on that server, through the door the screens use (its password is the roster's)",
          len(ros["users"]) == 1 and len(ros["peers"]) == 1 and list(ros["users"].values())[0]["name"] == "Pixel 8"
          and list(ros["peers"].values())[0].get("csqtt_password") == dev.get("password")
          and [(t["node"], t["iface"], t.get("type")) for t in list(ros["peers"].values())[0]["targets"]] == [(NID, "csqtt1", "csqtt")], ros)
    ros_before = json.dumps(P.roster(), sort_keys=True)
    st, o = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "another name"}, TOK)
    check("[2] device again: the same device, no write", st == 200 and o.get("data") == dev and json.dumps(P.roster(), sort_keys=True) == ros_before, (st, o))
    # card calls (1.8.13): on a csqtt 2.6 server the answer also carries what our app's link carries — the server's way, its own VK
    # Teams links and Dion room first (then the user's), its provider — read from the store the node reports
    T1, DR = "https://calls.myteam.mail.ru/join/SrvTeamsLink0123456", "https://dion.vc/event/srv-room"
    P.sync(NTOK, csqtt=[dict(row, version="2.6.0", store={"vk_calls": "hashes", "teams_links": [T1], "dion_room": DR, "prov": "dion"})], csqtt_gives=1)
    st, o = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "x"}, TOK)
    d26 = o.get("data") or {}
    check("[2] …on a csqtt 2.6 server: + the server's way, its VK Teams link and Dion room, its provider (card calls)",
          st == 200 and d26.get("calls") == "hashes" and d26.get("teams") == [T1] and d26.get("dion") == [DR] and d26.get("prov") == "dion"
          and d26.get("hashes") == dev["hashes"], (st, o))
    P.sync(NTOK, csqtt=[dict(row, version="2.6.0", store={"vk_calls": "server", "teams_links": [T1], "dion_room": DR, "prov": "dion"})], csqtt_gives=1)
    st, o = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "x"}, TOK)
    dS = o.get("data") or {}
    check("[2] …and once the server runs «С сервера»: its old Teams link and room are left out, and its provider (the fork's "
          "link_calls — what the link carries)", st == 200 and dS.get("calls") == "server" and "teams" not in dS and "dion" not in dS
          and "prov" not in dS, (st, o))
    st, o = P.app("POST", "nodes/%s/csqtt/csqtt1/account" % NID, {"kind": "vk", "cookies": "remixsid=abc; p=def"}, TOK)
    st2, o2 = P.app("POST", "nodes/%s/csqtt/csqtt1/account" % NID, {"kind": "dion", "cookies": "vc-access-token=a"}, TOK)
    check("[2] …and the phone hands the SERVER its VK / Dion sign-in (card calls, «Перенести»): taken to relay; a Dion paste "
          "without its refresh cookie refused", st == 200 and (o.get("data") or {}).get("pending") == "vk"
          and st2 == 400 and o2.get("code") == "invalid" and o2.get("field") == "cookies", (st, o, st2, o2))
    P.sync(NTOK, csqtt=[row])
    st, o = P.app("POST", "nodes/%s/csqtt/csqtt1/account" % NID, {"kind": "vk", "cookies": "remixsid=abc; p=def"}, TOK)
    check("[2] …a server on a build before 2.6 cannot take one: 409 needs_26", st == 409 and o.get("code") == "needs_26", (st, o))
    # a listen in brackets, as an adopt or a custom host keeps one
    P.sync(NTOK, csqtt=[dict(row, listen="[2001:db8::1]:56002")])
    v6 = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "x"}, TOK)
    P.sync(NTOK, csqtt=[dict(row, listen="[::]:56002")])
    any6 = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "x"}, TOK)
    P.sync(NTOK, csqtt=[row], csqtt_lines=True)         # a field the snapshot's shape holds to no type
    tl = P.app("GET", "nodes/" + NID, token=TOK)
    P.sync(NTOK, csqtt=[row])
    check("[2] a listen in brackets: its IPv6 address whole, and `[::]` as every address (the node's endpoint)",
          (v6[1].get("data") or {}).get("host") == "2001:db8::1" and (v6[1].get("data") or {}).get("port") == 56002
          and (any6[1].get("data") or {}).get("host") == "203.0.113.9", (v6, any6))
    keep_n = open(os.path.join(P.state, "nodes.json")).read()
    nd = json.loads(keep_n)
    nd[NID]["csqtt"]["csqtt1"]["listen"] = "203.0.113.9:\u00b2"
    json.dump(nd, open(os.path.join(P.state, "nodes.json"), "w"))
    odd_view = P.app("GET", "nodes/" + NID, token=TOK)
    open(os.path.join(P.state, "nodes.json"), "w").write(keep_n)
    odd = [P.app("POST", "nodes/%s/csqtt" % NID, dict(body, iface="csqtt5", port="\u00b2"), TOK), P.app("POST", "nodes/%s/csqtt" % NID, dict(body, iface="csqtt5", port="9" * 5000), TOK),
           P.app("POST", "nodes/%s/csqtt" % NID, dict(body, iface="csqtt5", host="\u212aelvin.example.com"), TOK),
           P.app("POST", "nodes", {"name": "k", "vps": "vps-00000000000k", "endpoint_host": "\u212aelvin.example.com"}, TOK),
           P.app("POST", "nodes", {"name": "k", "vps": VPS + "\n"}, TOK), P.pair(INST + "\n", code=sign(sec, os.urandom(16).hex(), now + 600))]
    check("[2] odd inputs are refused by their field, never a 500: a digit int() does not take, 5000 digits, a non-ASCII host, an id with a newline",
          [(q[0], q[1].get("field")) for q in odd] == [(400, "port"), (400, "port"), (400, "host"), (400, "endpoint_host"), (400, "vps"), (400, "install")]
          and odd_view[0] == 200 and tl[0] == 200 and (tl[1].get("data") or {}).get("csqtt") == {"lines": [], "why": "old"} and len(P.nodes()) == 1,
          ([(q[0], q[1].get("field"), q[1].get("error")) for q in odd], odd_view[0], tl))
    for bad, field in (({"label": ""}, "label"), ({"label": "x", "hashes": "one"}, "hashes"), ({"label": "x", "hashes": ["a b"]}, "hashes"),
                       ({"label": "x", "hashes": ["h%d-0123456789abcdef" % i for i in range(7)]}, "hashes")):
        st, o = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, bad, TOK_B)
        if not (st == 400 and o.get("code") == "invalid" and o.get("field") == field):
            break
    else:
        st = 0
    check("[2] the device: no label, or hashes that are not up to 6 VK links → 400 invalid with its field, and nothing made",
          st == 0 and json.dumps(P.roster(), sort_keys=True) == ros_before, (bad, st, o))
    r404 = [P.app("POST", "nodes/%s/csqtt/nope/device" % NID, {"label": "x"}, TOK), P.app("POST", "nodes/nope/csqtt/csqtt1/device", {"label": "x"}, TOK),
            P.app("GET", "nodes/nope", token=TOK), P.app("GET", "nodes/nope/csqtt/defaults", token=TOK), P.app("POST", "nodes/nope/csqtt", body, TOK),
            P.app("GET", "nope", token=TOK), P.app("POST", "nodes/%s/csqtt/csqtt1/device/x" % NID, {}, TOK)]
    check("[2] an unknown node, server or route → 404 not_found, each with the panel's version", all(s == 404 and o.get("code") == "not_found" and o.get("panel") for s, o in r404), r404)
    # a full server leaves no user behind. Its pool is its line's (2.5: 248 addresses): filled in the roster file, then put back
    rpath = os.path.join(P.state, "users.json")
    keep = open(rpath).read()
    full = json.loads(keep)
    for i in range(247):
        full["peers"]["fill%03d" % i] = {"id": "fill%03d" % i, "user_id": None, "title": "", "pubkey": "", "psk": "", "overrides": {}, "created_at": now,
                                         "modified_at": now, "csqtt_password": "pw%03d-0123456789" % i, "targets": [{"node": NID, "iface": "csqtt1", "type": "csqtt", "ip": ""}]}
    json.dump(full, open(rpath, "w"))
    st, o = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "second phone"}, TOK_B)
    left = P.roster()
    open(rpath, "w").write(keep)
    check("[2] a full server: 409 server_full, and no user is left behind", st == 409 and o.get("code") == "server_full"
          and len(left["users"]) == 1 and len(left["peers"]) == 248, (st, o, len(left["users"]), len(left["peers"])))
    # delete
    st, o = P.app("POST", "nodes", {"name": "box2", "vps": "vps-000000000002"}, TOK)
    NID2 = (o.get("data") or {}).get("id") or ""
    st_a, o_a = P.admin("/api/nodes/create", {"name": "admins"})
    NID_ADM = (o_a.get("data") or {}).get("id") or ""
    rr = [P.app("POST", "nodes/%s/delete" % NID_ADM, {}, TOK), P.app("POST", "nodes/%s/delete" % NID2, {}, TOK_B), P.app("POST", "nodes/%s/delete" % NID, {}, TOK),
          P.app("POST", "nodes/nope/delete", {}, TOK)]
    check("[2] delete: not a node another app (or the admin) added, not one that has synced",
          [(s, o.get("code")) for s, o in rr] == [(403, "not_yours"), (403, "not_yours"), (409, "node_synced"), (403, "not_yours")]
          and {NID, NID2, NID_ADM} <= set(P.nodes()), [(s, o.get("code")) for s, o in rr])
    st, o = P.app("POST", "nodes/%s/delete" % NID2, {}, TOK)
    st2, o2 = P.app("POST", "nodes/%s/delete" % NID2, {}, TOK)
    made = P.settings()["api"]["apps"][0]["made"]
    check("[2] delete: a record this app made, never synced — gone from the panel and from what the app made; again: still 200… then not its own",
          st == 200 and NID2 not in P.nodes() and "vps-000000000002" not in made["nodes"] and (st2, o2.get("code")) == (403, "not_yours"), (st, o, st2, o2, made))
    P.admin("/api/nodes/delete", {"id": NID_ADM})

    # ── [3] the panel changed between two calls ──────────────────────────────────────────────────────────────
    print("\n[3] the panel changed between two calls")
    pid = list(P.roster()["peers"])[0]
    uid = P.roster()["peers"][pid]["user_id"]
    st_u, o_u = P.admin("/api/users/create", {"name": "the family"})
    UID2 = (o_u.get("data") or {}).get("id") or ""
    P.admin("/api/peers/update", {"peer_id": pid, "user_id": UID2})
    users_then = sorted(P.roster()["users"])
    st, o = P.app("POST", "nodes/%s/csqtt" % NID, {"iface": "csqtt2", "host": "203.0.113.9", "port": 56004, "subnet": "10.9.0.0/24"}, TOK)
    links_then = (P.roster()["users"].get(UID2) or {}).get("vk_links")
    st2, o2 = P.app("POST", "nodes/%s/csqtt/csqtt2/device" % NID, {"label": "Pixel 8", "hashes": ["SecondServerHash0123456"]}, TOK)
    ros = P.roster()
    new_pid = P.settings()["api"]["apps"][0]["made"]["peers"].get(NID + "/csqtt2")
    check("[3] a device moved to another user, then a second server: the new device follows it",
          st == 200 and st2 == 200 and new_pid in ros["peers"] and ros["peers"][new_pid]["user_id"] == UID2 and sorted(ros["users"]) == users_then
          and UID2 != uid, (st, o, st2, o2, sorted(ros["users"]), users_then))
    check("[3] …and the phone's own links go to a user made for it only: the user it already has keeps its links",
          (ros["users"].get(UID2) or {}).get("vk_links") == links_then
          and "SecondServerHash0123456" not in (o2.get("data") or {}).get("hashes", []), ((ros["users"].get(UID2) or {}).get("vk_links"), (o2.get("data") or {}).get("hashes")))
    P.admin("/api/peers/unassign", {"peer_id": pid}); P.admin("/api/peers/delete", {"peer_id": pid})
    st, o = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "Pixel 8"}, TOK)
    made = P.settings()["api"]["apps"][0]["made"]
    check("[3] a device removed in the panel: the next call makes it again — a new password, and what the app made names the new one only",
          st == 200 and pid not in P.roster()["peers"] and (o.get("data") or {}).get("password") not in ("", dev.get("password"))
          and made["peers"].get(NID + "/csqtt1") in P.roster()["peers"] and pid not in made["peers"].values(), (st, o, made))
    st, o = P.app("POST", "nodes", {"name": "box3", "vps": "vps-000000000003"}, TOK)
    NID3 = (o.get("data") or {}).get("id") or ""
    P.admin("/api/nodes/delete", {"id": NID3})
    st, o = P.app("POST", "nodes", {"name": "box3", "vps": "vps-000000000003"}, TOK)
    NID3b = (o.get("data") or {}).get("id") or ""
    check("[3] a node's record removed in the panel: the same vps again is a new record", st == 200 and NID3b and NID3b != NID3 and NID3b in P.nodes()
          and P.settings()["api"]["apps"][0]["made"]["nodes"].get("vps-000000000003") == NID3b, (st, o, NID3))
    P.app("POST", "nodes/%s/delete" % NID3b, {}, TOK)
    # a failover node is read-only: the doors refuse, and the device's refusal comes BEFORE its user is made
    keep_nodes = open(os.path.join(P.state, "nodes.json")).read()
    nd = json.loads(keep_nodes)
    nd["mirror01"] = {"id": "mirror01", "name": "mirror", "links": {}, "ifaces": {}, "endpoint_host": "203.0.113.10", "failover_of": NID, "kind": "bare",
                      "csqtt": {"csqtt9": {"iface": "csqtt9", "listen": "203.0.113.10:56030", "tun_addr": "10.30.0.1/24", "line": "2.5"}}}
    json.dump(nd, open(os.path.join(P.state, "nodes.json"), "w"))
    users_then = sorted(P.roster()["users"])
    f1 = P.app("POST", "nodes/mirror01/csqtt/csqtt9/device", {"label": "a phone on the mirror"}, TOK_B)
    f2 = P.app("GET", "nodes/mirror01", token=TOK)
    users_now = sorted(P.roster()["users"])
    open(os.path.join(P.state, "nodes.json"), "w").write(keep_nodes)
    check("[3] a failover node: its view says whose mirror it is, a device there is refused as the door refuses it — and no user is left behind",
          f1[0] == 409 and f1[1].get("code") == "failover_read_only" and users_now == users_then and (f2[1].get("data") or {}).get("failover_of") == NID,
          (f1, users_now, users_then, (f2[1].get("data") or {}).get("failover_of")))
    # a server named as a mesh link (the device door's `system_iface`): refused before the user is made
    nd = json.loads(keep_nodes)
    nd[NID].setdefault("csqtt", {})["csqtt8"] = {"iface": "csqtt8", "listen": "203.0.113.9:56040", "tun_addr": "10.31.0.1/24", "line": "2.5"}
    nd[NID].setdefault("ifaces", {})["csqtt8"] = {"system": True}
    json.dump(nd, open(os.path.join(P.state, "nodes.json"), "w"))
    s1 = P.app("POST", "nodes/%s/csqtt/csqtt8/device" % NID, {"label": "a phone on a mesh link"}, TOK_B)
    users_now = sorted(P.roster()["users"])
    open(os.path.join(P.state, "nodes.json"), "w").write(keep_nodes)
    check("[3] a server named as a mesh link: 400 system_iface, as the device door says it — and no user is left behind",
          s1[0] == 400 and s1[1].get("code") == "system_iface" and users_now == users_then, (s1, users_now, users_then))
    # a door that refuses AFTER the phone's user was made: every retry finds that user, never a second one. ⚠️ PLANTED: no
    # shipped door does any more — its last one was the users door re-checking a link an older build's pool held, and since
    # 1.8.12 such a link is dead, never handed out (a csqtt device is keyless: no address to run out of; the device's own
    # pre-checks come before the user). The retry's rule stays for a request cut off between the user and its device. So the
    # panel is restarted from a copy whose /api/peers/create refuses this one label, and from the real one after.
    _real = PATHS["PANEL"]
    _src = open(_real, encoding="utf-8").read()
    _door = '    if method == "POST" and path == "/api/peers/create":\n'
    assert _src.count(_door) == 1, "the peers door's line moved — this check would plant nothing"
    _planted = os.path.join(P.d, "swg-panel-server.refusing")
    open(_planted, "w", encoding="utf-8").write(_src.replace(_door, _door + '        if body.get("title") == "pool phone":\n'
                                                              '            return 400, {"ok": False, "error": "planted refusal", "code": "planted"}\n'))
    P.stop(); PATHS["PANEL"] = _planted; P.start()
    b1 = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "pool phone", "hashes": ["AbCdEfGhIjKlMnOp12345"]}, TOK_B)
    b2 = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "pool phone", "hashes": ["AbCdEfGhIjKlMnOp12345"]}, TOK_B)
    users_mid = sorted(P.roster()["users"])
    P.stop(); PATHS["PANEL"] = _real; P.start()
    b3 = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "pool phone"}, TOK_B)
    ros = P.roster()
    b_pid = [a for a in P.settings()["api"]["apps"] if a["install"] == INST2][0]["made"]["peers"].get(NID + "/csqtt1")
    new_u = sorted(set(users_mid) - set(users_then))
    check("[3] a door that refuses after the phone's user was made: each retry finds that user, never a second one",
          b1[0] == 400 and (b1[1] or {}).get("code") == "planted" and b2[0] == 400 and len(new_u) == 1 and b3[0] == 200
          and sorted(ros["users"]) == users_mid and (ros["peers"].get(b_pid) or {}).get("user_id") == new_u[0],
          (b1, b2, b3, new_u, len(ros["users"]) - len(users_then)))
    # a panel that holds no report of the node (a start with its stats mirror gone): node_offline, never "too old"
    P.stop()
    for f in os.listdir(P.stats):
        os.remove(os.path.join(P.stats, f))
    ps_path = os.path.join(P.state, "panel-settings.json")          # a spent code past its time, as a pair and a revoke inside 15 minutes leave one
    ps_now = json.load(open(ps_path))
    ps_now["api"]["app_spent"] = (ps_now["api"].get("app_spent") or []) + [["e" * 32, now - 60]]
    json.dump(ps_now, open(ps_path, "w"))
    P.start()
    st, o = P.app("POST", "nodes/%s/csqtt" % NID, {"iface": "csqtt3", "host": "203.0.113.9", "port": 56006, "subnet": "10.10.0.0/24"}, TOK)
    st2, o2 = P.app("GET", "nodes/" + NID, token=TOK)
    check("[3] a panel that holds no report of the node: 409 node_offline with `synced`, never csqtt_unavailable",
          st == 409 and o.get("code") == "node_offline" and o.get("synced") is True and (o2.get("data") or {}).get("csqtt") == {"lines": []}
          and (o2.get("data") or {}).get("synced") is True and (o2.get("data") or {}).get("online") is False, (st, o, o2))
    check("[3] …and a restart keeps the app's access (the record is in the settings file)", st2 == 200, (st2, o2))
    P.sync(NTOK, csqtt=[row])

    # ── [4] scope ────────────────────────────────────────────────────────────────────────────────────────────
    print("\n[4] scope")
    six = [("GET", "nodes/" + NID, None), ("GET", "nodes?key=" + key, None), ("GET", "nodes/%s/csqtt/defaults" % NID, None),
           ("POST", "nodes", {"name": "x", "vps": "vps-00000000000x"}), ("POST", "nodes/%s/delete" % NID, {}), ("POST", "nodes/%s/csqtt" % NID, body),
           ("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "x"}), ("POST", "nodes/%s/csqtt/csqtt1/restart" % NID, {}), ("POST", "nodes/%s/csqtt/csqtt1/delete" % NID, {})]
    n_nodes, n_peers = len(P.nodes()), len(P.roster()["peers"])
    got = [(m, p, tok[:6] if tok else None, P.app(m, p, d, tok)[0]) for m, p, d in six for tok in (None, "swgat_" + "0" * 48, RO, "swgat_", NTOK)]
    with_cookie = [P.req(m, "/api/app/v1/" + p, d if m == "POST" else None)[0] for m, p, d in six]      # a signed-in admin's session is not an app either
    check("[4] each of the six with no token, a wrong token and a read-only token: 401", all(g[3] == 401 for g in got) and all(s == 401 for s in with_cookie)
          and (len(P.nodes()), len(P.roster()["peers"])) == (n_nodes, n_peers), ([g for g in got if g[3] != 401][:4], with_cookie))
    check("[4] (control) the read-only token does open the read-only API", P.req("GET", "/api/v1/servers", token=RO, cookie=False)[0] == 200)
    # every route the panel dispatches, read from its source: the app's token changes no answer
    routes = sorted({m for m in re.findall(r'"(/(?:api/[A-Za-z0-9_./{}-]+|healthz|metrics))"', SRC["PANEL"]) if not m.startswith("/api/app/v1")})
    door = lambda name: set(re.findall(r'"(/[^"]+)"', re.search(name + r" = frozenset\(\{(.*?)\}\)", SRC["PANEL"], re.S).group(1)))
    node_get, node_post = door("NODE_DOOR_GET") - {"/healthz"}, door("NODE_DOOR_POST")
    own = lambda p: p in node_get or p in node_post or p.startswith("/api/v1/") or p == "/metrics"     # routes with a token of their own
    diff, opened = [], []
    for path in routes:
        if own(path):
            continue
        for meth in ("GET", "POST"):
            a = P.req(meth, path, {} if meth == "POST" else None, cookie=False)
            b = P.req(meth, path, {} if meth == "POST" else None, token=TOK, cookie=False)
            if a[0] != b[0]:
                diff.append((meth, path, a[0], b[0]))
            if b[0] == 200 and path not in ("/healthz", "/api/logout"):
                opened.append((meth, path))
    check("[4] an app token opens nothing else: every dispatched route answers it as it answers nobody (%d routes, both methods)" % len(routes),
          len(routes) > 150 and "/api/state" in routes and "/api/peers/create" in routes and not diff and not opened, (len(routes), diff[:6], opened[:6]))
    theirs = [(m, p, P.req(m, p.replace("{id}", NID), {} if m == "POST" else None, token=TOK, cookie=False)[0])
              for p in routes if own(p) and p != "/api/v1/health" for m in (("GET",) if p in node_get or not p.startswith("/api/node/") else ("POST",))]
    check("[4] …nor a node's routes or the read-only API (with the External API on): 401 on each of %d" % len(theirs),
          len(theirs) >= 12 and all(s in (401, 404) for _m, _p, s in theirs) and sum(s == 401 for _m, _p, s in theirs) >= 11
          and P.req("GET", "/api/v1/servers?token=" + TOK, cookie=False)[0] == 401, theirs)
    big = P.app("POST", "pair", {"code": "x" * 20000, "install": INST, "label": "x"})
    junk = P.req("POST", "/api/app/v1/pair", None, cookie=False)
    check("[4] an app call's body over 16 KiB is refused before it is read, and an empty one is answered as an app's call",
          big[0] == 413 and big[1].get("code") == "too_large" and big[1].get("panel") and junk[0] == 400 and junk[1].get("code") == "invalid" and junk[1].get("panel"),
          (big, junk))
    deep = raw(P.port, "/api/app/v1/pair", b"[" * 16000)
    check("[4] a body nested thousands deep (under the 16 KiB) is answered 400 bad_request, never a dropped connection",
          deep[0] == 400 and deep[1].get("code") == "bad_request" and deep[1].get("panel"), deep)
    check("[4] the app's token is read from `Authorization: Bearer` only: not from a URL", P.req("GET", "/api/app/v1/nodes/%s?token=%s" % (NID, TOK), cookie=False)[0] == 401)
    P.admin("/api/integrations/token/revoke", {"id": (o_t.get("data") or {}).get("id")})
    spent = P.settings()["api"].get("app_spent") or []
    check("[5] a spent code leaves the settings at the first save after its time (a revoke keeps the live ones)",
          spent and all(x[1] >= now for x in spent) and not any(x[0] == "e" * 32 for x in spent), spent)
    P2 = Panel("fresh")
    try:
        st, o = P2.pair(INST)
        t2 = (o.get("data") or {}).get("token") or ""
        api2 = P2.settings().get("api") or {}
        check("[4] the External API off: the app still answers, and pairing did not turn it on",
              st == 200 and not api2.get("enabled") and P2.app("GET", "nodes/x", token=t2)[0] == 404
              and P2.app("POST", "nodes", {"name": "b", "vps": "vps-000000000001"}, t2)[0] == 200, (st, api2.get("enabled")))
        # a node-only door: the seven are served there (a code carries the address nodes dial), the console is not
        c3, _e3 = P2.code()
        d1 = P2.app("POST", "pair", {"code": c3, "install": INST2, "label": "by the node door"}, port=P2.nport)
        d2 = P2.app("GET", "nodes/x", token=(d1[1].get("data") or {}).get("token"), port=P2.nport)
        closed = [P2.req("GET", "/api/state", port=P2.nport)[0], P2.req("POST", "/api/integrations/app-code", {}, port=P2.nport)[0],
                  P2.req("POST", "/api/integrations/app/revoke", {"id": "x"}, port=P2.nport)[0], P2.req("GET", "/", port=P2.nport, cookie=False)[0]]
        check("[4] a node door serves the app's routes, and still closes the console and the two admin routes",
              d1[0] == 200 and d2[0] == 404 and d2[1].get("code") == "not_found" and closed == [404, 404, 404, 404]
              and P2.req("GET", "/api/node/whoami", port=P2.nport, cookie=False)[0] in (401, 403), (d1, d2, closed))
        same = []
        for pw in (PW, "wrong", None):
            for path in ("/api/node/c", "/api/login", "/api/state", "/x"):
                c = http.client.HTTPConnection("127.0.0.1", P2.nport, timeout=30)
                c.request("POST", path, body=b"{}", headers={"Authorization": "Basic " + base64.b64encode(("%s:%s" % (USER, pw)).encode()).decode()} if pw else {})
                r = c.getresponse(); same.append((r.status, r.read())); c.close()
        check("[4] a node door answers every caller the same where nothing is served, whatever login it sends", len(set(same)) == 1 and same[0][0] == 404, [x[0] for x in same])
        quiet = [P2.app("GET", "nodes/x", port=P2.nport), P2.app("GET", "nodes/x", token="swgat_" + "0" * 48, port=P2.nport), P2.app("POST", "pair", {}, port=P2.nport),
                 P2.app("POST", "pair", {"code": "swga1_x", "install": INST}, port=P2.nport), P2.app("POST", "nodes", {"name": "x", "vps": "vps-00000000000x"}, port=P2.nport),
                 raw(P2.nport, "/api/app/v1/pair", b"{" * 20000), raw(P2.nport, "/api/app/v1/pair", b"[" * 16000)]
        loud = [P2.app("GET", "nodes/x", port=P2.port), P2.app("POST", "pair", {}, port=P2.port)]
        check("[4] on a node door, a caller with no access is told nothing of the panel: no `panel` in any refusal it gets",
              [q[0] for q in quiet] == [401, 401, 400, 401, 401, 413, 400] and all(q[1].get("code") and "panel" not in q[1] for q in quiet)
              and (d1[1].get("panel") or {}).get("version") and (d2[1].get("panel") or {}).get("version") and all((q[1].get("panel") or {}).get("version") for q in loud),
              (quiet, loud, d2))
        # after the panel's key changed (a password reset rotates it): a code signed before is dead, and so is the tool's until the restart it asks for
        old_code, _e = P2.code()
        open(os.path.join(P2.state, "session.key"), "wb").write(base64.b64encode(os.urandom(48)))      # the file moved on; the panel's memory did not
        tc2 = tool(P2.state)
        r_tool = P2.pair("install-tool-000000000002", code=tc2.stdout.strip())
        P2.stop(); P2.start()
        r_old, r_new = P2.pair("install-tool-000000000003", code=old_code), P2.pair("install-tool-000000000002", code=tool(P2.state).stdout.strip())
        check("[1] after the panel's key changed: a code signed before is refused, root's code is refused until the restart, and accepted after it",
              r_tool[0] == 401 and r_tool[1].get("code") == "code_invalid" and r_old[0] == 401 and r_old[1].get("code") == "code_invalid" and r_new[0] == 200,
              (r_tool, r_old, r_new[0]))
    finally:
        P2.stop()

    # ── [5] the record ───────────────────────────────────────────────────────────────────────────────────────
    print("\n[5] the record")
    kept = P.two(("POST", "/api/app/v1/nodes", {"name": "kept", "vps": "vps-00000000kept"}, {"Authorization": "Bearer " + TOK}),
                 ("POST", "/api/users/create", {"name": "after the app, same connection"}, {"Cookie": P.cookie}))
    evs = P.events()
    by = {(e.get("verb"), e.get("name")): e.get("by") for e in evs}
    mine = [e for e in evs if e.get("by")]
    check("[5] the event log names the app on what it did, and on nothing else",
          by.get(("Enrolled node", "box1")) in ("Pixel 8", "Pixel 8 Pro") and by.get(("Set csqtt instance", "csqtt1")) == "Pixel 8 Pro"
          and any(e.get("verb") == "Created peer" and e.get("by") == "Pixel 8 Pro" for e in evs) and by.get(("Added app", "Pixel 8")) is None
          and by.get(("Created user", "the family")) is None and by.get(("Enrolled node", "admins")) is None
          and by.get(("Created API token", "grafana")) is None and len(mine) >= 8
          and kept == [200, 200] and by.get(("Enrolled node", "kept")) == "Pixel 8 Pro" and ("Created user", "after the app, same connection") in by
          and by.get(("Created user", "after the app, same connection")) is None, (kept, sorted((str(k), str(v)) for k, v in by.items())[:40]))
    st, o = P.admin("/api/state")
    apps = (((o.get("data") or {}).get("panel_settings") or {}).get("api") or {}).get("apps")
    check("[5] /api/state lists the apps: id, label, created — never the hash, the install id or what an app made",
          isinstance(apps, list) and len(apps) == 3 and all(sorted(a) == ["created", "id", "label"] for a in apps)
          and "install-" not in json.dumps(o.get("data", {}).get("panel_settings", {}).get("api")), apps)
    # the settings save answers the stored settings back: `api` must be what /api/state carries, never what is stored
    st_k, o_k = P.admin("/api/integrations/token", {"label": "prometheus"})
    st_w, o_w = P.admin("/api/integrations/webhook", {"url": "http://127.0.0.1:9/hook"})
    wsecret = (o_w.get("data") or {}).get("secret") or "no-secret-was-made"
    st_e, o_e, h_e = P.req("POST", "/api/panel/settings", {"turn_enabled": True}, headers_out=True)
    echo = (o_e.get("data") or {}).get("api") or {}
    raw = json.dumps(o_e)
    stored = P.settings().get("api") or {}
    check("[5] the settings save's reply carries `api` as /api/state does: no token's hash, no webhook's secret, no app's hash or install id, no spent codes",
          st_e == 200 and st_w == 200 and [sorted(t) for t in echo.get("tokens") or []] == [["created", "id", "label", "last_used"]]
          and [sorted(w) for w in echo.get("webhooks") or []] == [["enabled", "events", "has_secret", "id", "url"]] and echo["webhooks"][0]["has_secret"] is True
          and all(sorted(a) == ["created", "id", "label"] for a in echo.get("apps") or [{}]) and len(echo.get("apps") or []) == 3 and "app_spent" not in echo
          and wsecret not in raw and "install-" not in raw and all(t["hash"] not in raw for t in stored["tokens"]) and all(a["hash"] not in raw for a in stored["apps"])
          and stored["webhooks"][0].get("secret") == wsecret and stored.get("app_spent"), (st_e, echo, [k for k in ("hash", "secret", "install") if k in raw]))
    P.admin("/api/integrations/token/revoke", {"id": (o_k.get("data") or {}).get("id")})
    P.admin("/api/integrations/webhook/delete", {"id": (o_w.get("data") or {}).get("id")})
    dev_c1 = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "Pixel 8"}, TOK)        # this phone's device, before its revoke
    kept_nid = P.settings()["api"]["apps"][0]["made"]["nodes"].get("vps-00000000kept")
    aid = P.settings()["api"]["apps"][0]["id"]
    n_before, r_before = json.dumps(P.nodes(), sort_keys=True), json.dumps(P.roster(), sort_keys=True)
    fresh, _e = P.code()
    st_p, o_p = P.pair("install-0000000000000009", code=fresh)
    aid9 = [a["id"] for a in P.settings()["api"]["apps"] if a["install"] == "install-0000000000000009"][0]
    st, o = P.admin("/api/integrations/app/revoke", {"id": aid})
    P.admin("/api/integrations/app/revoke", {"id": aid9})
    again = P.pair("install-0000000000000009", code=fresh)
    check("[5] a revoke ends the access at once, keeps what the app made, and does not reopen its code",
          st == 200 and P.app("GET", "nodes/" + NID, token=TOK)[0] == 401 and P.app("GET", "nodes/" + NID, token=TOK_B)[0] == 200
          and (json.dumps(P.nodes(), sort_keys=True), json.dumps(P.roster(), sort_keys=True)) == (n_before, r_before)
          and again[0] == 409 and again[1].get("code") == "code_used" and any(e.get("verb") == "Revoked app access" for e in P.events()), (st, o, again))
    api_file = P.settings()["api"]
    echo = P.admin("/api/panel/settings", {"turn_enabled": True})[1]
    st_s, o_s = P.admin("/api/state")
    check("[5] …what it made is kept, unseen: in the settings file under its install id, never in the settings save's answer or /api/state",
          INST in (api_file.get("app_kept") or {}) and echo.get("ok") and st_s == 200
          and not any(w in json.dumps(x) for x in (echo, o_s) for w in ("app_kept", INST)), (sorted(api_file.get("app_kept") or {}), echo.get("ok"), st_s))
    roster_then = json.dumps(P.roster(), sort_keys=True)
    st3, o3 = P.pair(INST, label="Pixel 8")
    TOK3 = (o3.get("data") or {}).get("token") or ""
    d3 = P.app("POST", "nodes/%s/csqtt/csqtt1/device" % NID, {"label": "Pixel 8"}, TOK3)
    n3 = P.app("POST", "nodes", {"name": "kept", "vps": "vps-00000000kept"}, TOK3)
    check("[5] the same phone paired again after a revoke goes on with what it made: the same device, no second user, the same record",
          st3 == 200 and dev_c1[0] == 200 and d3[0] == 200 and d3[1].get("data") == dev_c1[1].get("data") and json.dumps(P.roster(), sort_keys=True) == roster_then
          and kept_nid and n3[0] == 200 and (n3[1].get("data") or {}).get("id") == kept_nid and INST not in (P.settings()["api"].get("app_kept") or {}),
          (st3, dev_c1, d3, n3, kept_nid))
    for a in list(P.settings()["api"].get("apps") or []):
        P.admin("/api/integrations/app/revoke", {"id": a["id"]})
    st, o = P.admin("/api/state")
    api_now = ((o.get("data") or {}).get("panel_settings") or {}).get("api") or {}
    check("[5] …and has no `apps` key while no app is paired", "apps" not in api_now and "apps" not in (P.settings().get("api") or {}), (api_now, P.settings().get("api")))

    # ── [8] restart and delete (1.8.14) ──────────────────────────────────────────────────────────────────────
    print("\n[8] restart and delete a csqtt server")
    P3 = Panel("acts")
    try:
        T3 = (P3.pair(INST, "Pixel 9")[1].get("data") or {}).get("token") or ""
        nn = P3.admin("/api/nodes/create", {"name": "admins", "endpoint_host": "203.0.113.9"})[1]["data"]      # the ADMIN's node and servers: the app made none of it
        N8, NT8 = nn["id"], nn["token"]
        P3.sync(NT8)
        # every setting /api/csqtt/set can store, on a 2.1, a 2.5, a 2.6 and an MRTT server (and one key it has never heard of)
        who = {"mode": "direct", "apps": ["com.example.bank"], "domains": ["example.org"], "ips": ["198.51.100.0/24"]}
        full8 = {"title": "Семья", "params": "--foo 1", "max_passwords": 77, "block": ["ads", "torrents"], "reach": "everyone", "dns": "9.9.9.9", "dns_orig": "1.1.1.1",
                 "bind_ip": "203.0.113.9", "egress_ip": "203.0.113.9", "wan_iface": "eth0", "egress_mode": "smart", "egress_node": "gone", "exit_id": "x1",
                 "routing": [{"id": "r1", "cats": ["ru"], "action": "direct", "who": ["u1"], "ports": "443"}], "exit_ips": {"x1": "203.0.113.9"}, "zz_later": {"a": [1, None]}}
        ar8 = {"app_routing": who, "app_routing_except": [{"who": ["u1"], "app_routing": who}]}
        mk8 = lambda i, port, **k: {"iface": i, "listen": "203.0.113.9:%d" % port, "tun_addr": "10.%d.0.1/24" % (port - 56000), "fork": "csqtt", **json.loads(json.dumps(full8)), **k}
        recs8 = {"csqtt1": mk8("csqtt1", 56020), "csqtt2": mk8("csqtt2", 56022, line="2.5", **ar8),
                 "csqtt3": mk8("csqtt3", 56024, line="2.5", csqtt_devices=7, strict_apps=True, bind_devices=True, client_set={"calls": True, "streams": 0}, net_dns_off=True, dtls_check=True, dtls_only=False, vk_calls="hashes", prov="dion", restart=1700000000, **ar8),
                 "csqtt4": mk8("csqtt4", 56026, fork="mrtt", line="mrtt", mrtt_calls={"def": "server", "except": [{"who": {"users": ["u1"]}, "calls": "own"}]}, **ar8),
                 "csqtt5": dict(mk8("csqtt5", 56028, line="2.5"), stopped=True)}
        nd = P3.nodes(); nd[N8]["csqtt"] = recs8
        json.dump(nd, open(os.path.join(P3.state, "nodes.json"), "w"))
        dev8 = lambda i, *ifs: {"id": i, "user_id": "u1", "title": i, "pubkey": "", "psk": "", "overrides": {}, "created_at": now, "modified_at": now,
                                "csqtt_password": "pw-" + i + "-0123456789", "targets": [{"node": N8, "iface": f, "type": "csqtt", "ip": ""} for f in ifs]}
        json.dump({"users": {"u1": {"id": "u1", "name": "Ann", "created_at": now, "modified_at": now}}, "groups": {},
                   "peers": {"only2": dev8("only2", "csqtt2"), "two23": dev8("two23", "csqtt2", "csqtt3"), "only3": dev8("only3", "csqtt3")}},
                  open(os.path.join(P3.state, "users.json"), "w"))
        rows8 = lambda *ifs: [{"iface": i, "service": "s", "active": "active", "listen": recs8[i]["listen"], "tun_addr": recs8[i]["tun_addr"], "kind": "csqtt", "fork": recs8[i]["fork"],
                               "version": "2.6.0", "line": recs8[i].get("line") or "2.1", "stopped": False} for i in ifs]
        lines8 = ["2.1", "2.5", "mrtt"]
        P3.sync(NT8, csqtt=rows8("csqtt1", "csqtt2", "csqtt3", "csqtt4"), csqtt_lines=lines8)
        act = lambda i, a, n=None, tok=None: P3.app("POST", "nodes/%s/csqtt/%s/%s" % (n or N8, i, a), {}, tok or T3)
        view8 = lambda: {s["iface"]: s.get("devices") for s in (P3.app("GET", "nodes/" + N8, token=T3)[1].get("data") or {}).get("servers") or []}
        check("[8] the node's view counts each server's devices (what a delete takes; an app reads there that this panel has restart and delete)",
              view8() == {"csqtt1": 0, "csqtt2": 2, "csqtt3": 2, "csqtt4": 0, "csqtt5": 0}, view8())
        # the door's own list of what it stores, read from its source: a setting added there and missing here would go unproved
        door8 = SRC["PANEL"].split('path == "/api/csqtt/set":', 1)[1].split('path == "/api/container/adopt":', 1)[0]
        stored8 = set(re.findall(r'inst\["(\w+)"\]\s*=', door8)) | set(re.findall(r'rec\["(\w+)"\]\s*=', SRC["PANEL"].split("\ndef _apply_egress_mode(", 1)[1].split("\ndef ", 1)[0])) - {"p2p"}
        before = P3.nodes()
        res8 = [act(i, "restart") for i in ("csqtt1", "csqtt2", "csqtt3", "csqtt4")]
        after = P3.nodes()
        marks = {i: after[N8]["csqtt"][i].get("restart") for i in ("csqtt1", "csqtt2", "csqtt3", "csqtt4")}
        bare = lambda d: {n: ({**r, "csqtt": {i: {k: v for k, v in c.items() if k != "restart"} for i, c in (r.get("csqtt") or {}).items()}}) for n, r in d.items()}
        check("[8] a restart moves the restart mark and nothing else: every setting of a 2.1, a 2.5, a 2.6 and an MRTT server byte for byte (all %d the door stores)" % len(stored8),
              all(r[0] == 200 for r in res8) and all((m or 0) >= now for m in marks.values()) and json.dumps(bare(before)) == json.dumps(bare(after))
              and len(stored8) > 10 and stored8 <= set().union(*map(set, recs8.values())),
              (res8, marks, sorted(stored8 - set().union(*map(set, recs8.values()))), [i for i in recs8 if bare(before)[N8]["csqtt"][i] != bare(after)[N8]["csqtt"].get(i)]))
        rep = P3.sync(NT8, csqtt=rows8("csqtt1", "csqtt2", "csqtt3", "csqtt4"), csqtt_lines=lines8)
        rep = rep.get("data") or rep
        check("[8] …the answer is {iface, online}, and the node's next sync carries the mark", res8[1][1].get("data") == {"iface": "csqtt2", "online": True}
              and marks["csqtt2"] and (rep.get("csqtt") or {}).get("csqtt2", {}).get("restart") == marks["csqtt2"] and not rep.get("csqtt_remove"), (res8[1], sorted(rep)[:40]))
        keep8 = open(os.path.join(P3.state, "nodes.json")).read()
        s5 = act("csqtt5", "restart")
        check("[8] a stopped server is not restarted: 409 stopped, its record as it was", s5[0] == 409 and s5[1].get("code") == "stopped"
              and open(os.path.join(P3.state, "nodes.json")).read() == keep8, s5)
        r404 = [act("csqtt9", "restart"), act("csqtt9", "delete"), act("csqtt1", "restart", n="nope"), act("csqtt1", "delete", n="nope")]
        check("[8] an unknown server or node: 404 not_found — a restart makes no server", all(s == 404 and o.get("code") == "not_found" for s, o in r404)
              and open(os.path.join(P3.state, "nodes.json")).read() == keep8, r404)
        nd = json.loads(keep8)
        nd["mirror01"] = {"id": "mirror01", "name": "mirror", "links": {}, "ifaces": {}, "failover_of": N8, "kind": "bare", "csqtt": {"csqtt2": dict(recs8["csqtt2"])}}
        json.dump(nd, open(os.path.join(P3.state, "nodes.json"), "w"))
        fo8 = [act("csqtt2", a, n="mirror01") for a in ("restart", "delete")]
        fo_kept = "csqtt2" in P3.nodes()["mirror01"]["csqtt"]
        open(os.path.join(P3.state, "nodes.json"), "w").write(keep8)
        # the title (1.8.14): the app's name field — the panel's text, on any server, and nothing else moves
        json.dump(nd, open(os.path.join(P3.state, "nodes.json"), "w"))
        ttl = lambda i, t, n=None, tok=None: P3.app("POST", "nodes/%s/csqtt/%s/title" % (n or N8, i), {"title": t}, tok or T3)
        b9 = P3.nodes()
        r9 = [ttl("csqtt1", " Да\nча "), ttl("csqtt2", "x" * 80), ttl("csqtt3", ""), ttl("csqtt4", "MRTT"), ttl("csqtt5", "off")]
        a9, want9 = P3.nodes(), {"csqtt1": "Дача", "csqtt2": "x" * 60, "csqtt3": "", "csqtt4": "MRTT", "csqtt5": "off"}
        bare9 = lambda d: {n: ({**r, "csqtt": {i: {k: v for k, v in c.items() if k != "title"} for i, c in (r.get("csqtt") or {}).items()}}) for n, r in d.items()}
        check("[8] a title is set on any server, a stopped one too, cut to 60 characters and with no control characters, and \"\" takes it away",
              [(s, o.get("data")) for s, o in r9] == [(200, {"iface": i, "title": t}) for i, t in want9.items()]
              and {i: a9[N8]["csqtt"][i].get("title") for i in want9} == want9, (r9, {i: c.get("title") for i, c in a9[N8]["csqtt"].items()}))
        check("[8] …nothing else moves, the restart mark included: the server is not restarted for it", json.dumps(bare9(b9)) == json.dumps(bare9(a9)),
              [i for i in want9 if bare9(b9)[N8]["csqtt"][i] != bare9(a9)[N8]["csqtt"].get(i)])
        v9 = {s["iface"]: s.get("title") for s in (P3.app("GET", "nodes/" + N8, token=T3)[1].get("data") or {}).get("servers") or []}
        check("[8] …the node's view names every server's title, \"\" when it has none", v9 == want9, v9)
        b9 = open(os.path.join(P3.state, "nodes.json")).read()
        n9 = [ttl("csqtt9", "x"), ttl("csqtt1", "x", n="nope"), ttl("csqtt1", None), ttl("csqtt1", 5), ttl("csqtt2", "x", n="mirror01"), ttl("csqtt1", "x", tok="swgat_" + "0" * 48)]
        check("[8] …an unknown server or node 404, no text 400 by its field, a failover node 409, no access 401 — and no write",
              [s for s, _ in n9] == [404, 404, 400, 400, 409, 401] and n9[2][1].get("field") == n9[3][1].get("field") == "title"
              and n9[4][1].get("code") == "failover_read_only" and open(os.path.join(P3.state, "nodes.json")).read() == b9, n9)
        c9 = P3.app("POST", "nodes/%s/csqtt" % N8, {"iface": "csqtt6", "host": "203.0.113.9", "port": 56050, "subnet": "10.60.0.0/24", "title": " Family\t"}, T3)
        check("[8] …a server created with a title has it from the start", c9[0] == 200 and (c9[1].get("data") or {}).get("title") == "Family"
              and (P3.nodes()[N8]["csqtt"].get("csqtt6") or {}).get("title") == "Family", c9)
        open(os.path.join(P3.state, "nodes.json"), "w").write(keep8)
        check("[8] a failover node: both refused as the panel's doors refuse them", all(s == 409 and o.get("code") == "failover_read_only" for s, o in fo8) and fo_kept, fo8)
        # a delete: this server and its devices, nothing else — on a node the panel does not hear from now
        P3.stop()
        for f in os.listdir(P3.stats):               # its mirror of the node's report too: a start reads the node's last sync from it
            os.remove(os.path.join(P3.stats, f))
        P3.start()
        d8 = act("csqtt2", "delete")
        ros8, n8 = P3.roster(), P3.nodes()[N8]
        check("[8] a delete drops exactly this server: the others as they were, a device with another server keeps that one, users stay",
              d8[0] == 200 and {i: c for i, c in n8["csqtt"].items()} == {i: c for i, c in after[N8]["csqtt"].items() if i != "csqtt2"}
              and sorted(ros8["peers"]) == ["only3", "two23"] and [t["iface"] for t in ros8["peers"]["two23"]["targets"]] == ["csqtt3"]
              and [t["iface"] for t in ros8["peers"]["only3"]["targets"]] == ["csqtt3"] and sorted(ros8["users"]) == ["u1"], (d8, sorted(n8["csqtt"]), ros8["peers"]))
        check("[8] …with the node offline the answer says so", d8[1].get("data") == {"iface": "csqtt2", "online": False}, d8)
        again = act("csqtt2", "delete")
        rep = P3.sync(NT8, csqtt=rows8("csqtt1", "csqtt2", "csqtt3", "csqtt4"), csqtt_lines=lines8)
        rep = rep.get("data") or rep
        check("[8] …the node is told to remove it at its next sync, and the same delete again is 404 not_found", rep.get("csqtt_remove") == ["csqtt2"]
              and again[0] == 404 and again[1].get("code") == "not_found", (rep.get("csqtt_remove"), again))
        ev8 = [(e.get("verb"), e.get("name"), e.get("by")) for e in P3.events()]
        check("[8] …and the event log names the app on both", ("Set csqtt instance", "csqtt3", "Pixel 9") in ev8 and ("Removed csqtt instance", "csqtt2", "Pixel 9") in ev8, ev8[:12])
        no8 = [P3.app("POST", "nodes/%s/csqtt/csqtt3/%s" % (N8, a), {}, k)[0] for a in ("restart", "delete") for k in (None, "swgat_" + "0" * 48)]
        check("[8] …with no token or a wrong one: 401, the server still there", no8 == [401] * 4 and "csqtt3" in P3.nodes()[N8]["csqtt"], no8)
    finally:
        P3.stop()

    # ── [6] the tool and its packaging ───────────────────────────────────────────────────────────────────────
    print("\n[6] swg-app-code")
    empty = os.path.join(TMP, "no-state"); os.makedirs(empty)
    r = tool(empty)
    check("[6] swg-app-code refuses without the key file: status 1, nothing on stdout", r.returncode == 1 and r.stdout == "" and "session.key" in r.stderr, (r.returncode, r.stdout, r.stderr))
    a_, b_ = tool(P.state).stdout.strip(), tool(P.state).stdout.strip()
    check("[6] …each run is another code, and it asks nobody (no panel is needed to sign one)", a_ and b_ and a_ != b_ and tool(P.state).returncode == 0)
    T_, H, U, X, D, DF, NX = SRC["TOOL"], SRC["HOST"], SRC["UPDATE"], SRC["UNINSTALL"], SRC["DOCKER"], SRC["DOCKERFILE"], SRC["NIX"]
    check("[6] the tool is stdlib only", set(re.findall(r"^import (.+)$", T_, re.M)) == {"base64, hashlib, hmac, json, os, sys, time"})
    tf = subprocess.run([sys.executable, PATHS["TOOL"]], env={**{k: v for k, v in ENV.items() if k != "SWG_PANEL_STATE"}, "SWG_PANEL_FLEET": P.fleet},
                        capture_output=True, text=True, timeout=30)
    st_f, o_f = P.pair("install-tool-00000000fleet", code=tf.stdout.strip())
    check("[6] …it reads the key where the panel does — beside fleet.json's roster_path — with no SWG_PANEL_STATE (a NixOS stateDir)",
          tf.returncode == 0 and st_f == 200, (tf.returncode, tf.stderr[-300:], st_f, o_f))
    m = re.search(r'    if \[ -f "\$SRC/swg-app-code" \]; then\n      run cp "\$SRC/swg-app-code" /usr/local/bin/swg-app-code; run chmod 755 /usr/local/bin/swg-app-code\n    fi', U)
    check("[6] an update INSTALLS the tool on a panel that had none (not only where it already is)", bool(m), U[U.find("swg-app-code") - 200:U.find("swg-app-code") + 300] if "swg-app-code" in U else "absent")
    check("[6] …and it is installed, removed and listed wherever swg-passwd is",
          'cp "$SRC/swg-app-code" "$PREFIX/usr/local/bin/swg-app-code"; chmod 755 "$PREFIX/usr/local/bin/swg-app-code"' in H
          and H.count("/usr/local/bin/swg-passwd /usr/local/bin/swg-app-code)") == 2
          and X.count("/usr/local/bin/swg-app-code") == 3 and X.count("/usr/local/bin/swg-passwd") == 3 + X.count("# /usr/local/bin/swg-passwd")
          and "swg-passwd swg-app-code \\\n" in D and "swg-passwd swg-app-code \\\n" in U
          and "COPY swg-app-code /usr/local/bin/swg-app-code\n" in DF and "/usr/local/bin/swg-passwd /usr/local/bin/swg-app-code\n" in DF
          and '"swg-app-code"' in NX and "install -Dm755 swg-app-code $out/bin/swg-app-code" in NX,
          (X.count("/usr/local/bin/swg-app-code"), X.count("/usr/local/bin/swg-passwd")))

    # ── [7] the lock and the answers, in-process ─────────────────────────────────────────────────────────────
    print("\n[7] the lock, in-process")
    import importlib.machinery as _mach, importlib.util as _iu, io, threading, urllib.parse
    spec = _iu.spec_from_loader("swgp", _mach.SourceFileLoader("swgp", PATHS["PANEL"]))
    M = _iu.module_from_spec(spec); spec.loader.exec_module(M)
    d7 = os.path.join(TMP, "inproc"); os.makedirs(d7)
    json.dump({"n1": {"id": "n1", "name": "n1", "links": {}, "ifaces": {}}}, open(os.path.join(d7, "nodes.json"), "w"))
    json.dump({"users": {}, "peers": {}, "groups": {}}, open(os.path.join(d7, "users.json"), "w"))
    A_TOK, R_TOK = "swgat_" + "7" * 48, "swgp_" + "7" * 48
    psp = os.path.join(d7, "panel-settings.json")
    json.dump({"api": {"enabled": True, "tokens": [{"id": "t1", "label": "ro", "hash": M._api_token_hash(R_TOK), "created": 1}],
                       "apps": [{"id": "a1", "label": "gate", "install": "i" * 16, "hash": M._app_token_hash(A_TOK), "created": 1, "made": {"nodes": {}, "peers": {}}}]}},
              open(psp, "w"))
    D7 = {"fleet": {"stats_dir": d7}, "roster_path": os.path.join(d7, "users.json"), "nodes_path": os.path.join(d7, "nodes.json"), "stats_dir": d7,
          "panel_settings": M.load_panel_settings(psp), "panel_settings_path": psp, "node_snaps": {}, "node_seen": {}, "session_secret": b"s" * 32}
    M.Handler.deps = D7
    six7 = [("GET", "nodes/n1", None), ("GET", "nodes", {"key": ["0" * 64]}), ("GET", "nodes/n1/csqtt/defaults", None), ("POST", "nodes", {"name": "x", "vps": "vps-00000000000x"}),
            ("POST", "nodes/n1/delete", {}), ("POST", "nodes/n1/csqtt", {"iface": "csqtt1"}), ("POST", "nodes/n1/csqtt/csqtt1/device", {"label": "x"}),
            ("POST", "nodes/n1/csqtt/csqtt1/restart", {}), ("POST", "nodes/n1/csqtt/csqtt1/delete", {})]
    by_self = [M.app_api(m, p, (d if m == "GET" and d else {}), (d if m == "POST" else {}), D7, t)[0] for m, p, d in six7 for t in ("", "swgat_" + "0" * 48, R_TOK)]
    check("[7] app_api by itself (as under the lock) refuses no token, a wrong one and a read-only one on each of the six: 401", by_self == [401] * len(by_self) and M.app_api("POST", "nodes/n1/delete", {}, {}, D7, A_TOK)[0] == 403, by_self)

    class Fake(M.Handler):                              # a request as the dispatcher hands it over: its headers, its body, its answer kept
        def __init__(self, body=b"", tok=None):
            self.rfile, self.out = io.BytesIO(body), []
            self.headers = {"Content-Length": str(len(body)), **({"Authorization": "Bearer " + tok} if tok else {})}

        def _send(self, code, obj):
            self.out.append((code, obj))

    def call7(path, body=b"{}", tok=None, method="POST"):
        f = Fake(body if method == "POST" else b"", tok)
        f._app_api(method, path, urllib.parse.urlparse(path))
        return f.out
    held, release, res = threading.Event(), threading.Event(), {}

    def holder():
        with M._api_lock:
            held.set(); release.wait(20)
    th = threading.Thread(target=holder, daemon=True); th.start(); held.wait(5)
    runs = {"no token": ("/api/app/v1/nodes/n1/delete", b"{}", None), "a wrong token": ("/api/app/v1/nodes", b"{}", "swgat_" + "0" * 48),
            "a read-only token": ("/api/app/v1/nodes/n1/delete", b"{}", R_TOK), "a wrong code": ("/api/app/v1/pair", json.dumps({"code": "swga1_x", "install": "i" * 16}).encode(), None),
            "a bad install id": ("/api/app/v1/pair", b'{"install": "short"}', None)}
    ths = {k: threading.Thread(target=lambda k=k, a=a: res.__setitem__(k, call7(*a)), daemon=True) for k, a in runs.items()}
    for t in ths.values():
        t.start()
    for t in ths.values():
        t.join(3)
    waits = threading.Thread(target=lambda: res.__setitem__("access", call7("/api/app/v1/nodes/n1/delete", b"{}", A_TOK)), daemon=True)
    waits.start(); waits.join(1.5)
    early, waited = dict(res), waits.is_alive() and "access" not in res        # what was answered WHILE the lock was held
    release.set(); waits.join(10); th.join(10)
    for t in ths.values():
        t.join(10)
    check("[7] a caller with no access never waits on _api_lock (no token, a wrong code, a bad install id); one with access does",
          all(k in early and early[k] and early[k][0][0] in (400, 401) for k in runs) and waited and (res.get("access") or [(0,)])[0][0] == 403,
          ({k: (early.get(k) or [(None,)])[0][0] for k in runs}, waited, (res.get("access") or [(None,)])[0][0]))
    keep_api, keep_log, logged = M.app_api, M.log, []
    M.app_api, M.log = (lambda *a, **k: 1 // 0), (lambda *a, **k: logged.append(" ".join(map(str, a))))
    try:
        boom = call7("/api/app/v1/nodes/n1", tok=A_TOK, method="GET")
    finally:
        M.app_api, M.log = keep_api, keep_log
    b0 = boom[0] if boom else (0, {})
    check("[7] a route that fails: 500 internal in the app's shape, `panel` in it, and the why only in the log",
          b0[0] == 500 and b0[1].get("code") == "internal" and "panel" in b0[1] and "Division" not in json.dumps(b0[1])
          and any("ZeroDivisionError" in x for x in logged), (boom, logged[-1:]))
finally:
    if P is not None:
        P.stop()
        tail = open(os.path.join(P.d, "panel.log")).read()
        if "Traceback" in tail:
            print("PANEL LOG (a traceback):\n" + tail[-3000:])
            FAILS.append("the panel logged a traceback")
    shutil.rmtree(TMP, ignore_errors=True)

print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d\n  " % len(FAILS) + "\n  ".join(FAILS)))
sys.exit(1 if FAILS else 0)
