#!/usr/bin/env python3
"""Self-test — acme.sh: swg installs it into ONE store whatever HOME the run has, and a full uninstall takes back only its own.

1.8.14, card installers-1814. install-host.sh run with no HOME (cloud-init, a systemd unit) let acme.sh's installer put
itself into /.acme.sh, looked in /root/.acme.sh and died "acme.sh not found"; update.sh's heal, run from the one-click
update's unit, had the same line. And uninstall.sh left acme.sh, its cron line and its profile line on every box.

  [1] install-host.sh ensure_acme and update.sh ensure_acme_client with HOME unset, with a user's HOME, with root's: the
      program lands in the one store; swg's mark is written only when the store did not exist before
  [2] uninstall.sh rm_own_acme: its own acme.sh goes — the directory, its crontab line, its profile lines, nothing else
      of those files; the panel's and the subscription page's own entries do not keep it
  [3] …every doubt keeps it, whole, and says why: no mark, a symlinked store, another program's entry (another target, no
      target, one of three targets elsewhere), a CERT_HOME, a file or symlink in /etc or a crontab line that uses it
  [4] a dry run changes nothing; only a run that deletes the panel's data calls it; the mark's name is one in all writers

The functions are lifted from the scripts and run under a temp root ("/root" and "/etc" moved there), with a crontab stub
that keeps a file and a curl stub that prints an installer placing acme.sh by acme.sh 3.1.4's own rule
(LE_WORKING_DIR, else $HOME/.acme.sh). Run: python3 tests/acme_own_selftest.py [--perturb]
"""
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
F = {k: os.environ.get("AO_" + k) or os.path.join(ROOT, *p) for k, p in
     {"HOST": ("install-host.sh",), "UPD": ("update.sh",), "UN": ("uninstall.sh",), "LIB": ("lib", "common.sh"),
      "NETCTL": ("swg-netctl",), "CONV": ("convert.sh",)}.items()}
PLANTS = [
    ("host-nohome", "HOST", 'HOME=/root LE_WORKING_DIR="$ACME_HOME" run sh -c', "run sh -c", "[1] install-host.sh, HOME unset: into the store"),
    ("upd-nohome", "UPD", "HOME=/root LE_WORKING_DIR=/root/.acme.sh sh -c", "sh -c", "[1] update.sh, HOME unset: into the store"),
    ("host-markall", "HOST", '$DRYRUN || [ "$_fresh" = no ] || acme_mark_ours', "$DRYRUN || acme_mark_ours", "[1] install-host.sh: a store that was there already is not marked"),
    ("upd-markall", "UPD", '[ "$_fresh" = no ] || acme_mark_ours', "acme_mark_ours", "[1] update.sh: a store that was there already is not marked"),
    ("again", "UN", "[ ! -d /etc/swg-panel/tls ] && [ -f", "[ -f", "[4] a certificate an earlier uninstall kept keeps its renewer"),
    ("dryunit", "UN", " --exclude=swg-netctl.service --exclude-dir=swg-netctl.service.d", "", "[4] a dry run changes nothing"),
    ("nomark", "UN", '[ ! -f "$s/$ACME_MARK" ]', "false", "[3] no mark"),
    ("symlink", "UN", '[ -L "$s" ] || [ ! -f', "[ ! -f", "[3] the store is a symlink"),
    ("entry", "UN", '_acme_entry_ours "$d" || {', "true || {", "[3] another program's certificate"),
    ("notarget", "UN", 'done; [ "$some" = yes ]; }', "done; }", "[3] a certificate used straight from the store (no install target)"),
    ("onetarget", "UN", "some=yes;; *) return 1;; esac", "some=yes;; *) ;; esac", "[3] one of its files goes elsewhere"),
    ("certhome", "UN", "grep -qs '^CERT_HOME='", "grep -qs '^NOPE='", "[3] certificates kept in another directory"),
    ("etcfile", "UN", 'grep -rIlF --exclude-dir=swg-panel --exclude-dir=swg-sub --exclude=swg-netctl.service --exclude-dir=swg-netctl.service.d -- "$s" /etc', "true", "[3] a web server's configuration names it"),
    ("etclink", "UN", 'find /etc -lname "$s*"', "true", "[3] a symlink in /etc points into it"),
    ("cronother", "UN", '&& [ -n "$x" ]; then why=', "&& false; then why=", "[3] another crontab line uses it"),
    ("cronall", "UN", 'grep -vF -- "$own" || true', "true", "[2] …only its own crontab line goes"),
    ("profile", "UN", "run sed -i --follow-symlinks", "true sed -i --follow-symlinks", "[2] …only its own profile lines go"),
    ("dry", "UN", 'if $DRYRUN; then echo "    [dry] take acme.sh', 'if false; then echo "    [dry] take acme.sh', "[4] a dry run changes nothing"),
    ("keepdata", "UN", '  [ "$PANEL_DATA_DEL" = yes ] && rm_own_acme', "  rm_own_acme", "[4] kept data keeps acme.sh"),
    ("markname", "NETCTL", '".installed-by-swg-panel"', '".installed-by-swg"', "[4] one mark in every writer and the reader"),
    ("convcarry", "CONV", '  rm -f "$DOCKER_DIR/data/etc/acme/$ACME_MARK"', '  true "$DOCKER_DIR/data/etc/acme/$ACME_MARK"', "[4] a convert does not carry the mark"),
]
if "--perturb" in sys.argv:
    bad = []
    if subprocess.run([sys.executable, __file__], capture_output=True, timeout=300).returncode:
        print("red without a plant — nothing to measure"); sys.exit(1)
    for name, k, old, new, must in PLANTS:
        s = open(F[k], encoding="utf-8").read()
        if s.count(old) != 1:
            print("  %-13s STALE (anchor %d times)" % (name, s.count(old))); bad.append(name); continue
        with tempfile.NamedTemporaryFile("w", suffix="-plant", delete=False) as f:
            f.write(s.replace(old, new))
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, **{"AO_" + k: f.name}), capture_output=True, text=True, timeout=300)
        os.unlink(f.name)
        ok = r.returncode != 0 and ("  FAIL " + must) in r.stdout
        print("  %-13s %s" % (name, "caught" if ok else "NOT CAUGHT"))
        if not ok:
            bad.append(name); print(r.stdout[-1500:] + r.stderr[-1500:])
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - len(bad))); sys.exit(1 if bad else 0)

SRC = {k: open(p, encoding="utf-8").read() for k, p in F.items()}
FAILS = []
def check(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + (("  — " + str(detail)[:1500]) if not cond else ""))
    if not cond:
        FAILS.append(name)
def fn(src, name):
    m = re.search(r"^%s\(\)\{.*?(?:^\}|\}[ ]*)$" % re.escape(name), src, re.S | re.M)
    one = re.search(r"^%s\(\)\{[^\n]*\}$" % re.escape(name), src, re.M)
    m = one or m
    assert m, "no function " + name
    return m.group(0) + "\n"
def body(src, name):                                     # a function whose last line is "  return 0; }"
    i = src.index("\n%s(){" % name) + 1
    return src[i:src.index("\n  return 0; }", i)] + "\n  return 0; }\n"
def box():
    t = tempfile.mkdtemp(prefix="acmeown-")
    for d in ("root", "etc", "home/op", "bin"):
        os.makedirs(os.path.join(t, d))
    def x(n, s):
        p = os.path.join(t, "bin", n); open(p, "w").write(s); os.chmod(p, 0o755)
    x("crontab", '#!/bin/sh\nT=%s/tab\ncase "$1" in -l) [ -f "$T" ] && cat "$T" || { echo "no crontab for root" >&2; exit 1; };; -) cat > "$T.n" && mv "$T.n" "$T";; esac\n' % t)
    x("curl", '''#!/bin/sh
cat <<'EOF'
if [ -z "$LE_WORKING_DIR" ]; then LE_WORKING_DIR="$HOME/.acme.sh"; fi
case "$LE_WORKING_DIR" in %s/*) ;; *) LE_WORKING_DIR="%s/slash$LE_WORKING_DIR";; esac
mkdir -p "$LE_WORKING_DIR"; printf '#!/bin/sh\\necho v3.1.4\\n' > "$LE_WORKING_DIR/acme.sh"; chmod 755 "$LE_WORKING_DIR/acme.sh"
EOF
''' % (t, t))
    return t
def moved(s, t):
    return s.replace("/root", t + "/root").replace("/etc", t + "/etc")
def bash(t, script, home):
    env = {"PATH": t + "/bin:/usr/bin:/bin", "LANG": "C.UTF-8"}
    if home is not None:
        env["HOME"] = home
    r = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr

COMMON = ('info(){ echo "INFO $*"; }; ok(){ echo "OK $*"; }; sub(){ :; }; warn(){ echo "WARN $*"; }; die(){ echo "DIE $*"; exit 1; }; b(){ printf %s "$*"; }\n'
          'note(){ :; }; have(){ command -v "$1" >/dev/null; }; ensure_acme_cron(){ :; }; acme_email_take(){ ACME_EMAIL="$1"; }\n')
MARKDEF = re.search(r"^ACME_MARK=\S+", SRC["LIB"], re.M).group(0) + "\n" + fn(SRC["LIB"], "acme_mark_ours")

print("[1] the install")
def host(t, home):
    s = SRC["HOST"]
    lines = "\n".join(re.search(r"^%s.*$" % p, s, re.M).group(0) for p in (r"find_acme\(\)", r"acme\(\)", r"acme_version\(\)"))
    return bash(t, "set -euo pipefail\n" + COMMON + MARKDEF.replace("/root", t + "/root") + 'DRYRUN=false; ACME_MIN=3.1.4; ACME_EMAIL=""\nrun(){ "$@"; }\nACME_HOME=%s/root/.acme.sh\n' % t
                + moved(lines + "\n" + s[s.index("\nensure_acme(){") + 1:s.index("\n# A REUSED cert still needs its RENEWER")] + "\n", t) + 'ensure_acme; echo "ACME=$ACME"\n', home)
def upd(t, home):
    os.makedirs(t + "/etc/swg-panel", exist_ok=True); open(t + "/etc/swg-panel/install.conf", "w").write("TLS_MODE=letsencrypt\n")
    return bash(t, "set -uo pipefail\n" + COMMON + MARKDEF + "ACME_HOME_CANON=%s/root/.acme.sh; DID_UPDATE=no\n" % t
                + moved(body(SRC["UPD"], "ensure_acme_client"), t) + "ensure_acme_client\n", home)
for who, go in (("install-host.sh", host), ("update.sh", upd)):
    for hn, home in (("HOME unset", None), ("a user's HOME", "home/op"), ("root's HOME", "root")):
        t = box(); h = None if home is None else os.path.join(t, home)
        rc, out = go(t, h); st = t + "/root/.acme.sh"
        check("[1] %s, %s: into the store" % (who, hn),
              rc == 0 and os.path.isfile(st + "/acme.sh") and not os.path.exists(t + "/slash") and not os.path.exists(t + "/home/op/.acme.sh")
              and "WARN" not in out and "DIE" not in out, (rc, out))
        check("[1] %s, %s: marked as swg's" % (who, hn), os.path.isfile(st + "/.installed-by-swg-panel"), out)
    t = box(); os.makedirs(t + "/root/.acme.sh/shop.example_ecc")
    rc, out = go(t, t + "/root")
    check("[1] %s: a store that was there already is not marked" % who,
          rc == 0 and os.path.isfile(t + "/root/.acme.sh/acme.sh") and not os.path.exists(t + "/root/.acme.sh/.installed-by-swg-panel"), (rc, out))

U = SRC["UN"]
def un(t, dry=False):
    code = ("set -uo pipefail\nDRYRUN=%s; KEPT_DATA=()\n" % ("true" if dry else "false") + COMMON + re.search(r"^ACME_MARK=\S+", U, re.M).group(0) + "\n"
            + re.search(r"^run\(\)\{.*$", U, re.M).group(0) + "\n" + re.search(r"^rmrf\(\)\{.*$", U, re.M).group(0) + "\n"
            + moved(U[U.index("_acme_entry_ours(){"):U.index("\nrm_panel(){")], t) + 'rm_own_acme; for x in "${KEPT_DATA[@]+"${KEPT_DATA[@]}"}"; do echo "KEPT $x"; done\n')
    return bash(t, code, t + "/root")
def entry(t, name, **targets):
    d = t + "/root/.acme.sh/" + name; os.makedirs(d, exist_ok=True); n = name[:-4] if name.endswith("_ecc") else name
    open("%s/%s.conf" % (d, n), "w").write("Le_Domain='%s'\n" % n + "".join("Le_Real%s='%s'\n" % kv for kv in targets.items()))
    open("%s/%s.cer" % (d, n), "w").write("x")
def ours(t):
    s = t + "/root/.acme.sh"
    for d in ("ca", "deploy", "dnsapi", "notify"):
        os.makedirs(s + "/" + d)
    open(s + "/acme.sh", "w").write("#!/bin/sh\n"); os.chmod(s + "/acme.sh", 0o755)
    open(s + "/account.conf", "w").write("UPGRADE_HASH='x'\n"); open(s + "/.installed-by-swg-panel", "w").close()
    entry(t, "sub.example_ecc", KeyPath=t + "/etc/swg-sub/tls/key.pem", FullChainPath=t + "/etc/swg-sub/tls/fullchain.pem", CertPath="", CACertPath="")
    entry(t, "old.example_ecc", KeyPath=t + "/etc/swg-panel/tls/key.pem", FullChainPath=t + "/etc/swg-panel/tls/fullchain.pem")
    open(t + "/tab", "w").write('5 4 * * * /usr/local/bin/backup\n7 1,7,13,19 * * * "%s"/acme.sh --cron --home "%s" > /dev/null\n0 3 * * * "/opt/own"/acme.sh --cron --home "/opt/own" > /dev/null\n' % (s, s))
    open(t + "/root/.bashrc", "w").write('alias ll="ls -l"\n. "%s/acme.sh.env"\n# . "%s/acme.sh.env" was here\n' % (s, s))
    open(t + "/root/.cshrc", "w").write('set x\nsource "%s/acme.sh.csh"\n' % s)
    os.makedirs(t + "/etc/swg-panel"); open(t + "/etc/swg-panel/note", "w").write(s)
    return s
def rd(p):
    return open(p).read()
def tree(t):
    return {os.path.join(d, f): (os.readlink(os.path.join(d, f)) if os.path.islink(os.path.join(d, f)) else rd(os.path.join(d, f)))
            for d, _, fs in os.walk(t) for f in fs}

print("[2] swg's own acme.sh")
t = box(); s = ours(t); rc, out = un(t)
check("[2] the directory goes, with the panel's and the subscription page's own entries in it", rc == 0 and not os.path.exists(s) and "INFO Removing acme.sh" in out, (rc, out))
check("[2] …only its own crontab line goes", rd(t + "/tab") == '5 4 * * * /usr/local/bin/backup\n0 3 * * * "/opt/own"/acme.sh --cron --home "/opt/own" > /dev/null\n', rd(t + "/tab"))
check("[2] …only its own profile lines go", rd(t + "/root/.bashrc") == 'alias ll="ls -l"\n# . "%s/acme.sh.env" was here\n' % s and rd(t + "/root/.cshrc") == "set x\n", rd(t + "/root/.bashrc") + rd(t + "/root/.cshrc"))
t = box(); rc, out = un(t)
check("[2] a box without acme.sh: nothing said, nothing done", rc == 0 and out == "", (rc, out))

print("[3] every doubt keeps it")
def kept(name, why, spoil):
    t = box(); s = ours(t); spoil(t, s); a = tree(t); rc, out = un(t)
    check("[3] " + name, rc == 0 and tree(t) == a and "INFO Kept acme.sh" in out and why in out and "KEPT acme.sh" in out, (rc, out))
kept("no mark", "nothing records that swg installed it", lambda t, s: os.unlink(s + "/.installed-by-swg-panel"))
def link(t, s):
    os.rename(s, t + "/root/store"); os.symlink(t + "/root/store", s)
kept("the store is a symlink", "nothing records that swg installed it", link)
kept("another program's certificate", "it holds shop.example_ecc", lambda t, s: entry(t, "shop.example_ecc", KeyPath="/root/cert/k", FullChainPath="/root/cert/f"))
kept("a certificate used straight from the store (no install target)", "it holds shop.example_ecc", lambda t, s: entry(t, "shop.example_ecc"))
kept("one of its files goes elsewhere", "it holds mix.example", lambda t, s: entry(t, "mix.example", FullChainPath=t + "/etc/swg-panel/tls/fullchain.pem", CertPath="/srv/c.pem"))
kept("a directory acme.sh does not make", "it holds mine", lambda t, s: os.makedirs(s + "/mine"))
kept("certificates kept in another directory", "keeps certificates in another directory", lambda t, s: open(s + "/account.conf", "a").write("CERT_HOME='/srv/certs'\n"))
def ngx(t, s):
    os.makedirs(t + "/etc/nginx"); open(t + "/etc/nginx/shop.conf", "w").write("ssl_certificate %s/old.example_ecc/fullchain.cer;\n" % s)
kept("a web server's configuration names it", "/etc/nginx/shop.conf uses it", ngx)
kept("a symlink in /etc points into it", "/etc/shop.pem uses it", lambda t, s: os.symlink(s + "/old.example_ecc/old.example.cer", t + "/etc/shop.pem"))
kept("another crontab line uses it", "another line in root's crontab uses it", lambda t, s: open(t + "/tab", "a").write("0 5 * * * %s/acme.sh --renew -d x\n" % s))

print("[4] the edges")
t = box(); s = ours(t); os.makedirs(t + "/etc/systemd/system/swg-netctl.service.d")      # swg's own helper unit is still there in a dry run
for f in ("swg-netctl.service", "swg-netctl.service.d/acme-home.conf"):
    open(t + "/etc/systemd/system/" + f, "w").write("[Service]\nEnvironment=LE_WORKING_DIR=%s\n" % s)
a = tree(t); rc, out = un(t, dry=True)
check("[4] a dry run changes nothing and lists what would go", rc == 0 and tree(t) == a and "[dry] rm -rf %s" % s in out and "[dry] take acme.sh's renewal line" in out, (rc, out))
RP = U[U.index("\nrm_panel(){"):]; RP = RP[:RP.index("\n}\n")]
check("[4] kept data keeps acme.sh: rm_panel calls it only when the data is deleted, after the panel's own entry went",
      [l.strip().split("   #")[0] for l in RP.splitlines() if "rm_own_acme" in l] == ['[ "$PANEL_DATA_DEL" = yes ] && rm_own_acme'] and RP.index("Removing acme.sh renewal for") < RP.index("rm_own_acme"))
LO = [l for l in U[U.index("\nrm_leftovers(){"):].split("\n}\n")[0].splitlines() if l.rstrip().endswith("&& rm_own_acme")]
def left(tls, mark=True):
    t = box(); s = ours(t)
    if tls:
        os.makedirs(t + "/etc/swg-panel/tls")
    if not mark:
        os.unlink(s + "/.installed-by-swg-panel")
    return bash(t, re.search(r"^ACME_MARK=\S+", U, re.M).group(0) + "\nrm_own_acme(){ echo GONE; }\n" + moved("\n".join(LO), t) + "\ntrue\n", t + "/root")[1]
check("[4] a certificate an earlier uninstall kept keeps its renewer when a later run clears the leftovers", len(LO) == 1 and left(True) == "", (LO, left(True)))
check("[4] …a converted box, whose bare certificates have gone, lets a marked one go, an unmarked one never", [left(False), left(False, False)] == ["GONE\n", ""], (left(False), left(False, False)))
marks = [re.findall(r"\.installed-by-swg[a-z-]*", SRC[k]) for k in ("LIB", "UN", "NETCTL")]
check("[4] one mark in every writer and the reader", all(m and set(m) == {".installed-by-swg-panel"} for m in marks), marks)
i = SRC["CONV"].index('cp -a "$_ah/." "$DOCKER_DIR/data/etc/acme/"')
check("[4] a convert does not carry the mark", 'rm -f "$DOCKER_DIR/data/etc/acme/$ACME_MARK"' in SRC["CONV"][i:i + 400])
print("\nFAIL (%d)" % len(FAILS) if FAILS else "\nall passed"); sys.exit(1 if FAILS else 0)
