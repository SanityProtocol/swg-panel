#!/usr/bin/env python3
"""Self-test: a panel-settings.json the panel cannot read is never written over (1.8.13 card 10; the operator, 2026-12-16:
«Stay stopped, say why»). Before it, `load_settings_critical` answered "unreadable, no backup" with {} — the value "absent"
has — and the start steps saved over the file: the access URL, TLS mode, VK link and every other setting gone, the backups
holding only the new text. Now the start stops there, as users.json / nodes.json already do, and says why and how to fix it.

  [1] a file this process may not read (chmod 000), no backup: the REAL panel exits at its start, naming the file and the
      chown that fixes it; the file's bytes and mode unchanged, no backup and no temp file beside it (skipped as root)
  [2] another error than a permission (a symlink loop, ELOOP — the old code REPLACED the link): exits, the link unchanged
  [3] corrupt JSON, and bytes that are not UTF-8 (which escaped the old loader as a crash): exits, the bytes unchanged
  [4] what still starts: no file (writes one), 0 bytes (Docker's mask file — writes one), `{}`, and the repairs as before:
      0 bytes or corrupt WITH a good backup start on that backup
  [5] in process: an EIO on the primary, no backup → refused, nothing written; with a backup → the backup; a permission
      error names the chown with this process's own user; a corrupt file in a NixOS container names the access seed's
      restart (a container restart does not run that oneshot again: review F2), and only there
  [6] the seeders outside the panel (lib/common.sh seed_access_settings, update.sh ensure_access_seed, the NixOS module's
      accessSeedPy — which runs before the panel at every start) leave a file they cannot read as settings as it is,
      saying that this run's answers are not applied (review F1); no file or an empty one is seeded as before

Run: python3 tests/settings_unreadable_selftest.py      (0 = pass)
     --perturb fallback  the loader answers "unreadable, no backup" with {} again      → RED in [1] [2] [3] [5]
     --perturb empty     0 bytes read as corrupt again (no `{}`)                         → RED in [4]
     --perturb seeder    lib/common.sh's seeder reads an unreadable file as {} again     → RED in [6]
"""
import errno, importlib.machinery, importlib.util, json, os, re, shutil, socket, stat, subprocess, sys, tempfile, textwrap, time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SERVER = os.path.join(ROOT, "swg-panel-server")
MODE = sys.argv[sys.argv.index("--perturb") + 1] if "--perturb" in sys.argv else None
FAILS = []
for _k in ("http_proxy", "https_proxy", "HTTP_PROXY", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
    os.environ.pop(_k, None)                         # a desktop proxy in the env breaks urllib to 127.0.0.1


def check(name, ok, detail=""):
    print(("  ok   " if ok else "  FAIL ") + name + (("   " + str(detail)[:400]) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


PLANTS = {   # name: (file, anchor, planted) — the file each plant writes into
    "fallback": ("swg-panel-server", "    if primary_ok:\n        return primary                                                     # {} with nothing to recover → defaults\n    raise RuntimeError(",
                 "    if True:\n        return primary if primary_ok else {}\n    raise RuntimeError("),
    "empty": ("swg-panel-server", "            primary = json.loads(raw) if raw.strip() else {}\n", "            primary = json.loads(raw)\n"),
    "seeder": ("lib/common.sh", "except (OSError, ValueError):\n    d = None\n", "except (OSError, ValueError):\n    d = {}\n"),
}
ALL = ("fallback", "empty", "seeder")
TMP = tempfile.mkdtemp(prefix="settings-unreadable-")
assert MODE in (None,) + ALL, "unknown plant %s" % MODE


def source(rel):
    """A file of the tree as this run sees it: the plant applied when it writes into this file."""
    s = open(os.path.join(ROOT, rel), encoding="utf-8").read()
    if MODE and PLANTS[MODE][0] == rel:
        old, new = PLANTS[MODE][1:]
        assert s.count(old) == 1, "plant anchor for %s matched %d times — this run would measure nothing" % (MODE, s.count(old))
        s = s.replace(old, new)
    return s


PANEL = SERVER
if MODE and PLANTS[MODE][0] == "swg-panel-server":
    PANEL = os.path.join(TMP, "swg-panel-server.new")
    open(PANEL, "w", encoding="utf-8").write(source("swg-panel-server"))

SETTINGS = {"vk_link": "https://vk.com/call/join/card10", "access": {"panel": {"url": "https://panel.example"}},
            "tld_migrated": {"at": 1, "count": 0, "rules": []}, "providers_defaulted": True}


def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p


def run_panel(state, wait_up=False, budget=90):
    """Start a real panel on `state`. Returns (exit code or None if it came up, its output, healthz status or None)."""
    fleet = os.path.join(state, "fleet.json")
    with open(fleet, "w") as f:
        json.dump({"nodes_path": state + "/nodes.json", "roster_path": state + "/users.json",
                   "panel_settings_path": state + "/panel-settings.json", "stats_dir": state + "/stats",
                   "config_dir": state + "/configs"}, f)
    port = free_port()
    out = open(os.path.join(state, "panel.out"), "w+")
    env = dict(os.environ, SWG_PANEL_FLEET=fleet, SWG_PANEL_WEB=ROOT, SWG_PANEL_HOST="127.0.0.1", SWG_PANEL_PORT=str(port),
               SWG_PANEL_AUTH="", SWG_PANEL_TLS_CERT="", SWG_PANEL_TLS_KEY="", SWG_NO_REEXEC="1")
    p = subprocess.Popen([sys.executable, PANEL], cwd=state, env=env, stdout=out, stderr=subprocess.STDOUT)
    code, up, end = None, None, time.time() + budget
    try:
        while time.time() < end:
            code = p.poll()
            if code is not None:
                break
            try:
                up = urllib.request.urlopen("http://127.0.0.1:%d/healthz" % port, timeout=2).status
                break
            except Exception:
                time.sleep(0.3)
    finally:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(20)
            except subprocess.TimeoutExpired:
                p.kill(); p.wait()
    out.seek(0)
    return code, out.read(), up


def beside(state):
    """Every file next to the settings that a write would leave: a backup or an atomic write's temp file."""
    return sorted(n for n in os.listdir(state) if n.startswith("panel-settings.json."))


def fresh(name):
    d = os.path.join(TMP, name)
    os.makedirs(d)
    return d


# ── [1] ──────────────────────────────────────────────────────────────────────────────────────────────────────────
print("[1] a file this process may not read, no backup")
if os.geteuid() == 0:
    print("  (skipped: root reads a 000 file)")
else:
    st = fresh("perm")
    ps = os.path.join(st, "panel-settings.json")
    body = json.dumps(SETTINGS, indent=2).encode()
    open(ps, "wb").write(body)
    os.chmod(ps, 0)
    code, out, up = run_panel(st)
    check("the panel does not come up, it exits", up is None and code not in (None, 0), (code, up, out[-600:]))
    check("…saying which file and the chown that fixes it",
          ps in out and re.search(r"Fix with: chown \S+:\S+ %s && chmod 600 %s" % (re.escape(ps), re.escape(ps)), out) is not None,
          out[-600:])
    mode = stat.S_IMODE(os.stat(ps).st_mode)
    os.chmod(ps, 0o600)
    check("the file's bytes and mode are unchanged", open(ps, "rb").read() == body and mode == 0, mode)
    check("no backup and no temp file was written beside it", beside(st) == [], beside(st))

# ── [2] ──────────────────────────────────────────────────────────────────────────────────────────────────────────
print("[2] another error than a permission: a symlink loop (ELOOP)")
st = fresh("eloop")
ps = os.path.join(st, "panel-settings.json")
os.symlink("panel-settings.json", ps)
code, out, up = run_panel(st)
check("the panel exits", up is None and code not in (None, 0), (code, up, out[-600:]))
check("…naming the file and how to repair it", ps in out and "Repair it" in out, out[-600:])
check("the link is still the same link", os.path.islink(ps) and os.readlink(ps) == "panel-settings.json")
check("nothing written beside it", beside(st) == [], beside(st))

# ── [3] ──────────────────────────────────────────────────────────────────────────────────────────────────────────
print("[3] corrupt JSON, and bytes that are not UTF-8, no backup")
for tag, body in (("truncated", json.dumps(SETTINGS, indent=2).encode()[:-40]), ("not-utf8", b'{"vk_link": "\xff\xfe"}')):
    st = fresh("corrupt-" + tag)
    ps = os.path.join(st, "panel-settings.json")
    open(ps, "wb").write(body)
    code, out, up = run_panel(st)
    check("%s: the panel exits with the loader's word, not a crash elsewhere" % tag,
          up is None and code not in (None, 0) and "cannot be read as settings" in out and "UnicodeDecodeError" not in out,
          (code, up, out[-600:]))
    check("%s: the bytes are unchanged, nothing beside them" % tag, open(ps, "rb").read() == body and beside(st) == [], beside(st))

# ── [4] ──────────────────────────────────────────────────────────────────────────────────────────────────────────
print("[4] what still starts")
for tag, body, backup in (("absent", None, None), ("0 bytes", b"", None), ("{}", b"{}\n", None),
                          ("0 bytes + backup", b"", SETTINGS), ("corrupt + backup", b'{"vk_link": ', SETTINGS)):
    st = fresh("start-" + tag.replace(" ", "").replace("+", "-").replace("{}", "empty-obj"))
    ps = os.path.join(st, "panel-settings.json")
    if body is not None:
        open(ps, "wb").write(body)
    if backup is not None:
        with open(ps + ".bak.1700000000", "w") as f:
            json.dump(backup, f)
    code, out, up = run_panel(st)
    check("%s: the panel comes up" % tag, up == 200, (code, out[-600:]))
    try:
        now = json.load(open(ps))
    except Exception as e:
        now = repr(e)
    if backup is None:
        check("%s: the start steps wrote the file" % tag, isinstance(now, dict) and "tld_migrated" in now, now)
    else:
        check("%s: it runs on the backup (the repair as before)" % tag, isinstance(now, dict) and now.get("vk_link") == SETTINGS["vk_link"], now)

# ── [5] ──────────────────────────────────────────────────────────────────────────────────────────────────────────
print("[5] in process: EIO and a permission error on the primary")
loader = importlib.machinery.SourceFileLoader("swgpanel_su", PANEL)
spec = importlib.util.spec_from_loader("swgpanel_su", loader)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)
import builtins
_open = builtins.open


def failing(path, exc):
    def fake(p, *a, **kw):
        if p == path:
            raise exc
        return _open(p, *a, **kw)
    return fake


st = fresh("inproc")
ps = os.path.join(st, "panel-settings.json")
open(ps, "w").write(json.dumps(SETTINGS))
M.open = failing(ps, OSError(errno.EIO, "Input/output error"))
try:
    try:
        r = M.load_settings_critical(ps)
        check("EIO, no backup: refused", False, r)
    except RuntimeError as e:
        check("EIO, no backup: refused, naming the file and the error", ps in str(e) and "Input/output error" in str(e), e)
    check("…nothing written", json.load(_open(ps)) == SETTINGS and beside(st) == [], beside(st))
    with _open(ps + ".bak.1700000000", "w") as f:
        json.dump(dict(SETTINGS, vk_link="https://vk.com/call/join/backup"), f)
    try:
        r = M.load_settings_critical(ps)
    except Exception as e:
        r = repr(e)
    check("EIO with a good backup: the backup, as before", isinstance(r, dict) and r.get("vk_link", "").endswith("/backup"), r)
    os.unlink(ps + ".bak.1700000000")
    M.open = failing(ps, PermissionError(errno.EACCES, "Permission denied"))
    try:
        M.load_settings_critical(ps)
        check("a permission error: refused", False)
    except RuntimeError as e:
        u, g = M._state_owner()
        check("a permission error names the chown with this process's user",
              "Fix with: chown %s:%s %s && chmod 600 %s" % (u, g, ps, ps) in str(e), e)
finally:
    M.open = _open
# corrupt, no backup: the NixOS container arm's access seed is a oneshot that a container restart does not run again — the
# advice to move the file away names its restart there, and nowhere else (review F2)
_open(ps, "w").write("{ not json")
for decl, dock, rt, want in ((True, True, "podman", True), (True, False, "", False), (False, True, "docker", False)):
    M.PANEL_DECLARATIVE, M.IN_DOCKER, M.PANEL_RUNTIME = decl, dock, rt
    try:
        M.load_settings_critical(ps)
        e = "started"
    except RuntimeError as x:
        e = str(x)
    has = "systemctl restart swg-panel-access-seed podman-swg-panel" in e
    check("corrupt, no backup, %s: the access seed's restart %s" % ("a NixOS container" if decl and dock else "NixOS native" if decl else "Docker",
                                                                  "named" if want else "not named"),
          "move it away" in e and has == want and ("swg-panel-access-seed" in e) == want, e)

# ── [6] ──────────────────────────────────────────────────────────────────────────────────────────────────────────
print("[6] the seeders outside the panel")


def heredoc(path, after):
    s = source(path)
    i = s.index(after)
    a = s.index("\n", s.index("<<'PYACC'", i)) + 1           # the heredoc starts on the line after its marker
    return s[a:s.index("\nPYACC\n", a) + 1]


def nixpy():
    s = source("nix/modules/panel.nix")
    a = s.index("\n", s.index('accessSeedPy = pkgs.writeText "swg-panel-seed-access.py" \'\'')) + 1
    return textwrap.dedent(s[a:s.index("\n  '';", a)])


SEEDERS = {"lib/common.sh seed_access_settings": (heredoc("lib/common.sh", "seed_access_settings(){"), []),
           "update.sh ensure_access_seed": (heredoc("update.sh", "ensure_access_seed(){"), []),
           "nix accessSeedPy": (nixpy(), ["BLESSED", "https://panel.example", "", "", "127.0.0.1", "8443", "/", "127.0.0.1", "8444"])}
senv = dict(os.environ, PANEL_DOMAIN="panel.example", PORT="8443", TLS_MODE="selfsigned", PROXIED="no", ACME_EMAIL="")
for name, (code_, extra) in SEEDERS.items():
    for tag, body in (("corrupt", b'{"vk_link": "https://vk.com/call/join/card10", "access": '), ("not an object", b"[1, 2]"),
                      ("absent", None), ("0 bytes", b"")):
        st = fresh("seed-%s-%s" % (re.sub(r"\W+", "", name), re.sub(r"\W+", "", tag)))
        ps = os.path.join(st, "panel-settings.json")
        if body is not None:
            _open(ps, "wb").write(body)
        argv = [sys.executable, "-", ps] + [os.path.join(st, "confirmed.json") if a == "BLESSED" else a for a in extra]
        r = subprocess.run(argv, input=code_, text=True, capture_output=True, env=senv, cwd=st, timeout=60)
        if tag in ("corrupt", "not an object"):
            check("%s, %s: left as it is, saying so" % (name, tag),
                  _open(ps, "rb").read() == body and "left as it is" in r.stderr and "NOT applied" in r.stderr and r.returncode == 0,
                  (r.returncode, r.stderr[-300:]))
        else:
            try:
                d = json.load(_open(ps))
            except Exception as e:
                d = repr(e)
            check("%s, %s: seeded as before" % (name, tag), isinstance(d, dict) and isinstance(d.get("access"), dict)
                  and (d["access"].get("panel") or {}).get("url", "").startswith("https://panel.example"), (r.returncode, r.stderr[-300:], d))

shutil.rmtree(TMP, ignore_errors=True)
print("\n%s" % ("FAIL: %d check(s) — %s" % (len(FAILS), ", ".join(FAILS)) if FAILS else "PASS"))
sys.exit(1 if FAILS else 0)
