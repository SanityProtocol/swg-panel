#!/usr/bin/env python3
"""Self-test — Let's Encrypt's port 80 is opened where an HTTP-01 order is placed, and a change put back after a FAILED
order logs no false failure (1.8.12 card acme-port80; the operator, 2026-11-30 ~07:14 UTC: B11 + B9 as one card before
the release).

Found by item 26's real move on alb-onyx, whose ufw is active: the installer opened the panel's own port in ufw but never
80, which the CA's HTTP-01 check and every renewal come in on — both real runs there needed it opened by hand. Without
it the order fails and the install falls back to a self-signed certificate with only a warning (install-host.sh, read),
and the root helper's runtime orders (a move to a domain, the subscription page's name) fail the same way. And a change
put back after a failed order asked the helper to drop a renewal the failed order's own cleanup had already removed:
acme.sh's --remove exited 1 and the journal read `reject` (seen there).

  [1] install-host.sh obtain_cert_internal, lifted AS SHIPPED and run with every call it makes logged: letsencrypt and
      letsencrypt-ip allow 80/tcp in ufw BEFORE the acme order; an order that fails takes back the rule THIS run
      opened, never one that was already there, and says so — what was done to ufw, never what reaches the port (ufw
      may be installed and inactive), with advice that fits the type: an address has no name (review F6, verify F10,
      F12, F13)
  [2] …cloudflare (DNS-01) and selfsigned never touch 80, nor a run where :80 was found busy and the operator chose to
      try anyway — another program's port (review F2)
  [3] setup_tls_proxy, as shipped (nginx webroot, caddy standalone): letsencrypt allows 80/tcp before the order, and a
      failed order closes it again — nginx then serves the whole panel over plain HTTP there (review F1); cloudflare
      never touches it
  [4] ufw_open / ufw_close_own, as shipped: a rule ufw_open opened is recorded once in ufw-added (0600); ufw's "Skipping
      adding existing rule" (somebody else's) is not; a dry run records nothing; no ufw, nothing; the panel's own port
      goes through it; ufw_close_own takes back only a rule this run opened, and only its line of the record
  [5] swg-netctl _issue_acme, as shipped: an HTTP-01 order allows 80/tcp before --issue and records it, and takes it back
      when the order fails; DNS-01, a dry run, "Skipping", a box with no ufw and a :80 another program holds do not;
      _port80_held counts an EADDRINUSE on IPv4 OR IPv6 as a holder, nothing else (review F4); a record that cannot be
      written is said in the journal (review F8)
  [6] swg-netctl do_drop_cert: no entry of ours (a failed order's put-back) → no --remove, an ok answer; an entry →
      --remove as before
  [7] uninstall.sh's ufw_forget, as shipped, deletes the 80/tcp rule the record names and removes the emptied record;
      while another program listens on that port by then (a site put there later, nginx's default site after our vhost
      goes) it KEEPS the rule, names the program with the command that closes it, and hands it over — the line leaves the
      record (the operator's choice, 2026-11-30: review F3, verify F9, F11); a dry run judges no listener (F14)

No real ufw is ever run: the installer's blocks see only the stub this test puts first on PATH (or a PATH with no ufw at
all), and the helper's `run` is replaced.

Run: python3 tests/acme_port80_selftest.py      (0 = pass)
     --perturb   each change taken back out must turn ITS OWN check red ("N plants, N caught")
"""
import atexit, contextlib, errno, importlib.machinery, importlib.util, io, os, re, shutil, stat, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRCS = {"HOST": "install-host.sh", "NETCTL": "swg-netctl", "UNINST": "uninstall.sh"}
PATHS = {k: os.environ.get("SWG_P80_" + k) or os.path.join(ROOT, v) for k, v in SRCS.items()}
SRC = {k: open(p, encoding="utf-8").read() for k, p in PATHS.items()}

INT_LINE = '      [ "$TLS_MODE" = cloudflare ] || [ "${_g80:-}" = yes ] || ufw_open 80/tcp\n'   # obtain_cert_internal's
ORDER = '        local rc=0; acme "${args[@]}" || rc=$?\n        # acme.sh exit 2'  # …and its order (proxy's has no such comment)


def _after_plant():
    """The internal line moved from before the order to right after it — the order check must catch it."""
    s = SRC["HOST"]
    i, j = s.find(INT_LINE), s.find(ORDER)
    if i < 0 or j < 0 or j < i:
        return ("<missing>", "")
    old = s[i:j + len(ORDER)]
    mid = old[len(INT_LINE):-len("        # acme.sh exit 2")]
    return (old, mid + "      ufw_open 80/tcp\n        # acme.sh exit 2")


_AO, _AN = _after_plant()
NC_REVERT = '        if opened:\n            _ufw_close_own_http01()\n'
NC_RECLOG = ('    except OSError as e:          # said apart: uninstall will not take back a rule it has no record of (review F8)\n'
             '        log(LOG_NOTICE, "opened 80/tcp in ufw, but could not record it in %s (%s) — uninstalling will not close it; "\n'
             '            "`ufw delete allow 80/tcp` does" % (rec, e))\n')
UN_LISTEN = ('      if ! $DRYRUN && command -v ss >/dev/null 2>&1 && [ -n "$(ss -lntH "sport = :${r%/tcp}" 2>/dev/null)" ]; then\n'
             '        p="$(ss -lntpH "sport = :${r%/tcp}" 2>/dev/null | grep -oE \'"[^"]+"\' | sed -n 1p | tr -d \'"\' || true)"\n'
             '        warn "  kept the ufw rule \'allow $r\' the installer added — ${p:-another program} listens on :${r%/tcp}; if nothing needs it: ufw delete allow $r"\n'
             '        continue\n'
             '      fi\n')
CLOSE_SAID = '  warn "took back the ufw rule for $1 — the Let\'s Encrypt order it was opened for failed'
CLOSE_IP = '; [ "${TLS_MODE:-}" = letsencrypt-ip ] && _fix=":80 reachable on this address"\n'
# (name, file key, anchor, replacement, the check that must go red)
PLANTS = [
    ("internal", "HOST", INT_LINE, "", "[1] internal, letsencrypt: ufw allows 80/tcp before the acme order"),
    ("after", "HOST", _AO, _AN, "[1] internal, letsencrypt: ufw allows 80/tcp before the acme order"),
    ("dns01", "HOST", INT_LINE, "      ufw_open 80/tcp\n", "[2] internal, cloudflare (DNS-01): 80 untouched"),
    ("busy", "HOST", '[ "${_g80:-}" = yes ] || ufw_open 80/tcp', "ufw_open 80/tcp",
     "[2] internal, :80 found busy and the operator tries anyway: 80 left closed"),
    ("revert-int", "HOST", "            ufw_close_own 80/tcp                  # …nor a port opened for it\n", "",
     "[1] internal, a failed order takes back the 80/tcp rule this run opened"),
    ("proxy", "HOST", '      [ "$TLS_MODE" = cloudflare ] || ufw_open 80/tcp   # :80', "      : # :80",
     "[3] proxy (nginx webroot), letsencrypt: ufw allows 80/tcp before the acme order"),
    ("revert-proxy", "HOST",
     "          ufw_close_own 80/tcp                    # …and :80 closed again: the proxy now serves the panel there in plain HTTP\n",
     "", "[3] proxy (nginx), a failed order closes 80/tcp again"),
    ("skipping", "HOST", "! printf '%s' \"$_ufw_out\" | grep -c 'Skipping' >/dev/null; then", "true; then",
     "[4] ufw's \"Skipping adding existing rule\" (somebody else's rule) is not recorded"),
    ("dryrun", "HOST", '  if ! $DRYRUN && [ -n "$_ufw_out" ]', '  if [ -n "$_ufw_out" ]', "[4] a dry run records nothing"),
    ("unrecorded", "HOST", '    grep -qsx "$1" "$ETC_DIR/ufw-added" || echo "$1" >> "$ETC_DIR/ufw-added"\n', "",
     "[4] a rule ufw_open opened is recorded in ufw-added, 0600"),
    ("twice", "HOST", 'grep -qsx "$1" "$ETC_DIR/ufw-added" || echo', "echo", "[4] …once, however often it is opened"),
    ("panelport", "HOST", '  ufw_open "${PORT}/tcp"\n', "", "[4] the panel's own port still goes through ufw_open"),
    ("revert-own", "HOST", '  case " ${UFW_OPENED_NOW:-} " in *" $1 "*) ;; *) return 0;; esac\n', "",
     "[4] ufw_close_own takes back only a rule this run opened"),
    ("helper", "NETCTL", '        issue += ["--standalone"]\n        opened = _ufw_open_http01()\n', '        issue += ["--standalone"]\n',
     "[5] the helper's HTTP-01 order allows 80/tcp before --issue, and records it"),
    ("helper-skip", "NETCTL", '    if rc or not out.strip() or "Skipping" in out:', "    if rc or not out.strip():",
     "[5] the helper does not record ufw's \"Skipping\""),
    ("helper-dry", "NETCTL", '    if DRYRUN or not shutil.which("ufw") or _port80_held():', '    if not shutil.which("ufw") or _port80_held():',
     "[5] a dry run runs no ufw"),
    ("helper-rec", "NETCTL", '                f.write("80/tcp\\n")', "                pass",
     "[5] the helper's HTTP-01 order allows 80/tcp before --issue, and records it"),
    ("held", "NETCTL", '    if DRYRUN or not shutil.which("ufw") or _port80_held():', '    if DRYRUN or not shutil.which("ufw"):',
     "[5] another program holds :80: the helper leaves it closed, the order goes on"),
    ("held-errno", "NETCTL", "            if e.errno == errno.EADDRINUSE:\n                return True\n", "            return True\n",
     "[5] _port80_held: an EADDRINUSE on IPv4 OR IPv6 is a holder, nothing else"),
    ("held-v6", "NETCTL", '    for fam, addr in ((socket.AF_INET, ("0.0.0.0", 80)), (socket.AF_INET6, ("::", 80))):',
     '    for fam, addr in ((socket.AF_INET, ("0.0.0.0", 80)),):',
     "[5] _port80_held: an EADDRINUSE on IPv4 OR IPv6 is a holder, nothing else"),
    ("helper-revert", "NETCTL", NC_REVERT, "", "[5] a failed HTTP-01 order takes back the 80/tcp rule it opened"),
    ("helper-revert-own", "NETCTL", NC_REVERT, "        _ufw_close_own_http01()\n",
     "[5] …never a rule that was already there"),
    ("record-log", "NETCTL", NC_RECLOG, "    except OSError:\n        pass\n",
     "[5] a record that cannot be written is said in the journal"),
    ("drop", "NETCTL", '    if d is None:\n        return "no acme.sh entry of ours for %s — nothing to stop" % (domain,)\n', "",
     "[6] drop-cert with no entry of ours: no --remove, an ok answer"),
    ("forget", "UNINST", '      case "$r" in [0-9]*/tcp) ;; *) continue;; esac',
     '      case "$r" in 80/tcp) continue;; [0-9]*/tcp) ;; *) continue;; esac',
     "[7] uninstall.sh's ufw_forget deletes 80/tcp and removes the emptied record"),
    ("forget-listen", "UNINST", UN_LISTEN, "",
     "[7] a recorded rule another program listens on by then is KEPT, named with the command that closes it, and leaves the record"),
    ("forget-dry", "UNINST", '      if ! $DRYRUN && command -v ss >/dev/null 2>&1 && [ -n "$(ss -lntH',
     '      if command -v ss >/dev/null 2>&1 && [ -n "$(ss -lntH', "[7] a dry run stops nothing, so it judges no listener"),
    ("close-ip", "HOST", CLOSE_IP, "\n", "[1] internal, letsencrypt-ip: the advice speaks of the address — it has no name"),
    ("close-said", "HOST", CLOSE_SAID, '  : "', "[1] internal, a failed order takes back the 80/tcp rule this run opened"),
]

if "--perturb" in sys.argv:
    bad = 0
    for name, key, old, new, must in PLANTS:
        src = SRC[key]
        if src.count(old) != 1:
            print("  %-17s STALE ANCHOR (%d) — this plant would plant nothing" % (name, src.count(old))); bad += 1; continue
        d = tempfile.mkdtemp(prefix="p80-plant-")
        f = os.path.join(d, os.path.basename(PATHS[key]))
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(src.replace(old, new))
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, **{"SWG_P80_" + key: f}),
                           capture_output=True, text=True, timeout=300)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-17s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in r.stderr else "NOT CAUGHT")))
        bad += not red
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    sys.exit(1 if bad else 0)

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:1200]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


SB = tempfile.mkdtemp(prefix="p80-")
atexit.register(shutil.rmtree, SB, True)
SEQ = os.path.join(SB, "calls.log")
BIN = os.path.join(SB, "bin")                 # the ufw stub, FIRST on PATH: no real ufw is ever reached
NOUFW = os.path.join(SB, "noufw")             # a PATH with the tools these blocks use and no ufw at all
os.makedirs(BIN); os.makedirs(NOUFW)
BASH = shutil.which("bash")                   # by its path: the no-ufw PATH has no bash of its own
with open(os.path.join(BIN, "ufw"), "w") as fh:
    fh.write('#!/bin/sh\necho "ufw $*" >> "$P80_SEQ"\nprintf "%s\\n" "${P80_UFW_OUT:-Rule added}"\n')
os.chmod(os.path.join(BIN, "ufw"), 0o755)
for tool in ("grep", "chmod", "sh", "cat", "mkdir", "rm", "dirname", "sed"):
    w = shutil.which(tool)
    if w:
        os.symlink(w, os.path.join(NOUFW, tool))


def lift(src, name):
    m = re.search(r"^%s\(\)\{.*?^\}\n" % re.escape(name), src, re.S | re.M)
    return m.group(0) if m else ""


RUN = next((l for l in SRC["HOST"].splitlines() if l.startswith("run(){")), "")   # install-host.sh's own, as shipped
STUBS = r'''
info(){ :; }; ok(){ :; }; warn(){ echo "warn $*" >> "$P80_SEQ"; }; die(){ echo "die $*" >> "$P80_SEQ"; exit 9; }
b(){ printf '%s' "$*"; }; col(){ printf '%s' "$2"; }; have(){ return 1; }; ask_yn(){ :; }
ensure_acme(){ :; }
acme(){ echo "acme $*" >> "$P80_SEQ"; case "$*" in *--issue*) return "${P80_ACME_RC:-0}";; esac; return 0; }
acme_has_cert(){ return 1; }; acme_clear_unusable(){ :; }; prune_stale_acme_installs(){ :; }
acme_foreign_target(){ :; }; acme_copy_foreign(){ return 1; }; tls_fallback_selfsigned(){ echo fallback >> "$P80_SEQ"; }
cert_perms(){ :; }; mk_selfsigned(){ echo mk_selfsigned >> "$P80_SEQ"; }; mk_cf_origin(){ echo mk_cf_origin >> "$P80_SEQ"; }
use_provided_certs(){ return 1; }; reuse_cert(){ :; }; ensure_renewer_for_reuse(){ :; }
'''
# :80 found busy, and the operator answers "Try acme standalone on :80 anyway?" yes
BUSY80 = r'''
have(){ [ "$1" = ss ]; }
ss(){ echo "LISTEN 0 4096 0.0.0.0:80 0.0.0.0:* users:((\"private-site\",pid=4242,fd=6))"; }
ask_yn(){ printf -v "$3" '%s' yes; }
'''
HOST_FNS = "".join(lift(SRC["HOST"], n) for n in ("ufw_open", "ufw_close_own"))
UFW_STATE = next((l for l in SRC["HOST"].splitlines() if l.startswith("UFW_OPENED_NOW=")), "")


def bash(body, mode, serve="internal", dry=False, ufw_out="Rule added", path=None, acme_rc=0, extra="", record=None):
    """Run a lifted block with the stubs; returns (rc, the calls it made in order, the ufw-added record or None, stderr)."""
    etc = tempfile.mkdtemp(prefix="etc-", dir=SB)
    if record is not None:
        open(os.path.join(etc, "ufw-added"), "w").write(record)
    open(SEQ, "w").close()
    script = "\n".join(["set -euo pipefail", "DRYRUN=%s" % ("true" if dry else "false"), 'PREFIX="%s/root"' % SB,
                        'TLS_DIR="%s/tls"' % SB, 'ETC_DIR="%s"' % etc, "REUSE_TLS=no", "TLS_MODE=%s" % mode,
                        "SERVE_MODE=%s" % serve, "PANEL_DOMAIN=panel.example.org", "ACME_EMAIL=", "CF_TOKEN=cf-token",
                        "CF_ACCOUNT_ID=", 'ACME_WEBROOT="%s/webroot"' % SB, "SWG_CONVERT_DIR=", "C_YEL=", "PORT=443",
                        'CERT_FULLCHAIN=""', 'CERT_KEY=""', RUN, STUBS, extra, UFW_STATE, HOST_FNS, body])
    env = dict(os.environ, P80_SEQ=SEQ, P80_UFW_OUT=ufw_out, P80_ACME_RC=str(acme_rc),
               PATH=path or (BIN + os.pathsep + os.environ.get("PATH", "")))
    r = subprocess.run([BASH, "-c", script], env=env, capture_output=True, text=True, timeout=60)
    calls = open(SEQ).read().splitlines()
    rec = os.path.join(etc, "ufw-added")
    return r.returncode, calls, (open(rec).read(), stat.S_IMODE(os.stat(rec).st_mode)) if os.path.exists(rec) else None, r.stderr


def before_order(calls):
    u = next((i for i, c in enumerate(calls) if c == "ufw allow 80/tcp"), None)
    o = next((i for i, c in enumerate(calls) if c.startswith("acme --issue")), None)
    return u is not None and o is not None and u < o


def closed_after_order(calls):
    o = next((i for i, c in enumerate(calls) if c.startswith("acme --issue")), None)
    d = next((i for i, c in enumerate(calls) if c == "ufw delete allow 80/tcp"), None)
    return o is not None and d is not None and o < d


# ── [1] [2] the internal (self-contained) serve mode ─────────────────────────────────────────────────────────────────
print("[1] [2] install-host.sh obtain_cert_internal, as shipped")
INTERNAL = lift(SRC["HOST"], "obtain_cert_internal") + "obtain_cert_internal\n"
check("[0] the blocks lift out of install-host.sh", all(lift(SRC["HOST"], n) for n in ("obtain_cert_internal", "setup_tls_proxy",
      "ufw_open", "ufw_close_own")) and RUN.startswith("run(){") and UFW_STATE, (RUN, UFW_STATE))
for mode in ("letsencrypt", "letsencrypt-ip"):
    rc, calls, rec, err = bash(INTERNAL, mode)
    check("[1] internal, %s: ufw allows 80/tcp before the acme order" % mode, rc == 0 and before_order(calls), (rc, calls, err[-300:]))
    check("[1] …and records it (uninstall takes back exactly that rule) — %s" % mode, rec is not None and rec[0] == "80/tcp\n", rec)
rc, calls, rec, err = bash(INTERNAL, "letsencrypt", acme_rc=1, record="443/tcp\n")
check("[1] internal, a failed order takes back the 80/tcp rule this run opened",
      rc == 0 and closed_after_order(calls) and "fallback" in calls and rec is not None and rec[0] == "443/tcp\n"
      and any(c.startswith("warn took back the ufw rule for 80/tcp") and "the name pointing at this server" in c
              and "reaches" not in c for c in calls), (rc, calls, rec, err[-300:]))
rc, calls, rec, err = bash(INTERNAL, "letsencrypt-ip", acme_rc=1)
said = [c for c in calls if c.startswith("warn took back the ufw rule for 80/tcp")]
check("[1] internal, letsencrypt-ip: the advice speaks of the address — it has no name",
      rc == 0 and len(said) == 1 and ":80 reachable on this address" in said[0] and "name" not in said[0], (calls, err[-300:]))
rc, calls, rec, err = bash(INTERNAL, "letsencrypt", acme_rc=1, ufw_out="Skipping adding existing rule", record="80/tcp\n")
check("[1] …never a rule that was already there (an earlier run's, or somebody else's)",
      rc == 0 and "ufw delete allow 80/tcp" not in calls and rec is not None and rec[0] == "80/tcp\n", (calls, rec))
for mode in ("cloudflare", "selfsigned"):
    rc, calls, rec, err = bash(INTERNAL, mode)
    check("[2] internal, %s: 80 untouched" % ("cloudflare (DNS-01)" if mode == "cloudflare" else mode),
          rc == 0 and not any("80/tcp" in c for c in calls) and rec is None, (rc, calls, rec, err[-300:]))
rc, calls, rec, err = bash(INTERNAL, "letsencrypt", extra=BUSY80)
check("[2] internal, :80 found busy and the operator tries anyway: 80 left closed",
      rc == 0 and any(c.startswith("acme --issue") for c in calls) and not any("80/tcp" in c for c in calls) and rec is None,
      (rc, calls, rec, err[-300:]))

# ── [3] the reverse-proxy serve modes ────────────────────────────────────────────────────────────────────────────────
print("\n[3] install-host.sh setup_tls_proxy, as shipped")
PROXY = lift(SRC["HOST"], "setup_tls_proxy") + "setup_tls_proxy\n"
for serve, how in (("nginx", "nginx webroot"), ("caddy", "caddy standalone")):
    rc, calls, rec, err = bash(PROXY, "letsencrypt", serve=serve)
    check("[3] proxy (%s), letsencrypt: ufw allows 80/tcp before the acme order" % how, rc == 0 and before_order(calls),
          (rc, calls, err[-300:]))
rc, calls, rec, err = bash(PROXY, "letsencrypt", serve="nginx", acme_rc=1)
check("[3] proxy (nginx), a failed order closes 80/tcp again", rc == 0 and closed_after_order(calls) and rec is None
      and any(c.startswith("warn took back the ufw rule for 80/tcp") for c in calls), (rc, calls, rec, err[-300:]))
rc, calls, rec, err = bash(PROXY, "cloudflare", serve="nginx")
check("[3] proxy (nginx), cloudflare (DNS-01): 80 untouched", rc == 0 and not any("80/tcp" in c for c in calls), calls)

# ── [4] ufw_open / ufw_close_own themselves ──────────────────────────────────────────────────────────────────────────
print("\n[4] install-host.sh ufw_open / ufw_close_own, as shipped")
rc, calls, rec, err = bash("ufw_open 80/tcp", "letsencrypt")
check("[4] a rule ufw_open opened is recorded in ufw-added, 0600", calls == ["ufw allow 80/tcp"] and rec == ("80/tcp\n", 0o600),
      (calls, rec, err))
rc, calls, rec, err = bash("ufw_open 80/tcp; ufw_open 80/tcp; ufw_open 443/tcp", "letsencrypt")
check("[4] …once, however often it is opened", rec is not None and rec[0] == "80/tcp\n443/tcp\n", rec)
rc, calls, rec, err = bash("ufw_open 80/tcp", "letsencrypt", ufw_out="Skipping adding existing rule")
check("[4] ufw's \"Skipping adding existing rule\" (somebody else's rule) is not recorded", calls == ["ufw allow 80/tcp"] and rec is None,
      (calls, rec))
rc, calls, rec, err = bash("ufw_open 80/tcp", "letsencrypt", dry=True)
check("[4] a dry run records nothing", rec is None and calls == [], (calls, rec))
rc, calls, rec, err = bash("ufw_open 80/tcp", "letsencrypt", path=NOUFW)
check("[4] a box with no ufw: nothing, and no error", rc == 0 and calls == [] and rec is None, (rc, calls, rec, err))
SERVE_INTERNAL = lift(SRC["HOST"], "serve_internal")
check("[4] the panel's own port still goes through ufw_open", '  ufw_open "${PORT}/tcp"\n' in SERVE_INTERNAL
      and "ufw allow" not in SERVE_INTERNAL, SERVE_INTERNAL[-600:])
rc, calls, rec, err = bash("ufw_open 443/tcp; ufw_open 80/tcp; ufw_close_own 80/tcp", "letsencrypt")
check("[4] ufw_close_own takes back a rule this run opened — that line of the record only",
      "ufw delete allow 80/tcp" in calls and calls.index("ufw delete allow 80/tcp") > calls.index("ufw allow 80/tcp")
      and "ufw delete allow 443/tcp" not in calls and rec is not None and rec[0] == "443/tcp\n", (calls, rec, err))
rc, calls, rec, err = bash("ufw_close_own 80/tcp", "letsencrypt", record="80/tcp\n")
check("[4] ufw_close_own takes back only a rule this run opened", rc == 0 and calls == [] and rec is not None and rec[0] == "80/tcp\n",
      (calls, rec, err))

# ── [5] [6] the root helper ──────────────────────────────────────────────────────────────────────────────────────────
print("\n[5] [6] swg-netctl, as shipped")
ETC, STATE, ACME = (os.path.join(SB, n) for n in ("netctl-etc", "netctl-state", "acme-home"))
for p in (ETC, STATE, ACME):
    os.makedirs(p)
os.environ.update({"SWG_ETC_DIR": ETC, "SWG_STATE_DIR": STATE, "SWG_SUB_TLS_DIR": os.path.join(SB, "sub-tls"),
                   "SWG_NETCTL_STATE": os.path.join(SB, "netctl-own"), "LE_WORKING_DIR": ACME})
_l = importlib.machinery.SourceFileLoader("netctl_p80", PATHS["NETCTL"])
N = importlib.util.module_from_spec(importlib.util.spec_from_loader("netctl_p80", _l))
with contextlib.redirect_stdout(io.StringIO()):
    _l.exec_module(N)
CALLS = []
UFW_OUT = ["Rule added"]
ISSUE_RC = [0]
LOGS = []


def fake_run(argv, env=None, timeout=None, cwd=None):
    CALLS.append(list(argv))
    if argv[:1] == ["ufw"]:
        return (0, UFW_OUT[0])
    return (ISSUE_RC[0], "the CA said no") if "--issue" in argv else (0, "")


N.run = fake_run
N._locate_acme = lambda: "/fake/acme.sh"
N.find_acme = lambda: "/fake/acme.sh"
N.log = lambda prio, msg, *a: LOGS.append(msg % a if a else msg)
CREDS = {"email": "", "cf_token": "cf-token", "cf_account": "", "cf_origin_token": "", "mode": "letsencrypt"}
REC = os.path.join(ETC, "ufw-added")
HELD = N._port80_held                         # as shipped, for its own check below; the orders pin it


def order(mode, dry=False, path=BIN, ufw_out="Rule added", held=False, issue_rc=0, record=None, etc=None):
    del CALLS[:]; del LOGS[:]
    UFW_OUT[0], ISSUE_RC[0] = ufw_out, issue_rc
    N._port80_held = lambda: held
    with contextlib.suppress(FileNotFoundError):
        os.unlink(REC)
    if record is not None:
        open(REC, "w").write(record)
    N.DRYRUN = dry
    old, old_etc = os.environ.get("PATH", ""), N.ETC_DIR
    os.environ["PATH"] = path
    if etc:
        N.ETC_DIR = etc
    raised = None
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            N._issue_acme(N.SERVICES["panel"], "panel", ["panel.example.org"], mode, CREDS, reloadcmd=True)
    except Exception as e:                  # a failed order is a Reject
        raised = e
    finally:
        os.environ["PATH"] = old
        N.DRYRUN = False
        N.ETC_DIR = old_etc
    u = next((i for i, c in enumerate(CALLS) if c == ["ufw", "allow", "80/tcp"]), None)
    o = next((i for i, c in enumerate(CALLS) if "--issue" in c), None)
    dl = next((i for i, c in enumerate(CALLS) if c == ["ufw", "delete", "allow", "80/tcp"]), None)
    rec = (open(REC).read(), stat.S_IMODE(os.stat(REC).st_mode)) if os.path.exists(REC) else None
    return u, o, dl, rec, raised


u, o, dl, rec, raised = order("letsencrypt")
check("[5] the helper's HTTP-01 order allows 80/tcp before --issue, and records it",
      u is not None and o is not None and u < o and dl is None and rec == ("80/tcp\n", 0o600) and raised is None, (CALLS, rec, raised))
u, o, dl, rec, raised = order("letsencrypt", ufw_out="Skipping adding existing rule")
check("[5] the helper does not record ufw's \"Skipping\"", u is not None and rec is None, (CALLS, rec))
u, o, dl, rec, raised = order("cloudflare")
check("[5] a DNS-01 order (cloudflare) runs no ufw", u is None and o is not None and rec is None, CALLS)
u, o, dl, rec, raised = order("letsencrypt", dry=True)
check("[5] a dry run runs no ufw", u is None and rec is None, CALLS)
u, o, dl, rec, raised = order("letsencrypt", path=NOUFW)
check("[5] a box with no ufw: the order goes on without it", u is None and o is not None and rec is None, CALLS)
u, o, dl, rec, raised = order("letsencrypt", held=True)
check("[5] another program holds :80: the helper leaves it closed, the order goes on", u is None and o is not None and rec is None, CALLS)
u, o, dl, rec, raised = order("letsencrypt", issue_rc=1, record="443/tcp\n")
check("[5] a failed HTTP-01 order takes back the 80/tcp rule it opened",
      raised is not None and u is not None and o is not None and dl is not None and o < dl and rec is not None
      and rec[0] == "443/tcp\n" and any("took back the ufw rule for 80/tcp" in l for l in LOGS), (CALLS, rec, LOGS))
u, o, dl, rec, raised = order("letsencrypt", issue_rc=1, ufw_out="Skipping adding existing rule", record="80/tcp\n")
check("[5] …never a rule that was already there", raised is not None and dl is None and rec is not None and rec[0] == "80/tcp\n",
      (CALLS, rec))
u, o, dl, rec, raised = order("letsencrypt", etc=os.path.join(SB, "no-such-dir"))
check("[5] a record that cannot be written is said in the journal",
      u is not None and o is not None and any("could not record" in l for l in LOGS), (CALLS, LOGS))


class _Sock:
    """socket.socket for _port80_held: per family, bind raises what the case says (None = the port is free), or the
    family cannot be made at all (no IPv6 on the box)."""
    errs, nofam = {}, set()
    def __init__(self, fam, *a):
        if fam in _Sock.nofam:
            raise OSError(errno.EAFNOSUPPORT, os.strerror(errno.EAFNOSUPPORT))
        self.fam = fam
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def setsockopt(self, *a): pass
    def bind(self, addr):
        e = _Sock.errs.get(self.fam)
        if e is not None:
            raise OSError(e, os.strerror(e))


class _SockMod:
    AF_INET, AF_INET6, SOCK_STREAM, SOL_SOCKET, SO_REUSEADDR, IPPROTO_IPV6, IPV6_V6ONLY = 2, 10, 1, 1, 2, 41, 26
    socket = _Sock


real_socket, N.socket = N.socket, _SockMod
seen = {}
for name, errs, nofam in (("IPv4 in use", {2: errno.EADDRINUSE}, set()), ("IPv6 alone in use", {10: errno.EADDRINUSE}, set()),
                          ("not root", {2: errno.EACCES, 10: errno.EACCES}, set()), ("free", {}, set()),
                          ("free, no IPv6 on the box", {}, {10})):
    _Sock.errs, _Sock.nofam = errs, nofam
    seen[name] = HELD()
N.socket = real_socket
check("[5] _port80_held: an EADDRINUSE on IPv4 OR IPv6 is a holder, nothing else",
      seen == {"IPv4 in use": True, "IPv6 alone in use": True, "not root": False, "free": False, "free, no IPv6 on the box": False}, seen)

del CALLS[:]
gone = "gone.example.org"
with contextlib.redirect_stdout(io.StringIO()):
    msg = N.do_drop_cert("panel", gone)
check("[6] drop-cert with no entry of ours: no --remove, an ok answer",
      not any("--remove" in c for c in CALLS) and "nothing to stop" in msg, (CALLS, msg))
kept = "kept.example.org"
d = os.path.join(ACME, kept + "_ecc"); os.makedirs(d)
open(os.path.join(d, kept + ".conf"), "w").write("Le_Domain='%s'\n" % kept)
del CALLS[:]
with contextlib.redirect_stdout(io.StringIO()):
    msg = N.do_drop_cert("panel", kept)
check("[6] drop-cert with our entry: --remove and the entry goes, as before",
      any("--remove" in c for c in CALLS) and not os.path.isdir(d) and "stopped auto-renewing" in msg, (CALLS, msg))

# ── [7] uninstall takes the rule back ────────────────────────────────────────────────────────────────────────────────
print("\n[7] uninstall.sh ufw_forget, as shipped")
FORGET = lift(SRC["UNINST"], "ufw_forget")
check("[7] ufw_forget lifts out of uninstall.sh", FORGET.startswith("ufw_forget(){"), FORGET[:80])
UN_RUN = next((l for l in SRC["UNINST"].splitlines() if l.startswith("run(){")), 'run(){ "$@"; }')


def forget(record, extra="", dry=False):
    rd = tempfile.mkdtemp(prefix="forget-", dir=SB)
    rec = os.path.join(rd, "ufw-added")
    open(rec, "w").write(record)
    open(SEQ, "w").close()
    r = subprocess.run([BASH, "-c", "\n".join(["DRYRUN=%s" % ("true" if dry else "false"), UN_RUN, 'info(){ echo "INFO $*"; }', 'warn(){ echo "WARN $*"; }',
                                               extra, FORGET,
                                               'ufw_forget "%s"' % rec])],
                       env=dict(os.environ, P80_SEQ=SEQ, PATH=BIN + os.pathsep + os.environ.get("PATH", "")),
                       capture_output=True, text=True, timeout=60)
    return open(SEQ).read().splitlines(), (open(rec).read() if os.path.exists(rec) else None), r.stdout, r.stderr


NO_LISTENER = 'ss(){ :; }'                    # nothing listens anywhere (the box's own ss is not asked)
calls, rec, out, err = forget("443/tcp\n80/tcp\n", NO_LISTENER)
check("[7] uninstall.sh's ufw_forget deletes 80/tcp and removes the emptied record",
      "ufw delete allow 80/tcp" in calls and "ufw delete allow 443/tcp" in calls and rec is None, (calls, rec, err[-300:]))
# nginx's default site keeps :80 once our vhost is gone (uninstall.sh removes it and reloads nginx first)
SITE_ON_80 = ('ss(){ case "$*" in *"sport = :80"*) echo "LISTEN 0 511 0.0.0.0:80 0.0.0.0:* users:((\\"nginx\\",pid=812,fd=6))";; '
              'esac; }')
calls, rec, out, err = forget("443/tcp\n80/tcp\n", SITE_ON_80)
check("[7] a recorded rule another program listens on by then is KEPT, named with the command that closes it, and leaves the record",
      "ufw delete allow 80/tcp" not in calls and "ufw delete allow 443/tcp" in calls and rec is None
      and "WARN   kept the ufw rule 'allow 80/tcp' the installer added — nginx listens on :80; if nothing needs it: ufw delete allow 80/tcp" in out,
      (calls, rec, out, err[-300:]))
calls, rec, out, err = forget("443/tcp\n80/tcp\n", SITE_ON_80, dry=True)
check("[7] a dry run stops nothing, so it judges no listener", "kept the ufw rule" not in out and calls == []
      and "[dry]" in out and rec == "443/tcp\n80/tcp\n", (calls, rec, out, err[-300:]))

print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d\n  " % len(FAILS) + "\n  ".join(FAILS)))
sys.exit(1 if FAILS else 0)
