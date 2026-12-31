#!/usr/bin/env bash
# bootstrap.sh — fetch swg-panel from GitHub and run the right installer.
#
#   sudo bash -c "$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/main/bootstrap.sh)"
#       → interactive: pick installation method (bare-metal/docker) + role (master/host/node).
#   sudo bash -c "$(curl …)" -- -key NODE_KEY -host https://PANEL   → add a node (a key implies node; asks method).
#   sudo bash -c "$(curl …)" -- docker host                         → explicit method + role (skips the prompts).
#   sudo bash -c "$(curl …)" -- update                              → update an install in place.
#   sudo bash -c "$(curl …)" -- uninstall                           → guided removal.
#   sudo bash -c "$(curl …)" -- panel-address https://NEW [--pin <sha256>]  → this box's node syncs to its panel at a new
#                                                                     address (the panel was restored on another server).
#   (Not `curl … | sudo bash -s …`: sudo-rs, Ubuntu 26.04's sudo, runs a piped script in the background of the terminal,
#   and its first question freezes it — see _swg_tty_fg below. Already root: drop the `sudo`.)
#
# Method (bare-metal | docker) × Role (master | host | node) — each is asked only if not already
# given. A bare role word (host/master/node) means bare-metal; prefix `docker` for the docker path.
#
#   -key|-token <tok>   node enrollment token   (-> NODE_TOKEN; implies role=node)
#   -host|-url  <url>   panel URL (https://…)    (-> PANEL_URL)
#   -name       <name>  node name               (-> NODE_NAME)
#   -endpoint   <ip>    public endpoint IP       (-> ENDPOINT_IP)
#   -method <bare-metal|docker>   -role <master|host|node>
#   convert|keep|abort  (or -on-conflict <…>, env SWG_ON_CONFLICT) — the answer when the box already holds the
#                       OTHER method's install: convert it, keep + re-install it as it is, or stop. Unattended runs.
#
# Override the source with SWG_REPO / SWG_REF (branch or tag). Other flags (-x, with their values) are passed through
# to the installer; a word this script does not know is refused before anything runs.

# ⚠️ THE WHOLE SCRIPT IS ONE BRACE GROUP, closed on the last line. bash parses a group completely before it runs any of
# it, so a download cut off mid-way — `bash -c "$(curl …)"` or `curl … | bash`, either way — is a syntax error that runs
# NOTHING, instead of the first half of an installer.
{
set -euo pipefail
umask 022   # never under the caller's mask — see install-host.sh's note at this line (1.8.12 item 27)
# ⚠️ ONLY THE TERMINAL'S FOREGROUND CAN READ IT. Under `curl … | sudo bash`, sudo-rs (Ubuntu 26.04's sudo) runs the
# script in the BACKGROUND of its own terminal: /dev/tty still opens, and the first read STOPS the process (SIGTTIN) with
# nothing on screen — the installer "hung at the TLS question" (client report 2026-10-06; sudo-rs issue #1263). So every
# question reads SWG_TTY: /dev/tty while this process group is the terminal's foreground, /dev/null otherwise (an EOF,
# which each question already answers with its no-terminal default) — no terminal at all, or the background under sudo-rs.
# ⚠️ NOT UNDER CLASSIC SUDO. It backgrounds the script the same way (≥ 1.9.13 with use_pty: Ubuntu 24.04, Debian 12/13) but
# brings it to the foreground at that first read, so `curl … | sudo bash` asked its questions there, as in 1.8.8 — taking
# every background start as unreadable took them all away (1.8.9 qualification IN-2). Which sudo it is: the first sudo up
# the chain, by its binary's path (sudo-rs, cargo), else by its --version. No sudo above (a job the operator put in the
# background): the terminal, as ever. /proc/<pid>/stat after the command name: state ppid pgrp session tty_nr tpgid.
# Without /proc: as before.
_swg_tty_fg(){ local s f p e i IFS=' '; { read -r s </proc/$$/stat; } 2>/dev/null || return 0; read -ra f <<< "${s##*) }"
  [ "${f[2]:-}" = "${f[5]:-}" ] && return 0; [ "${f[5]:-0}" -gt 0 ] 2>/dev/null || return 1
  for i in 1 2 3 4; do p="${f[1]:-0}"; [ "$p" -gt 1 ] 2>/dev/null || return 0; e="$(readlink "/proc/$p/exe" 2>/dev/null)" || e=""
    case "${e##*/}" in sudo*) case "$e" in *sudo-rs*|*cargo*) return 1;; esac
      case "$("$e" --version 2>/dev/null)" in sudo-rs*) return 1;; esac; return 0;; esac
    { read -r s <"/proc/$p/stat"; } 2>/dev/null || return 0; read -ra f <<< "${s##*) }"; done; return 0; }
SWG_TTY=/dev/tty; _swg_tty_fg || SWG_TTY=/dev/null
swg_tty_ok(){ [ "$SWG_TTY" = /dev/tty ] && { : </dev/tty; } 2>/dev/null; }
# ⚠️ `bash -c "$(curl …)" uninstall` — WITHOUT the `--` — hands bash `uninstall` as the script's NAME ($0), not as an
# argument, and the run went on with none: a full install on a box the operator was trying to remove (client report
# 2026-11-07, `--uninstall` the same way). Under `bash -c` a name that is not a placeholder (`--`, `-`, `_`), a shell or
# a script name is an argument that lost its way, so it is taken as the first one — and checked there like every other
# word, so a mistyped `uninstal` without the `--` is refused too, not dropped into an install. A script run as a file, or piped in, has no BASH_EXECUTION_STRING; the update launchers all run
# the file (swg-noded's UPDATE_CMD_TMPL, the swg-update wrapper) or pass `--`.
_SWG_ARG0=""
if [ -n "${BASH_EXECUTION_STRING:-}" ]; then
  case "$0" in
    ""|--|-|_|bash|sh|-bash|-sh|*/bash|*/sh|*.sh) ;;
    *) _SWG_ARG0="$0"; set -- "$0" "$@";;
  esac
fi
SWG_ARGS=("$@")   # as given — the command the warning below hands back is built from them
# Survive being launched from a directory that no longer exists — common right after an uninstall
# removed it (the shell stays "in" the deleted dir, getcwd() fails, and git/curl refuse to run).
# Step into a guaranteed-present directory before doing anything.
cd / 2>/dev/null || cd "${TMPDIR:-/tmp}" 2>/dev/null || true
REPO="${SWG_REPO:-https://github.com/SanityProtocol/swg-panel}"
# Which ref to install. SWG_REF wins; otherwise INFER IT FROM THE URL WE WERE FETCHED FROM.
# Without the inference, `SWG_BOOTSTRAP_URL=.../dev/bootstrap.sh | bash` fetched the dev bootstrap and
# then installed `main` from it — a panel tracking a pre-release branch SILENTLY DOWNGRADED itself on
# every one-click update, and the version it landed on was the one it had just been told not to use.
# The URL is the only thing that knows; nothing else on the box records the branch.
_ref_from_url(){   # https://raw.githubusercontent.com/<owner>/<repo>/<ref>/bootstrap.sh  → <ref>
  printf '%s' "${1:-}" | sed -nE \
    -e 's#^https?://raw\.githubusercontent\.com/[^/]+/[^/]+/([^/]+)/.*#\1#p' \
    -e 's#^https?://[^/]+/[^/]+/[^/]+/raw/([^/]+)/.*#\1#p' | sed -n 1p
}
REF="${SWG_REF:-}"
[ -z "$REF" ] && REF="$(_ref_from_url "${SWG_BOOTSTRAP_URL:-}")"
REF="${REF:-main}"
# ⚠️ EXPORTED, so the scripts this dispatches to know which ref the box is being installed from. Nothing on
# the box records it otherwise, and the one-click update wrapper they write has to keep pointing at it —
# without this, a box installed from a branch reverts to `main` the first time anyone presses Update.
export SWG_REF="$REF"

if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then BOLD=$'\033[1m'; RESET=$'\033[0m'; C_BLUE=$'\033[38;5;39m'; C_BL=$'\033[38;5;33m'; C_BROWN=$'\033[38;5;130m'; C_RED=$'\033[31m'; else BOLD=""; RESET=""; C_BLUE=""; C_BL=""; C_BROWN=""; C_RED=""; fi
b(){ printf '%s%s%s' "$BOLD" "$*" "$RESET"; }
col(){ local c="$1"; shift; printf '%s%s%s' "$c" "$*" "$RESET"; }
menu(){ printf '  %s\n      %s\n\n' "$1" "$2"; }
die(){  echo "${C_RED}✗ $*${RESET}" >&2; exit 1; }            # universal flags: :: blue, ! brown, ✗ red
# data-entry spacing: a prompt ends with _pnl (one trailing blank + mark); step() skips its leading blank while the
# mark is up; warn/info clear it. (bootstrap doesn't source lib/common.sh, so these live here.)
# (2>/dev/null BEFORE >/dev/tty: redirections apply left to right, and the other order printed a raw
# "/dev/tty: No such device or address" whenever there was no terminal — as it did under a given answer, round 5)
_SWG_NL=""; _pnl(){ printf '\n' 2>/dev/null >/dev/tty || echo; _SWG_NL=1; }; _nlguard(){ _SWG_NL=""; }
warn(){ _nlguard; echo "${C_BROWN}!${RESET} $*" >&2; }
info(){ _nlguard; echo "${C_BL}::${RESET} $*"; }
# panel_req <METHOD> <url> <verify:yes|no> <fingerprint> [<timeout-s>] — the token in $SWG_TOK (never the argv), a JSON
# body in $SWG_BODY. The one way a call carrying a node token leaves this box: the panel's certificate is checked on the
# connection the token then travels on — a pin → it must hash to it, verify=yes → CA verification; either failing sends
# NOTHING (exit 4). ⚠️ TWIN of lib/common.sh's panel_req (bootstrap is fetched and run before the repo exists, so it
# cannot source it) — see there; tests/panel_req_selftest.py holds the program text to one copy. It replaced a curl -k
# that sent a leftover identity's token to whatever answered at its old panel address (1.8.8 qualification, round 6).
panel_req(){ python3 - "$@" <<'PANELREQ'
import hashlib, http.client, math, os, re, signal, ssl, sys, urllib.parse
a = (sys.argv[1:] + [""] * 5)[:5]
meth, url, verify = a[0] or "GET", a[1], a[2] == "yes"
fp = a[3].strip().replace(":", "").lower()
if fp and not re.fullmatch(r"[0-9a-f]{64}", fp):      # a pin that is not a sha256 is never read as "no pin": fail closed
    print("the pin on record (%s…) is not a sha256 fingerprint — nothing was sent" % fp[:16])
    sys.exit(4)
try:
    tmo = max(1.0, float(a[4]))
except ValueError:
    tmo = 8.0
tok, body = os.environ.get("SWG_TOK", ""), os.environ.get("SWG_BODY", "")
u = urllib.parse.urlparse(url if "://" in url else "https://" + url)
sent, conn = False, None


def late(*_):
    raise TimeoutError("timed out")


signal.signal(signal.SIGALRM, late)
signal.alarm(int(math.ceil(tmo)))
try:
    host, port = u.hostname or "", u.port or (443 if u.scheme == "https" else 80)
    path = (u.path or "/") + ("?" + u.query if u.query else "")
    if u.scheme == "http":
        conn = http.client.HTTPConnection(host, port, timeout=tmo)
    elif u.scheme == "https":
        ctx = ssl.create_default_context() if (verify and not fp) else ssl._create_unverified_context()
        conn = http.client.HTTPSConnection(host, port, timeout=tmo, context=ctx)
    else:
        print("unsupported URL scheme %r" % u.scheme)
        sys.exit(1)
    try:
        conn.connect()                                   # the handshake, and a CA check, before a byte of the request
    except ssl.SSLCertVerificationError as e:
        print("the panel's certificate did not verify (%s) — nothing was sent" % (e.verify_message or e.reason or e))
        sys.exit(4)
    if fp and u.scheme == "https":
        got = hashlib.sha256(conn.sock.getpeercert(True) or b"").hexdigest()
        if got != fp:
            print("the panel presents a certificate other than the pinned one (sha256 %s…, pinned %s…) — nothing was sent"
                  % (got[:16], fp[:16]))
            sys.exit(4)
    hdr = {"Authorization": "Bearer " + tok, "User-Agent": "swg-noded"}
    if body:
        hdr["Content-Type"] = "application/json"
    sent = True
    conn.request(meth, path, body=body.encode() if body else None, headers=hdr)
    r = conn.getresponse()
    try:
        data = r.read()
    except http.client.IncompleteRead as e:
        data = e.partial
    if 200 <= r.status < 300:
        sys.stdout.write(data.decode("utf-8", "replace"))
        sys.exit(0)
    print("HTTP %d" % r.status)
    sys.exit(3)
except Exception as e:
    why = str(getattr(e, "reason", None) or getattr(e, "strerror", None) or e or type(e).__name__)
    print(why[:1].lower() + why[1:])
    sys.exit(2 if sent else 1)
finally:
    signal.alarm(0)
    if conn is not None:
        try:
            conn.close()
        except Exception:
            pass
PANELREQ
}
# ask_choice <prompt> <default> <var> "<opt…>" [how] — accepts a full option OR its first-letter shortcut;
# shows the default's letter as [x]; friendly re-prompt on bad input. [how] = how to answer it without a terminal,
# named in the refusal — only where the generic "pass it as a flag" would name a flag that does not exist.
ask_choice(){ local p="$1" d="$2" var="$3" opts="$4" how="${5:-}" v o rc sc pr i
  sc="${d:0:1}"
  # a preset answer is said under its menu, not taken in silence (the installers' "given — not asked" line)
  if [ -n "${!var:-}" ]; then for o in $opts; do [ "${!var}" = "$o" ] && { echo "  $p: $(b "$o")  (given — not asked)"; _pnl; return; }; done; fi
  pr="  $p${d:+ [$(col "$C_BLUE" "$sc")]}: "
  while :; do
    # read -p writes the prompt to stderr (lost if redirected) — print it to the tty ourselves. The redirect
    # itself FAILS when there is no controlling terminal (`ssh host 'cmd'` without -t, cron, CI), and under
    # set -e that killed the whole script right here: exit 1, not one word on stdout or stderr. Fall back to
    # stdout the way _pnl above already does, so the refusal below is what speaks instead.
    printf '%s' "$pr" 2>/dev/null >/dev/tty || printf '%s' "$pr"
    if read -r v 2>/dev/null <"${SWG_TTY:-/dev/tty}"; then rc=0; else rc=1; v=""; fi
    # REFUSE before the default is applied. This used to sit AFTER `v="${v:-$d}"`, where it could never fire:
    # $d is always a valid option, so the match loop returned the default and went home. A default that answers
    # itself is not a fallback but a decision — this is the prompt that picks bare-metal vs docker, master vs
    # node, and convert-vs-keep-vs-abort on a box that already has an install.
    [ "$rc" -ne 0 ] && die "no interactive input for '$p' — run this from a terminal (ssh -t), or ${how:-pass it as a flag (one of: $opts)}"
    v="${v:-$d}"
    case "$v" in ''|*[!0-9]*) :;; *) i=1; for o in $opts; do [ "$i" = "$v" ] && { v="$o"; break; }; i=$((i+1)); done;; esac   # [N] → the Nth option
    for o in $opts; do [ "$v" = "$o" ] || { [ -n "$v" ] && [ "$v" = "${o:0:1}" ]; } && { printf -v "$var" '%s' "$o"; _pnl; return; }; done
    if [ -n "$v" ]; then
      pr="  Can't understand \"$v\". $p${d:+ or press Enter to use the default [$(col "$C_BLUE" "$sc")]}: "
    else
      pr="  $p${d:+ [$(col "$C_BLUE" "$sc")]}: "
    fi
  done; }
ask_yn(){ local p="$1" d="$2" var="$3" v pr   # ask_yn <prompt> <y|n default> <var>  → sets var to yes/no
  pr="  $p ($([ "$d" = y ] && echo 'Y/n' || echo 'y/N')): "
  printf '%s' "$pr" 2>/dev/null >/dev/tty || printf '%s' "$pr"
  # Same contract as ask_choice: no terminal ⇒ refuse, never assume. `|| v="$d"` used to live here and was
  # DEAD CODE — the printf above died first — so simply making that printf non-fatal would have revived it and
  # answered Y to whatever came first. On a box with an interrupted convert that is "Resume the conversion
  # now" [Y/n], which exec's convert.sh: an unattended re-run would have resumed a conversion nobody asked to
  # resume. There is no flag for these, so the only honest remedy is a terminal.
  read -r v 2>/dev/null <"${SWG_TTY:-/dev/tty}" || die "no interactive input for '$p' — run this from a terminal (e.g. ssh -t), so it is not answered for you"
  v="${v:-$d}"
  case "$v" in [Yy]*) printf -v "$var" yes;; *) printf -v "$var" no;; esac; _pnl; }

PA_URL=""; PA_PIN=""   # panel-address: the new address, and the certificate's sha256 when no public CA vouches for it
ACTION=""; METHOD="${METHOD:-}"; ROLE="${ROLE:-}"; ROLE_EXPLICIT=no; HAVE_KEY=no
ON_CONFLICT="${SWG_ON_CONFLICT:-}"   # convert|keep|abort — the cross-method question's answer, for an unattended run
PASS=()
# ⚠️ A WORD THIS SCRIPT DOES NOT KNOW IS REFUSED, NOT PASSED ON. Every word went to the installer, which ignores what it
# does not read — so `-- uninstal`, or an `uninstall` that a phone's copy and paste had changed, ran a full install on
# the box the operator was removing (client report 2026-11-07). A word right after a flag is that flag's value
# (`-pass x`, `-domain x`): passed on as before. The switches below take none, so a word after one is a word.
_bs_words="update uninstall panel-address docker bare-metal master host node recovery convert keep abort"
# A ref other than main rides INSIDE the command string a message hands back: sudo resets the environment, so SWG_REF in
# front of it would be dropped, and the URL does not reach the script either — the dev bootstrap would run main's tree
# (see _ref_from_url). One copy, for the refusal below and the terminal warning further down.
_bs_refpre(){ if [ -n "${REF:-}" ] && [ "$REF" != main ]; then printf 'SWG_REF=%q; ' "$REF"; fi; }
_bs_unknown(){ local w="$1" k mean="" odd="" LC_ALL=C   # C: a byte past ASCII is not a letter
  local b="${w#-}"; b="${b#-}"; b="${b,,}"                # `--uninstal` and `Update` are near a command too
  local bs; bs="sudo bash -c \"$(_bs_refpre)\$(curl -fsSL https://raw.githubusercontent.com/SanityProtocol/swg-panel/${REF:-main}/bootstrap.sh)\""
  # Near (case-blind) is offered for the two commands this refusal exists for, update and uninstall, and no other: the
  # word itself, a start of it, or a word that starts with it — `Update`, `upd`, `uninstal`, `--uninstall-now`. A role
  # or method word is not guessed (a wrong one installs the wrong thing: host-node is master, host is panel-only), and a
  # word near both (`u`) names neither — the examples below are shown instead.
  if [ -n "$b" ]; then
    local near=""
    for k in update uninstall; do
      case "$k" in "$b"|"$b"?*) near="$near $k";; esac; case "$b" in "$k"?*) near="$near $k";; esac
    done
    set -- $near; [ $# = 1 ] && mean="$1"
  fi
  if [[ "$w" == *[![:alnum:]._-]* ]]; then
    odd="
    It holds a character that is not a plain letter: $(printf '%q' "$w"). A copied command can carry one you cannot see
    (a changed letter, a hidden space or a line break) — type the word by hand."
  fi
  # ⚠️ A command is named only when the word is near one. With none it fell back to `uninstall`, and `install` or
  # `upgrade` was handed the removal command to copy (qualification verify, F17); every line shown runs as printed.
  if [ -n "$mean" ]; then
    die "unknown command '$w' — nothing was done. Did you mean '$mean'?$odd
    $bs -- $mean"
  fi
  die "unknown command '$w' — nothing was done.$odd
    Commands: $_bs_words (and flags that start with -), after the -- . For example:
    $bs                  # install
    $bs -- update        # update in place
    $bs -- uninstall     # remove"; }
_bs_after_flag=no
while [ $# -gt 0 ]; do
  _bs_val="$_bs_after_flag"; _bs_after_flag=no
  case "$1" in
    update|uninstall)            ACTION="$1"; shift;;
    --update|--uninstall|-update|-uninstall) ACTION="${1##*-}"; shift;;   # the spelling people try first
    panel-address)               ACTION=panel-address; PA_URL="${2:-}"; shift 2 || shift;;
    -pin|--pin)                  PA_PIN="${2:-}"; shift 2 || shift;;
    recovery)                    ROLE=node; ROLE_EXPLICIT=yes; export SWG_RECOVER_MENU=1; shift;;   # open the leftover-identity menu directly (even on a box that still has a live node)
    docker)                      METHOD=docker; shift;;
    bare-metal|baremetal)        METHOD=baremetal; shift;;
    master|host|node)            ROLE="$1"; ROLE_EXPLICIT=yes; shift;;
    -key|--key|-token|--token)   export NODE_TOKEN="${2:-}"; HAVE_KEY=yes; shift 2 || shift;;
    -host|--host|-url|--url)     export PANEL_URL="${2:-}";  shift 2 || shift;;
    -name|--name)                export NODE_NAME="${2:-}";  shift 2 || shift;;
    -endpoint|--endpoint)        export ENDPOINT_IP="${2:-}"; shift 2 || shift;;
    -method|--method)            METHOD="${2:-}"; shift 2 || shift;;
    -role|--role)                ROLE="${2:-}"; ROLE_EXPLICIT=yes; shift 2 || shift;;
    # ⚠️ THE FLAG THE REFUSAL NAMES. With no terminal the convert/keep/abort question died with "pass it as a flag (one
    # of: convert keep abort)", and there was no such flag — the one question an unattended re-install on a box of the
    # other method cannot get past. A bare word, like the method and role words above.
    convert|keep|abort)          ON_CONFLICT="$1"; shift;;
    -on-conflict|--on-conflict)  ON_CONFLICT="${2:-}"; shift 2 || shift;;
    --)                          shift;;
    host-node)                   PASS+=("$1"); shift;;   # the Docker installer's older name for master — it reads it
    -y|--yes|--dry-run|-f|--force|--no-components|--node-only|--build) PASS+=("$1"); shift;;   # switches: no value
    -upda*|--upda*|-unin*|--unin*)   # `--uninstal`: no installer flag starts so, and passed on it would re-install
                                 [ "$_bs_val" = yes ] || _bs_unknown "$1"; PASS+=("$1"); shift;;   # …unless it is a value
    -*=*)                        PASS+=("$1"); shift;;   # `--x=v` carries its value: the word after it is a word
    -*)                          PASS+=("$1"); _bs_after_flag=yes; shift;;
    "")                          PASS+=("$1"); shift;;   # an empty argument (a script's unset variable): passed on, as ever
    *)                           [ "$_bs_val" = yes ] || _bs_unknown "$1"; PASS+=("$1"); shift;;
  esac
done
[ -n "${_SWG_ARG0:-}" ] && info "read '$_SWG_ARG0' as the first argument — bash took it as the script's name (the command has no \`--\` before it)"
[ "$METHOD" = bare-metal ] && METHOD=baremetal

[ "$(id -u)" = 0 ] || die "run with sudo (it installs users, units and certs)"

# ⚠️ THE TERMINAL CANNOT BE READ (see _swg_tty_fg above): say so before anything asks, with the command that can — the
# same arguments in the one form that works under sudo-rs and classic sudo alike (sudo's stdin is the terminal, not a pipe).
if [ "$SWG_TTY" = /dev/null ] && { : </dev/tty; } 2>/dev/null; then
  _bs_url="<this bootstrap.sh URL>"
  [ "$REPO" = https://github.com/SanityProtocol/swg-panel ] && _bs_url="https://raw.githubusercontent.com/SanityProtocol/swg-panel/${REF:-main}/bootstrap.sh"
  _bs_pre="$(_bs_refpre)"   # a ref other than main rides inside the string (_bs_refpre)
  _bs_cmd="sudo bash -c \"$_bs_pre\$(curl -fsSL $_bs_url)\" --"
  for _a in ${SWG_ARGS[@]+"${SWG_ARGS[@]}"}; do _bs_cmd+=" $(printf '%q' "$_a")"; done
  warn "this terminal cannot be read: the script runs in its background, which \`curl … | sudo bash\` does under sudo-rs (Ubuntu 26.04's sudo). Questions take their defaults, and one that has none stops the run. To answer them, run instead:"
  echo "    $_bs_cmd" >&2
  export SWG_TTY_WARNED=1
fi

# ── panel-address: this box's node syncs to its panel at a new address ──
# For a panel restored on another server: its nodes still call the old address, and nothing reaches in to tell them. The
# token stays the node's own, and nothing is written unless the panel at the new address knows it (whoami), over a
# connection checked by the pin or by the public CAs. Only then the daemon stops, the address is written where it is read
# (bare metal: config.json; Docker and NixOS: the learned files, which docker/node-entrypoint.sh reads ahead of the
# environment) and the daemon starts. Interfaces, peers and keys are not touched. Runs before the fetch: it needs no tree.
_pa_put(){ local f="$1/$2"; if [ -n "$3" ]; then ( umask 077; printf '%s\n' "$3" > "$f.tmp" ) && mv -f "$f.tmp" "$f"; else rm -f "$f"; fi; }
_pa_write(){   # _pa_write <state dir> — what _persist_panel_url and _persist_panel_auth of swg-noded write, less the token
  mkdir -p "$1" && _pa_put "$1" panel-url "$PA_URL" && _pa_put "$1" panel-verify "$_pa_verify" \
    && _pa_put "$1" panel-fp "$PA_PIN" && rm -f "$1/panel-url-cand"; }
_pa_exits(){   # _pa_exits <state dir> — "?exits=<id>:<device>:<provider>,…": the tunnels made on this node, never a key. The panel
  local f d p o=""   # lists one its backup does not know: a node older than 1.8.14 reports none after a start, and removes an unlisted one
  for f in "$1"/exits/[0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f][0-9a-f].json; do
    [ -f "$f" ] || continue
    d="$(grep -oE '"device": *"[A-Za-z0-9_.-]+"' "$f" | sed -n '1s/.*"\(.*\)"$/\1/p')"; p="$(grep -oE '"provider": *"[a-z0-9-]+"' "$f" | sed -n '1s/.*"\(.*\)"$/\1/p')"
    f="${f##*/}"; [ -z "$d" ] || o="$o,${f%.json}:$d:${p:-warp}"
  done
  [ -z "$o" ] || printf '?exits=%s' "${o#,}"; }
_pa_stored(){   # _pa_stored <state dir> — the certificate pin this node goes by now, or nothing
  local p; p="$(head -n1 "$1/panel-fp" 2>/dev/null | tr -d '[:space:]' || true)"
  [ -n "$p" ] || [ "$1" != "$_pa_state" ] || p="$(python3 -c 'import json,sys;print((json.load(open(sys.argv[1])).get("panel") or {}).get("fingerprint") or "")' "$_pa_cfg" 2>/dev/null || true)"
  ! [[ "$p" =~ ^[0-9a-f]{64}$ ]] || printf '%s' "$p"; }
_pa_ask(){   # _pa_ask <token> <state dir> — the new panel knows this node, or the run ends here
  local out="" rc=4 x o r n=0 c; x=""
  case " ${PASS[*]-} " in *" --dry-run "*) ;; *) x="$(_pa_exits "$2")";; esac   # the panel records them
  # after the certificate it was told: a proxy in front of the panel shows one of its own, a public one or the one this node trusts already
  for c in "$_pa_verify:$PA_PIN" yes: "no:$(_pa_stored "$2")"; do
    n=$((n + 1)); [ "$n" = 1 ] || [ "$c" != no: ] || continue
    r=0; o="$(SWG_TOK="$1" panel_req GET "$PA_URL/api/node/whoami$x" "${c%%:*}" "${c#*:}" 15)" || r=$?
    [ "$n" != 1 ] && [ "$r" = 4 ] || { rc=$r; out="$o"; }
    [ "$r" = 4 ] || { _pa_verify="${c%%:*}"; PA_PIN="${c#*:}"; break; }
  done
  case "$rc" in
    0) case "$out" in *'"ok": true'*|*'"ok":true'*) return 0;; esac; die "$PA_URL answered, but not as a swg panel. Nothing was changed.";;
    3) case "$out" in *401*|*403*) die "the panel at $PA_URL does not know this server. Restore the backup there first. If the server was added after that backup, add it on the panel's Nodes page and run the command it shows. Nothing was changed.";; esac
       die "$PA_URL answered $out. Is it the panel's address, with its port and path? Nothing was changed.";;
    4) die "$out. Copy the whole command from the panel's Backup page, with --pin if it has one. Nothing was changed.";;
    *) die "no panel answers at $PA_URL ($out). Nothing was changed.";;
  esac; }
if [ "$ACTION" = panel-address ]; then
  PA_URL="${PA_URL%/}"; PA_PIN="$(printf '%s' "$PA_PIN" | tr -d ':[:space:]' | tr '[:upper:]' '[:lower:]')"
  [[ "$PA_URL" =~ ^https?://[A-Za-z0-9._-]+(:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$ || "$PA_URL" =~ ^https?://\[[0-9A-Fa-f:]+\](:[0-9]{1,5})?(/[A-Za-z0-9._~/-]*)?$ ]] \
    || die "panel-address needs the panel's address, for example: panel-address https://panel.example.org:8443 — nothing was changed."
  [ -z "$PA_PIN" ] || [[ "$PA_PIN" =~ ^[0-9a-f]{64}$ ]] || die "--pin is not a whole sha256 (64 characters). Copy the whole command from the panel's Backup page. Nothing was changed."
  _pa_verify=yes; [ -z "$PA_PIN" ] || _pa_verify=no
  case "$PA_URL" in http://*) _pa_verify=no; PA_PIN=""; warn "$PA_URL is http:// — this node's key travels in clear.";; esac
  if [ -e /etc/NIXOS ] || grep -qsE '^ID="?nixos"?[[:space:]]*$' /etc/os-release; then
    echo "NixOS: set these lines in configuration.nix:"
    echo "    services.swg-node.panelUrl = \"$PA_URL\";"
    echo "    services.swg-node.verifyPanelTls = $([ "$_pa_verify" = yes ] && echo true || echo false);"
    echo "    services.swg-node.panelTlsFingerprint = \"$PA_PIN\";"
    echo "then run (the first removes what the node learned about the old address, which outranks these lines):"
    echo "    sudo rm -f /var/lib/swg-noded/panel-{url,fp,verify,url-cand}"
    echo "    sudo nixos-rebuild switch"
    exit 0
  fi
  _pa_cfg="${SWG_AGENT_CONFIG:-/etc/swg-agent/config.json}"; _pa_ddir=""; _pa_state="${SWG_NODED_STATE:-/var/lib/swg-noded}"
  _pa_btok=""; _pa_dtok=""
  if [ -f "$_pa_cfg" ]; then
    command -v python3 >/dev/null 2>&1 || die "python3 is not on this box, and the node needs it. Nothing was changed."
    _pa_btok="$(python3 -c 'import json,sys;print((json.load(open(sys.argv[1])).get("panel") or {}).get("token") or "")' "$_pa_cfg")" || die "$_pa_cfg does not read. Nothing was changed."
  fi
  if command -v docker >/dev/null 2>&1 && docker inspect swg-node >/dev/null 2>&1; then
    # where its state is on this box: the install folder is the owner's choice
    _pa_ddir="$(docker inspect swg-node --format '{{range .Mounts}}{{if eq .Destination "/var/lib/swg-noded"}}{{.Source}}{{end}}{{end}}' | sed -n 1p)"
    { [ -n "$_pa_ddir" ] && [ -d "$_pa_ddir" ]; } || die "the container swg-node keeps nothing on this box, so an address written for it would be lost. Nothing was changed."
    _pa_dtok="$(head -n1 "$_pa_ddir/panel-token" 2>/dev/null | tr -d '[:space:]' || true)"
    [ -n "$_pa_dtok" ] || _pa_dtok="$(docker inspect swg-node --format '{{range .Config.Env}}{{println .}}{{end}}' | sed -n 's/^NODE_TOKEN=//p' | sed -n 1p)"
    # a Docker box may have no python3 of its own; the node's image has
    command -v python3 >/dev/null 2>&1 || { docker start swg-node >/dev/null 2>&1 || die "the container swg-node does not start, and this command needs its python3. Nothing was changed."
      python3(){ docker exec -i -e SWG_TOK -e SWG_BODY swg-node python3 "$@"; }; }
  fi
  [ -n "$_pa_btok$_pa_dtok" ] || die "there is no swg node on this box. Run the command on each server that carries connections. Nothing was changed."
  if [ -n "$_pa_btok" ]; then _pa_ask "$_pa_btok" "$_pa_state"; fi       # every node on the box is known there before the first one changes
  if [ -n "$_pa_dtok" ]; then _pa_ask "$_pa_dtok" "$_pa_ddir"; fi
  case " ${PASS[*]-} " in *" --dry-run "*) info "the panel at $PA_URL knows this server. A dry run: nothing was changed."; exit 0;; esac
  _pa_bad=""
  if [ -n "$_pa_btok" ]; then
    systemctl stop swg-noded 2>/dev/null || true            # first: it writes this file too
    python3 - "$_pa_cfg" "$PA_URL" "$_pa_verify" "$PA_PIN" <<'PACFG' && _pa_write "$_pa_state" || _pa_bad=1
import json, os, sys
path, url, verify, fp = sys.argv[1:5]
with open(path) as f:
    cfg = json.load(f)
p = cfg.setdefault("panel", {})
p["url"], p["verify"] = url, verify == "yes"
p.pop("fingerprint", None)
if fp:
    p["fingerprint"] = fp
st = os.stat(path)
fd = os.open(path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w") as f:
    os.fchown(f.fileno(), st.st_uid, st.st_gid)
    os.fchmod(f.fileno(), st.st_mode & 0o770)
    json.dump(cfg, f, indent=2)
os.replace(path + ".tmp", path)
PACFG
    systemctl start swg-noded || _pa_bad=1
  fi
  if [ -n "$_pa_dtok" ]; then
    docker stop swg-node >/dev/null 2>&1 || true
    _pa_write "$_pa_ddir" || _pa_bad=1
    docker start swg-node >/dev/null || _pa_bad=1
  fi
  [ -z "$_pa_bad" ] || die "the new address could not be written or the node did not start. Is the disk full? Run the same command again."
  info "this server now syncs to $PA_URL. The panel shows it in a few seconds."
  exit 0
fi

# ── refuse on a declaratively managed host, BEFORE the fetch ──
# The installers this dispatches to carry the real guard (refuse_on_declarative_host, lib/common.sh)
# and would refuse anyway — but only after this script has downloaded the repo, walked the operator
# through the method/role prompts, and on one recovery path created /opt/swg-panel-docker. On NixOS
# that whole sequence looks like it is working. Refuse at the front door instead.
#
# Deliberately a second, SMALLER copy of the detection rather than a shared one: bootstrap.sh is
# fetched and run on its own, before the repo exists, which is the same reason it redefines
# warn/info/panel_req above. lib/common.sh is the authority; keep this in step with it by intent.
if [ -e /etc/NIXOS ] || grep -qsE '^ID="?nixos"?[[:space:]]*$' /etc/os-release; then
  die "NixOS detected — bootstrap.sh must not run here.
    It writes into /opt and /etc/systemd/system, which nixos-rebuild neither manages nor sees, so it
    would appear to work and leave an install you cannot update or remove.
    Import the module from this repo and declare it instead — the panel's Nodes screen prints the
    whole services.swg-node block beside the enrolment token. See nix/README.md; nix/adopt.sh moves
    an install that is already on this box, identity intact."
fi

# ── an update runs OUTSIDE swg-noded's sandbox ──
# ⚠️ A 1.8.8 swg-noded starts the panel's update with `systemd-run --scope`: another cgroup, but still swg-noded's mount
# namespace — ProtectSystem=true leaves /usr read-only (swg-logs, the AmneziaWG source patch, apt's package follow: EROFS,
# dpkg left half-installed) and PrivateTmp's /tmp goes away when the update restarts swg-noded (mktemp fails) — and the
# run still said "Update complete" (1.8.9 qualification IN-13). This build's swg-noded starts it as a service, but on the
# day a box updates FROM 1.8.8 the launcher is the old one, and the first new thing it runs is this script. So an update
# that finds itself in such a sandbox runs this script again — same arguments, same environment — as a transient service
# PID 1 starts (the host's namespaces), and exits with its code; its output goes where this run's goes (--pipe), so the
# old launcher's verdict and output tail stay true. Once (SWG_UPDATE_HOP). A namespace that only routes the journal
# (swg-update.service's LogNamespace=) is no sandbox: /usr writable, the host's /tmp. No systemd-run: said, and on in place.
_swg_sandboxed(){ local s p
  s="$(readlink /proc/self/ns/mnt 2>/dev/null)" && p="$(readlink /proc/1/ns/mnt 2>/dev/null)" && [ -n "$p" ] && [ "$s" != "$p" ] || return 1
  [ -w /usr ] || return 0
  [ "$(stat -Lc %d:%i /tmp 2>/dev/null)" != "$(stat -Lc %d:%i /proc/1/root/tmp 2>/dev/null)" ]; }
if [ "$ACTION" = update ] && [ -z "${SWG_UPDATE_HOP:-}" ] && _swg_sandboxed; then
  _src=""; case "$0" in /*) if [ -f "$0" ]; then _src=file; fi;; esac   # `bash <file>` (1.8.8's launcher), or `bash -c <text>`
  if [ -z "$_src" ] && [ -n "${BASH_EXECUTION_STRING:-}" ]; then _src=text; fi
  if [ -n "$_src" ] && [ -d /run/systemd/system ] && command -v systemd-run >/dev/null 2>&1 \
     && _hop="$(mktemp -d /run/swg-update-hop.XXXXXX)"; then
    umask 077
    if [ "$_src" = file ]; then cp "$0" "$_hop/bootstrap.sh"; else printf '%s\n' "$BASH_EXECUTION_STRING" > "$_hop/bootstrap.sh"; fi
    # the service starts with PID 1's environment: this run's (the panel's turn mirror, a proxy, SWG_REF) fills in what it
    # lacks — from a file only root reads, not --setenv: a unit's environment is readable by every local user over D-Bus
    { for _k in $(compgen -e); do
        case "$_k" in INVOCATION_ID|JOURNAL_STREAM|NOTIFY_SOCKET|SYSTEMD_EXEC_PID|PWD|OLDPWD|SHLVL|_) continue;; esac
        if [ -n "${!_k+x}" ]; then printf '[ -n "${%s+x}" ] || export %s=%q\n' "$_k" "$_k" "${!_k}"; fi
      done
      printf 'export SWG_UPDATE_HOP=1\nbash %q' "$_hop/bootstrap.sh"; printf ' %q' ${SWG_ARGS[@]+"${SWG_ARGS[@]}"}
      printf '\nrc=$?; rm -rf %q; exit "$rc"\n' "$_hop"; } > "$_hop/run"
    info "this update runs inside swg-noded's sandbox (/usr read-only, a private /tmp) — running it again as a service, outside it"
    _rc=0
    systemd-run --unit swg-self-update --collect --wait --pipe --quiet \
      --description "swg self-update (run again outside swg-noded's sandbox)" bash "$_hop/run" || _rc=$?
    rm -rf "$_hop"
    exit "$_rc"
  fi
  warn "this update runs inside a service's sandbox (/usr read-only or a private /tmp) and cannot be run again outside it here — going on in place"
fi

# ── fetch the repo ──
need(){ command -v "$1" >/dev/null 2>&1; }
# ⚠️ THIS TRAP NEVER FIRED. Every dispatch below used `exec`, which REPLACES this process, and traps
# do not survive that — so each run abandoned its ~17 MB checkout in /tmp permanently (one box that
# had been installed and converted a few dozen times was holding 89 of them, 1.5 GB). `run_script`
# calls the installer as a CHILD and exits with its status: identical contract to whoever invoked
# us, except the trap now gets to run.
# ⚠️ A DRY RUN IS THE ONE THING NOT TO SWEEP. install-host.sh renders its preview into `$(pwd)/dryrun`,
# which is INSIDE this checkout — deleting it would throw away exactly what the user asked to see.
# Keep the tree in that case, and say where it is rather than leaving them to guess.
_keep_tmp=0
_cleanup_tmp(){
  # ⚠️ ONLY IF THERE IS ACTUALLY A PREVIEW. `_keep_tmp` is set from the FLAG, so a script that refuses
  # `--dry-run` (convert.sh has no dry run and now says so) still ended the run with "dry-run preview kept
  # at …" pointing at a directory nothing wrote. Naming a preview that does not exist is worse than saying
  # nothing: it reads as confirmation that the rehearsal happened.
  if [ "$_keep_tmp" = 1 ] && [ -d "${TMP:-}/swg-panel/dryrun" ]; then
    printf '\n  dry-run preview kept at %s\n  remove it with: rm -rf %s\n' "$TMP/swg-panel/dryrun" "$TMP"
  elif [ -n "${TMP:-}" ]; then
    rm -rf "$TMP"
  fi
  return 0
}
run_script(){   # run_script <script> [args…] — dispatch as a child, so the EXIT trap can clean up
  local _s="$1"; shift
  local _a
  for _a in "$@"; do if [ "$_a" = --dry-run ]; then _keep_tmp=1; fi; done
  local _rc=0
  bash "./$_s" "$@" || _rc=$?    # `|| _rc=$?` because set -e would otherwise exit before we do
  [ "$_rc" = 0 ] && [ -n "${_RS_DONE_NOTE:-}" ] && { echo; info "$_RS_DONE_NOTE"; }   # said only once the child succeeded
  exit $_rc
}
TMP="$(mktemp -d)"; trap '_cleanup_tmp' EXIT
info "fetching $REPO @ $REF"
# ⚠️ GIT MUST NOT ASK FOR A PASSWORD, AND MUST NOT BE THE ONLY WAY IN. `git clone` answers a repo it
# cannot read with an interactive "Username for 'https://github.com':", and it reads /dev/tty directly —
# so it prompts even here, piped from curl, and the install simply stops at a login it does not need
# (this repo is public). Seen in the field on a box whose github.com was unreachable while
# raw.githubusercontent.com — which had served THIS script seconds earlier — was fine.
#
# Two changes, both small. GIT_TERMINAL_PROMPT=0 makes that case FAIL instead of hang. And the tarball
# is now a fallback for git FAILING, not merely for git being ABSENT: the old shape reached it only
# when git was missing, which is the one situation that box was not in. Nothing downstream reads .git
# and there is no .gitattributes, so the archive is the same tree by another road.
#
# ⚠️ AND THE COMMONEST CAUSE IS NOT AN UNREACHABLE GITHUB — IT IS HTTP/2. On Ubuntu 22.04 (git 2.34 +
# libcurl3-gnutls 7.81 + nghttp2 1.43) GitHub answers git's smart-HTTP POST /git-upload-pack with
# `HTTP/2 401 … www-authenticate: Basic`, on a PUBLIC repo that the preceding GET /info/refs just served
# 200. git then asks for a username and the install stops. Reproduced on svo-im: `ls-remote` fails by
# default and succeeds verbatim under `-c http.version=HTTP/1.1`; Ubuntu 24.04 (git 2.43 / nghttp2 1.59)
# is unaffected. Reported from the field, where 2 of 5 nodes could not update until forced to HTTP/1.1.
#
# So retry once over HTTP/1.1 before giving up on git. Order matters: HTTP/2 stays the fast path, the
# retry rescues exactly the affected boxes, and the tarball remains the last resort. Diagnosing this as
# "GitHub unreachable" and going straight to the tarball works, but silently costs every 22.04 node the
# git path for ever — and hides a defect that is one flag from fixed.
_fetched=""
# A transfer that STANDS STILL (under 1 KB/s for a minute) is given up, a slow one is not: neither curl nor git has a limit of
# its own, and a link cut in the middle of a download left the run waiting for ever (1.8.14). git's two go on its own line only:
# exported, they would win over the limits lib/common.sh gives its clones.
_dl_lim="--connect-timeout 20 --speed-limit 1024 --speed-time 60"
# ⚠️ A COMMIT IS HOW A RELEASE IS NAMED. Panel releases carry no tag — each is one squashed commit on main — so going
# back to one means its commit (SWG_REF=df3bb45 is 1.8.7-beta), and `git clone --branch` takes only a branch or a tag.
# GitHub serves an archive of any commit, which is the tarball road below by another URL. 7–40 hex digits, never a
# branch or a tag name this repo uses.
if printf '%s' "$REF" | grep -cE '^[0-9a-f]{7,40}$' >/dev/null; then
  if need curl && need tar && curl -fsSL $_dl_lim "$REPO/archive/$REF.tar.gz" | tar -xz -C "$TMP"; then
    mv "$TMP"/swg-panel-* "$TMP/swg-panel" && _fetched=tar
  fi
  # ⚠️ …BUT A COMMIT IS WHAT TO INSTALL, NEVER WHAT TO TRACK. The scripts below bake SWG_REF into the one-click
  # wrapper and the node's update_ref, and a commit there never moves: the Update button of a box taken back to one
  # fetched THAT commit's bootstrap, which (1.8.7 and older) cannot fetch a commit — so every later Update failed,
  # while the header went on offering the newer release. The box keeps tracking the branch its wrapper already names
  # (main when it names none, or names a commit); SWG_TRACK overrides. Pressing Update then comes forward again.
  _track="${SWG_TRACK:-}"
  if [ -z "$_track" ] && [ -f /usr/local/bin/swg-update ]; then
    _track="$(sed -nE 's#.*raw\.githubusercontent\.com/[^/]+/[^/]+/([^/]+)/bootstrap\.sh.*#\1#p' /usr/local/bin/swg-update | sed -n 1p)"
    printf '%s' "$_track" | grep -cE '^[0-9a-f]{7,40}$' >/dev/null && _track=""
  fi
  # ⚠️ …AND A NODE-ONLY BOX HAS NO WRAPPER. The panel's one-click wrapper is written only where a panel is; a node
  # records the branch its self-update follows in its agent config (node.update_ref — install-node.sh / update.sh).
  # Without reading it, taking a dev-tracking node back to a commit re-pointed it at `main` (1.8.8 qualification, q2).
  if [ -z "$_track" ] && [ -f /etc/swg-agent/config.json ] && need python3; then
    _track="$(python3 -c 'import json,sys;print(str(((json.load(open(sys.argv[1])).get("node") or {}).get("update_ref")) or "").strip())' \
                /etc/swg-agent/config.json 2>/dev/null || true)"
    printf '%s' "$_track" | grep -cE '^[0-9a-f]{7,40}$' >/dev/null && _track=""
  fi
  # a ref goes into a URL and a shell command — the same character set swg-noded accepts for update_ref, or nothing
  printf '%s' "$_track" | grep -cE '^[A-Za-z0-9._/-]{1,100}$' >/dev/null || _track=""
  export SWG_REF="${_track:-main}"
  export SWG_COMMIT="$REF"   # …and the commit itself: on Docker the containers do not follow it, and that is said (SOAK-3)
  info "installing commit $REF — this box's Update button keeps following $(b "$SWG_REF")"
elif need git; then
  if GIT_TERMINAL_PROMPT=0 GIT_HTTP_LOW_SPEED_LIMIT=1024 GIT_HTTP_LOW_SPEED_TIME=60 git clone --depth 1 --branch "$REF" "$REPO" "$TMP/swg-panel"; then
    _fetched=git
  else
    rm -rf "$TMP/swg-panel"   # a failed clone can leave a partial dir, and the mv below would land INSIDE it
    warn "git clone failed — retrying over HTTP/1.1 (Ubuntu 22.04 git/nghttp2 vs GitHub HTTP/2)"
    if GIT_TERMINAL_PROMPT=0 GIT_HTTP_LOW_SPEED_LIMIT=1024 GIT_HTTP_LOW_SPEED_TIME=60 git -c http.version=HTTP/1.1 clone --depth 1 --branch "$REF" "$REPO" "$TMP/swg-panel"; then
      _fetched=git
    else
      rm -rf "$TMP/swg-panel"
      warn "git clone failed over HTTP/1.1 too — falling back to the source tarball"
    fi
  fi
fi
if [ -z "$_fetched" ] && need curl && need tar; then
  if { curl -fsSL $_dl_lim "$REPO/archive/refs/heads/$REF.tar.gz" | tar -xz -C "$TMP"; } \
     || { curl -fsSL $_dl_lim "$REPO/archive/refs/tags/$REF.tar.gz" | tar -xz -C "$TMP"; }; then
    mv "$TMP"/swg-panel-* "$TMP/swg-panel" && _fetched=tar
  fi
fi
[ -n "$_fetched" ] || die "could not fetch $REPO @ $REF — needs git, or curl+tar, and a reachable GitHub"
cd "$TMP/swg-panel"

# ── update / uninstall: no method/role ──
if [ -n "$ACTION" ]; then
  SCRIPT="update.sh"; [ "$ACTION" = uninstall ] && SCRIPT="uninstall.sh"
  info "running $SCRIPT"; run_script "$SCRIPT" ${PASS[@]+"${PASS[@]}"}
fi

# only a node carries an enrollment key — infer the role from -key
[ "$HAVE_KEY" = yes ] && [ -z "$ROLE" ] && ROLE=node

# ───────────────── existing-install detection (drives the routing below) ─────────────────
SD=/etc/systemd/system; DOCKER_DIR="${SWG_DOCKER_DIR:-/opt/swg-panel-docker}"
dkr(){ command -v docker >/dev/null 2>&1; }
dkr_has(){ dkr && docker ps -a --format '{{.Names}}' 2>/dev/null | grep -cx "$1" >/dev/null; }
BARE_PANEL=no; BARE_NODE=no; DOCK_PANEL=no; DOCK_NODE=no
if [ -d /opt/swg-panel ] || [ -f "$SD/swg-panel-server.service" ]; then BARE_PANEL=yes; fi
if [ -d /opt/swg-noded ] || [ -d /opt/swg-agent ] || [ -f "$SD/swg-noded.service" ]; then BARE_NODE=yes; fi
if dkr_has swg-panel; then DOCK_PANEL=yes; fi
if dkr_has swg-node;  then DOCK_NODE=yes; fi
has_comp(){ case "$1-$2" in   # has_comp <baremetal|docker> <panel|node>  → 0 if that component is installed
  baremetal-panel) [ "$BARE_PANEL" = yes ];; baremetal-node) [ "$BARE_NODE" = yes ];;
  docker-panel)    [ "$DOCK_PANEL" = yes ];; docker-node)    [ "$DOCK_NODE" = yes ];; *) return 1;; esac; }
mlabel(){ [ "$1" = baremetal ] && echo bare-metal || echo "$1"; }

# Bare `install` (no method, no role): re-install exactly what's already here, skipping the prompts.
if [ -z "$METHOD" ] && [ -z "$ROLE" ]; then
  _bare=no; _dock=no
  { [ "$BARE_PANEL" = yes ] || [ "$BARE_NODE" = yes ]; } && _bare=yes
  { [ "$DOCK_PANEL" = yes ] || [ "$DOCK_NODE" = yes ]; } && _dock=yes
  if [ "$_bare" = yes ] && [ "$_dock" = yes ]; then
    info "both a bare-metal and a docker install are present — choose which to re-install:"   # mixed → fall through to the prompts
    [ "$BARE_PANEL" = yes ] && [ "$DOCK_PANEL" = yes ] \
      && warn "that is TWO panels, each with its own servers and settings — the installer will offer to stop the one you don't pick"
  elif [ "$_bare" = yes ]; then METHOD=baremetal
    if   [ "$BARE_PANEL" = yes ] && [ "$BARE_NODE" = yes ]; then ROLE=master
    elif [ "$BARE_PANEL" = yes ]; then ROLE=host; else ROLE=node; fi
  elif [ "$_dock" = yes ]; then METHOD=docker
    if   [ "$DOCK_PANEL" = yes ] && [ "$DOCK_NODE" = yes ]; then ROLE=master
    elif [ "$DOCK_PANEL" = yes ]; then ROLE=host; else ROLE=node; fi
  fi
  { [ -n "$METHOD" ] && [ -n "$ROLE" ]; } && info "existing $(mlabel "$METHOD") install detected — re-installing $(b "$ROLE") (your settings are the defaults)."
fi

# ── method + role (sequential step numbering — only steps actually shown here count) ──
STEP=1
step(){ [ -n "${_SWG_NL:-}" ] || echo; _SWG_NL=""; echo "$(b "Step $STEP. $1")"; echo; STEP=$((STEP+1)); }

# ── resume an interrupted conversion ─────────────────────────────────────────
# convert.sh persists the node's identity to /var/lib/swg-recovery before the final switch-over. Conversions
# are copy-first: the source node keeps running until everything is staged, so a dropped session usually left
# the node fully up on its CURRENT method. Offer to finish the move (same token); declining just keeps it.
if [ -f /var/lib/swg-recovery ]; then
  . /var/lib/swg-recovery 2>/dev/null || true
  # a complete uninstall can leave the marker behind; if NEITHER side of the convert is on the box any more,
  # the marker is orphaned (nothing to resume) — drop it silently so a fresh install doesn't offer Resume.
  if [ ! -e /etc/swg-agent ] && [ ! -e "$DOCKER_DIR" ] && [ ! -e "$SD/swg-noded.service" ] \
     && ! { command -v docker >/dev/null 2>&1 && docker ps -a --format '{{.Names}}' 2>/dev/null | grep -cx swg-node >/dev/null; }; then
    rm -f /var/lib/swg-recovery 2>/dev/null || true
  # a master/host convert that never got past its staging (no panel on either method, no staged login — the convert's
  # guard needs both before any teardown): nothing to resume, and the node never stopped. Before 1.8.12 item 12 this was
  # `-- master` on a node-only box; resuming it as a node would enroll the node to the panel DOMAIN the master path read.
  elif case "${SWG_RV_ROLE:-}" in master|host) true;; *) false;; esac && [ "$BARE_PANEL" = no ] && [ "$DOCK_PANEL" = no ] \
       && [ ! -s /etc/swg-panel/auth ] && [ ! -s "$DOCKER_DIR/data/etc/auth" ]; then
    info "dropped an unfinished $SWG_RV_ROLE conversion's marker — no panel is on this box on either method, so there is nothing to resume (the node was not touched)."
    rm -f /var/lib/swg-recovery 2>/dev/null || true
    # …and the panel dirs that attempt created: empty, or holding only its own status file (host_proc)
    for _d in /var/lib/swg-panel /etc/swg-panel /var/www/wgstats; do
      [ "$(ls -A "$_d" 2>/dev/null)" = host_proc ] && rm -f "$_d/host_proc"; rmdir "$_d" 2>/dev/null || true; done
  elif [ -n "${SWG_RV_FROM:-}" ] && [ -n "${SWG_RV_TO:-}" ] && [ -n "${SWG_RV_ROLE:-}" ]; then
    echo
    warn "An unfinished $(mlabel "$SWG_RV_FROM") → $(mlabel "$SWG_RV_TO") conversion was found."
    info "  Resume → finish it on $(mlabel "$SWG_RV_TO"), keeping the same node, token and peers (safe even if the switch-over had already begun)."
    info "  Skip   → leave the node on $(mlabel "$SWG_RV_FROM"); the unfinished $(mlabel "$SWG_RV_TO") copy is inert and gets auto-removed."
    _ans=yes; ask_yn "Resume the conversion now" y _ans
    if [ "$_ans" = yes ]; then
      info "resuming the $(mlabel "$SWG_RV_FROM") → $(mlabel "$SWG_RV_TO") conversion…"; echo
      run_script convert.sh "$SWG_RV_FROM" "$SWG_RV_TO" "$SWG_RV_ROLE" ${PASS[@]+"${PASS[@]}"}
    fi
    info "keeping the node on $(mlabel "$SWG_RV_FROM") — the unfinished $(mlabel "$SWG_RV_TO") copy is inert and gets auto-removed."
    rm -f /var/lib/swg-recovery 2>/dev/null || true
  fi
fi

if [ -z "$METHOD" ]; then
  if [ "$ROLE_EXPLICIT" = yes ]; then METHOD=baremetal     # a bare role word (host/master/node) ⇒ bare-metal
  else
    step "Installation method"
    menu "$(b "$(col "$C_BLUE" '[1] [b]are-metal (default)')")" "Runs directly on this host (kernel datapath, best throughput). Recommended for a dedicated box."
    menu "$(col "$C_BLUE" '[2] [d]ocker')"                      "Runs in containers (userspace datapath, isolated). No kernel module needed."
    ask_choice "Select the installation method (number, letter or name)" "bare-metal" METHOD "bare-metal docker baremetal"
    [ "$METHOD" = bare-metal ] && METHOD=baremetal
  fi
fi
if [ -z "$ROLE" ]; then
  step "Server role"
  menu "$(b "$(col "$C_BLUE" '[1] [m]aster (default)')")" "Panel + a local WireGuard/AmneziaWG node on this box (all-in-one)."
  menu "$(col "$C_BLUE" '[2] [h]ost')"                    "Panel only; entry-server nodes are deployed separately (run their command from the panel)."
  menu "$(col "$C_BLUE" '[3] [n]ode')"                    "An entry server that joins an existing panel."
  ask_choice "Select the server role (number, letter or name)" "master" ROLE "master host node"
fi
# ───────────────── cross-method conflict (requested method ≠ what's already installed) ─────────────────
# For each component the requested role needs, if the OTHER method has it but THIS method doesn't,
# offer to convert it, keep+re-install it as-is, or abort. (Same-method present ⇒ a normal re-install,
# handled inside the installer; neither present ⇒ a fresh install — your promotion cases.)
ROLE_COMPS=""; case "$ROLE" in host) ROLE_COMPS=panel;; node) ROLE_COMPS=node;; master) ROLE_COMPS="panel node";; esac
OTHER=baremetal; [ "$METHOD" = baremetal ] && OTHER=docker
CONFLICT=""
for _c in $ROLE_COMPS; do
  if ! has_comp "$METHOD" "$_c" && has_comp "$OTHER" "$_c"; then CONFLICT="${CONFLICT:+$CONFLICT }$_c"; fi
done
# the box's ACTUAL installed role on the OTHER method — so the convert prompt names what's really there (master
# when both a panel + a node are present); the master split-question is then asked ONLY after you choose convert.
if   has_comp "$OTHER" panel && has_comp "$OTHER" node; then OTHER_ROLE=master
elif has_comp "$OTHER" panel; then OTHER_ROLE=host
else OTHER_ROLE=node; fi
if [ -n "$CONFLICT" ]; then
  while :; do
    # A preset answer is taken ONCE: `convert` whose pre-flight refused (or was declined) comes back round this loop,
    # and answering it again from the flag would spin for ever — so the second time round it must be a person. Checked
    # BEFORE the menu: printed again under the refusal, it read as a second question nobody was asked (1.8.8 qualification).
    [ -n "${_conflict_used:-}" ] && [ -n "$ON_CONFLICT" ] && die "the conversion did not go ahead (see above) — nothing was changed. Fix the conflicts, or pass keep / abort instead of $ON_CONFLICT."
    echo
    echo "$(b "! A $(mlabel "$OTHER") $OTHER_ROLE is already installed on this box.")"
    echo "  Convert it to a $(mlabel "$METHOD") $OTHER_ROLE, or re-install it as it is?"
    echo
    menu "$(b "$(col "$C_BLUE" '[1] [c]onvert')")"      "Migrate it to $(mlabel "$METHOD") — all settings / users / peers are preserved. A port/interface pre-flight runs first."
    menu "$(col "$C_BLUE" '[2] [k]eep and re-install')" "Leave it on $(mlabel "$OTHER") and just re-install it (you didn't mean to switch methods)."
    menu "$(col "$C_BLUE" '[3] [a]bort')"               "Exit without changing anything."
    CHOICE="$ON_CONFLICT"; _conflict_used=1
    ask_choice "Convert, keep, or abort (number, letter or name)" "convert" CHOICE "convert keep abort" \
      "pass the answer as a word or -on-conflict (convert | keep | abort; env SWG_ON_CONFLICT)"
    case "$CHOICE" in
      abort) info "aborted — nothing changed."; exit 0;;
      keep)  METHOD="$OTHER"; info "keeping the existing $(mlabel "$OTHER") install — re-installing it as-is."; break;;
      convert)
        # MASTER split — ONLY after you chose convert: the box is a master but you named one part, so offer the
        # whole master (default) or just that part, before the pre-flight.
        if [ "$OTHER_ROLE" = master ] && [ "$ROLE" != master ]; then
          echo
          echo "$(b "  This box is a master — both a panel and a node.")"
          echo "  Convert the whole master, or just the $(b "$ROLE")?"
          echo
          menu "$(b "$(col "$C_BLUE" '[1] [m]aster (default)')")"      "Convert BOTH the panel and the node to $(mlabel "$METHOD") — keep this box a single-method master (recommended)."
          menu "$(col "$C_BLUE" "[2] [${ROLE:0:1}]${ROLE:1}")"         "Convert only the $ROLE to $(mlabel "$METHOD"); the rest stays on $(mlabel "$OTHER") — a mixed-method box you'd manage in two places."
          _msel=""; ask_choice "Convert the whole master, or just the $ROLE (number, letter or name)" master _msel "master $ROLE" \
            "name the role master to convert the whole box (converting only the $ROLE needs a terminal)"
          [ "$_msel" = master ] && ROLE=master
        fi
        # MASTER named on a NODE-ONLY box (no panel on either method): convert the node, and NEVER install a panel
        # (1.8.12 item 12, operator 2026-11-10). The node's token and URL belong to another panel, so a new one here
        # would be a blank second panel beside a node that answers to someone else. ROLE=master went on to convert.sh's
        # panel path, whose pre-flight passed and whose run then died on the panel state that was never there.
        if [ "$ROLE" = master ] && ! has_comp "$OTHER" panel && ! has_comp "$METHOD" panel; then
          # the address the node syncs to: on Docker a learned panel-url (a transfer / repoint) first, as node-entrypoint.sh
          # and convert.sh read it, then the .env; on bare metal config.json, which noded keeps authoritative (verify F5)
          if [ "$OTHER" = docker ]; then _purl="$(head -n1 "$DOCKER_DIR/data/node/panel-url" 2>/dev/null | tr -d '[:space:]' || true)"
            [ -n "$_purl" ] || _purl="$(sed -n 's/^PANEL_URL=//p' "$DOCKER_DIR/.env" 2>/dev/null | sed -n 1p | sed 's/[[:space:]]*#.*//; s/^"//; s/"$//' || true)"
          else _purl="$(python3 -c 'import json;print((json.load(open("/etc/swg-agent/config.json")).get("panel") or {}).get("url","") or "")' 2>/dev/null || true)"; fi
          echo
          echo "  This box has only a node${_purl:+ (enrolled to $(b "$_purl"))}. \"master\" would add a new panel beside it, so only the node is converted."
          ROLE=node; _RS_DONE_NOTE="No panel was installed — this box is a node. To add a panel here later, run the installer with \"host\"."
        fi
        # pre-flight (port/interface check) lives in convert.sh --check: exit 0 = clear, non-0 = printed conflicts
        if bash "./convert.sh" --check "$OTHER" "$METHOD" "$ROLE"; then
          echo
          _ans=no
          if [ "$ON_CONFLICT" = convert ]; then _ans=yes     # the flag IS the answer to this confirm — it named convert
          else ask_yn "No conflicts found, do you want to proceed with the conversion" y _ans; fi
          [ "$_ans" = yes ] && run_script convert.sh "$OTHER" "$METHOD" "$ROLE" ${PASS[@]+"${PASS[@]}"}
        fi
        ;;   # conflicts (or 'no' at the confirm) → loop the menu again
    esac
  done
fi

# A plain (re-)install clears a stale leftover from an ABORTED conversion — it's just an outdated copy, so no
# prompt. The live node (still on its original method) is untouched: an ACTIVE other-method install would have
# offered 'convert' above, so reaching here as a plain install means there's nothing live of the other method.
# ⚠️ …BUT NEVER WHAT AN UNINSTALL KEPT, AND NOTHING ON A DRY RUN. uninstall.sh's "keep the data" answer leaves
# $DOCKER_DIR holding data/ + .env (the node token) and says "Kept … for a future reinstall"; the next bare-metal
# install deleted it right here, without a prompt, as "a cancelled bare→docker convert" (1.8.8 qualification, q1).
# The two are told apart by docker-compose.yml: a convert's staging copies it in beside the data, and the uninstaller
# strips it on every keep path (1.8.7's too). No compose file ⇒ not a convert's staging ⇒ kept, and said out loud.
# ⚠️ TWIN: lib/common.sh's lc_clear_convert_leftover (update.sh's copy of this) — change one, change both.
_dryrun_flag=no; for _a in ${PASS[@]+"${PASS[@]}"}; do [ "$_a" = --dry-run ] && _dryrun_flag=yes; done
if [ "${CHOICE:-}" != convert ]; then
  if [ "$METHOD" = baremetal ] && [ -d "$DOCKER_DIR" ] && command -v docker >/dev/null 2>&1 \
       && ! docker ps -a --format '{{.Names}}' 2>/dev/null | grep -cxE 'swg-(node|panel)' >/dev/null; then
    if [ ! -f "$DOCKER_DIR/docker-compose.yml" ]; then
      info "keeping $(b "$DOCKER_DIR") — no container runs from it, but it is not a convert's leftover: an uninstall kept its data (peers, node token) for a re-install. Delete it by hand once you no longer need it."
    elif [ "$_dryrun_flag" = yes ]; then
      info "dry run — would remove a stale docker leftover at $(b "$DOCKER_DIR") (no container present; likely a cancelled bare→docker convert)"
    else
      info "removing a stale docker leftover at $(b "$DOCKER_DIR") — no container present (likely a cancelled bare→docker convert); your live install is untouched"
      rm -rf "$DOCKER_DIR" 2>/dev/null || true
    fi
  fi
  # docker (re-)install: drop ONLY the bare confs that match this docker node's confs (i.e. copies a docker→bare
  # convert left behind) and only when no swg-noded is installed — never an unrelated WireGuard config.
  if [ "$METHOD" = docker ] && [ "$_dryrun_flag" != yes ] && [ -d "$DOCKER_DIR/data/node-confs" ] && command -v systemctl >/dev/null 2>&1 \
       && ! systemctl list-unit-files swg-noded.service >/dev/null 2>&1; then
    _cleared=
    for _c in "$DOCKER_DIR/data/node-confs/"*.conf; do [ -f "$_c" ] || continue; _n="$(basename "$_c" .conf)"
      for _d in "/etc/amnezia/amneziawg/$_n.conf" "/etc/wireguard/$_n.conf"; do [ -f "$_d" ] && { rm -f "$_d"; _cleared=1; }; done
    done
    [ -n "$_cleared" ] && info "removed stale bare-metal conf leftovers — no swg-noded service present (likely a cancelled docker→bare convert); your live install is untouched"
  fi
fi

export STEP_BASE="$STEP"          # the installer numbers its steps from here

# ── salvage a leftover node identity (NO recovery marker — e.g. an install/convert interrupted on an
#    older version). A half-finished node may still hold its token in a docker .env, a moved docker
#    backup (…​.converted-*), the swg-node container's env, or the bare agent config. Re-using it
#    re-enrolls this box as the SAME node so it isn't orphaned on the panel (its peers re-sync). ──
# A NORMAL re-install reuses the token from the LIVE deployment itself — install-docker.sh from its .env,
# install-node.sh from the agent config — so the installer handles it and we must NOT hijack into recovery.
# The salvage is only for a node that's actually GONE (live source missing; token only in old backups).
_have_live_token=no
if [ "$ROLE" = node ] && [ -z "${NODE_TOKEN:-}" ]; then
  if [ "$METHOD" = docker ]; then
    if [ -f "$DOCKER_DIR/.env" ]; then _lt="$(sed -n 's/^NODE_TOKEN=//p' "$DOCKER_DIR/.env" | sed -n 1p | tr -d '"')"
      [ -n "$_lt" ] && [ "$_lt" != "set-in-nodes-screen" ] && _have_live_token=yes; fi
  else
    if [ -f /etc/swg-agent/config.json ] && command -v python3 >/dev/null 2>&1; then
      _lt="$(python3 -c 'import json;print((json.load(open("/etc/swg-agent/config.json")).get("panel") or {}).get("token",""))' 2>/dev/null || true)"
      [ -n "$_lt" ] && _have_live_token=yes; fi
  fi
  [ "$_have_live_token" = yes ] && [ "${SWG_RECOVER_MENU:-}" != 1 ] && info "re-installing the existing $(mlabel "$METHOD") node (its token is reused — to recover/rotate instead, use the panel's Recover button or pass -key)."
fi
# Render a leftover identity as a readable block: method, panel URL, token, where its configs live, the
# interfaces + turn-proxies it had, when it was created, and (best-effort, via the panel) its name + last-online.
_fmt_epoch(){ [ -n "${1:-}" ] && date -d "@$1" '+%d.%m.%Y %H:%M:%S' 2>/dev/null || echo "unknown"; }
_salv_created(){ local s="$1" ts
  case "$s" in *.converted-*|*.uninstalled-*) ts="$(printf '%s' "$s" | sed -n 's/.*\.\(converted\|uninstalled\)-\([0-9]\{8\}\)-\([0-9]\{6\}\).*/\2\3/p')"
    [ -n "$ts" ] && { printf '%s.%s.%s %s:%s:%s\n' "${ts:6:2}" "${ts:4:2}" "${ts:0:4}" "${ts:8:2}" "${ts:10:2}" "${ts:12:2}"; return; };; esac
  [ -f "$s" ] && _fmt_epoch "$(stat -c %Y "$s" 2>/dev/null)" || echo "unknown"; }
# _salv_trust <source> → "<verify yes|no> <fingerprint>": how the identity found there trusted its panel — the agent
# config's panel.verify / fingerprint, or a Docker .env's TLS_VERIFY / TLS_FINGERPRINT (+ a learned data/node/panel-fp
# beside it), or the leftover container's own environment. A learned panel-verify=yes with NO learned panel-fp is a
# transfer to a CA-verified panel: no pin then — never the pin of the panel the node left (as lib/common.sh's
# docker_node_panel and docker/node-entrypoint.sh read it).
_salv_trust(){ local s="$1" v="" f="" d
  case "$s" in
    *config.json)
      v="$(python3 -c 'import json,sys;print("yes" if (json.load(open(sys.argv[1])).get("panel") or {}).get("verify",True) else "no")' "$s" 2>/dev/null || true)"
      f="$(python3 -c 'import json,sys;print((json.load(open(sys.argv[1])).get("panel") or {}).get("fingerprint") or "")' "$s" 2>/dev/null || true)";;
    "the swg-node container")
      d="$(docker inspect swg-node --format '{{range .Config.Env}}{{println .}}{{end}}' 2>/dev/null || true)"
      v="$(printf '%s\n' "$d" | sed -n 's/^TLS_VERIFY=//p' | sed -n 1p)"; f="$(printf '%s\n' "$d" | sed -n 's/^TLS_FINGERPRINT=//p' | sed -n 1p)"
      d=/opt/swg-panel-docker;;
    *)
      v="$(sed -n 's/^TLS_VERIFY=//p' "$s" 2>/dev/null | sed -n 1p | tr -d '"' || true)"
      f="$(sed -n 's/^TLS_FINGERPRINT=//p' "$s" 2>/dev/null | sed -n 1p | sed 's/[[:space:]]\{1,\}#.*$//' | tr -d '"' || true)"
      d="$(dirname "$s" 2>/dev/null)";;
  esac
  case "$s" in *config.json) ;; *)
    _lv="$(head -n1 "$d/data/node/panel-verify" 2>/dev/null | tr -d '[:space:]' || true)"; [ -n "$_lv" ] && v="$_lv"
    _lf="$(head -n1 "$d/data/node/panel-fp" 2>/dev/null | tr -d '[:space:]' || true)"; [ -n "$_lf" ] && f="$_lf"
    [ "$_lv" = yes ] && [ -z "$_lf" ] && f="";; esac
  [ "$v" = yes ] || v=no
  printf '%s %s\n' "$v" "$(printf '%s' "$f" | tr -cd '0-9A-Fa-f:')"; }
# _salv_learned <docker dir> — what that Docker node LEARNED about its panel overrides the $_t / $_u just read from its
# .env (or its container's environment): data/node/panel-token and panel-url, as docker/node-entrypoint.sh reads them.
_salv_learned(){ local _x
  _x="$(head -n1 "$1/data/node/panel-token" 2>/dev/null | tr -d '[:space:]' || true)"; [ -n "$_x" ] && _t="$_x"
  _x="$(head -n1 "$1/data/node/panel-url" 2>/dev/null | tr -d '[:space:]' || true)";   [ -n "$_x" ] && _u="$_x"
  return 0; }
_salv_block(){ local idx="$1" tok="$2" url="$3" src="$4" method dir ifaces turns name last wj ls _sv _sf
  case "$src" in
    *config.json) method="Bare-metal"; dir="/etc/swg-agent";;
    "the swg-node container") method="Docker"; dir="/opt/swg-panel-docker";;
    *) method="Docker"; dir="$(dirname "$src" 2>/dev/null)";; esac
  if [ "$method" = Docker ]; then
    ifaces="$(ls "$dir/data/node-confs"/*.conf 2>/dev/null | while read -r c; do basename "$c" .conf; done | tr '\n' ' ' || true)"   # empty node-confs → ls exits non-zero; don't let pipefail+set-e abort recovery listing
    turns="$(python3 -c 'import json,sys;print(len((json.load(open(sys.argv[1])).get("turn_proxies") or [])))' "$dir/data/node/turn-proxy.json" 2>/dev/null || echo '?')"
  else
    ifaces="$(python3 -c 'import json;print(" ".join((json.load(open("/etc/swg-agent/config.json")).get("interfaces") or {}).keys()))' 2>/dev/null || true)"; turns="?"
  fi
  name=""; last=""
  # …asked WITH THE TRUST THAT IDENTITY HAD (its pin, or its CA) — a salvaged token is still a live credential, and a
  # curl -k sent it to whatever now answers at the address it last knew. No answer = the same "unknown" as before.
  if [ -n "$url" ] && command -v python3 >/dev/null 2>&1; then
    read -r _sv _sf <<< "$(_salv_trust "$src")"
    wj="$(SWG_TOK="$tok" panel_req GET "${url%/}/api/node/whoami" "${_sv:-no}" "${_sf:-}" 6 2>/dev/null || true)"
    name="$(printf '%s' "$wj" | sed -n 's/.*"name": *"\([^"]*\)".*/\1/p')"
    ls="$(printf '%s' "$wj" | sed -n 's/.*"last_seen": *\([0-9][0-9]*\).*/\1/p')"; [ -n "$ls" ] && last="$(_fmt_epoch "$ls")"
  fi
  echo "  [$idx]  $(b "$method node${name:+ $name}")"
  echo "           Panel URL:     ${url:-unknown}"
  # the token is a live credential, and this menu is printed on unattended runs too (their logs keep it): shown only as
  # much as tells two identities apart (1.8.8 qualification, round 8)
  echo "           Token:         $([ "${#tok}" -gt 12 ] && printf '%s…%s' "${tok:0:6}" "${tok: -4}" || printf '%s' '(hidden)')"
  echo "           Configs path:  $dir/"
  echo "           Interfaces:    ${ifaces:-none}"
  echo "           Turn-proxies:  ${turns:-0}"
  echo "           Created:       $(_salv_created "$src")"
  echo "           Last online:   ${last:-unknown (no answer from panel)}"
  echo
}
if [ "$ROLE" = node ] && [ -z "${NODE_TOKEN:-}" ] && { [ "$_have_live_token" = no ] || [ "${SWG_RECOVER_MENU:-}" = 1 ]; }; then
  _salvf="$(mktemp 2>/dev/null || echo "/tmp/swg-salv.$$")"; : > "$_salvf"
  # collect every candidate identity as "<token>\t<url>\t<source>" — most authoritative first: a leftover
  # swg-node container, then docker .env (live + moved backups, NEWEST first), then the bare agent config.
  # ⚠️ A DOCKER IDENTITY IS WHAT THE NODE LEARNED, WHERE IT LEARNED ANYTHING. A transfer (another panel took the node
  # over) or a re-point writes data/node/panel-url / panel-token beside the .env, and the node ran on those — its .env
  # (and the container's environment, made from it) still named the panel it LEFT. Recovering from the .env re-enrolled
  # a transferred node with the old panel's address and key. (_salv_learned, above; the trust: _salv_trust.)
  if command -v docker >/dev/null 2>&1; then
    _env="$(docker inspect swg-node --format '{{range .Config.Env}}{{println .}}{{end}}' 2>/dev/null || true)"
    _t="$(printf '%s\n' "$_env" | sed -n 's/^NODE_TOKEN=//p' | sed -n 1p)"; _u="$(printf '%s\n' "$_env" | sed -n 's/^PANEL_URL=//p' | sed -n 1p)"
    _salv_learned /opt/swg-panel-docker
    [ -n "$_t" ] && printf '%s\t%s\t%s\n' "$_t" "$_u" "the swg-node container" >> "$_salvf"
  fi
  for _f in /opt/swg-panel-docker/.env $(ls -dt /opt/swg-panel-docker.converted-*/.env /opt/swg-panel-docker.uninstalled-*/.env 2>/dev/null || true); do
    [ -f "$_f" ] || continue
    _t="$(sed -n 's/^NODE_TOKEN=//p' "$_f" | sed -n 1p | tr -d '"')"; _u="$(sed -n 's/^PANEL_URL=//p' "$_f" | sed -n 1p | tr -d '"')"
    [ -n "$_t" ] && [ "$_t" != "set-in-nodes-screen" ] || continue
    _salv_learned "$(dirname "$_f")"
    printf '%s\t%s\t%s\n' "$_t" "$_u" "$_f" >> "$_salvf"
  done
  if [ -f /etc/swg-agent/config.json ] && command -v python3 >/dev/null 2>&1; then
    python3 - >> "$_salvf" 2>/dev/null <<'PY' || true
import json
try:
    d=(json.load(open("/etc/swg-agent/config.json")).get("panel") or {})
    if d.get("token"): print(d["token"]+"\t"+(d.get("url") or "")+"\t/etc/swg-agent/config.json")
except Exception: pass
PY
  fi
  # dedup by token (a node keeps its token across converts, so repeated backups collapse to ONE identity)
  _uniq="$(awk -F'\t' '$1 && !seen[$1]++' "$_salvf" 2>/dev/null || true)"; rm -f "$_salvf"
  _ntok="$(printf '%s\n' "$_uniq" | grep -c . 2>/dev/null || true)"; _ntok="${_ntok:-0}"
  salv_tok=""; salv_url=""; salv_src=""
  if [ "$_ntok" = 1 ]; then
    salv_tok="$(printf '%s' "$_uniq" | cut -f1)"; salv_url="$(printf '%s' "$_uniq" | cut -f2)"; salv_src="$(printf '%s' "$_uniq" | cut -f3-)"
    echo
    warn "Found a leftover identity for a node that used to live on this box — its live config is gone, but the token survives in a backup (an install or conversion that didn't finish)."
    echo
    _salv_block 1 "$salv_tok" "$salv_url" "$(printf '%s' "$_uniq" | cut -f3-)"
    info "  Re-enroll → this box rejoins the panel as the SAME node: same token, and its existing peers re-sync onto it."
    info "  Skip      → set this box up as a NEW node instead; you'll supply a token yourself (panel → Nodes, or pass -key)."
    _sa=yes; ask_yn "Re-enroll as this node" y _sa
    [ "$_sa" = yes ] || salv_tok=""
  elif [ "$_ntok" != 0 ]; then
    echo
    warn "Found $_ntok leftover node identities on this box (from past converts / re-installs) — their live configs are gone but the tokens survive in backups. Pick which to re-enroll as (or skip for a new node):"
    echo
    _i=0
    while IFS="$(printf '\t')" read -r _t _u _s; do [ -n "$_t" ] || continue; _i=$((_i+1)); _salv_block "$_i" "$_t" "$_u" "$_s"; done <<EOF2
$_uniq
EOF2
    printf "  Number to re-enroll with (or $(b Enter) to skip and set up a new node — you supply a token, panel → Nodes or -key): "; _pick=""; read -r _pick 2>/dev/null <"${SWG_TTY:-/dev/tty}" || { _pick=""; echo "(no terminal — skipped)"; }
    if printf '%s' "$_pick" | grep -cE '^[0-9]+$' >/dev/null; then
      _line="$(printf '%s\n' "$_uniq" | sed -n "${_pick}p" 2>/dev/null || true)"
      salv_tok="$(printf '%s' "$_line" | cut -f1)"; salv_url="$(printf '%s' "$_line" | cut -f2)"; salv_src="$(printf '%s' "$_line" | cut -f3-)"
    fi
  fi
  if [ -n "$salv_tok" ]; then
    NODE_TOKEN="$salv_tok"; export NODE_TOKEN; [ -n "$salv_url" ] && { PANEL_URL="$salv_url"; export PANEL_URL; }
    case "${salv_src:-}" in *config.json) METHOD=baremetal;; *) METHOD=docker;; esac   # route to the installer matching the RECOVERED identity (docker vs bare), so recovery works regardless of the command used
    # If the live interface keys are gone (data dir was deleted on uninstall — case 3), restore them from the
    # chosen recovery copy so the node's peers keep their existing client configs (same server keys). Gated on the
    # live dir being empty, so a keep-peers (case 2) re-install never clobbers its live keys.
    _rdir="$(dirname "${salv_src:-/dev/null}" 2>/dev/null)"
    if [ "$METHOD" = docker ] && [ -d "$_rdir/data/node-confs" ]; then
      _lc=/opt/swg-panel-docker/data/node-confs
      _npr="$(grep -ch '^\[Peer\]' "$_rdir/data/node-confs/"*.conf 2>/dev/null | awk '{s+=$1} END{print s+0}' || true)"   # peerless/empty confs → grep exits non-zero; awk still prints 0, just neutralise pipefail+set-e
      if ls "$_lc"/*.conf >/dev/null 2>&1; then
        # the box ALREADY has interface configs with peers AND the chosen recovery snapshot has its own — these are
        # two INDEPENDENT peer sets (the snapshot's are not a subset of the live ones); let the operator pick which
        # set this node keeps (default: leave the box's own peers untouched).
        _npl="$(grep -ch '^\[Peer\]' "$_lc/"*.conf 2>/dev/null | awk '{s+=$1} END{print s+0}' || true)"   # peerless confs → grep exits non-zero; awk still prints 0, just neutralise pipefail+set-e
        echo
        info "This box already has $(b "$_npl peer(s)") from a previous install. The recovery snapshot you picked has $(b "$_npr peer(s)")."
        _ovw=no; ask_yn "  Replace this box's $_npl peer(s) with the $_npr from the snapshot?" n _ovw
        echo
        if [ "$_ovw" = yes ]; then
          rm -rf "$_lc"; mkdir -p "$_lc"; cp -a "$_rdir/data/node-confs/." "$_lc/" 2>/dev/null && info "using the $_npr peer(s) from the snapshot."
        else
          info "keeping this box's $_npl peer(s)."
        fi
      else
        # nothing live (data dir was deleted on uninstall — case 3): restore the keys so peers keep their configs
        mkdir -p "$_lc"; cp -a "$_rdir/data/node-confs/." "$_lc/" 2>/dev/null \
          && info "restored the node's interface keys from the recovery snapshot — peers keep their existing configs."
      fi
    fi
    if [ "$METHOD" = docker ] && [ -f "$_rdir/data/node/turn-proxy.json" ] && [ ! -f /opt/swg-panel-docker/data/node/turn-proxy.json ]; then
      mkdir -p /opt/swg-panel-docker/data/node                                       # bring back the turn-proxies too
      cp -a "$_rdir/data/node/turn-proxy.json" /opt/swg-panel-docker/data/node/turn-proxy.json 2>/dev/null \
        && info "restored the node's turn-proxies from the recovery snapshot."
    fi
    info "re-enrolling this box as the recovered node (token reused — its peers re-sync onto it)."
  fi
fi

case "$METHOD-$ROLE" in
  baremetal-master|baremetal-host) export ROLE; SCRIPT="install-host.sh" ;;
  baremetal-node)                  unset ROLE; SCRIPT="install-node.sh" ;;
  docker-master)  export ROLE=master; SCRIPT="install-docker.sh"; PASS=(master ${PASS[@]+"${PASS[@]}"}) ;;
  docker-host)    export ROLE=host;   SCRIPT="install-docker.sh"; PASS=(host   ${PASS[@]+"${PASS[@]}"}) ;;
  docker-node)    unset ROLE;         SCRIPT="install-docker.sh"; PASS=(node   ${PASS[@]+"${PASS[@]}"}) ;;
  *) die "unknown method/role: '$METHOD' / '$ROLE'" ;;
esac
info "running $SCRIPT"
run_script "$SCRIPT" ${PASS[@]+"${PASS[@]}"}
}   # the end of the brace group opened at the top: reaching this line is how bash knows the download is whole
