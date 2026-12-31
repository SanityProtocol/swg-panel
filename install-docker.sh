#!/usr/bin/env bash
# install-docker.sh — one-line Docker installer for swg-panel.
#
#   Panel (host):      sudo bash -c "$(curl -fsSL …/bootstrap.sh)" -- docker host   -pass SECRET -domain panel.example.net
#   Node only:         sudo bash -c "$(curl -fsSL …/bootstrap.sh)" -- docker node   -key KEY -host https://panel.example.net -endpoint 203.0.113.7
#
# `docker host` is the panel entry point: Step 1 asks the role — master or host — exactly
# like bare-metal (install-host.sh):
#   master  panel + this box also runs WG/AWG (a co-located node container), auto-enrolled
#           in ONE pass — no "add the node in the panel first". (compose profile: master)
#   host    panel only; WG/AWG nodes are deployed separately with `docker node` (the panel's
#           Nodes → Add node screen prints the command). (compose profile: host)
# `docker node` is the entry point for a separate node box. Pass -role master|host to skip
# the Step 1 prompt; the bare word `master` also forces the master role.
#
# Ensures Docker is present, stages the project under /opt/swg-panel-docker, writes a
# .env, and brings up the chosen compose profile. Run as root. --dry-run renders the
# .env under ./dryrun and runs no Docker commands.
#
#   -role master|host               role for the `host` entry (skips the Step 1 prompt)
#   --profile host|node|master      pick the compose profile directly (host-node = master alias)
#   -pass <pw>      panel admin password     (-> PANEL_PASSWORD)
#   -domain <host>  panel domain/IP for cert (-> PANEL_DOMAIN)
#   -port <n>       host port for the panel  (-> PANEL_PORT, default 8443)
#   -key <tok>      node enrollment key      (-> NODE_TOKEN)
#   -host <url>     panel URL the node dials (-> PANEL_URL)
#   -endpoint <ip>  public IP clients dial   (-> NODE_ENDPOINT)
#   -iface <name>   node interface name      (-> NODE_IFACE, default awg0)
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
if [ "$SWG_TTY" = /dev/null ] && [ -z "${SWG_TTY_WARNED:-}" ] && { : </dev/tty; } 2>/dev/null; then   # said once per run
  printf '%s\n' "! This terminal cannot be read: the script runs in its background, which \`curl … | sudo bash\` does under sudo-rs (Ubuntu 26.04's sudo). Questions take their defaults. To answer them, run: sudo bash -c \"\$(curl -fsSL <bootstrap.sh URL>)\" -- <arguments>" >&2
  export SWG_TTY_WARNED=1
fi

# ───────────────────────── config (env or flags) ─────────────────────────
# Snapshot which of these the CALLER actually provided, BEFORE any default is applied. The .env import below
# skips a key that is already set ("an explicit flag/env wins over the stored value") — but a non-empty DEFAULT
# assigned here is indistinguishable from an explicit one, so every defaulted key was silently un-importable and
# reverted to its default on a re-install or on the node stage of a master convert. PANEL_PORT only escaped
# because its default is empty. Observed: the panel stage wrote SUB_PORT=2087, the node stage rewrote it 8444.
for _k in PANEL_URL NODE_TOKEN NODE_ENDPOINT PANEL_USER PANEL_PASSWORD PANEL_DOMAIN PANEL_PORT PANEL_BASE \
          PANEL_LOCAL_PORT SUB_PORT SUB_DOMAIN PANEL_BIND SUB_BIND SUB_TRUST_XFF CONSOLE_PORT CONSOLE_BIND \
          NODE_IFACE NODE_IFACES NODE_LISTEN_PORT NODE_ADDRESS NODE_MTU NODE_PLAIN_WG NODE_NET TURN_MANAGE DNS TLS_VERIFY \
          TLS_FINGERPRINT ACME_EMAIL CF_TOKEN CF_ORIGIN_TOKEN; do
  eval "_GIVEN_$_k=\"\${$_k:-}\""
done
# bootstrap.sh exports `-endpoint` as ENDPOINT_IP (the bare-metal name); it becomes NODE_ENDPOINT below, so it is
# just as explicit. Missing here, a re-install's .env import quietly put the OLD endpoint back over it.
_GIVEN_NODE_ENDPOINT="${NODE_ENDPOINT:-${ENDPOINT_IP:-}}"
# ⚠️ …AND A FLAG IS AN EXPLICIT VALUE TOO. The snapshot above runs before the flags are parsed, so every value
# given as a flag (-domain, -port, -user, -base, -endpoint, …) looked "not given", and the .env import replaced it
# with the stored one: re-installing with `-domain 10.0.2.15` kept serving the old address and issued the new
# certificate for it. The flag parser records what it sets through _flag, below.
_flag(){ printf -v "$1" '%s' "$2"; printf -v "_GIVEN_$1" '%s' "$2"; }
PROFILE="${PROFILE:-host}"
ROLE="${ROLE:-}"                        # master | host — asked in Step 1 when the entry is `host`.
                                        # master ⇒ master compose profile (panel + a co-located,
                                        # auto-enrolled node container); mirrors bare-metal master.
BUILD="${BUILD:-false}"                 # true = build images from source (stages full context); default pulls from GHCR
INSTALL_DIR="${SWG_DOCKER_DIR:-/opt/swg-panel-docker}"
# Panel
PANEL_PASSWORD="${PANEL_PASSWORD:-}"
PANEL_USER="${PANEL_USER:-admin}"
PANEL_DOMAIN="${PANEL_DOMAIN:-}"        # host/IP only; a full URL (host[:port][/subpath]) is parsed in Step 1
PANEL_BASE="${PANEL_BASE:-}"            # optional subpath mount, e.g. /swg (also derivable from the URL)
PANEL_HOST_NOPORT=""; URL_PORT=""; _port_ours=""       # filled by parse_panel_url
TLS="${TLS:-}"                         # letsencrypt|cloudflare|cf15|selfsigned|none (blank = ask)
ACME_EMAIL="${ACME_EMAIL:-}"           # account email for letsencrypt/cloudflare
CF_TOKEN="${CF_TOKEN:-}"               # cloudflare DNS-01: API token with Zone:DNS:Edit + Zone:Read
CF_ORIGIN_TOKEN="${CF_ORIGIN_TOKEN:-${CF_ORIGIN_KEY:-}}"  # cf15: API token with Zone:SSL and Certificates:Edit
PANEL_PORT="${PANEL_PORT:-}"           # host-published port; blank = derive from URL, else 443 (Step 1)
PANEL_LOCAL_PORT="${PANEL_LOCAL_PORT:-8088}"   # dedicated STABLE plain-HTTP loopback port a co-located node dials (a public flip never moves it)
SUB_PORT="${SUB_PORT:-8444}"           # swg-sub host port (bound to loopback in reverse-proxy/TLS=none mode)
CONSOLE_PORT="${CONSOLE_PORT:-8445}"   # the OPERATOR CONSOLE's own port when Settings → Panel URL moves it off the public one (host port == container port)
CONSOLE_BIND="${CONSOLE_BIND:-127.0.0.1}"   # loopback by default: reached over an SSH tunnel, nothing new exposed. 0.0.0.0/a host IP publishes it
SUB_DOMAIN="${SUB_DOMAIN:-}"           # subscription page hostname, for the printed reverse-proxy config (TLS=none)
PANEL_BIND="${PANEL_BIND:-0.0.0.0}"    # host bind for the panel publish; 127.0.0.1 in reverse-proxy mode
SUB_BIND="${SUB_BIND:-0.0.0.0}"        # host bind for the swg-sub publish; 127.0.0.1 in reverse-proxy mode
SUB_TRUST_XFF="${SUB_TRUST_XFF:-0}"    # swg-sub trusts X-Forwarded-For (set to 1 behind a reverse proxy)
# Node
PANEL_URL="${PANEL_URL:-}"
NODE_TOKEN="${NODE_TOKEN:-}"
NODE_NAME="${NODE_NAME:-}"             # local node's name in the panel (master); blank = this host's hostname
PUSH_NAME=""                           # node-profile re-install: a changed box name to push via /api/node/rename
NODE_COLOR="${NODE_COLOR:-#34d399}"   # local node's swatch in the panel (master); bare-metal's first palette colour
NODE_ENDPOINT="${NODE_ENDPOINT:-${ENDPOINT_IP:-}}"
NODE_IFACE="${NODE_IFACE:-}"           # bootstrap interface name; blank = no bootstrap interface (manage from the panel)
NODE_IFACES="${NODE_IFACES:-}"         # several interfaces: "name:port:addr[:proto],…"
NODE_LISTEN_PORT="${NODE_LISTEN_PORT:-51820}"
NODE_ADDRESS="${NODE_ADDRESS:-10.8.0.1/24}"
NODE_MTU="${NODE_MTU:-1280}"           # interface MTU; 1280 leaves headroom for turn-proxy obfuscation
NODE_PLAIN_WG="${NODE_PLAIN_WG:-}"     # yes = plain WireGuard; blank/no = AmneziaWG v2 (Step 2 sets it)
NODE_NET="${NODE_NET:-}"               # host (default) | bridge — docker networking for the node (-net)
TURN_MANAGE="${TURN_MANAGE:-}"         # panel (default) | manual — manage turn-proxies from the panel (mounts docker.sock) (-turn-manage)
TLS_VERIFY="${TLS_VERIFY:-}"           # yes/no; blank = ask (node profile) / default no
TLS_FINGERPRINT="${TLS_FINGERPRINT:-}" # optional: pin panel cert sha256 (auto-set for self-signed panels)
DNS="${DNS:-1.1.1.1}"

DRYRUN=false
ARGS=("$@"); for a in "${ARGS[@]+"${ARGS[@]}"}"; do [ "$a" = "--dry-run" ] && DRYRUN=true; done
PREFIX=""; $DRYRUN && PREFIX="$(pwd)/dryrun"
_WROTE=wrote; $DRYRUN && _WROTE="would write"   # a dry run writes the preview copy, not the file it names (1.8.8 deferred #13)

c(){ printf '\033[%sm' "$1"; }
# data-entry spacing primitives (lib/common.sh is sourced later in this script, but info/warn above use these) —
# redefined identically when common.sh loads. See common.sh for the model.
_SWG_NL=""; _pnl(){ echo; _SWG_NL=1; }; _nlguard(){ _SWG_NL=""; }
info(){ _nlguard; echo "${C_BLUE}▸${RESET} ${BOLD}$*${RESET}"; }   # ▸ light-blue, bold (universal action flag)
# print the sha256 hex of the panel's TLS cert (unverified fetch), or nothing — matches the node's `fingerprint`
_docker_panel_fp(){ python3 - "$1" <<'PY' 2>/dev/null || true
import ssl,socket,hashlib,sys,urllib.parse
r=sys.argv[1]; u=urllib.parse.urlparse(r if '://' in r else 'https://'+r)
host=u.hostname; port=u.port or 443
ctx=ssl._create_unverified_context()
with socket.create_connection((host,port),timeout=6) as s:
    with ctx.wrap_socket(s,server_hostname=host) as ss:
        der=ss.getpeercert(True)
if der: print(hashlib.sha256(der).hexdigest())
PY
}
sub(){  _nlguard; echo "${C_BL}::${RESET} $*"; }                    # :: blue sub-item / progress detail
ok(){   _nlguard; echo "${C_GREEN}✓${RESET} $*"; }
warn(){ _nlguard; echo "${C_BROWN}!${RESET} $*" >&2; }
die(){  echo "${C_RED}✗ $*${RESET}" >&2; exit 1; }
have(){ command -v "$1" >/dev/null 2>&1; }
run(){ if $DRYRUN; then echo "    [skip] $*"; else "$@"; fi; }
detect_public_ip(){ local ip; ip="$(ip -4 route get 1.1.1.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p' | sed -n 1p || true)"
  case "$ip" in 127.*) ip="";; esac                                                   # never the loopback — it's not reachable by clients
  [ -z "$ip" ] && ip="$(hostname -I 2>/dev/null | tr ' ' '\n' | grep -vE '^127\.' | sed -n 1p || true)"
  printf '%s' "$ip"; }
ask_tty(){ local v p="$1" d="${2:-}"   # prompt on the terminal (curl|bash keeps a tty); else use default
  # NB: this runs in a $() subshell (ask_yn_tty captures it), so it can only READ _SWG_NL, not set it — hence just
  # a flag-aware LEADING blank; the following step/helper supplies the trailing blank (its own leading, flag clear).
  [ -n "${_SWG_NL:-}" ] || printf '\n' 2>/dev/null >/dev/tty || true
  # A terminal that cannot be READ (swg_tty_ok — sudo-rs's background) prints no prompt it will not answer: the line says
  # the default was taken, on the terminal like the prompt would have been, and the value goes back as before.
  if swg_tty_ok && printf '  %s%s: ' "$p" "${d:+ [$d]}" 2>/dev/null >/dev/tty && IFS= read -r v 2>/dev/null <"${SWG_TTY:-/dev/tty}"; then printf '%s' "${v:-$d}"
  else printf '  %s: %s  (no terminal — default taken)\n' "$p" "${d:-(blank)}" 2>/dev/null >/dev/tty || true; printf '%s' "$d"; fi; }
ask_yn_tty(){ local v p="$1" d="${2:-n}"   # y/n on the tty -> echoes yes|no (default when blank / no tty)
  v="$(ask_tty "$p ($([ "$d" = y ] && echo 'Y/n' || echo 'y/N'))" "")"
  case "${v:-$d}" in [Yy]*) printf yes;; *) printf no;; esac; }
rand_pw(){ head -c12 /dev/urandom | base64 | tr -d '/+=' | cut -c1-16; }
# Is there a terminal to ask on? `sudo bash -c "$(curl …)"` keeps one (/dev/tty) — `curl | sudo bash` under sudo-rs does not
# (swg_tty_ok, above); `setsid … </dev/null`, cron and CI do not.
# ⚠️ Without it every `read … </dev/tty` below printed a raw "line 216: /dev/tty: No such device or address" into an
# unattended log — the redirection fails before the read runs, so a trailing 2>/dev/null never covered it. Probe once.
HAVE_TTY=no; swg_tty_ok && HAVE_TTY=yes
# the value of KEY in an .env file, as compose reads it: first KEY= line, an unquoted value's inline ` # comment`
# dropped, surrounding quotes stripped. ⚠️ Reading the raw line fed the comment back in as part of the value: every
# re-install wrote `CONSOLE_PORT=8445   # …   # …` with one more copy of its comment than the last.
_env_val(){ local v; v="$(sed -n "s/^$1=//p" "$2" 2>/dev/null | sed -n 1p)"
  case "$v" in \"*|\'*) ;; *) v="$(printf '%s' "$v" | sed 's/[[:space:]]\{1,\}#.*$//')";; esac
  v="${v%"${v##*[![:space:]]}"}"; v="${v%\"}"; v="${v#\"}"; printf '%s' "$v"; }

# ── styling shared with the bare-metal installers (same palette + bold ▸ headers) ──
if { [ -t 1 ] || [ -n "${SWG_FORCE_COLOR:-}" ]; } && [ -z "${NO_COLOR:-}" ]; then BOLD=$'\033[1m'; RESET=$'\033[0m'; C_BLUE=$'\033[38;5;39m'; C_GREEN=$'\033[32m'; C_GREY=$'\033[90m'; C_CYAN=$'\033[36m'; C_RED=$'\033[31m'; C_YEL=$'\033[33m'; C_BL=$'\033[38;5;33m'; C_BROWN=$'\033[38;5;130m'
else BOLD=""; RESET=""; C_BLUE=""; C_GREEN=""; C_GREY=""; C_CYAN=""; C_RED=""; C_YEL=""; C_BL=""; C_BROWN=""; fi
b(){ printf '%s%s%s' "$BOLD" "$*" "$RESET"; }
bb(){ printf '%s%s%s%s' "$BOLD" "$C_BLUE" "$*" "$RESET"; }   # bold + blue (handoff URL / login)
col(){ local _c="$1"; shift; printf '%s%s%s' "$_c" "$*" "$RESET"; }
menu(){ printf '  %s\n      %s\n\n' "$1" "$2"; }
key(){  printf '%s[%s]%s%s'   "$C_BLUE"        "$1" "$2" "$RESET"; }   # whole label blue:        key  l 'etsencrypt'           → [l]etsencrypt
keyd(){ printf '%s%s[%s]%s%s' "$BOLD" "$C_BLUE" "$1" "$2" "$RESET"; }   # default label bold+blue: keyd l 'etsencrypt (default)'  → [l]etsencrypt (default)
keyg(){ printf '%s[%s]%s%s'   "$C_GREY"        "$1" "$2" "$RESET"; }   # de-emphasised label grey:  keyg n 'one'                → [n]one
STEP="${STEP_BASE:-1}"; step(){ [ -n "${_SWG_NL:-}" ] || echo; _SWG_NL=""; echo "$(b "Step $STEP. $1")${2:+   $2}"; STEP=$((STEP+1)); }   # skip the leading blank when a prompt already printed one
writef(){ local p="$1" m="${2:-644}" full="$PREFIX$1"; mkdir -p "$(dirname "$full")"; cat > "$full"; chmod "$m" "$full" 2>/dev/null || true; ok "${_WROTE:-wrote} $p ($m)"; }
ask(){ local v p="$1" d="${2:-}"; echo
  if [ "$HAVE_TTY" = yes ]; then read -rp "  $p${d:+ [$(col "$C_BLUE" "$d")]}: " v <"${SWG_TTY:-/dev/tty}" || v=""; else v=""; _notty "$p" "$d"; fi
  printf -v "$3" '%s' "${v:-$d}"; }
# no terminal: say which answer was taken for the prompt that could not be shown, so an unattended log still reads
_notty(){ printf '  %s: %s  %s\n' "$1" "$(b "${2:-(blank)}")" "(no terminal — default taken)"; }
# …and an answer already in hand: the prompt helpers returned on it silently, so an unattended install printed "Step 3.
# Node name for THIS box" with nothing under it (1.8.8 qualification, round 4 — the bare installers say it since
# 4c809a4). <prompt> <value> <var>: a value this re-install read back from .env is named as that, not as given.
_given(){ local g="_GIVEN_$3" src="given — not asked"
  { declare -p "$g" >/dev/null 2>&1 && [ -z "${!g:-}" ]; } && src="kept from $INSTALL_DIR/.env — not asked"
  printf '  %s: %s  %s\n' "$1" "$(b "${2:-(blank)}")" "($src)"; }
v_ip(){ printf '%s' "$1" | grep -cE '^([0-9]{1,3}\.){3}[0-9]{1,3}$' >/dev/null || return 1; local o; for o in ${1//./ }; do [ "$o" -le 255 ] 2>/dev/null || return 1; done; }
v_host(){ v_ip "$1" && return 0; case "$1" in ""|*" "*|*[!a-zA-Z0-9.-]*) return 1;; *) return 0;; esac; }
v_port(){ case "$1" in ""|*[!0-9]*) return 1;; esac; [ "$1" -ge 1 ] && [ "$1" -le 65535 ]; }
port_free(){ have ss || return 0; [ -z "$(ss -lnuH "sport = :$1" 2>/dev/null)" ]; }   # UDP port not already bound
panel_owns_port(){ have docker || return 1; docker port swg-panel 2>/dev/null | sed 's/.*-> //' | grep -cE ":$1\$" >/dev/null; }   # host port $1 is published by OUR swg-panel container (re-install) → not a real conflict
v_freeport(){ v_port "$1" && port_free "$1"; }
# smart default ports: first install offers the base; later ones offer (highest used OF THAT KIND)+1, then
# the next host-free port. turn = TP_LISTEN record; wg/awg = ListenPort across persisted confs + this session's spec.
turn_default_port(){ detect_turn; local hi=0 lis p; if [ "${#TP_LISTEN[@]}" -gt 0 ]; then for lis in "${TP_LISTEN[@]}"; do p="${lis##*:}"; case "$p" in ''|*[!0-9]*) :;; *) [ "$p" -gt "$hi" ] && hi="$p";; esac; done; fi; [ "$hi" -gt 0 ] && next_free_port $((hi+1)) || next_free_port 56000; }
v_cfport(){  case "$1" in 443|2053|2083|2087|2096|8443) return 0;; *) return 1;; esac; }  # ports Cloudflare's proxy forwards (HTTPS)
# 0 iff $1 is a public, routable IPv4 literal (excludes RFC1918 / loopback / link-local / CGNAT) — gates letsencrypt-ip
ip_public(){ case "$1" in *[!0-9.]*|*.*.*.*.*|*..*) return 1;; *.*.*.*) ;; *) return 1;; esac
  local a b; a="${1%%.*}"; b="${1#*.}"; b="${b%%.*}"
  case "$a" in
    0|10|127) return 1;;
    172) case "$b" in 1[6-9]|2[0-9]|3[01]) return 1;; esac;;
    192) case "$b" in 168) return 1;; esac;;
    169) case "$b" in 254) return 1;; esac;;
    100) case "$b" in 6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7]) return 1;; esac;;
  esac
  return 0; }
# 0 iff cert file $1 is valid for host $2 (host appears as a SAN DNS/IP or the CN) — gates 'reuse' of a cert.
cert_covers_host(){ local cert="$1" host="$2" txt
  [ -s "$cert" ] && command -v openssl >/dev/null 2>&1 || return 1
  txt="$( { openssl x509 -in "$cert" -noout -ext subjectAltName; openssl x509 -in "$cert" -noout -subject; } 2>/dev/null || true)"
  if printf '%s' "$txt" | grep -cE "(DNS:|IP Address:|CN ?= ?)${host//./\\.}(\$|[^0-9A-Za-z.-])" >/dev/null; then return 0; fi
  return 1; }
# 0 iff cert file $1 is SELF-SIGNED (issuer == subject) — the same test as docker/entrypoint.sh's cert_is_selfsigned.
# openssl's `issuer=`/`subject=` labels are stripped, else the two strings always differ.
cert_is_selfsigned(){ local i s; [ -s "$1" ] && command -v openssl >/dev/null 2>&1 || return 1
  i="$(openssl x509 -in "$1" -noout -issuer 2>/dev/null | sed 's/^issuer= *//')"
  s="$(openssl x509 -in "$1" -noout -subject 2>/dev/null | sed 's/^subject= *//')"
  [ -n "$i" ] && [ "$i" = "$s" ]; }
v_name(){    case "$1" in ""|*[!a-zA-Z0-9_-]*) return 1;; esac; [ "${#1}" -le 40 ]; }   # panel node name for this box (mirrors bare-metal)
# v_iface/v_subnet/v_hostport + next_free_port now in lib/common.sh
v_url(){     case "$1" in ""|*" "*) return 1;; esac
             local h="${1#http://}"; h="${h#https://}"; h="${h%%/*}"; h="${h%%:*}"; v_host "$h"; }
v_httpsurl(){ case "$1" in https://*|http://*) v_host "$(x="${1#http://}"; x="${x#https://}"; x="${x%%/*}"; printf '%s' "${x%%:*}")";; *) v_host "$(x="${1%%/*}"; printf '%s' "${x%%:*}")";; esac; }   # no scheme ok → https:// is prepended after the prompt
v_token(){   [ -n "$1" ] && [ "${#1}" -ge 8 ]; }
# parse_panel_url <input> -> PANEL_HOST_NOPORT, PANEL_BASE (subpath), URL_PORT  (same logic as bare-metal)
# A BARE PORT IS A PORT — the bare-metal installer's fix, and the same prompt lives here. `v_url 8443`
# is TRUE (digits are legal host characters), so answering the ":443 is in use" prompt with the port its
# own example suggests set the HOST to "8443", left the port alone, and reprinted the same message for
# ever. All-digits is judged as a port and nothing else, so an out-of-range one is an error rather than
# a hostname.
answer_to_url(){ # answer_to_url <answer> -> echoes a URL, or nothing if it is neither
  local a="$1"
  case "$a" in
    ''|*[!0-9]*) ;;
    *) v_port "$a" && { printf '%s:%s%s' "${PANEL_HOST_NOPORT:-localhost}" "$a" "${PANEL_BASE:-}"; return 0; }
       return 1;;
  esac
  if v_url "$a"; then printf '%s' "$a"; return 0; fi
  return 1
}

parse_panel_url(){ local u="$1" hostport rest
  u="${u#http://}"; u="${u#https://}"; u="${u%/}"
  hostport="${u%%/*}"; rest="${u#"$hostport"}"
  PANEL_BASE="$rest"; [ "$PANEL_BASE" = "/" ] && PANEL_BASE=""; PANEL_BASE="${PANEL_BASE%/}"
  case "$hostport" in
    *:*) PANEL_HOST_NOPORT="${hostport%%:*}"; URL_PORT="${hostport##*:}";;
    *)   PANEL_HOST_NOPORT="$hostport"; URL_PORT="";;
  esac; }
ask_choice(){ local p="$1" d="$2" var="$3" opts="$4" v o forced rc i
  if [ -n "${!var:-}" ]; then for o in $opts; do [ "${!var}" = "$o" ] && { _given "$p" "${!var}" "$var"; _pnl; return; }; done; fi
  while :; do
    if [ "$HAVE_TTY" = yes ] && read -rp "  $p [$(bb "$d")]: " v <"${SWG_TTY:-/dev/tty}"; then rc=0; else rc=1; v=""; [ "$HAVE_TTY" = yes ] || _notty "$p" "$d"; fi
    v="${v:-$d}"; forced=no; case "$v" in *' --force') v="${v% --force}"; v="${v%"${v##*[![:space:]]}"}"; forced=yes;; esac
    case "$v" in ""|*[!0-9]*) :;; *) i=1; for o in $opts; do [ "$i" = "$v" ] && { v="$o"; break; }; i=$((i+1)); done;; esac   # [N] -> the Nth option (1-indexed menus)
    for o in $opts; do [ "$v" = "$o" ] && { printf -v "$var" '%s' "$v"; _pnl; return; }; done
    [ "$forced" = yes ] && { warn "forcing: $v"; printf -v "$var" '%s' "$v"; _pnl; return; }
    [ $rc -ne 0 ] && die "‘$v’ is not one of: $opts"
    warn "‘$v’ isn't one of: $opts"; echo "  re-enter, or append ' --force' to use it anyway"
  done; }
ask_valid(){ local p="$1" d="$2" var="$3" fn="$4" hint="$5" v forced rc
  if [ -n "${!var:-}" ]; then "$fn" "${!var}" && { [ -n "${_SWG_NL:-}" ] || echo; _SWG_NL=""; _given "$p" "${!var}" "$var"; _pnl; return; }; fi
  [ -n "${_SWG_NL:-}" ] || echo; _SWG_NL=""
  while :; do
    if [ "$HAVE_TTY" = yes ] && read -rp "  $p${d:+ [$(col "$C_BLUE" "$d")]}: " v <"${SWG_TTY:-/dev/tty}"; then rc=0; else rc=1; v=""; [ "$HAVE_TTY" = yes ] || _notty "$p" "$d"; fi
    v="${v:-$d}"; forced=no; case "$v" in *' --force') v="${v% --force}"; v="${v%"${v##*[![:space:]]}"}"; forced=yes;; esac
    if "$fn" "$v"; then printf -v "$var" '%s' "$v"; _pnl; return; fi
    [ "$forced" = yes ] && { warn "forcing: $v"; printf -v "$var" '%s' "$v"; _pnl; return; }
    [ $rc -ne 0 ] && die "no valid value for ‘$p’"
    if declare -F "${fn}_why" >/dev/null 2>&1; then warn "$("${fn}_why" "$v")"; else warn "$hint"; fi
    echo "  re-enter, or append ' --force' to use it anyway"
  done; }

# ── turn-proxy (vk-turn-proxy) — host systemd service forwarding to the published wg port ──
# Each turn-proxy runs as a sibling CONTAINER (swg-turn-*); the installer only writes the record into
# ./data/node, which is bind-mounted into swg-node at /var/lib/swg-noded. swg-noded (SWG_TURN_RECORD)
# materialises it into containers on its first run and reports them to the panel.
TURN_RECORD="${TURN_RECORD:-$INSTALL_DIR/data/node/turn-proxy.json}"
MIGRATED_TURNS=""   # bare turn-proxy units migrate_baremetal_turns brought into the docker record → torn down at the switch
declare -A TP_LISTEN TP_CONNECT TP_WRAP
gen_wrap_key(){ $DRYRUN && { echo "GENERATED-ON-REAL-RUN"; return 0; }
  openssl rand -hex 32 2>/dev/null || head -c32 /dev/urandom | od -An -tx1 | tr -d ' \n'; }
turn_wrap_flags(){ local k; case "$1" in   # per-fork obfuscation flags (verified from each binary's -h)
  anton48)      k="$(gen_wrap_key)"; printf -- '-wrap-srtp -wrap-key %s' "$k";;
  samosvalishe) k="$(gen_wrap_key)"; printf -- '-wrap -wrap-key %s' "$k";;
  WINGS-N)      k="$(gen_wrap_key)"; printf -- '-wrap-mode on -wrap-key %s' "$k";;
  Moroka8)      k="$(gen_wrap_key)"; printf -- '-wrap -wrap-key %s' "$k";;   # verified from its README: -wrap -wrap-key
  *) printf '';; esac; }
detect_turn(){ TP_LISTEN=(); TP_CONNECT=(); TP_WRAP=(); local name lis con wk   # container model: read the RECORD
  [ -f "$TURN_RECORD" ] || return 0
  while IFS=$'\t' read -r name lis con wk; do
    [ -n "$name" ] && { TP_LISTEN[$name]="$lis"; TP_CONNECT[$name]="$con"; TP_WRAP[$name]="$wk"; }
  done < <(python3 - "$TURN_RECORD" 2>/dev/null <<'PY'
import json, sys
try: d = json.load(open(sys.argv[1])); tps = d.get("turn_proxies") or []
except Exception: tps = []
for t in (tps if isinstance(tps, list) else []):
    print("\t".join([str(t.get("service", "")), str(t.get("listen", "")), str(t.get("connect", "")), str(t.get("wrap_key", ""))]))
PY
) ; return 0; }   # a record line with an empty service would leave the loop non-zero → trips set -e at the bare callers
# One instance == one container (swg-turn-<fork>-<port>) so the SAME fork can run many times
# (2× wings, 3× samosvalishe, …) — each on its own port with its own wrap key.
install_turn_binary(){ local fork="$1" owner="$2" listen="$3" connect="$4" extra="$5" pin="${6:-}" port inst svc
  # CONTAINER model: don't install a host systemd unit or download here — just write the turn RECORD.
  # swg-noded materialises it into a sibling container (swg-turn-*) on its next start (it fetches the binary).
  # `listen` is what clients DIAL; `pin` the operator's "Listen on" (bind_ip), kept only when it is an address.
  port="${listen##*:}"; inst="$fork-$port"; svc="vk-turn-proxy-$inst"
  if $DRYRUN; then echo "    [skip] record turn-proxy $svc ($owner: $listen → $connect) in $TURN_RECORD"
  else
    mkdir -p "$(dirname "$TURN_RECORD")"
    python3 - "$TURN_RECORD" "$svc" "$owner" "$listen" "$connect" "$extra" "$pin" <<'PY' || { warn "couldn't write turn record"; return 0; }
import json, sys, re
p, svc, owner, listen, connect, extra, pin = sys.argv[1:8]
try:
    d = json.load(open(p)); tps = d.get("turn_proxies") if isinstance(d, dict) else None
    tps = tps if isinstance(tps, list) else []
except Exception:
    tps = []
tps = [t for t in tps if t.get("service") != svc]
m = re.search(r"-wrap-key[ =]+(\S+)", extra or "")
tps.append({"service": svc, "listen": listen, "connect": connect,
            "params": (extra or "").strip(), "wrap_key": (m.group(1) if m else ""), "owner": owner,
            **({"bind_ip": pin} if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", pin or "") else {})})
json.dump({"turn_proxies": tps}, open(p, "w"))
PY
  fi
  ok "configured turn-proxy $(col "$C_GREEN" "$inst") ($owner) — $listen → $connect (starts as a container on first run)"; }
# every wg/awg interface on this node as "<name> <listen-port> <proto>": persisted node-confs (AUTHORITATIVE
# ListenPort) first, then this session's NODE_IFACES additions not already on disk. Drives the turn-proxy
# forward-to picker so it lists ALL interfaces with their REAL ports — not just the bootstrap NODE_IFACE on a
# stale .env port (which is why a re-install showed only awg0:51820 + the new iface, missing wg2/wg4).
# the interface a turn-proxy forwards to: the node iface whose listen port matches the connect port (else empty)
fwd_iface_for(){ local cp="${1##*:}" nm pt; while read -r nm pt _; do [ -n "$nm" ] && [ "$pt" = "$cp" ] && { printf '%s' "$nm"; return 0; }; done <<< "$(node_iface_rows)"; return 0; }   # no match → empty + success (non-zero would trip set -e)
node_iface_rows(){
  local seen=" " c n pt pr e _ifs
  if [ -d "$INSTALL_DIR/data/node-confs" ]; then
    for c in "$INSTALL_DIR/data/node-confs/"*.conf; do [ -f "$c" ] || continue
      n="$(basename "$c" .conf)"
      pt="$(sed -n 's/^[[:space:]]*ListenPort[[:space:]]*=[[:space:]]*\([0-9]\{1,\}\).*/\1/p' "$c" | sed -n 1p)"
      if grep -qiE '^[[:space:]]*(Jc|Jmin|Jmax|S1|S2|H1|H2|H3|H4|I[1-5]|Itime)[[:space:]]*=' "$c"; then pr=awg; else pr=wg; fi
      case "$seen" in *" $n "*) :;; *) printf '%s %s %s\n' "$n" "${pt:-?}" "$pr"; seen="$seen$n ";; esac
    done
  fi
  if [ -n "${NODE_IFACES:-}" ]; then IFS=',' read -ra _ifs <<< "$NODE_IFACES"
    for e in "${_ifs[@]}"; do
      n="$(printf '%s' "$e"|cut -d: -f1)"; pt="$(printf '%s' "$e"|cut -d: -f2)"; pr="$(printf '%s' "$e"|cut -d: -f4)"
      [ "$pr" = wg ] || pr=awg; [ -n "$n" ] || continue
      case "$seen" in *" $n "*) :;; *) printf '%s %s %s\n' "$n" "${pt:-?}" "$pr"; seen="$seen$n ";; esac
    done
  fi
}
# one styled interface row (green name + proto + endpoint:port + address) for the manage-loop lists, matching the SUMMARY.
# queued spec for an interface from NODE_IFACES (name:port:addr:proto:ep), if any — so a just-queued iface
# (no conf written yet) still shows its real proto/port/address instead of guessing.
node_iface_spec(){ local n="$1" e _ifs; [ -n "${NODE_IFACES:-}" ] || return 1; IFS=',' read -ra _ifs <<< "$NODE_IFACES"
  for e in "${_ifs[@]}"; do [ "$(printf '%s' "$e" | cut -d: -f1)" = "$n" ] && { printf '%s' "$e"; return 0; }; done; return 1; }
iface_row(){ local n="$1" conf spec proto="" ep="" lp="" addr=""   # set -e safe; prefer a queued NODE_IFACES spec, else the conf
  is_sys_iface "$n" && return 0   # panel-managed mesh links are never shown in a user-facing interface list
  spec="$(node_iface_spec "$n" || true)"
  if [ -n "$spec" ]; then
    lp="$(printf '%s' "$spec" | cut -d: -f2)"; addr="$(printf '%s' "$spec" | cut -d: -f3)"
    proto="$(printf '%s' "$spec" | cut -d: -f4)"; [ "$proto" = wg ] || proto=awg   # empty field4 = awg (plain=="")
    ep="$(printf '%s' "$spec" | cut -d: -f5-)"
  else
    conf="$(find_iface_conf "$n" 2>/dev/null || true)"
    if [ -n "$conf" ]; then
      grep -qiE '^[[:space:]]*(Jc|Jmin|Jmax|S1|S2|H1|H2|H3|H4|I[1-5]|Itime)[[:space:]]*=' "$conf" 2>/dev/null && proto=awg || proto=wg
      lp="$(sed -n 's/^[[:space:]]*ListenPort[[:space:]]*=[[:space:]]*\([0-9]*\).*/\1/p' "$conf" 2>/dev/null | sed -n 1p || true)"
      addr="$(sed -n 's/^[[:space:]]*Address[[:space:]]*=[[:space:]]*\([0-9./]*\).*/\1/p' "$conf" 2>/dev/null | sed -n 1p || true)"
    fi
  fi
  [ -n "$proto" ] || case "$n" in awg*) proto=awg;; *) proto=wg;; esac   # no conf/spec → infer from the name (awg0 ⇒ AmneziaWG), not a blind wg
  [ -n "$ep" ] || ep="${NODE_ENDPOINT:-}"; case "$ep" in 127.*|"") ep="$(detect_public_ip 2>/dev/null || true)";; esac   # never show loopback as the public endpoint
  printf '    %s%s%s  %s%-10s%s  %s:%s  %s\n' "$C_GREEN" "$(printf '%-10s' "$n")" "$RESET" "$BOLD" "$(proto_label "$proto")" "$RESET" "${ep:-?}" "${lp:-?}" "${addr:-?}"; }
# turn-proxy forward-to value: accept an interface NAME (resolved to 127.0.0.1:<its listen port>) or a custom ip:port.
fwd_resolve(){ local n p x; while read -r n p x; do [ -n "$n" ] && [ "$n" = "$1" ] && { echo "127.0.0.1:$p"; return; }; done <<< "$(node_iface_rows)"
  [ -n "${NODE_IFACE:-}" ] && [ "$1" = "$NODE_IFACE" ] && { echo "127.0.0.1:${NODE_LISTEN_PORT:-51820}"; return; }; echo "$1"; }
# bare→docker convert: migrate THIS box's host turn-proxy systemd units → the docker turn RECORD (swg-noded
# materialises them as sibling containers). The exact mirror of install-node's migrate_docker_turns: runs in the
# turn step (node stage), lists them, asks "Transfer? (Y/n)", and copy-firsts — the bare units keep serving until
# the atomic switch tears them down (recorded in MIGRATED_TURNS). Decline ⇒ left on bare-metal (stopped at switch).
migrate_baremetal_turns(){
  [ "${SWG_CONVERT_DIR:-}" = convert-docker ] || return 0
  local units u svc owner lis con params envf exe inst pin
  units="$(ls /etc/systemd/system/vk-turn-proxy-*.service 2>/dev/null)" || true
  [ -n "$units" ] || return 0
  echo; info "Turn-proxies to migrate from the bare-metal node:"; echo
  # SWG_LISTEN is what the proxy BINDS (swg-noded turn_bind); what clients dial, when it differs, is SWG_DIAL — and the record
  # keeps the dialled host, as install-node.sh / convert.sh read it. The operator's "Listen on" (SWG_PIN) goes with it as bind_ip.
  for u in $units; do svc="$(basename "$u" .service)"; inst="${svc#vk-turn-proxy-}"; envf="/opt/vk-turn-proxy/$inst/turn.env"
    lis=""; con=""; [ -f "$envf" ] && { lis="$(sed -n 's/^SWG_DIAL=//p' "$envf" | sed -n 1p)"; [ -n "$lis" ] || lis="$(sed -n 's/^SWG_LISTEN=//p' "$envf" | sed -n 1p)"
                                        con="$(sed -n 's/^SWG_CONNECT=//p' "$envf" | sed -n 1p)"; }
    printf '    %s%s%s  %s → %s\n' "$C_GREEN" "$svc" "$RESET" "${lis:-?}" "${con:-?}"; done
  echo
  # Approach B: auto-carry — always migrate the existing turn-proxies (no prompt). New ones are created from the panel.
  for u in $units; do
    svc="$(basename "$u" .service)"; inst="${svc#vk-turn-proxy-}"; envf="/opt/vk-turn-proxy/$inst/turn.env"; pin=""
    if [ -f "$envf" ]; then
      lis="$(sed -n 's/^SWG_DIAL=//p' "$envf" | sed -n 1p)"; [ -n "$lis" ] || lis="$(sed -n 's/^SWG_LISTEN=//p' "$envf" | sed -n 1p)"
      pin="$(sed -n 's/^SWG_PIN=//p' "$envf" | sed -n 1p)"
      con="$(sed -n 's/^SWG_CONNECT=//p' "$envf" | sed -n 1p)"; params="$(sed -n 's/^SWG_PARAMS=//p' "$envf" | sed -n 1p)"
    else
      exe="$(sed -n 's/^ExecStart=//p' "$u" | sed -n 1p)"
      lis="$(printf '%s' "$exe" | sed -n 's/.*-listen[ =]\{1,\}\([^ ]*\).*/\1/p')"; con="$(printf '%s' "$exe" | sed -n 's/.*-connect[ =]\{1,\}\([^ ]*\).*/\1/p')"
      params="$(printf '%s' "$exe" | sed -n 's/.*-connect[ =]\{1,\}[^ ]*[[:space:]]*\(.*\)$/\1/p')"
    fi
    owner="$(sed -n 's/.*vk-turn-proxy (\([^)]*\)).*/\1/p' "$u" | sed -n 1p)"
    [ "$owner" = "samosvalishe/free-turn-proxy" ] && owner="hackdiaz-dev/free-turn-proxy"   # repo deleted 2026-10; hackdiaz-dev carries it on
    fork="${svc#vk-turn-proxy-}"; fork="${fork%-*}"
    install_turn_binary "$fork" "$owner" "$lis" "$con" "$params" "$pin"   # writes the docker turn RECORD (no host unit)
    MIGRATED_TURNS="${MIGRATED_TURNS:+$MIGRATED_TURNS }$svc"          # tear the bare unit down at the atomic switch
  done
}

# ───────────────────────── flags ─────────────────────────
while [ $# -gt 0 ]; do
  case "$1" in
    --profile)              PROFILE="${2:-host}"; shift 2 || shift;;
    master)                 PROFILE=master; ROLE=master; shift;; # bare-metal-style role word → master profile
    host|node|host-node)    PROFILE="$1"; shift;;          # bare positional profile (e.g. "docker node")
    -role|--role)           ROLE="${2:-}"; shift 2 || shift;;    # master|host — skips the Step 1 role prompt
    -pass|--pass|-password) _flag PANEL_PASSWORD "${2:-}"; shift 2 || shift;;
    -user|--user|-username) _flag PANEL_USER "${2:-}"; shift 2 || shift;;
    -domain|--domain)       _flag PANEL_DOMAIN "${2:-}"; shift 2 || shift;;
    -base|--base)           _flag PANEL_BASE "${2:-}"; shift 2 || shift;;
    -port|--port)           _flag PANEL_PORT "${2:-}"; PANEL_PORT_EXPLICIT=yes; shift 2 || shift;;
    -tls|--tls)             TLS="${2:-}"; shift 2 || shift;;
    -email|--email)         _flag ACME_EMAIL "${2:-}"; shift 2 || shift;;
    -cf-token|--cf-token)   _flag CF_TOKEN "${2:-}"; shift 2 || shift;;
    -cf-origin|--cf-origin) _flag CF_ORIGIN_TOKEN "${2:-}"; shift 2 || shift;;
    -key|--key|-token)      _flag NODE_TOKEN "${2:-}"; shift 2 || shift;;
    -host|--host|-url)      _flag PANEL_URL "${2:-}"; shift 2 || shift;;
    -endpoint|--endpoint)   _flag NODE_ENDPOINT "${2:-}"; shift 2 || shift;;
    -net|--net|--network)   _flag NODE_NET "${2:-}"; shift 2 || shift;;
    -turn-manage|--turn-manage) _flag TURN_MANAGE "${2:-}"; shift 2 || shift;;
    -verify|--verify)       _flag TLS_VERIFY "${2:-}"; shift 2 || shift;;
    -iface|--iface)         _flag NODE_IFACE "${2:-}"; shift 2 || shift;;
    -ifaces|--ifaces)       _flag NODE_IFACES "${2:-}"; shift 2 || shift;;
    --build)                BUILD=true; shift;;
    --dry-run)              shift;;
    *)                      shift;;
  esac
done
case "$PROFILE" in host|node|host-node|master) ;; *) die "profile must be host|node|master";; esac
[ "$PROFILE" = host-node ] && PROFILE=master                    # normalize the legacy alias
[ "$PROFILE" = master ] && ROLE=master                          # explicit master profile ⇒ master role
case "$ROLE" in ""|master|host) ;; *) die "role must be master|host";; esac
[ -n "$PANEL_BASE" ] && PANEL_BASE="/$(printf '%s' "$PANEL_BASE" | sed 's#^/*##; s#/*$##')"

[ "$(id -u)" = 0 ] || $DRYRUN || die "run as root (or use --dry-run)"
# (not "no Docker commands run": read-only probes such as `docker compose version` still do — nothing is pulled,
# created, started, stopped or written outside ./dryrun)
$DRYRUN && { info "DRY RUN — the .env renders under ./dryrun; nothing is installed, pulled, started or changed."; rm -rf "$PREFIX"; }
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$SRC/lib/common.sh"   # shared helpers: v_iface/v_subnet/v_hostport, next_free_port, dl_turn_bin
swg_result_begin   # SWG_RESULT_FILE: a new file's absolute path, in a directory this run can write (lib/common.sh)
# Refuse on a declaratively managed host BEFORE anything is written — the docker path laid down here would
# be invisible to the host's own tooling. Defined in lib/common.sh, above; a `--dry-run` still runs.
refuse_on_declarative_host 'services.swg-node = { enable = true; delivery = "container"; ... };   # or services.swg-panel'
# A docker PANEL runs in a container but uses HOST memory — a low-RAM/zero-swap host OOM-kills it on a resolve spike
# just like bare-metal. Provision swap on the HOST (never inside the container). Panel roles only; a node never resolves.
if [ "$PROFILE" != node ]; then ensure_swap; guard_second_panel docker; fi   # …and a bare-metal panel already live here would answer beside this one
$DRYRUN || seal_archives   # every recovery archive an earlier build left becomes root's alone (lib/common.sh, F90)
# docker re-install can be a node (POST to its panel), a host (host_proc file), or a master (BOTH) → one
# emit backend that fans out to whichever LC_* vars are set.
lc_emit_docker(){
  [ -n "${LC_TOKEN:-}" ] && [ -n "${LC_URL:-}" ] && lc_emit_post "$1" "${2:-}"
  [ -n "${LC_FILE:-}" ] && lc_emit_file "$1" "${2:-}"
  return 0; }

# Idempotent re-install: re-use the current .env's values (token, URL, login, interface defaults) so
# re-running keeps everything and the ./data state is untouched. To start fresh, run the uninstaller.
EXISTING_DOCKER=no; EXIST_TLS=""
if [ -f "$INSTALL_DIR/.env" ]; then
  EXISTING_DOCKER=yes
  # PANEL_LOCAL_PORT is here because the panel itself moves it (swg-netctl-docker set-local-port writes it to .env) —
  # a re-install that left it out put the co-located node back on 8088 behind the operator's back.
  for _k in PANEL_URL NODE_TOKEN NODE_ENDPOINT PANEL_USER PANEL_PASSWORD PANEL_DOMAIN PANEL_PORT PANEL_BASE \
            PANEL_LOCAL_PORT SUB_PORT SUB_DOMAIN PANEL_BIND SUB_BIND SUB_TRUST_XFF CONSOLE_PORT CONSOLE_BIND \
            NODE_IFACE NODE_IFACES NODE_LISTEN_PORT NODE_ADDRESS NODE_MTU NODE_PLAIN_WG NODE_NET TURN_MANAGE DNS TLS_VERIFY \
            TLS_FINGERPRINT ACME_EMAIL CF_TOKEN CF_ORIGIN_TOKEN; do
    _g="_GIVEN_$_k"; [ -n "${!_g:-}" ] && continue      # an explicit flag/env wins — checked against the PRE-DEFAULT snapshot
    _v="$(_env_val "$_k" "$INSTALL_DIR/.env")"
    # The CF creds land in *_SAVED (a prompt DEFAULT) instead of the live var — see install-host.sh: loading
    # them live made the prompt self-skip on a re-install, so a broken token was reused without a word.
    # TLS_FINGERPRINT likewise: it is the pin for the panel URL it was taken against, so ask_node_conn decides
    # whether it still applies (same URL, same certificate) instead of it riding along blindly.
    case "$_k" in CF_TOKEN|CF_ORIGIN_TOKEN|TLS_FINGERPRINT) [ -n "$_v" ] && printf -v "${_k}_SAVED" '%s' "$_v"; continue;; esac
    [ -n "$_v" ] && printf -v "$_k" '%s' "$_v"
  done
  EXIST_TLS="$(_env_val TLS "$INSTALL_DIR/.env")"   # for the 'reuse' TLS option (not auto-applied)
  # ⚠️ …BUT A NODE SYNCS WITH WHAT IT LEARNED. A transfer (another panel took the node over) or a re-point (its panel
  # moved) is written by swg-noded to data/node/panel-url / -token / -verify / -fp, and docker/node-entrypoint.sh reads
  # those AHEAD of the .env at every start — the .env still names the panel the node USED to sync with. A re-install
  # that went by the .env offered that OLD panel as the default, sent it the status posts with the old token, and
  # decided the pin against the old panel's certificate: a certificate changed THERE stopped the run (pin_kept_stop)
  # while the panel the node really uses was fine. A node re-install now starts from that panel — docker_node_panel
  # (lib/common.sh), read as update.sh, uninstall.sh and convert.sh read it; an explicit flag/env still wins.
  _EFF_URL=""; _LEARNED_MSG=""
  if [ "$PROFILE" = node ] && [ -z "${SWG_CONVERT_DIR:-}" ]; then
    docker_node_panel "$INSTALL_DIR"; _EFF_URL="$DNP_URL"
    if [ -n "$DNP_LEARNED" ]; then
      _envurl="$(_env_val PANEL_URL "$INSTALL_DIR/.env")"
      [ -n "${_GIVEN_PANEL_URL:-}" ]       || PANEL_URL="$DNP_URL"
      [ -n "${_GIVEN_NODE_TOKEN:-}" ]      || NODE_TOKEN="$DNP_TOKEN"
      [ -n "${_GIVEN_TLS_VERIFY:-}" ]      || TLS_VERIFY="$DNP_VERIFY"
      [ -n "${_GIVEN_TLS_FINGERPRINT:-}" ] || TLS_FINGERPRINT_SAVED="$DNP_FP"
      if [ "${DNP_URL%/}" != "${_envurl%/}" ]; then
        case " $DNP_LEARNED " in
          *" panel-token "*) _LEARNED_MSG="this node was transferred to $(b "$DNP_URL") — re-installing against that panel, not the .env's ${_envurl:-(blank)}";;
          *)                 _LEARNED_MSG="this node's panel moved to $(b "$DNP_URL") — re-installing against that address, not the .env's ${_envurl:-(blank)}";;
        esac
      elif [ "$DNP_TOKEN" != "$(_env_val NODE_TOKEN "$INSTALL_DIR/.env")" ]; then
        _LEARNED_MSG="this node was given a new key by its panel (a transfer) — re-installing with that key and its trust, not the .env's"
      fi
    fi
  fi
  # ⚠️ NOT DURING A CONVERT: there the .env is the one the conversion itself just staged, and "existing install …
  # to start fresh, uninstall first" described the conversion's own work as somebody else's install (1.8.8
  # qualification, bare → docker master: once per stage). convert.sh has already said what it staged.
  if [ -n "${SWG_CONVERT_DIR:-}" ]; then :
  elif [ "$PROFILE" = node ]; then
    info "Existing node install detected — keeping your interfaces + data.$([ "$HAVE_TTY" = yes ] && printf ' Press %s to keep each value' "$(b Enter)") (to start fresh, run the uninstaller first)."
    [ -n "$_LEARNED_MSG" ] && sub "$_LEARNED_MSG"
  else
    info "Existing docker install detected in $INSTALL_DIR — keeping your .env + ./data (token, login, interfaces). To start fresh, uninstall first."
  fi
fi

# RE-INSTALL: signal "re-installing" + arm the traps. Node → POST to the panel (+ re-baseline the server key); panel →
# flag the still-running container's host_proc. A re-install installs the latest → terminal is "re-installed and updated"
# (a convert keeps its own op via SWG_CONVERT_DIR). The box-name rename is pushed later, once ask_node_conn has it.
# ⚠️ A NODE RUN ARMS THIS ONLY ONCE ask_node_conn HAS DECIDED WHOM IT TRUSTS. It ran at the very start, before any prompt:
# the "reinstalling" POST went out with the kept .env's token to whatever answered at its URL (curl -k — the pin was not
# even loaded yet), and the key backups were deleted, all before the run compared the panel's certificate with its pin
# and "kept the old pin" (1.8.8 qualification, round 6). Now the decision comes first — a kept pin stops the run there
# (pin_kept_stop) — and the POST carries the node's trust (LC_VERIFY / LC_FP → panel_req). A panel or master run arms
# it at the start as before: its node reports to this box's own panel over loopback, where there is no pin to decide.
_lc_docker_arm(){
  if { [ "$EXISTING_DOCKER" = yes ] || [ -n "${SWG_CONVERT_DIR:-}" ] || ls "$INSTALL_DIR/data/node-confs/"*.conf >/dev/null 2>&1; } && ! $DRYRUN; then
    if [ -n "${NODE_TOKEN:-}" ] && [ -n "${PANEL_URL:-}" ]; then   # token from kept .env, -key recovery, or convert — any re-enroll posts the lifecycle
      # ⚠️ …TO A PANEL THAT CAN HEAR IT, AS A NODE. A panel-only install's NODE_TOKEN is the placeholder
      # `set-in-nodes-screen` — POSTed as a token it got a 401 after up to 6 s, and "couldn't reach the panel" twice. And
      # a panel install's own node (a master) reports to THIS box's docker panel: after an uninstall no swg-panel
      # container is running, and the re-install spent 6 s telling the removed panel it was "reinstalling" (1.8.8
      # qualification, q3). A node-profile run reports to its panel wherever that is, as before.
      if [ "$NODE_TOKEN" != set-in-nodes-screen ] \
         && { [ "$PROFILE" = node ] || docker ps --format '{{.Names}}' 2>/dev/null | grep -cx swg-panel >/dev/null; }; then
        LC_URL="$PANEL_URL"; LC_TOKEN="$NODE_TOKEN"; LC_VERIFY="${TLS_VERIFY:-no}"; LC_FP="${TLS_FINGERPRINT:-}"
        case "$PANEL_URL" in *//swg-panel|*//swg-panel/*|*//swg-panel:*)
          LC_URL="$(printf '%s' "$PANEL_URL" | sed -E "s#^(https?://)[^/]+#\1127.0.0.1:${PANEL_PORT:-443}#")"; LC_VERIFY=no; LC_FP="" ;; esac
      fi
      rm -rf "$INSTALL_DIR/data/node/iface-keys" 2>/dev/null || true
    fi
    # set the panel header file when a swg-panel container exists (re-install) OR will be created by THIS run
    # (a bare→docker host/master convert — the container reads data/lib/host_proc once compose brings it up, so the
    # 'converted-docker' terminal lands on the new panel's header). A node convert has no panel → no host_proc.
    # ...but NEVER for a node-profile op — a node's status belongs on its node tile (the POST above), not the panel
    # header. On a master box a swg-panel container exists, so guard the WHOLE condition with PROFILE != node (else a
    # plain `docker node` re-install would write "reinstalling" onto the panel header).
    if [ "$PROFILE" != node ] \
       && { docker ps -a --format '{{.Names}}' 2>/dev/null | grep -cx swg-panel >/dev/null || [ "${SWG_CONVERT_DIR:-}" = convert-docker ]; }; then
      mkdir -p "$INSTALL_DIR/data/lib" 2>/dev/null; LC_FILE="$INSTALL_DIR/data/lib/host_proc"
    fi
    _lcop="${SWG_CONVERT_DIR:-reinstall}"
    # SWG_LC_PARENT=1 ⇒ a parent convert (master = host+node) owns the lifecycle terminal, so don't lc_init here
    # (we'd emit a premature 'converted' when THIS sub-step exits, before the other half + the final summary).
    { [ "${SWG_LC_PARENT:-}" != 1 ] && { [ -n "${LC_TOKEN:-}" ] || [ -n "${LC_FILE:-}" ]; }; } && lc_init "$_lcop" lc_emit_docker
    [ -z "${SWG_CONVERT_DIR:-}" ] && LC_SUCCESS="reinstalled-updated"   # plain re-install → "re-installed and updated"…
    # …but only if the code actually changes. The image each container runs NOW, compared after `up` below: a same-image
    # re-install was labelled "re-installed and updated" on the panel (1.8.8 qualification) when nothing was updated.
    _IMG_BEFORE="$(docker inspect -f '{{.Name}} {{.Image}}' swg-panel swg-node 2>/dev/null | sort || true)"
  fi
}
[ "$PROFILE" = node ] || _lc_docker_arm

# bare→docker CONVERT: the panel login (pbkdf2) is already staged in data/etc/auth — never regenerate or
# overwrite it; show it as "unchanged" in the summary. (A fresh/re-install has no SWG_CONVERT_DIR.)
KEEP_AUTH=no; KEEP_CERT=no   # KEEP_CERT: ask_panel_tls keeps a fitting self-signed cert (never inherited from the environment)
if [ -n "${SWG_CONVERT_DIR:-}" ] && [ -f "$PREFIX$INSTALL_DIR/data/etc/auth" ]; then
  KEEP_AUTH=yes
  _au="$(cut -d: -f1 "$PREFIX$INSTALL_DIR/data/etc/auth" 2>/dev/null | sed -n 1p)"; [ -n "$_au" ] && PANEL_USER="$_au"
  PANEL_PASSWORD="(preserved)"
fi
# ⚠️ …AND A RE-INSTALL THAT DOESN'T KNOW THE PASSWORD KEEPS THE LOGIN IT HAS. uninstall.sh keeps data/ + .env for a
# later re-install but strips PANEL_PASSWORD from the .env (no plaintext password at rest) — so the re-install minted
# a random one, deleted the kept login and printed a "new login": the operator's own password stopped working and
# nothing said why (1.8.8 qualification: q3 uninstall → re-install). The login itself IS kept, in data/etc/auth; keep
# using it, as bare-metal does (install-host's KEEP_AUTH). A placeholder in .env is not a password either — re-applying
# "(preserved)" would make the placeholder the login. `-pass` still sets a new one; a real password in .env is still
# re-applied, as before.
KEPT_LOGIN=no
case "${PANEL_PASSWORD:-}" in ""|"(preserved)"|converted-login-preserved|unused-on-node-only) _pw_unknown=yes;; *) _pw_unknown=no;; esac
if [ "$KEEP_AUTH" != yes ] && [ "$PROFILE" != node ] && [ "$EXISTING_DOCKER" = yes ] && [ "$_pw_unknown" = yes ] \
   && [ -s "$INSTALL_DIR/data/etc/auth" ]; then
  KEEP_AUTH=yes; KEPT_LOGIN=yes
  _au="$(cut -d: -f1 "$INSTALL_DIR/data/etc/auth" 2>/dev/null | sed -n 1p)"; [ -n "$_au" ] && PANEL_USER="$_au"
  PANEL_PASSWORD="(preserved)"
  info "Keeping the existing panel login ($(b "$PANEL_USER")) — this re-install has no password for it (.env keeps none once the panel holds its login). Pass $(b -pass) to set a new one."
fi
# ⚠️ …AND ONE THAT KNOWS IT KEEPS IT TOO. A re-install whose .env still holds the real password re-applied it: deleted the
# login, wrote the same one back, and the summary called it a "new login — save the password now" and printed it (1.8.8
# qualification, round 4). The same user with a password the kept hash already verifies — from .env or given again —
# is the login in force: keep it, print nothing. A different password (-pass) is still applied, as asked.
if [ "$KEEP_AUTH" != yes ] && [ "$PROFILE" != node ] && [ "$EXISTING_DOCKER" = yes ] && [ "$_pw_unknown" = no ] \
   && [ -s "$INSTALL_DIR/data/etc/auth" ] \
   && [ "$(cut -d: -f1 "$INSTALL_DIR/data/etc/auth" 2>/dev/null | sed -n 1p)" = "$PANEL_USER" ] \
   && SWG_PW="$PANEL_PASSWORD" python3 - "$INSTALL_DIR/data/etc/auth" <<'PYPW' 2>/dev/null
import base64, hashlib, hmac, os, sys
try:
    _u, h = open(sys.argv[1]).readline().strip().split(":", 1)
    scheme, it, salt, dig = h.split("$")
    ok = scheme == "pbkdf2_sha256" and hmac.compare_digest(
        hashlib.pbkdf2_hmac("sha256", os.environ["SWG_PW"].encode(), base64.b64decode(salt), int(it)), base64.b64decode(dig))
except Exception:
    ok = False
sys.exit(0 if ok else 1)
PYPW
then
  # (not KEPT_LOGIN: that one ends the run with "…this re-install had none to set", and this one had it — round 5, q6)
  KEEP_AUTH=yes; PANEL_PASSWORD="(preserved)"
  info "Keeping the existing panel login ($(b "$PANEL_USER")) — its password is the one it already has. Pass a different one with $(b -pass) to change it."
fi
# ⚠️ …AND A PASSWORD GIVEN TO CHANGE THE LOGIN CHANGES IT, WHATEVER HAPPENS TO THE CERTIFICATE. The kept login was replaced
# only when the certificate was re-issued with it: a re-install that reused its certificate — the unattended default — kept
# the old login although -pass was given (the lines above promise "-pass to set a new one"), said nothing, and left the new
# password in .env in plain text for good (1.8.8 qualification, round 10, F91). A given password the kept login does not
# hold (the block above verified it) is applied now: the login file goes, the entrypoint writes the new one, the
# certificate stays as the TLS step decides, and the password leaves .env once the panel holds it (F88).
SET_GIVEN_PW=no
if [ "$KEEP_AUTH" != yes ] && [ "$PROFILE" != node ] && [ -n "${_GIVEN_PANEL_PASSWORD:-}" ] \
   && ! docker_pw_placeholder "$_GIVEN_PANEL_PASSWORD" && [ -s "$INSTALL_DIR/data/etc/auth" ]; then
  SET_GIVEN_PW=yes
  if $DRYRUN; then info "dry run — would set a new panel login ($(b "$PANEL_USER")): the password given with $(b -pass) is not the one it has"
  else info "Setting a new panel login ($(b "$PANEL_USER")) — the password given with $(b -pass) is not the one it has; it replaces it."; fi
fi
# A login minted anew leaves an Encryption Vault wrapped under the OLD password, and the panel asks to reconnect it only
# when this marker exists — install-host.sh's mk_auth_file and swg-passwd write the same one-word marker.
_vault_reset_marker(){ local s="$PREFIX$INSTALL_DIR/data/lib/subs"
  { [ -f "$s/vault.json" ] && [ -s "$s/vault.json" ] && [ ! -f "$s/vault.reset" ]; } || return 0
  printf 'reset\n' > "$s/vault.reset" 2>/dev/null && chmod 640 "$s/vault.reset" 2>/dev/null || true
  warn "an Encryption Vault is kept here, wrapped under the OLD panel password. Nothing was lost — at your next sign-in the panel will ask to reconnect it, with that old password or the encryption key you saved."; }

# ───────────────────────── per-profile requirements ─────────────────────────
# Compose interpolates the whole file (both services), so every referenced var must be
# non-empty even when its service isn't in the active profile — fill sane placeholders.
ask_panel_login(){   # Panel URL (identical look + parsing to bare-metal); login auto-generated
  step "Panel URL"
  echo
  echo "      Where the panel is reached — an IP, a host, or a host with a subpath to"
  echo "      live under an existing site (e.g. $(b 'vpn.example.com/swg'))."
  echo
  local def="${PANEL_DOMAIN:-$(detect_public_ip)}"; [ -z "$def" ] && def=localhost; local _url_ans _forced="" _pp _who
  # re-install (or -host): show the saved port/subpath in the default URL, e.g. host:8443/swg — not just the host
  # (only onto a BARE host — a -domain given as a whole URL already says its own port/subpath, and appending the
  # stored ones made `host:8443:2087`)
  if [ -n "${PANEL_DOMAIN:-}" ]; then case "$PANEL_DOMAIN" in *:*|*/*) ;; *)
    { [ -n "${PANEL_PORT:-}" ] && [ "$PANEL_PORT" != 443 ]; } && { def="$def:$PANEL_PORT"; _port_ours="$PANEL_PORT"; }
    [ -n "${PANEL_BASE:-}" ] && def="$def$PANEL_BASE";; esac
  fi
  # a domain the caller GAVE (-domain / PANEL_DOMAIN) is the answer — said, not asked; else (a re-install's .env value
  # or nothing) it is the prompt's default. It used to be asked either way, and with no terminal read "(no terminal —
  # default taken)" about a value that was given (1.8.8 qualification, round 4).
  if [ -n "${_GIVEN_PANEL_DOMAIN:-}" ]; then PANEL_DOMAIN="$def"; else PANEL_DOMAIN=""; fi
  ask_valid "Enter panel URL (https://…)" "$def" PANEL_DOMAIN v_url "enter a host or IP, optionally with a /subpath (e.g. vpn.example.com/swg)"
  while :; do
    parse_panel_url "$PANEL_DOMAIN"
    # is the port the panel will publish actually free on this host? (catches nginx/apache or a prior panel)
    _pp="${URL_PORT:-443}"
    if [ "${SWG_CONVERT_KILL_PANEL:-}" != 1 ] && [ "$_forced" != "$_pp" ] && ! $DRYRUN && have ss && [ -n "$(ss -lntH "sport = :$_pp" 2>/dev/null)" ] && ! panel_owns_port "$_pp"; then
      _who="$(ss -lntpH "sport = :$_pp" 2>/dev/null | grep -oE '"[^"]+"' | sed -n 1p | tr -d '"' || true)"
      echo; warn "port $(col "$C_YEL" ":$_pp") is already in use${_who:+ (by $(col "$C_YEL" "$_who"))} — the panel can't bind it"
      echo "    Give the panel its own port (e.g. $(b "${PANEL_HOST_NOPORT}:8443")), or stop whatever holds it."
      printf '  Enter a different URL, or type %s to publish on :%s anyway: ' "$(bb force)" "$_pp"
      read -r _url_ans 2>/dev/null <"${SWG_TTY:-/dev/tty}" || { _url_ans=force; echo "$(b force)  (no terminal — default taken)"; }   # said, not a blank line
      case "$(printf '%s' "$_url_ans" | tr -d '[:space:]')" in
        force|FORCE) _forced="$_pp";;
        "") :;;
        *) if _u="$(answer_to_url "$(printf '%s' "$_url_ans" | tr -d '[:space:]')")"; then PANEL_DOMAIN="$_u"
           else warn "‘$_url_ans’ is neither a port (1-65535) nor a host/URL — try again."; fi;;
      esac
      continue
    fi
    { [ -z "$URL_PORT" ] || v_cfport "$URL_PORT"; } && break   # no port or a Cloudflare-proxyable one → fine
    echo
    warn "Port $(col "$C_YEL" "$URL_PORT") is NOT a standard HTTPS port Cloudflare's proxy (orange cloud) forwards."
    echo "         Cloudflare proxies HTTPS only on: $(b '443, 2053, 2083, 2087, 2096, 8443')."
    echo "         Behind the orange cloud the panel on $URL_PORT is unreachable, so $(b cloudflare)/$(b cf15)"
    echo "         certificates won't work. ($(b letsencrypt)/$(b selfsigned) on a directly-reachable port is fine.)"
    echo
    printf '  To keep the port %s type %s, or enter a new URL to change: ' "$URL_PORT" "$(bb proceed)"
    read -r _url_ans 2>/dev/null <"${SWG_TTY:-/dev/tty}" || { _url_ans=proceed; echo "$(b proceed)  (no terminal — default taken)"; }   # said, not a blank line
    case "$(printf '%s' "$_url_ans" | tr -d '[:space:]')" in
      proceed|"") break;;                                           # keep the current port
      *) if _u="$(answer_to_url "$(printf '%s' "$_url_ans" | tr -d '[:space:]')")"; then PANEL_DOMAIN="$_u"   # adopt it; loop re-parses
         else warn "‘$_url_ans’ is neither a port (1-65535) nor a host/URL — try again."; fi ;;
    esac
  done
  PANEL_DOMAIN="$PANEL_HOST_NOPORT"; [ -z "$PANEL_DOMAIN" ] && PANEL_DOMAIN=localhost
  [ -n "$PANEL_BASE" ] && ok "panel will be served under subpath ${PANEL_BASE}/"
  # an explicit -port flag wins; otherwise the URL's :port wins (even over a stale value loaded from a
  # re-install's .env, so changing the URL to host:8443 actually moves the published port); else 443.
  if   [ "${PANEL_PORT_EXPLICIT:-no}" = yes ]; then :
  elif [ -n "$URL_PORT" ];                     then PANEL_PORT="$URL_PORT"
  else PANEL_PORT="${PANEL_PORT:-443}"; fi
  # admin+3 digits, like bare-metal (-user overrides) — never over a KEPT login's own user name, even one that is "admin"
  [ "$KEEP_AUTH" != yes ] && [ "${PANEL_USER:-admin}" = admin ] && PANEL_USER="admin$(( RANDOM % 900 + 100 ))"
  [ -z "$PANEL_PASSWORD" ] && PANEL_PASSWORD="$(rand_pw)"   # auto-generated; pass -pass to set your own
  # ⚠️ A PLACEHOLDER IS NOT A PASSWORD. A .env holding "(preserved)" (a re-install's, and since round 9b every install's
  # once the panel holds its login) with no login left to keep would have made the placeholder the login. A new one.
  [ "$KEEP_AUTH" != yes ] && docker_pw_placeholder "$PANEL_PASSWORD" && PANEL_PASSWORD="$(rand_pw)"
  return 0   # never let a short-circuited && above make the function (and set -e) fail
}
ask_panel_tls(){     # TLS certificate (same look as bare-metal); issued INSIDE the container by acme.sh
  step "TLS certificate"
  echo
  # Panel URL shape decides the certs offered: domain → letsencrypt/cloudflare/cf15; public IP → letsencrypt-ip
  # (LE short-lived IP cert); private/bare → selfsigned/none only.
  local _url_is_domain=no _ip_public=no _opts _def _le _reuse_avail=no _w80 _ans80 _tn _tls_in="${TLS:-}"
  local _cur_cert="$INSTALL_DIR/data/etc/tls/fullchain.pem" _cur_key="$INSTALL_DIR/data/etc/tls/key.pem"
  case "$PANEL_DOMAIN" in *[a-zA-Z]*) case "$PANEL_DOMAIN" in *.*) _url_is_domain=yes;; esac;; esac
  [ "$_url_is_domain" = yes ] || { ip_public "$PANEL_DOMAIN" && _ip_public=yes; }
  local _lip _ss
  if   [ "$_url_is_domain" = yes ]; then _opts="letsencrypt cloudflare cf15 selfsigned none l c cf 15 15years 15cf s self n"; _def=l
  elif [ "$_ip_public" = yes ];     then _opts="letsencrypt-ip selfsigned none lip ip letsencrypt l s n"; _def=letsencrypt-ip
  else                                   _opts="selfsigned none s n";                                    _def=s; fi
  # offer 'reuse' ONLY if the existing cert actually covers this URL (host in its SAN/CN); a cert for a
  # different host/IP can't be reused here, so hide reuse and let the working default win (never two defaults).
  if [ "$EXISTING_DOCKER" = yes ] && [ -f "$INSTALL_DIR/data/etc/tls/fullchain.pem" ] \
     && cert_covers_host "$INSTALL_DIR/data/etc/tls/fullchain.pem" "$PANEL_DOMAIN"; then
    _reuse_avail=yes; _opts="reuse $_opts r"; _def=r
  fi
  # exactly ONE "(default)": reuse when offered, otherwise each branch's primary option carries it
  if [ "$_reuse_avail" = yes ]; then _le="$(key l 'etsencrypt')";            _lip="$(key l 'etsencrypt-ip')";            _ss="$(key s 'elfsigned')"
  else                               _le="$(keyd l 'etsencrypt (default)')"; _lip="$(keyd l 'etsencrypt-ip (default)')"; _ss="$(keyd s 'elfsigned (default)')"; fi
  while :; do
    _tn=0
    # ⚠️ A TLS the caller already GAVE (-tls / TLS=) is the answer — ask_choice returns on it without asking. The
    # menu used to print anyway, with "[r]euse (default) … it already covers <host>" over a run that then issued a
    # NEW certificate: a menu describing a choice nobody was offered. Say what was given instead.
    if [ -n "${TLS:-}" ] && _in "$TLS" "$_opts"; then
      :   # given: no menu — ask_choice below says which (and asks nothing)
    else
    [ "$_reuse_avail" = yes ] && { _tn=$((_tn+1)); menu "$(col "$C_BLUE" "[$_tn]") $(keyd r 'euse (default)')"    "Keep the existing $(b "${EXIST_TLS:-cert}") certificate — it already covers $(b "$PANEL_DOMAIN"), no re-issue (recommended for a re-install)"; }
    if [ "$_url_is_domain" = yes ]; then
      _tn=$((_tn+1)); menu "$(col "$C_BLUE" "[$_tn]") $_le"                                "Let's Encrypt cert via acme.sh HTTP-01 (publish port 80: -p 80:80)"
      _tn=$((_tn+1)); menu "$(col "$C_BLUE" "[$_tn]") $(key c 'loudflare') + letsencrypt"  "Let's Encrypt cert, validated via Cloudflare DNS-01 (no port 80) — needs a Zone:DNS:Edit+Read token"
      _tn=$((_tn+1)); menu "$(col "$C_BLUE" "[$_tn]") $(key 15 'years cloudflare')"        "Cloudflare Origin certificate, 15 years — ONLY valid behind Cloudflare's proxy (orange cloud); needs an API token (Zone → SSL and Certificates → Edit)"
      _tn=$((_tn+1)); menu "$(col "$C_BLUE" "[$_tn]") $(key s 'elfsigned')"                "OK for testing"
    elif [ "$_ip_public" = yes ]; then
      _tn=$((_tn+1)); menu "$(col "$C_BLUE" "[$_tn]") $_lip"                              "Trusted Let's Encrypt cert for this IP — short-lived (~6 days), auto-renews every 12h (publish :80 -p 80:80, direct/grey-cloud IP)"
      _tn=$((_tn+1)); menu "$(col "$C_BLUE" "[$_tn]") $(key s 'elfsigned')"                "Self-signed — the browser warns once (zero-maintenance, no port 80)"
    else
      _tn=$((_tn+1)); menu "$(col "$C_BLUE" "[$_tn]") $_ss"                                "Self-signed cert — the browser warns once (the realistic choice for an IP)"
    fi
    _tn=$((_tn+1)); menu "$(col "$C_GREY" "[$_tn]") $(keyg n 'one')"                     "plain HTTP — only behind a tunnel/reverse-proxy that terminates TLS"
    [ "$_url_is_domain" = yes ] || [ "$_ip_public" = yes ] || sub "Let's Encrypt needs a public domain or public IP — hidden because $(b "$PANEL_DOMAIN") is private / not routable."
    fi
    ask_choice "Select TLS certificate (number, letter or name)" "$_def" TLS "$_opts"
    if [ "$_ip_public" = yes ]; then   # on an IP menu every letsencrypt alias means the IP cert
      case "$TLS" in r) TLS=reuse;; l|ip|lip|letsencrypt|letsencrypt-ip) TLS=letsencrypt-ip;; s|selfsigned) TLS=selfsigned;; n|none) TLS=none;; esac
    else
      case "$TLS" in r) TLS=reuse;; l) TLS=letsencrypt;; c|cf) TLS=cloudflare;; 15|15years|15cf) TLS=cf15;; s|self) TLS=selfsigned;; n|none) TLS=none;; esac
    fi
    # letsencrypt('-ip') HTTP-01 needs host :80 — if it's taken (nginx/apache), make the user switch or force
    if { [ "$TLS" = letsencrypt ] || [ "$TLS" = letsencrypt-ip ]; } && ! $DRYRUN && have ss && [ -n "$(ss -lntH 'sport = :80' 2>/dev/null)" ]; then
      _w80="$(ss -lntpH 'sport = :80' 2>/dev/null | grep -oE '"[^"]+"' | sed -n 1p | tr -d '"' || true)"
      echo; warn "letsencrypt needs host port $(col "$C_YEL" ':80') for HTTP-01, but it's in use${_w80:+ (by $(col "$C_YEL" "$_w80"))} — issuance will fail"
      echo "    :80 is fixed by ACME (independent of the panel's port). Pick $(key c 'loudflare') (DNS-01), $(key 15 'years cloudflare'), $(key s 'elfsigned'), or $(key n 'one') — or $(bb force) to keep letsencrypt."
      printf '  Select another certificate, or type %s: ' "$(bb force)"
      read -r _ans80 2>/dev/null <"${SWG_TTY:-/dev/tty}" || _ans80=force
      _ans80="$(printf '%s' "$_ans80" | tr -d '[:space:]')"
      [ "$_ans80" = force ] && break
      case " $_opts " in *" $_ans80 "*) TLS="$_ans80";; *) TLS=""; warn "enter one of: $_opts — or 'force'";; esac
      continue
    fi
    case "$TLS" in
      letsencrypt|cloudflare|cf15)   # domain-only — warn + re-ask if the URL isn't a domain
        if [ "$_url_is_domain" != yes ]; then echo; warn "$(b "$TLS") needs a domain (FQDN), but the panel URL ($(b "$PANEL_DOMAIN")) is an IP. Pick $([ "$_ip_public" = yes ] && printf 'letsencrypt-ip, ')selfsigned or none, or re-run with a domain URL."; echo; TLS=""; continue; fi ;;
      letsencrypt-ip)                # public-IP-only — warn + re-ask otherwise
        if [ "$_ip_public" != yes ]; then echo; warn "$(b letsencrypt-ip) needs a public IP, but the panel URL is $(b "$PANEL_DOMAIN"). Pick $([ "$_url_is_domain" = yes ] && printf 'letsencrypt, ')selfsigned or none."; echo; TLS=""; continue; fi ;;
    esac
    break
  done
  if [ "$TLS" = reuse ]; then REUSE_TLS=yes; TLS="${EXIST_TLS:-selfsigned}"; ok "reusing the existing certificate (TLS mode: $(b "$TLS"))"; return 0; fi
  # ⚠️ A GIVEN `selfsigned` OVER A SELF-SIGNED CERT THAT ALREADY FITS KEEPS THAT CERT. Re-issuing it hands the panel a
  # NEW self-signed certificate, and every node that pinned the old one — a pin is how a node trusts a self-signed
  # panel — stops syncing with "tls fingerprint mismatch" until someone re-installs it. Measured in the 1.8.8
  # qualification: a docker master re-installed with TLS=selfsigned, and its docker node (q4) went dark. Nothing was
  # gained by it: the old cert already named the host. So only the cert FILES are spared (the login is re-applied as
  # before), only for a GIVEN mode — an operator who picks `selfsigned` from a menu that offered reuse is asking for a
  # new one — and only for a self-signed cert with its key: a CA cert, a cert for another host, or none at all, and
  # every other mode, behave exactly as before.
  case "$_tls_in" in s|self|selfsigned)
    if [ "$TLS" = selfsigned ] && [ "$EXISTING_DOCKER" = yes ] && [ -s "$_cur_key" ] \
       && cert_is_selfsigned "$_cur_cert" && cert_covers_host "$_cur_cert" "$PANEL_DOMAIN"; then
      KEEP_CERT=yes
      ok "keeping the existing self-signed certificate — it already covers $(b "$PANEL_DOMAIN"), so the nodes pinned to it keep syncing (remove $_cur_cert first to issue a new one)"
    fi;;
  esac
  case "$TLS" in
    letsencrypt) acme_email_take   # never asked (item 26, lib/common.sh); a kept .env's address is already in ACME_EMAIL
                 sub "letsencrypt validates over HTTP-01 — the installer publishes host port $(b 80) to the panel container for you (compose override, written below)";;
    letsencrypt-ip) warn "letsencrypt-ip issues a $(b 'short-lived (~6 day)') cert for the IP $(b "$PANEL_DOMAIN") — the container renews it every 12h; if renewal is down ~6 days the cert expires."
                 sub "Host port $(b 80) is published for you (compose override, written below); the IP must be reachable directly (grey-cloud / no proxy)."
                 acme_email_take;;
    # ask_SECRET for a token: ask_valid shows its default, and a saved token IS the default — on screen, and with no
    # terminal in the "(no terminal — default taken)" line of the install log (install-host.sh, same note)
    cloudflare)  ask_secret "Cloudflare API token (needs Zone:DNS:Edit + Zone:Read)" "${CF_TOKEN_SAVED:-}" CF_TOKEN v_cftoken "paste a scoped API token (40 chars)"
                 acme_email_take;;
    cf15)        warn "cf15 issues a Cloudflare Origin cert — it is ONLY trusted behind Cloudflare's proxy (orange cloud)."
                 if ! v_cfport "$PANEL_PORT"; then
                   warn "port $(col "$C_YEL" "$PANEL_PORT") is NOT one Cloudflare's proxy forwards (only 443, 2053, 2083, 2087, 2096, 8443) —"
                   warn "the panel would be unreachable through the orange cloud. Use one of those ports (or Cloudflare Spectrum), or grey-cloud the record and accept an untrusted direct cert."
                 fi
                 ask_secret "Cloudflare API token (Zone → SSL and Certificates → Edit)" "${CF_ORIGIN_TOKEN_SAVED:-}" CF_ORIGIN_TOKEN v_cforigin "paste a scoped API token — the legacy Origin CA Key is deprecated (sunset 2026-09-30)";;
    none)        # reverse proxy: keep the containers on loopback so ONLY the operator's own nginx/Caddy reaches them
                 PANEL_BIND=127.0.0.1; SUB_BIND=127.0.0.1; SUB_TRUST_XFF=1
                 { [ "${PANEL_PORT_EXPLICIT:-no}" != yes ] && [ "${PANEL_PORT:-443}" = 443 ]; } && PANEL_PORT=8088   # don't grab host :443 — your proxy needs it
                 sub "TLS=none → panel :$PANEL_PORT + swg-sub :$SUB_PORT bind 127.0.0.1; run your own reverse proxy (configs printed at the end)."
                 [ -z "$SUB_DOMAIN" ] && ask "Subscription page hostname for the reverse-proxy config (blank to fill in later)" "" SUB_DOMAIN;;
  esac
  return 0
}
# How this node trusts the panel's certificate: CA verification, or a PIN of a self-signed one (trust on first use).
# The decision a fresh install makes, shared with a re-install. $1 = the pin an earlier install recorded for THIS
# SAME panel URL, if any: it is kept while the panel still presents that certificate — and also while the panel
# can't be reached to say otherwise, because a panel outage during a node re-install must not cost the node its pin.
# A certificate that CHANGED is never taken silently (panel_pin_changed, lib/common.sh). Sets TLS_VERIFY / TLS_FINGERPRINT.
node_panel_trust(){ local _old="${1:-}" _tls_def=y _rc _fp=""
  if [ -n "$_old" ]; then
    $DRYRUN || _fp="$(_docker_panel_fp "$PANEL_URL")"
    # a pin carried from elsewhere (a bare node's config, a hand edit) may be `AB:CD:…` — swg-noded compares it with
    # the colons dropped and lower-cased, so compare it the same way (else the SAME cert reads as CHANGED)
    if [ -z "$_fp" ] || [ "$_fp" = "$(printf '%s' "$_old" | tr -d ':' | tr 'A-F' 'a-f')" ]; then
      TLS_FINGERPRINT="$_old"; TLS_VERIFY=no
      if [ -n "$_fp" ]; then ok "keeping the panel cert pin (sha256 ${_old:0:16}…) — the panel still presents that certificate"
      elif $DRYRUN;     then sub "keeping the panel cert pin (sha256 ${_old:0:16}…) — dry run, not re-checked against the panel"
      else warn "couldn't reach the panel to re-check its certificate — keeping the existing pin (sha256 ${_old:0:16}…)"; fi
      return 0
    fi
    # CHANGED: never taken silently — asked with a terminal (default no), refused without one (lib/common.sh). This
    # decided afresh with only a warning, i.e. re-pinned whatever answered (1.8.8 qualification, round 4). Refused, the
    # run stops right here — nothing changed, nothing sent (pin_kept_stop); a CA-valid new one is verified, not pinned.
    panel_pin_changed "$_old" "$_fp" "$PANEL_URL" || pin_kept_stop
    if [ "${PIN_TO_CA:-}" = yes ]; then TLS_VERIFY=yes; TLS_FINGERPRINT=""; else TLS_FINGERPRINT="$_fp"; TLS_VERIFY=no; fi
    return 0
  fi
  # Verify by DEFAULT (secure); auto-detect a self-signed panel so a fresh node never fails its first sync.
  if [ -n "$PANEL_URL" ]; then
    _rc=0; curl -sS --max-time 6 -o /dev/null "${PANEL_URL%/}/healthz" 2>/dev/null || _rc=$?   # capture rc WITHOUT letting set -e abort — a self-signed/unreachable panel (the case this block exists for) makes curl exit non-zero
    # only a genuine cert-verification failure (60/51) with -k then working means self-signed; a transient
    # error keeps the secure default (verify) rather than silently downgrading a real-CA panel.
    if { [ "$_rc" = 60 ] || [ "$_rc" = 51 ]; } && curl -sSk --max-time 6 -o /dev/null "${PANEL_URL%/}/healthz" 2>/dev/null; then
      if panel_cert_expired "$PANEL_URL"; then   # lib/common.sh
        # an EXPIRED real certificate: keep CA verification (see panel_cert_expired) — never pin it
        warn "The panel's TLS certificate has EXPIRED (or is not valid yet) — it is not self-signed, so this node keeps verifying it. It syncs as soon as the panel's certificate is renewed; renew it on the panel host."
      else
        _tls_def=n
      fi
    fi
  fi
  # SELF-SIGNED → PIN the panel cert (TOFU) so the sync is MITM-protected by default, instead of unverified.
  # Real-CA panels keep CA verification (a pin would break on cert renewal).
  if [ "$_tls_def" = n ] && [ -n "$PANEL_URL" ] && ! $DRYRUN; then
    _fp="$(_docker_panel_fp "$PANEL_URL")"
    if [ -n "$_fp" ]; then
      TLS_FINGERPRINT="$_fp"; TLS_VERIFY=no
      info "Panel cert is self-signed — pinning it (sha256 ${_fp:0:16}…) so a man-in-the-middle can't impersonate the panel."
    fi
  fi
  # A dry run detects a self-signed panel but does not pin it (above): its summary says the real run would, instead
  # of "certificate NOT verified" (1.8.8 qualification, round 5).
  if [ "$_tls_def" = n ] && [ -n "$PANEL_URL" ] && $DRYRUN; then _TLS_DRY_WOULD_PIN=1; fi
  [ -z "${TLS_FINGERPRINT:-}" ] && TLS_VERIFY="$(ask_yn_tty "Verify the panel's TLS certificate? (auto-detected default: $([ "$_tls_def" = y ] && echo yes || echo 'no — self-signed'))" "$_tls_def")"
  return 0
}
ask_node_conn(){     # NODE SETUP — panel connection (endpoint moved into the per-interface wg/awg step)
  # Panel connection — normally supplied by the install command's -host / -key flags.
  # On a re-install, ALWAYS re-prompt the URL + TLS (the panel may have moved / changed cert) with the
  # current value as the default; the TOKEN is reused silently (re-typing it is useless). Mirrors bare-metal.
  # CONVERT (the master's node step, or a standalone node convert): convert.sh passes the panel URL/token/verify
  # already — use them as-is, no prompts (a convert isn't a re-install; the operator confirmed at the convert's
  # proceed step). Keeps the master's node step identical to a standalone node convert (no extra re-install prompts).
  if [ -n "${SWG_CONVERT_DIR:-}" ] && [ -n "${PANEL_URL:-}" ]; then
    case "$PANEL_URL" in https://*|http://*) ;; *) PANEL_URL="https://$PANEL_URL";; esac
    [ -z "${TLS_VERIFY:-}" ] && TLS_VERIFY=no
    # a convert should STILL let you set this box's name in the panel (mirrors bare-metal install-host/master) —
    # fetch its current name + offer to change it; the rename is pushed via /api/node/rename below if changed.
    # the token goes only with the node's own trust (panel_req — never curl -k). ⚠️ A name the panel did not give is never
    # pushed as a default (install-node.sh, round 8): with no answer the hostname was offered and an unattended convert
    # renamed the node to it; only a name that differs from what was offered goes out.
    local _cur="" _wj _dflt _why=""
    if _wj="$(SWG_TOK="${NODE_TOKEN:-}" panel_req GET "${PANEL_URL%/}/api/node/whoami" "${TLS_VERIFY:-no}" "${TLS_FINGERPRINT:-}" 8 2>/dev/null)"; then
      _cur="$(printf '%s' "$_wj" | python3 -c 'import json,sys;print((json.load(sys.stdin).get("data") or {}).get("name") or "")' 2>/dev/null || true)"
      [ -n "$_cur" ] || _why="its answer named no node"
    else _why="${_wj:-no answer}"; fi
    step "Node name for THIS box"
    _dflt="${_cur:-${NODE_NAME:-$(hostname -s 2>/dev/null || hostname 2>/dev/null || echo node)}}"
    [ -n "$_cur" ] || info "the panel did not say what it calls this node (${_why}) — its name there is left as it is unless you type another"
    ask_valid "Node name for THIS box" "$_dflt" PUSH_NAME v_name "1–40 chars: letters, digits, - or _"
    [ "$PUSH_NAME" = "$_dflt" ] && PUSH_NAME=""
    return 0
  fi
  if [ "$EXISTING_DOCKER" = yes ]; then
    local _exurl="$PANEL_URL" _extls="$TLS_VERIFY" _exfp="${TLS_FINGERPRINT_SAVED:-}" _pinurl; PANEL_URL=""; TLS_VERIFY=""
    # the URL the stored pin was taken against is the STORED one — not $_exurl, which a -host flag already replaced —
    # and for a node that LEARNED its panel (a transfer or a re-point) the stored one is that learned address: the
    # node verified it under its trust before it took it (_EFF_URL, from docker_node_panel above)
    _pinurl="${_EFF_URL:-$(_env_val PANEL_URL "$INSTALL_DIR/.env")}"; case "$_pinurl" in http://*|https://*) ;; ?*) _pinurl="https://$_pinurl";; esac
    ask_valid "Panel URL (https://host[/subpath])" "$_exurl" PANEL_URL v_httpsurl "enter the panel's https:// URL (pass -host to skip this)"
    case "$PANEL_URL" in https://*) ;; http://*) _url_is_loopback "$PANEL_URL" || warn "panel URL is http:// — the key would travel in clear. Continue only if you know why.";; *) PANEL_URL="https://$PANEL_URL";; esac   # no scheme → default https://
    # ⚠️ THE PIN IS PART OF THE INSTALL, NOT A FRESH-INSTALL EXTRA. This branch used to ask a bare "verify? (y/N)"
    # defaulted from the stored TLS_VERIFY — which is `no` on EVERY pinned node, because a pin is how a self-signed
    # panel is trusted — and never looked at TLS_FINGERPRINT at all. An Enter (or no terminal) therefore rewrote the
    # .env with `TLS_VERIFY=no` and `TLS_FINGERPRINT=`: the node synced verifying nothing. Measured on a docker node
    # (q4, 1.8.8 qualification). Now: an explicit -verify / TLS_FINGERPRINT wins; a CA-verified node keeps verifying;
    # everything else goes through the same decision a fresh install makes, with the stored pin carried over while
    # it is still for this URL and the panel still presents it.
    if [ -n "${_GIVEN_TLS_VERIFY:-}" ] || [ -n "${_GIVEN_TLS_FINGERPRINT:-}" ]; then
      TLS_VERIFY="${_GIVEN_TLS_VERIFY:-no}"; TLS_FINGERPRINT="${_GIVEN_TLS_FINGERPRINT:-}"
    elif [ "${PANEL_URL#http://}" != "$PANEL_URL" ]; then
      TLS_VERIFY="${_extls:-no}"                    # plain http (a co-located node's loopback): no certificate to trust
    elif [ "$_extls" = yes ] && [ "${PANEL_URL%/}" = "${_pinurl%/}" ]; then
      TLS_VERIFY="$(ask_yn_tty "Verify the panel's TLS certificate?" y)"
      [ "$TLS_VERIFY" = yes ] || node_panel_trust   # declined CA verification → pin (or ask) rather than trust nothing
    else
      node_panel_trust "$([ "${PANEL_URL%/}" = "${_pinurl%/}" ] && printf '%s' "$_exfp")"
    fi
    # offer to change the box name shown in the panel (default = its current name); push via /api/node/rename
    local _cur   # the token goes only with the node's own trust (panel_req — never curl -k)
    _cur="$(SWG_TOK="${NODE_TOKEN:-}" panel_req GET "${PANEL_URL%/}/api/node/whoami" "${TLS_VERIFY:-no}" "${TLS_FINGERPRINT:-}" 8 2>/dev/null | python3 -c 'import json,sys;print((json.load(sys.stdin).get("data") or {}).get("name") or "")' 2>/dev/null || true)"
    if [ -n "$_cur" ]; then step "Box name on the panel"; ask_valid "Node name (shown in the panel)" "$_cur" PUSH_NAME v_name "1–40 chars: letters, digits, - or _"; [ "$PUSH_NAME" = "$_cur" ] && PUSH_NAME=""; fi
    return 0
  fi
  ask_valid "Panel URL (https://host[/subpath])" "$PANEL_URL" PANEL_URL v_httpsurl "enter the panel's https:// URL (pass -host to skip this)"
  ask_secret "Node enrollment key (from the Nodes screen)" "$NODE_TOKEN" NODE_TOKEN v_token "paste the key from Nodes → Add node (pass -key to skip this)"
  case "$PANEL_URL" in https://*) ;; *) _url_is_loopback "$PANEL_URL" || warn "panel URL is not https:// — the key would travel in clear. Continue only if you know why.";; esac
  if [ -z "$TLS_VERIFY" ] && [ -z "${TLS_FINGERPRINT:-}" ]; then node_panel_trust; fi
  return 0
}
# subnet (10.x.y.0/24) -> the server's interface address (10.x.y.1/24). Accepts either form as input.
server_addr(){ python3 -c "import ipaddress,sys;n=ipaddress.ip_network(sys.argv[1],strict=False);print('%s/%d'%(next(n.hosts()),n.prefixlen))" "$1" 2>/dev/null || echo "$1"; }
net_of(){      python3 -c "import ipaddress,sys;print(ipaddress.ip_network(sys.argv[1],strict=False))" "$1" 2>/dev/null || echo "$1"; }
# tunnel subnets already used on this node (persisted node-confs + queued NODE_IFACES) → so a new interface's
# default + validator never collide with an existing one (e.g. offering 10.13 when wg4 already has it).
node_used_subnets(){ local c a e _ifs
  if [ -d "$INSTALL_DIR/data/node-confs" ]; then
    for c in "$INSTALL_DIR/data/node-confs/"*.conf; do [ -f "$c" ] || continue
      a="$(sed -n 's/^[[:space:]]*Address[[:space:]]*=[[:space:]]*\([0-9./]*\).*/\1/p' "$c" 2>/dev/null | sed -n 1p)"; [ -n "$a" ] && net_of "$a"; done
  fi
  if [ -n "${NODE_IFACES:-}" ]; then IFS=',' read -ra _ifs <<< "$NODE_IFACES"
    for e in "${_ifs[@]}"; do a="$(printf '%s' "$e" | cut -d: -f3)"; [ -n "$a" ] && net_of "$a"; done
  fi; }
subnet_used(){ local s; s="$(net_of "$1")"; node_used_subnets | grep -cx "$s" >/dev/null; }
# default subnet = (highest used 10.X.0.0/24 second-octet)+1, then the next free above it (10.8 if none).
next_free_subnet(){ local hi=7 s o; while read -r s; do [ -n "$s" ] || continue; o="$(printf '%s' "$s" | cut -d. -f2)"; case "$o" in ''|*[!0-9]*) :;; *) [ "$o" -gt "$hi" ] && hi="$o";; esac; done <<< "$(node_used_subnets)"
  o=$((hi+1)); while [ "$o" -lt 255 ] && subnet_used "10.$o.0.0/24"; do o=$((o+1)); done; echo "10.$o.0.0/24"; }
v_subnet_free(){ v_subnet "$1" || return 1; subnet_used "$1" && return 1; return 0; }
# default interface index = (highest numeric suffix across existing names)+1 — so a new iface increments past the highest (awg3,wg4 → 5).
ask_node_iface(){    # WG/AWG interface (container-managed) + its endpoint; mirrors bare-metal
  step "WireGuard / AmneziaWG setup" "(this interface has its own endpoint IP)"
  echo
  echo "      The interface is brought up INSIDE the swg-node container from these values."
  echo "      Need several interfaces (each with its own endpoint) or custom AmneziaWG obfuscation?"
  echo "      set $(b NODE_IFACES) in $INSTALL_DIR/.env, or mount $(b /etc/swg-node/*.conf) (see $INSTALL_DIR/docker-compose.yml)."
  echo
  local _proto def_if d_if d_port d_addr d_ep
  d_if="$NODE_IFACE"; d_port="$NODE_LISTEN_PORT"; d_addr="$NODE_ADDRESS"; d_ep="${NODE_ENDPOINT:-$(detect_public_ip)}"
  menu "$(col "$C_BLUE" '[1]') $(keyd a 'mneziawg (default)')" "WireGuard with AmneziaWG obfuscation. Runs on the userspace amneziawg-go datapath built into the swg-node container."
  menu "$(col "$C_BLUE" '[2]') $(key w 'ireguard')"            "Plain WireGuard — no obfuscation, lowest overhead. Also runs via the container's amneziawg-go datapath (Amnezia params off)."
  ask_choice "Select the protocol you want to create (number, letter or name)" "a" _proto "a w awg wg amneziawg wireguard"
  case "$_proto" in w|wg|wireguard) NODE_PLAIN_WG=yes; def_if=wg0;; *) NODE_PLAIN_WG=no; def_if=awg0;; esac
  case "$d_if" in ""|awg0|wg0) d_if="$def_if";; esac        # default name follows the protocol
  NODE_IFACE="";       ask_valid "Interface name" "$d_if" NODE_IFACE v_iface "1–15 chars: letters, digits, - or _"
  NODE_LISTEN_PORT=""; ask_valid "Listen port" "$d_port" NODE_LISTEN_PORT v_freeport "port 1–65535 and free (not already in use)"
  local _sub="";       ask_valid "Tunnel subnet (CIDR; server takes the first host)" "$(net_of "${d_addr:-10.8.0.0/24}")" _sub v_subnet "enter a CIDR, e.g. 10.8.0.0/24"
  NODE_ADDRESS="$(server_addr "$_sub")"              # the server's interface address (.1), derived from the subnet
  NODE_ENDPOINT="$d_ep"                              # auto endpoint clients dial — public IP/host (change it later in the panel)
  echo "    Used $(bb "$NODE_ENDPOINT") endpoint IP for $(col "$C_GREEN" "$NODE_IFACE")"
  return 0
}
# current interface names for this docker node — persisted confs (./data/node-confs) ∪ the .env spec
current_node_ifaces(){
  local seen=" " n e OIFS c
  { if [ -d "$INSTALL_DIR/data/node-confs" ]; then
    for c in "$INSTALL_DIR/data/node-confs/"*.conf; do [ -f "$c" ] || continue
      n="$(basename "$c" .conf)"; case "$seen" in *" $n "*) : ;; *) echo "$n"; seen="$seen$n ";; esac; done
  fi
  if [ -n "$NODE_IFACES" ]; then OIFS="$IFS"; IFS=','      # a real .env spec, or interfaces added this run
    for e in $NODE_IFACES; do IFS="$OIFS"; n="${e%%:*}"
      case "$seen" in *" $n "*) : ;; *) [ -n "$n" ] && { echo "$n"; seen="$seen$n "; };; esac; IFS=','; done; IFS="$OIFS"
  elif [ "$EXISTING_DOCKER" = yes ] && [ -n "$NODE_IFACE" ] && [ "$seen" = " " ]; then   # only when NO real conf is on disk — else NODE_IFACE is just the install default (a convert/master with migrated confs would otherwise list a ghost awg0)
    case "$seen" in *" $NODE_IFACE "*) : ;; *) echo "$NODE_IFACE";; esac; fi
  } | drop_sys_ifaces   # never present panel-managed mesh-link (swg_*) interfaces
}
# EVERY interface NAME already present or queued on this box: node confs + queued spec (current_node_ifaces),
# live wg/awg ifaces, a co-located bare-metal node, and any /etc/amnezia//etc/wireguard conf. A new
# interface's default (and a typed name) is checked against this so it never collides with one that's
# already there, available to onboard, or queued this run.
taken_iface_names(){
  { current_node_ifaces; host_wg_ifaces; bm_node_ifaces
    { [ -d /etc/amnezia ] && find /etc/amnezia -maxdepth 3 -type f -name '*.conf' 2>/dev/null
      printf '%s\n' /etc/wireguard/*.conf "$INSTALL_DIR"/data/node-confs/*.conf
    } | while read -r c; do [ -f "$c" ] && basename "$c" .conf; done
  } 2>/dev/null | sort -u || true   # must end 0 (set -euo pipefail): a non-file glob makes the inner while exit 1
}
v_iface_free(){ v_iface "$1" || return 1; if taken_iface_names | grep -cx "$1" >/dev/null; then return 1; fi; return 0; }   # valid name AND not already taken
# add one interface to NODE_IFACES (seeding the single bootstrap into the list first, so the entrypoint
# — which ignores NODE_IFACE once NODE_IFACES is set — doesn't drop it).
# ── interface picker helpers ──────────────────────────────────────────────
host_wg_ifaces(){   # live wg/awg interface NAMES on the host (any owner) — excludes panel-managed mesh links
  ip -o link show 2>/dev/null | sed -n 's/^[0-9]\{1,\}: \([^:@]*\).*/\1/p' | while read -r d; do
    [ "$d" = lo ] && continue
    is_sys_iface "$d" && continue
    ip -d link show "$d" 2>/dev/null | grep -cE 'amneziawg|wireguard' >/dev/null && echo "$d"
  done
}
etc_awg_conf(){     # echo the /etc/amnezia conf for an interface (ANY subdir — users install in odd places); empty if none
  [ -f "/etc/amnezia/amneziawg/$1.conf" ] && { echo "/etc/amnezia/amneziawg/$1.conf"; return 0; }
  [ -d /etc/amnezia ] && find /etc/amnezia -maxdepth 3 -type f -name "$1.conf" 2>/dev/null | sed -n 1p
}
etc_wg_conf(){ [ -f "/etc/wireguard/$1.conf" ] && echo "/etc/wireguard/$1.conf"; }
find_iface_conf(){  # echo the .conf path for an interface (docker data dir + the default wg/awg dirs); empty if none
  local n="$1" p
  [ -f "$INSTALL_DIR/data/node-confs/$n.conf" ] && { echo "$INSTALL_DIR/data/node-confs/$n.conf"; return 0; }
  p="$(etc_awg_conf "$n")"; [ -n "$p" ] && { echo "$p"; return 0; }
  p="$(etc_wg_conf "$n")";  [ -n "$p" ] && { echo "$p"; return 0; }
  return 0   # no conf found → empty output + success (the trailing test would otherwise return non-zero)
}
bm_node_ifaces(){   # interfaces a co-located BARE-METAL node manages (from its agent config) — excludes mesh links
  [ -f /etc/swg-agent/config.json ] || return 0
  python3 - <<'PY' 2>/dev/null | drop_sys_ifaces || true
import json
try:
    for n in json.load(open("/etc/swg-agent/config.json")).get("interfaces", {}): print(n)
except Exception: pass
PY
}
_in(){ case " $2 " in *" $1 "*) return 0;; *) return 1;; esac; }
# bare→docker CONVERT: migrate THIS box's bare interfaces (kernel awg/wg) into the docker node's conf dir, in the
# NODE STAGE — the mirror of migrate_baremetal_turns. Lists them, asks "Transfer? (Y/n)", copy-firsts (strips host
# NAT — the container does its own; keys preserved). The bare interfaces keep serving until the atomic switch
# (lc_teardown_baremetal) brings them down. Decline ⇒ left on bare-metal (start empty / add fresh in the loop).
migrate_baremetal_ifaces(){
  [ "${SWG_CONVERT_DIR:-}" = convert-docker ] || return 0
  # WDTT servers migrate INDEPENDENTLY of regular wg/awg interfaces — a master may run ONLY WDTT instances (no plain
  # interfaces), and the interface transfer below returns early when there are none / the operator declines. So carry
  # WDTT FIRST, unconditionally. (Path map + copy/strip rationale live in migrate_wdtt, lib/common.sh; the bare
  # swg-wdtt UNITS are stopped at the atomic switch, not here — a mid-convert abort must not drop WDTT early.)
  migrate_wdtt to-docker "$INSTALL_DIR"
  migrate_csqtt to-docker "$INSTALL_DIR"   # same, for csqtt servers (units stopped at the switch, as above)
  # a CONVERT's docker conf dir must hold ONLY this run's migrated set — wipe stale confs a previous convert
  # left in a reused dir, else current_node_ifaces resurrects them as a ghost "already on this node" entry.
  [ -d "$INSTALL_DIR/data/node-confs" ] && rm -f "$INSTALL_DIR/data/node-confs/"*.conf 2>/dev/null || true
  local ifs n c pr lp addr src dest
  ifs="$(for c in /etc/amnezia/amneziawg/*.conf /etc/wireguard/*.conf; do [ -f "$c" ] && basename "$c" .conf; done 2>/dev/null | sort -u || true)" || true; ifs="$(echo $ifs)"
  [ -n "$ifs" ] || return 0
  echo; info "Interfaces to migrate from the bare-metal node:"; echo
  local _w=10; for n in $ifs; do [ "${#n}" -le "$_w" ] || _w="${#n}"; done   # name column as wide as the longest (a mesh link, swg_<8 hex>, is 12)
  _mep="${NODE_ENDPOINT:-}"; case "$_mep" in 127.*|"") _mep="$(detect_public_ip 2>/dev/null || true)";; esac   # public endpoint clients dial (this box) — show it like the "already on this node" list below
  for n in $ifs; do
    c="/etc/amnezia/amneziawg/$n.conf"; pr=AmneziaWG; [ -f "$c" ] || { c="/etc/wireguard/$n.conf"; pr=WireGuard; }
    lp="$(sed -n 's/^[[:space:]]*ListenPort[[:space:]]*=[[:space:]]*\([0-9]*\).*/\1/p' "$c" | sed -n 1p)"
    addr="$(sed -n 's/^[[:space:]]*Address[[:space:]]*=[[:space:]]*\([0-9./]*\).*/\1/p' "$c" | sed -n 1p)"
    printf '    %s%-*s%s %-9s  %s:%-6s %s\n' "$C_GREEN" "$_w" "$n" "$RESET" "$pr" "${_mep:-?}" "${lp:-?}" "${addr:-?}"
  done
  echo
  # Approach B: auto-carry — always migrate the bare node's managed interfaces (no prompt). New ones / adoption of
  # anything else on the box are handled from the panel.
  mkdir -p "$INSTALL_DIR/data/node-confs"
  # ⚠️ AN ADOPTED (#swg:onboarded) CONF'S HOOKS ARE ITS OWN. They are stripped here like ours — the container does not run
  # a host's hooks (one that fails there takes the interface down) — but the bare original went with the switch, and its
  # hooks with it, for good (1.8.8 qualification, round 8). It is kept, byte for byte, in /etc/swg-panel-confs.converted-<ts>,
  # and a convert back to bare metal puts them back from it (convert.sh import_bare_conf). One line says so.
  local _cbak="" _hk
  for n in $ifs; do
    src="/etc/amnezia/amneziawg/$n.conf"; [ -f "$src" ] || src="/etc/wireguard/$n.conf"; [ -f "$src" ] || continue
    dest="$INSTALL_DIR/data/node-confs/$n.conf"
    swg_mode_first "$dest" 600   # 0600 before its first byte: the private key (lib/common.sh)
    grep -viE '^[[:space:]]*Post(Up|Down)[[:space:]]*=' "$src" > "$dest" 2>/dev/null || true   # strip host NAT (container NATs); keys preserved
    if grep -qE '^[[:space:]]*#swg:onboarded([[:space:]]|$)' "$src" 2>/dev/null; then
      [ -n "$_cbak" ] || { _cbak="/etc/swg-panel-confs.converted-$(date +%Y%m%d-%H%M%S 2>/dev/null || echo bak)"; mkdir -p "$_cbak" && chmod 700 "$_cbak"; }
      cp -p "$src" "$_cbak/$n.conf" && chmod 600 "$_cbak/$n.conf"
      _hk="$(grep -ciE '^[[:space:]]*Post(Up|Down)[[:space:]]*=' "$src" 2>/dev/null || true)"
      echo "    $(b "$n") (adopted) → data/node-confs (key preserved)$([ "${_hk:-0}" -gt 0 ] && printf ' — its own PostUp/PostDown do not run in the container'); the original is kept byte for byte in $(b "$_cbak/$n.conf") (a convert back to bare metal puts its hooks back)"
    else
      echo "    $(b "$n") → data/node-confs (key preserved; bare interface comes down at the switch)"
    fi
  done
  migrate_node_state to-docker "$INSTALL_DIR"
  echo
}
# wg/awg step: pick from the host's interfaces (available / used-by-another-node) or create new
# WDTT instances this node runs, from the record the container writes into the mounted data dir. Their interfaces
# are created by the WDTT server itself (no .conf), so the conf scan can never see them — list them explicitly.
# Emits "<iface>\t<listen>\t<subnet>" per line.
manage_node_ifaces(){
  step "Datapath tooling"
  echo
  echo "      Interfaces run inside the swg-node container. No create prompts (Approach B) — interfaces are"
  echo "      created from the panel, and anything already on this box appears there as an adoption candidate."
  echo
  migrate_baremetal_ifaces   # convert: auto-carry the bare node's managed interfaces → data/node-confs (no prompt)
  # record-only: detect what else is on the box and just DISPLAY it. The node reports these to the panel, where they
  # show as adoption candidates (classify WG / AWG / WDTT, or ignore). Nothing is onboarded/moved here — a kernel
  # interface stays on the kernel until the operator adopts it from the panel.
  local mine cand n other=""
  mine="$(current_node_ifaces | tr '\n' ' ')" || true
  cand="$( { host_wg_ifaces
    { [ -d /etc/amnezia ] && find /etc/amnezia -maxdepth 3 -type f -name '*.conf' 2>/dev/null
      printf '%s\n' /etc/wireguard/*.conf "$INSTALL_DIR"/data/node-confs/*.conf
    } | while read -r c; do [ -f "$c" ] && basename "$c" .conf; done
    } | sort -u | drop_sys_ifaces )" || true
  for n in $cand; do _in "$n" "$mine" && continue; is_sys_iface "$n" && continue; other="$other $n"; done; other="$(echo $other)"
  local _wl _wi _wls _wsub _wcount=0
  # candidates first (only what the panel does NOT manage), then the local set — same shape as the bare-metal installer
  if [ -n "$other" ]; then
    echo; info "Found $(echo $other | wc -w) wg/awg/wdtt interface(s) NOT managed by the panel — adopt them from the panel (Node → Interfaces → adoption candidates):"; echo
    for n in $other; do iface_row "$n" || echo "    $n"; done; echo
  else
    info "No unmanaged wg/awg/wdtt interfaces found on this box — nothing to adopt."
  fi
  _wcount=$(( $(echo $mine | wc -w) + $(wdtt_local "$INSTALL_DIR/data/node/wdtt.json" | awk 'NF' | wc -l) ))
  if [ "$_wcount" -gt 0 ]; then
    echo; info "Found $_wcount wg/awg/wdtt local interface(s) on this box:"; echo
    for n in $mine; do iface_row "$n" || echo "    $n"; done
    while IFS="$(printf '\t')" read -r _wi _wls _wsub; do [ -n "$_wi" ] && wdtt_row "$_wi" "$_wls" "$_wsub"; done < <(wdtt_local "$INSTALL_DIR/data/node/wdtt.json")
    echo
  else
    info "No local interfaces yet — this node is managed from the panel (Interfaces → Load new interface)."
  fi
}
ask_role(){          # role (panel entry) — master (panel + local node) or host (panel only); mirrors bare-metal
  step "Server role"
  menu "$(col "$C_BLUE" '[1]') $(keyd m 'aster (default)')" "Panel + this box also runs WG/AWG interfaces — a co-located, auto-enrolled node container"
  menu "$(col "$C_BLUE" '[2]') $(key h 'ost')"              "Panel only; WG/AWG nodes are deployed separately (run their command from the panel)"
  ask_choice "Select role (number, letter or name)" "m" ROLE "master host m h"
  case "$ROLE" in m) ROLE=master;; h) ROLE=host;; esac
}
case "$PROFILE" in
  host|master)
    [ -n "$ROLE" ] || ask_role
    [ "$ROLE" = master ] && PROFILE=master || PROFILE=host
    echo; info "DOCKER SWG PANEL SETUP"
    ask_panel_login; ask_panel_tls
    # The co-located node's dedicated loopback port gets its OWN 127.0.0.1:<port> publish in docker-compose, so it must
    # not equal the panel's public port or the sub port — else compose fails at `up` with "port is already allocated".
    # This bites the DEFAULT reverse-proxy install: TLS=none sets PANEL_PORT=8088 (ask_panel_tls), the same as the
    # loopback default 8088. Bump it clear, exactly like install-host.sh does for the bare-metal SWG_PANEL_LOCAL_PORT.
    while [ "$PANEL_LOCAL_PORT" = "$PANEL_PORT" ] || [ "$PANEL_LOCAL_PORT" = "$SUB_PORT" ]; do PANEL_LOCAL_PORT=$((PANEL_LOCAL_PORT + 1)); done
    # Same again for the operator console's port: compose publishes it unconditionally, so a collision with
    # any other publish fails `up` outright and takes the panel down with it — for a port that is inert until
    # the operator turns the console on. Bump it clear of all three.
    while [ "$CONSOLE_PORT" = "$PANEL_PORT" ] || [ "$CONSOLE_PORT" = "$SUB_PORT" ] || [ "$CONSOLE_PORT" = "$PANEL_LOCAL_PORT" ]; do CONSOLE_PORT=$((CONSOLE_PORT + 1)); done
    if [ "$PROFILE" = master ]; then
      PANEL_URL="https://swg-panel:8443"   # placeholder; manage_node_ifaces (below) resets it to the STABLE loopback (http://127.0.0.1:$PANEL_LOCAL_PORT for host-net, http://swg-panel:$PANEL_LOCAL_PORT for bridge) — the port a public flip never moves
      TLS_VERIFY="${TLS_VERIFY:-no}"        # local node → local panel is self-signed on the compose net
      echo; info "DOCKER SWG NODE SETUP"
      step "Node name for THIS box"
      # default to the name the PANEL currently has for this box's local node (may have been renamed in the
      # UI) — matched by verifying NODE_TOKEN against each nodes.json token_hash; else the hostname.
      _pn="$(panel_node_name_tok "$INSTALL_DIR/data/lib/nodes.json" "${NODE_TOKEN:-}")"
      ask_valid "Node name for THIS box" "${_pn:-$(hostname -s 2>/dev/null || hostname 2>/dev/null || echo node)}" NODE_NAME v_name "1–40 chars: letters, digits, - or _"
      manage_node_ifaces
      # the node-level endpoint is required by compose; ensure it's set (kept existing interfaces only)
      [ -n "$NODE_ENDPOINT" ] || { NODE_ENDPOINT="$(detect_public_ip)"; echo "    Used $(bb "$NODE_ENDPOINT") as this node's endpoint (change it later in the panel)"; }
      # single-pass auto-enroll (mirrors bare-metal master): mint the local node's token NOW so it
      # flows into .env below; its pbkdf2 hash + nodes.json entry are written just before compose up.
      [ -n "$NODE_NAME" ]  || NODE_NAME="$(hostname -s 2>/dev/null || hostname 2>/dev/null || echo node)"
      [ -n "$NODE_TOKEN" ] || NODE_TOKEN="$(head -c18 /dev/urandom | base64 | tr '+/' '-_' | tr -d '=')"
      AUTOENROLL=yes
    else
      NODE_TOKEN="${NODE_TOKEN:-set-in-nodes-screen}"; PANEL_URL="${PANEL_URL:-https://swg-panel:8443}"; NODE_ENDPOINT="${NODE_ENDPOINT:-$(detect_public_ip)}"   # host (panel-only) placeholder — the real public IP, not loopback, in case a node ever inherits this .env
    fi
    ;;
  node)
    echo; info "DOCKER SWG NODE SETUP"
    ask_node_conn
    _lc_docker_arm   # the lifecycle signal, now that the node's trust is decided (see _lc_docker_arm)
    manage_node_ifaces
    # the node-level endpoint is required by compose; ensure it's set (kept existing interfaces only)
    [ -n "$NODE_ENDPOINT" ] || { NODE_ENDPOINT="$(detect_public_ip)"; echo "    Used $(bb "$NODE_ENDPOINT") as this node's endpoint (change it later in the panel)"; }
    PANEL_PASSWORD="${PANEL_PASSWORD:-unused-on-node-only}"; PANEL_DOMAIN="${PANEL_DOMAIN:-localhost}"
    ;;
esac
# A node run never prompts for TLS, but it rewrites the .env that the PANEL shares in a master/converted
# project — so defaulting straight to "selfsigned" silently downgraded a letsencrypt panel's recorded mode and
# (below) deleted its :80 publish, breaking the next ACME renewal and reporting the wrong cert in the summary.
# Inherit whatever the existing .env already says; only a genuinely fresh install falls back to selfsigned.
[ -n "${TLS:-}" ] || [ ! -f "$INSTALL_DIR/.env" ] || TLS="$(sed -n 's/^TLS=//p' "$INSTALL_DIR/.env" 2>/dev/null | sed -n 1p)"
TLS="${TLS:-selfsigned}"         # concrete value for .env (node profile never prompts for it)
TLS_VERIFY="${TLS_VERIFY:-no}"   # concrete value for .env (host profile leaves it unset)

# push a box-name change once ask_node_conn has it (the signal + traps were armed at startup, above)
if [ -n "$PUSH_NAME" ] && [ -n "${NODE_TOKEN:-}" ] && [ -n "${PANEL_URL:-}" ] && ! $DRYRUN; then
  SWG_TOK="$NODE_TOKEN" SWG_BODY="$(python3 -c 'import json,sys;print(json.dumps({"name":sys.argv[1]}))' "$PUSH_NAME")" \
    panel_req POST "${PANEL_URL%/}/api/node/rename" "${TLS_VERIFY:-no}" "${TLS_FINGERPRINT:-}" 8 >/dev/null 2>&1 || true
fi

# ───────────────────────── ensure Docker ─────────────────────────
info "Docker"
if ! have docker; then
  info "installing Docker (get.docker.com)"; run sh -c "curl -fsSL --connect-timeout 20 --max-time 120 https://get.docker.com | sh"
fi
# The client binary existing says NOTHING about the daemon being up — `docker compose version` answers from the
# plugin alone, and `docker pull` failing is treated as "offline, use the local image". So a stopped daemon used
# to sail all the way to the bare→docker switch, which tears the bare-metal install down BEFORE starting the
# containers: the box ended up with neither, and a panel that was serving fine a moment earlier was gone.
# Prove the daemon answers HERE, while nothing has been touched, and start it if the unit is merely stopped.
if ! $DRYRUN; then
  if ! docker info >/dev/null 2>&1; then
    info "the Docker daemon isn't responding — starting it"
    systemctl start docker >/dev/null 2>&1 || true
    for _dwait in 1 2 3 4 5 6 7 8 9 10; do docker info >/dev/null 2>&1 && break; sleep 1; done
  fi
  docker info >/dev/null 2>&1 || die "the Docker daemon isn't running (docker info failed). Start it with $(b 'systemctl start docker') and re-run — nothing has been changed${SWG_CONVERT_DIR:+, and your bare-metal install is still serving}."
  # Docker installed-but-disabled is easy to miss (an earlier uninstall leaves it that way) and the panel would
  # simply not come back after a reboot.
  systemctl is-enabled docker >/dev/null 2>&1 || { systemctl enable docker >/dev/null 2>&1 && sub "enabled docker.service (it was disabled — the panel must survive a reboot)"; }
fi
# …and Compose, which nothing below can start without: a Docker that came without it stops the install here, while
# nothing is changed, with what to install for this Docker (lib/common.sh compose_missing). A dry run only reads.
if $DRYRUN; then COMPOSE="$(compose_probe)" || COMPOSE="docker compose"
else COMPOSE="$(compose_probe)" || die "$(compose_missing) — nothing has been changed${SWG_CONVERT_DIR:+, and your bare-metal install is still serving}."
fi

# ───────────────────────── stage project ─────────────────────────
# Default pulls prebuilt images from GHCR, so only the compose file is needed on the host
# (.env is written below, data/ is created by compose). --build also stages the full build
# context and flips the compose file to build-from-source.
info "Staging project in $INSTALL_DIR"
mkdir -p "$PREFIX$INSTALL_DIR"
cp -a "$SRC/docker-compose.yml" "$PREFIX$INSTALL_DIR/" 2>/dev/null || true
if $BUILD; then
  for f in Dockerfile Dockerfile.node .dockerignore VERSION \
           swg-panel-server swg-agent swg-noded swg-sni swg-relay swg-sub swg-passwd swg-app-code \
           index.html app.css app.js reconcile.js $SUB_WEB; do
    [ -e "$SRC/$f" ] && cp -a "$SRC/$f" "$PREFIX$INSTALL_DIR/" 2>/dev/null || true
  done
  [ -d "$SRC/vendor" ] && cp -a "$SRC/vendor" "$PREFIX$INSTALL_DIR/" 2>/dev/null || true
  [ -d "$SRC/m" ] && cp -a "$SRC/m" "$PREFIX$INSTALL_DIR/" 2>/dev/null || true     # m/ = the phone UI (docs/MOBILE-PLAN.md)
  [ -d "$SRC/js" ] && cp -a "$SRC/js" "$PREFIX$INSTALL_DIR/" 2>/dev/null || true   # js/ = the SPA's ES modules (docs/APP-JS-SPLIT-PLAN.md) — copied as a DIRECTORY, like vendor/, so adding a module never touches this loop
  [ -d "$SRC/docker" ] && cp -a "$SRC/docker" "$PREFIX$INSTALL_DIR/" 2>/dev/null || true
  # flip compose: uncomment the build: blocks. The `image:` lines STAY.
  # ⚠️ `image:` + `build:` TOGETHER IS THE POINT, NOT AN OVERSIGHT. Compose names a built image with the
  # `image:` value, and this compose has ONE consumer of that name outside compose itself: swg-noded runs
  # every turn-proxy container from `SWG_TURN_IMAGE`, which the node service resolves to
  # `ghcr.io/sanityprotocol/swg-node:${SWG_IMAGE_TAG:-latest}`. Comment `image:` out and compose names the
  # build `<project>-swg-node` instead, so SWG_TURN_IMAGE points at an image the box has never built —
  # docker then PULLS main's published image to run the proxies, or fails outright with no network. That is
  # the same "reverted to published code" failure a --build install exists to prevent, moved one layer down.
  # Measured on docker 29.7.2 / compose v5.2.0: with `image:` the build is tagged
  # ghcr.io/sanityprotocol/swg-node:latest; without it, cmpxb-swg-node:latest.
  #
  # The hazard that motivated commenting it — `compose pull` replacing a local build with `latest` — is
  # answered by the TAG instead, below: a build install pins SWG_IMAGE_TAG to a name GHCR does not publish,
  # so the local images cannot be confused with main's and a stray `compose pull` fails loudly rather than
  # silently overwriting them. (`update.sh` never pulls here at all: it greps for an active `build:` and
  # takes the rebuild branch.)
  sed -i -E 's@^( *)# build: \.@\1build: .@; s@^( *)# (build:)$@\1\2@; s@^( *)#   (context: \.)@\1  \2@; s@^( *)#   (dockerfile: Dockerfile.node)@\1  \2@' "$PREFIX$INSTALL_DIR/docker-compose.yml"
  ok "staged full build context (--build: images built from source)"
else
  ok "staged compose file (images pulled prebuilt from GHCR — no build context needed)"
fi

# Node datapath networking (profiles: node, master). HOST (default) = every interface port, incl.
# panel-created ones, binds directly on the host: no publishing, best UDP throughput. BRIDGE = isolated,
# but each created interface's UDP port must be published in docker-compose.yml. host net disallows
# per-container ports/sysctls (disabled below + ip_forward set on the host); the master's node also
# leaves the compose network, so it reaches the panel over loopback instead of the swg-panel name.
if [ "$PROFILE" = node ] || [ "$PROFILE" = master ]; then
  if [ -z "$NODE_NET" ]; then
    step "Networking mode"; echo
    menu "$(col "$C_BLUE" '[1]') $(keyd h 'ost (default)')" "Every interface port (incl. ones created from the panel) is reachable automatically, no publishing, best throughput. Recommended for a dedicated VPN box."
    menu "$(col "$C_BLUE" '[2]') $(key b 'ridge')"          "Isolated; you must publish each created interface's UDP port in $INSTALL_DIR/docker-compose.yml. Use only if host networking isn't an option."
    ask_choice "Select networking (number, letter or name)" "h" NODE_NET "host bridge h b"
    case "$NODE_NET" in h) NODE_NET=host;; b) NODE_NET=bridge;; esac
  fi
  case "$NODE_NET" in host|bridge) ;; *) NODE_NET=host;; esac
  if [ "$PROFILE" = master ]; then       # the master's node reaches the local panel over the STABLE plain-HTTP loopback
    # The panel always publishes a dedicated internal plain-HTTP port (PANEL_LOCAL_PORT) at ROOT that a public
    # TLS/port/domain/path change NEVER moves — so the co-located node can't strand across an address change.
    if [ "$NODE_NET" = host ]; then PANEL_URL="http://127.0.0.1:${PANEL_LOCAL_PORT:-8088}"   # host-published stable loopback (root, plain HTTP)
    else PANEL_URL="http://swg-panel:${PANEL_LOCAL_PORT:-8088}"; fi                            # compose-network stable internal port (root, plain HTTP)
    TLS_VERIFY="${TLS_VERIFY:-no}"     # loopback plain HTTP → nothing to verify
  fi
  if [ "$NODE_NET" = host ]; then
    if $DRYRUN; then echo "    [skip] enable host networking for the node service + host ip_forward"
    else
      python3 - "$PREFIX$INSTALL_DIR/docker-compose.yml" <<'PYHOST'
import sys, re
p = sys.argv[1]; lines = open(p).read().splitlines(); out = []; in_node = False
for ln in lines:
    if re.match(r'^  swg-node:\s*$', ln): in_node = True
    elif in_node and re.match(r'^  \S', ln): in_node = False
    if in_node:
        if re.match(r'^    container_name: swg-node\s*$', ln):
            out += [ln, '    network_mode: host        # node datapath: every interface port is on the host']; continue
        if re.match(r'^    (ports|sysctls):\s*$', ln):
            out.append('    # ' + ln.strip() + '   (disabled — host networking)'); continue
        if re.match(r'^      - ("?\$\{NODE_LISTEN_PORT|net\.ipv4\.)', ln):   # any net.ipv4.* sysctl (ip_forward, route_localnet, …)
            out.append('    #   ' + ln.strip()); continue
    out.append(ln)
open(p, 'w').write('\n'.join(out) + '\n')
PYHOST
      printf 'net.ipv4.ip_forward = 1\nnet.ipv4.conf.all.route_localnet = 1\n' > /etc/sysctl.d/99-swg-node.conf 2>/dev/null || true
      sysctl -w net.ipv4.ip_forward=1 >/dev/null 2>&1 || true
      sysctl -w net.ipv4.conf.all.route_localnet=1 >/dev/null 2>&1 || true   # host-net node: Force-DNS needs loopback DNAT (container can't set this itself)
      [ "$PROFILE" = master ] && ok "host networking — every port reachable; node → panel via 127.0.0.1:${PANEL_LOCAL_PORT:-8088}" \
                             || ok "host networking — every interface port reachable, no per-port publishing"
    fi
  else
    ok "bridge networking — publish each created interface's UDP port in $INSTALL_DIR/docker-compose.yml, then '$COMPOSE --profile $PROFILE up -d'"
  fi
  if $DRYRUN; then echo "    [skip] raise the host's UDP socket-buffer caps for turn-family listeners (/etc/sysctl.d/99-swg-turn.conf)"
  else turn_sock_buf_host
    [ "$TURN_SOCK_BUF_CHANGED" = 1 ] && ok "UDP socket-buffer caps raised on the host for turn-family listeners (/etc/sysctl.d/99-swg-turn.conf)"
    [ "$TURN_SOCK_BUF_LOW" = 1 ] && warn "UDP socket-buffer caps could not be raised on this host (net.core.{r,w}mem_max) — csqtt handshakes may fail under load"
  fi
  if $DRYRUN; then echo "    [skip] raise the host's conntrack table (/etc/sysctl.d/99-swg-conntrack.conf + modules-load.d)"
  else conntrack_size_host
    [ "$CT_SIZE_CHANGED" = 1 ] && ok "conntrack table raised on the host (/etc/sysctl.d/99-swg-conntrack.conf)"
    [ "$CT_SIZE_LOW" = 1 ] && warn "the conntrack table could not be raised on this host (net.netfilter.nf_conntrack_max) — a full table refuses new connections"
  fi

  # ── turn-proxy management — how this node's host turn-proxy services are managed ──
  # Approach B: turn-proxies are managed from the PANEL (they run as sibling swg-turn-* containers). No prompt —
  # mount the Docker socket so swg-noded can drive them. An explicit TURN_MANAGE=manual env still opts out.
  case "$TURN_MANAGE" in manual) ;; *) TURN_MANAGE=panel;; esac
  if [ "$TURN_MANAGE" = panel ] && ! $DRYRUN; then     # mount the Docker socket so swg-noded can drive host turn-proxy units (B1)
    python3 - "$PREFIX$INSTALL_DIR/docker-compose.yml" <<'PYSOCK'
import sys, re
p = sys.argv[1]; lines = open(p).read().splitlines(); out = []; in_node = False
for ln in lines:
    if re.match(r'^  swg-node:\s*$', ln): in_node = True
    elif in_node and re.match(r'^  \S', ln): in_node = False
    out.append(ln)
    if in_node and re.match(r'^      - \./data/node-confs:', ln):   # add the socket right after the conf volume
        out.append('      - /var/run/docker.sock:/var/run/docker.sock   # turn-proxy management (root-on-host)')
open(p, 'w').write('\n'.join(out) + '\n')
PYSOCK
    ok "turn-proxy management: panel (Docker socket mounted — root-equivalent host access)"
  else
    [ "$TURN_MANAGE" = manual ] && ok "turn-proxy management: manual (managed on this server)"
  fi
  # Approach B: turn-proxies are managed from the PANEL (they run as sibling swg-turn-* containers) — no create menu.
  # A convert just carries the bare-metal turn-proxies into the record (auto, no prompt).
  migrate_baremetal_turns
fi
NODE_NET="${NODE_NET:-host}"; TURN_MANAGE="${TURN_MANAGE:-manual}"   # concrete values for .env

# ───────────────────────── write .env ─────────────────────────
mkdir -p "$PREFIX$INSTALL_DIR"
_UPD_TRIG=""; _NODE_UPD_TRIG=""   # the panel / node containers write these on a one-click update; the host swg-update.path (wired after compose up) watches them and runs `compose pull && up`
case "$PROFILE" in
  host)   _UPD_TRIG=/var/lib/swg-panel/.update-request;;
  master) _UPD_TRIG=/var/lib/swg-panel/.update-request; _NODE_UPD_TRIG=/var/lib/swg-noded/.update-request;;
  node)   _NODE_UPD_TRIG=/var/lib/swg-noded/.update-request;;
esac
# .env is a FULL REWRITE, and a convert of a MASTER finishes by running this script as `node` for the datapath —
# so a node pass blanked the PANEL's trigger and stamped the box `node`, on a box that still runs the panel. The
# panel then reported "auto-update is not connected here" and its Update button could do nothing, even though the
# host watcher was already watching data/lib/.update-request. Carry forward whatever the previous .env set that
# this pass does not (the panel's own settings are preserved the same way above); a box that ends up with BOTH
# triggers runs both halves and is a master, whatever this pass was invoked as.
_prev_env(){ [ -f "$PREFIX$INSTALL_DIR/.env" ] && sed -n "s/^$1=//p" "$PREFIX$INSTALL_DIR/.env" | sed -n 1p || true; }
[ -n "$_UPD_TRIG" ]      || _UPD_TRIG="$(_prev_env SWG_UPDATE_TRIGGER)"
[ -n "$_NODE_UPD_TRIG" ] || _NODE_UPD_TRIG="$(_prev_env NODE_UPDATE_TRIGGER)"
_ENV_PROFILE="$PROFILE"
[ -n "$_UPD_TRIG" ] && [ -n "$_NODE_UPD_TRIG" ] && _ENV_PROFILE=master
# csqtt's dataplane is io_uring, which docker's DEFAULT seccomp profile denies — a csqtt server in a
# container dies on start with "create io_uring" and the panel says so. A node that ALREADY runs csqtt
# servers (carried over by a bare-metal → docker conversion, or already recorded here) was working a
# minute ago, so keep it working: opt that node's container out of the default profile. A node with no
# csqtt server keeps the stricter default and only loosens it if the operator adds one and follows the
# panel's message. An operator's own SWG_NODE_SECCOMP= in .env always wins.
_SECCOMP_LINE=""
case "$PROFILE" in node|master|host-node)
  _prev_seccomp="$(_prev_env SWG_NODE_SECCOMP)"
  if [ -n "$_prev_seccomp" ]; then _SECCOMP_LINE="SWG_NODE_SECCOMP=$_prev_seccomp"
  elif ls "$PREFIX$INSTALL_DIR/data/node/csqtt.json" >/dev/null 2>&1 \
       || ls /opt/swg-csqtt/*/csqtt.env >/dev/null 2>&1; then
    _SECCOMP_LINE="SWG_NODE_SECCOMP=unconfined   # this node runs csqtt servers, whose io_uring dataplane the default profile denies"
  fi;;
esac
# ⚠️ A LOCAL BUILD MUST NOT WEAR THE PUBLISHED NAME. Both services interpolate
# `${SWG_IMAGE_TAG:-latest}` into their `image:`, so an unpinned --build install tags its own images
# `ghcr.io/sanityprotocol/swg-{panel,node}:latest` — indistinguishable in `docker images` from what CI
# publishes from main, and one `docker compose pull` away from being silently replaced by it. Pinning a tag
# GHCR does not publish keeps the name (so SWG_TURN_IMAGE still resolves to the image this box built) while
# making that pull fail loudly instead. An explicit SWG_IMAGE_TAG always wins: an operator pinning a real
# published tag and asking for --build has said something deliberate.
_IMAGE_TAG_LINE=""
if $BUILD; then _IMAGE_TAG_LINE="SWG_IMAGE_TAG=${SWG_IMAGE_TAG:-local}   # built on this box from source — not a published GHCR tag"
elif [ -n "${SWG_IMAGE_TAG:-}" ]; then _IMAGE_TAG_LINE="SWG_IMAGE_TAG=$SWG_IMAGE_TAG"
# ⚠️ …AND A PIN ALREADY IN .env IS THE OPERATOR'S TOO. This rewrite used to keep SWG_IMAGE_TAG only when it was
# exported again, so a plain re-install of a box pinned to sha-6bd6d8c pulled `latest` (1.8.7-beta) for panel AND
# node — a silent downgrade. Keep it, except the tag a --build stamped on its own images: this run pulls, and a
# name GHCR never published would only fail the pull and leave the stale local build running.
elif _prev_tag="$(grep -m1 '^SWG_IMAGE_TAG=' "$INSTALL_DIR/.env" 2>/dev/null)" && [ -n "$(_env_val SWG_IMAGE_TAG "$INSTALL_DIR/.env")" ]; then
  case "$_prev_tag" in *"built on this box from source"*) ;; *) _IMAGE_TAG_LINE="SWG_IMAGE_TAG=$(_env_val SWG_IMAGE_TAG "$INSTALL_DIR/.env")"; _KEPT_TAG=yes;; esac
fi
# ⚠️ .env IS REWRITTEN WHOLE, so every key this script does not write was DELETED by a re-install: SWG_LATEST_URL
# (the panel's pre-release update channel, which .env.example tells operators to add), SWG_TURN_IMAGE, and anything
# else the operator put there. Snapshot the previous file now; its extra keys are appended below, after the keys
# this run owns (read from the LIVE file even on --dry-run: that is the file a real run would rewrite).
_OLD_ENV="$(cat "$INSTALL_DIR/.env" 2>/dev/null || true)"
# ⚠️ …AND ON A CONVERT BACK TO DOCKER, THE .env OF THE DOCKER INSTALL THIS BOX WAS CONVERTED FROM. A Docker → bare-metal
# convert moves the whole deployment aside (<dir>.converted-<ts>) and bare metal keeps no .env; the convert back stages a
# fresh one, so every key the operator had added (SWG_LATEST_URL, SWG_TURN_IMAGE, PULL_POLICY, their own) was lost by the
# round trip (1.8.8 qualification, round 6: q3 and q4). Its keys come after the live file's; installer-decided ones stay
# decided here (SWG_IMAGE_TAG above, SWG_NODE_SECCOMP from what the box runs now).
_CONV_ENV=""; _CONV_DIR=""
if [ "${SWG_CONVERT_DIR:-}" = convert-docker ]; then
  _CONV_DIR="$(ls -d "$INSTALL_DIR".converted-*/ 2>/dev/null | sort | tail -n 1 || true)"; _CONV_DIR="${_CONV_DIR%/}"
  [ -n "$_CONV_DIR" ] && _CONV_ENV="$(cat "$_CONV_DIR/.env" 2>/dev/null || true)"
fi
swg_mode_first "$PREFIX$INSTALL_DIR/.env" 600   # 0600 before its first byte: it holds PANEL_PASSWORD, the tokens (lib/common.sh)
cat > "$PREFIX$INSTALL_DIR/.env" <<EOF
# generated by install-docker.sh — profile: $_ENV_PROFILE
# ───────── Panel (profiles: host, master) ─────────
PANEL_PASSWORD=$PANEL_PASSWORD
PANEL_USER=$PANEL_USER
PANEL_DOMAIN=$PANEL_DOMAIN
PANEL_BASE=$PANEL_BASE
TLS=$TLS
ACME_EMAIL=$ACME_EMAIL
CF_TOKEN=$CF_TOKEN
CF_ORIGIN_TOKEN=$CF_ORIGIN_TOKEN
PANEL_PORT=$PANEL_PORT
PANEL_BIND=${PANEL_BIND:-0.0.0.0}
PANEL_LOCAL_PORT=${PANEL_LOCAL_PORT:-8088}   # dedicated STABLE plain-HTTP loopback port for a co-located node (published on 127.0.0.1; a public flip never moves it)
CONSOLE_PORT=${CONSOLE_PORT:-8445}     # the operator console's own port (Settings → Panel URL → "Its own address"); inert until you turn it on
CONSOLE_BIND=${CONSOLE_BIND:-127.0.0.1}   # loopback → reach the console over an SSH tunnel; 0.0.0.0/a host IP publishes it (then firewall it)
SUB_PORT=${SUB_PORT:-8444}
SUB_BIND=${SUB_BIND:-0.0.0.0}
SUB_TRUST_XFF=${SUB_TRUST_XFF:-0}
SUB_DOMAIN=${SUB_DOMAIN:-}
SWG_UPDATE_TRIGGER=$_UPD_TRIG
NODE_UPDATE_TRIGGER=$_NODE_UPD_TRIG
SWG_HOST_HOSTNAME=$(hostname 2>/dev/null)   # host hostname → lets the panel recognise a master's co-located node (which reports the host hostname via host-networking)
HOST_IPS=$(host_bindable_ips)   # the HOST's bindable addresses → Access & TLS "Listen IP" picker; a bridged panel container can only see the compose network's 172.x (and has no ip binary of its own)

# ───────── Node (profiles: node, master) ─────────
PANEL_URL=$PANEL_URL
NODE_TOKEN=$NODE_TOKEN
NODE_ENDPOINT=$NODE_ENDPOINT
NODE_IFACE=$NODE_IFACE
NODE_IFACES=$NODE_IFACES
NODE_LISTEN_PORT=$NODE_LISTEN_PORT
NODE_ADDRESS=$NODE_ADDRESS
NODE_MTU=$NODE_MTU
NODE_PLAIN_WG=$NODE_PLAIN_WG
NODE_NET=$NODE_NET
TURN_MANAGE=$TURN_MANAGE
SWG_HOST_NODE_DIR=$INSTALL_DIR/data/node
TLS_VERIFY=$TLS_VERIFY
TLS_FINGERPRINT=$TLS_FINGERPRINT
DNS=$DNS
$_SECCOMP_LINE
$_IMAGE_TAG_LINE
EOF
# carry forward: every KEY= line of the previous .env whose key the file above does not define — first one wins,
# the operator's own line kept byte for byte (comment included). Keys this script writes are never duplicated, and
# SWG_IMAGE_TAG is decided above (a --build's own tag must NOT come back through here).
if [ -n "$_OLD_ENV" ]; then
  _carried="$(printf '%s\n' "$_OLD_ENV" | awk -v new="$PREFIX$INSTALL_DIR/.env" '
    BEGIN { have["SWG_IMAGE_TAG"] = 1
            while ((getline l < new) > 0) if (match(l, /^[A-Za-z_][A-Za-z0-9_]*=/)) have[substr(l, 1, RLENGTH-1)] = 1 }
    match($0, /^[A-Za-z_][A-Za-z0-9_]*=/) { k = substr($0, 1, RLENGTH-1); if (!(k in have)) { print; have[k] = 1 } }')"
  if [ -n "$_carried" ]; then
    printf '\n# ───────── kept from the previous .env (not written by the installer) ─────────\n%s\n' "$_carried" >> "$PREFIX$INSTALL_DIR/.env"
  fi
  # one line naming everything kept — the image pin too, which is decided above rather than carried here, and which
  # this line used to leave out although it was kept
  _kept_names="$([ "${_KEPT_TAG:-no}" = yes ] && printf 'SWG_IMAGE_TAG ')$(printf '%s\n' "$_carried" | sed -n 's/=.*//p' | tr '\n' ' ')"
  [ -n "${_kept_names// /}" ] && sub "kept from the previous .env: $_kept_names"
fi
# …then what the BARE services this box is leaving held in their own drop-ins (convert.sh carry_dropins_to_env read
# them, said which, and kept the rest aside): SWG_CARRY_ENV. Ahead of the converted-from Docker install's keys below —
# the bare box is the newer of the two — and by the same rule: a key already in the file is never written twice.
if [ -n "${SWG_CARRY_ENV:-}" ] && [ -s "$SWG_CARRY_ENV" ]; then
  _carried="$(awk -v new="$PREFIX$INSTALL_DIR/.env" '
    BEGIN { have["SWG_IMAGE_TAG"] = 1; have["SWG_NODE_SECCOMP"] = 1
            while ((getline l < new) > 0) if (match(l, /^[A-Za-z_][A-Za-z0-9_]*=/)) have[substr(l, 1, RLENGTH-1)] = 1 }
    match($0, /^[A-Za-z_][A-Za-z0-9_]*=/) { k = substr($0, 1, RLENGTH-1); if (!(k in have)) { print; have[k] = 1 } }' "$SWG_CARRY_ENV")"
  [ -n "$_carried" ] && printf '\n# ───────── kept from the bare-metal drop-ins this box was converted from ─────────\n%s\n' "$_carried" >> "$PREFIX$INSTALL_DIR/.env"
fi
if [ -n "${SWG_CARRY_ENV:-}" ] && ! $DRYRUN; then rm -f "$SWG_CARRY_ENV" 2>/dev/null || true; fi   # convert.sh's hand-off: read once (LC24 #15b)
# …then the converted-from install's own keys (see _CONV_ENV above): the same rule — a key already in the file (written,
# or kept from the live .env) wins, the operator's line is kept byte for byte, and only the NAMES are printed.
if [ -n "$_CONV_ENV" ]; then
  _carried="$(printf '%s\n' "$_CONV_ENV" | awk -v new="$PREFIX$INSTALL_DIR/.env" '
    BEGIN { have["SWG_IMAGE_TAG"] = 1; have["SWG_NODE_SECCOMP"] = 1
            while ((getline l < new) > 0) if (match(l, /^[A-Za-z_][A-Za-z0-9_]*=/)) have[substr(l, 1, RLENGTH-1)] = 1 }
    match($0, /^[A-Za-z_][A-Za-z0-9_]*=/) { k = substr($0, 1, RLENGTH-1); if (!(k in have)) { print; have[k] = 1 } }')"
  if [ -n "$_carried" ]; then
    printf '\n# ───────── kept from the Docker install this box was converted from (%s) ─────────\n%s\n' "$_CONV_DIR" "$_carried" >> "$PREFIX$INSTALL_DIR/.env"
    sub "kept from the Docker install this box was converted from ($_CONV_DIR/.env): $(printf '%s\n' "$_carried" | sed -n 's/=.*//p' | tr '\n' ' ')"
  fi
fi
ok "${_WROTE:-wrote} $INSTALL_DIR/.env (profile $PROFILE)"
# ⚠️ THE .env NOW NAMES THE PANEL THIS NODE SYNCS WITH, SO ITS LEARNED COPY GOES. docker/node-entrypoint.sh reads
# data/node/panel-url / -token / -verify / -fp AHEAD of the .env at every start: left behind, a copy from an earlier
# transfer or re-point overrode the panel this run decided — an address or key given here (-host / -key, typed at the
# prompt, or a fresh install over a kept data/node) was replaced by the old one at the next start, silently. The .env
# carries what they said (docker_node_panel above); swg-noded writes them again after the next transfer or re-point.
# ⚠️ A MASTER TOO. Its .env names this box's own panel (http://127.0.0.1:<PANEL_LOCAL_PORT>), which this run enrolls
# the node into; a copy kept from an earlier install outranked it, and a node a heal had moved to another local port
# while the panel was down for the re-install kept syncing there — "waiting for connection" for good (client report
# 2026-11-07: data/node/panel-url = http://127.0.0.1:80, every sync reset). …BUT NOT A TRANSFER: a panel-token means the
# node was handed to another panel, which holds it now — a master re-install does not take it back unasked, it says so.
# A copy the old node writes after this point (it runs until just before `up`; a heal while the panel is down for this
# very run) is not swept again: a transfer completed meanwhile is the node's new panel, and a loopback re-point is undone
# by the new node itself — its heal tries the configured address first (swg-noded _heal_local_panel).
if { [ "$PROFILE" = node ] || [ "$PROFILE" = master ]; } && [ -z "${SWG_CONVERT_DIR:-}" ]; then
  _lrn=""; for _lf in panel-url panel-token panel-verify panel-fp; do [ -e "$INSTALL_DIR/data/node/$_lf" ] && _lrn="${_lrn:+$_lrn, }$_lf"; done
  if [ "$PROFILE" = master ] && [ -e "$INSTALL_DIR/data/node/panel-token" ]; then
    sub "this box's node was transferred to $(b "$(head -n1 "$INSTALL_DIR/data/node/panel-url" 2>/dev/null || echo 'another panel')") and syncs there — kept (data/node: $_lrn). To bring it back to this panel, delete those files and re-run."
  elif [ -n "$_lrn" ]; then
    if $DRYRUN; then sub "(dry run) the node's learned copy of its panel (data/node: $_lrn) would be removed — the .env names that panel now"
    else rm -f "$INSTALL_DIR/data/node/panel-url" "$INSTALL_DIR/data/node/panel-token" "$INSTALL_DIR/data/node/panel-verify" "$INSTALL_DIR/data/node/panel-fp"
      sub "the .env names the panel this node syncs with — its learned copy (data/node: $_lrn) is not needed any more, removed"
    fi
  fi
fi

# Seed the panel's OWN Access & TLS settings from the answers just given — the docker mirror of install-host.sh.
# ./data/lib is the panel's state volume and SURVIVES an uninstall/re-create — see seed_access_settings, lib/common.sh.
if ! $DRYRUN && [ "$PROFILE" != node ] && have python3; then
  PANEL_DOMAIN="$PANEL_DOMAIN" PANEL_BASE="${PANEL_BASE:-}" PORT="${PANEL_PORT:-}" TLS_MODE="${TLS:-}" \
  PROXIED="$([ "${TLS:-}" = none ] && echo yes || echo no)" URL_PORT="$([ "${URL_PORT:-}" = "$_port_ours" ] || echo "${URL_PORT:-}")" \
  ACME_EMAIL="${ACME_EMAIL:-}" CF_TOKEN="${CF_TOKEN:-}" CF_ORIGIN_TOKEN="${CF_ORIGIN_TOKEN:-}" \
  seed_access_settings "$INSTALL_DIR/data/lib/panel-settings.json"
  chmod 600 "$INSTALL_DIR/data/lib/panel-settings.json" 2>/dev/null || true
fi

# Let's Encrypt HTTP-01 needs host port 80 — publish it via an override ONLY for letsencrypt(-ip), so the
# other TLS methods (cloudflare/cf15/selfsigned/none) leave :80 free for an existing nginx/apache.
OVERRIDE="$PREFIX$INSTALL_DIR/docker-compose.override.yml"
# Who holds :80 when we could not publish it, beside the container's acme state: its renewal loop names it in the
# failure the panel's TLS row shows, with the way out — the operator would otherwise read only "renewal failed" (S9f).
P80HELD="$PREFIX$INSTALL_DIR/data/etc/acme/.port80-held"
if [ "$PROFILE" = node ]; then :   # the override publishes :80 on the PANEL container — not this run's business
elif [ "$TLS" = letsencrypt ] || [ "$TLS" = letsencrypt-ip ]; then
  # ⚠️ …BUT ONLY IF :80 IS ACTUALLY FREE. Publishing a port something else holds does not fail here — it
  # fails when the container STARTS, which on a convert is after the bare-metal panel has been stopped:
  # "driver failed programming external connectivity", no panel, and a box whose operator is now reading
  # `docker compose logs` to find out why their panel is gone. Measured on a real convert of a box running
  # nginx — the very "serving it behind that web server" case the panel's own prompts invite.
  #
  # A held :80 is not a reason to refuse the install: the certificate that already exists keeps serving, and
  # only RENEWAL needs the challenge. So skip the publish, keep the panel startable, and say plainly what
  # will not happen by itself. `SWG_FORCE_PORT80=1` overrides for an operator who is about to free it.
  # …and the holder is not THIS panel: on a re-install the running container still holds :80 through its docker-proxy,
  # and reading that as "taken" dropped the publish, so the panel came back unable to renew (S9f review F5).
  _own80=0
  if have docker && [ -n "$(ss -lntH 'sport = :80' 2>/dev/null)" ]; then
    _own80="$(docker ps --filter 'name=^swg-panel$' --format '{{.Ports}}' 2>/dev/null | grep -c ':80->80/tcp' || true)"
  fi
  if [ "${SWG_FORCE_PORT80:-}" != 1 ] && ! $DRYRUN && have ss && [ "${_own80:-0}" = 0 ] && [ -n "$(ss -lntH 'sport = :80' 2>/dev/null)" ]; then
    _p80who="$(ss -lntpH 'sport = :80' 2>/dev/null | grep -oE '"[^"]+"' | sed -n 1p | tr -d '"' || true)"
    warn "host port 80 is already in use${_p80who:+ (by $_p80who)} — NOT publishing it"
    echo "    Let's Encrypt HTTP-01 renews through :80, so renewal cannot run by itself while that holds."
    echo "    The certificate you have keeps serving. Free :80 and re-run, front the panel with that web"
    echo "    server, or switch to a DNS-01 method ($(b cloudflare)) to get renewal back."
    rm -f "$OVERRIDE" 2>/dev/null || true
    mkdir -p "${P80HELD%/*}" 2>/dev/null && printf '%s\n' "${_p80who:-another program}" > "$P80HELD" 2>/dev/null || true
  elif $DRYRUN; then echo "    [skip] write $INSTALL_DIR/docker-compose.override.yml (publish :80 for HTTP-01)"
  else
    cat > "$OVERRIDE" <<'YAML'
# Auto-generated by install-docker.sh — Let's Encrypt HTTP-01 needs host port 80.
# Re-running the installer with a different TLS method removes this file.
services:
  swg-panel:
    ports:
      - "80:80"
YAML
    ok "$TLS: publishing host port 80 for HTTP-01 (docker-compose.override.yml)"
    rm -f "$P80HELD" 2>/dev/null || true
  fi
elif [ -f "$OVERRIDE" ]; then
  $DRYRUN || rm -f "$OVERRIDE" "$P80HELD"
  ok "removed docker-compose.override.yml (TLS=$TLS doesn't need host port 80)"
fi

# ── reset login + cert on every install (matches bare-metal) ───────────────────
# The entrypoint only writes data/etc/auth and data/etc/tls/* when they're MISSING, so a reused
# data dir keeps the OLD login AND an OLD cert (e.g. a self-signed left by a previously-failed
# letsencrypt run, which then gets served instead of the TLS mode you just picked → Cloudflare 526).
# Drop both and --force-recreate so the entrypoint re-applies the freshly-chosen login + TLS mode.
# (acme state in data/etc/acme is kept, so letsencrypt/cloudflare reuse their cached cert.)
RECREATE=""
# NEW_LOGIN tracks the one case where PANEL_PASSWORD is actually APPLIED: auth is deleted here and the entrypoint
# writes the freshly-chosen login. Only then may the summary print it — with a reused or staged login the generated
# string is not the real password, and showing it would be worse than showing nothing.
NEW_LOGIN=no
if [ "$PROFILE" != node ]; then
  if [ "${REUSE_TLS:-no}" = yes ]; then
    : # reuse: keep the existing login + certificate (entrypoint serves them as-is)
    # ⚠️ …BUT A LOGIN FILE THAT IS GONE IS A NEW LOGIN. The entrypoint writes it from PANEL_PASSWORD at this start — the
    # password this run generated in place of a placeholder — and with NEW_LOGIN left "no" the summary never showed it
    # and it stayed in .env: a login nobody was told (1.8.8 qualification, round 9b: the login file lost, the installer
    # re-run as the refusing entrypoint says).
    [ -s "$PREFIX$INSTALL_DIR/data/etc/auth" ] || { $DRYRUN || NEW_LOGIN=yes; }
    # …and a password given to change the login replaces it; the certificate stays (F91, above)
    if [ "$SET_GIVEN_PW" = yes ] && ! $DRYRUN; then rm -f "$PREFIX$INSTALL_DIR/data/etc/auth"; _vault_reset_marker; NEW_LOGIN=yes; fi
  elif [ "${KEEP_AUTH:-no}" = yes ]; then
    # convert: keep the staged login, but re-apply the chosen TLS — unless ask_panel_tls kept a fitting self-signed cert
    $DRYRUN || [ "${KEEP_CERT:-no}" = yes ] || rm -f "$PREFIX$INSTALL_DIR/data/etc/tls/fullchain.pem" "$PREFIX$INSTALL_DIR/data/etc/tls/key.pem"
  else
    $DRYRUN || { [ -s "$PREFIX$INSTALL_DIR/data/etc/auth" ] && _vault_reset_marker; rm -f "$PREFIX$INSTALL_DIR/data/etc/auth"; }
    # the cert goes too — except the self-signed one ask_panel_tls decided to keep (KEEP_CERT: its pinned nodes)
    $DRYRUN || [ "${KEEP_CERT:-no}" = yes ] || rm -f "$PREFIX$INSTALL_DIR/data/etc/tls/fullchain.pem" "$PREFIX$INSTALL_DIR/data/etc/tls/key.pem"
    $DRYRUN || NEW_LOGIN=yes   # a dry run deleted nothing — the login in force is still the old one
  fi
fi
# always recreate (incl. node): a plain `up -d` just (re)starts the EXISTING container on its OLD .env,
# so changes from a re-install (e.g. an added interface in NODE_IFACES) never reach the running node.
RECREATE="--force-recreate"

# ── master: auto-enroll the local node in ONE pass (mirrors bare-metal master) ──
# Write the node into ./data/lib/nodes.json BEFORE compose up. The panel entrypoint only seeds
# an empty {} when nodes.json is MISSING, so this pre-written file wins; the node container gets
# the matching raw token via NODE_TOKEN (.env). No "add the node in the panel first" round-trip.
# Merge into any existing nodes.json so a reinstall keeps other (remote) nodes intact.
if [ "${AUTOENROLL:-}" = yes ] && ! $DRYRUN; then
  ndir="$PREFIX$INSTALL_DIR/data/lib"; mkdir -p "$ndir"
  # The endpoint the operator GAVE this run (-endpoint / NODE_ENDPOINT / ENDPOINT_IP) is also the address the panel
  # hands out for this node — nodes.json endpoint_host. Left blank, the panel only auto-fills it from a PUBLIC IP the
  # node reports, so a master whose clients dial a private/LAN or NAT'd address came up with no dial host at all
  # (measured: NODE_ENDPOINT=192.168.77.6 → endpoint_host ''). Fills a BLANK one only — an address set in the panel
  # is the operator's and stays; an auto-detected endpoint is left to the panel, as before.
  # ⚠️ …AND A RE-INSTALL FILLS IT WITH THE ENDPOINT THIS NODE ALREADY HAS — update.sh's seed_local_node_ep, for Docker.
  # Given only, a master installed without -endpoint (1.8.7 had no seed at all) kept '' through every re-install: the
  # kept .env's NODE_ENDPOINT never counts as given (1.8.8 qualification, q3: uninstall → re-install, still ''). Taken
  # under the same rules as that seed, so no client config changes: an address of THIS box (the record is also the
  # listen address pre-filled for turn-proxies), and every interface reports it (a NODE_IFACES endpoint of its own
  # would be overridden by the record). A FRESH install still takes only a given endpoint — it has nothing reported yet.
  _EP_SEED="${_GIVEN_NODE_ENDPOINT:-}"
  if [ -z "$_EP_SEED" ] && [ "$EXISTING_DOCKER" = yes ] && [ -n "${NODE_ENDPOINT:-}" ] && host_is_local "$NODE_ENDPOINT" \
     && [ -z "$(printf '%s' "${NODE_IFACES:-}" | tr ',' '\n' | cut -s -d: -f5 | grep -vxF -e '' -e "$NODE_ENDPOINT" || true)" ]; then
    _EP_SEED="$NODE_ENDPOINT"
  fi
  # the node's key in the ENVIRONMENT, never a word of the command line (every user of the box reads /proc/<pid>/cmdline)
  if SWG_TOK="$NODE_TOKEN" python3 - "$ndir/nodes.json" "$NODE_NAME" "$NODE_COLOR" "$_EP_SEED" <<'PY'
import sys, os, json, hashlib, base64
path, name, color, given_ep = sys.argv[1:5]
token = os.environ["SWG_TOK"]
try:
    nodes = json.load(open(path)); assert isinstance(nodes, dict)
except Exception:
    nodes = {}

def tok_hash(t):
    salt = os.urandom(16)
    h = hashlib.pbkdf2_hmac("sha256", t.encode(), salt, 200000)
    return "pbkdf2_sha256$200000$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(h).decode()
def validates(th, t):
    try:
        algo, it, salt, h = th.split("$")
        return algo == "pbkdf2_sha256" and base64.b64encode(
            hashlib.pbkdf2_hmac("sha256", t.encode(), base64.b64decode(salt), int(it))).decode() == h
    except Exception:
        return False

# A re-install must UPDATE this node, not duplicate it: after the panel's stable-id migration the
# entry is keyed by an opaque id (not the name), so a blind nodes[name]=… would add a second,
# name-keyed copy. Find the existing entry by its (.env-preserved) token first, then by name.
key = next((k for k, v in nodes.items() if isinstance(v, dict) and validates(v.get("token_hash", ""), token)), None)
if key is None:
    key = next((k for k, v in nodes.items() if isinstance(v, dict) and v.get("name") == name), None)
if key is None:
    nodes[name] = {"name": name, "color": color, "endpoint_host": given_ep.strip(),
                   "stats_file": "stats-%s.json" % name, "token_hash": tok_hash(token), "created": 0}
else:
    e = nodes[key]; e["name"] = name
    e.setdefault("color", color); e.setdefault("endpoint_host", "")
    if given_ep.strip() and not (e.get("endpoint_host") or "").strip():
        e["endpoint_host"] = given_ep.strip()
    e.setdefault("stats_file", "stats-%s.json" % name); e.setdefault("created", 0)
    if not validates(e.get("token_hash", ""), token):   # token changed (e.g. a new -key) → refresh in place
        e["token_hash"] = tok_hash(token)
        # token_sha indexes the PREVIOUS token, and find_node_by_token skips the pbkdf2 fallback for any entry
        # that has one — leaving it here beside a new hash locks the node out for good ("invalid node token" on
        # every sync). Drop it and let the panel re-index on the node's first sync.
        e.pop("token_sha", None)
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600); os.fchmod(fd, 0o640)   # before its first byte; its group reads it: swg-sub is not root
with os.fdopen(fd, "w") as f: json.dump(nodes, f, indent=2)
PY
  then ok "auto-enrolled local node $(col "$C_GREEN" "$NODE_NAME") (single-pass master — no key to paste)"
  else warn "couldn't pre-write nodes.json — add the node in the panel (Nodes → Add node) and set NODE_TOKEN in .env"; fi
fi

# ───────────────────────── bring it up ─────────────────────────
# (port checks happen earlier: the panel port at the URL step, :80 at the TLS step for letsencrypt)
info "Starting compose profile '$PROFILE'$($BUILD && echo ' (building from source)')"
BUILDFLAG=""; $BUILD && BUILDFLAG=--build   # default pulls prebuilt images from GHCR
# ⚠️ SAY WHICH CODE IS ACTUALLY ABOUT TO RUN. CI publishes `ghcr.io/…:latest` on push to `main` and nowhere
# else, so a docker install FROM A BRANCH pulls main's image and the containers run main's code — while
# every script on the box, the host updater and the summary all say the branch. Measured: `bootstrap docker
# master -y` at SWG_REF=dev completed cleanly, wired an updater pinned to `dev`, and both containers
# reported 1.8.5-beta. The operator has no way to see it short of exec'ing into a container and reading
# VERSION. Nothing here can conjure an image that was never built — so say it, and name the one flag that
# does run the branch. (Silent on `main`, on a tag, and when SWG_IMAGE_TAG pins something deliberately.)
# ⚠️ …AND THE PIN LIVES IN `.env`, NOT IN THE SHELL. `.env.example` tells operators to put
# `SWG_IMAGE_TAG=sha-1a2b3c4` there and compose resolves it from there, so a re-install over an .env that
# already pins a real, existing image read `${SWG_IMAGE_TAG:-}` as empty and told the operator their
# containers would run `latest` — which was false. Ask the file too.
_pinned_tag(){ [ -n "${SWG_IMAGE_TAG:-}" ] && return 0
  [ -f "$INSTALL_DIR/.env" ] && [ -n "$(sed -n 's/^SWG_IMAGE_TAG=//p' "$INSTALL_DIR/.env" 2>/dev/null | sed -n 1p | sed 's/[[:space:]]*#.*//; s/[[:space:]]*$//')" ]; }
# A COMMIT (bootstrap's SWG_COMMIT — a going back by commit) is installed while SWG_REF is the branch the box tracks, so the
# branch test below stayed silent and the containers ran `latest` while every script said the commit (SOAK-3).
if ! $BUILD && ! _pinned_tag && [ -n "${SWG_COMMIT:-}" ]; then
  warn "installing scripts from commit $(b "$SWG_COMMIT"), but the CONTAINERS will run the published $(b latest) image —
    that commit's own is $(b "sha-${SWG_COMMIT:0:7}") (kept for every release commit): set $(b "SWG_IMAGE_TAG=sha-${SWG_COMMIT:0:7}")
    in $INSTALL_DIR/.env and re-run, or re-run with $(b --build) to build it from source."
elif ! $BUILD && ! _pinned_tag && [ -n "${SWG_REF:-}" ] && [ "${SWG_REF}" != main ]; then
  warn "installing scripts from $(b "$SWG_REF"), but the CONTAINERS will run the published $(b latest) image —
    images are built from $(b main), so there is none for $(b "$SWG_REF"). Re-run with $(b --build) to build
    this branch from source, or set $(b SWG_IMAGE_TAG) to an image tag that exists."
fi
# A re-install MUST refresh the prebuilt image first: compose's pull_policy is "missing", so a plain
# `up --force-recreate` rebuilds the container from the STALE local :latest — entrypoint/datapath fixes
# shipped in a newer image never reach a re-installed node (this is exactly how a stale entrypoint kept
# silently dropping an interface added on re-install). Pull the profile's image(s) up front, like update.sh.
# Skipped when --build (we're compiling locally) and non-fatal (offline → fall back to the local image).
# on_tty runs compose on the controlling terminal (/dev/tty) so it shows its live progress BAR — lc_init's
# log-capture pipe, a `| tee`, or the `exec bash` chain otherwise leave a non-tty and it drops to plain text.
if ! $BUILD; then
  if $DRYRUN; then echo "    [skip] (cd $INSTALL_DIR && $COMPOSE --profile $PROFILE pull)"
  else ( cd "$INSTALL_DIR" && on_tty $COMPOSE --profile "$PROFILE" pull ) \
         && ok "pulled current image(s) for profile $(b "$PROFILE")" \
         || warn "image pull failed — recreating from the local image (run $(b 'bootstrap update') for the newest)"
  fi
fi
# CONVERT bare→docker: the bare node stayed UP through every prompt + the image pull above. NOW — the last
# moment before the container binds its ports — stop+remove it. This is the atomic switch (old down → new up).
if [ "${SWG_CONVERT_DIR:-}" = convert-docker ] && ! $DRYRUN; then
  docker info >/dev/null 2>&1 \
    || die "the Docker daemon went away — refusing to tear the bare-metal install down. It is still serving; nothing was changed."
  # A live daemon is not a present IMAGE. The pull above is deliberately non-fatal (offline → use the local copy),
  # so on a first-ever convert with GHCR unreachable there is no local copy either: we would tear the bare-metal
  # panel down and then fail on "image not found", leaving the box with neither. Check before the point of no return.
  if ! $BUILD; then
    # ⚠️ ASK COMPOSE FOR THE IMAGE NAMES — never sed them out of the file. `image:` reads
    # `ghcr.io/sanityprotocol/swg-node:${SWG_IMAGE_TAG:-latest}`, a COMPOSE variable, and a `sed` returns it
    # VERBATIM: `docker image inspect` can then never match it, so this guard — whose whole job is to refuse
    # a convert when the image is missing — refused EVERY bare-metal → docker convert instead. The pull
    # directly above succeeds and prints "pulled current image(s)", and then this dies saying the image
    # "isn't available locally and couldn't be pulled", naming the unexpanded ${...} in a sentence that sends
    # the operator to look at their connectivity. Measured on svo-im 2026-09-08 with the image present and
    # freshly pulled; broken since the guard was introduced. `config --images` is compose resolving its own
    # file with its own .env, which is the only answer that agrees with what `up` will run.
    _imgs="$( cd "$INSTALL_DIR" && $COMPOSE --profile "$PROFILE" config --images 2>/dev/null | grep '^ghcr\.io/' | sort -u )"
    if [ -z "$_imgs" ]; then
      # Could not resolve them at all (a compose too old for `config --images`, or a broken file). Say so and
      # carry on: a guard that cannot answer must not be the thing that stops a convert — that is the bug
      # above, one step further along.
      warn "couldn't resolve the image names from compose — skipping the pre-switch image check"
    fi
    for _img in $_imgs; do
      case "$PROFILE:$_img" in host:*swg-node*|node:*swg-panel*) continue ;; esac   # other profile's image
      docker image inspect "$_img" >/dev/null 2>&1 \
        || die "$_img isn't available locally and couldn't be pulled — refusing to tear the bare-metal install down. It is still serving; nothing was changed. Fix connectivity (or re-run with --build) and try again."
    done
  fi
  info "Switching over — stopping the bare-metal services, then starting the container(s)…"
  [ "${SWG_CONVERT_KILL_PANEL:-}" = 1 ] && teardown_bare_panel   # host/master convert: stop+remove the bare panel (and move its state aside)
  [ "${SWG_CONVERT_KILL_PANEL:-}" = 1 ] && retire_carried_acme "$PREFIX$INSTALL_DIR/data/etc/acme"   # …and the host's copy of its acme entries (S9f)
  # ONLY tear the bare NODE down when its datapath is actually being converted (master/node). A HOST-only
  # convert moves just the panel → docker; the co-located bare node must stay UP + keep serving its peers.
  [ "$PROFILE" != host ] && lc_teardown_baremetal ${MIGRATED_TURNS:-}
  # WDTT servers are their own systemd units (not covered by lc_teardown_baremetal's interface/turn teardown) — stop
  # them at the switch so their DTLS/WG ports free up for the container's WDTT, and only NOW (past the point of no
  # return) so a mid-convert abort never drops WDTT while the bare node is still the live install.
  if [ "$PROFILE" != host ]; then
    stop_bare_wdtt    # stopped and deleted — a unit left behind is a later uninstall's "WDTT" component, which removes the live one
    stop_bare_csqtt   # same for csqtt — and its raw TUN, which outlives the process and would keep the iface name taken
  fi
fi
# swg-sub masks the panel's secret state with /dev/null (files) + tmpfs (dirs). A bind/tmpfs mount can only CREATE
# its mountpoint if the target already exists on the (read-only) ./data volumes — otherwise the container dies with
# "read-only file system". vault.json/escrow.json don't exist until a subscription vault is set up, panel-settings
# not until the panel first boots, and the tls/ + configs/ dirs may not exist yet on a fresh install or a convert
# that carried no vault. Pre-create them so swg-sub starts. (The node profile doesn't run swg-sub.)
# ⚠️ ONE guarded block. The helper below used to be called on its own line AFTER this `! $DRYRUN` block, so a
# `--dry-run` wrote four real (empty) files into /opt/swg-panel-docker — measured on a pristine box (1.8.7
# qualification S7) — and a node-only install got panel files it never mounts. update.sh already guards its call.
if [ "$PROFILE" != node ] && ! $DRYRUN; then
  mkdir -p "$INSTALL_DIR/data/lib/configs" "$INSTALL_DIR/data/etc/tls" 2>/dev/null || true
  ensure_docker_mask_files "$INSTALL_DIR"   # auth, panel-settings, vault, escrow — the four files swg-sub /dev/null-masks
fi
# ⚠️ THE PASSWORD LEAVES .env BEFORE `up` WHEN THE LOGIN ALREADY HOLDS IT. A container keeps the environment it was created
# with — `docker inspect`, config.v2.json — until the next compose up, so a password taken out after `up` stayed there
# (1.8.8 qualification, round 10, F94). A login this run applies (NEW_LOGIN) cannot hold it yet: that one is below — and
# not tried here, where it could only say "the login does not hold it yet … it stays there" moments before it went (q6,
# round 12).
if [ "$PROFILE" != node ] && ! $DRYRUN && [ "${NEW_LOGIN:-no}" != yes ]; then docker_env_forget_password "$INSTALL_DIR" 0; fi
if $DRYRUN; then echo "    [skip] (cd $INSTALL_DIR && $COMPOSE --profile $PROFILE up -d $RECREATE $BUILDFLAG)"
else
  for _c in $(case "$PROFILE" in node) echo swg-node;; host) echo swg-panel;; *) echo swg-panel swg-node;; esac); do docker ps -aq -f "name=$_c" 2>/dev/null | xargs -r docker rm -f >/dev/null 2>&1 || true; done   # drop any half-recreated/leftover container so `up` can't hit "container name already in use"
  ( cd "$INSTALL_DIR" && on_tty $COMPOSE --profile "$PROFILE" up -d $RECREATE $BUILDFLAG ); fi
# "re-installed AND UPDATED" only when a container that was already running now runs a different image. Same images
# (or nothing was running — an uninstall came first) → plain "re-installed". See _IMG_BEFORE above.
if [ "${LC_SUCCESS:-}" = reinstalled-updated ] && ! $DRYRUN; then
  _IMG_AFTER="$(docker inspect -f '{{.Name}} {{.Image}}' swg-panel swg-node 2>/dev/null | sort || true)"
  if [ -z "${_IMG_BEFORE:-}" ] || [ -z "$(printf '%s\n' "$_IMG_BEFORE" | grep -Fxv -f <(printf '%s\n' "$_IMG_AFTER") || true)" ]; then
    LC_SUCCESS=reinstalled
  fi
fi
$DRYRUN || rm -f /var/lib/swg-recovery 2>/dev/null || true   # stack is up → clear any convert-recovery marker

# After compose's "✔ Container … Started" lines the container(s) initialise silently (panel: start the server +
# issue TLS; node: bring up the datapath + first sync) — say what's happening so the wait below doesn't look hung.
if ! $DRYRUN; then
  case "$PROFILE" in host|master) info "Panel container started — waiting for the server to come up$([ "$TLS" != none ] && echo " + issue its $(b "$TLS") certificate")…";; esac
  case "$PROFILE" in node|master) info "Node container started — bringing up its datapath; it reports to the panel within a couple of syncs.";; esac
fi

# ── surface the cert outcome (don't let a silent self-signed fallback hide as a Cloudflare 526) ──
if [ "$PROFILE" != node ] && [ "$TLS" != none ] && ! $DRYRUN && have openssl; then
  # ⚠️ THE WAIT MUST OUTLAST THE ISSUANCE IT REPORTS ON. This was 6 tries x 2s — about twelve seconds.
  # A cloudflare (DNS-01) issuance waits on DNS propagation, and 60-120s is entirely normal, so the
  # panel is not listening yet, $iss stays empty, and the guard whose whole purpose is to catch a
  # silent fallback silently does nothing — on the one TLS mode most likely to need it. Scale the
  # budget to the mode actually chosen.
  _cert_wait=30
  case "$TLS" in cloudflare) _cert_wait=180;; letsencrypt|letsencrypt-ip) _cert_wait=90;; esac
  # ⚠️ …AND EACH LOOK ENDS ON ITS OWN. The budget is read BETWEEN the looks: one s_client whose connection was taken and never
  # answered waited for ever (most likely what kept a user's install from the CSQTT app at 30 % for an hour, over a panel that
  # worked: 2026-12-23, not shown on their server). A slow handshake has 10 s, then the next look. --foreground: a Ctrl-C still
  # reaches it (as git_clone_depth1).
  iss=""; _cert_t0="$(date +%s)"; _cert_to=""; have timeout && _cert_to="timeout --foreground -k 2 10"
  while [ "$(( $(date +%s) - _cert_t0 ))" -lt "$_cert_wait" ]; do
    # NB: '|| true' — a failed openssl pipeline must NOT abort the script under set -o pipefail
    iss="$(echo | $_cert_to openssl s_client -connect "127.0.0.1:$PANEL_PORT" -servername "$PANEL_DOMAIN" 2>/dev/null | openssl x509 -noout -issuer 2>/dev/null || true)"
    [ -n "$iss" ] && break
    sleep 3 || true
  done
  case "$iss" in
    *"CN=$PANEL_DOMAIN"|*"CN = $PANEL_DOMAIN")   # issuer == the domain ⇒ self-signed
      [ "$TLS" = selfsigned ] || {
        warn "TLS=$(b "$TLS") was selected, but the panel is serving a $(b 'SELF-SIGNED') cert — issuance failed and fell back."
        echo "         See why: $(b "$COMPOSE -f $INSTALL_DIR/docker-compose.yml logs swg-panel | grep -i cert")"
        echo "         letsencrypt needs :80 reachable (breaks behind Cloudflare); behind the orange cloud use"
        echo "         $(b cloudflare) (DNS-01) or $(b cf15), and set Cloudflare SSL/TLS to $(b 'Full (strict)')."
      } ;;
    "") # ⚠️ NEVER EXIT QUIET. This used to `: ;` — "port not up yet, skip" — which is indistinguishable
        # from a clean pass to anyone reading the install. If we could not read the certificate we do
        # not know whether issuance succeeded, and saying so is actionable where silence is not.
        warn "couldn't read the panel's certificate on 127.0.0.1:$PANEL_PORT within ${_cert_wait}s — it may still be issuing."
        echo "         This is NOT a failure on its own, but the cert was not verified. Check with:"
        echo "         $(b "$COMPOSE -f $INSTALL_DIR/docker-compose.yml logs swg-panel | grep -i cert")" ;;
    *) ok "panel is serving a real certificate (issuer:${iss#*=})" ;;
  esac
fi

# ⚠️ THE PASSWORD LEAVES .env ONCE THE PANEL HOLDS IT (lib/common.sh docker_env_forget_password) — a login applied by
# this run only (NEW_LOGIN): a kept one's .env already holds the placeholder.
if [ "${NEW_LOGIN:-no}" = yes ] && ! $DRYRUN; then
  _pw_was="$(sed -n 's/^PANEL_PASSWORD=//p' "$INSTALL_DIR/.env" 2>/dev/null | sed -n 1p)"
  docker_env_forget_password "$INSTALL_DIR" 90
  # …and the panel's container lets it go too: created from the .env that held it, `docker inspect` kept it (F94). One that
  # came in EXPORTED is not handed on from here: compose takes the environment over .env, so the re-created container got it
  # back (1.8.14). Not before the first start: compose reads a `$` or a ` #` in .env's line its own way, the environment as it is.
  export -n PANEL_PASSWORD
  if [ "$(sed -n 's/^PANEL_PASSWORD=//p' "$INSTALL_DIR/.env" 2>/dev/null | sed -n 1p)" != "$_pw_was" ]; then
    if ( cd "$INSTALL_DIR" && $COMPOSE --profile "$PROFILE" up -d swg-panel >/dev/null 2>&1 ); then
      info "…and the panel's container is re-created without it (a container keeps the environment it was created with)"
    else warn "couldn't re-create the panel's container — it keeps the password in its environment until the next update or re-install"; fi
  fi
fi

# ───────────────────────── one-click update wiring (host/master) ─────────────────────────
# A container can't recreate itself, so a docker panel gets the SAME mechanism as bare-metal: a root host
# path-unit watches the panel's data/lib/.update-request and runs a swg-ONLY update. The Update button just
# touches the trigger (the panel writes it via its SWG_UPDATE_TRIGGER env, set in .env above).
wire_host_updater(){
  local paths="" line="" _p
  case "$PROFILE" in
    host)   paths="$INSTALL_DIR/data/lib/.update-request";;
    master) paths="$INSTALL_DIR/data/lib/.update-request $INSTALL_DIR/data/node/.update-request";;
    node)   paths="$INSTALL_DIR/data/node/.update-request";;
    *) return 0;;
  esac
  if $DRYRUN; then echo "    [skip] wire host one-click updater (swg-update.path → ${paths// /, })"; return 0; fi
  # pre-create each trigger INSIDE its container (right owner — a root-created host file would be unwritable by the
  # unprivileged container user), BEFORE write_docker_updater stamps so the stamp lands newer. Only when missing.
  case "$PROFILE" in host|master) [ -e "$INSTALL_DIR/data/lib/.update-request" ]  || docker exec swg-panel sh -c ': > /var/lib/swg-panel/.update-request'  2>/dev/null || true;; esac
  case "$PROFILE" in node|master) [ -e "$INSTALL_DIR/data/node/.update-request" ] || docker exec swg-node  sh -c ': > /var/lib/swg-noded/.update-request' 2>/dev/null || true;; esac
  write_docker_updater   # shared writer (lib/common.sh): wrappers + service/timer + retire .path + stamp + enable
  ok "one-click update wired — the $(b Update) button runs a swg-only update on the host"
}
wire_host_updater

# The Docker root helper for ADDRESS changes (mirrors the updater above). A bare-metal panel runs unprivileged and
# delegates host jobs (rebind a listener, restart swg-sub) to swg-netctl; Docker has no swg-netctl, and a container
# can't `docker compose` the host. So the panel container writes the SAME netctl request to data/lib/netctl/queue,
# and THIS host unit drains that queue into `docker compose` actions (restart / recreate a service). Started by a
# .path unit (the host's inotify sees the container's write: a bind mount is the same inode) and by a 10 s timer, which
# covers a watch that died. Panel-bearing profiles only.
wire_docker_netctl(){
  case "$PROFILE" in host|master|host-node) ;; *) return 0;; esac
  # ⚠️ FROM THE SOURCE TREE, like update.sh's ensure_netctl_docker. It used to look only in $INSTALL_DIR/docker/,
  # which exists only after a --build (that is the one path that stages docker/). A default, image-pulling install
  # therefore NEVER wired the helper — "swg-netctl-docker missing" on every fresh panel — until the first update
  # healed it. The staged copy stays as a fallback for a run from a tree that lacks it.
  local drainer="$SRC/docker/swg-netctl-docker"
  [ -f "$drainer" ] || drainer="$INSTALL_DIR/docker/swg-netctl-docker"
  if $DRYRUN; then echo "    [skip] wire the docker address helper (swg-netctl-docker.timer → docker compose restart/up)"; return 0; fi
  [ -f "$drainer" ] || { warn "docker/swg-netctl-docker missing — one-click address changes will fall back to a manual restart"; return 0; }
  mkdir -p "$INSTALL_DIR/data/lib/netctl/queue" "$INSTALL_DIR/data/lib/netctl/status"   # the panel writes requests here (via the data/lib bind mount)
  # written beside and renamed in (as update.sh's refresh): a re-install over a live panel, whose 10 s timer may start the
  # drainer at any moment, never leaves the path missing or not yet executable
  install -m755 "$drainer" /usr/local/bin/swg-netctl-docker.new      # two commands, so a failure aborts (set -e), as one install did
  mv -f /usr/local/bin/swg-netctl-docker.new /usr/local/bin/swg-netctl-docker
  cat > /etc/systemd/system/swg-netctl-docker.service <<EOF
[Unit]
Description=swg-panel docker address helper (drains the netctl queue into docker compose actions)

[Service]
Type=oneshot
Environment=SWG_DOCKER_DIR=$INSTALL_DIR
ExecStart=/usr/local/bin/swg-netctl-docker
EOF
  cat > /etc/systemd/system/swg-netctl-docker.path <<EOF
[Unit]
Description=watch for swg-panel docker netctl requests (address changes)

[Path]
DirectoryNotEmpty=$INSTALL_DIR/data/lib/netctl/queue
Unit=swg-netctl-docker.service

[Install]
WantedBy=paths.target
EOF
  cat > /etc/systemd/system/swg-netctl-docker.timer <<EOF
[Unit]
Description=poll the swg-panel docker netctl queue (fallback for the path watch)

[Timer]
OnActiveSec=10s
OnUnitActiveSec=10s
AccuracySec=1s

[Install]
WantedBy=timers.target
EOF
  # The idle gate (lib/common.sh): the timer still starts the unit every 10 s — here it is the drainer — but the
  # Python drainer runs only when the queue holds something.
  netctl_gate_heal swg-netctl-docker.service "$(swg_netctl_docker_due_dropin_text)"
  systemctl daemon-reload 2>/dev/null || true
  systemctl enable --now swg-netctl-docker.path >/dev/null 2>&1 || warn "couldn't enable swg-netctl-docker.path"
  systemctl enable --now swg-netctl-docker.timer >/dev/null 2>&1 || warn "couldn't enable swg-netctl-docker.timer"
  ok "one-click address changes wired — the panel restarts swg-sub / rebinds via the host on Save"
}
wire_docker_netctl
if ! $DRYRUN; then docker_host_log_dropins; [ "$DOCKER_LOG_DROPINS_CHANGED" -gt 0 ] && { systemctl daemon-reload 2>/dev/null || true; }; fi
true   # the timer units' systemd lines capped (lib/common.sh); never fatal

# ── a convert invalidates a reverse proxy's vhost ──────────────────────────────────────────────────────────
# The cert dir just moved (/etc/swg-panel → the container's data/etc) and the upstream ports changed. nginx keeps
# serving its STALE in-memory config, so a broken vhost is invisible until something reloads — at which point
# `nginx -t` fails and the site is simply down. Repoint the vhost we wrote; report the operator's own. Convert
# only: a fresh install has nothing to repoint. (nginx_convert_fixup / ngx_upstream, lib/common.sh)
if [ "${SWG_CONVERT_DIR:-}" = convert-docker ] && [ "$PROFILE" != node ] && ! $DRYRUN; then
  nginx_convert_fixup "$INSTALL_DIR/data/etc/tls" \
    "$(ngx_upstream "$PANEL_LOCAL_PORT")" "$(ngx_upstream "$SUB_PORT")"
fi

# ───────────────────────── SUMMARY ─────────────────────────
# TLS=none → the operator fronts the panel + swg-sub with their OWN reverse proxy: print ready nginx/Caddy
# configs (both on :443, different subdomains → the two containers on loopback). Installs nothing.
if [ "$TLS" = none ] && { [ "$PROFILE" = host ] || [ "$PROFILE" = master ]; }; then
  print_proxy_configs "$INSTALL_DIR/reverse-proxy" "$PANEL_DOMAIN" "127.0.0.1:${PANEL_PORT}" "$PANEL_BASE" \
    "${SUB_DOMAIN:-sub.example.com}" "127.0.0.1:${SUB_PORT}"
fi

# A master sub-step (SWG_LC_PARENT=1) prints just a one-liner — convert.sh emits ONE unified summary at the very
# end of the master convert. An individual host/node convert (not a sub-step) prints its full summary here.
if [ "${SWG_LC_PARENT:-}" = 1 ]; then echo; ok "$PROFILE → docker done — continuing the master convert…"
# ⚠️ A DRY RUN HAS NOTHING TO SUMMARISE. print_summary describes the LIVE box (it reads the installed .env and
# `docker exec`s the running containers for their version), so on a dry run it announced "RE-INSTALL COMPLETE" and
# printed a "new login — save the password now" that had never been applied. Say what a dry run actually did.
elif $DRYRUN; then
  echo; ok "Dry run of the docker $(b "$PROFILE") $([ "$EXISTING_DOCKER" = yes ] && echo re-install || echo install) finished — nothing was installed or changed."
  if [ "$PROFILE" = node ]; then echo "    The node would sync to $(b "$PANEL_URL") ($([ -n "$TLS_FINGERPRINT" ] && echo "panel cert pinned, sha256 ${TLS_FINGERPRINT:0:16}…" || { [ -n "${_TLS_DRY_WOULD_PIN:-}" ] && echo "self-signed — the real run pins its certificate" || { [ "$TLS_VERIFY" = yes ] && echo "CA-verified" || echo "certificate NOT verified"; }; }))."
  else echo "    The panel would be served at $(b "$([ "$TLS" = none ] && echo http || echo https)://$PANEL_DOMAIN$(case "${PANEL_PORT:-443}" in 443) ;; *) printf ':%s' "$PANEL_PORT";; esac)${PANEL_BASE}/") (TLS $(b "$TLS"))."; fi
else
echo; ok "Docker install complete (profile: $PROFILE)."
# We MINTED this login → hand the plaintext to the summary, the only place it is ever shown (the auth file keeps
# just the pbkdf2 hash, so afterwards it can only be reset, never recovered). install-host has always done this;
# the docker path never did, so a fresh docker install generated a password and showed nobody — the operator was
# left with a brand-new panel and no way in short of resetting a login they had never seen.
# ⚠️ …but never one the operator GAVE (-pass / PANEL_PASSWORD=): they have it, and an unattended install's log held it
# (1.8.8 qualification, round 8). The summary says it was given.
if [ "${NEW_LOGIN:-no}" = yes ]; then
  if [ -n "${_GIVEN_PANEL_PASSWORD:-}" ]; then export SWG_SUMMARY_PASS_GIVEN=1; else export SWG_SUMMARY_PASS="$PANEL_PASSWORD"; fi
fi
print_summary "$([ -n "${SWG_CONVERT_DIR:-}" ] && echo CONVERSION || { [ "$EXISTING_DOCKER" = yes ] && echo RE-INSTALL || echo INSTALL; })" "$([ -n "${SWG_CONVERT_DIR:-}" ] && { [ "$PROFILE" = node ] && echo node || echo host; } || true)"
unset SWG_SUMMARY_PASS SWG_SUMMARY_PASS_GIVEN
[ "${KEPT_LOGIN:-no}" = yes ] && { echo; info "The panel login $(b "$PANEL_USER") was kept with its existing password — this re-install had none to set (.env keeps none once the panel holds its login). Forgot it? $(b 'docker exec -it swg-panel swg-passwd')"; }
fi   # end of the full summary (suppressed for a master sub-step)
# ───────────────────────── THE RUN'S RESULT (1.8.12 item 27, lib/common.sh) ─────────────────────────
# This installer never concluded that the panel is down: it read the served certificate (TLS modes only) and warned. The
# panel's own loopback door answers /healthz in every posture (compose publishes it on 127.0.0.1) — asked for up to 20 s
# more. Status 3 = installed, not working — the last word, after the summary. Not in a dry run, and not as part of a
# convert (every one of convert.sh's calls carries SWG_CONVERT_DIR; a convert's end is its own). A node's first sync is
# asked only when a result file is.
# ⚠️ "DID NOT START" ONLY WHEN THE CONTAINER IS NOT RUNNING. It issues its certificate BEFORE it starts serving, and a
# DNS-01 issuance can outlast every wait here: a container that runs and does not answer yet is said as that, and ends
# this run with status 3 only for a caller that asked for a result (it needs a verdict now; a person reads the line).
if ! $DRYRUN && [ -z "${SWG_CONVERT_DIR:-}" ]; then
  _res_why=""; _res_sync=""; _res_up=""; _res_wurl="${PANEL_URL:-}"
  if [ "$PROFILE" != node ]; then
    _res_up=no; _res_wurl="http://127.0.0.1:${PANEL_LOCAL_PORT}"
    if panel_wait_answer "http://127.0.0.1:${PANEL_LOCAL_PORT}/healthz" "$SWG_PANEL_WAIT"; then _res_up=yes; fi
    if [ "$_res_up" = no ]; then
      if [ "$(docker inspect -f '{{.State.Running}}{{.State.Restarting}}' swg-panel 2>/dev/null || true)" = truefalse ]; then
        warn "the panel's container runs but does not answer yet on 127.0.0.1:${PANEL_LOCAL_PORT} — it may still be issuing its certificate"
        [ -z "${SWG_RESULT_FILE:-}" ] || _res_why="the panel did not answer within the wait (it may still be issuing its certificate)"
      else _res_why="the panel is installed but did not start"
        warn "the panel did NOT start — its container is not running"; fi
      echo "    What went wrong:  $COMPOSE -f $INSTALL_DIR/docker-compose.yml logs --tail 40 swg-panel"
    fi
  fi
  if [ -n "${SWG_RESULT_FILE:-}" ] && [ "$PROFILE" != host ] && [ -z "$_res_why" ]; then
    info "Waiting for the node's first sync…"
    if node_first_sync "$_res_wurl" "$NODE_TOKEN" "$([ "$PROFILE" = master ] && echo no || echo "${TLS_VERIFY:-no}")" \
         "$([ "$PROFILE" = master ] || echo "${TLS_FINGERPRINT:-}")" 40; then _res_sync=yes; ok "the node synced with its panel"
    else _res_sync=no; _res_why="the node did not sync with its panel within 40 s"
      warn "$_res_why — what went wrong: $COMPOSE -f $INSTALL_DIR/docker-compose.yml logs --tail 40 swg-node"; fi
  fi
  swg_result_write "$([ -z "$_res_why" ] && echo yes || echo no)" "$_res_why" "$_res_up" "$INSTALL_DIR/data/etc/auth" "$_res_sync"
  [ -z "$_res_why" ] || swg_exit_not_working
fi
if $DRYRUN; then echo; ok "DRY RUN done — inspect ./dryrun$INSTALL_DIR/.env"; fi   # `if` (not `&&`) so a real run doesn't exit the script non-zero on its last command
