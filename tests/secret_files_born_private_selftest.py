#!/usr/bin/env python3
"""Self-test — a secret file has its final mode from its FIRST BYTE (1.8.12, item27-result F3; the operator 2026-11-28).

The installers run under umask 022, and their secrets were written `cat > f` (or a Python open()) and chmod-ed AFTER:
install.conf with the Cloudflare tokens, the login file, the Docker .env with PANEL_PASSWORD, the panel's settings, the
node tokens' hashes, an interface's private key — each 0644 for a moment, long enough for any user of the box to open it
and read on through the open file after the chmod. Now the mode is set before the first byte: lib/common.sh
swg_mode_first for the shell writers, os.open(…, 0o600) for the Python ones.

Measured, not read: a shim on PATH (`cat`, `python3`, `awk`) records the mode of the file its output goes to before it
writes a byte, and a sitecustomize records a Python file's mode at its first write() and every fchown.

  [1] swg_mode_first, driven under umask 022: a new file is 0600 at its first byte; one already there (0644) is narrowed
      before it is emptied; the mode asked is the mode it ends with
  [2] writef / writef_atomic (install-host.sh) and writef (install-node.sh): 600 and 640 at the first byte
  [3] the dry runs — install-host.sh as a master, install-node.sh, install-docker.sh as a master: NO file a `cat` writes
      is wider at its first byte than at the end, and the secrets are among them at their modes (install.conf, fleet.json,
      nodes.json, the agent's config, the Docker .env)
  [4] the Python writers, driven: seed_access_settings and docker_env_forget_password (lib/common.sh), the Docker
      master's nodes.json (install-docker.sh), ensure_access_seed and seed_local_node_ep (update.sh), swg-netctl's
      install.conf and a new Cloudflare Origin key, swg-passwd's login file; both settings seeds give the file to the state directory's owner before the
      rename — a root's 0600 file is one the panel cannot read
  [5] the login file printed by a program: mk_auth_file (install-host.sh), the Docker entrypoint's
  [6] convert.sh import_bare_conf and the Docker node's gen_conf (a new key, in ./data/node-confs on the host), driven —
      bash's own echo measured by a function of that name; the writers only a live box reaches (install-node.sh's rebuilt conf,
      install-docker.sh's node-confs, convert.sh's .env, the Docker entrypoint's Cloudflare Origin keys — the panel's and
      swg-sub's) make their file private before they write it
  [7] the source, scanned — a NEARBY guard: no `> f` (or a Python `open(name, "w")`) followed WITHIN THREE LINES by a
      chmod of f to a private mode, in the installers, the updater, the converter, lib/common.sh, the Docker entrypoints,
      swg-netctl, swg-passwd and swg-app-code (its allow-list says why each name is there). It does not see a chmod further
      away — a heredoc's end, a later step (the Docker .env's was 80 lines on) — nor an `open(x["k"], "wb")`: those are
      [3]–[6]'s, which measure the writer itself. Known outside it and left (runs/secret-files/backlog.md): the node
      container's /etc/swg-agent/config.json (inside the container, not a mount).

Run: python3 tests/secret_files_born_private_selftest.py      (0 = pass)
     --perturb <plant>   one fix taken back out (PLANTS below): its own check must turn red
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
from _tree_copy import copy_tree  # noqa: E402 — the live tree, minus what other gates remove while it is copied

# name → (file, the fixed text, the text before the fix, the check it must turn red). Each puts the OLD code back — the
# chmod after the write included, so the file ends at its right mode and only the first byte tells; a tuple is several
# replacements in that one file.
PLANTS = {
    "helper": ("lib/common.sh",
               'swg_mode_first(){ ( umask 077; : >> "$1" ) 2>/dev/null; chmod "$2" "$1" 2>/dev/null || true; }',
               'swg_mode_first(){ :; }', "[1]"),
    "writef-host": ("install-host.sh",
                    'mkdir -p "$(dirname "$full")"; swg_mode_first "$full" "$m"; cat > "$full"\n  ok',
                    'mkdir -p "$(dirname "$full")"; cat > "$full"\n  chmod "$m" "$full" 2>/dev/null || true; ok', "[2]"),
    "writef-atomic": ("install-host.sh",
                      'swg_mode_first "$full.new" "$m"; cat > "$full.new"\n  mv -f',
                      'cat > "$full.new"\n  chmod "$m" "$full.new" 2>/dev/null || true; mv -f', "[2]"),
    "writef-node": ("install-node.sh",
                    'swg_mode_first "$full" "$m"; cat > "$full"; ok',
                    'cat > "$full"; chmod "$m" "$full" 2>/dev/null || true; ok', "[2]"),
    "docker-env": ("install-docker.sh",
                   ('swg_mode_first "$PREFIX$INSTALL_DIR/.env" 600   # 0600 before its first byte',
                    'ok "${_WROTE:-wrote} $INSTALL_DIR/.env (profile $PROFILE)"'),
                   (': # 0600 before its first byte',
                    'chmod 600 "$PREFIX$INSTALL_DIR/.env" 2>/dev/null || true\nok "${_WROTE:-wrote} $INSTALL_DIR/.env (profile $PROFILE)"'),
                   "[3]"),
    "seed-access": ("lib/common.sh",
                    ('0o600)   # 0600 from its first byte (swg_mode_first)\nst = os.stat(os.path.dirname(os.path.abspath(p)))',
                     'with os.fdopen(fd, "w") as f: json.dump(d, f, indent=2)\nos.replace(tmp, p)\nPYACC'),
                    ('0o644)   # 0600 from its first byte (swg_mode_first)\nst = os.stat(os.path.dirname(os.path.abspath(p)))',
                     'with os.fdopen(fd, "w") as f: json.dump(d, f, indent=2)\nos.replace(tmp, p); os.chmod(p, 0o600)\nPYACC'),
                    "[4] seed_access_settings"),
    "forget-pw": ("lib/common.sh",
                  'fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)   # 0600 from its first byte (swg_mode_first)\n'
                  'with os.fdopen(fd, "w") as f:\n    f.write("\\n".join(lines))\n',
                  'with open(tmp, "w") as f:\n    f.write("\\n".join(lines))\nos.chmod(tmp, 0o600)\n', "[4] docker_env_forget_password"),
    "docker-nodes": ("install-docker.sh",
                     'fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600); os.fchmod(fd, 0o640)   # before its first byte; its group reads it: swg-sub is not root\n'
                     'with os.fdopen(fd, "w") as f: json.dump(nodes, f, indent=2)',
                     'with open(path, "w") as f: json.dump(nodes, f, indent=2)\nos.chmod(path, 0o640)', "[4] install-docker.sh"),
    "docker-nodes-shut": ("install-docker.sh", 'os.fchmod(fd, 0o640)   # before its first byte; its group', 'os.fchmod(fd, 0o600)   # before its first byte; its group', "[4] install-docker.sh"),
    "update-seed": ("update.sh",
                    'fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)   # 0600 from its first byte, as its other writers',
                    'fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)   # 0600 from its first byte, as its other writers',
                    "[4] ensure_access_seed"),
    "update-seed-owner": ("update.sh", 'os.fchown(fd, st.st_uid, st.st_gid)                  # it cannot read (an older seed',
                          'pass                                                 # it cannot read (an older seed', "[4] ensure_access_seed"),
    "seed-access-owner": ("lib/common.sh", 'os.fchown(fd, st.st_uid, st.st_gid)                  # it cannot read, and an unreadable',
                          'pass                                                 # it cannot read, and an unreadable',
                          "[4] seed_access_settings"),
    "update-nodes": ("update.sh",
                     '    os.fchown(fd, st.st_uid, st.st_gid); os.fchmod(fd, st.st_mode & 0o7777)          # then the store\'s own, still empty\n'
                     '    with os.fdopen(fd, "w") as f:\n        json.dump(nodes, f, indent=2); f.write("\\n")\n',
                     '    os.fchmod(fd, 0o644)\n    with os.fdopen(fd, "w") as f:\n        json.dump(nodes, f, indent=2); f.write("\\n")\n'
                     '    os.chown(tmp, st.st_uid, st.st_gid); os.chmod(tmp, st.st_mode & 0o7777)\n',
                     "[4] seed_local_node_ep"),
    "netctl-conf": ("swg-netctl",
                    '    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)\n    with os.fdopen(fd, "w") as f:\n        f.write(body)\n',
                    '    with open(tmp, "w") as f:\n        f.write(body)\n    os.chmod(tmp, 0o600)\n', "[4] swg-netctl"),
    "passwd": ("swg-passwd",
               '        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)\n        os.fchmod(fd, 0o640)\n'
               '        with os.fdopen(fd, "w") as f:\n            f.write("%s:%s\\n" % (user, hashval))\n',
               '        with open(tmp, "w") as f:\n            f.write("%s:%s\\n" % (user, hashval))\n        os.chmod(tmp, 0o640)\n', "[4] swg-passwd"),
    "auth-host": ("install-host.sh",
                  ('swg_mode_first "$PREFIX$ETC_DIR/auth" 640   # 640 before its first byte', 'PYAUTH\n  fi\n  run chown root:swg "$ETC_DIR/auth"'),
                  (': # 640 before its first byte',
                   'PYAUTH\n  fi\n  chmod 640 "$PREFIX$ETC_DIR/auth" 2>/dev/null || true; run chown root:swg "$ETC_DIR/auth"'),
                  "[5] mk_auth_file"),
    "entrypoint": ("docker/entrypoint.sh",
                   ('    ( umask 077; : >> "$SWG_PANEL_AUTH" ); chmod 600 "$SWG_PANEL_AUTH"\n', "PY\n    log \"login configured for user '$PANEL_USER'\""),
                   ("", "PY\n    chmod 600 \"$SWG_PANEL_AUTH\"\n    log \"login configured for user '$PANEL_USER'\""),
                   "[5] docker/entrypoint.sh"),
    "convert-conf": ("convert.sh",
                     ('  swg_mode_first "$dest" 600   # 0600 before its first byte: the private key (lib/common.sh)\n',
                      '    else cp "$src" "$dest"; fi\n    return 0', '  \' "$src" > "$dest"\n}'),
                     ("", '    else cp "$src" "$dest"; fi\n    chmod 600 "$dest"; return 0', '  \' "$src" > "$dest"\n  chmod 600 "$dest"\n}'),
                     "[6] convert.sh import_bare_conf"),
    "node-genconf": ("docker/node-entrypoint.sh",
                     ('  ( umask 077; : >> "$_dest" ); chmod 600 "$_dest"\n', '  } > "$_dest"\n  if [ "$_plain" = yes ]'),
                     ("", '  } > "$_dest"\n  chmod 600 "$_dest"\n  if [ "$_plain" = yes ]'),
                     "[6] docker/node-entrypoint.sh"),
    "node-rebuilt": ("install-node.sh", '      swg_mode_first "$dir/$n.conf" 600   # 0600 before its first byte: showconf prints the private key (lib/common.sh)\n',
                     "", "[6] install-node.sh"),
    "docker-nodeconfs": ("install-docker.sh", '    swg_mode_first "$dest" 600   # 0600 before its first byte: the private key (lib/common.sh)\n', "",
                         "[6] install-docker.sh"),
    "convert-env": ("convert.sh", '  swg_mode_first "$DOCKER_DIR/.env" 600   # 0600 before its first byte: the tokens, the node\'s key (lib/common.sh)\n',
                    "", "[6] convert.sh's .env"),
    "netctl-cf15": ("swg-netctl",
                    '    with os.fdopen(os.open(svc["key"], os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:',
                    '    with open(svc["key"], "wb") as f:', "[4] swg-netctl, a new Cloudflare Origin key"),
    "entry-cf15-sub": ("docker/entrypoint.sh", '( umask 077; : >> "$SK" ); chmod 640 "$SK"; ', "", "[6] docker/entrypoint.sh, swg-sub's"),
    "entry-cf15-panel": ("docker/entrypoint.sh", '( umask 077; : >> "$SWG_PANEL_TLS_KEY" ); chmod 600 "$SWG_PANEL_TLS_KEY"; ', "",
                         "[6] docker/entrypoint.sh, the panel's"),
    "scan": ("install-docker.sh", '  printf \'reset\\n\' > "$s/vault.reset" 2>/dev/null && chmod 640 "$s/vault.reset" 2>/dev/null || true',
             '  printf \'reset\\n\' > "$s/vault.reset" 2>/dev/null && chmod 640 "$s/vault.reset" 2>/dev/null || true\n'
             '  printf \'%s\\n\' "$PANEL_PASSWORD" > "$s/pw.keep" && chmod 600 "$s/pw.keep"', "[7]"),
}
PLANT = None
if "--perturb" in sys.argv:
    i = sys.argv.index("--perturb")
    PLANT = sys.argv[i + 1] if i + 1 < len(sys.argv) else ""
    if PLANT not in PLANTS:
        print("unknown plant %r — one of: %s" % (PLANT, ", ".join(PLANTS)))
        sys.exit(2)
FAILS = []


def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — %s" % (str(detail)[:900],)) if detail and not cond else ""), flush=True)
    if not cond:
        FAILS.append(name)


T = tempfile.mkdtemp(prefix="secretfb-")
SRC = os.path.join(T, "src")
copy_tree(ROOT, SRC, ignore=shutil.ignore_patterns(".git", "dryrun", "node_modules", "*.png", "scratchpad", "docs",
                                                  ".campaign", "__pycache__", "forks", "screenshots"))
if PLANT:
    f, fixed, before, _ = PLANTS[PLANT]
    p = os.path.join(SRC, f)
    s = open(p, encoding="utf-8").read()
    for fx, bf in zip(*((fixed, before) if isinstance(fixed, tuple) else ((fixed,), (before,)))):
        if s.count(fx) != 1:
            print("PERTURB FAILED — anchor missing (found %d times) for %s: this run would FALSE-PASS" % (s.count(fx), PLANT))
            sys.exit(2)
        s = s.replace(fx, bf, 1)
    open(p, "w", encoding="utf-8").write(s)
    print("planted %s into %s" % (PLANT, f))


def text(f):
    return open(os.path.join(SRC, f), encoding="utf-8").read()


def fn(src, name):
    """A shell function's whole text, lifted from its script."""
    m = re.search(r"^%s\(\)\{" % re.escape(name), src, re.M)
    assert m, "cannot lift " + name
    lines = src[m.start():].split("\n")
    for k, l in enumerate(lines):
        if l.split("  #")[0].rstrip().endswith("}"):
            t = "\n".join(lines[:k + 1]) + "\n"
            if subprocess.run(["bash", "-n"], input=t, capture_output=True, text=True).returncode == 0:
                return t
    raise AssertionError("unterminated " + name)


def heredoc(src, opener, tag):
    """The body of the heredoc that starts on the line holding `opener` and ends at the line `tag`."""
    a = src.index(opener)
    a = src.index("\n", a) + 1
    b = src.index("\n" + tag + "\n", a - 1)
    return src[a:b + 1]


# ── the shims: each records the mode of the file its output goes to, before a byte of it is written ─────────────────────
SHIM = os.path.join(T, "shim")
SHIMPY = os.path.join(SHIM, "py")
os.makedirs(SHIMPY)
REAL = {n: shutil.which(n) for n in ("cat", "python3", "awk")}
for n, real in REAL.items():
    with open(os.path.join(SHIM, n), "w") as f:
        f.write('#!/bin/bash\n'
                't="$(readlink /proc/$$/fd/1 2>/dev/null)"\n'
                'case "$t" in /*) [ -f "$t" ] && [ -n "${SWG_FB_LOG:-}" ] && '
                'printf \'%s %s\\n\' "$(stat -L -c %a /proc/$$/fd/1 2>/dev/null)" "$t" >> "$SWG_FB_LOG";; esac\n'
                + ('export PYTHONPATH="%s${PYTHONPATH:+:$PYTHONPATH}"\n' % SHIMPY if n == "python3" else "")
                + 'exec %s "$@"\n' % real)
    os.chmod(os.path.join(SHIM, n), 0o755)
with open(os.path.join(SHIMPY, "sitecustomize.py"), "w") as f:
    f.write('''import builtins, os
_LOG = os.environ.get("SWG_FB_LOG")
if _LOG:
    _open, _fdopen, _fchown = builtins.open, os.fdopen, os.fchown
    def _note(line):
        with _open(_LOG, "a") as f:
            f.write(line + "\\n")
    def _name(fd):
        return os.readlink("/proc/self/fd/%d" % fd)
    class _First:
        def __init__(self, f):
            self._f, self._seen = f, False
        def _first(self):
            if not self._seen:
                self._seen = True
                try:
                    fd = self._f.fileno()
                    _note("%o %s" % (os.fstat(fd).st_mode & 0o777, _name(fd)))
                except Exception:
                    pass
        def write(self, *a):
            self._first(); return self._f.write(*a)
        def writelines(self, *a):
            self._first(); return self._f.writelines(*a)
        def __enter__(self):
            self._f.__enter__(); return self
        def __exit__(self, *a):
            return self._f.__exit__(*a)
        def __iter__(self):
            return iter(self._f)
        def __getattr__(self, k):
            return getattr(self._f, k)
    def _writing(mode):
        return any(c in mode for c in "wax+")
    def _wopen(file, mode="r", *a, **k):
        f = _open(file, mode, *a, **k)
        return _First(f) if _writing(mode) and file != _LOG else f
    def _wfdopen(fd, mode="r", *a, **k):
        f = _fdopen(fd, mode, *a, **k)
        return _First(f) if _writing(mode) else f
    def _wfchown(fd, uid, gid):
        try:
            _note("fchown %d %d %s" % (uid, gid, _name(fd)))
        except Exception:
            pass
        return _fchown(fd, uid, gid)
    builtins.open, os.fdopen, os.fchown = _wopen, _wfdopen, _wfchown
''')

LOGN = [0]


def newlog():
    LOGN[0] += 1
    p = os.path.join(T, "fb-%d.log" % LOGN[0])
    open(p, "w").close()
    return p


def env_for(log, **kw):
    e = {k: v for k, v in os.environ.items() if k.lower() not in ("http_proxy", "https_proxy", "all_proxy", "no_proxy")}
    e.update(PATH=SHIM + ":" + os.environ.get("PATH", "/usr/bin:/bin"), SWG_FB_LOG=log)
    e.update(kw)
    return e


def sh(script, log, args=(), stdin=None, **kw):
    """bash under umask 022 — what every installer sets at its top — with the shims first on PATH."""
    return subprocess.run(["bash", "-c", "umask 022\n" + script, "_", *args], cwd=SRC, env=env_for(log, **kw),
                          input=stdin, capture_output=True, text=True, timeout=300)


def py(program, log, args=(), **kw):
    return sh('exec python3 - "$@"', log, args=args, stdin=program, **kw)


def births(log):
    """[(mode at the first byte, path)] as the shims saw them."""
    out = []
    for line in open(log):
        m = re.fullmatch(r"([0-7]{3,4}) (/.*)", line.rstrip("\n"))
        if m:
            out.append((int(m.group(1), 8), m.group(2)))
    return out


def first(log, path):
    return [m for m, p in births(log) if p == path]


def fchowns(log, path):
    return [tuple(int(x) for x in line.split()[1:3]) for line in open(log)
            if line.startswith("fchown ") and line.rstrip("\n").split(" ", 3)[3] == path]


def mode(path):
    try:
        return os.stat(path).st_mode & 0o777
    except OSError:
        return None


def at_rest(path):
    """The mode of the file a temporary name became (x.tmp, x.new, x.swg-seed.tmp → x), or of the file itself."""
    for cand in (path, re.sub(r"(\.swg-seed\.tmp|\.tmp|\.new)$", "", path)):
        m = mode(cand)
        if m is not None:
            return m
    return None


def wider_at_birth(log):
    """Every file that was more open at its first byte than it is at rest (group or other bits it does not keep)."""
    return [(oct(b), oct(r), p) for b, p in births(log) for r in [at_rest(p)] if r is not None and b & ~r & 0o077]


COMMON = '. "%s/lib/common.sh"\n' % SRC
H, N, D = text("install-host.sh"), text("install-node.sh"), text("install-docker.sh")
C, U, E = text("convert.sh"), text("update.sh"), text("docker/entrypoint.sh")
LIB = text("lib/common.sh")
W = os.path.join(T, "w")
os.makedirs(W)


def wpath(*parts):
    p = os.path.join(W, *parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def put(path, body, m):
    with open(path, "w") as f:
        f.write(body)
    os.chmod(path, m)


# ── [1] the helper ─────────────────────────────────────────────────────────────────────────────────────────────────────
print("[1] swg_mode_first, under umask 022")
log = newlog()
a, b, c = wpath("h", "new.secret"), wpath("h", "old.secret"), wpath("h", "asked644")
put(b, "old content\n", 0o644)
r = sh(COMMON + 'for x in "$1:600" "$2:600" "$3:644"; do f="${x%:*}"; swg_mode_first "$f" "${x##*:}"; printf s | cat > "$f"; done\n',
       log, args=(a, b, c))
check("[1] it ran", r.returncode == 0, (r.returncode, r.stderr[-300:]))
check("[1] a new file is 0600 at its first byte", first(log, a) == [0o600], (first(log, a), births(log)))
check("[1] one already there (0644) is 0600 before it is emptied and written",
      first(log, b) == [0o600] and open(b).read() == "s", (first(log, b), mode(b)))
check("[1] the mode asked is the mode it ends with (644 stays 644)", mode(c) == 0o644, oct(mode(c) or 0))

# ── [2] writef / writef_atomic ─────────────────────────────────────────────────────────────────────────────────────────
print("\n[2] writef and writef_atomic")
for label, src, name in (("install-host.sh writef", H, "writef"), ("install-host.sh writef_atomic", H, "writef_atomic"),
                         ("install-node.sh writef", N, "writef")):
    log, pre = newlog(), wpath("wf-" + name + str(LOGN[0]), "x")[:-2]
    r = sh(COMMON + 'ok(){ :; }\nPREFIX=%s\n%sprintf secret | %s /etc/s600 600\nprintf secret | %s /etc/s640 640\n'
           % (pre, fn(src, name), name, name), log)
    sfx = ".new" if name == "writef_atomic" else ""
    for want in (0o600, 0o640):
        p = pre + "/etc/s%o" % want
        check("[2] %s: %o at its first byte, %o at rest, the content in" % (label, want, want),
              r.returncode == 0 and first(log, p + sfx) == [want] and mode(p) == want and open(p).read() == "secret",
              (r.returncode, r.stderr[-300:], first(log, p + sfx), oct(mode(p) or 0), births(log)))

# ── [3] the dry runs ───────────────────────────────────────────────────────────────────────────────────────────────────
print("\n[3] the dry runs: no file a `cat` writes is wider at its first byte than at rest")
DOCK = os.path.join(T, "opt-swg-panel-docker")
DRY = (
    ("install-host.sh as a master", ["install-host.sh", "--dry-run"],
     dict(ROLE="master", SERVE_MODE="internal", TLS_MODE="selfsigned", BASIC_PASS="dry-run-pass", PANEL_DOMAIN="127.0.0.1",
          PORT="2087"),
     {"/etc/swg-panel/install.conf": 0o600, "/etc/swg-panel/fleet.json": 0o640, "/var/lib/swg-panel/nodes.json": 0o600,
      "/etc/swg-agent/config.json": 0o640}),
    ("install-node.sh", ["install-node.sh", "--dry-run"],
     dict(PANEL_URL="https://203.0.113.9:8443", NODE_TOKEN="tok-dry"), {"/etc/swg-agent/config.json": 0o640}),
    ("install-docker.sh as a master", ["install-docker.sh", "master", "--dry-run"], dict(SWG_DOCKER_DIR=DOCK),
     {DOCK + "/.env": 0o600}),
)
for label, argv, kw, want in DRY:
    log = newlog()
    r = subprocess.run(["bash", *argv], cwd=SRC, env=env_for(log, **kw), stdin=subprocess.DEVNULL, capture_output=True,
                       text=True, timeout=600)
    out = r.stdout + r.stderr
    check("[3] %s: the dry run completed" % label, r.returncode == 0 and "DRY RUN done" in out, (r.returncode, out[-400:]))
    b = births(log)
    check("[3] %s: the shim saw what it wrote (%d files)" % (label, len(b)), len(b) >= len(want), b)
    check("[3] %s: no file wider at its first byte than at rest" % label, not wider_at_birth(log), wider_at_birth(log))
    for path, m in want.items():
        full = os.path.join(SRC, "dryrun") + path
        check("[3] %s: %s is %o from its first byte" % (label, path.replace(T, "<tmp>"), m),
              first(log, full) == [m] and mode(full) == m, (first(log, full), oct(mode(full) or 0)))

# ── [4] the Python writers ─────────────────────────────────────────────────────────────────────────────────────────────
print("\n[4] the Python writers")
STUBS = 'have(){ command -v "$1" >/dev/null 2>&1; }; warn(){ echo "WARN $*"; }; ok(){ :; }; sub(){ :; }\n'
for case in ("there", "new"):
    log, ps = newlog(), wpath("seed-" + case, "panel-settings.json")
    if case == "there":
        put(ps, '{"access": {}}', 0o600)
    r = sh(COMMON + STUBS + 'PANEL_DOMAIN=panel.example PORT=8443 TLS_MODE=letsencrypt CF_TOKEN=cf-secret seed_access_settings "$1"\n',
           log, args=(ps,))
    check("[4] seed_access_settings (lib/common.sh), the file %s: 0600 from its first byte, the token in" % case,
          r.returncode == 0 and first(log, ps + ".tmp") == [0o600] and mode(ps) == 0o600 and "cf-secret" in open(ps).read(),
          (r.returncode, r.stdout[-300:], r.stderr[-300:], births(log), oct(mode(ps) or 0)))
    dst = os.stat(os.path.dirname(ps))
    check("[4] seed_access_settings (lib/common.sh), the file %s: given to the state directory's owner before the rename" % case,
          fchowns(log, ps + ".tmp") == [(dst.st_uid, dst.st_gid)], (fchowns(log, ps + ".tmp"), open(log).read()[-400:]))

log, envf = newlog(), wpath("forget", ".env")
put(envf, "PANEL_PASSWORD=pw-secret\nCF_TOKEN=cf-secret\n", 0o600)
r = py(heredoc(LIB, "<<'PYENV'", "PYENV"), log, args=(envf,))
check("[4] docker_env_forget_password (lib/common.sh): the .env 0600 from its first byte, the password out",
      r.returncode == 0 and first(log, envf + ".tmp") == [0o600] and mode(envf) == 0o600
      and "PANEL_PASSWORD=(preserved)" in open(envf).read(), (r.returncode, r.stderr[-300:], births(log), oct(mode(envf) or 0)))

DN = heredoc(D, 'python3 - "$ndir/nodes.json" "$NODE_NAME"', "PY")
for case in ("new", "there, 0644"):
    log, np_ = newlog(), wpath("dnodes-" + case.split(",")[0], "nodes.json")
    if case != "new":
        put(np_, "{}", 0o644)
    r = py(DN, log, args=(np_, "local", "#3b82f6", ""), SWG_TOK="tok-secret")
    check("[4] install-docker.sh, a master's nodes.json (%s): 0640 from its first byte, swg-sub's group reads it and nobody else" % case,
          r.returncode == 0 and first(log, np_) == [0o640] and mode(np_) == 0o640 and "local" in json.load(open(np_)),
          (r.returncode, r.stderr[-300:], births(log), oct(mode(np_) or 0)))

ACC = heredoc(U, 'python3 - "$ps" <<\'PYACC\'', "PYACC")
for case in ("there", "new"):
    log, ps = newlog(), wpath("useed-" + case, "panel-settings.json")
    if case == "there":
        put(ps, '{"access": {"tls": {"cf_token": "cf-secret"}}}', 0o600)
    owner = os.stat(os.path.dirname(ps))
    r = py(ACC, log, args=(ps,), PANEL_DOMAIN="panel.example", PORT="8443", TLS_MODE="letsencrypt", PROXIED="no")
    check("[4] ensure_access_seed (update.sh), the file %s: 0600 from its first byte (it was 0644, root's, until the "
          "panel's next save)" % case,
          r.returncode == 0 and "public URL" in r.stdout and first(log, ps + ".tmp") == [0o600] and mode(ps) == 0o600,
          (r.returncode, r.stdout[-200:], r.stderr[-300:], births(log), oct(mode(ps) or 0)))
    check("[4] ensure_access_seed (update.sh), the file %s: given to the state directory's owner — the panel reads it "
          "as its own user" % case,
          fchowns(log, ps + ".tmp") == [(owner.st_uid, owner.st_gid)], (fchowns(log, ps + ".tmp"), open(log).read()[-400:]))

log = newlog()
np_, cp_ = wpath("useednode", "nodes.json"), wpath("useednode", "config.json")
put(np_, json.dumps({"n1": {"token_sha": hashlib.sha256(b"tok-local").hexdigest(), "endpoint_host": ""}}), 0o600)
put(cp_, json.dumps({"panel": {"url": "https://127.0.0.1:8443", "token": "tok-local"}, "endpoint_host": "192.0.2.10",
                     "interfaces": {}}), 0o640)
r = py(heredoc(U, "<<'PYSEED'", "PYSEED"), log, args=("write", np_, cp_), SWG_LOCAL_ADDRS="192.0.2.10")
check("[4] seed_local_node_ep (update.sh): the store's mode (0600) from its first byte, the endpoint seeded",
      r.returncode == 0 and first(log, np_ + ".swg-seed.tmp") == [0o600] and mode(np_) == 0o600
      and json.load(open(np_))["n1"]["endpoint_host"] == "192.0.2.10",
      (r.returncode, r.stdout[-200:], r.stderr[-300:], births(log), oct(mode(np_) or 0)))

LOADER = '''import importlib.machinery, importlib.util, sys
def load(name, path):
    l = importlib.machinery.SourceFileLoader(name, path)
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, l)); l.exec_module(m); return m
'''
log, conf = newlog(), wpath("netctl", "install.conf")
put(conf, "PANEL_DOMAIN=old.example\nCF_TOKEN=cf-secret\n", 0o600)
r = py(LOADER + 'M = load("netctl_fb", sys.argv[1]); M.CONF = sys.argv[2]; M.DRYRUN = False\n'
       'M._update_conf({"PANEL_DOMAIN": "new.example"})\n', log, args=(os.path.join(SRC, "swg-netctl"), conf))
check("[4] swg-netctl, install.conf: 0600 from its first byte (it runs under the service's umask 022)",
      r.returncode == 0 and first(log, conf + ".tmp") == [0o600] and mode(conf) == 0o600
      and "PANEL_DOMAIN=new.example" in open(conf).read() and "CF_TOKEN=cf-secret" in open(conf).read(),
      (r.returncode, r.stderr[-400:], births(log), oct(mode(conf) or 0)))

log, cdir = newlog(), wpath("cf15", "x")[:-2]
r = py(LOADER + 'import io, json\nM = load("netctl_cf", sys.argv[1]); M.DRYRUN = False\n'
       'class _R(io.BytesIO):\n    def __enter__(self): return self\n    def __exit__(self, *a): return False\n'
       'M.urllib.request.urlopen = lambda req, timeout=0: _R(json.dumps({"success": True, "result": {"certificate": "-----CERT-----"}}).encode())\n'
       'M._issue_cf15({"cert": sys.argv[2] + "/fullchain.pem", "key": sys.argv[2] + "/key.pem"}, ["panel.example"], {"cf_origin_token": "t"})\n',
       log, args=(os.path.join(SRC, "swg-netctl"), cdir))
check("[4] swg-netctl, a new Cloudflare Origin key: 0600 from its first byte (its cert is public, 0644)",
      r.returncode == 0 and first(log, cdir + "/key.pem") == [0o600] and mode(cdir + "/key.pem") == 0o600
      and b"PRIVATE KEY" in open(cdir + "/key.pem", "rb").read(), (r.returncode, r.stderr[-400:], births(log), oct(mode(cdir + "/key.pem") or 0)))

log, auth = newlog(), wpath("passwd", "auth")
r = py(LOADER + 'M = load("passwd_fb", sys.argv[1])\nM._write_auth("admin", "pbkdf2_sha256$1$c2FsdA==$aGFzaA==")\n', log,
       args=(os.path.join(SRC, "swg-passwd"),), SWG_PANEL_AUTH=auth)
check("[4] swg-passwd, the login file: 640 from its first byte",
      r.returncode == 0 and first(log, auth + ".tmp") == [0o640] and mode(auth) == 0o640 and open(auth).read().startswith("admin:"),
      (r.returncode, r.stderr[-400:], births(log), oct(mode(auth) or 0)))

# ── [5] the login file, printed by a program ───────────────────────────────────────────────────────────────────────────
print("\n[5] the login file, printed into place")
log, etc, st = newlog(), wpath("mkauth", "etc", "x")[:-2], wpath("mkauth", "state", "x")[:-2]
r = sh(COMMON + 'ok(){ :; }; warn(){ :; }; run(){ :; }\nDRYRUN=false; PREFIX=""; ETC_DIR=%s; STATE_DIR=%s; BASIC_USER=admin; '
       'BASIC_PASS=pw-secret\n%smk_auth_file\n' % (etc, st, fn(H, "mk_auth_file")), log)
check("[5] mk_auth_file (install-host.sh): 640 from its first byte",
      r.returncode == 0 and first(log, etc + "/auth") == [0o640] and mode(etc + "/auth") == 0o640
      and open(etc + "/auth").read().startswith("admin:pbkdf2_sha256$"),
      (r.returncode, r.stderr[-300:], births(log), oct(mode(etc + "/auth") or 0)))

a = E.index('    mkdir -p "$(dirname "$SWG_PANEL_AUTH")"\n')
b = E.index("    log \"login configured for user '$PANEL_USER'\"\n", a)
log, auth = newlog(), wpath("entry", "data", "etc", "auth")
r = sh('log(){ :; }\n' + E[a:b], log, SWG_PANEL_AUTH=auth, PANEL_PASSWORD="pw-secret", PANEL_USER="admin")
check("[5] docker/entrypoint.sh: 0600 from its first byte (./data on the host)",
      r.returncode == 0 and first(log, auth) == [0o600] and mode(auth) == 0o600 and open(auth).read().startswith("admin:"),
      (r.returncode, r.stderr[-300:], births(log), oct(mode(auth) or 0)))

# ── [6] convert.sh's conf, driven; the writers only a live box reaches, read ───────────────────────────────────────────
print("\n[6] the interface confs and convert.sh's .env")
log, srcc, dest = newlog(), wpath("conv", "awg0.src"), wpath("conv", "awg0.conf")
put(srcc, "[Interface]\nPrivateKey = cHJpdmF0ZS1rZXk=\nAddress = 10.66.66.1/24\nListenPort = 51820\n", 0o600)
r = sh(COMMON + 'conf_is_adopted(){ return 1; }; detect_wan(){ echo eth0; }\n%simport_bare_conf "$1" "$2"\n'
       % fn(C, "import_bare_conf"), log, args=(srcc, dest))
check("[6] convert.sh import_bare_conf: the private key 0600 from its first byte",
      r.returncode == 0 and first(log, dest) == [0o600] and mode(dest) == 0o600 and "PrivateKey" in open(dest).read(),
      (r.returncode, r.stderr[-300:], births(log), oct(mode(dest) or 0)))

NE = text("docker/node-entrypoint.sh")
log, adir = newlog(), wpath("nodeconfs", "x")[:-2]
ECHO = ('echo(){ if [ -z "${_FB:-}" ]; then _p=$BASHPID; _t="$(readlink /proc/$_p/fd/1 2>/dev/null)"; case "$_t" in /*) '
        '[ -f "$_t" ] && { printf \'%s %s\\n\' "$(stat -L -c %a /proc/$_p/fd/1)" "$_t" >> "$SWG_FB_LOG"; _FB=1; };; esac; fi; '
        'builtin echo "$@"; }\n')   # $BASHPID taken first: inside $( ) it is the substitution's own
r = sh('AWG_DIR=%s; awg(){ builtin echo "a2V5LWJ5dGVz"; }; log(){ :; }\n%s%sgen_conf wg9 51820 10.9.0.1/24 yes\n'
       % (adir, ECHO, fn(NE, "gen_conf")), log)
check("[6] docker/node-entrypoint.sh gen_conf: the new private key 0600 from its first byte",
      r.returncode == 0 and first(log, adir + "/wg9.conf")[:1] == [0o600] and mode(adir + "/wg9.conf") == 0o600
      and "PrivateKey = a2V5LWJ5dGVz" in open(adir + "/wg9.conf").read(),
      (r.returncode, r.stderr[-300:], births(log), oct(mode(adir + "/wg9.conf") or 0)))


def made_private_first(src, write, target, label):
    """The statement that writes `target` (its first line holds `write`) comes right after the line that makes it private."""
    lines = src.split("\n")
    at = [k for k, l in enumerate(lines) if write in l]
    prev = ""
    if len(at) == 1:
        k = at[0] - 1
        while k >= 0 and (not lines[k].strip() or lines[k].strip().startswith("#")):
            k -= 1
        prev = lines[k].strip() if k >= 0 else ""
    check("[6] %s: made private on the line before it is written" % label,
          len(at) == 1 and prev.startswith('swg_mode_first "%s" 600' % target), (len(at), prev))


made_private_first(fn(N, "reconstruct_live_orphans"), "{ is_sys_iface \"$n\" || echo '#swg:onboarded';", "$dir/$n.conf",
                   "install-node.sh, a live interface's conf rebuilt from showconf")
check("[6] install-node.sh: …and that statement is the one that writes it",
      re.search(r"\} > \"\$dir/\$n\.conf\" 2>/dev/null", fn(N, "reconstruct_live_orphans")) is not None)
made_private_first(fn(D, "migrate_baremetal_ifaces"), "grep -viE '^[[:space:]]*Post(Up|Down)[[:space:]]*=' \"$src\" > \"$dest\"",
                   "$dest", "install-docker.sh, a bare interface's conf for the container")
made_private_first(C, 'cat > "$DOCKER_DIR/.env" <<EOF', "$DOCKER_DIR/.env", "convert.sh's .env")
for who, var, md in (("swg-sub's", "$SK", "640"), ("the panel's", "$SWG_PANEL_TLS_KEY", "600")):        # swg-sub reads its own as root's group
    w = "printf '%%s\\n' \"$key\" > \"%s\"" % var
    check("[6] docker/entrypoint.sh, %s Cloudflare Origin key: 0%s before it is written (a first cf15 start, ./data/etc/tls)" % (who, md),
          E.count(w) == 1 and E.count('( umask 077; : >> "%s" ); chmod %s "%s"; %s' % (var, md, var, w)) == 1, (E.count(w), who))

# ── [7] the source, scanned ────────────────────────────────────────────────────────────────────────────────────────────
print("\n[7] no writer makes its file private within three lines AFTER writing it (a nearby guard; the far ones are [3]–[6]'s)")
# a name here is written and chmod-ed after, and that is all right — each with its reason
ALLOW = {
    "users.json": "the roster seeded as '{}': nothing in it yet",
    "vault.reset": "a one-word marker; only its existence is read",
    "$LC_LOG": "created EMPTY (`: >`), private before the tee writes a line",
}
SCAN = ("install-host.sh", "install-node.sh", "install-docker.sh", "convert.sh", "update.sh", "uninstall.sh", "bootstrap.sh",
        "lib/common.sh", "docker/entrypoint.sh", "docker/node-entrypoint.sh", "swg-netctl", "swg-passwd", "swg-app-code")
late = []
for f in SCAN:
    lines = text(f).split("\n")
    for k, l in enumerate(lines):
        code = l.split(" #")[0]
        for m in re.finditer(r'(?<![>&0-9<])>\s*(?:"([^"]+)"|([^\s"\'<>;&|()]+))', code):    # a shell `> f`, not `>>`
            tgt = m.group(1) or m.group(2)
            if tgt.startswith(("&", "/dev/")) or code[:m.start()].rstrip().endswith(":") or any(n in tgt for n in ALLOW):
                continue
            near = "\n".join(lines[max(0, k - 8):k + 1])
            if "swg_mode_first" in near or "umask 077" in near:
                continue
            after = "\n".join([code[m.end():]] + lines[k + 1:k + 4])
            if re.search(r'chmod (0?6[04]0|0?600) "?%s"?' % re.escape(tgt), after):
                late.append("%s:%d %s" % (f, k + 1, l.strip()[:120]))
        for m in re.finditer(r'open\((\w+(?:\s*\+\s*"[^"]*")?),\s*"w"', code):                 # a Python open(f, "w")
            tgt = m.group(1)
            after = "\n".join(lines[k:k + 4])
            if re.search(r"os\.chmod\(%s,\s*0o6[04]0\)" % re.escape(tgt), after) and not any(n in after for n in ALLOW):
                late.append("%s:%d %s" % (f, k + 1, l.strip()[:120]))
check("[7] none within three lines in %d files (allowed: %s)" % (len(SCAN), ", ".join(ALLOW)), not late, late)

print()
shutil.rmtree(T, ignore_errors=True)
if PLANT:
    want = PLANTS[PLANT][3]
    red = [x for x in FAILS if x.startswith(want)]
    if red:
        print("RED as expected — plant %s turned %s red (%d)" % (PLANT, want, len(red)))
        sys.exit(1)
    print("PERTURB FAILED — plant %s NOT CAUGHT by %s (failed: %s)" % (PLANT, want, FAILS or "nothing"))
    sys.exit(0)
if FAILS:
    print("FAILED: %d — %s" % (len(FAILS), FAILS))
    sys.exit(1)
print("ALL PASS")
