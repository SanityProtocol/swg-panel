#!/usr/bin/env python3
"""Self-test — LET'S ENCRYPT ORDERS ASK FOR AN ec-384 KEY (1.8.12 item 32, a client's report 2026-12-10).

acme.sh 3.1.8, which get.acme.sh serves, refuses `--keylength ec-256` without --force ("no longer recommended, please use
ec-384"). Every fresh bare-metal install with letsencrypt / letsencrypt-ip / cloudflare fell back to a self-signed
certificate, and swg-netctl's issue-cert failed on any box with 3.1.8.

  [1] install-host.sh: both orders (the panel's own TLS, and behind nginx / caddy) ask for ec-384; neither the installer
      nor swg-netctl orders ec-256 any more
  [2] swg-netctl `_issue_acme`, a fake acme.sh in a sandbox:
      a new name → `--keylength ec-384`, no --force; an entry that records ec-384 → no --force, its RENEW_SKIP installs
      as before, and its failed order is not retried; an entry made at ec-256 that is not due → no --force, its
      RENEW_SKIP installs it as before (no order is made just to move it); one acme.sh refuses (due, or the names
      changed: createDomainKey stops at "Domain key exists", for ever on ≤3.1.7) → ordered again WITH --force, and the
      notice says the order failed, never that acme.sh refused it (an earlier step may have failed); that
      order failing puts the entry's key and conf back (createDomainKey wrote the new key before the CA answered), a key
      acme.sh removed comes back owner-only; a failed order that still left a NEW certificate keeps the new key; a
      successful one keeps it too; a dry run orders without --force and touches nothing
  [3] Docker: docker/entrypoint.sh still orders ec-256, which only the image's pinned acme.sh below 3.1.8 accepts — a bump
      of the Dockerfile's ACME_VERSION to 3.1.8 or later must move those orders too
  [4] CHANGELOG.md and CHANGELOG.ru.md say it

Run: python3 tests/acme_keylength_selftest.py      (0 = pass)
     --perturb   each fix taken back out must turn ITS OWN check red ("N plants, N caught").
"""
import importlib.machinery, importlib.util, os, re, shutil, stat, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRCS = {"NETCTL": "swg-netctl", "HOST": "install-host.sh", "ENTRY": "docker/entrypoint.sh", "DOCKERFILE": "Dockerfile",
        "CL": "CHANGELOG.md", "CLRU": "CHANGELOG.ru.md"}
PATHS = {k: os.environ.get("SWG_AKL_" + k) or os.path.join(ROOT, v) for k, v in SRCS.items()}
SRC = {k: open(p, encoding="utf-8").read() for k, p in PATHS.items()}

C1 = "[1] install-host.sh: the panel's own order asks for ec-384"
C1P = "[1] install-host.sh: the order behind nginx / caddy asks for ec-384"
C1N = "[1] neither install-host.sh nor swg-netctl orders ec-256"
C2NEW = "[2] a new name: --keylength ec-384, no --force"
C2SAME = "[2] an entry that records ec-384: no --force, and its RENEW_SKIP is installed as before"
C2ONCE = "[2] an entry that records ec-384: a failed order is not retried with --force"
C2SKIP = "[2] an entry made at ec-256, not due: no --force, its RENEW_SKIP is installed as before"
C2FORCE = "[2] an entry made at ec-256 that acme.sh refuses: ordered again WITH --force"
C2NOTE = "[2] …its notice says the plain order failed, not that acme.sh refused the key"
C2BACK = "[2] …that order failing: the entry's key and conf are put back as they were"
C2MODE = "[2] …a key file acme.sh removed comes back owner-only (0600)"
C2NEWCER = "[2] …a failed order that still left a NEW certificate keeps the new key"
C2OK = "[2] …a successful forced order keeps the new key and installs it"
C2DRY = "[2] a dry run (swg-netctl's own run()): one order without --force, the entry untouched"
C3 = "[3] Docker orders ec-256 only while its pinned acme.sh is below 3.1.8"
C4 = "[4] CHANGELOG.md and CHANGELOG.ru.md say it"

ORDER_HOST_1 = '      local args=(--issue -d "$PANEL_DOMAIN" --server letsencrypt --keylength ec-384)\n'
ORDER_HOST_2 = '      local args=(--issue -d "$PANEL_DOMAIN" --server letsencrypt --keylength ec-384)   # not ec-256'

# (file key, anchor, replacement, the check that must go red)
PLANTS = [
    ("NETCTL", 'ACME_KEYLENGTH = "ec-384"', 'ACME_KEYLENGTH = "ec-256"', C2NEW),
    ("NETCTL", '        rc, out = run(issue + ["--force"], env=env)\n', '        pass\n', C2FORCE),
    ("NETCTL", '    if rc not in (0, 2) and old_len != ACME_KEYLENGTH:',
     '    if rc not in (0, 2):', C2ONCE),
    ("NETCTL", '    rc, out = run(issue, env=env)\n    if rc not in (0, 2) and old_len',
     '    rc, out = run(issue + (["--force"] if old_len != ACME_KEYLENGTH else []), env=env)\n'
     '    if rc not in (0, 2) and old_len', C2SKIP),
    ("NETCTL", '    if DRYRUN:\n        return 0, "(dry-run)"\n', '    if DRYRUN:\n        return 1, "(dry-run)"\n', C2DRY),
    ("NETCTL", '"the order for %s over its %s key failed — ordering again', '"acme.sh refused %s\'s %s key — ordering again',
     C2NOTE),
    ("NETCTL", '        _acme_put_back(kept)            # the entry', '        pass            # the entry', C2BACK),
    ("NETCTL", '            if f.read() != kept["cer"][1]:\n                return\n',
     '            if f.read() != kept["cer"][1]:\n                pass\n', C2NEWCER),
    ("NETCTL", '0o600)\n            with os.fdopen(fd, "wb") as f:\n                f.write(data)\n        except OSError as e:\n'
     '            log(LOG_WARNING, "could not put', '0o644)\n            with os.fdopen(fd, "wb") as f:\n'
     '                f.write(data)\n        except OSError as e:\n            log(LOG_WARNING, "could not put', C2MODE),
    ("HOST", ORDER_HOST_1, ORDER_HOST_1.replace("ec-384", "ec-256"), C1),
    ("HOST", ORDER_HOST_2, ORDER_HOST_2.replace("ec-384)", "ec-256)"), C1P),
    ("DOCKERFILE", "ARG ACME_VERSION=3.1.4\n", "ARG ACME_VERSION=3.1.8\n", C3),
    ("CL", "**Let's Encrypt certificates again on a server with the newest acme.sh.**",
     "**Let's Encrypt certificates.**", C4),
]

if "--perturb" in sys.argv:
    caught, bad = 0, []
    for key, old, new, must in PLANTS:
        src = SRC[key]
        if src.count(old) != 1:
            bad.append("%s: anchor found %d times (stale plant) — %s" % (key, src.count(old), must)); continue
        with tempfile.NamedTemporaryFile("w", suffix="-plant", delete=False) as f:
            f.write(src.replace(old, new))
        try:
            r = subprocess.run([sys.executable, __file__], env=dict(os.environ, **{"SWG_AKL_" + key: f.name}),
                               capture_output=True, text=True, timeout=120)
            v = "caught" if ("  FAIL " + must) in r.stdout and r.returncode != 0 else (
                "CRASHED" if "Traceback" in r.stderr else "NOT CAUGHT")
        finally:
            os.unlink(f.name)
        print("  %-10s %s — %s" % (key, v, must[:80]))
        caught += v == "caught"
        if v != "caught":
            bad.append(must)
    print("%d plants, %d caught" % (len(PLANTS), caught))
    for b_ in bad:
        print("  ✗ " + b_)
    sys.exit(0 if caught == len(PLANTS) and not bad else 1)

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)) if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


# ── [1] the installer ──
print("[1] install-host.sh")
check(C1, SRC["HOST"].count(ORDER_HOST_1) == 1)
check(C1P, SRC["HOST"].count(ORDER_HOST_2) == 1)
_ec256 = re.compile(r'--keylength"?,?\s*"?ec-256|"ec-256"')
_code = lambda src: "\n".join(l.split(" #")[0] for l in src.splitlines() if not l.lstrip().startswith("#"))
check(C1N, not _ec256.search(_code(SRC["HOST"])) and not _ec256.search(_code(SRC["NETCTL"])),
      [m.group(0) for s in (SRC["HOST"], SRC["NETCTL"]) for m in _ec256.finditer(_code(s))])

# ── [2] swg-netctl's order, in a sandbox ──
print("[2] swg-netctl _issue_acme")
TMP = tempfile.mkdtemp(prefix="acmekl-")
ETC, STATE, SUBTLS, ACME = (os.path.join(TMP, d) for d in ("etc", "state", "subtls", "acme"))
for d in (ETC, STATE, SUBTLS, ACME, os.path.join(ETC, "tls")):
    os.makedirs(d, exist_ok=True)
os.environ.update({"SWG_ETC_DIR": ETC, "SWG_STATE_DIR": STATE, "SWG_SUB_TLS_DIR": SUBTLS, "LE_WORKING_DIR": ACME,
                   "SWG_NETCTL_STATE": os.path.join(TMP, "root-netctl")})
_fd, NPATH = tempfile.mkstemp(suffix=".py", prefix="netctl-", dir=TMP)
os.write(_fd, SRC["NETCTL"].encode()); os.close(_fd)
_l = importlib.machinery.SourceFileLoader("netctl_akl", NPATH)
N = importlib.util.module_from_spec(importlib.util.spec_from_loader("netctl_akl", _l))
try:
    _l.exec_module(N)
except SystemExit:
    pass
REAL_RUN = N.run                                         # logs a dry run's command and executes nothing
N.find_acme = N._locate_acme = lambda: "/fake/acme.sh"
N._ufw_open_http01 = lambda: False
N._ufw_close_own_http01 = lambda: None
SVC = N.SERVICES["panel"]
DOM = "panel.example.com"
CREDS = {"cf_token": "", "cf_account": "", "email": ""}
OLD_CER, NEW_CER = "-----BEGIN CERTIFICATE-----\nOLD\n", "-----BEGIN CERTIFICATE-----\nNEW\n"
OLD_KEY, NEW_KEY = "-----BEGIN EC PRIVATE KEY-----\nP-256\n", "-----BEGIN EC PRIVATE KEY-----\nP-384\n"
D = os.path.join(ACME, DOM + "_ecc")


def entry(keylength):
    """Our usable store entry for DOM (it installs into the panel's own path), made at `keylength`."""
    shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
    for f, body in (("fullchain.cer", OLD_CER), (DOM + ".cer", OLD_CER), (DOM + ".key", OLD_KEY)):
        open(os.path.join(D, f), "w").write(body)
    os.chmod(os.path.join(D, DOM + ".key"), 0o600)
    open(os.path.join(D, DOM + ".conf"), "w").write(
        "Le_Domain='%s'\nLe_Alt='no'\nLe_Keylength='%s'\nLe_RealFullChainPath='%s'\n" % (DOM, keylength, SVC["cert"]))


def files():
    return {f: open(os.path.join(D, f)).read() for f in sorted(os.listdir(D))} if os.path.isdir(D) else {}


CALLS = []
NOTES = []
_log = N.log
N.log = lambda prio, msg, *args: (NOTES.append(msg % args if args else msg), _log(prio, msg, *args))[1]


def order(on_issue):
    """Drive _issue_acme; `on_issue` is what the fake acme.sh does with --issue (returns its rc). → (Reject or "", calls)."""
    del CALLS[:], NOTES[:]

    def fake_run(argv, env=None, timeout=None, cwd=None):
        CALLS.append(list(argv))
        if "--issue" in argv:
            return on_issue(argv), "fake acme.sh"
        return 0, ""
    N.run = fake_run
    try:
        N._issue_acme(SVC, "panel", [DOM], "letsencrypt", CREDS, reloadcmd=False)
        return "", CALLS
    except N.Reject as e:
        return str(e), CALLS


def issue_argv(calls):
    return next((c for c in calls if "--issue" in c), [])


def issues(calls):
    return [c for c in calls if "--issue" in c]


def new_key_then(rc, cer=None, drop_key=False):
    """An ec-256 entry acme.sh must order for (due, or the names changed). Without --force: createDomainKey's "Domain
    key exists", rc 1, nothing touched (acme.sh 3.1.7 and 3.1.8, measured). Under --force: the new key written over the
    old in place (acme.sh's `echo > "$f"`) and its length in the conf, BEFORE the CA answers; then `rc`. drop_key: the
    key file is gone instead."""
    def act(argv):
        if "--force" not in argv:
            return 1
        k, c = os.path.join(D, DOM + ".key"), os.path.join(D, DOM + ".conf")
        if drop_key:
            os.unlink(k)
        else:
            open(k, "w").write(NEW_KEY)
        conf = open(c).read()
        open(c, "w").write(conf.replace("Le_Keylength='ec-256'", "Le_Keylength='ec-384'"))
        if cer:
            for f in ("fullchain.cer", DOM + ".cer"):
                open(os.path.join(D, f), "w").write(cer)
        return rc
    return act


shutil.rmtree(D, ignore_errors=True)
err, calls = order(lambda a: 0)
a = issue_argv(calls)
check(C2NEW, not err and a[a.index("--keylength") + 1:a.index("--keylength") + 2] == ["ec-384"] and "--force" not in a,
      (err, a))

entry("ec-384")
err, calls = order(lambda a: 2)
a = issue_argv(calls)
check(C2SAME, not err and "--force" not in a and any("--install-cert" in c for c in calls), (err, calls))

entry("ec-384")
err, calls = order(lambda a: 1)
check(C2ONCE, err and len(issues(calls)) == 1 and "--force" not in issues(calls)[0], (err, issues(calls)))

entry("ec-256")
before = files()
err, calls = order(lambda a: 2 if "--force" not in a else new_key_then(0, cer=NEW_CER)(a))   # not due: acme.sh skips it
check(C2SKIP, not err and len(issues(calls)) == 1 and "--force" not in issues(calls)[0] and files() == before
      and any("--install-cert" in c for c in calls), (err, issues(calls)))

entry("ec-256")
before = files()
err, calls = order(new_key_then(1))
i = issues(calls)
check(C2FORCE, len(i) == 2 and "--force" not in i[0] and "--force" in i[1]
      and all(c[c.index("--keylength") + 1] == "ec-384" for c in i), i)
_n = [m for m in NOTES if "--force" in m]
check(C2NOTE, len(_n) == 1 and "order for %s over its ec-256 key failed" % DOM in _n[0]
      and not re.search(r"refus|would not order", _n[0]), _n)
check(C2BACK, err and files() == before, (err, files()))

entry("ec-256")
before = files()
_um = os.umask(0o002)                                   # a lax umask: a key made by plain open() would be 0664
err, calls = order(new_key_then(1, drop_key=True))
os.umask(_um)
_kp = os.path.join(D, DOM + ".key")
check(C2MODE, err and files() == before and stat.S_IMODE(os.stat(_kp).st_mode) == 0o600,
      (files() == before, oct(stat.S_IMODE(os.stat(_kp).st_mode)) if os.path.exists(_kp) else "no key"))

entry("ec-256")
err, calls = order(new_key_then(1, cer=NEW_CER))
check(C2NEWCER, err and files()[DOM + ".key"] == NEW_KEY and "Le_Keylength='ec-384'" in files()[DOM + ".conf"],
      (err, files()))

entry("ec-256")
err, calls = order(new_key_then(0, cer=NEW_CER))
check(C2OK, not err and files()[DOM + ".key"] == NEW_KEY and any("--install-cert" in c for c in calls), (err, calls))

entry("ec-256")
before = files()
N.DRYRUN, N.run = True, REAL_RUN                        # no fake: what a real `--dry-run` does
del NOTES[:]
try:
    N._issue_acme(SVC, "panel", [DOM], "letsencrypt", CREDS, reloadcmd=False)
    err = ""
except N.Reject as e:
    err = str(e)
N.DRYRUN = False
_x = [m for m in NOTES if m.startswith("exec: ") and " --issue " in m]
check(C2DRY, not err and len(_x) == 1 and "--force" not in _x[0] and files() == before, (err, _x, files()))
shutil.rmtree(TMP, ignore_errors=True)

# ── [3] Docker ──
print("[3] Docker")
_m = re.search(r"^ARG ACME_VERSION=(\d+)\.(\d+)\.(\d+)$", SRC["DOCKERFILE"], re.M)
_ver = tuple(int(x) for x in _m.groups()) if _m else (99, 0, 0)
check(C3, _ver < (3, 1, 8) or "ec-256" not in SRC["ENTRY"], (_ver, SRC["ENTRY"].count("ec-256")))

# ── [4] the notes ──
print("[4] CHANGELOG")
check(C4, "**Let's Encrypt certificates again on a server with the newest acme.sh.**" in SRC["CL"]
      and "acme.sh 3.1.8" in SRC["CL"] and "acme.sh 3.1.8" in SRC["CLRU"] and "ec-384" in SRC["CLRU"])

print("FAILED: %d" % len(FAILS) if FAILS else "ALL PASS")
sys.exit(1 if FAILS else 0)
