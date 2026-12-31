#!/usr/bin/env python3
"""Self-test — swg's ufw rules are NAMED (1.8.12 card ufw-named-rules; the operator, 2026-11-30: «Именованные правила»,
and then: "Overcomplicating it with overlapping rules and conditions only creates more issues").

Each port swg opens is a ufw app profile of its own — swg-panel (the panel's port), swg-panel-acme (80/tcp, Let's
Encrypt's check), swg-panel-web (443/tcp behind nginx or Caddy) — and uninstall deletes exactly those, by name. ufw keeps
a named rule apart from any the operator writes for the same port (measured on a real ufw 0.36.2): beside their limit
both stay, and deleting ours by name leaves theirs. The operator's rules are not read.

  [1] install-host.sh ufw_profile / ufw_open, as shipped (a stub ufw): the profile file first, then `ufw allow
      <profile>` — named, never the bare port; ufw's "Skipping" (ours already there) is not "opened now"; a dry run
      writes nothing; no ufw, nothing
  [2] the call sites, as shipped: swg-panel-acme before the order (internal and proxy), taken back when the order
      fails — said, advice by type; DNS-01 / self-signed / a busy :80 the operator tried past: no 80; nginx / Caddy:
      swg-panel-web once they serve HTTPS (backlog B12), not when their reload failed or Caddy is missing, not for plain
      HTTP; the panel's own port as swg-panel
  [3] swg-netctl's runtime HTTP-01 order, as shipped: the profile, then `ufw allow swg-panel-acme`; a failed order takes
      back what it added; "Skipping" is not its to take back; dry run / no ufw / a held :80 / DNS-01 — nothing; a
      profile that cannot be written stops nothing (review F4); _port80_held counts EADDRINUSE on IPv4 or IPv6, nothing
      else (carried from acme-port80's gate, review F7)
  [4] swg-netctl do_drop_cert (acme-port80, B9): no entry of ours → no --remove, an ok answer; our entry → --remove
  [5] uninstall.sh ufw_forget_named, as shipped: exactly swg's named rules, by name, only those ufw still has; said,
      with a hint for a shared port; each profile file goes with its rule and stays only when that delete failed, which
      is said (review F3) — and goes with ufw itself removed since the install (verify F8); the operator's own rule
      never touched, one naming swg's profile neither — that profile goes all the same, nothing read or said for it
      (verify F13); a dry run deletes nothing. ufw_forget: the record of installs made before — every line deleted (80/tcp too); rm_panel runs
      both, and a box converted to Docker takes the named rules back among its leftovers (review F1)
  [6] card ufw-follow: ufw's `app update` skips the running firewall's reload under ssh ("Skipped reloading firewall")
      — both writers of a profile reload it then, and only then; every ufw answer swg reads is asked for in English
      (LC_ALL=C, LANGUAGE emptied: Ubuntu's language packs translate them); set-listen touches no ufw rule — the panel's
      and the subscription page's addresses are the Access rework's (1.8.13 item 1)

No real ufw, systemctl or nginx is ever run.

Run: python3 tests/ufw_named_rules_selftest.py      (0 = pass)
     --perturb   each change taken back out must turn ITS OWN check red ("N plants, N caught")
"""
import atexit, contextlib, importlib.machinery, importlib.util, io, os, re, shutil, socket, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRCS = {"HOST": "install-host.sh", "NETCTL": "swg-netctl", "UNINST": "uninstall.sh"}
PATHS = {k: os.environ.get("SWG_UNR_" + k) or os.path.join(ROOT, v) for k, v in SRCS.items()}
SRC = {k: open(p, encoding="utf-8").read() for k, p in PATHS.items()}

C1 = "[1] the profile written first, then `ufw allow <profile>` — named, never the bare port"
C1S = "[1] \"Skipping\" (ours already there) is not \"opened now\""
C1D = "[1] a dry run writes no profile and runs no ufw allow; no ufw, nothing"
C2I = "[2] internal, letsencrypt: swg-panel-acme allowed before the acme order"
C2F = "[2] a failed order takes back the swg-panel-acme THIS run opened, and says so"
C2IP = "[2] letsencrypt-ip: the advice speaks of the address — it has no name"
C2O = "[2] …never a rule that was already there"
C2D = "[2] cloudflare (DNS-01), selfsigned, and a busy :80 tried past: no 80"
C2P = "[2] proxy (nginx webroot, caddy standalone): swg-panel-acme before the order, taken back when it fails"
C2N = "[2] nginx serving HTTPS: swg-panel-web (443) opened; not when its reload failed"
C2C = "[2] Caddy serving HTTPS: swg-panel-web opened; not when Caddy is missing or not reloaded, not for plain HTTP"
C2S = "[2] serve_internal opens the panel's own port as swg-panel; the installer writes no record any more"
C3 = "[3] the helper's HTTP-01 order: the profile, then `ufw allow swg-panel-acme`, before --issue"
C3F = "[3] a failed runtime order takes back the swg-panel-acme it added"
C3S = "[3] \"Skipping\" is not the helper's to take back"
C3N = "[3] never in a dry run, without ufw, with :80 held, nor for DNS-01"
C3P = "[3] a profile that cannot be written stops nothing: the order goes on, and it is said"
C3H = "[3] _port80_held: an EADDRINUSE on IPv4 OR IPv6 is a holder, nothing else"
C4E = "[4] drop-cert with our entry: --remove and the entry goes, as before"
C5G = "[5] with ufw removed since the install, swg's profile files still go"
C5N = "[5] an operator's rule naming swg's profile is not read: the profile goes, nothing said for it"
C5W = "[5] a delete that fails is said, and its profile stays for the command said"
C5LV = "[5] a box converted to Docker takes swg's named rules back among its leftovers"
C5LC = "[5] …and its leftovers count swg's profile files"
C4 = "[4] drop-cert with no entry of ours: no --remove, an ok answer"
C5 = "[5] exactly swg's named rules are deleted, by name, only those ufw still has; the operator's rule never"
C5H = "[5] …said, with a hint for a shared port (none for the panel's own)"
C5F = "[5] …and swg's profile files removed"
C5D = "[5] a dry run deletes nothing and says the same"
C5L = "[5] ufw_forget: the record of installs made before — every line deleted, 80/tcp too"
C5O = "[5] rm_panel runs ufw_forget_named, then the old record's ufw_forget"
C7 = "[7] swg's rule moves to the ports the panel answers on; the owner's rules stay"
C7N = "[7] …and goes behind a proxy, its profile with it"
C7O = "[7] no rule of swg's: nothing is opened, and a profile left without its rule goes"
C7R = "[7] an older installer's plain rule becomes the named one; :80 stays in its record"
C7L = "[7] a port the panel does not listen on is refused, with nothing changed"
C7K = "[7] …but one its rule lets in already may stay: a proxy's on this server, beside the panel's new port"
C7B = "[7] nothing but ports or none; without ufw nothing is touched"
C7S = "[7] the subscription page's rule is made when it is turned on, moves and goes, the panel's own untouched"
C7SN = "[7] …never by a move, nor on a port swg-sub does not listen on; the panel's is never made here, its old record never the page's"
C7P = "[7] _unit_listens: a listening socket of that process, not a connected one's port, not another process's; a free one only where that will do"
C6R = "[6] the installer reloads ufw when `app update` skipped it under ssh, and only then"
C6RH = "[6] …and so does the helper's _ufw_profile"
C6P = "[6] set-listen touches no ufw rule — the panel's and the subscription page's addresses are the Access rework's (1.8.13 item 1)"
C6L = "[6] the installer runs ufw in English where it reads the answer (LC_ALL=C, LANGUAGE emptied) — language packs translate it"
C6LH = "[6] …and so does the helper: every ufw call with LC_ALL=C and no LANGUAGE"

# (name, file key, anchor, replacement, the check that must go red)
PLANTS = [
    ("named", "HOST", '_o="$(LC_ALL=C LANGUAGE= run ufw allow "$1" 2>/dev/null || true)"', '_o="$(LC_ALL=C LANGUAGE= run ufw allow "$2" 2>/dev/null || true)"', C1),
    ("profile", "HOST", '  ufw_profile "$1" "$2" "$3"\n', "", C1),
    ("skipping", "HOST", "! printf '%s' \"$_o\" | grep -c 'Skipping' >/dev/null; then UFW_OPENED_NOW", "true; then UFW_OPENED_NOW", C1S),
    ("dry-profile", "HOST", "  $DRYRUN && return 0\n  mkdir -p \"$PREFIX$UFW_APPS_DIR\"", "  mkdir -p \"$PREFIX$UFW_APPS_DIR\"", C1D),
    ("close-own", "HOST", '  case " ${UFW_OPENED_NOW:-} " in *" $1 "*) ;; *) return 0;; esac\n', "", C2O),
    ("close-said", "HOST", "  warn \"took back swg's ufw rule $1 (:$2)", "  : \"took back swg's ufw rule $1 (:$2)", C2F),
    ("close-ip", "HOST", '; [ "${TLS_MODE:-}" = letsencrypt-ip ] && _fix=":80 reachable on this address"', "", C2IP),
    ("internal-80", "HOST", '[ "${_g80:-}" = yes ] || ufw_open swg-panel-acme 80/tcp', '[ "${_g80:-}" = yes ] || : swg-panel-acme 80/tcp', C2I),
    ("dns01", "HOST", '      [ "$TLS_MODE" = cloudflare ] || [ "${_g80:-}" = yes ] || ufw_open swg-panel-acme', '      ufw_open swg-panel-acme', C2D),
    ("busy", "HOST", '[ "${_g80:-}" = yes ] || ufw_open swg-panel-acme', 'ufw_open swg-panel-acme', C2D),
    ("revert-int", "HOST", "            ufw_close_own swg-panel-acme 80       # …nor a port opened for it\n", "", C2F),
    ("proxy-80", "HOST", '      [ "$TLS_MODE" = cloudflare ] || ufw_open swg-panel-acme 80/tcp "Let\'s Encrypt check"',
     '      [ "$TLS_MODE" = cloudflare ] || : swg-panel-acme 80/tcp "Let\'s Encrypt check"', C2P),
    ("revert-proxy", "HOST", "          ufw_close_own swg-panel-acme 80         # …and :80 closed again", "          :", C2P),
    ("nginx-443", "HOST", 'then ufw_open swg-panel-web 443/tcp "swg-panel web server"\n', "then :\n", C2N),
    ("nginx-up", "HOST", '    if run nginx -t && run systemctl reload nginx; then ufw_open swg-panel-web',
     '    run nginx -t; if true; then ufw_open swg-panel-web', C2N),
    ("caddy-443", "HOST", '  [ "$sch" = https ] && [ -n "$_up" ] && ufw_open swg-panel-web 443/tcp', '  [ "$sch" = https ] && [ -n "$_up" ] && : swg-panel-web 443/tcp', C2C),
    ("caddy-up", "HOST", '  [ "$sch" = https ] && [ -n "$_up" ] && ufw_open swg-panel-web', '  [ "$sch" = https ] && ufw_open swg-panel-web', C2C),
    ("caddy-plain", "HOST", '  [ "$sch" = https ] && [ -n "$_up" ] && ufw_open swg-panel-web', '  [ -n "$_up" ] && ufw_open swg-panel-web', C2C),
    ("panelport", "HOST", '  ufw_open swg-panel "${PORT}/tcp" "swg-panel"\n', "", C2S),
    ("helper-profile", "NETCTL", '        _ufw_profile("swg-panel-acme", "80/tcp", "Let\'s Encrypt check")\n', "        pass\n", C3),
    ("helper-named", "NETCTL", 'rc, out = _ufw("allow", "swg-panel-acme")', 'rc, out = _ufw("allow", "80/tcp")', C3),
    ("helper-skip", "NETCTL", '    if rc or not out.strip() or "Skipping" in out:\n        return False\n    log(LOG_NOTICE, "opened :80',
     '    if rc or not out.strip():\n        return False\n    log(LOG_NOTICE, "opened :80', C3S),
    ("helper-revert", "NETCTL", "        if opened:\n            _ufw_close_own_http01()\n", "", C3F),
    ("helper-held", "NETCTL", '    if DRYRUN or not shutil.which("ufw") or _port80_held():\n        return False\n    try:',
     '    if DRYRUN or not shutil.which("ufw"):\n        return False\n    try:', C3N),
    ("drop", "NETCTL", '    if d is None:\n        return "no acme.sh entry of ours for %s — nothing to stop" % (domain,)\n', "", C4),
    ("named-delete", "UNINST", '''      if run sh -c "ufw delete allow '$p' >/dev/null 2>&1"; then''', "      if true; then", C5),
    ("named-present", "UNINST", '    if command -v ufw >/dev/null 2>&1 && ufw show added 2>/dev/null | grep -cx "ufw allow $p" >/dev/null; then\n',
     "    if true; then\n", C5),
    ("named-hint", "UNINST", '[ "${p%-sub}" = swg-panel ] || [ -z "$port" ] || info', 'true || info', C5H),
    ("named-sub", "UNINST", "for p in swg-panel swg-panel-sub swg-panel-acme", "for p in swg-panel swg-panel-acme", C5),
    ("ufw-gone", "UNINST", 'ufw_forget_named(){ local p port d="${UFW_APPS_DIR:-/etc/ufw/applications.d}"\n',
     'ufw_forget_named(){ local p port d="${UFW_APPS_DIR:-/etc/ufw/applications.d}"\n  command -v ufw >/dev/null 2>&1 || return 0\n', C5G),
    ("delete-said", "UNINST", '''      else warn "  could not remove swg's ufw rule $p — its profile stays for: ufw delete allow $p"; continue; fi\n''',
     "      else continue; fi\n", C5W),
    ("delete-keep", "UNINST", '''ufw delete allow $p"; continue; fi\n''', '''ufw delete allow $p"; fi\n''', C5W),
    ("leftovers-named", "UNINST", "    ufw_forget_named   # …and swg's named rules: a bare panel converted to Docker leaves them, and offers no rm_panel\n", "", C5LV),
    ("leftovers-count", "UNINST", '  || ls "${UFW_APPS_DIR:-/etc/ufw/applications.d}"/swg-panel* >/dev/null 2>&1 \\\n', "", C5LC),
    ("profile-oserror", "NETCTL", "    except OSError as e:               # never fatal: the order goes on, and says what failed if :80 is closed\n",
     "    except ZeroDivisionError as e:\n", C3P),
    ("held-errno", "NETCTL", "            if e.errno == errno.EADDRINUSE:\n                return True\n", "            return True\n", C3H),
    ("held-v6", "NETCTL", '    for fam, addr in ((socket.AF_INET, ("0.0.0.0", 80)), (socket.AF_INET6, ("::", 80))):',
     '    for fam, addr in ((socket.AF_INET, ("0.0.0.0", 80)),):', C3H),
    ("drop-entry", "NETCTL", 'rc, out = run(acme_argv(acme, "--remove", "-d", domain, "--ecc"))', 'rc, out = (0, "")', C4E),
    ("keep-named", "UNINST", '    [ -e "$d/$p" ] && run rm -f "$d/$p"\n',
     '    ufw show added 2>/dev/null | grep -c " app $p\\$" >/dev/null && continue\n    [ -e "$d/$p" ] && run rm -f "$d/$p"\n', C5N),
    ("named-files", "UNINST", '    [ -e "$d/$p" ] && run rm -f "$d/$p"', '    false && run rm -f "$d/$p"', C5F),
    ("legacy-80", "UNINST", '      case "$r" in [0-9]*/tcp) ;; *) continue;; esac', '      case "$r" in 80/tcp) continue;; [0-9]*/tcp) ;; *) continue;; esac', C5L),
    ("rm-panel-order", "UNINST", "  ufw_forget_named                     # swg's named rules close with the panel", "  :                     # swg's named rules close with the panel", C5O),
    ("keep-commented", "UNINST", '    [ -e "$d/$p" ] && run rm -f "$d/$p"\n',
     '    ufw show added 2>/dev/null | grep -c " app $p " >/dev/null && continue\n    [ -e "$d/$p" ] && run rm -f "$d/$p"\n', C5N),
    ("reload", "HOST", '  case "$(LC_ALL=C LANGUAGE= ufw app update "$1" 2>&1 || true)" in *"Skipped reloading firewall"*) ufw reload >/dev/null 2>&1 || true;; esac\n',
     '  ufw app update "$1" >/dev/null 2>&1 || true\n', C6R),
    ("reload-always", "HOST", '*"Skipped reloading firewall"*) ufw reload', '*) ufw reload', C6R),
    ("helper-reload", "NETCTL", '    if "Skipped reloading firewall" in (out or ""):\n        _ufw("reload", timeout=60)\n', "", C6RH),
    ("listen-ufw", "NETCTL", '    return "persisted %s listen = %s:%d (takes effect on next restart)" % (service, ip, port)',
     '    _ufw("allow", "swg-panel")\n    return "persisted %s listen = %s:%d (takes effect on next restart)" % (service, ip, port)', C6P),
    ("lc-helper", "NETCTL", '    env = dict(os.environ, LC_ALL="C")\n    env.pop("LANGUAGE", None)\n', "    env = None\n", C6LH),
    ("lc-helper-language", "NETCTL", '    env.pop("LANGUAGE", None)\n', "", C6LH),
    ("lc-profile", "HOST", 'case "$(LC_ALL=C LANGUAGE= ufw app update', 'case "$(ufw app update', C6L),
    ("lc-open", "HOST", '_o="$(LC_ALL=C LANGUAGE= run ufw allow', '_o="$(run ufw allow', C6L),
    ("follow-profile", "NETCTL", '        _ufw_profile(name, ",".join(map(str, want)) + "/tcp", "swg-panel" if panel else "swg-panel subscription page")\n', "", C7),
    ("follow-none", "NETCTL", '_ufw("delete", "allow", name) if ours else (0, "")', '(0, "")', C7N),
    ("follow-opens", "NETCTL", "    if want and (ours or old or how):\n", "    if want:\n", C7O),
    ("follow-legacy", "NETCTL", "    done = [r for r in old if not", "    done = [r for r in () if not", C7R),
    ("follow-legacy-80", "NETCTL", ' and r != "80/tcp" and "ufw allow "', ' and "ufw allow "', C7R),
    ("follow-listens", "NETCTL", '            if str(p) not in has.split(",") and not _unit_listens(SERVICES[service]["unit"], p, free=not panel):', "            if False:", C7L),
    ("follow-kept", "NETCTL", 'if str(p) not in has.split(",") and not _unit_listens(', "if not _unit_listens(", C7K),
    ("follow-waits", "NETCTL", "p, free=not panel):", "p):", C7S),
    ("listens-free", "NETCTL", "    return free and not taken\n", "    return free\n", C7P),
    ("follow-made", "NETCTL", "    if want and (ours or old or how):\n", "    if want and (ours or old):\n", C7S),
    ("follow-panel-made", "NETCTL", '    if how and (panel or how != "open"):', "    if False:", C7SN),
    ("follow-record", "NETCTL", "            lines = f.read().split() if panel else []\n", "            lines = f.read().split()\n", C7SN),
    ("follow-noufw", "NETCTL", '    if DRYRUN or not shutil.which("ufw"):\n        return "no ufw', '    if DRYRUN:\n        return "no ufw', C7B),
    ("listens-state", "NETCTL", 'c[3] == "0A" and ', "", C7P),
    ("listens-whose", "NETCTL", 'if "socket:[%s]" % c[9] in held:', "if True:", C7P),
    ("lc-open-language", "HOST", '_o="$(LC_ALL=C LANGUAGE= run ufw allow', '_o="$(LC_ALL=C run ufw allow', C6L),
]

if "--perturb" in sys.argv:
    bad = 0
    PLANTS = [p for p in PLANTS if os.environ.get("SWG_UNR_PLANT", "") in p[0]]      # a few of them: SWG_UNR_PLANT=<part of the name>
    for name, key, old, new, must in PLANTS:
        src = SRC[key]
        if src.count(old) != 1:
            print("  %-15s STALE ANCHOR (%d) — this plant would plant nothing" % (name, src.count(old))); bad += 1; continue
        d = tempfile.mkdtemp(prefix="unr-plant-")
        f = os.path.join(d, os.path.basename(PATHS[key]))
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(src.replace(old, new))
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, **{"SWG_UNR_" + key: f}),
                           capture_output=True, text=True, timeout=300)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-15s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in r.stderr else "NOT CAUGHT")))
        bad += not red
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    sys.exit(1 if bad else 0)

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:1500]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


SB = tempfile.mkdtemp(prefix="unr-")
atexit.register(shutil.rmtree, SB, True)
SEQ = os.path.join(SB, "calls.log")
BIN, NOUFW = os.path.join(SB, "bin"), os.path.join(SB, "noufw")
for p in (BIN, NOUFW):
    os.makedirs(p)
BASH = shutil.which("bash")
# ufw: logs every call but `show added`; `show added` answers $U_ADDED; allow / delete answer $U_OUT
with open(os.path.join(BIN, "ufw"), "w") as fh:
    fh.write('#!/bin/sh\n[ -n "${U_LCLOG:-}" ] && echo "$1 LC_ALL=${LC_ALL:-unset} LANGUAGE=${LANGUAGE-unset}" >> "$U_LCLOG"\n'
             'case "$*" in\n  "show added") printf "Added user rules (see \'ufw status\' for running firewall):\\n"\n'
             '    if [ -n "${U_STATE:-}" ]; then cat "$U_STATE"; else printf "%b\\n" "${U_ADDED:-}"; fi; exit 0;;\nesac\n'
             'echo "ufw $*" >> "$U_SEQ"\ncase "$1" in\n'
             '  delete) [ "${U_DELFAIL:-}" = 1 ] && exit 1; if [ -n "${U_STATE:-}" ]; then shift; grep -vx "ufw $*" "$U_STATE" > "$U_STATE.n"; '
             'mv "$U_STATE.n" "$U_STATE"; fi; echo "Rule deleted";;\n  allow) printf "%b\\n" "${U_OUT:-Rule added}";;\n'
             '  app) printf "%b\\n" "${U_APPUPD:-}";;\nesac\n')
os.chmod(os.path.join(BIN, "ufw"), 0o755)
for tool in ("grep", "chmod", "sh", "cat", "mkdir", "rm", "dirname", "sed", "printf"):
    w = shutil.which(tool)
    if w:
        os.symlink(w, os.path.join(NOUFW, tool))


def lift(src, name):
    m = re.search(r"^%s\(\)\{.*?^\}\n" % re.escape(name), src, re.S | re.M)
    return m.group(0) if m else ""


RUN = next((l for l in SRC["HOST"].splitlines() if l.startswith("run(){")), "")
STUBS = r'''
info(){ :; }; ok(){ :; }; warn(){ echo "warn $*" >> "$U_SEQ"; }; die(){ echo "die $*" >> "$U_SEQ"; exit 9; }
b(){ printf '%s' "$*"; }; col(){ printf '%s' "$2"; }; have(){ return 1; }; ask_yn(){ :; }
ensure_acme(){ :; }
acme(){ echo "acme $*" >> "$U_SEQ"; case "$*" in *--issue*) return "${U_ACME_RC:-0}";; esac; return 0; }
acme_has_cert(){ return 1; }; acme_clear_unusable(){ :; }; prune_stale_acme_installs(){ :; }
acme_foreign_target(){ :; }; acme_copy_foreign(){ return 1; }; tls_fallback_selfsigned(){ echo fallback >> "$U_SEQ"; }
cert_perms(){ :; }; mk_selfsigned(){ echo mk_selfsigned >> "$U_SEQ"; }; mk_cf_origin(){ echo mk_cf_origin >> "$U_SEQ"; }
use_provided_certs(){ return 1; }; reuse_cert(){ :; }; ensure_renewer_for_reuse(){ :; }
'''
PROXY_STUBS = r'''
systemctl(){ echo "systemctl $*" >> "$U_SEQ"; case "$1" in reload|restart) [ "${U_UP:-1}" = 1 ];; esac; }
nginx(){ return 0; }; have(){ [ "$1" = caddy ] && [ "${U_CADDY:-1}" = 1 ]; }; _NOW=""
write_panel_unit(){ :; }; write_vhost(){ echo "vhost $1" >> "$U_SEQ"; }; write_caddy_site(){ echo caddy-site >> "$U_SEQ"; }
note_sub_proxy(){ :; }
setup_tls_proxy(){ if [ "$U_CERT" = 1 ]; then CERT_FULLCHAIN=/x/fullchain.pem; CERT_KEY=/x/key.pem; else CERT_FULLCHAIN=""; CERT_KEY=""; fi; }
'''
FNS = "".join(lift(SRC["HOST"], n) for n in ("ufw_profile", "ufw_open", "ufw_close_own"))
APPS = os.path.join(SB, "apps")


def bash(body, mode="letsencrypt", serve="internal", dry=False, out="Rule added", acme_rc=0, extra="", cert=True, path=None, env=None):
    """Run lifted installer code with the stubs → (rc, the calls in order, {profile file: text}, stderr)."""
    shutil.rmtree(APPS, ignore_errors=True)
    open(SEQ, "w").close()
    script = "\n".join(["set -euo pipefail", "DRYRUN=%s" % ("true" if dry else "false"), 'PREFIX=""', 'UFW_APPS_DIR="%s"' % APPS,
                        'UFW_OPENED_NOW=""', 'TLS_DIR="%s/tls"' % SB, 'ETC_DIR="%s/etc"' % SB, "REUSE_TLS=no", "TLS_MODE=%s" % mode,
                        "SERVE_MODE=%s" % serve, "PANEL_DOMAIN=panel.example.org", "PANEL_BASE=", "ACME_EMAIL=", "CF_TOKEN=cf-token",
                        "CF_ACCOUNT_ID=", 'ACME_WEBROOT="%s/webroot"' % SB, "SWG_CONVERT_DIR=", "C_YEL=", "PORT=2087",
                        'CERT_FULLCHAIN=""', 'CERT_KEY=""', RUN, STUBS, extra, FNS, body])
    e = dict(os.environ, U_SEQ=SEQ, U_OUT=out, U_ACME_RC=str(acme_rc), U_CERT="1" if cert else "0",
             PATH=path or (BIN + os.pathsep + os.environ.get("PATH", "")))
    e.update(env or {})
    r = subprocess.run([BASH, "-c", script], env=e, capture_output=True, text=True, timeout=60)
    calls = [c for c in open(SEQ).read().splitlines() if c]
    files = {n: open(os.path.join(APPS, n)).read() for n in sorted(os.listdir(APPS))} if os.path.isdir(APPS) else {}
    return r.returncode, calls, files, r.stderr


def idx(calls, pred):
    return next((i for i, c in enumerate(calls) if pred(c)), None)


# ── [1] ufw_open ─────────────────────────────────────────────────────────────────────────────────────────────────────
print("[1] install-host.sh ufw_profile / ufw_open, as shipped")
OPEN80 = 'ufw_open swg-panel-acme 80/tcp "Let\'s Encrypt check"; echo "now=$UFW_OPENED_NOW" >> "$U_SEQ"'
check("[0] the blocks lift out of install-host.sh", all(lift(SRC["HOST"], n) for n in ("ufw_profile", "ufw_open", "ufw_close_own")) and RUN)
rc, calls, files, err = bash(OPEN80)
check(C1, rc == 0 and files.get("swg-panel-acme") == "[swg-panel-acme]\ntitle=Let's Encrypt check\ndescription=Let's Encrypt check (swg-panel)\nports=80/tcp\n"
      and calls[:2] == ["ufw app update swg-panel-acme", "ufw allow swg-panel-acme"] and "now= swg-panel-acme" in calls, (rc, calls, files, err[-300:]))
rc, calls, files, err = bash(OPEN80, out="Skipping adding existing rule\\nSkipping adding existing rule (v6)")
check(C1S, "ufw allow swg-panel-acme" in calls and "now=" in calls, calls)
rc, calls, files, err = bash(OPEN80, dry=True)
dry_ok = rc == 0 and files == {} and not any(c.startswith("ufw ") for c in calls)
rc, calls, files, err = bash(OPEN80, path=NOUFW)
check(C1D, dry_ok and rc == 0 and calls == ["now="] and files == {}, (dry_ok, calls, files))

# ── [2] the call sites ───────────────────────────────────────────────────────────────────────────────────────────────
print("\n[2] the installer's call sites, as shipped")
INTERNAL = lift(SRC["HOST"], "obtain_cert_internal") + "obtain_cert_internal\n"
PROXY = lift(SRC["HOST"], "setup_tls_proxy") + "setup_tls_proxy\n"
NGINX = lift(SRC["HOST"], "serve_nginx") + "serve_nginx\n"
CADDY = lift(SRC["HOST"], "serve_caddy") + "serve_caddy\n"
check("[0] the call sites lift out of install-host.sh", all((INTERNAL, PROXY, NGINX, CADDY)))
rc, calls, files, err = bash(INTERNAL)
a, o = idx(calls, lambda c: c == "ufw allow swg-panel-acme"), idx(calls, lambda c: c.startswith("acme --issue"))
check(C2I, rc == 0 and a is not None and o is not None and a < o, (rc, calls, err[-300:]))
rc, calls, files, err = bash(INTERNAL, acme_rc=1)
o, dl = idx(calls, lambda c: c.startswith("acme --issue")), idx(calls, lambda c: c == "ufw delete allow swg-panel-acme")
check(C2F, rc == 0 and o is not None and dl is not None and o < dl and "fallback" in calls
      and any(c.startswith("warn took back swg's ufw rule swg-panel-acme (:80) — the Let's Encrypt order it was opened for failed")
              and "the name pointing at this server" in c for c in calls), (rc, calls, err[-300:]))
rc, calls, files, err = bash(INTERNAL, mode="letsencrypt-ip", acme_rc=1)
said = [c for c in calls if c.startswith("warn took back")]
check(C2IP, len(said) == 1 and ":80 reachable on this address" in said[0] and "name" not in said[0], calls)
rc, calls, files, err = bash(INTERNAL, acme_rc=1, out="Skipping adding existing rule")
check(C2O, rc == 0 and "ufw delete allow swg-panel-acme" not in calls and not any(c.startswith("warn took back") for c in calls), calls)
seen = {}
for mode in ("cloudflare", "selfsigned"):
    rc, calls, files, err = bash(INTERNAL, mode=mode)
    seen[mode] = rc == 0 and not any("swg-panel-acme" in c for c in calls)
BUSY = '\nhave(){ [ "$1" = ss ]; }\nss(){ echo "LISTEN 0 4096 0.0.0.0:80 0.0.0.0:*"; }\nask_yn(){ printf -v "$3" "%s" yes; }\n'
rc, calls, files, err = bash(INTERNAL, extra=BUSY)
seen["busy :80"] = rc == 0 and idx(calls, lambda c: c.startswith("acme --issue")) is not None and not any("swg-panel-acme" in c for c in calls)
check(C2D, all(seen.values()), seen)
seen = {}
for serve in ("nginx", "caddy"):
    rc, calls, files, err = bash(PROXY, serve=serve)
    a, o = idx(calls, lambda c: c == "ufw allow swg-panel-acme"), idx(calls, lambda c: c.startswith("acme --issue"))
    seen[serve] = rc == 0 and a is not None and o is not None and a < o
rc, calls, files, err = bash(PROXY, serve="nginx", acme_rc=1)
seen["failed"] = rc == 0 and "ufw delete allow swg-panel-acme" in calls
check(C2P, all(seen.values()), seen)
rc, calls, files, err = bash(NGINX, serve="nginx", extra=PROXY_STUBS)
up = rc == 0 and "vhost tls" in calls and "ufw allow swg-panel-web" in calls and "ports=443/tcp\n" in files.get("swg-panel-web", "")
rc, calls, files, err = bash(NGINX, serve="nginx", extra=PROXY_STUBS, env={"U_UP": "0"})
check(C2N, up and rc == 0 and not any("swg-panel-web" in c for c in calls), calls)
seen = {}
rc, calls, files, err = bash(CADDY, serve="caddy", extra=PROXY_STUBS)
seen["up"] = rc == 0 and "caddy-site" in calls and "ufw allow swg-panel-web" in calls
for name, env, mode, cert in (("missing", {"U_CADDY": "0"}, "letsencrypt", True), ("not reloaded", {"U_UP": "0"}, "letsencrypt", True),
                              ("plain HTTP", {}, "skip", False)):
    rc, calls, files, err = bash(CADDY, serve="caddy", extra=PROXY_STUBS, env=env, mode=mode, cert=cert)
    seen[name] = rc == 0 and not any("swg-panel-web" in c for c in calls)
check(C2C, all(seen.values()), seen)
SERVE_INTERNAL = lift(SRC["HOST"], "serve_internal")
check(C2S, '  ufw_open swg-panel "${PORT}/tcp" "swg-panel"\n' in SERVE_INTERNAL and "ufw allow" not in SERVE_INTERNAL
      and "ufw-added" not in SRC["HOST"], SERVE_INTERNAL[-500:])

# ── [6] card ufw-follow, the installer ───────────────────────────────────────────────────────────────────────────────
print("\n[6] card ufw-follow — the installer")
seen = {}
for name, upd, want in (("skipped", "Rules updated for profile 'swg-panel-acme'\\nSkipped reloading firewall", True),
                        ("reloaded", "Rules updated for profile 'swg-panel-acme'\\nFirewall reloaded", False), ("quiet", "", False)):
    rc, calls, files, err = bash(OPEN80, env={"U_APPUPD": upd})
    i = idx(calls, lambda c: c == "ufw app update swg-panel-acme")
    seen[name] = (rc == 0 and i is not None and (calls[i + 1:i + 2] == ["ufw reload"]) == want
                  and calls.count("ufw reload") == (1 if want else 0) and "ufw allow swg-panel-acme" in calls)
check(C6R, all(seen.values()), seen)
LCLOG = os.path.join(SB, "lc.log")
open(LCLOG, "w").close()
rc, calls, files, err = bash(OPEN80, env={"U_LCLOG": LCLOG, "LANGUAGE": "ru", "LC_ALL": "ru_RU.UTF-8", "LANG": "ru_RU.UTF-8"})
lc = [l for l in open(LCLOG).read().splitlines() if l.split()[0] in ("app", "allow")]
check(C6L, rc == 0 and len(lc) == 2 and all(l.endswith(" LC_ALL=C LANGUAGE=") for l in lc), lc)
# ── [3] [4] the helper ───────────────────────────────────────────────────────────────────────────────────────────────
print("\n[3] [4] swg-netctl's runtime order, as shipped")
UFW = os.path.join(SB, "ufw")
os.environ.update({"SWG_UFW_DIR": UFW, "SWG_ETC_DIR": os.path.join(SB, "netctl-etc"), "SWG_STATE_DIR": os.path.join(SB, "netctl-state"),
                   "SWG_SUB_TLS_DIR": os.path.join(SB, "sub-tls"), "SWG_NETCTL_STATE": os.path.join(SB, "netctl-own"),
                   "LE_WORKING_DIR": os.path.join(SB, "acme-home"), "SWG_UNIT_DIR": os.path.join(SB, "units")})
for p in ("netctl-etc", "netctl-state", "acme-home", "units"):
    os.makedirs(os.path.join(SB, p))
_l = importlib.machinery.SourceFileLoader("netctl_unr", PATHS["NETCTL"])
N = importlib.util.module_from_spec(importlib.util.spec_from_loader("netctl_unr", _l))
with contextlib.redirect_stdout(io.StringIO()):
    _l.exec_module(N)
CALLS, LOGS, OUT, ISSUE_RC, APPUPD, UFWENV = [], [], ["Rule added"], [0], [""], []
os.environ["LANGUAGE"] = "ru"                 # a box set to Russian: the helper must take it out of ufw's environment


def fake_run(argv, env=None, timeout=None, cwd=None):
    CALLS.append(list(argv))
    if argv[:1] == ["ufw"]:
        UFWENV.append((argv[1] if len(argv) > 1 else "", env))
    if argv[:2] == ["ufw", "allow"]:
        return (0, OUT[0])
    if argv[:3] == ["ufw", "app", "update"]:
        return (0, APPUPD[0])
    return (ISSUE_RC[0], "the CA said no") if "--issue" in argv else (0, "")


HELD = N._port80_held                         # as shipped, for its own check; the orders pin it
N.run = fake_run
N.log = lambda prio, msg, *a: LOGS.append(msg % a if a else msg)
N._locate_acme = N.find_acme = lambda: "/fake/acme.sh"
CREDS = {"email": "", "cf_token": "cf-token", "cf_account": "", "cf_origin_token": "", "mode": "letsencrypt"}
PROFILE = os.path.join(UFW, "applications.d", "swg-panel-acme")


def order(dry=False, path=BIN, out="Rule added", held=False, issue_rc=0, mode="letsencrypt", ufw_dir=None):
    del CALLS[:]; del LOGS[:]
    N.UFW_DIR = ufw_dir or UFW
    OUT[0], ISSUE_RC[0] = out, issue_rc
    with contextlib.suppress(FileNotFoundError):
        os.unlink(PROFILE)
    N._port80_held = lambda: held
    N.DRYRUN = dry
    old = os.environ.get("PATH", "")
    os.environ["PATH"] = path
    raised = None
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            N._issue_acme(N.SERVICES["panel"], "panel", ["panel.example.org"], mode, CREDS, reloadcmd=True)
    except Exception as e:                  # a failed order is a Reject
        raised = e
    finally:
        os.environ["PATH"] = old
        N.DRYRUN = False
    a = idx(CALLS, lambda c: c == ["ufw", "allow", "swg-panel-acme"])
    o = idx(CALLS, lambda c: "--issue" in c)
    d = idx(CALLS, lambda c: c == ["ufw", "delete", "allow", "swg-panel-acme"])
    return a, o, d, os.path.exists(PROFILE), raised


a, o, d, prof, raised = order()
check(C3, a is not None and o is not None and a < o and d is None and prof and raised is None
      and idx(CALLS, lambda c: c[:4] == ["ufw", "app", "update", "swg-panel-acme"]) is not None
      and "ports=80/tcp\n" in open(PROFILE).read(), CALLS)
a, o, d, prof, raised = order(issue_rc=1)
check(C3F, raised is not None and a is not None and o is not None and d is not None and o < d
      and any("took back swg's ufw rule swg-panel-acme" in l for l in LOGS), (CALLS, LOGS))
a, o, d, prof, raised = order(out="Skipping adding existing rule", issue_rc=1)
check(C3S, a is not None and raised is not None and d is None, CALLS)
seen = {}
for name, kw in (("dry run", {"dry": True}), ("no ufw", {"path": NOUFW}), ("a held :80", {"held": True}), ("DNS-01", {"mode": "cloudflare"})):
    a, o, d, prof, raised = order(**kw)
    seen[name] = a is None and not prof
check(C3N, all(seen.values()), seen)
blocker = os.path.join(SB, "not-a-dir")
open(blocker, "w").write("x")
a, o, d, prof, raised = order(ufw_dir=blocker)
check(C3P, a is None and o is not None and raised is None and any("could not write swg's ufw profile swg-panel-acme" in l for l in LOGS),
      (CALLS, LOGS, raised))


class _Sock:
    """socket.socket for _port80_held: per family, bind raises what the case says (None = free), or the family cannot be
    made at all (no IPv6 on the box)."""
    errs, nofam = {}, set()
    def __init__(self, fam, *a):
        if fam in _Sock.nofam:
            raise OSError(97, "Address family not supported")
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


import errno
real_socket, N.socket = N.socket, _SockMod
held = {}
for name, errs, nofam in (("IPv4 in use", {2: errno.EADDRINUSE}, set()), ("IPv6 alone in use", {10: errno.EADDRINUSE}, set()),
                          ("not root", {2: errno.EACCES, 10: errno.EACCES}, set()), ("free", {}, set()), ("free, no IPv6", {}, {10})):
    _Sock.errs, _Sock.nofam = errs, nofam
    held[name] = HELD()
N.socket = real_socket
check(C3H, held == {"IPv4 in use": True, "IPv6 alone in use": True, "not root": False, "free": False, "free, no IPv6": False}, held)

del CALLS[:]
with contextlib.redirect_stdout(io.StringIO()):
    msg = N.do_drop_cert("panel", "gone.example.org")
check(C4, not any("--remove" in c for c in CALLS) and "nothing to stop" in msg, (CALLS, msg))
entry = os.path.join(SB, "acme-home", "kept.example.org_ecc")
os.makedirs(entry)
open(os.path.join(entry, "kept.example.org.conf"), "w").write("Le_Domain='kept.example.org'\n")
del CALLS[:]
with contextlib.redirect_stdout(io.StringIO()):
    msg = N.do_drop_cert("panel", "kept.example.org")
check(C4E, any("--remove" in c for c in CALLS) and not os.path.isdir(entry) and "stopped auto-renewing" in msg, (CALLS, msg))

# ── [6] card ufw-follow, the helper ─────────────────────────────────────────────────────────────────────────────────
print("\n[6] card ufw-follow — swg-netctl")


def profile(upd):
    del CALLS[:]
    APPUPD[0], N.UFW_DIR = upd, UFW
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            N._ufw_profile("swg-panel-acme", "80/tcp", "Let's Encrypt check")
    finally:
        APPUPD[0] = ""
    return [c for c in CALLS if c[:1] == ["ufw"]]


uc = profile("Rules updated for profile 'swg-panel-acme'\nSkipped reloading firewall")
skipped = uc == [["ufw", "app", "update", "swg-panel-acme"], ["ufw", "reload"]]
uc = profile("Rules updated for profile 'swg-panel-acme'\nFirewall reloaded")
check(C6RH, skipped and uc == [["ufw", "app", "update", "swg-panel-acme"]], uc)
seen = {}
for svc, ip, port in (("panel", "0.0.0.0", 3000), ("sub", "0.0.0.0", 9555), ("sub", "127.0.0.1", 9555)):
    del CALLS[:]
    with contextlib.redirect_stdout(io.StringIO()):
        msg = N.do_set_listen(svc, ip, port)
    seen["%s %s" % (svc, ip)] = not any(c[:1] == ["ufw"] for c in CALLS) and ("persisted %s listen" % svc) in msg
check(C6P, all(seen.values()), seen)
kinds = {k for k, e in UFWENV}
check(C6LH, {"allow", "app", "delete", "reload"} <= kinds
      and all(e is not None and e.get("LC_ALL") == "C" and "LANGUAGE" not in e for k, e in UFWENV),
      (sorted(kinds), [(k, (e or {}).get("LC_ALL", "-"), "LANGUAGE" in (e or {})) for k, e in UFWENV][:10]))

# ── [7] the panel's rule follows its port (1.8.14, an address change) ─────────────────────────────────────────
print("\n[7] swg-netctl ufw-ports")
NAME = os.path.join(UFW, "applications.d", "swg-panel")
RECORD = os.path.join(SB, "netctl-etc", "ufw-added")
RULES = set()


def ufw_run(argv, env=None, timeout=None, cwd=None):
    CALLS.append(list(argv))
    if argv[:3] == ["ufw", "show", "added"]:
        return 0, "Added user rules (see 'ufw status' for running firewall):\n" + "".join(r + "\n" for r in sorted(RULES))
    if argv[:2] == ["ufw", "allow"]:
        RULES.add("ufw allow " + argv[2])
    if argv[:3] == ["ufw", "delete", "allow"]:
        RULES.discard("ufw allow " + argv[3])
    return 0, ""


def follow(ports, rules, listens=(8443, 9443), record=None, profile="8443/tcp", path=BIN, svc="panel", how=()):
    NAME = os.path.join(UFW, "applications.d", "swg-panel" + ("-sub" if svc == "sub" else ""))
    del CALLS[:]; RULES.clear(); RULES.update("ufw allow " + r for r in rules)
    os.makedirs(os.path.dirname(NAME), exist_ok=True)
    for p, text in ((NAME, profile and "[swg-panel]\ntitle=x\ndescription=x\nports=%s\n" % profile), (RECORD, record)):
        with contextlib.suppress(FileNotFoundError):
            os.unlink(p)
        if text:
            open(p, "w").write(text)
    old, was, N.run, N.UFW_DIR, N._unit_listens = os.environ["PATH"], N._unit_listens, ufw_run, UFW, lambda unit, p, free=False: unit == ("swg-sub.service" if svc == "sub" else "swg-panel-server.service") and (p in listens or free and p != 5432)
    os.environ["PATH"] = path
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            why = N.dispatch("ufw-ports", [svc, ports, *how])
    except N.Reject as e:
        why = "REJECT " + str(e)
    finally:
        os.environ["PATH"], N._unit_listens, N.run = old, was, fake_run
    text = open(NAME).read() if os.path.exists(NAME) else ""
    return sorted(r[10:] for r in RULES), (text.split("ports=")[1].strip() if text else None), (open(RECORD).read() if os.path.exists(RECORD) else None), why


r = follow("8443,9443", ["22/tcp", "swg-panel"])
check(C7, r[:2] == (["22/tcp", "swg-panel"], "8443,9443/tcp") and ["ufw", "app", "update", "swg-panel"] in CALLS and ["ufw", "allow", "swg-panel"] not in CALLS, (r, CALLS))
r = follow("none", ["22/tcp", "swg-panel"])
check(C7N, r[:2] == (["22/tcp"], None), r)
r = follow("9443", ["22/tcp", "8443/tcp"])
check(C7O, r[:2] == (["22/tcp", "8443/tcp"], None) and "nothing opened" in r[3], r)
r = follow("8443,9443", ["22/tcp", "8443/tcp", "80/tcp"], record="8443/tcp\n80/tcp\n", profile=None)
check(C7R, r[:3] == (["22/tcp", "80/tcp", "swg-panel"], "8443,9443/tcp", "80/tcp\n"), r)
r = follow("8443,5432", ["swg-panel"])
check(C7L, r[:2] == (["swg-panel"], "8443/tcp") and r[3].startswith("REJECT") and "5432" in r[3], r)
r = follow("443,8443", ["swg-panel"], profile="443/tcp"), follow("443,8443", ["22/tcp"], profile="443/tcp", record="22/tcp\n")
check(C7K, r[0][:2] == (["swg-panel"], "443,8443/tcp") and r[1][3].startswith("REJECT"), r)
bad = [x for x in ("8443/udp", "0", "70000", "8443;id", "", "any") if not follow(x, ["swg-panel"])[3].startswith("REJECT") or CALLS]
r = follow("9443", ["swg-panel"], path=NOUFW)
check(C7B, not bad and r[1] == "8443/tcp" and not CALLS, (bad, r, CALLS))
r = follow("8443", ["22/tcp"], profile=None, svc="sub", how=("open",)), follow("9443", ["swg-panel-sub", "swg-panel"], listens=(), svc="sub"), follow("none", ["swg-panel-sub", "swg-panel"], svc="sub")
check(C7S, [x[:2] for x in r] == [(["22/tcp", "swg-panel-sub"], "8443/tcp"), (["swg-panel", "swg-panel-sub"], "9443/tcp"), (["swg-panel"], None)], r)
r = follow("9443", ["22/tcp"], profile=None, svc="sub"), follow("9443", ["22/tcp"], profile=None, how=("open",)), follow("5432", [], profile=None, svc="sub", how=("open",)), \
    follow("9443", ["8443/tcp"], profile=None, svc="sub", record="8443/tcp\n")
check(C7SN, [x[:2] for x in r] == [(["22/tcp"], None), (["22/tcp"], None), ([], None), (["8443/tcp"], None)] and r[1][3].startswith("REJECT") and r[2][3].startswith("REJECT"), r)
with socket.socket() as s, socket.socket() as c:
    s.bind(("127.0.0.1", 0)); s.listen(); c.connect(s.getsockname())
    N.run = lambda argv, **k: (0, "%d\n" % os.getpid())
    got = N._unit_listens("x.service", s.getsockname()[1]), N._unit_listens("x.service", c.getsockname()[1])
    N.run = lambda argv, **k: (0, "%d\n" % os.getppid())
    other = N._unit_listens("x.service", s.getsockname()[1]) or N._unit_listens("x.service", s.getsockname()[1], free=True)
    with socket.socket() as f:
        f.bind(("127.0.0.1", 0)); nobody = f.getsockname()[1]
    got += (N._unit_listens("x.service", nobody, free=True), N._unit_listens("x.service", nobody))
    N.run = lambda argv, **k: (0, "0\n")
    check(C7P, got == (True, False, True, False) and not other and not N._unit_listens("x.service", s.getsockname()[1]), (got, other))
    N.run = fake_run

# ── [5] uninstall ────────────────────────────────────────────────────────────────────────────────────────────────────
print("\n[5] uninstall.sh ufw_forget_named / ufw_forget, as shipped")
UN_RUN = next((l for l in SRC["UNINST"].splitlines() if l.startswith("run(){")), 'run(){ "$@"; }')
NAMED = lift(SRC["UNINST"], "ufw_forget_named")
FORGET = lift(SRC["UNINST"], "ufw_forget")
check("[0] ufw_forget_named and ufw_forget lift out of uninstall.sh", NAMED.startswith("ufw_forget_named(){") and FORGET.startswith("ufw_forget(){"))


def uninstall(added, dry=False, body="ufw_forget_named", record=None, delfail=False, path=None):
    state = os.path.join(SB, "ufw-state")
    open(state, "w").write(added.replace("\\n", "\n") + ("\n" if added else ""))
    shutil.rmtree(APPS, ignore_errors=True)
    os.makedirs(APPS)
    for name, port in (("swg-panel", "2087/tcp"), ("swg-panel-sub", "8444/tcp"), ("swg-panel-acme", "80/tcp"), ("swg-panel-web", "443/tcp")):
        open(os.path.join(APPS, name), "w").write("[%s]\ntitle=x\ndescription=x (swg-panel)\nports=%s\n" % (name, port))
    rec = os.path.join(SB, "ufw-added")
    if record is not None:
        open(rec, "w").write(record)
    open(SEQ, "w").close()
    script = "\n".join(["DRYRUN=%s" % ("true" if dry else "false"), UN_RUN, 'info(){ echo "INFO $*"; }', 'warn(){ echo "WARN $*"; }',
                        'UFW_APPS_DIR="%s"' % APPS, NAMED, FORGET, body.replace("RECORD", rec)])
    r = subprocess.run([BASH, "-c", script], env=dict(os.environ, U_SEQ=SEQ, U_STATE=state, U_DELFAIL="1" if delfail else "",
                                                     PATH=path or (BIN + os.pathsep + os.environ.get("PATH", ""))),
                       capture_output=True, text=True, timeout=60)
    calls = [c for c in open(SEQ).read().splitlines() if c]
    return calls, sorted(os.listdir(APPS)), r.stdout, (open(rec).read() if os.path.exists(rec) else None)


ALL = "ufw allow 22/tcp\\nufw allow 80/tcp\\nufw allow swg-panel\\nufw allow swg-panel-sub\\nufw allow swg-panel-acme\\nufw allow swg-panel-web"
calls, left, out, _ = uninstall(ALL)
named = sorted(c for c in calls if c.startswith("ufw delete"))
calls2, left2, out2, _ = uninstall("ufw allow 22/tcp\\nufw allow 80/tcp\\nufw allow swg-panel-acme")
calls3, left3, out3, _ = uninstall("ufw allow 22/tcp\\nufw allow from 173.245.48.0/20 to any app swg-panel-web")
calls4, left4, out4, _ = uninstall("ufw allow 22/tcp\\nufw allow from 173.245.48.0/20 to any app swg-panel-web comment 'cf only'")
check(C5, named == ["ufw delete allow swg-panel", "ufw delete allow swg-panel-acme", "ufw delete allow swg-panel-sub", "ufw delete allow swg-panel-web"]
      and calls2 == ["ufw delete allow swg-panel-acme"] and calls3 == [] and calls4 == [], (calls, calls2, calls3, calls4))
check(C5N, left3 == [] and "swg-panel-web" not in out3 and left4 == [] and "swg-panel-web" not in out4, (left3, out3, left4, out4))
check(C5H, "INFO   removed swg's ufw rule swg-panel-acme (80/tcp)" in out
      and "INFO     if another program here serves :80, it needs a rule of its own: ufw allow 80/tcp" in out
      and "INFO     if another program here serves :443, it needs a rule of its own: ufw allow 443/tcp" in out
      and "INFO   removed swg's ufw rule swg-panel (2087/tcp)" in out and ":2087, it needs" not in out
      and "INFO   removed swg's ufw rule swg-panel-sub (8444/tcp)" in out and ":8444, it needs" not in out, out)
check(C5F, left == [] and left2 == [], (left, left2))
calls, left, out, _ = uninstall(ALL, dry=True)
check(C5D, calls == [] and len(left) == 4 and "removed swg's ufw rule swg-panel-acme (80/tcp)" in out and "[dry]" in out, (calls, left, out))
calls, left, out, _ = uninstall(ALL, path=NOUFW)
check(C5G, calls == [] and left == [], (calls, left, out))
calls, left, out, _ = uninstall(ALL, delfail=True)
check(C5W, "WARN   could not remove swg's ufw rule swg-panel-acme — its profile stays for: ufw delete allow swg-panel-acme" in out
      and left == ["swg-panel", "swg-panel-acme", "swg-panel-sub", "swg-panel-web"], (left, out))
calls, left, out, rec = uninstall("", body='ufw_forget "RECORD"', record="2087/tcp\n80/tcp\n")
check(C5L, sorted(calls) == ["ufw delete allow 2087/tcp", "ufw delete allow 80/tcp"] and rec is None, (calls, rec))
LEFT = lift(SRC["UNINST"], "rm_leftovers")
g = LEFT.find("  if ! docker_running swg-panel; then\n")
f = LEFT.find("\n  fi\n", g)
check(C5LV, g > 0 and g < LEFT.find("    ufw_forget_named", g) < f, LEFT[g:f + 6])
HAS = next((l for l in SRC["UNINST"].split("\n_has_leftovers(){")[1:2]), "")
HAS = "_has_leftovers(){" + HAS.split("; }\n")[0] + "; }\n" if HAS else ""
HAS = re.sub(r"(?<= )/(etc|opt|var|usr)/", lambda m: SB + "/host/" + m.group(1) + "/", HAS)   # this box's own files never count
rcs = {}
for name, files in (("empty", []), ("swg-panel-acme", ["swg-panel-acme"])):
    shutil.rmtree(APPS, ignore_errors=True); os.makedirs(APPS)
    for f in files:
        open(os.path.join(APPS, f), "w").write("x")
    r = subprocess.run([BASH, "-c", "\n".join(['SD=/nonexistent; WDTT_DIR=/nonexistent; CSQTT_DIR=/nonexistent; UFW_APPS_DIR="%s"' % APPS,
                        "id(){ return 1; }; getent(){ return 2; }; _fork_orphans(){ :; }", HAS, "_has_leftovers"])],
                       capture_output=True, text=True, timeout=30)
    rcs[name] = r.returncode
check(C5LC, bool(HAS) and not re.search(r" /(etc|opt|var|usr)/", HAS) and rcs == {"empty": 1, "swg-panel-acme": 0}, (rcs, HAS[:300]))
RM = lift(SRC["UNINST"], "rm_panel")
i, j = RM.find("  ufw_forget_named"), RM.find("  ufw_forget /etc/swg-panel/ufw-added")
check(C5O, 0 < i < j, (i, j))

print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d\n  " % len(FAILS) + "\n  ".join(FAILS)))
sys.exit(1 if FAILS else 0)
