#!/usr/bin/env python3
"""Self-test — an Access change that does not commit leaves the saved settings on the live panel (1.8.12 card B4).

The Access card SAVES FIRST and applies second. Every end of a change that does not commit must put back what the save
wrote; they grew one at a time, and none put back the TLS type: a move from an IP to a domain that failed left
`letsencrypt` on the IP, and every later Access save was refused (B4). Now the save writes ONE record of what it replaced
(panel-access-undo.json) and every such end calls ONE helper, _access_undo (docs/RELEASE-1.8.12-PLAN.md, "B4 — the
contained design"; the staged fix is item 1 of 1.8.13).

  [1] the helper: the type back while it is still the one the save wrote (a type set since stays); the panel's url to
      the confirmed one and its bind to the live listener; the subscription's address back unless swg-sub took the new
      one; swg-sub restarted when its scheme no longer fits the type; the renewal of each name the change ordered and
      nobody serves dropped (never the served one's); the confirmed record and install.conf rewritten when the type
      changed; serve.json rewritten keeping an active dual-base grace; the record removed. Nothing with no record,
      nothing while a change is pending
  [2] the save writes the record — always a fresh one (an older record's `before` is stale: its change ended without
      a commit or an undo), keeping the names ordered under it; a certificate worker adds the name it orders
  [3] the ends, run: the timeout (one drop of the ordered name, the certificate put back), a refused apply, the screen's
      abandon (refused while a change is in flight)
  [4] the commits: `_confirm_panel_url` removes the record — not at a reverse-proxy swap's arming (commit=False); B8: a
      move from an IP whose type was letsencrypt-ip to a name drops the IP's renewal, picked in the Save or followed;
      never for a name → name move
  [5] in the source: EVERY end calls the helper — each `_apply_status("failed"|"reverted"|"idle")` (a new end without it
      turns this red), each refusal of /api/access/apply but `busy`, docker-revert, the reverse-proxy swap's revert, the
      start (after the Docker marker, before the listeners bind); confirm-proxy commits; the workers note the name before
      they order it; a Cancel is offered only when the certificate now served names the address it would go back to
      (D3 (a)); the screen asks the panel to abandon before its own re-save

Run: python3 tests/access_exits_selftest.py      (0 = pass)
     --perturb   each change taken back out must turn ITS OWN check red ("N plants, N caught")
"""
import ast, contextlib, json, os, re, shutil, subprocess, sys, tempfile, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PANEL = os.environ.get("SWG_AXS_PANEL") or os.path.join(ROOT, "swg-panel-server")
SPA = os.environ.get("SWG_AXS_SPA") or os.path.join(ROOT, "js", "screen-settings.js")
SRC, JS = open(PANEL, encoding="utf-8").read(), open(SPA, encoding="utf-8").read()

H_TYPE = '''    if before.get("tls.mode") is not None and acc["tls"].get("mode") == after.get("tls.mode") != before.get("tls.mode"):\n'''
H_ADDR = '''            _rollback_panel_url(deps, _CONFIRMED_URL or before.get("panel.url") or "", _h, _p)\n'''
H_SUB = '''            if acc["sub"].get(k) == after.get("sub." + k) and before.get("sub." + k) is not None:\n'''
H_SCHEME = '''        if _SUB_LIVE_TLS is not None and (_sub_tls_mode(now_type) != "reverse-proxy") != bool(_SUB_LIVE_TLS):\n'''
H_DROP = '''    for name in dropped:\n        _netctl_enqueue(deps, "drop-cert", ["panel", name])\n'''
H_SERVED = '''    dropped = [n for n in rec.get("ordered") or [] if isinstance(n, str) and n and n.lower() not in served]\n'''
H_BLESS = '''    if now_type != was_type:\n        _write_bless(deps)\n        _persist_install_conf(deps)\n'''
H_PEND = '''    if _APPLY["pending"] is not None or _CONSOLE["pending"] is not None:    # no lock: the proxy branch calls this inside it\n        return False\n'''
B8 = '''                    and "letsencrypt-ip" in (_was, _followed[0] if _followed else None):\n'''
PLANTS = [
    ("type", H_TYPE, "    if False:\n", "[1] the type back to the one the save replaced"),
    ("type-since", H_TYPE, '''    if before.get("tls.mode") is not None:\n''', "[1] …but a type set since (a re-install's seed) stays"),
    ("address", H_ADDR, "            pass\n", "[1] the url back to the confirmed one, the bind to the live listener"),
    ("sub", H_SUB, "            if False:\n", "[1] the subscription's address back — unless swg-sub took the new one"),
    ("sub-scheme", H_SCHEME, "        if False:\n", "[1] swg-sub restarted onto the type when its scheme no longer fits it"),
    ("drops", H_DROP, "    for name in []:\n        pass\n", "[1] the renewal of the name the change ordered is dropped"),
    ("served", H_SERVED, '''    dropped = [n for n in rec.get("ordered") or [] if isinstance(n, str) and n]\n''',
     "[1] …never the renewal of a name the panel serves"),
    ("bless", H_BLESS, "    if False:\n        pass\n", "[1] the confirmed record and install.conf rewritten when the type changed"),
    ("pending", H_PEND, "", "[1] nothing while a change is pending — that change owns the record"),
    ("save-note", "            _access_undo_put(deps, *_acc_noted)\n", "            pass\n", "[2] the save writes the record"),
    ("fresh", '''            rec = {"before": _access_undo_fields(before_acc), "after": _access_undo_fields(after_acc),\n''',
     '''            rec = {"before": rec["before"] if isinstance(rec, dict) and rec.get("before") else _access_undo_fields(before_acc), "after": _access_undo_fields(after_acc),\n''',
     "[2] each save starts a FRESH record — an older one's `before` is stale (review F1); the names ordered under it stay"),
    ("base-alt", "        write_sub_serve(deps, base_alt=_ba)\n", "        write_sub_serve(deps)\n",
     "[1] serve.json rewritten keeping an active dual-base grace (review F3)"),
    ("timeout", "    _undone = _access_undo(deps)\n    _apply_status(\"reverted\", reason)\n", "    _undone = False\n    _apply_status(\"reverted\", reason)\n",
     "[3] the timeout puts the saved change back, drops the ordered name once, and puts the certificate back"),
    ("refusal", "            _access_undo(deps)     # B4: each refusal ENDS the change the save wrote", "            pass  #",
     "[3] a refused apply puts the saved change back"),
    ("abandon", '''    if method == "POST" and path == "/api/access/abandon":\n''', '''    if method == "POST" and path == "/api/access/abandon-x":\n''',
     "[3] the screen's abandon puts the saved change back; refused while a change is in flight"),
    ("commit-clear", "                _netctl_enqueue(deps, \"drop-cert\", [\"panel\", _ip])\n        _access_undo_clear(deps)\n",
     "                _netctl_enqueue(deps, \"drop-cert\", [\"panel\", _ip])\n", "[4] a commit removes the record"),
    ("arming", "_confirm_panel_url(deps, commit=False)   # public url unchanged", "_confirm_panel_url(deps)   # public url unchanged",
     "[5] a reverse-proxy swap's arming is no commit (commit=False)"),
    ("b8", B8, "                    and False:\n", "[4] B8: a move from an IP under letsencrypt-ip to a name drops the IP's renewal — the type picked in the Save"),
    ("b8-follow", B8, '''                    and "letsencrypt-ip" == (_followed[0] if _followed else None):\n''',
     "[4] B8: a move from an IP under letsencrypt-ip to a name drops the IP's renewal — the type picked in the Save"),
    ("start", "    if not (IN_DOCKER and _read_flip_marker(Handler.deps)):\n        with contextlib.suppress(Exception):\n            _access_undo(Handler.deps)\n",
     "", "[5] the start puts back a change in flight when the panel stopped — after the Docker marker, before the listeners bind"),
    ("d3", "and \\\n                (not nd or _cert_covers(MANAGED_CERT, _url_host(_CONFIRMED_URL or _compute_public_url(deps))))",
     "", "[5] a Cancel only when the certificate now served names the address it would go back to (D3 (a))"),
    ("ordered", '''        _access_undo_put(deps, ordered=d_domain)                      # B4: an end that abandons the change drops this renewal\n''', "",
     "[5] both certificate workers note the name before they order it"),
    ("docker-revert", '''        _undone = _access_undo(deps, address=False)        # B4: the type the save replaced (and swg-sub's half), the record\n''',
     "        _undone = False\n", "[5] docker-revert, the Docker step 1's expiry and the reverse-proxy swap's revert call the helper"),
    ("proxy-commit", '''        _access_undo_clear(deps)                     # B4: the commit of a pure-port swap (it never reaches _confirm_panel_url)\n''',
     "", "[5] confirm-proxy, the commit of a pure-port swap, removes the record"),
    ("spa", '''        try { await api.post("/api/access/abandon", {}); } catch (_) {}\n''', "",
     "[5] the screen asks the panel to abandon before its own re-save, after a failed subscription step"),
]

if "--perturb" in sys.argv:
    bad = 0
    for name, old, new, must in PLANTS:
        spa = name == "spa"
        src = JS if spa else SRC
        if src.count(old) != 1:
            print("  %-13s STALE ANCHOR (%d) — this plant would plant nothing" % (name, src.count(old))); bad += 1; continue
        d = tempfile.mkdtemp(prefix="axs-plant-")
        f = os.path.join(d, "screen-settings.js" if spa else "swg-panel-server")
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(src.replace(old, new))
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, **{"SWG_AXS_SPA" if spa else "SWG_AXS_PANEL": f}),
                           capture_output=True, text=True, timeout=300)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-13s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in r.stderr else "NOT CAUGHT")), flush=True)
        bad += not red
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    sys.exit(1 if bad else 0)

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:900]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


SB = tempfile.mkdtemp(prefix="axs-")
import atexit
atexit.register(shutil.rmtree, SB, True)
M = types.ModuleType("p"); M.__dict__.update({"__name__": "p", "__file__": PANEL})
with contextlib.redirect_stdout(open(os.devnull, "w")):
    exec(compile(SRC.split("\nif __name__ ==")[0], "swg-panel-server", "exec"), M.__dict__)
M.IN_DOCKER = False; M.BIND_HOST = "0.0.0.0"; M.BIND_PORT = 8443; M.PANEL_BASE = ""; M.TLS_CERT = ""; M.PANEL_DECLARATIVE = False
Q, BLESS, SERVE, SUBW = [], [], [], []
M._netctl_enqueue = lambda deps, verb, args: Q.append((verb, list(args))) or "r"
M._netctl_wait = lambda *a, **k: (True, "")
M._write_bless = lambda deps: BLESS.append(((deps["panel_settings"]["access"]["tls"]).get("mode")))
M._persist_install_conf = lambda deps: BLESS.append("install.conf")
M.write_sub_serve = lambda deps, base_alt="": SERVE.append(base_alt or "-")
M._apply_sub_worker = lambda *a: SUBW.append(a)


class _Srv:
    _swg = {"host": "0.0.0.0", "port": 8443, "cert": "", "key": ""}


class _L:
    @staticmethod
    def primary():
        return 1, _Srv
    @staticmethod
    def remove(lid):
        pass


M.LISTENERS = _L
IP, NAME = "https://203.0.113.7:8443", "https://panel.example.org:8443"
BEFORE = {"panel": {"url": IP, "host": "0.0.0.0", "port": 8443}, "sub": {"url": "https://203.0.113.7:8444", "host": "0.0.0.0", "port": 8444},
          "tls": {"mode": "selfsigned"}}
AFTER = {"panel": {"url": NAME, "host": "0.0.0.0", "port": 8443}, "sub": {"url": "https://panel.example.org:8445", "host": "0.0.0.0", "port": 8445},
         "tls": {"mode": "letsencrypt"}}


def ahead(stored=None, ordered=("panel.example.org",), record=True, sub_live=8444, sub_tls=True):
    """A panel that saved AFTER over BEFORE (the record written), still on BEFORE live."""
    d = tempfile.mkdtemp(dir=SB)
    deps = {"nodes_path": os.path.join(d, "nodes.json"), "panel_settings_path": os.path.join(d, "panel-settings.json"),
            "roster_path": os.path.join(d, "users.json"), "stats_dir": d, "fleet": {"stats_dir": d}, "nodes": {}, "node_snaps": {},
            "node_seen": {}, "panel_settings": {"access": json.loads(json.dumps(stored or AFTER))}}
    json.dump({"users": {}, "peers": {}, "groups": {}}, open(deps["roster_path"], "w")); json.dump({}, open(deps["nodes_path"], "w"))
    M.Handler.deps = deps
    if record:
        M._access_undo_put(deps, BEFORE, AFTER)
        for n in ordered:
            M._access_undo_put(deps, ordered=n)
    M._CONFIRMED_URL = IP
    M._SUB_LIVE_BIND = {"host": "0.0.0.0", "port": sub_live}
    M._SUB_LIVE_TLS = sub_tls
    M._APPLY["pending"] = None
    M._CONSOLE["pending"] = None
    del Q[:], BLESS[:], SERVE[:], SUBW[:]
    return deps


acc = lambda deps: deps["panel_settings"]["access"]
gone = lambda deps: not os.path.exists(M._access_undo_path(deps))

# ── [1] ──────────────────────────────────────────────────────────────────────────────────────────────────────
print("[1] the helper")
D = ahead()
ok = M._access_undo(D)
time.sleep(0.2)
check("[1] the type back to the one the save replaced", ok is True and acc(D)["tls"]["mode"] == "selfsigned", acc(D)["tls"])
check("[1] the url back to the confirmed one, the bind to the live listener",
      (acc(D)["panel"]["url"], acc(D)["panel"]["host"], acc(D)["panel"]["port"]) == (IP, "0.0.0.0", 8443), acc(D)["panel"])
check("[1] the subscription's address back — unless swg-sub took the new one",
      (acc(D)["sub"]["url"], acc(D)["sub"]["port"]) == ("https://203.0.113.7:8444", 8444), acc(D)["sub"])
check("[1] the renewal of the name the change ordered is dropped", Q.count(("drop-cert", ["panel", "panel.example.org"])) == 1, Q)
check("[1] the confirmed record and install.conf rewritten when the type changed", BLESS == ["selfsigned", "install.conf"], BLESS)
check("[1] serve.json rewritten, the record removed, and the saved file holds the same", SERVE == ["-"] and gone(D)
      and json.load(open(D["panel_settings_path"]))["access"]["tls"]["mode"] == "selfsigned", (SERVE, gone(D)))
D = ahead()
os.makedirs(os.path.join(os.path.dirname(D["roster_path"]), "subs"))
json.dump({"serve": {"base_alt": "/old"}}, open(M._sub_serve_path(D), "w"))
M._access_undo(D)
check("[1] serve.json rewritten keeping an active dual-base grace (review F3)", SERVE == ["/old"], SERVE)
D = ahead(sub_live=8445)
M._access_undo(D)
check("[1] the subscription's address back — unless swg-sub took the new one", acc(D)["sub"]["port"] == 8445, acc(D)["sub"])
D = ahead(stored=dict(AFTER, tls={"mode": "cloudflare"}))
M._access_undo(D)
check("[1] …but a type set since (a re-install's seed) stays", acc(D)["tls"]["mode"] == "cloudflare" and BLESS == [], (acc(D)["tls"], BLESS))
D = ahead(sub_tls=False)
M._access_undo(D); time.sleep(0.2)
s1 = list(SUBW)
D = ahead(sub_tls=True)
M._access_undo(D); time.sleep(0.2)
check("[1] swg-sub restarted onto the type when its scheme no longer fits it",
      len(s1) == 1 and s1[0][-1] == "selfsigned" and SUBW == [], (s1, SUBW))
D = ahead(ordered=("panel.example.org", "203.0.113.7"))
M._access_undo(D)
check("[1] …never the renewal of a name the panel serves", ("drop-cert", ["panel", "203.0.113.7"]) not in Q
      and ("drop-cert", ["panel", "panel.example.org"]) in Q, Q)
D = ahead(record=False)
check("[1] nothing with no record (a change saved before 1.8.12)", M._access_undo(D) is False and acc(D)["tls"]["mode"] == "letsencrypt")
D = ahead()
M._APPLY["pending"] = {"nonce": "x"}
r = M._access_undo(D)
M._APPLY["pending"] = None
check("[1] nothing while a change is pending — that change owns the record", r is False and not gone(D) and acc(D)["tls"]["mode"] == "letsencrypt")

# ── [2] ──────────────────────────────────────────────────────────────────────────────────────────────────────
print("\n[2] the record")
d2 = tempfile.mkdtemp(dir=SB)
DS = {"nodes_path": os.path.join(d2, "nodes.json"), "panel_settings_path": os.path.join(d2, "panel-settings.json"),
      "roster_path": os.path.join(d2, "users.json"), "stats_dir": d2, "fleet": {"stats_dir": d2},
      "panel_settings": {"access": json.loads(json.dumps(BEFORE))}, "nodes": {}, "node_snaps": {}, "node_seen": {}}
json.dump({"users": {}, "peers": {}, "groups": {}}, open(DS["roster_path"], "w")); json.dump({}, open(DS["nodes_path"], "w"))
M.Handler.deps = DS
with contextlib.redirect_stdout(open(os.devnull, "w")):
    c, o = M.api("POST", "/api/panel/settings", {}, {"access": {"panel": AFTER["panel"], "sub": AFTER["sub"], "tls": AFTER["tls"]}}, DS)
rec = M.load_json(M._access_undo_path(DS), None) or {}
check("[2] the save writes the record", c == 200 and rec.get("before", {}).get("tls.mode") == "selfsigned"
      and rec.get("after", {}).get("tls.mode") == "letsencrypt" and rec.get("after", {}).get("panel.url") == NAME, (c, o.get("error"), rec))
M._access_undo_put(DS, ordered="old.example.org")          # a worker ordered under the first record; its change never ended
with contextlib.redirect_stdout(open(os.devnull, "w")):
    M.api("POST", "/api/panel/settings", {}, {"access": {"tls": {"mode": "cloudflare", "cf_token": "t" * 40}}}, DS)
rec = M.load_json(M._access_undo_path(DS), None) or {}
check("[2] each save starts a FRESH record — an older one's `before` is stale (review F1); the names ordered under it stay",
      rec.get("before", {}).get("tls.mode") == "letsencrypt" and rec.get("after", {}).get("tls.mode") == "cloudflare"
      and rec.get("ordered") == ["old.example.org"], rec)
with contextlib.redirect_stdout(open(os.devnull, "w")):
    M.api("POST", "/api/panel/settings", {}, {"turn_enabled": True}, DS)
check("[2] …and a save that changes no address-shaping field writes none", (M.load_json(M._access_undo_path(DS), None) or {}).get("after", {}).get("tls.mode") == "cloudflare")

# ── [3] ──────────────────────────────────────────────────────────────────────────────────────────────────────
print("\n[3] the ends, run")
D = ahead()
M._APPLY["pending"] = {"nonce": "n1", "kind": "cert-only", "new_domain": "panel.example.org", "new_lid": 9}
with contextlib.redirect_stdout(open(os.devnull, "w")):
    M._apply_timeout("n1", D)
check("[3] the timeout puts the saved change back, drops the ordered name once, and puts the certificate back",
      acc(D)["tls"]["mode"] == "selfsigned" and acc(D)["panel"]["url"] == IP and gone(D)
      and Q.count(("drop-cert", ["panel", "panel.example.org"])) == 1 and ("restore-cert", ["panel"]) in Q, (acc(D), Q))
D = ahead()
real_rr = M._renew_refusal
M._renew_refusal = lambda: (409, {"ok": False, "code": "renewing"})
try:
    with contextlib.redirect_stdout(open(os.devnull, "w")):
        c, o = M.api("POST", "/api/access/apply", {}, {}, D)
finally:
    M._renew_refusal = real_rr
check("[3] a refused apply puts the saved change back", c == 409 and acc(D)["tls"]["mode"] == "selfsigned" and gone(D), (c, acc(D)["tls"]))
D = ahead()
M._APPLY["pending"] = {"nonce": "x"}
c1, o1 = M.api("POST", "/api/access/abandon", {}, {}, D)
M._APPLY["pending"] = None
c2, o2 = M.api("POST", "/api/access/abandon", {}, {}, D)
check("[3] the screen's abandon puts the saved change back; refused while a change is in flight",
      c1 == 409 and c2 == 200 and o2.get("undone") is True and acc(D)["tls"]["mode"] == "selfsigned" and gone(D), (c1, c2, o2))

# ── [4] ──────────────────────────────────────────────────────────────────────────────────────────────────────
print("\n[4] the commits")


def commit(left, to, before_type, saved_type, commit_=True):
    D = ahead(stored=dict(AFTER, panel=dict(AFTER["panel"], url=to), tls={"mode": saved_type}))
    rec = M.load_json(M._access_undo_path(D), None)
    rec["before"]["tls.mode"] = before_type
    M.atomic_write(M._access_undo_path(D), json.dumps(rec))
    M._CONFIRMED_URL = left
    with contextlib.redirect_stdout(open(os.devnull, "w")):
        M._confirm_panel_url(D, commit=commit_)
    return D, [q for q in Q if q[0] == "drop-cert"]


D, drops = commit(IP, NAME, "letsencrypt-ip", "letsencrypt")
check("[4] a commit removes the record", gone(D))
check("[4] B8: a move from an IP under letsencrypt-ip to a name drops the IP's renewal — the type picked in the Save",
      drops == [("drop-cert", ["panel", "203.0.113.7"])], drops)
D, drops2 = commit(IP, NAME, "letsencrypt-ip", "letsencrypt-ip")
check("[4] …and the type followed at the confirm (letsencrypt-ip kept in the Save)", drops2 == [("drop-cert", ["panel", "203.0.113.7"])], drops2)
D, drops3 = commit("https://old.example.org:8443", NAME, "letsencrypt", "letsencrypt")
D4, drops4 = commit(IP, NAME, "selfsigned", "letsencrypt")
check("[4] never for a name → name move, nor from an IP whose type was not letsencrypt-ip", drops3 == [] and drops4 == [], (drops3, drops4))
D, drops5 = commit(IP, NAME, "letsencrypt-ip", "letsencrypt", commit_=False)
check("[4] a reverse-proxy swap's arming (commit=False) keeps the record and drops nothing", not gone(D) and drops5 == [], drops5)

# ── [5] ──────────────────────────────────────────────────────────────────────────────────────────────────────
print("\n[5] in the source")
L = SRC.split("\n")
ends = [i for i, l in enumerate(L) if re.search(r'_apply_status\("(failed|reverted|idle)"', l)]
missing = [i + 1 for i in ends if not any("_access_undo(" in L[j] for j in range(max(0, i - 14), i))]
check("[5] EVERY end calls the helper: each _apply_status(\"failed\"|\"reverted\"|\"idle\") has _access_undo before it (%d)" % len(ends),
      len(ends) >= 9 and not missing, missing)
a = SRC.index('    if method == "POST" and path == "/api/access/apply":')
b = SRC.index('    if method == "POST" and path == "/api/access/confirm":')
route = SRC[a:b].split("\n")
refusals = [i for i, l in enumerate(route) if re.match(r"\s+return (4\d\d|5\d\d|_renew_refusal\(\))", l)
            and "already pending" not in l]
bare = [route[i].strip()[:60] for i in refusals if not any("_access_undo(" in route[j] for j in range(max(0, i - 3), i))]
check("[5] each refusal of /api/access/apply but `busy` puts the saved change back (%d)" % len(refusals), len(refusals) >= 6 and not bare, bare)
check("[5] a reverse-proxy swap's arming is no commit (commit=False)",
      "_confirm_panel_url(deps, commit=False)   # public url unchanged" in SRC and SRC.count("_confirm_panel_url(deps)   # public url unchanged") == 0)
for nm, marker in (("_docker_step1_expire", "_access_undo(deps, address=False)"), ("_arm_docker_flip_marker", "_access_undo(deps)")):
    seg = SRC[SRC.index("def %s(" % nm):]
    seg = seg[:seg.index("\ndef ", 1)]
    check("[5] docker-revert, the Docker step 1's expiry and the reverse-proxy swap's revert call the helper" if nm == "_docker_step1_expire"
          else "[5] the reverted Docker start calls the helper", marker in seg)
dr = SRC[SRC.index('    if method == "POST" and path == "/api/access/docker-revert":'):]
dr = dr[:dr.index('    if method == "POST" and path == "/api/access/docker-commit":')]
cx = SRC[SRC.index('    if method == "POST" and path == "/api/access/cancel":'):]
cx = cx[:cx.index("_apply_status(\"reverted\", \"reverted — panel stays reached")]
check("[5] docker-revert, the Docker step 1's expiry and the reverse-proxy swap's revert call the helper",
      "_access_undo(deps, address=False)" in dr and "_access_undo(deps, address=False)" in cx)
cp = SRC[SRC.index('    if method == "POST" and path == "/api/access/confirm-proxy":'):]
cp = cp[:cp.index('    if method == "POST" and path == "/api/access/confirm-url":')]
check("[5] confirm-proxy, the commit of a pure-port swap, removes the record", "_access_undo_clear(deps)" in cp)
mn = SRC[SRC.index("def main():"):]
i_mark, i_undo, i_bind = mn.find("_arm_docker_flip_marker(Handler.deps)"), mn.find("_access_undo(Handler.deps)"), mn.find("LISTENERS.add(BIND_HOST, BIND_PORT")
check("[5] the start puts back a change in flight when the panel stopped — after the Docker marker, before the listeners bind",
      0 < i_mark < i_undo < i_bind, (i_mark, i_undo, i_bind))
wk = [SRC[SRC.index("def %s(" % n):] for n in ("_apply_panel_cert_then_bind", "_apply_panel_cert_only")]
check("[5] both certificate workers note the name before they order it",
      all(0 < w.find("_access_undo_put(deps, ordered=d_domain)") < w.find('_place_cert(deps, "panel"') for w in wk))
cf = SRC[SRC.index('    if method == "POST" and path == "/api/access/confirm":'):]
cf = cf[:cf.index("_revert_to = ")]
check("[5] a Cancel only when the certificate now served names the address it would go back to (D3 (a))",
      re.search(r"_revertable = _grace_until and not pend\.get\(\"flip_to_tls\"\) and \\\s+\(not nd or _cert_covers\(MANAGED_CERT,", cf) is not None)
j = JS.find("No panel change was applied — settings rolled back.")
seg = JS[max(0, j - 1600):j]
check("[5] the screen asks the panel to abandon before its own re-save, after a failed subscription step",
      j > 0 and 0 <= seg.find('api.post("/api/access/abandon", {})') < seg.rfind("await api.panelSettings({ access: {"), seg[-300:])

print()
if FAILS:
    print("FAILED: %d" % len(FAILS))
    for f in FAILS:
        print("  " + f)
    sys.exit(1)
print("ALL PASS")
