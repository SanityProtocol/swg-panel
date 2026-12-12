#!/usr/bin/env python3
"""Self-test — qWDTT 1.5.1's diagnostics key, panel-owned (1.8.12 item 30, card qwdtt-151), and the qWDTT app's VK note.

The qWDTT 1.5.1 server answers a probe under its diag key even for a password it refuses, with the reason (expired,
deactivated, unknown); an expired or deactivated password has no key of its own there, so for its user the key in the
link (`dk=`) is the only way to learn why. The panel mints it per WDTT record (gen_wdtt_diag_key), the node writes it
as the server's diag.key and HUPs (our patch re-reads it), every qwdtt:// link of that server carries it.

  node
  [1] writer     `_wdtt_write_diag_key`: hex + "\\n", 0600, for a qWDTT server only; a bad token writes nothing; an
                 equal file is left alone; a changed key rewrites it
  [2] reconcile  a running qWDTT server gets the file and ONE HUP; the next pass neither writes nor HUPs; a new key →
                 rewrite + HUP; an amurcanov server gets neither; an install writes it before the first start; a switch
                 onto qWDTT writes it before the server starts on it (review F7), a switch onto another fork does not
  panel
  [3] units      the key's form (43 chars, 32 bytes base64url); the startup migration mints what is missing, keeps what
                 is there, and saves nothing on a second run; a failover copy follows A's key; the transfer mask hides it;
                 every other writer of a WDTT record mints one too — the T-18 mirror, /api/turn/reclaim and a transfer's
                 arrival (review F4)
  [4] process    a real panel: the migration ran at start; /api/wdtt/set mints on create, keeps on edit, ignores a key
                 in the body; /api/state's wdtt_cfg and the node's sync reply carry it
  links
  [5] links      swg-sub's WDTT entry carries `dk` for a qWDTT record only; the encoder puts dk= before port= and pass=
                 last, none without a key; `vkOptional` for qWDTT, not qWDTT Legacy, and not for the 1.4 app a server
                 still on 1.4 hands out (review F2); the SPA reads the key by the fork that RUNS, the one its card's app is
                 picked by (review F8); the sub page warns and the device card notes only when the app needs a VK hash

Run: python3 tests/wdtt_diag_key_selftest.py   (0 = pass)
     --perturb <name>  plants one regression and expects RED in its section(s):
                       badtok [1] · anyfork / nowrite / rewrite [1] [2] · nohup / noinstall / noswitch [2] ·
                       nomigrate [3] [4] · nofollow / nomask / nomirror / noreclaim / notransfer [3] · nomint / noview [4] ·
                       subdk / dkorder / vkopt / vkver / spadk / subwarn / subver / cardver / cardnote [5]
"""
import base64, contextlib, importlib.machinery, importlib.util, json, os, re, shutil, socket, stat, subprocess, sys
import tempfile, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
NODED = os.environ.get("SWG_NODED") or os.path.join(ROOT, "swg-noded")
SERVER = os.environ.get("SWG_PANEL_SERVER") or os.path.join(ROOT, "swg-panel-server")
SUB = os.environ.get("SWG_SUB") or os.path.join(ROOT, "swg-sub")

PLANTS = {   # name: (file, section(s), anchor, replacement)
    "anyfork": ("n", ("[1]", "[2]"), '    if _wdtt_fork(inst) != "qwdtt":\n        return ""\n    tok = inst.get("diag_key")',
                '    tok = inst.get("diag_key")'),
    "badtok": ("n", "[1]", "    return raw.hex() if len(raw) == 32 else \"\"", "    return raw.hex()"),
    "nowrite": ("n", ("[1]", "[2]"), "    want = _wdtt_diag_hex(inst)\n    if not want:\n        return False",
                "    want = _wdtt_diag_hex(inst)\n    if True:\n        return False"),
    "rewrite": ("n", ("[1]", "[2]"), '            if f.read() == want + "\\n":\n                return False', '            pass'),
    "nohup": ("n", "[2]", "                        _wdtt_hup(iface); res[\"changed\"] += 1", "                        res[\"changed\"] += 1"),
    "noinstall": ("n", "[2]", "    _wdtt_write_diag_key(cfgdir, inst)     # qWDTT reads it only at start: before the first one\n", ""),
    "noswitch": ("n", "[2]", "    with contextlib.suppress(OSError):\n        _wdtt_write_diag_key(cfgdir, it)\n", ""),
    "nomigrate": ("p", ("[3]", "[4]"), "        if isinstance(rec, dict) and not isinstance(rec.get(\"diag_key\"), str):",
                  "        if False:"),
    "nofollow": ("p", "[3]", '                                   "diag_key")   # B answers', '                                   )   # B answers'),
    "nomask": ("p", "[3]", '    ("wdtt.*.diag_key",    "wdtt_diag_key"),\n', ""),
    "nomirror": ("p", "[3]", '                    _inst.setdefault("diag_key", gen_wdtt_diag_key())   # panel-owned: the node writes it at its next pass',
                 '                    pass'),
    "noreclaim": ("p", "[3]", '            inst.setdefault("diag_key", gen_wdtt_diag_key())   # panel-owned, like every WDTT record\'s (wdtt_fill_diag_keys)',
                  '            pass'),
    "notransfer": ("p", "[3]", "            wdtt_fill_diag_keys(newrec)      # a panel before 1.8.12", "            pass      # a panel before 1.8.12"),
    "nomint": ("p", "[4]", '        inst.setdefault("diag_key", gen_wdtt_diag_key())   # panel-owned, never from the body', '        pass   # panel-owned, never from the body'),
    "noview": ("p", "[4]", '                                                                   "diag_key") if k in ov}', '                                                                   ) if k in ov}'),
    "subdk": ("s", "[5]", '"dk": (inst.get("diag_key") or "") if (inst.get("fork") or "") == "qwdtt" else "",', '"dk": inst.get("diag_key") or "",'),
    "dkorder": ("t", "[5]", '      if (w.dk) q.push("dk=" + encodeURIComponent(w.dk));\n', ""),
    "vkopt": ("t", "[5]", 'vkOptional: cid === "qwdtt" && teams, enc: enc,', 'vkOptional: (cid === "qwdtt" || cid === "qwdttleg") && teams, enc: enc,'),
    "vkver": ("t", "[5]", 'vkOptional: cid === "qwdtt" && teams, enc: enc,', 'vkOptional: cid === "qwdtt", enc: enc,'),
    "spadk": ("u", "[5]", '  return (fork === "qwdtt" && typeof c.diag_key === "string") ? c.diag_key : "";',
              '  return (c.fork === "qwdtt" && typeof c.diag_key === "string") ? c.diag_key : "";'),
    "subver": ("j", "[5]", 'version: (wga && wga.pinned) ? wga.tag : "",', "version: wd.version,"),   # verify F21: the server's version, any fork
    "cardver": ("u", "[5]", '    version: (rb.fork === "qwdtt" || rb.fork === "wdttplus") ? (rb.version || "") : "",', '    version: rb.version || "",'),   # verify F21
    "subwarn": ("j", "[5]", "        if (wart.vkMissing && !wart.vkOptional) {", "        if (wart.vkMissing) {"),
    "cardnote": ("u", "[5]", "  const vkNote = (dc.art && dc.art.vkOptional) ? null\n    : (dc.art && dc.art.vkMissing)", "  const vkNote = (dc.art && dc.art.vkMissing)"),
}
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else ""
SECTION = [""]
FAILS = []
def section(s):
    SECTION[0] = s; print(s, flush=True)
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:300]) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append((SECTION[0], name))

TMP = tempfile.mkdtemp(prefix="wdtt-diag-key-")
OPEN = urllib.request.build_opener(urllib.request.ProxyHandler({})).open   # never a desktop proxy for 127.0.0.1 (review F13)
FILES = {"n": NODED, "p": SERVER, "s": SUB, "t": os.path.join(ROOT, "turn-artifacts.js"),
         "u": os.path.join(ROOT, "js", "peer-ui.js"), "j": os.path.join(ROOT, "sub.js")}
def planted(which):
    path = FILES[which]
    src = open(path, encoding="utf-8").read()
    if MODE and PLANTS[MODE][0] == which:
        old, new = PLANTS[MODE][2], PLANTS[MODE][3]
        assert src.count(old) == 1, "plant anchor for %s matched %d times — this run would measure nothing" % (MODE, src.count(old))
        src = src.replace(old, new)
    p = os.path.join(TMP, which + "-" + os.path.basename(path))
    open(p, "w", encoding="utf-8").write(src)
    return p, src
def load(path, name):
    os.environ["SWG_NO_REEXEC"] = "1"
    ld = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    try:
        ld.exec_module(m)
    except SystemExit:
        pass
    return m

NODED_P, _ = planted("n")
SERVER_P, _ = planted("p")
SUB_P, _ = planted("s")
TA_P, _ = planted("t")
_, PEERUI = planted("u")
_, SUBJS = planted("j")
N = load(NODED_P, "swgnoded_dk")

TOK = base64.urlsafe_b64encode(bytes(range(32))).decode().rstrip("=")          # a fixed 43-char key
TOK2 = base64.urlsafe_b64encode(bytes(range(100, 132))).decode().rstrip("=")
HEX, HEX2 = bytes(range(32)).hex(), bytes(range(100, 132)).hex()

# ── the node's sandbox (docker shape: a server is a supervised child process; nothing reaches systemd or the network) ──
N.NODE_KIND = "docker"
N.WDTT_ROOT = os.path.join(TMP, "wdtt"); N.WDTT_BIN_DIR = N.WDTT_ROOT + "/.bin"; N.WDTT_RECORD = os.path.join(TMP, "wdtt.json")
N._turn_arch = lambda: "amd64"
N._turn_arch_ok = lambda: True
N._wdtt_argv = lambda inst, binp: [binp, N._wdtt_dir(inst["iface"])]
N._wdtt_takes_dns = lambda fork, force=False: None
N._wdtt_adopted_users = lambda *a, **k: {}
N._wdtt_env_drifted = lambda *a, **k: False
N.bind_heal_due = lambda *a, **k: False
N._csqtt_scan_ok = lambda: True
N._wdtt_foreign_pid = lambda iface: None
def _guard(cmd, *a, **k):
    if "link" in str(cmd) and "del" in str(cmd):
        raise AssertionError("the test reached a link delete: " + str(cmd))
    class R: returncode, stdout, stderr = 0, "", ""
    return R()
N.host_sh = _guard
# A server that keeps what diag.key held when it started, and counts the HUPs it gets (it re-reads on one, as ours does).
SRV = ("#!/bin/sh\ncp \"$1/diag.key\" \"$1/at-start.key\" 2>/dev/null\ntrap 'echo hup >> \"$1/hups\"' HUP\n"
       "while :; do sleep 0.1; done\n")
def fake_fetch(fork, inst, binshared, ver=None):
    os.makedirs(os.path.dirname(binshared), exist_ok=True)
    open(binshared, "w").write(SRV); os.chmod(binshared, 0o755)
    return ""
N._wdtt_fetch_bin = fake_fetch
def base_inst(iface, fork, **kw):
    return dict({"iface": iface, "fork": fork, "wg_addr": "10.66.70.1/24", "listen": "0.0.0.0:56000", "wg_port": 56001,
                 "max_passwords": 200, "panel_managed": True, "pw_seen": True, "password": "owner-pw",
                 "passwords": {"pw1": {}}, "ver": "v-" + fork}, **kw)
def lay(iface, fork, **kw):
    d = N._wdtt_dir(iface); N._wdtt_docker_stop(iface); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    slot = N._wdtt_bin_shared(fork)
    if not os.path.exists(slot):
        fake_fetch(fork, {}, slot); N._wdtt_write_ver(fork, "v-" + fork)
    N._csqtt_relink(d + "/server", slot)
    json.dump({"main_password": "owner-pw", "passwords": {"pw1": {}}, "devices": {}}, open(d + "/passwords.json", "w"))
    inst = base_inst(iface, fork, **kw)
    open(d + "/wdtt.env", "w").write(N._wdtt_env_text(inst))
    open(d + "/desired.json", "w").write(N._wdtt_desired_body(inst["passwords"]) + "\n")
    N._wdtt_docker_start(inst)
    return inst
def want_of(inst, **kw):
    w = {k: v for k, v in inst.items() if k not in ("panel_managed", "pw_seen", "password", "iface")}
    w.update(kw); return w
def hups(iface, settle=0.6):
    time.sleep(settle)
    try:
        return open(N._wdtt_dir(iface) + "/hups").read().count("hup")
    except OSError:
        return 0
def keyfile(iface):
    try:
        return open(N._wdtt_dir(iface) + "/diag.key").read()
    except OSError:
        return None
def stop_all():
    for i in list(N._WDTT_PROCS):
        N._wdtt_docker_stop(i)

PANEL = {"proc": None}
try:
    section("[1] the node's writer")
    d1 = os.path.join(TMP, "w1"); os.makedirs(d1)
    q = {"fork": "qwdtt", "diag_key": TOK}
    wrote = N._wdtt_write_diag_key(d1, q)
    p1 = os.path.join(d1, "diag.key")
    check("a qWDTT server's record → diag.key is the key's 32 bytes in hex + a newline (what the server reads)",
          wrote is True and os.path.exists(p1) and open(p1).read() == HEX + "\n", (wrote, os.path.exists(p1) and open(p1).read()))
    check("…mode 0600 (the server chmods it so too)", os.path.exists(p1) and stat.S_IMODE(os.stat(p1).st_mode) == 0o600,
          os.path.exists(p1) and oct(os.stat(p1).st_mode))
    check("an equal file is left alone (returns False, so no HUP)", N._wdtt_write_diag_key(d1, q) is False)
    check("a changed key rewrites it", N._wdtt_write_diag_key(d1, {"fork": "qwdtt", "diag_key": TOK2}) is True
          and open(p1).read() == HEX2 + "\n", open(p1).read() if os.path.exists(p1) else None)
    d2 = os.path.join(TMP, "w2"); os.makedirs(d2)
    for f in ("amurcanov", "ildarmaga", "wdttplus"):
        check("a %s server: no file (only qWDTT reads one)" % f, N._wdtt_write_diag_key(d2, {"fork": f, "diag_key": TOK}) is False
              and not os.path.exists(os.path.join(d2, "diag.key")))
    # "!"*11 + 32 letters: 43 chars, but the decoder skips what is not base64 and leaves 24 bytes — only the length check stops it
    for bad in ("", "short", TOK[:-1], TOK + "A", "!" * 11 + "A" * 32, 7, None):
        check("a bad key %r writes nothing" % (bad if not isinstance(bad, str) else bad[:12]),
              N._wdtt_write_diag_key(d2, {"fork": "qwdtt", "diag_key": bad}) is False and not os.path.exists(os.path.join(d2, "diag.key")))
    check("no key on the record (an older panel) → nothing", N._wdtt_write_diag_key(d2, {"fork": "qwdtt"}) is False
          and not os.path.exists(os.path.join(d2, "diag.key")))

    section("[2] the node's reconcile")
    q = lay("lo", "qwdtt")
    N._wdtt_save({"lo": dict(q)})
    time.sleep(0.3)
    N.reconcile_wdtt({"lo": want_of(q, diag_key=TOK)})
    check("a running qWDTT server: the pass writes diag.key", keyfile("lo") == HEX + "\n", keyfile("lo"))
    check("…and HUPs it once (our build re-reads the file on a HUP)", hups("lo") == 1, hups("lo", 0))
    N.reconcile_wdtt({"lo": want_of(q, diag_key=TOK)})
    check("the next pass: no write, no HUP (it settles)", hups("lo") == 1 and keyfile("lo") == HEX + "\n", (hups("lo", 0), keyfile("lo")))
    N.reconcile_wdtt({"lo": want_of(q, diag_key=TOK2)})
    check("a new key on the record: rewritten and HUPed again", keyfile("lo") == HEX2 + "\n" and hups("lo") == 2, (keyfile("lo"), hups("lo", 0)))
    stop_all()
    a = lay("lo", "amurcanov")
    N._wdtt_save({"lo": dict(a)})
    time.sleep(0.3)
    N.reconcile_wdtt({"lo": want_of(a, diag_key=TOK)})
    check("an amurcanov server with a key on its record: no file and no HUP", keyfile("lo") is None and hups("lo") == 0,
          (keyfile("lo"), hups("lo", 0)))
    stop_all()
    shutil.rmtree(N._wdtt_dir("lo"), ignore_errors=True)
    err = N._wdtt_install(dict(base_inst("lo", "qwdtt"), diag_key=TOK))
    time.sleep(0.6)
    seen = None
    with contextlib.suppress(OSError):
        seen = open(N._wdtt_dir("lo") + "/at-start.key").read()
    check("an install writes it BEFORE the first start (the server reads it only at start)", err == "" and seen == HEX + "\n", (err, seen))
    stop_all()
    # A switch repoints the server by _wdtt_put_fork and then starts it: the key must be there by then (review F7) — the
    # reconcile's own write runs for the fork that ran, so before this the first start on qWDTT minted a key of its own.
    a = lay("sw", "amurcanov"); N._wdtt_docker_stop("sw")
    with contextlib.suppress(OSError):
        os.remove(N._wdtt_dir("sw") + "/diag.key")
    N._wdtt_put_fork(dict(a, diag_key=TOK), "qwdtt")
    check("a switch onto qWDTT: diag.key is written as the server is repointed, before it starts there",
          keyfile("sw") == HEX + "\n", keyfile("sw"))
    with contextlib.suppress(OSError):
        os.remove(N._wdtt_dir("sw") + "/diag.key")
    N._wdtt_put_fork(dict(a, diag_key=TOK), "wdttplus")
    check("…a switch onto another fork: none", keyfile("sw") is None, keyfile("sw"))

    section("[3] the panel's parts")
    P = load(SERVER_P, "swgpanel_dk")
    k = P.gen_wdtt_diag_key()
    raw = base64.urlsafe_b64decode(k + "=") if isinstance(k, str) and len(k) == 43 else b""
    check("the key: 43 chars of base64url, 32 random bytes — the link's dk= form, what the 1.5.1 app decodes",
          len(raw) == 32 and re.fullmatch(r"[A-Za-z0-9_-]{43}", k or "") is not None and P.gen_wdtt_diag_key() != k, k)
    np_ = os.path.join(TMP, "nodes-m.json")
    json.dump({"n1": {"id": "n1", "wdtt": {"wq": {"fork": "qwdtt"}, "wa": {"fork": "amurcanov", "diag_key": "kept-as-is"}}},
               "n2": {"id": "n2"}, "n3": {"id": "n3", "wdtt": {}}}, open(np_, "w"))
    P.migrate_wdtt_diag_keys(np_)
    m1 = json.load(open(np_))
    wq = m1["n1"]["wdtt"]["wq"].get("diag_key")
    check("the migration mints a key for a record without one (any fork)", isinstance(wq, str) and len(wq) == 43, m1["n1"]["wdtt"]["wq"])
    check("…keeps the key a record has", m1["n1"]["wdtt"]["wa"].get("diag_key") == "kept-as-is", m1["n1"]["wdtt"]["wa"])
    st0 = os.stat(np_)
    P.migrate_wdtt_diag_keys(np_)
    st1 = os.stat(np_)
    check("…and a second run saves nothing", (st0.st_ino, st0.st_mtime_ns) == (st1.st_ino, st1.st_mtime_ns) and json.load(open(np_)) == m1)
    fo = next(kd for kd in P._FO_KINDS if getattr(kd, "fam", "") == "wdtt")
    bov = {"iface": "wq", "diag_key": "b-own"}
    fo.follow(bov, {"fork": "qwdtt", "diag_key": "a-key", "listen": "1.2.3.4:56000"})
    check("a failover copy follows its primary's key (after a repoint B answers the links' dk=)", bov.get("diag_key") == "a-key", bov)
    rec = {"id": "n9", "wdtt": {"w1": {"fork": "qwdtt"}, "w2": {"fork": "wdttplus", "diag_key": "kept"}}, "csqtt": {"c1": {}}}
    n_ = P.wdtt_fill_diag_keys(rec)
    check("wdtt_fill_diag_keys: mints what a node's WDTT records lack, keeps what they have, leaves csqtt alone",
          n_ == 1 and len(rec["wdtt"]["w1"].get("diag_key") or "") == 43 and rec["wdtt"]["w2"]["diag_key"] == "kept"
          and "diag_key" not in rec["csqtt"]["c1"] and P.wdtt_fill_diag_keys(rec) == 0, (n_, rec))
    PSRC = open(SERVER_P, encoding="utf-8").read()
    def minted_before(store_line, back=3):
        i = PSRC.find(store_line)
        return i >= 0 and "diag_key" in "\n".join(PSRC[:i].splitlines()[-back:])
    check("the T-18 mirror mints a key for a WDTT server it records (a restored nodes.json, a lost record)",
          minted_before('                node.setdefault(_rkey, {})[_tifn] = _inst\n')
          and 'if _rkey == "wdtt":\n                    _inst.setdefault("diag_key", gen_wdtt_diag_key())' in PSRC)
    check("/api/turn/reclaim mints one for a reclaimed WDTT server",
          minted_before('        nodes[nid].setdefault(fam, {})[iface] = inst      # …and only NOW does the panel claim it')
          and 'if fam == "wdtt":\n            inst.setdefault("diag_key", gen_wdtt_diag_key())' in PSRC)
    check("a transfer's arrival fills the arriving node's (a panel before 1.8.12 sends none)",
          "            wdtt_fill_diag_keys(newrec)" in PSRC and minted_before("            nodes[a_nid] = newrec\n", 2))
    masked = json.dumps(P._fp_mask({"wdtt": {"wq": {"fork": "qwdtt", "diag_key": TOK}}}))
    check("the transfer baseline never holds it in clear (_FP_SECRET_PATHS)", TOK not in masked and "secret:" in masked, masked[:200])

    section("[4] a real panel")
    def free_port():
        so = socket.socket(); so.bind(("127.0.0.1", 0)); p = so.getsockname()[1]; so.close(); return p
    state = os.path.join(TMP, "state"); os.makedirs(state); stats = os.path.join(TMP, "stats"); os.makedirs(stats)
    NODES = os.path.join(state, "nodes.json")
    json.dump({"n1": {"id": "n1", "name": "n1", "links": {}, "ifaces": {},
                      "wdtt": {"wdtt1": {"fork": "qwdtt", "listen": "0.0.0.0:56100", "wg_addr": "10.66.81.1/24", "wg_port": 56101,
                                         "max_passwords": 200, "title": ""}}}}, open(NODES, "w"))
    open(os.path.join(state, "users.json"), "w").write("{}\n")
    fleet = os.path.join(TMP, "fleet.json")
    json.dump({"nodes_path": NODES, "roster_path": os.path.join(state, "users.json"), "stats_dir": stats}, open(fleet, "w"))
    PORT = free_port()
    log = open(os.path.join(TMP, "panel.log"), "w+")
    PANEL["proc"] = subprocess.Popen([sys.executable, SERVER_P], stdout=log, stderr=subprocess.STDOUT,
                                     env={**{k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy")},
                                          "SWG_PANEL_FLEET": fleet, "SWG_PANEL_WEB": ROOT,
                                          "SWG_PANEL_HOST": "127.0.0.1", "SWG_PANEL_PORT": str(PORT), "SWG_PANEL_AUTH": "",
                                          "SWG_PANEL_TLS_CERT": "", "SWG_PANEL_TLS_KEY": "", "SWG_PANEL_STATE_TTL": "0"})
    def req(path, data=None, token=None):
        r = urllib.request.Request("http://127.0.0.1:%d%s" % (PORT, path), data=json.dumps(data).encode() if data is not None else None,
                                   headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
        try:
            with OPEN(r, timeout=30) as resp:
                body = resp.read(); code = resp.status
        except urllib.error.HTTPError as e:
            body = e.read(); code = e.code
        try:
            return code, json.loads(body or b"{}")
        except Exception:
            return code, {"raw": body[:200]}
    for _ in range(150):
        try:
            OPEN("http://127.0.0.1:%d/healthz" % PORT, timeout=2); break
        except Exception:
            if PANEL["proc"].poll() is not None:
                sys.exit("panel exited: " + open(log.name).read()[-2000:])
            time.sleep(0.1)
    def nodes():
        return json.load(open(NODES))
    k1 = (nodes()["n1"]["wdtt"]["wdtt1"]).get("diag_key")
    check("the panel's start minted a key for the server that had none (records made before 1.8.12)",
          isinstance(k1, str) and len(k1) == 43, nodes()["n1"]["wdtt"]["wdtt1"])
    code, r = req("/api/wdtt/set", {"node": "n1", "iface": "wdtt2", "fork": "qwdtt", "listen": "0.0.0.0:56110",
                                    "wg_addr": "10.66.82.1/24", "wg_port": 56111, "raw": False, "diag_key": "from-the-body"})
    k2 = (nodes()["n1"]["wdtt"].get("wdtt2") or {}).get("diag_key")
    check("a new server gets its own key — never one from the request body", code == 200 and isinstance(k2, str) and len(k2) == 43
          and k2 not in (k1, "from-the-body"), (code, r, k2))
    code, r = req("/api/wdtt/set", {"node": "n1", "iface": "wdtt2", "title": "renamed", "diag_key": "from-the-body"})
    check("an edit keeps the key", code == 200 and nodes()["n1"]["wdtt"]["wdtt2"].get("diag_key") == k2, (code, r, nodes()["n1"]["wdtt"]["wdtt2"]))
    st = (req("/api/state")[1].get("data") or {})
    nrec = next((n for n in (st.get("nodes") or []) if n.get("id") == "n1"), {})
    check("/api/state's wdtt_cfg carries each server's key (the SPA builds the links)",
          ((nrec.get("wdtt_cfg") or {}).get("wdtt1") or {}).get("diag_key") == k1
          and ((nrec.get("wdtt_cfg") or {}).get("wdtt2") or {}).get("diag_key") == k2, (nrec.get("wdtt_cfg") or {}))
    tok = req("/api/nodes/rotate", {"id": "n1"})[1]["data"]["token"]
    code, rep = req("/api/node/sync", {"snapshot": {"hostname": "n1", "generated_at": int(time.time()), "noded_version": "t",
                                                    "interfaces": {}, "wdtt": []}}, tok)
    check("the node's sync reply carries it (the node writes diag.key from it)",
          code == 200 and ((rep.get("wdtt") or {}).get("wdtt1") or {}).get("diag_key") == k1
          and ((rep.get("wdtt") or {}).get("wdtt2") or {}).get("diag_key") == k2, (code, {i: (w or {}).get("diag_key") for i, w in (rep.get("wdtt") or {}).items()}))

    section("[5] the links")
    S = load(SUB_P, "swgsub_dk")
    TOKEN = "tok-dk"
    import hashlib
    USERS = {"u1": {"enabled": True, "token_sha": hashlib.sha256(TOKEN.encode()).hexdigest()}}
    ROSTER = {"users": {"u1": {"name": "Anna"}},
              "peers": {"p1": {"id": "p1", "user_id": "u1", "title": "phone", "wdtt_password": "pw1",
                               "targets": [{"node": "n1", "iface": "wq", "type": "wdtt"}, {"node": "n1", "iface": "wa", "type": "wdtt"}]}}}
    DESC = {"n1": {"ifaces": {}, "turn": [], "pub_host": "203.0.113.7", "tver": {}, "tline": {}, "net_carried": []}}
    RECS = {"n1": {"name": "n1", "wdtt": {"wq": {"fork": "qwdtt", "listen": "0.0.0.0:56000", "diag_key": TOK},
                                          "wa": {"fork": "amurcanov", "listen": "0.0.0.0:56010", "diag_key": TOK2}}}}
    class State:
        def enabled(self): return True
        def subscriptions(self): return {"enabled": True}
        def sub_blobs(self, uid): return {}
    S._shared_read = lambda st: (ROSTER, DESC, USERS, RECS)
    sd = S.read_data(State(), TOKEN) or {}
    dks = {tg["iface"]: (tg.get("wdtt") or {}).get("dk") for po in sd.get("peers", []) for tg in po.get("targets", [])}
    check("the subscription page: a qWDTT server's entry carries its key, another fork's none", dks == {"wq": TOK, "wa": ""}, dks)
    JS = r"""
global.window = global; require(process.argv[1]); const T = global.SWGTurn;
const w = { password: "p&w", endpoint_host: "1.2.3.4", dtls_port: 56000, vk_links: ["https://vk.ru/call/join/h1"], workers: "18", dk: process.argv[2] };
const out = {};
out.q = T.wdttArtifact(w, "qwdtt", "qwdtt").text;
out.nodk = T.wdttArtifact({ ...w, dk: "" }, "qwdtt", "qwdtt").text;
const nohash = { ...w, vk_links: [] };
out.qwdtt = T.wdttArtifact(nohash, "qwdtt", "qwdtt"); out.leg = T.wdttArtifact(nohash, "qwdtt", "qwdttleg");
out.withHash = T.wdttArtifact(w, "qwdtt", "qwdttleg");
out.other = T.wdttArtifact(nohash, "wdtt", "wdttapp");
out.ver = ["1.4.4-2", "v1.4.4", "1.4.3-4", "1.5.1-1", "v1.5.1", "2.0.0", "", "junk"].map(v => !!T.wdttArtifact({ ...nohash, version: v }, "qwdtt", "qwdtt").vkOptional);
console.log(JSON.stringify({ q: out.q, nodk: out.nodk,
  qv: [out.qwdtt.vkMissing, !!out.qwdtt.vkOptional], lv: [out.leg.vkMissing, !!out.leg.vkOptional],
  hv: [out.withHash.vkMissing, !!out.withHash.vkOptional], ov: [out.other.vkMissing, !!out.other.vkOptional], ver: out.ver }));
"""
    pr = subprocess.run(["node", "-e", JS, TA_P, TOK], capture_output=True, text=True, timeout=60)
    try:
        o = json.loads(pr.stdout.strip().splitlines()[-1])
    except Exception:
        o = {}
    check("node ran the encoder", bool(o), pr.stderr[-300:])
    if o:
        check("the qwdtt:// link carries dk= before port=, the password last and as typed",
              o["q"] == "qwdtt://config?peer=1.2.3.4%3A56000&hashes=h1&workers=18&dk=" + TOK + "&port=9000&pass=p&w", o["q"])
        check("…and no dk= without a key (another fork's server, an older record)", "dk=" not in o["nodk"]
              and o["nodk"].endswith("&port=9000&pass=p&w"), o["nodk"])
        check("no hash at all: qWDTT is told it needs none (vkOptional), the fact itself kept (vkMissing)", o["qv"] == [True, True], o["qv"])
        check("…qWDTT Legacy (the same encoder, no VK Teams mode) still needs one", o["lv"] == [True, False], o["lv"])
        check("…with a hash nothing is missing", o["hv"] == [False, False], o["hv"])
        check("…another app's encoder unchanged (no vkOptional)", o["ov"] == [True, False], o["ov"])
        check("…a qWDTT app of a 1.4 release needs a hash: no vkOptional there (review F2);"
              " 1.5+, or no version (the latest app), keeps it", o.get("ver") == [False, False, False, True, True, True, True, True], o.get("ver"))
    m = re.search(r"\nfunction wdttDiagKey\(nrec, iface, fork\) \{\n.*?\n\}\n", PEERUI, re.S)
    JS2 = (m.group(0) if m else "function wdttDiagKey(){ return 'missing'; }") + r"""
const n = { wdtt_cfg: { q: { fork: "qwdtt", diag_key: "KQ" }, a: { fork: "wdttplus", diag_key: "KA" }, x: { fork: "qwdtt" } } };
console.log(JSON.stringify([wdttDiagKey(n, "q", "qwdtt"), wdttDiagKey(n, "a", "qwdtt"), wdttDiagKey(n, "q", "wdttplus"),
                            wdttDiagKey(n, "x", "qwdtt"), wdttDiagKey({}, "q", "qwdtt"), wdttDiagKey(null, "q", "qwdtt")]));
"""
    pr2 = subprocess.run(["node", "-e", JS2], capture_output=True, text=True, timeout=60)
    got = (pr2.stdout.strip().splitlines() or [""])[-1]
    check("the operator's link: the key by the fork that RUNS — a failed switch away from qWDTT still carries it, a"
          " server not yet on qWDTT none (review F8)", got == json.dumps(["KQ", "KA", "", "", "", ""]).replace(" ", ""), (got, pr2.stderr[-200:]))
    ain = PEERUI[PEERUI.index("export function wdttArtInput("):]
    ain = ain[:ain.index("\n}\n")]
    check("…wdttArtInput passes the running fork, and the running build only of a server whose own app it pins (qWDTT, and"
          " TARVIS since card tarvis-22) — another fork's server hands out the latest qWDTT app, whatever its own version (verify F21)",
          'dk: wdttDiagKey(nrec, t.iface, rb.fork || "amurcanov"),' in ain
          and 'version: (rb.fork === "qwdtt" || rb.fork === "wdttplus") ? (rb.version || "") : "",' in ain, ain[-400:])
    wcell = SUBJS[SUBJS.index("      } else if (it.wdtt) {"):]
    wcell = wcell[:wcell.index("        // \"Get the app\" direct-download row")]
    check("the sub page's WDTT cell passes the key, the client id and the release of the app it hands out (its pin, else"
          " none = the latest: verify F21 F22), and warns only when the app needs a VK hash",
          "dk: wd.dk,\n" in wcell and 'version: (wga && wga.pinned) ? wga.tag : "",' in wcell and "wasClient, wga && wga.cid)" in wcell and "if (wart.vkMissing && !wart.vkOptional) {" in wcell, wcell[-400:])
    card = PEERUI[PEERUI.index("export function TargetCardWdtt("):]
    card = card[:card.index("\n}\n")]
    check("the WDTT device card: no VK note at all for an app that needs no hash (no false «fallback link» either)",
          re.search(r"const vkNote = \(dc\.art && dc\.art\.vkOptional\) \? null\n", card) is not None, card[:200])
    cfg = PEERUI[PEERUI.index("export function wdttClientCfg("):]
    cfg = cfg[:cfg.index("\n}\n")]
    check("…the client id reaches the encoder", "SWGTurn.wdttArtifact(wIn, enc, cid)" in cfg, cfg[-300:])
finally:
    with contextlib.suppress(Exception):
        stop_all()
    if PANEL["proc"]:
        PANEL["proc"].terminate()
        with contextlib.suppress(Exception): PANEL["proc"].wait(timeout=10)
    shutil.rmtree(TMP, ignore_errors=True)

if MODE:
    secs = PLANTS[MODE][1] if isinstance(PLANTS[MODE][1], tuple) else (PLANTS[MODE][1],)
    hit = [n for s, n in FAILS if s.startswith(secs)]
    stray = sorted({s.split(" ")[0] for s, n in FAILS if not s.startswith(secs)})
    print("\nperturb %s: %s" % (MODE, ("NOT caught by " + "/".join(secs)) if not hit
          else ("ALSO red outside its section(s): " + ", ".join(stray)) if stray else ("RED on " + "/".join(secs) + " as expected")))
    sys.exit(0 if hit and not stray else 1)
print("\n" + ("ALL PASS" if not FAILS else "%d FAIL: %s" % (len(FAILS), FAILS)))
sys.exit(1 if FAILS else 0)
