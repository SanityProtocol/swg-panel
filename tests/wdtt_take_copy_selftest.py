#!/usr/bin/env python3
"""Self-test — a WDTT take-over's copy is whole or nothing, wherever it is cut (1.8.14 card 17d, docs/WDTT-TAKEOVER-COPY-1814-CARD.md).

The old server's files were copied one by one into the folder ours runs from, the key first, and a key there is what the rest of the
node reads as «its data is here». Now: a folder beside it, checked there, one rename.

The real reconcile_wdtt, seed, copy, record and SQLite run on real folders. The old server is a file that says «running»; our install
puts a key there when none is there, as the real server does. Before EVERY step of the take-over (a file copied, written to disk,
renamed, removed, the record saved, the old server stopped) the node is killed for real (a forked child, os._exit), or that step finds
the disk full. Then the node syncs on.

  [1] killed at any step: our folder never holds a key without its users, and in the end ours runs with the old server's key, all its
      users and its owner password; also when an earlier server had left its folder there, for an ordinary take-over (which stops the
      old server) and for what an older node left (whose old server the operator stops), and when the old server ends right after the kill
  [2] the disk full at any step: the same end, and until then the folder is as it was, nothing of the try beside it
  [3] that server's folder goes in the middle: not a copy without users, never an earlier server's key
  [4] an earlier server's journals and an earlier try's rest are not played into the new database
  [5] the database: the users only in its journal come along; one that is damaged refuses a server whose users are in it, and holds
      no other one up
  [6] a server that runs from our own folder: nothing copied or renamed under it
  [7] Docker: a file the host lists and that does not arrive fails the copy; one that is a link comes as the file it names
  [8] a server that was ours already is an ordinary one, whatever of its folder was lost: nothing comes from the folder it was once
      taken from, and what is left of its own stays
  [9] what the review of 12-29 found: a first start that fails keeps the copied users; a stopped server's users under another picked
      fork; a named key file beside our own folder; a process scan or start options that cannot be read; an earlier request's copy;
      a folder that goes before the listing; a program still to come; a folder of ours that is a link; the record on disk first
  [11] the rule itself: no key of ours and a folder the panel names → its key, whoever runs, whatever failed before; a look that failed
      decides nothing; the owner password read once is kept; another server on the name gives nothing
  [12] a node installed anew: users deleted since never come back, also when the first try is cut or all of them were deleted; a take-over
      of which the panel kept only the key file's path; another key than the one the panel saw on this server is refused
  [10] what the verify found: a request the panel ended, the old server running on: never a new key; a server in our own folder keeps its
      owner password through a kill at any step; the named key is never readable by others, nor left half-written

Run: python3 tests/wdtt_take_copy_selftest.py        (0 = pass)
     --plant direct|early|nonote|noback|late|nowal|rest|need|own|list|mark|prev|named|scan|flags|at|keyless|wait|link|deref|unsynced|
             ownnote|private|escape|ours|gone|unread|other|early_pw|notepw|users|nokey|
             firstsay|folder|asksay|stubsay|hadnone|pathonly|anykey|judged
             the defect it names, planted → RED
"""
import contextlib, importlib.machinery, importlib.util, io, json, os, shutil, sqlite3, subprocess, sys, tempfile, threading, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else ""
PLANTS = {
    # copied into our folder file by file
    "direct":  ('        os.makedirs(new); os.chmod(os.path.dirname(new), 0o700)\n',
                '        os.makedirs(dst, exist_ok=True); new = dst\n'),
    # the key put into place before the rest
    "early":   ('                 and (users or not fn.startswith(("panel.db", "passwords.json")))]\n',
                '                 and (users or not fn.startswith(("panel.db", "passwords.json")))]\n'
                '        os.makedirs(dst, exist_ok=True); shutil.copy2(os.path.join(src, "wg-keys.dat"), dst)\n'),
    # what the copy knows beside its files is not kept
    "nonote":  ('    if _note.get("from") != dormant_src: _note = {}', '    _note = {}'),
    # the folder that was set aside does not go back
    "noback":  ('            if n.endswith(".was") and not os.path.lexists(home):', '            if False:'),
    # what is there is asked again at each file's turn
    "late":    ('        for fn in names:\n            shutil.copy2(', '        for fn in [x for x in _WDTT_TAKE_FILES if x in names]:\n            if os.path.isfile(os.path.join(src, fn)): shutil.copy2('),
    "nowal":   ('"panel.db-wal", "panel.db-shm", "dtls-cert.pem", "dtls-key.pem")\n\ndef _wdtt_take_dirs', '"dtls-cert.pem", "dtls-key.pem")\n\ndef _wdtt_take_dirs'),
    "rest":    ('    _wdtt_take_clean()\n    _FETCH_WATCH["wdtt"] = {}\n', '    _FETCH_WATCH["wdtt"] = {}\n'),
    "need":    ('            if need_db or "passwords.json" not in names:', '            if need_db:'),
    "own":     ('    with contextlib.suppress(OSError): own = os.path.samefile(src, dst)\n', ''),
    "list":    ('        if _miss:\n', '        if False:\n'),
    "mark":    ('_ours = bool(prev.get("since_1814"))\n', '_ours = False\n'),
    "ours":    ('_left = bool(not _ask and not _ours and unit_missing', '_left = bool(not _ask and unit_missing'),
    "gone":    ('_left = bool(not _ask and not _ours and unit_missing', '_left = bool(not _ask and not _ours and (prev or _wdtt_foreign_pid(iface)) and unit_missing'),
    "unread":  ('    if _r.returncode:                                  # not', '    if False:                                  # not'),
    "other":   ('        probe = None                                   # another', '        pass                                   # another'),
    "early_pw": ('                        if _left and inst.get("password"):', '                        if False:'),
    "notepw":  ('            pw = (_cut.get("password") or prev', '            pw = (prev'),
    "users":   ('users=_all, pub=', 'users=True, pub='),
    "firstsay": ('d["take_users"] for d in (_said, prev) if', 'd["take_users"] for d in () if'),
    "folder":  ('_said = _cut if _cut.get("from") == (inst.get("adopt_config_dir") or "").strip() else {}', '_said = _cut'),
    "asksay":  ('_all = _ask or next(', '_all = next('),
    "stubsay": ('"take_users": _all}, password=', '}, password='),
    "hadnone": ('or not (inst.get("passwords") or _was.get("users"))))', 'or not inst.get("passwords")))'),
    "pathonly": ('    if not probe and not dormant_src and not idpath and not _note:', '    if not probe and not dormant_src and not _note:'),
    "anykey":  ('    if pub and pub.rstrip("=") not in', '    if False and pub.rstrip("=") not in'),
    "judged":  ('open(idpath if in_ours else os.path.join(src, "wg-keys.dat"))', 'open(_keyf)'),
    "nokey":   ('                _none = bool(_left and', '                _none = bool(False and'),
    "ownnote": ('            _wdtt_put(dst + "/take.json", json.dumps(note).encode())', '            pass'),
    "private": ('os.O_TRUNC, 0o600), "wb")', 'os.O_TRUNC, 0o644), "wb")'),
    "escape":  ('[ -z \\"$R\\" ] || H=; }', '[ -z \\"$R\\" ] || true; }'),
    "prev":    ('have[iface] = dict(have[iface], restart=', 'have[iface] = dict(prev, restart='),
    "named":   ('    if own or in_ours:\n', '    if own:\n'),
    "scan":    ('    if not probe and not _csqtt_scan_ok():             # it may', '    if False:             # it may'),
    "flags":   ('        if not _wdtt_is_server(flags):                 # copied', '        if False:                 # copied'),
    "at":      ('        if _k[1] in (b"", _k[0]): note', '        if True: note'),
    "keyless": ('        if not _wdtt_identity_ok(os.path.join(new, "wg-keys.dat")):', '        if False:'),
    "wait":    ('    if stop and not os.path.exists(_bs):', '    if not os.path.exists(_bs):'),
    "link":    ('            elif os.path.islink(d): os.unlink(d)', '            elif False: pass'),
    "deref":   ('&& H=h &&', '&& H= &&'),
    "unsynced": ('                    _fsync_path(WDTT_RECORD); _fsync_path(os.path.dirname(WDTT_RECORD)); os.remove(', '                    os.remove('),
}
FAILS = []
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:600]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)

TMP = tempfile.mkdtemp(prefix="takecopy-")
src = open(os.path.join(ROOT, "swg-noded"), encoding="utf-8").read().replace("/tmp/swg-wdtt-adopt", TMP + "/stage")
if PLANT:
    a, b = PLANTS[PLANT]
    assert src.count(a) == 1, "plant anchor not unique/absent — this run would measure nothing: " + PLANT
    src = src.replace(a, b)
prog = os.path.join(TMP, "swg-noded"); open(prog, "w", encoding="utf-8").write(src)
os.environ["SWG_NODED_STATE"] = os.path.join(TMP, "state")
ld = importlib.machinery.SourceFileLoader("takecopy_noded", prog)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
ld.exec_module(N)
sys.excepthook, threading.excepthook = sys.__excepthook__, threading.__excepthook__
N._LOG_STREAM = io.StringIO(); N._LOG_JOURNAL = False; N.NODE_KIND = "baremetal"

W = os.path.join(TMP, "w"); THEIRS = W + "/theirs"; OURS = W + "/ours/wdtt7"; TAKE = W + "/ours/.take"; UP = W + "/running"
N.WDTT_ROOT = W + "/ours"; N.WDTT_BIN_DIR = W + "/ours/.bin"; N.WDTT_RECORD = W + "/etc/wdtt.json"
KEY = lambda w: "\n".join(__import__("base64").b64encode((w + str(i)).ljust(32, ".").encode()).decode() for i in range(4)) + "\n"
up = lambda: os.path.exists(UP)
FL = {"iface": "wdtt7", "config-dir": THEIRS, "password": "ownerpw", "listen": "0.0.0.0:56070", "wg-port": "56071", "_server": True}
KIND = {"fork": "ildarmaga"}; CLK = [1000.0]
def down(*a): os.remove(UP)
N._wdtt_procs = lambda: [(5150, dict(FL))] if up() else []
N._wdtt_cmdline_flags = lambda pid: dict(FL) if up() else {}
N._wdtt_is_server = lambda f: bool(f.get("_server")); N._wdtt_iface_of = lambda f: f.get("iface") or "wdtt0"
N.wdtt_foreign_probe = lambda i: {"pid": 5150, "config_dir": THEIRS, "fork": KIND["fork"], "has_identity": os.path.exists(THEIRS + "/wg-keys.dat")} if up() else None
N._wdtt_hostproc_flush = lambda *a, **k: None; N._csqtt_scan_ok = lambda: True; N._wdtt_unit_of_pid = lambda *a: ""; N._csqtt_container_of = lambda pid: ("", "")
N._pid_alive = lambda pid: up(); N._proc_cfg_root = lambda pid, *a: ""
N.run = lambda a, **k: types.SimpleNamespace(returncode=0, stdout="", stderr="")
N.host_sh = lambda c, **k: types.SimpleNamespace(returncode=0, stdout="", stderr="")
N._wdtt_valid = lambda inst: True; N._wdtt_have_bin = lambda *a, **k: ""
binp = TMP + "/program"; open(binp, "w").close(); N._wdtt_bin_shared = lambda fk: binp
N._wdtt_present = lambda i: os.path.exists(OURS + "/server"); N._unit_active = lambda s: "active"
N._wdtt_unit_drifted = N._wdtt_params_changed = N._wdtt_env_drifted = N._wdtt_desired_changed = lambda *a, **k: False
def install(inst):
    os.makedirs(OURS, exist_ok=True)
    if not os.path.exists(OURS + "/wg-keys.dat"): open(OURS + "/wg-keys.dat", "w").write(KEY("NEW"))
    open(OURS + "/server", "w").close(); return ""
N._wdtt_install = install
N.time = types.SimpleNamespace(**{k: getattr(N.time, k) for k in dir(N.time) if not k.startswith("__")}); N.time.monotonic = lambda: CLK[0]; N.time.sleep = lambda s: None

def db(path, users, wal=False):
    """ildarmaga's store; wal: the users are in the journal only, as beside a running server."""
    c = sqlite3.connect(path)
    if wal: c.execute("PRAGMA journal_mode=WAL"); c.execute("PRAGMA wal_autocheckpoint=0")
    c.execute("CREATE TABLE wdtt_users (password TEXT, vk_hash TEXT, expires_at INT, is_deactivated INT, comment TEXT)"); c.commit()
    if wal: c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    c.executemany("INSERT INTO wdtt_users VALUES (?, '', 0, 0, '')", [(u,) for u in users]); c.commit()
    if wal:                                                # the files of a server that runs: taken before the close writes them back
        for x in ("", "-wal", "-shm"): shutil.copyfile(path + x, path + x + ".k")
    c.close()
    if wal:
        for x in ("", "-wal", "-shm"): os.replace(path + x + ".k", path + x)
def world(kind="ildarmaga", earlier=False, rec=None, running=True, wal=True):
    shutil.rmtree(W, ignore_errors=True); os.makedirs(THEIRS); os.makedirs(W + "/ours"); os.makedirs(W + "/etc"); KIND["fork"] = kind
    open(THEIRS + "/wg-keys.dat", "w").write(KEY("THEIRS")); N._WDTT_ADOPT_LATER.clear(); N._WDTT_SWITCH_MEMO.clear()
    if kind == "ildarmaga": db(THEIRS + "/panel.db", ["u1", "u2"], wal)
    else: open(THEIRS + "/passwords.json", "w").write(json.dumps({"passwords": {"u1": {}, "u2": {}}}))
    if earlier:
        os.makedirs(OURS); open(OURS + "/wg-keys.dat", "w").write(KEY("EARLIER")); db(OURS + "/panel.db", ["old1"])
    if rec: N._wdtt_save({"wdtt7": dict(rec, iface="wdtt7", panel_managed=True)})
    if running: open(UP, "w").close()
def sync(**kw):
    CLK[0] += 61
    return N.reconcile_wdtt({"wdtt7": {"listen": "0.0.0.0:56070", "wg_port": 56071, "wg_addr": "10.96.0.1/24", "fork": KIND["fork"], "adopt_config_dir": THEIRS, **kw}})
def key():
    try: return next((w for w in ("THEIRS", "EARLIER", "NEW") if open(OURS + "/wg-keys.dat").read() == KEY(w)), "DAMAGED")
    except OSError: return ""
def users(): return sorted(N._wdtt_adopted_users(OURS))
def rec(): return N._wdtt_load().get("wdtt7") or {}
def rest(): return sorted(os.listdir(TAKE)) + ["the folder itself"] if os.path.isdir(TAKE) else []

STEP = {"n": 0, "at": 0, "do": None}
def step(what):
    STEP["n"] += 1
    if STEP["n"] == STEP["at"]: STEP["do"](what)
REAL = {}
def arm(on):
    pts = [(shutil, "copy2"), (os, "rename"), (os, "replace"), (os, "remove"), (os, "fsync"), (os, "makedirs"), (shutil, "rmtree"), (N, "_wdtt_save"), (json, "dump")]
    for m, n in pts:
        if on:
            REAL[(m, n)] = getattr(m, n)
            setattr(m, n, (lambda real, name: lambda *a, **k: (step(name), real(*a, **k))[1])(REAL[(m, n)], n))
        else: setattr(m, n, REAL.pop((m, n)))
def kill(pid, sig): step("stop"); up() and down()
N.os.kill = kill
def killed(at, kw):
    """One sync in a child that ends before its step `at`, as a kill does: nothing after it runs. False = it had fewer steps."""
    pid = os.fork()
    if pid == 0:
        STEP.update(n=0, at=at, do=lambda what: os._exit(77))
        try: arm(True); sync(**kw); os._exit(0)
        except BaseException as e: os.write(2, repr(e).encode()); os._exit(3)
    code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]) if hasattr(os, "waitstatus_to_exitcode") else os.waitpid(pid, 0)[1] >> 8
    if code not in (0, 77): raise RuntimeError("the child ended with %s" % code)
    return code == 77
def full(at, kw):
    def no(what):
        if what in ("copy2", "makedirs", "fsync", "dump"): raise OSError(28, "No space left on device")
    STEP.update(n=0, at=at, do=no); arm(True)
    try: r = sync(**kw)
    finally: arm(False)
    return STEP["n"] >= at, r

LEFT = {"password": "minted by 1.8.13", "adopt_config_dir": THEIRS}
CASES = [("an ordinary take-over", {"adopt_foreign": True, "adopt_at": 1}, None), ("what an older node left", {}, LEFT)]
whole = lambda: key() != "THEIRS" or users() == ["u1", "u2"]
print("[1] killed at every step")
for nm, kw, r0 in CASES:
    for earlier in (False, True) if r0 is None else (False,):
        for ends in (False, True):
            bad, n = [], 0
            while n < 200:
                world(earlier=earlier, rec=r0)
                if not killed(n + 1, kw): break
                n += 1; k0, w0, had = key(), whole(), bool(rec().get("password") == "ownerpw" or N._wdtt_take_note("wdtt7"))
                if ends and up(): down()
                sync(**kw)
                if up(): down()
                sync(**kw); sync(**kw)
                # the owner password is only in the old process: one that ended before the copy was whole took it along
                pw = rec().get("password") == "ownerpw" or (ends and not had)
                if not (w0 and key() == "THEIRS" and users() == ["u1", "u2"] and pw and os.path.exists(OURS + "/server") and not rest() and not os.path.exists(OURS + "/take.json")):
                    bad.append((n, k0, w0, key(), users(), rec().get("password"), rest()))
            check("[1] %s%s%s: %d kills, each ends with its key, its users, its owner password" % (nm, ", an earlier server's folder there" if earlier else "",
                  ", the old server ends too" if ends else "", n), n >= 12 and not bad, (n, bad[:3]))

bad, n = [], 0
while n < 200:
    world(earlier=True)
    if not killed(n + 1, {"adopt_foreign": True, "adopt_at": 1}): break
    n += 1
    if up(): down()
    sync(adopt_config_dir=None); sync(adopt_config_dir=None)
    if key() not in ("EARLIER", "THEIRS") or users() != {"EARLIER": ["old1"], "THEIRS": ["u1", "u2"]}[key()]: bad.append((n, key(), users()))
check("[1] …and the panel no longer asks for it after the kill: the earlier server's folder is whole again, or the new copy is, %d kills" % n, n >= 12 and not bad, (n, bad[:4]))

print("[2] the disk full at every step")
for nm, kw, r0 in CASES:
    for earlier in (False, True) if r0 is None else (False,):
        bad, n, hits = [], 0, 0
        while n < 200:
            world(earlier=earlier, rec=r0); was = (key(), users()); go, r = full(n + 1, kw)
            if not go: break
            n += 1; cut = "No space left" in str(r["errors"]); hits += cut
            same = not cut or key() == "THEIRS" and whole() or (key(), users()) == was and not rest()
            sync(**kw)
            if up(): down()
            sync(**kw)
            if not (same and key() == "THEIRS" and users() == ["u1", "u2"] and rec().get("password") == "ownerpw" and not rest()):
                bad.append((n, r["errors"], same, key(), users(), rec().get("password"), rest()))
        check("[2] %s%s: %d of %d steps cut, the folder as it was, then whole" % (nm, ", an earlier server's folder there" if earlier else "", hits, n), hits >= 5 and not bad, (hits, n, bad[:3]))

print("[3] that server's folder goes in the middle")
bad = []
for kind in ("ildarmaga", "amurcanov"):
    for at in range(1, 5):
        for earlier in (False, True):
            world(kind=kind, earlier=earlier); n = [0]; cp = shutil.copy2
            def gone(s, d, **k):
                r = cp(s, d, **k)
                if str(s).startswith(THEIRS):
                    n[0] += 1
                    if n[0] == at: shutil.rmtree(THEIRS)
                return r
            shutil.copy2 = gone
            try: r = sync(adopt_foreign=True, adopt_at=1)
            finally: shutil.copy2 = cp
            ok = (users() == ["u1", "u2"]) if key() == "THEIRS" else (key() == ("EARLIER" if earlier else "") and not rec() and r["errors"])
            if not ok or not up() and key() != "THEIRS": bad.append((kind, at, earlier, key(), users(), rec(), r))
check("[3] whole, or refused with that server left running and our folder as it was", not bad, bad[:2])

print("[4] nothing of an earlier server or try")
world(earlier=True); os.remove(OURS + "/panel.db"); db(OURS + "/panel.db", ["old1", "old2"], wal=True); open(OURS + "/panel.db-journal", "w").write("x" * 512)
os.makedirs(TAKE + "/wdtt7"); db(TAKE + "/wdtt7/panel.db", ["cut1"], wal=True); open(TAKE + "/wdtt7/passwords.json", "w").write('{"passwords": {"cut2": {}}}')
sync(adopt_foreign=True, adopt_at=1)
check("[4] only the taken-over server's users", key() == "THEIRS" and users() == ["u1", "u2"] and not rest(), (key(), users(), rest()))

print("[5] the database")
world(); ok = "u1" not in open(THEIRS + "/panel.db", "rb").read().decode("latin1"); sync(adopt_foreign=True, adopt_at=1)
check("[5] users that are only in its journal come along", ok and users() == ["u1", "u2"] and sorted(rec().get("adopt_users") or {}) == ["u1", "u2"], (ok, users(), rec()))
world(); [os.remove(THEIRS + "/panel.db" + x) for x in ("-wal", "-shm")]; open(THEIRS + "/panel.db", "w").write("no database at all " * 400)
open(THEIRS + "/passwords.json", "w").write('{"passwords": {"stale": {}}}'); r = sync(adopt_foreign=True, adopt_at=1)
check("[5] damaged, and its users are in it: refused, that server runs on", up() and not rec() and key() == "" and "user store" in str(r["errors"]), (up(), rec(), key(), r))
world(kind="amurcanov"); open(THEIRS + "/panel.db", "w").write("no database at all " * 400); r = sync(adopt_foreign=True, adopt_at=1)
check("[5] damaged, beside a server that does not read it: left out", not up() and key() == "THEIRS" and users() == ["u1", "u2"] and not os.path.exists(OURS + "/panel.db"), (key(), users(), r))

print("[6] it runs from our own folder")
world(); shutil.rmtree(THEIRS); os.makedirs(OURS); open(OURS + "/wg-keys.dat", "w").write(KEY("THEIRS")); db(OURS + "/panel.db", ["u1", "u2"])
ino = lambda: (os.stat(OURS).st_ino, os.stat(OURS + "/panel.db").st_ino, os.stat(OURS + "/wg-keys.dat").st_ino); i0 = ino()
FL["config-dir"] = OURS; probe = N.wdtt_foreign_probe; N.wdtt_foreign_probe = lambda i: dict(probe(i) or {}, config_dir=OURS, has_identity=True) if up() else None
sync(adopt_foreign=True, adopt_at=1, adopt_config_dir=OURS)
check("[6] the same files as before, its users handed up", ino() == i0 and sorted(rec().get("adopt_users") or {}) == ["u1", "u2"] and rec().get("password") == "ownerpw", (ino(), i0, rec()))
N.wdtt_foreign_probe = probe; FL["config-dir"] = THEIRS

print("[7] Docker")
CMD = []; RC = []
def host_sh(c, timeout=30, **k):
    CMD.append(c); r = subprocess.run(["sh", "-c", c.replace("tar -c${H}f", TAR[0]).replace("R=''; P=", ROOTED[0])], capture_output=True, text=True); RC.append(r.returncode); return r
ROOTED = ["R=''; P="]; TAR = ["tar -c${H}f"]; N.NODE_KIND = "docker"; N.host_sh = host_sh; world()
got = N._wdtt_stage_foreign(THEIRS)
check("[7] what is there arrives", got == TMP + "/stage" and sorted(os.listdir(got)) == ["panel.db", "panel.db-shm", "panel.db-wal", "wg-keys.dat"], (got, CMD[-1:]))
check("[7] no such folder: nothing, as before", N._wdtt_stage_foreign(W + "/none") == "")
check("[7] …and it is no failure of the command: the log is not told of it at every try", RC == [0, 0], RC)
world(); open(W + "/cert", "w").write("the certificate"); os.symlink(W + "/cert", THEIRS + "/dtls-cert.pem"); err = got = ""
try: got = N._wdtt_stage_foreign(THEIRS)
except OSError as e: err = str(e)
check("[7] a certificate that is a link arrives as the file it names", got and open(got + "/dtls-cert.pem").read() == "the certificate", (err, got))
box = W + "/box" + THEIRS; os.makedirs(os.path.dirname(box)); shutil.copytree(THEIRS, box, symlinks=True); ROOTED[0] = "R='%s/box'; P=" % W; err = got = ""   # the same folder in a container
try: got = N._wdtt_stage_foreign(THEIRS)
except OSError as e: err = str(e)
ROOTED[0] = "R=''; P="
check("[7] …but a link inside a container is not followed to the host's file of that name: refused, by name", "dtls-cert.pem" in err, (err, got))
TAR[0] = "tar --exclude=panel.db-wal -c${H}f"; world(); err = ""
try: got = N._wdtt_stage_foreign(THEIRS)
except OSError as e: err = str(e)
check("[7] a file that is listed and does not arrive fails the copy, by name", "panel.db-wal" in err, (err, got))
N.NODE_KIND = "baremetal"; N.host_sh = lambda c, **k: types.SimpleNamespace(returncode=0, stdout="", stderr="")

print("[8] a server that was ours already")
OLD = {"password": "ownerpw", "adopt_config_dir": THEIRS, "since_1814": True, "pw_seen": True}
world(rec=OLD, running=False); r = sync(passwords={"n1": {}, "u1": {}})
check("[8] its folder is lost, the old one is still there: it comes up, and no user of the old folder comes back", key() == "NEW" and users() == [] and not rec().get("adopt_users") and rec().get("password") == "ownerpw", (key(), users(), rec(), r))
world(rec=OLD, running=False); os.makedirs(OURS); db(OURS + "/panel.db", ["n1", "u1"]); r = sync(passwords={"n1": {}, "u1": {}})
check("[8] only its key and unit are lost: its own user store stays as it is", users() == ["n1", "u1"] and os.path.exists(OURS + "/server"), (key(), users(), r))
world(); os.remove(THEIRS + "/wg-keys.dat"); r1 = sync(); a = (key(), up(), bool(rec())); down(); r2 = sync()
check("[8] a rebuilt node, another server runs on the name in its first sync: named, and ours comes up once that one is stopped", a == ("", True, True) and key() == "NEW" and not r2["errors"], (a, key(), r1, r2))
world(rec=LEFT, running=False); os.remove(THEIRS + "/wg-keys.dat"); r1 = sync(); r2 = sync(); a = (key(), rec().get("since_1814")); open(THEIRS + "/wg-keys.dat", "w").write(KEY("THEIRS")); sync()
check("[8] control: what an older node left, its key file gone: refused at every try, never a new key", a == ("", None) and "refused" in str(r1["errors"]) and "refused" in str(r2["errors"]), (a, r1, r2, rec()))
check("[8] …the page says what to do, and it is true: the file is put back, and it runs with its key and users", "put that file back, or delete this server" in str(r1["errors"]) and key() == "THEIRS" and users() == ["u1", "u2"] and os.path.exists(OURS + "/server"), (r1, key(), users()))
world(); os.remove(THEIRS + "/wg-keys.dat"); r = sync(adopt_foreign=True, adopt_at=1)
check("[8] …an ordinary take-over, refused for the same, is not on the page: not said there", "can't be found" in str(r["errors"]) and "put that file back" not in str(r["errors"]) and not rec(), r)

print("[9] what the review found")
world(rec=LEFT, running=False); N._wdtt_install = lambda inst: "it does not stay up"; r = sync(passwords={"mine": {}}, restart=5); a = rec(); N._wdtt_install = install
sync(passwords={"mine": {}}, restart=5)
check("[9] its first start fails: the copied users stay recorded and are handed up", sorted(a.get("adopt_users") or {}) == ["u1", "u2"] == sorted(rec().get("adopt_users") or {}) and a.get("restart") == 5 and key() == "THEIRS", (a, rec(), r))
world(running=False); [os.remove(THEIRS + "/panel.db" + x) for x in ("-wal", "-shm")]; open(THEIRS + "/panel.db", "w").write("no database at all " * 400); KIND["fork"] = "amurcanov"
r = sync(adopt_foreign=True, adopt_at=1)
check("[9] a stopped server under another picked fork, its database not readable and no other store: refused, not taken over without users", key() == "" and not rec() and "user store" in str(r["errors"]), (key(), rec(), r))
world(); shutil.rmtree(THEIRS); os.makedirs(OURS); db(OURS + "/panel.db", ["u1", "u2"]); os.makedirs(W + "/backup"); open(W + "/backup/wg-keys.dat", "w").write(KEY("THEIRS"))
N.wdtt_foreign_probe = lambda i: dict(probe(i) or {}, config_dir=OURS, has_identity=False) if up() else None
r = sync(adopt_foreign=True, adopt_at=1, adopt_config_dir=OURS, identity_path=W + "/backup/wg-keys.dat"); N.wdtt_foreign_probe = probe
check("[9] it runs from our folder without its key, and the operator named the file: the key comes in, its users stay", key() == "THEIRS" and users() == ["u1", "u2"] and sorted(rec().get("adopt_users") or {}) == ["u1", "u2"] and rec().get("password") == "ownerpw", (key(), users(), rec(), r))
for nm, kw, r0 in CASES:
    world(rec=r0); N.wdtt_foreign_probe = lambda i: None; N._csqtt_scan_ok = lambda: False; r = sync(**kw); a = (key(), rec().get("password"))
    N.wdtt_foreign_probe = probe; N._csqtt_scan_ok = lambda: True; sync(**kw)
    check("[9] %s, the process scan does not complete: nothing copied then, all of it at the next try" % nm, a == ("", (r0 or {}).get("password")) and "scan did not complete" in str(r["errors"]) and key() == "THEIRS" and rec().get("password") == "ownerpw", (a, r, key(), rec()))
    world(rec=r0); fl = N._wdtt_cmdline_flags; N._wdtt_cmdline_flags = lambda pid: {}; r = sync(**kw); a = (key(), up()); N._wdtt_cmdline_flags = fl; sync(**kw)
    check("[9] %s, its start options cannot be read: the same" % nm, a == ("", True) and "start options" in str(r["errors"]) and key() == "THEIRS" and rec().get("password") == "ownerpw", (a, r, key(), rec()))
world(running=False); shutil.copytree(THEIRS, OURS); json.dump({"from": THEIRS, "at": 1, "password": "an earlier one"}, open(OURS + "/take.json", "w"))
shutil.rmtree(THEIRS); os.makedirs(THEIRS); open(THEIRS + "/wg-keys.dat", "w").write(KEY("EARLIER")); db(THEIRS + "/panel.db", ["new1"]); sync(adopt_foreign=True, adopt_at=2)
check("[9] an earlier copy is not taken for another server that is in that folder now, nor its owner password", key() == "EARLIER" and users() == ["new1"] and rec().get("password") != "an earlier one", (key(), users(), rec()))
world(); mk = os.makedirs
def going(p, *a, **k):
    if str(p) == TAKE + "/wdtt7": shutil.rmtree(THEIRS)
    return mk(p, *a, **k)
os.makedirs = going
try: r = sync(adopt_foreign=True, adopt_at=1)
finally: os.makedirs = mk
check("[9] its folder goes between the check and the listing: refused, that server runs on", up() and key() == "" and not rec() and "didn't copy across" in str(r["errors"]) and not rest(), (up(), key(), rec(), r, rest()))
world(rec=LEFT); os.remove(binp); hb = N._wdtt_have_bin; N._wdtt_have_bin = lambda *a, **k: "couldn't download it"; r = sync(); a = (key(), users(), rec().get("password")); down(); open(binp, "w").close(); N._wdtt_have_bin = hb; sync()
check("[9] what an older node left, our program still to come: copied at once, with its owner password", a == ("THEIRS", ["u1", "u2"], "ownerpw") and rec().get("password") == "ownerpw", (a, r, rec()))
world(); os.makedirs(W + "/disk"); open(W + "/disk/wg-keys.dat", "w").write(KEY("EARLIER")); os.symlink(W + "/disk", OURS); sync(adopt_foreign=True, adopt_at=1); sync()
check("[9] our folder was a link: the link goes, what it named stays, and nothing waits for the next server of that name", key() == "THEIRS" and not os.path.islink(OURS) and os.path.exists(W + "/disk/wg-keys.dat") and not rest(), (key(), rest()))
world(); sync(adopt_foreign=True, adopt_at=1); LOG = []; fs, rm = os.fsync, os.remove
os.fsync = lambda fd: (LOG.append(os.readlink("/proc/self/fd/%d" % fd)), fs(fd))[1]; os.remove = lambda p, *a, **k: (LOG.append("remove " + str(p)), rm(p, *a, **k))[1]
try: a = os.path.exists(OURS + "/take.json"); sync()
finally: os.fsync, os.remove = fs, rm
i = next((n for n, x in enumerate(LOG) if x == "remove " + OURS + "/take.json"), -1)
check("[9] the note goes only once the record is written to the disk itself", a and os.path.realpath(N.WDTT_RECORD) in LOG[:max(i, 0)] and os.path.realpath(W + "/etc") in LOG[:max(i, 0)], LOG)

print("[10] what the verify found")
world(); os.remove(binp); N._wdtt_have_bin = lambda *a, **k: "couldn't download it"; r1 = sync(adopt_foreign=True, adopt_at=1); a = (key(), bool(rec()))
r = sync(); b = (key(), users(), rec().get("password"), up()); down(); open(binp, "w").close(); N._wdtt_have_bin = hb; sync(); sync()
check("[10] refused for its program until an older panel ended the request: that server, running from the folder, is copied, and ours has its key once it is stopped",
      a == ("", False) and b == ("THEIRS", ["u1", "u2"], "ownerpw", True) and key() == "THEIRS" and rec().get("password") == "ownerpw" and os.path.exists(OURS + "/server"), (a, b, r1, r, key(), rec()))
world(); cp = shutil.copy2
def nospace(*a, **k): raise OSError(28, "No space left on device")
shutil.copy2 = nospace
try: r = sync()
finally: shutil.copy2 = cp
a = (key(), rec().get("since_1814"), bool(rec())); down(); sync()
check("[10] …the disk is full then, and the server is stopped before the next try: still never a new key", a == ("", None, True) and "No space" in str(r["errors"]) and key() == "THEIRS" and users() == ["u1", "u2"], (a, r, key(), users(), rec()))
world(); N.wdtt_foreign_probe = lambda i: dict(probe(i) or {}, config_dir=W + "/elsewhere", has_identity=True) if up() else None; r = sync(); a = (key(), up(), rec().get("password")); down(); N.wdtt_foreign_probe = probe; sync()
check("[11] a server from another folder on the name: the named folder's key and users, nothing of that server, and ours waits for it",
      a[:2] == ("THEIRS", True) and a[2] and a[2] != "ownerpw" and "stop it" in str(r["errors"]) and key() == "THEIRS" and os.path.exists(OURS + "/server"), (a, r, key(), rec()))
def home(named):
    world(); shutil.rmtree(THEIRS); os.makedirs(OURS); db(OURS + "/panel.db", ["u1", "u2"]); os.makedirs(W + "/backup")
    open(W + "/backup/wg-keys.dat" if named else OURS + "/wg-keys.dat", "w").write(KEY("THEIRS"))
    N.wdtt_foreign_probe = lambda i: dict(probe(i) or {}, config_dir=OURS, has_identity=os.path.exists(OURS + "/wg-keys.dat")) if up() else None
    return dict({"adopt_foreign": True, "adopt_at": 1, "adopt_config_dir": OURS}, **({"identity_path": W + "/backup/wg-keys.dat"} if named else {}))
for named in (False, True):
    bad, n = [], 0
    while n < 200:
        kw = home(named)
        if not killed(n + 1, kw): break
        n += 1; sync(**kw); sync(**kw)
        if up(): down()
        sync(**kw)
        if not (key() == "THEIRS" and users() == ["u1", "u2"] and rec().get("password") == "ownerpw" and not os.path.exists(OURS + "/take.json")): bad.append((n, key(), users(), rec().get("password")))
    check("[10] it runs from our own folder%s: killed at any of %d steps, its key, users and owner password stay" % (", its key in a named file" if named else "", n), n >= 5 and not bad, (n, bad[:3]))
kw = home(True); um = os.umask(0o022); MODES = []; rp = os.replace
os.replace = lambda s, d, **k: (MODES.append(oct(os.stat(s).st_mode & 0o777)) if str(d).endswith(("wg-keys.dat", "take.json")) else None, rp(s, d, **k))[1]
try: sync(**kw)
finally: os.replace = rp; os.umask(um)
check("[10] the named key and the note are private from their first byte", MODES == ["0o600", "0o600"], MODES)
kw = home(True); fs = os.fsync
os.fsync = nospace
try: r = sync(**kw)
finally: os.fsync = fs
check("[10] the disk full while they are written: nothing half-written stays, that server runs on", up() and not rec() and sorted(os.listdir(OURS)) == ["panel.db"] and "No space" in str(r["errors"]), (up(), os.listdir(OURS), r))
N.wdtt_foreign_probe = probe

print("[11] the rule itself")
world(running=False); r = sync()
check("[11] no record, the old server stopped just before the sync: its folder's key and users, not a new key", key() == "THEIRS" and users() == ["u1", "u2"] and os.path.exists(OURS + "/server"), (key(), users(), r))
world(running=False); r = sync(passwords={"n1": {}, "u1": {}})
check("[11] …the panel has users of its own for it (a node installed anew): the key alone, users deleted since do not come back", key() == "THEIRS" and users() == [] and not rec().get("adopt_users"), (key(), users(), rec()))
world(rec=LEFT, running=False); r = sync(passwords={"mine": {}})
check("[11] …but what an older node left brings its users along, whatever the panel has", users() == ["u1", "u2"] and sorted(rec().get("adopt_users") or {}) == ["u1", "u2"], (users(), rec()))
world(running=False); shutil.rmtree(THEIRS); r = sync(); a = (key(), r["errors"]); world(running=False); os.remove(THEIRS + "/wg-keys.dat"); r = sync(identity_path=W + "/none/wg-keys.dat")
check("[11] control: no key in that folder, or the folder or the named file gone: an ordinary server, at once", a == ("NEW", []) and key() == "NEW" and not r["errors"], (a, key(), r))
def nowrite(kw, stopped):
    """One sync whose record cannot be written; then the old server ends and the node syncs on."""
    sv = N._replace_if_changed; N._replace_if_changed = nospace
    try: sync(**kw)
    finally: N._replace_if_changed = sv
    if up(): down()
    sync(**stopped); sync(**stopped)
for nm, kw, r0 in CASES + [("a server without a record", {}, None)]:
    world(rec=r0); nowrite(kw, {})
    check("[11] %s, copied, but the record could not be written, and the old server ends: its key, users and owner password" % nm, key() == "THEIRS" and users() == ["u1", "u2"] and rec().get("password") == "ownerpw", (key(), users(), rec()))
for nm, kw, r0 in CASES[1:] + [("a server without a record", {}, None)]:
    world(rec=r0); shutil.copy2 = nospace
    try: sync(**kw)
    finally: shutil.copy2 = cp
    down(); sync(**kw); sync(**kw)
    check("[11] %s, the copy failed once, the old server is stopped before the next try: its owner password was kept" % nm, key() == "THEIRS" and users() == ["u1", "u2"] and rec().get("password") == "ownerpw", (key(), users(), rec()))
bad = []
for at in range(1, 40):
    kw = home(True)
    if not killed(at, kw): break
    if up(): down()
    sync(**kw); sync(**kw)
    if key() != "THEIRS" or users() != ["u1", "u2"]: bad.append((at, key(), users(), rec().get("password")))
check("[11] in our own folder, its key in a named file, killed at any of %d steps and the old server ends at once: never a new key" % (at - 1), at > 5 and not bad, bad[:3])
world(); r = [None]; got = N._csqtt_scan_ok; N.wdtt_foreign_probe = lambda i: None; N._csqtt_scan_ok = lambda: False; r1 = sync(); a = (key(), bool(rec())); N.wdtt_foreign_probe = probe; N._csqtt_scan_ok = got; sync(); down(); sync()
check("[11] no record, and one process scan that does not complete: nothing decided then, its key in the end", a == ("", False) and key() == "THEIRS" and rec().get("password") == "ownerpw", (a, r1, key(), rec()))
N.NODE_KIND = "docker"; N.host_sh = lambda c, **k: types.SimpleNamespace(returncode=124, stdout="", stderr=""); err = ""
try: got = N._wdtt_stage_foreign(THEIRS)
except OSError as e: err = str(e)
N.NODE_KIND = "baremetal"
check("[11] Docker: a folder that could not be read is not a folder without a key", "could not be read" in err, (err, got))

print("[12] a node installed anew (no record), and what the panel saw of this server while it ran as ours")
PUB = lambda w: KEY(w).split()[1]
def cut_users(kw, cut):
    """The first try is cut by `cut`, the old server then ends, and the node syncs on. Users that came back?"""
    world(); cut(kw); down() if up() else None; sync(**kw); sync(**kw)
    return key(), users(), sorted(rec().get("adopt_users") or {})
had, bad, n = {"passwords": {"n1": {}}}, [], 0
while n < 200:
    world()
    if not killed(n + 1, had): break
    n += 1; down() if up() else None; sync(**had); sync(**had)
    if (key(), users(), rec().get("adopt_users") or {}) != ("THEIRS", [], {}): bad.append((n, key(), users(), rec().get("adopt_users")))
check("[12] the first try killed at any of its %d steps: its key, and no user the panel does not have" % n, n > 10 and not bad, (n, bad[:3]))
def once_full(kw):
    shutil.copy2 = nospace
    try: sync(**kw)
    finally: shutil.copy2 = cp
def once_nowrite(kw):
    sv = N._replace_if_changed; N._replace_if_changed = nospace
    try: sync(**kw)
    finally: N._replace_if_changed = sv
got = [cut_users(had, c) for c in (once_full, once_nowrite)]
check("[12] …the disk full in the copy, or only for the record: the same", all(g == ("THEIRS", [], []) for g in got), got)
world(running=False); sync(adopted={"pub": PUB("THEIRS"), "users": True}); sync(adopted={"pub": PUB("THEIRS"), "users": True})
check("[12] the owner had deleted every user: none comes back", key() == "THEIRS" and users() == [] and not rec().get("adopt_users"), (key(), users(), rec()))
world(running=False); sync(adopted={"pub": PUB("THEIRS"), "users": False})
check("[12] control: it never had a user there: the folder's come along", key() == "THEIRS" and users() == ["u1", "u2"], (key(), users()))
world(); once_nowrite(had); a = (key(), users()); N.reconcile_wdtt({}); sync(adopt_foreign=True, adopt_at=1); sync()
check("[12] a try that was never recorded, the server deleted in the panel, then the owner takes it over again: its users come along", a == ("THEIRS", []) and key() == "THEIRS" and users() == ["u1", "u2"], (a, key(), users(), rec()))
world(); once_nowrite(had); a = users(); down(); N.reconcile_wdtt({}); shutil.copytree(THEIRS, W + "/second"); sync(adopt_config_dir=W + "/second"); b = users()
world(); once_nowrite(had); down(); N.reconcile_wdtt({}); sync()
check("[12] what such a try said counts for the folder it was made from only: another one's users come along, that one's do not", (a, b, users()) == ([], ["u1", "u2"], []) and key() == "THEIRS", (a, b, users(), key()))
nf = {"adopt_config_dir": "", "identity_path": THEIRS + "/wg-keys.dat"}
world(running=False); r = sync(**nf); a = (key(), os.path.exists(OURS + "/server"), r["errors"]); world(running=False); os.remove(THEIRS + "/wg-keys.dat"); r = sync(**nf)
check("[12] the panel kept only the key file's path (1.6.0 to 1.7.14), the old server is not running: that key; without the file an ordinary server",
      a == ("THEIRS", True, []) and key() == "NEW" and os.path.exists(OURS + "/server") and not r["errors"], (a, key(), r))
for nm, kw in (("its folder", {}), ("its key file", nf)):
    world(running=False); r = sync(adopted={"pub": PUB("EARLIER")}, **kw); a = (key(), bool(rec()), os.path.exists(OURS + "/server"), str(r["errors"])); open(THEIRS + "/wg-keys.dat", "w").write(KEY("EARLIER"))
    sync(adopted={"pub": PUB("EARLIER")}, **kw)
    check("[12] %s holds another key than this server had: refused by name, nothing installed; the right one is put there: used" % nm,
          a[:3] == ("", False, False) and "no usable server identity" in a[3] and "delete this server and create it again" in a[3] and key() == "EARLIER", (a, key()))
world(running=False); sync(adopted={"pub": PUB("THEIRS")}); a = key(); world(running=False); sync(adopted={"pub": ""}); b = key(); world(running=False); sync(adopted=None)
check("[12] its own key, no key noted, or no note at all: used", (a, b, key()) == ("THEIRS",) * 3, (a, b, key()))
for nm, over, pub_, want in (("beside the right key", {}, "THEIRS", "THEIRS"), ("beside another key", {}, "EARLIER", ""), ("for our own folder", {"adopt_config_dir": OURS}, "EARLIER", "EARLIER")):
    world(running=False); open(THEIRS + "/server-keys.bak", "w").write(KEY("EARLIER")); os.makedirs(OURS) if over else None
    r = sync(**{"identity_path": THEIRS + "/server-keys.bak", "adopt_config_dir": "", **over}, adopted={"pub": PUB(pub_)})
    check("[12] a named key file of another name, %s: judged is the key that comes in" % nm, key() == want and bool(r["errors"]) == (not want), (key(), r))
world(running=False); sync()
check("[12] the note is the panel's: the node keeps nothing of it", "adopted" not in rec() and "take_users" not in rec(), rec())

shutil.rmtree(TMP, ignore_errors=True)
print()
if FAILS:
    print("FAIL (%d): %s" % (len(FAILS), "; ".join(FAILS)))
    sys.exit(1)
print("ALL PASS" + (" — but plant %r was planted and should have gone RED" % PLANT if PLANT else ""))
sys.exit(2 if PLANT else 0)
