#!/usr/bin/env python3
"""Self-test — an installer says whether what it installed WORKS (1.8.12 item 27, D7; the csqtt app runs the installers
unattended and must be able to tell).

Before: the summary was text for people; "the panel is NOT running" ended the run with status 0; the Docker installer
never concluded a panel was down; nothing asked whether a node had reached its panel; the login's password was a word of
python's command line (readable by every user of the box); and the installers inherited their caller's umask — started
under 077 on alb-onyx (2026-11-27), the installer made /opt/swg-panel root-only and the panel died with 203/EXEC.

  [1] lib/common.sh swg_result_write / swg_result_begin, as shipped: SWG_RESULT_FILE holds one JSON object (mode 600):
      v, ok, why, `panel` {up, user} only where a panel was installed, `node` {synced} only where a first sync was
      asked — and nothing else: no address and no certificate (a copy of those worked out from the installer's
      variables was wrong in one serving setup after another, and nothing read it; the panel answers both itself);
      never a password;
      with the variable unset nothing is written. THE EXIT STATUS DECIDES, and nothing at the path is ever removed:
      a path that already exists (a file, a link, a directory), names a directory, is not absolute, or sits in a
      directory that does not exist or cannot be written, is refused before anything is installed and left as it was —
      so a file found there after a run that ended 0 or 3 can only be that run's own. No entry script and no helper
      removes the path (a removal at the start once deleted whatever a relative path named, before it was checked);
      the real bootstrap.sh and install-docker.sh, dying early with a file at the path, leave it exactly as it was, and
      the real install-host.sh and install-node.sh refuse such a path. AN INSTALL'S ONLY: the real convert.sh, update.sh
      and uninstall.sh refuse SWG_RESULT_FILE on their first line and change nothing (bootstrap.sh can route an install
      into a convert, whose steps are the installers)
  [2] lib/common.sh node_first_sync, as shipped, against a stub panel: synced only when /api/node/whoami's last_seen
      MOVES after the first answer — a node the panel saw before is not "synced" by that; a panel that never answers,
      or refuses the token, is "not synced"; and the wait ends by the clock (an address that drops packets costs a
      timeout a read)
  [3] each installer's own result block, lifted out AS SHIPPED: a panel that did not start → status 3 (with or without
      a result file); a node's first sync is asked only when a result file is; nothing in a dry run or as part of a
      convert; the Docker installer gets the verdict it lacked. A status-3 end is NOT a failed run to the lifecycle's
      EXIT trap (lib/common.sh _lc_exit, as shipped): that trap posts the run's last 20 lines as a failed state's error,
      and after the summary those lines can hold the password this run minted — and an LC_INSTALLED inherited from
      the caller (LC_* rides through sudo and ssh) does not turn a failed run into that (F7). A panel that holds its
      port but does not answer the probe is status 3 for a caller that asked for a result, unless its local node
      synced since (F3). Both installers wait for the panel the same bounded time (lib/common.sh panel_wait_answer,
      SWG_PANEL_WAIT = 40 s, by the clock and the count): it decides "did not start" and status 3, so a panel slow to
      start is not one that failed
  [4] the login's password is in the environment, never in a command line (install-host.sh mk_auth_file, the
      container's entrypoint) — and the login written still opens with it; nor is a node's enrolment key (the master's
      own as it is hashed, the Docker installer's nodes.json record, the lookup of a node's name by its key)
  [5] every entry script sets `umask 022` before its first command: under a caller's 077 the directories it makes are
      still readable by the service users

Run: python3 tests/installer_result_selftest.py      (0 = pass)
     --perturb   each change taken back out must turn ITS OWN check red ("N plants, N caught")
"""
import atexit, base64, hashlib, http.server, json, os, re, shutil, stat, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
SRCS = {"HOST": "install-host.sh", "NODE": "install-node.sh", "DOCKER": "install-docker.sh", "COMMON": "lib/common.sh",
        "ENTRY": "docker/entrypoint.sh", "BOOT": "bootstrap.sh", "UPDATE": "update.sh", "CONVERT": "convert.sh",
        "UNINSTALL": "uninstall.sh"}
PATHS = {k: os.environ.get("SWG_IRS_" + k) or os.path.join(ROOT, v) for k, v in SRCS.items()}
SRC = {k: open(p, encoding="utf-8").read() for k, p in PATHS.items()}

# (name, file key, anchor, replacement, the check that must go red)
PLANTS = [
    ("status", "HOST", '  [ -z "$_res_why" ] || swg_exit_not_working\nfi\n', "  :\nfi\n", "[3] install-host.sh: a panel that did not start → status 3"),
    ("raw-exit-host", "HOST", '  [ -z "$_res_why" ] || swg_exit_not_working\nfi\n', '  [ -z "$_res_why" ] || exit 3\nfi\n', "[3] install-host.sh: a panel that did not start → status 3"),
    ("raw-exit-node", "NODE", '"" "" no; swg_exit_not_working', '"" "" no; exit 3', "[3] install-node.sh: no sync → status 3, the file says so"),
    ("raw-exit-docker", "DOCKER", '  [ -z "$_res_why" ] || swg_exit_not_working\nfi\n', '  [ -z "$_res_why" ] || exit 3\nfi\n', "[3] install-docker.sh: a panel that does not answer → status 3"),
    ("lc-tail", "COMMON", 'elif [ "$rc" -ne 0 ] && [ -z "${LC_INSTALLED:-}" ]; then', 'elif [ "$rc" -ne 0 ]; then',
     "[3] a re-install that ends with status 3: the lifecycle's terminal is the install's own, and the run's last lines — the summary, a minted password in it — are posted nowhere"),
    ("lc-flag", "COMMON", "swg_exit_not_working(){ LC_INSTALLED=1; exit 3; }", "swg_exit_not_working(){ exit 3; }",
     "[3] a re-install that ends with status 3: the lifecycle's terminal is the install's own, and the run's last lines — the summary, a minted password in it — are posted nowhere"),
    ("clock", "COMMON", '  while [ "$t" -lt "$lim" ] && [ "$SECONDS" -lt "$end" ]; do\n    sleep 2; t=$((t + 2))', '  while [ "$t" -lt "$lim" ]; do\n    sleep 2; t=$((t + 2))',
     "[2] the wait ends by the clock, not after twenty slow reads (a 40 s wait: 5 reads at 10 s a round, not 21)"),
    ("link", "COMMON", "try:\n    os.unlink(tmp)\nexcept OSError:\n    pass\nfd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)",
     "fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)", "[1] a link left at the .tmp's place is never written through: the file is a new one of ours"),
    ("docker-convert", "DOCKER", 'if ! $DRYRUN && [ -z "${SWG_CONVERT_DIR:-}" ]; then\n  _res_why=""; _res_sync=""; _res_up=""',
     'if ! $DRYRUN; then\n  _res_why=""; _res_sync=""; _res_up=""', "[3] install-docker.sh: nothing in a dry run, nor as part of a convert"),
    ("sync-always", "HOST", '  if [ -n "${SWG_RESULT_FILE:-}" ] && [ "$HOST_HAS_WG" = yes ] && [ "$_res_up" = yes ]; then',
     '  if [ "$HOST_HAS_WG" = yes ] && [ "$_res_up" = yes ]; then', "[3] install-host.sh: no result file → the panel is not asked, status 0"),
    ("token-kept", "HOST", '_res_tok="$(python3 -c \'import json,sys;print((json.load(open(sys.argv[1])).get("panel") or {}).get("token") or "")\' '
     '"$PREFIX/etc/swg-agent/config.json" 2>/dev/null || true)"',
     '_res_tok="${LOCAL_TOKEN:-}"', "[3] install-host.sh: a master with a result file asks the local node's sync through the loopback door, with the key the node itself holds"),
    ("convert", "HOST", 'if ! $DRYRUN && [ -z "${SWG_CONVERT_DIR:-}" ] && [ "${SWG_DEFER_START:-}" != 1 ]; then\n  _res_why=""',
     'if ! $DRYRUN; then\n  _res_why=""', "[3] install-host.sh: nothing in a dry run, nor as a step of a convert"),
    ("node-status", "NODE", 'swg_result_write no "the node did not sync with its panel within 40 s" "" "" no; swg_exit_not_working',
     'swg_result_write no "the node did not sync with its panel within 40 s" "" "" no', "[3] install-node.sh: no sync → status 3, the file says so"),
    ("docker-verdict", "DOCKER", '      else _res_why="the panel is installed but did not start"', '      else :',
     "[3] install-docker.sh: a panel that does not answer → status 3"),
    ("docker-issuing", "DOCKER", '        [ -z "${SWG_RESULT_FILE:-}" ] || _res_why="the panel did not answer within the wait (it may still be issuing its certificate)"',
     '        _res_why="the panel did not answer within the wait (it may still be issuing its certificate)"',
     "[3] install-docker.sh: a container that runs but does not answer yet (still issuing): said as that — status 0 on a terminal, 3 for a caller that asked for a result"),
    ("docker-master", "DOCKER", '$([ "$PROFILE" = master ] && echo no || echo "${TLS_VERIFY:-no}")', '"${TLS_VERIFY:-no}"',
     "[3] install-docker.sh: a master's node is asked through the loopback door, with no certificate to verify"),
    ("exists", "COMMON", '  if [ -e "$f" ] || [ -L "$f" ]; then\n', '  if false; then\n',
     "[1] a path that already exists — a file, a link, a directory — is refused, and left exactly as it was"),
    ("exists-link", "COMMON", '  if [ -e "$f" ] || [ -L "$f" ]; then\n', '  if [ -e "$f" ]; then\n',
     "[1] a path that already exists — a file, a link, a directory — is refused, and left exactly as it was"),
    ("only-convert", "CONVERT", '[ -z "${SWG_RESULT_FILE:-}" ] || { echo "✗ SWG_RESULT_FILE belongs to an install — this command writes no result and changes nothing with it set; run it without SWG_RESULT_FILE" >&2; exit 1; }   # before anything (lib/common.sh)\n', "", "[1] an install's only: convert.sh, update.sh and uninstall.sh refuse it on their first line and change nothing"),
    ("only-update", "UPDATE", '[ -z "${SWG_RESULT_FILE:-}" ] || { echo "✗ SWG_RESULT_FILE belongs to an install — this command writes no result and changes nothing with it set; run it without SWG_RESULT_FILE" >&2; exit 1; }   # before anything (lib/common.sh)\n', "", "[1] an install's only: convert.sh, update.sh and uninstall.sh refuse it on their first line and change nothing"),
    ("only-uninstall", "UNINSTALL", '[ -z "${SWG_RESULT_FILE:-}" ] || { echo "✗ SWG_RESULT_FILE belongs to an install — this command writes no result and changes nothing with it set; run it without SWG_RESULT_FILE" >&2; exit 1; }   # before anything (lib/common.sh)\n', "", "[1] an install's only: convert.sh, update.sh and uninstall.sh refuse it on their first line and change nothing"),
    ("host-begin", "HOST", "\nswg_result_begin   # SWG_RESULT_FILE", "\n: swg_result_begin   # SWG_RESULT_FILE",
     "[1] the real install-host.sh and install-node.sh refuse a path that already exists, and leave it as it was"),
    ("dir-name", "COMMON", '  case "$f" in */) echo', '  case "$f" in */NEVER) echo',
     "[1] a path that ends in / is refused as a directory"),
    ("removes-boot", "BOOT", "\numask 022", '\numask 022\n[ -z "${SWG_RESULT_FILE:-}" ] || rm -f -- "$SWG_RESULT_FILE"',
     "[1] nothing removes the result's path: no entry script, no helper"),
    ("removes-docker", "DOCKER", "\numask 022", '\numask 022\n[ -z "${SWG_RESULT_FILE:-}" ] || rm -f -- "$SWG_RESULT_FILE"',
     "[1] install-docker.sh that dies early (a bad profile), with a file at the path: status 1, the file exactly as it was"),
    ("dir-check", "COMMON", '  { [ -d "$d" ] && [ -w "$d" ]; } || { echo', '  true || { echo',
     "[1] a directory that does not exist is refused before anything is installed; a new file's path in one that does passes"),
    ("wait-short", "HOST", 'panel_wait_answer "$_pu" "$SWG_PANEL_WAIT"', 'panel_wait_answer "$_pu" 12',
     "[3] both installers wait for the panel the same bounded time"),
    ("wait-docker", "DOCKER", 'panel_wait_answer "http://127.0.0.1:${PANEL_LOCAL_PORT}/healthz" "$SWG_PANEL_WAIT"', 'panel_wait_answer "http://127.0.0.1:${PANEL_LOCAL_PORT}/healthz" 10',
     "[3] install-docker.sh: a panel that answers only after twenty tries is up"),
    ("wait-clock", "COMMON", '  while [ "$t" -lt "$lim" ] && [ "$SECONDS" -lt "$end" ]; do\n    curl -kfsS', '  while [ "$t" -lt "$lim" ]; do\n    curl -kfsS',
     "[3] panel_wait_answer: until it answers, or the wait ends by the clock and by the count"),
    ("relative", "COMMON", '  case "$f" in /*) ;; *) echo "✗ SWG_RESULT_FILE must be an absolute path (got: $f)" >&2; exit 1;; esac\n', "",
     "[1] a path that is not absolute is refused, before anything is installed, and nothing it names is touched"),
    ("dry-stale", "HOST", "\nswg_result_begin   # SWG_RESULT_FILE", "\n$DRYRUN || swg_result_begin   # SWG_RESULT_FILE",
     "[1] every installer checks the result's path at its start, in a dry run too"),
    ("lc-inherited", "COMMON", 'LC_SUCCESS=""; LC_WITHHELD=""; LC_INSTALLED=""\n', 'LC_SUCCESS=""; LC_WITHHELD=""\n',
     "[3] an LC_INSTALLED inherited from the caller does not turn a failed run into an installed one"),
    ("flags-reset", "HOST", 'PANEL_UP=""; PANEL_SLOW=""   # this run\'s own verdicts, never a value the caller\'s environment carried in\n', "",
     "[3] install-host.sh: the run's two verdict flags are its own: cleared before the probe, whatever the caller's environment held"),
    ("slow-ok", "HOST", '  [ -n "${PANEL_SLOW:-}" ] && [ -n "${SWG_RESULT_FILE:-}" ] && [ "$_res_sync" != yes ] && {', '  false && {',
     "[3] install-host.sh: a panel that holds its port but does not answer — status 3 for a caller that asked for a result, unless its local node synced since"),
    ("slow-always", "HOST", '  [ -n "${PANEL_SLOW:-}" ] && [ -n "${SWG_RESULT_FILE:-}" ] && [ "$_res_sync" != yes ] && {', '  [ -n "${PANEL_SLOW:-}" ] && {',
     "[3] install-host.sh: a panel that holds its port but does not answer — status 3 for a caller that asked for a result, unless its local node synced since"),
    ("slow-mark", "HOST", "      PANEL_SLOW=1     # status 3 only for a caller that asked for a result (below), as install-docker.sh does\n", "",
     "[3] install-host.sh: its probe marks a panel that holds its port and does not answer — and leaves PANEL_UP as it was"),
    ("url-back", "COMMON", '    p = {"up": e("R_PUP") == "yes", "user": ""}', '    p = {"up": e("R_PUP") == "yes", "user": "", "url": ""}',
     "[1] a master: v, ok, why, panel {up, user}, node {synced} — and nothing else"),
    # swg_result_write's own open, by its comment: two more writers of lib/common.sh open the same way (card secret-files)
    ("mode", "COMMON", "os.O_NOFOLLOW, 0o600)   # a new file of ours, never a link's target", "os.O_NOFOLLOW, 0o644)   # a new file of ours, never a link's target",
     "[1] the file is root's alone (600)"),
    ("moved", "COMMON", '    if [ -n "$cur" ] && [ "$cur" != "$base" ]; then return 0; fi', '    if [ -n "$cur" ]; then return 0; fi',
     "[2] a node the panel saw before, whose daemon never reaches it now: not synced"),
    ("argv-host", "HOST", 'SWG_PW="$BASIC_PASS" python3 - "$BASIC_USER" > "$PREFIX$ETC_DIR/auth" <<\'PYAUTH\'\nimport sys, os, hashlib, base64\nu, pw = sys.argv[1], os.environ["SWG_PW"]',
     'python3 - "$BASIC_USER" "$BASIC_PASS" > "$PREFIX$ETC_DIR/auth" <<\'PYAUTH\'\nimport sys, os, hashlib, base64\nu, pw = sys.argv[1], sys.argv[2]',
     "[4] install-host.sh: the password is in no command line"),
    ("argv-docker", "ENTRY", 'SWG_PW="$PANEL_PASSWORD" python3 - "$PANEL_USER" > "$SWG_PANEL_AUTH" <<\'PY\'\nimport sys, os, hashlib, base64\nu, pw = sys.argv[1], os.environ["SWG_PW"]',
     'python3 - "$PANEL_USER" "$PANEL_PASSWORD" > "$SWG_PANEL_AUTH" <<\'PY\'\nimport sys, os, hashlib, base64\nu, pw = sys.argv[1], sys.argv[2]',
     "[4] the container's entrypoint: the password is in no command line"),
    # the line as it was, whole — the key a trailing word again — so the snippet RUNS and the argv check is what catches it
    # (review F1: a plant that left sys.argv[1] with no word behind it was caught by its IndexError, not by the check)
    ("key-host", "HOST", """SWG_TOK="$LOCAL_TOKEN" python3 -c 'import hashlib,os,base64;t=os.environ["SWG_TOK"].encode();s=os.urandom(16);h=hashlib.pbkdf2_hmac("sha256",t,s,200000);print("pbkdf2_sha256$200000$"+base64.b64encode(s).decode()+"$"+base64.b64encode(h).decode())')\"""",
     """python3 -c 'import hashlib,os,base64,sys;t=sys.argv[1].encode();s=os.urandom(16);h=hashlib.pbkdf2_hmac("sha256",t,s,200000);print("pbkdf2_sha256$200000$"+base64.b64encode(s).decode()+"$"+base64.b64encode(h).decode())' "$LOCAL_TOKEN")\"""",
     "[4] install-host.sh: the local node's key is in no command line, and its hash is the key's"),
    ("key-docker", "DOCKER", 'if SWG_TOK="$NODE_TOKEN" python3 - "$ndir/nodes.json" "$NODE_NAME" "$NODE_COLOR" "$_EP_SEED" <<\'PY\'\nimport sys, os, json, hashlib, base64\npath, name, color, given_ep = sys.argv[1:5]\ntoken = os.environ["SWG_TOK"]\n',
     'if python3 - "$ndir/nodes.json" "$NODE_NAME" "$NODE_COLOR" "$_EP_SEED" "$NODE_TOKEN" <<\'PY\'\nimport sys, os, json, hashlib, base64\npath, name, color, given_ep, token = sys.argv[1:6]\n',
     "[4] install-docker.sh: the node's key is in no command line, and the record it writes is the key's"),
    ("key-lookup", "COMMON", '  SWG_TOK="$2" python3 - "$1" <<\'PY\' 2>/dev/null || true\nimport json,os,sys,hashlib,base64\ntry: nodes=json.load(open(sys.argv[1]))\nexcept Exception: sys.exit(0)\ntb=os.environ["SWG_TOK"].encode()',
     '  python3 - "$1" "$2" <<\'PY\' 2>/dev/null || true\nimport json,os,sys,hashlib,base64\ntry: nodes=json.load(open(sys.argv[1]))\nexcept Exception: sys.exit(0)\ntb=sys.argv[2].encode()',
     "[4] lib/common.sh: a node's name is found by its key with the key in no command line"),
    ("umask", "HOST", "\numask 022\n", "\n", "[5] install-host.sh sets umask 022 before its first command"),
]

# ⚠️ NEVER AS ROOT. This gate runs the REAL entry scripts (bootstrap.sh, the three installers, convert.sh, update.sh,
# uninstall.sh) to their refusals; as a user each one also stops at its own root check. A plant removes exactly such a
# guard — as root, the real uninstall, update or install behind it would run on this box. A plain run as root is refused
# too: it could only skip those checks and still end ALL PASS, a green no one could tell from a real one (item27-result F19).
if os.geteuid() == 0:
    print("refused: this gate runs the real entry scripts, and its plants remove their guards — never as root (run it as a user)")
    sys.exit(2)
if "--perturb" in sys.argv:
    bad = 0
    for name, key, old, new, must in PLANTS:
        src = SRC[key]
        if src.count(old) != 1:
            print("  %-14s STALE ANCHOR (%d) — this plant would plant nothing" % (name, src.count(old))); bad += 1; continue
        d = tempfile.mkdtemp(prefix="irs-plant-")
        f = os.path.join(d, os.path.basename(PATHS[key]))
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(src.replace(old, new))
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, **{"SWG_IRS_" + key: f}),
                           capture_output=True, text=True, timeout=300)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-14s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in r.stderr else "NOT CAUGHT")))
        bad += not red
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    sys.exit(1 if bad else 0)

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:1200]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


SB = tempfile.mkdtemp(prefix="irs-")
atexit.register(shutil.rmtree, SB, True)
H, N, D, C, E = SRC["HOST"], SRC["NODE"], SRC["DOCKER"], SRC["COMMON"], SRC["ENTRY"]
_END = re.compile(r"^(?:\}|.*; \})$", re.M)


def fn(src, name):
    """One shell function, as shipped: a one-liner, or from `name(){` to the first line that closes it."""
    m = re.search(r"^%s\(\)\{.*$" % re.escape(name), src, re.M)
    assert m, name
    if m.group(0).rstrip().endswith("; }"):
        return m.group(0) + "\n"
    return src[m.start():_END.search(src, m.end()).end()] + "\n"


def block(src, heading):
    """The installer's own result block: the first `if` at column 0 after its heading, to the `fi` that closes it (the first
    `fi` at column 0). Keyed on the heading, so a changed condition is still lifted and judged."""
    a = src.index("\nif ", src.index(heading)) + 1
    return src[a:src.index("\nfi\n", a) + 4]


def bash(script, **env):
    r = subprocess.run(["bash", "-c", script], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL,
                       env=dict({"PATH": os.environ["PATH"], "HOME": SB}, **env), start_new_session=True)
    return r.returncode, r.stdout + r.stderr


LIB = ('set -euo pipefail\ninfo(){ echo "INFO $*"; }\nok(){ echo "OK $*"; }\nwarn(){ echo "WARN $*" >&2; }\n'
       + fn(C, "swg_result_begin") + fn(C, "swg_result_write") + fn(C, "swg_exit_not_working")
       + "SWG_PANEL_WAIT=40\n" + fn(C, "panel_wait_answer"))

# ── [1] the result file ──────────────────────────────────────────────────────────────────────────────────────
print("[1] swg_result_write / swg_result_begin, as shipped")


AUTH = os.path.join(SB, "auth")
open(AUTH, "w").write("item27adm:pbkdf2_sha256$200000$c2FsdA==$aGFzaA==\n")
SECRET = "S3cret-pass-0f-the-run"


def result(args, name="r.json", **env):
    f = os.path.join(SB, name)
    with open(f, "w") as fh:
        fh.write('{"stale": true}\n')
    rc, out = bash(LIB + "rm -f -- \"$SWG_RESULT_FILE\"\nswg_result_begin\nswg_result_write %s\n" % args,
                   SWG_RESULT_FILE=f, BASIC_PASS=SECRET, PANEL_PASSWORD=SECRET, **env)
    try:
        return rc, out, json.load(open(f)), open(f).read(), stat.S_IMODE(os.stat(f).st_mode)
    except (OSError, ValueError):
        return rc, out, None, "", 0


rc, out, d, raw, mode = result('yes "" yes "%s" yes' % AUTH)
check("[1] a master: v, ok, why, panel {up, user}, node {synced} — and nothing else", rc == 0 and d is not None
      and d.get("v") == 1 and d.get("ok") is True and d.get("why") == "" and d.get("panel") == {"up": True, "user": "item27adm"}
      and d.get("node") == {"synced": True} and sorted(d) == ["node", "ok", "panel", "v", "why"], (rc, out, d))
check("[1] the file is root's alone (600)", mode == 0o600, oct(mode))
check("[1] never a password: no such key, and the run's password is nowhere in it", "pass" not in raw.lower() and SECRET not in raw, raw)
rc, out, d, raw, mode = result('no "the panel is installed but did not start" no "%s" ""' % AUTH)
check("[1] a panel that did not start: ok false, why, panel.up false, no node", d is not None and d.get("ok") is False
      and "did not start" in d.get("why", "") and d["panel"] == {"up": False, "user": "item27adm"} and "node" not in d, d)
rc, out, d, raw, mode = result('yes "" "" "" yes')
check("[1] a node: no panel in it", d == {"v": 1, "ok": True, "why": "", "node": {"synced": True}}, d)
rc, out, d, raw, mode = result('yes "" yes "%s" ""' % os.path.join(SB, "nope"))
check("[1] a login that cannot be read leaves its field empty, the file still written", d is not None and d["panel"] == {"up": True, "user": ""}, d)
victim = os.path.join(SB, "victim"); open(victim, "w").write("someone else's file\n")
lf = os.path.join(SB, "linked.json")
os.symlink(victim, lf + ".tmp")
rc, out = bash(LIB + 'swg_result_begin\nswg_result_write yes "" "" "" yes\n', SWG_RESULT_FILE=lf)
try:
    ld = json.load(open(lf))
except (OSError, ValueError):
    ld = None
check("[1] a link left at the .tmp's place is never written through: the file is a new one of ours",
      open(victim).read() == "someone else's file\n" and ld == {"v": 1, "ok": True, "why": "", "node": {"synced": True}}
      and not os.path.islink(lf) and stat.S_IMODE(os.stat(lf).st_mode) == 0o600 and not os.path.lexists(lf + ".tmp"), (rc, out, ld, open(victim).read()))
f0 = os.path.join(SB, "unset.json")
rc, out = bash(LIB + 'swg_result_begin\nswg_result_write yes "" yes "%s" yes\necho RC=$?\n' % AUTH)
check("[1] SWG_RESULT_FILE unset: nothing is written, nothing fails", rc == 0 and "RC=0" in out and not os.path.exists(f0)
      and not [x for x in os.listdir(SB) if x.endswith(".tmp")], (rc, out))
old = os.path.join(SB, "rel-old.json"); open(old, "w").write('{"ok": false}\n')
rc, out = bash(LIB + 'cd "%s"\nswg_result_begin\necho "WENT-ON"\n' % SB, SWG_RESULT_FILE="rel-old.json")
check("[1] a path that is not absolute is refused, before anything is installed, and nothing it names is touched",
      rc == 1 and "must be an absolute path (got: rel-old.json)" in out and "WENT-ON" not in out and open(old).read() == '{"ok": false}\n', (rc, out))
calls = {k: re.findall(r"^(swg_result_begin\b.*)$", SRC[k], re.M) for k in ("HOST", "NODE", "DOCKER")}   # the call, not the first line's comment
check("[1] every installer checks the result's path at its start, in a dry run too",
      all(len(v) == 1 and v[0].startswith("swg_result_begin ") for v in calls.values()), calls)


def begin(path):
    return bash(LIB + 'swg_result_begin\necho "WENT-ON"\n', SWG_RESULT_FILE=path)


ex = os.path.join(SB, "exists.json"); open(ex, "w").write('{"v": 1, "ok": true}\n')
exl = os.path.join(SB, "exists-link.json"); os.symlink(os.path.join(SB, "nowhere"), exl)        # a dangling link
exd = os.path.join(SB, "exists-dir"); os.makedirs(exd)
got = [begin(ex), begin(exl), begin(exd)]
check("[1] a path that already exists — a file, a link, a directory — is refused, and left exactly as it was",
      all(g[0] == 1 and "already exists" in g[1] and "WENT-ON" not in g[1] for g in got) and open(ex).read() == '{"v": 1, "ok": true}\n'
      and os.path.islink(exl) and os.path.isdir(exd), [(g[0], g[1][-120:]) for g in got])
rc, out = begin(os.path.join(SB, "a-dir") + "/")
check("[1] a path that ends in / is refused as a directory", rc == 1 and "not a directory" in out and "WENT-ON" not in out, (rc, out))
rc, out = begin(os.path.join(SB, "no-such-dir", "r.json"))
rc2, out2 = begin(os.path.join(SB, "fine.json"))
check("[1] a directory that does not exist is refused before anything is installed; a new file's path in one that does passes",
      rc == 1 and "does not exist or cannot be written" in out and "WENT-ON" not in out and rc2 == 0 and "WENT-ON" in out2, (rc, out, rc2, out2))
ro = os.path.join(SB, "ro"); os.makedirs(ro); os.chmod(ro, 0o555)          # (never root here: root writes a read-only directory anyway)
rc, out = begin(os.path.join(ro, "r.json")); os.chmod(ro, 0o755)
check("[1] …and one this run cannot write is refused too", rc == 1 and "cannot be written" in out and "WENT-ON" not in out, (rc, out))
rm_lines = {k: [l for l in SRC[k].splitlines() if re.search(r"\brm\b[^#]*SWG_RESULT_FILE", l) and not l.lstrip().startswith("#")]
            for k in ("BOOT", "HOST", "NODE", "DOCKER", "COMMON", "UPDATE", "CONVERT", "UNINSTALL")}
check("[1] nothing removes the result's path: no entry script, no helper", not any(rm_lines.values()), rm_lines)


def early_death(script, *argv, **env):
    """The REAL entry script, in a box of its own, with a file at the result path: it dies early with status 1 — and
    the file is exactly as it was. The status says there is no verdict. No network: a proxy to a closed port."""
    box = tempfile.mkdtemp(prefix="early-", dir=SB); f = os.path.join(box, "old.json")
    open(f, "w").write('{"v": 1, "ok": true, "why": ""}\n')
    r = subprocess.run(["bash", script] + list(argv), capture_output=True, text=True, timeout=60, cwd=box, stdin=subprocess.DEVNULL,
                       env=dict({"PATH": os.environ["PATH"], "HOME": box, "http_proxy": "http://127.0.0.1:9",
                                 "https_proxy": "http://127.0.0.1:9", "SWG_RESULT_FILE": f}, **env), start_new_session=True)
    return r.returncode, r.stdout + r.stderr, (open(f).read() if os.path.exists(f) else None)


rc, out, kept = early_death(PATHS["BOOT"], "no-such-command")
check("[1] bootstrap.sh that dies early (an unknown command), with a file at the path: status 1, the file exactly as it was",
      rc == 1 and "unknown command" in out and kept == '{"v": 1, "ok": true, "why": ""}\n', (rc, kept, out[-300:]))
rc, out, kept = early_death(PATHS["DOCKER"], PROFILE="bogus")
check("[1] install-docker.sh that dies early (a bad profile), with a file at the path: status 1, the file exactly as it was",
      rc == 1 and "profile must be" in out and kept == '{"v": 1, "ok": true, "why": ""}\n', (rc, kept, out[-300:]))
got = [early_death(PATHS["HOST"]), early_death(PATHS["NODE"])]
check("[1] the real install-host.sh and install-node.sh refuse a path that already exists, and leave it as it was",
      all(g[0] == 1 and "already exists" in g[1] and g[2] == '{"v": 1, "ok": true, "why": ""}\n' for g in got), [(g[0], g[1][-200:]) for g in got])


def only_install(script, *argv):
    """The REAL command, with SWG_RESULT_FILE naming a new path: status 1, the refusal its only words, nothing written."""
    box = tempfile.mkdtemp(prefix="only-", dir=SB); f = os.path.join(box, "new.json")
    r = subprocess.run(["bash", script] + list(argv), capture_output=True, text=True, timeout=60, cwd=box, stdin=subprocess.DEVNULL,
                       env={"PATH": os.environ["PATH"], "HOME": box, "http_proxy": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9",
                            "SWG_RESULT_FILE": f}, start_new_session=True)
    out = (r.stdout + r.stderr).strip()
    return r.returncode, out, os.listdir(box)


got = [only_install(PATHS["CONVERT"], "docker", "baremetal", "master"), only_install(PATHS["UPDATE"], "-y"), only_install(PATHS["UNINSTALL"], "-y")]
check("[1] an install's only: convert.sh, update.sh and uninstall.sh refuse it on their first line and change nothing",
      all(g[0] == 1 and g[1].startswith("✗ SWG_RESULT_FILE belongs to an install") and "\n" not in g[1] and g[2] == [] for g in got),
      [(g[0], g[1][-200:], g[2]) for g in got])

# ── [2] the first sync ───────────────────────────────────────────────────────────────────────────────────────
print("\n[2] node_first_sync, as shipped, against a stub panel")
SEQ, HITS = {"answers": [], "i": 0}, []


class Stub(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append((self.path, self.headers.get("Authorization", "")))
        i = min(SEQ["i"], len(SEQ["answers"]) - 1); SEQ["i"] += 1
        code, seen = SEQ["answers"][i]
        body = json.dumps({"ok": True, "data": {"name": "n1", "last_seen": seen}} if code == 200 else {"ok": False}).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def log_message(self, *a):
        pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stub)
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = "http://127.0.0.1:%d" % srv.server_address[1]
SYNC = ('set -uo pipefail\n@SLEEP@\n' + fn(C, "panel_req") + fn(C, "_node_last_seen") + fn(C, "node_first_sync"))


def sync(answers, url=URL, lim=8, sleep="sleep(){ SECONDS=0; }"):      # no real waiting, and the clock held still: the COUNT decides
    SEQ["answers"], SEQ["i"] = answers, 0
    del HITS[:]
    rc, out = bash(SYNC.replace("@SLEEP@", sleep) + 'node_first_sync "%s/" tok-123 no "" %d; echo "RC=$?"\n' % (url, lim), no_proxy="127.0.0.1", NO_PROXY="127.0.0.1")
    return "RC=0" in out, out


got, out = sync([(200, 100), (200, 100), (200, 105)])
check("[2] last_seen moves after the first answer: synced", got, out)
check("[2] …asked of /api/node/whoami with the node's own token", bool(HITS) and HITS[0][0] == "/api/node/whoami" and HITS[0][1] == "Bearer tok-123", HITS[:1])
got, out = sync([(200, None), (200, None), (200, 7)])
check("[2] a node the panel never saw, then sees: synced", got, out)
got, out = sync([(200, 100)])
check("[2] a node the panel saw before, whose daemon never reaches it now: not synced", not got, out)
got, out = sync([(200, None)])
check("[2] a node the panel never sees: not synced", not got, out)
got, out = sync([(503, None), (503, None), (200, 100), (200, 100), (200, 104)], lim=12)
check("[2] the first ANSWER is the baseline: the panel coming up late does not count as a sync by itself", got and SEQ["i"] >= 5, (out, SEQ["i"]))
got, out = sync([(401, None)])
check("[2] the token is refused: not synced", not got, out)
got, out = sync([(200, 1)], url="http://127.0.0.1:1")
check("[2] no panel answers at all: not synced", not got, out)
# a panel that drops packets: every read costs its 8 s timeout — here the clock is moved instead of waited on
got, out = sync([(200, 100)] * 10 + [(200, 105)], lim=40, sleep='sleep(){ SECONDS=$((SECONDS + $1 + 8)); }')
check("[2] the wait ends by the clock, not after twenty slow reads (a 40 s wait: 5 reads at 10 s a round, not 21)", not got and 2 <= SEQ["i"] <= 6, (out, SEQ["i"]))

# ── [3] the panel wait ──────────────────────────────────────────────────────────────────
print("\n[3] panel_wait_answer, as shipped")
WB = os.path.join(SB, "waitbin"); os.makedirs(WB)
open(os.path.join(WB, "curl"), "w").write('#!/bin/sh\necho x >> "$WLOG"\n[ "$(wc -l < "$WLOG")" -gt "${AFTER:-1000}" ]\n')
os.chmod(os.path.join(WB, "curl"), 0o755)


def wait(after, sleep="sleep(){ :; }"):
    log = os.path.join(SB, "wait.log"); open(log, "w").close()
    rc, out = bash(LIB + sleep + '\nrc=0; panel_wait_answer http://127.0.0.1:1/ "$SWG_PANEL_WAIT" || rc=$?; echo "RC=$rc"\n',
                   PATH=WB + ":" + os.environ["PATH"], WLOG=log, AFTER=str(after))
    return (out.strip().splitlines() or ["(no output: %s)" % rc])[-1], sum(1 for _ in open(log))


got = [wait(0), wait(20), wait(10 ** 6), wait(10 ** 6, "sleep(){ SECONDS=$((SECONDS + 10)); }")]
check("[3] panel_wait_answer: until it answers, or the wait ends by the clock and by the count",
      got[0] == ("RC=0", 1) and got[1] == ("RC=0", 21) and got[2] == ("RC=1", 41) and got[3][0] == "RC=1" and got[3][1] <= 6, got)
sites = [l.strip() for k in ("HOST", "DOCKER") for l in SRC[k].splitlines() if "panel_wait_answer " in l and not l.lstrip().startswith("#")]
check("[3] both installers wait for the panel the same bounded time",
      len(sites) == 2 and all('"$SWG_PANEL_WAIT"' in x for x in sites) and "\nSWG_PANEL_WAIT=40\n" in C, sites)

# ── [3] the installers' own blocks ───────────────────────────────────────────────────────────────────────────
print("\n[3] each installer's result block, as shipped")
STUBS = (LIB + 'node_first_sync(){ echo "SYNC-ASKED url=$1 tok=$2 verify=$3 fp=[$4]"; return "${SYNC_RC:-0}"; }\nsleep(){ :; }\n'
         + "trap 'echo \"AT-EXIT LC_INSTALLED=[${LC_INSTALLED:-}]\"' EXIT\n")
NOTFAILED = "AT-EXIT LC_INSTALLED=[1]"          # a status-3 end is marked "installed" for the lifecycle's EXIT trap
HB = block(H, "THE RUN'S RESULT (1.8.12 item 27)")
# a RE-install: the local node's enrolment is kept, so LOCAL_TOKEN (minted on a first install only) is not set at all
HV = ('DRYRUN=${T_DRY:-false}; HOST_HAS_WG=${T_WG:-yes}; LOCAL_PORT=8088; PANEL_DOMAIN=203.0.113.77; PORT=443; PREFIX=%s\n'
      'PANEL_BASE=""; TLS_MODE=letsencrypt-ip; ETC_DIR=%s; SERVE_MODE=internal\n' % (SB, SB))
os.makedirs(os.path.join(SB, "etc", "swg-agent"))
open(os.path.join(SB, "etc", "swg-agent", "config.json"), "w").write(json.dumps({"panel": {"url": "http://127.0.0.1:8088", "token": "tok-kept"}}))


def host(name=None, **env):
    f = os.path.join(SB, name) if name else ""
    if f and os.path.exists(f):
        os.remove(f)
    rc, out = bash(STUBS + HV + HB + 'echo "REACHED-END"\n', **({"SWG_RESULT_FILE": f} if f else {}), **env)
    d = json.load(open(f)) if f and os.path.exists(f) else None
    return rc, out, d


rc, out, d = host(PANEL_UP="no")
rc2, out2, d2 = host("h1.json", PANEL_UP="no")
check("[3] install-host.sh: a panel that did not start → status 3", rc == 3 and "REACHED-END" not in out and rc2 == 3
      and NOTFAILED in out and NOTFAILED in out2 and d2 is not None and d2["ok"] is False and d2["panel"]["up"] is False and "node" not in d2 and "SYNC-ASKED" not in out + out2, (rc, out, rc2, d2))
rc, out, d = host()
check("[3] install-host.sh: no result file → the panel is not asked, status 0", rc == 0 and "REACHED-END" in out and "SYNC-ASKED" not in out
      and "Waiting" not in out, (rc, out))
rc, out, d = host("h2.json")
check("[3] install-host.sh: a master with a result file asks the local node's sync through the loopback door, with the key the node itself holds",
      rc == 0 and "SYNC-ASKED url=http://127.0.0.1:8088 tok=tok-kept verify=no fp=[]" in out and d is not None and d["ok"] is True
      and d["node"] == {"synced": True} and d["panel"] == {"up": True, "user": "item27adm"}, (rc, out, d))
rc, out, d = host("h3.json", SYNC_RC="1")
check("[3] install-host.sh: the local node does not sync → status 3, the file says which", rc == 3 and NOTFAILED in out and d is not None and d["ok"] is False
      and d["panel"]["up"] is True and d["node"] == {"synced": False} and "did not sync" in d["why"], (rc, d))
rc, out, d = host("h4.json", T_WG="no")
check("[3] install-host.sh: a panel alone (no local node): no sync asked, no node in the file", rc == 0 and "SYNC-ASKED" not in out
      and d is not None and d["ok"] is True and "node" not in d, (rc, out, d))
_reset = H.index('PANEL_UP=""; PANEL_SLOW=""') if 'PANEL_UP=""; PANEL_SLOW=""' in H else -1
check("[3] install-host.sh: the run's two verdict flags are its own: cleared before the probe, whatever the caller's environment held",
      0 < _reset < H.index('  _pu="$(panel_probe_url)"') and H.count("PANEL_SLOW=1 ") == 1, _reset)
SLOW = "the panel runs but did not answer within the wait"
got = [host("s1.json", PANEL_SLOW="1", T_WG="no"), host(PANEL_SLOW="1", T_WG="no"), host("s2.json", PANEL_SLOW="1"),
       host("s3.json", PANEL_SLOW="1", SYNC_RC="1")]
check("[3] install-host.sh: a panel that holds its port but does not answer — status 3 for a caller that asked for a result, unless its local node synced since",
      got[0][0] == 3 and got[0][2]["ok"] is False and got[0][2]["panel"]["up"] is False and got[0][2]["why"] == SLOW and NOTFAILED in got[0][1]
      and got[1][0] == 0 and "REACHED-END" in got[1][1]
      and got[2][0] == 0 and got[2][2]["ok"] is True and got[2][2]["panel"]["up"] is True and got[2][2]["node"] == {"synced": True}
      and got[3][0] == 3 and got[3][2]["panel"]["up"] is False and "did not sync" in got[3][2]["why"], [(g[0], g[2]) for g in got])
_pr = H[H.index('    if panel_owns_port "$_bp"; then'):H.index("      PANEL_UP=no\n")]
check("[3] install-host.sh: its probe marks a panel that holds its port and does not answer — and leaves PANEL_UP as it was",
      "\n      PANEL_SLOW=1 " in _pr and "PANEL_UP" not in _pr and "\n    else\n" in _pr, _pr[-300:])
got = [host("h5.json", PANEL_UP="no", T_DRY="true"), host("h6.json", PANEL_UP="no", SWG_CONVERT_DIR="convert-bare"),
       host("h7.json", PANEL_UP="no", SWG_DEFER_START="1")]
check("[3] install-host.sh: nothing in a dry run, nor as a step of a convert", all(r[0] == 0 and "REACHED-END" in r[1] and r[2] is None for r in got),
      [(r[0], r[2]) for r in got])

NB = block(N, "# THE RUN'S RESULT (1.8.12 item 27, lib/common.sh)")
NV = 'DRYRUN=${T_DRY:-false}; PANEL_URL=https://panel.example.org; NODE_TOKEN=tok-node; TLS_VERIFY=yes; TLS_FINGERPRINT=""\n'


def node(name=None, **env):
    f = os.path.join(SB, name) if name else ""
    if f and os.path.exists(f):
        os.remove(f)
    rc, out = bash(STUBS + NV + NB + 'echo "REACHED-END"\n', **({"SWG_RESULT_FILE": f} if f else {}), **env)
    return rc, out, (json.load(open(f)) if f and os.path.exists(f) else None)


rc, out, d = node("n1.json")
check("[3] install-node.sh: a result file asks the sync with the run's own trust; synced → status 0", rc == 0 and "REACHED-END" in out
      and "SYNC-ASKED url=https://panel.example.org tok=tok-node verify=yes fp=[]" in out and d == {"v": 1, "ok": True, "why": "", "node": {"synced": True}}, (rc, out, d))
rc, out, d = node("n2.json", SYNC_RC="1")
check("[3] install-node.sh: no sync → status 3, the file says so", rc == 3 and NOTFAILED in out and "REACHED-END" not in out and d is not None and d["ok"] is False
      and d["node"] == {"synced": False}, (rc, out, d))
got = [node(), node("n3.json", T_DRY="true")]
check("[3] install-node.sh: no result file, or a dry run: nothing asked, nothing written", all(r[0] == 0 and "SYNC-ASKED" not in r[1] and r[2] is None for r in got), got)

DB = block(D, "THE RUN'S RESULT (1.8.12 item 27, lib/common.sh)")
CURL = os.path.join(SB, "bin"); os.makedirs(CURL)
open(os.path.join(CURL, "curl"), "w").write('#!/bin/sh\necho "curl $*" >> "$CURL_LOG"\n[ "${CURL_UP:-yes}" = yes ] && [ "$(wc -l < "$CURL_LOG")" -gt "${CURL_AFTER:-0}" ]\n')
os.chmod(os.path.join(CURL, "curl"), 0o755)
open(os.path.join(CURL, "docker"), "w").write('#!/bin/sh\n[ "$1" = inspect ] && echo "${DOCKER_STATE:-falsefalse}"\nexit 0\n')
os.chmod(os.path.join(CURL, "docker"), 0o755)
DV = ('DRYRUN=${T_DRY:-false}; PROFILE=${T_PROFILE:-master}; PANEL_URL=https://swg-panel:8443; PANEL_LOCAL_PORT=8088; NODE_TOKEN=tok-d\n'
      'TLS_VERIFY=yes; TLS_FINGERPRINT=abc; COMPOSE="docker compose"; INSTALL_DIR=%s; PANEL_DOMAIN=p.example.org; PANEL_PORT=8443\n'
      'PANEL_BASE=""; TLS=letsencrypt\n' % SB)
os.makedirs(os.path.join(SB, "data", "etc"), exist_ok=True)
shutil.copy(AUTH, os.path.join(SB, "data", "etc", "auth"))


def docker(name=None, **env):
    f = os.path.join(SB, name) if name else ""
    if f and os.path.exists(f):
        os.remove(f)
    log = os.path.join(SB, "curl.log"); open(log, "w").close()
    rc, out = bash(STUBS + DV + DB + 'echo "REACHED-END"\n', PATH=CURL + ":" + os.environ["PATH"], CURL_LOG=log,
                   **({"SWG_RESULT_FILE": f} if f else {}), **env)
    return rc, out, (json.load(open(f)) if f and os.path.exists(f) else None), open(log).read()


rc, out, d, cl = docker(CURL_UP="no")
rc2, out2, d2, _ = docker("d1.json", CURL_UP="no")
check("[3] install-docker.sh: a panel that does not answer → status 3", rc == 3 and "did NOT start" in out and "http://127.0.0.1:8088/healthz" in cl
      and NOTFAILED in out and NOTFAILED in out2 and rc2 == 3 and d2 is not None and d2["ok"] is False and d2["panel"]["up"] is False and "node" not in d2 and "SYNC-ASKED" not in out2, (rc, out, d2))
rc, out, d, cl = docker(CURL_UP="no", DOCKER_STATE="truefalse")
rc2, out2, d2, _ = docker("d1b.json", CURL_UP="no", DOCKER_STATE="truefalse")
check("[3] install-docker.sh: a container that runs but does not answer yet (still issuing): said as that — status 0 on a terminal, 3 for a caller that asked for a result",
      rc == 0 and "does not answer yet" in out and "did NOT start" not in out and "REACHED-END" in out
      and rc2 == 3 and d2 is not None and d2["ok"] is False and d2["panel"]["up"] is False and "did not answer within the wait" in d2["why"], (rc, out, rc2, d2))
rc, out, d, cl = docker("d1c.json", CURL_AFTER="20")
check("[3] install-docker.sh: a panel that answers only after twenty tries is up",
      rc == 0 and d is not None and d["ok"] is True and d["panel"]["up"] is True and cl.count("healthz") == 21, (rc, d, cl.count("healthz")))
rc, out, d, cl = docker()
check("[3] install-docker.sh: a panel that answers, no result file: status 0, the node is not asked", rc == 0 and "REACHED-END" in out
      and "SYNC-ASKED" not in out and cl.count("healthz") == 1, (rc, out, cl))
rc, out, d, cl = docker("d2.json")
check("[3] install-docker.sh: a master's node is asked through the loopback door, with no certificate to verify",
      rc == 0 and "SYNC-ASKED url=http://127.0.0.1:8088 tok=tok-d verify=no fp=[]" in out and d is not None and d["ok"] is True
      and d["node"] == {"synced": True} and d["panel"] == {"up": True, "user": "item27adm"}, (rc, out, d))
rc, out, d, cl = docker("d3.json", T_PROFILE="node")
check("[3] install-docker.sh: a node: its own panel address and trust, no panel in the file, no local probe",
      rc == 0 and "SYNC-ASKED url=https://swg-panel:8443 tok=tok-d verify=yes fp=[abc]" in out and d == {"v": 1, "ok": True, "why": "", "node": {"synced": True}}
      and "healthz" not in cl, (rc, out, d, cl))
rc, out, d, cl = docker("d4.json", T_PROFILE="host")
check("[3] install-docker.sh: a panel alone: no node asked or reported", rc == 0 and "SYNC-ASKED" not in out and d is not None and "node" not in d and d["ok"] is True, (rc, out, d))
got = [docker("d5.json", CURL_UP="no", T_DRY="true"), docker("d6.json", CURL_UP="no", SWG_CONVERT_DIR="convert-docker")]
check("[3] install-docker.sh: nothing in a dry run, nor as part of a convert", all(r[0] == 0 and r[2] is None and "healthz" not in r[3] for r in got),
      [(r[0], r[2], r[3]) for r in got])

LCX = ('set -uo pipefail\nLC_OP=reinstall; LC_ABORT=""; LC_HANDOFF=""; LC_DONE=""; LC_SUCCESS=reinstalled; LC_OUT=""; LC_ATEXIT=""\n'
       + fn(C, "_lc_success") + fn(C, "_lc_prefix") + fn(C, "lc_emit") + fn(C, "_lc_exit") + fn(C, "swg_exit_not_working")
       + 'rec(){ printf "EMIT[%%s][%%s]\\n" "$1" "$2"; }; LC_EMIT=rec\nLC_LOG="%s/lc.log"\n'
         'printf "INSTALL COMPLETE\\n  new login — password: %%s\\n" "$PW" > "$LC_LOG"\ntrap _lc_exit EXIT\n' % SB)
rc, out = bash(LCX + "swg_exit_not_working\n", PW=SECRET)
rc1, out1 = bash(LCX + "exit 1\n", PW=SECRET)
check("[3] a re-install that ends with status 3: the lifecycle's terminal is the install's own, and the run's last lines — the summary, a minted password in it — are posted nowhere",
      rc == 3 and "EMIT[reinstalled][]" in out and "failed" not in out and SECRET not in out and not os.path.exists(os.path.join(SB, "lc.log")), (rc, out))
check("[3] …while a run that really failed is still reported as failed, with its last lines", rc1 == 1 and "EMIT[reinstall-failed][" in out1 and "INSTALL COMPLETE" in out1, (rc1, out1))
_reset = next(l for l in C.splitlines() if l.startswith('LC_OP=""; LC_EMIT=""; LC_LOG="";'))        # lib/common.sh, as it is sourced
rc2, out2 = bash(_reset + "\n" + LCX + "exit 1\n", PW=SECRET, LC_INSTALLED="1")
check("[3] an LC_INSTALLED inherited from the caller does not turn a failed run into an installed one",
      rc2 == 1 and "EMIT[reinstall-failed][" in out2, (rc2, out2))

# ── [4] the password ─────────────────────────────────────────────────────────────────────────────────────────
print("\n[4] the login's password, off every command line")
SHIM = os.path.join(SB, "shim"); os.makedirs(SHIM)
REAL = shutil.which("python3")
open(os.path.join(SHIM, "python3"), "w").write('#!/bin/sh\nprintf "%%s\\n" "$*" >> "$ARGV_LOG"\nexec %s "$@"\n' % REAL)
os.chmod(os.path.join(SHIM, "python3"), 0o755)


def opens(line, pw):
    try:
        user, h = line.strip().split(":", 1)
        _alg, it, salt, want = h.split("$")
        return base64.b64encode(hashlib.pbkdf2_hmac("sha256", pw.encode(), base64.b64decode(salt), int(it))).decode() == want
    except Exception:
        return False


def auth_block(src, first, last):
    a = src.index(first)
    return src[a:src.index("\n" + last + "\n", a) + len(last) + 2]


for label, src, first, last, pre, out_file in (
        ("install-host.sh", H, 'python3 - "$BASIC_USER"', "PYAUTH", 'BASIC_USER=item27adm; BASIC_PASS="$PW"; PREFIX=%s; ETC_DIR=/etc-h\n' % SB, os.path.join(SB, "etc-h", "auth")),
        ("the container's entrypoint", E, 'python3 - "$PANEL_USER"', "PY", 'PANEL_USER=item27adm; PANEL_PASSWORD="$PW"; SWG_PANEL_AUTH=%s/etc-d/auth\n' % SB, os.path.join(SB, "etc-d", "auth"))):
    a = src.index(first)
    a = src.rindex("\n", 0, a) + 1                       # the whole command line, with what stands before `python3`
    blk = src[a:src.index("\n" + last + "\n", a) + len(last) + 2]
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    log = os.path.join(SB, "argv.log"); open(log, "w").close()
    rc, out = bash("set -euo pipefail\n" + pre + blk, PATH=SHIM + ":" + os.environ["PATH"], ARGV_LOG=log, PW=SECRET)
    argv = open(log).read()
    line = open(out_file).read() if os.path.exists(out_file) else ""
    check("[4] %s: the password is in no command line" % label, rc == 0 and argv.strip() != "" and SECRET not in argv, (rc, out, argv))
    check("[4] %s: the login written still opens with it" % label, line.startswith("item27adm:pbkdf2_sha256$") and opens(line, SECRET), line[:60])

# …and a node's enrolment key (the follow-up card): three places handed it to python as a word of its command line — the
# master's own key as it is hashed, the Docker installer's nodes.json record, and the lookup of a node's name by its key
KEY = "N0de-Key_0f-the-run-0123"


def key_ok(th, key):
    try:
        _a, it, salt, want = th.split("$")
        return base64.b64encode(hashlib.pbkdf2_hmac("sha256", key.encode(), base64.b64decode(salt), int(it))).decode() == want
    except Exception:
        return False


def keyrun(script):
    log = os.path.join(SB, "argv-key.log"); open(log, "w").close()
    rc, out = bash("set -euo pipefail\n" + script, PATH=SHIM + ":" + os.environ["PATH"], ARGV_LOG=log, KEY=KEY)
    return rc, out, open(log).read()


a = H.index('LOCAL_TOKHASH="$(')
rc, out, argv = keyrun('LOCAL_TOKEN="$KEY"\n' + H[H.rindex("\n", 0, a) + 1:H.index("\n", a) + 1] + 'printf "%s" "$LOCAL_TOKHASH"\n')
check("[4] install-host.sh: the local node's key is in no command line, and its hash is the key's", rc == 0 and argv.strip() != "" and KEY not in argv and key_ok(out.strip(), KEY),
      (rc, out[:80], argv[:200]))
a = D.index('python3 - "$ndir/nodes.json"')
a = D.rindex("\n", 0, a) + 1
# the command of the `if`, with its heredoc — whatever the command starts with: a plant that puts the key back as a word
# then runs too, and is caught by the argv check, not by an `if` left with no `then` (review F1)
blk = re.sub(r"^(\s*)if ", r"\1", D[a:D.index("\nPY\n", a) + 4], count=1)
nd = os.path.join(SB, "ndir"); os.makedirs(nd)
rc, out, argv = keyrun('ndir=%s; NODE_NAME=box1; NODE_TOKEN="$KEY"; NODE_COLOR=""; _EP_SEED=203.0.113.9\n' % nd + blk)
try:
    rec = list(json.load(open(os.path.join(nd, "nodes.json"))).values())[0]
except (OSError, ValueError, IndexError):
    rec = {}
check("[4] install-docker.sh: the node's key is in no command line, and the record it writes is the key's", rc == 0 and argv.strip() != "" and KEY not in argv
      and rec.get("name") == "box1" and key_ok(rec.get("token_hash") or "", KEY), (rc, out[-300:], argv[:200], rec))
rc, out, argv = keyrun(fn(C, "panel_node_name_tok") + 'panel_node_name_tok "%s" "$KEY"\n' % os.path.join(nd, "nodes.json"))
check("[4] lib/common.sh: a node's name is found by its key with the key in no command line", rc == 0 and out.strip() == "box1" and argv.strip() != "" and KEY not in argv, (rc, out, argv[:200]))

# ── [5] the umask ────────────────────────────────────────────────────────────────────────────────────────────
print("\n[5] the entry scripts' own umask")
for key in ("HOST", "NODE", "DOCKER", "BOOT", "UPDATE", "CONVERT"):
    lines = SRC[key].splitlines()
    i = lines.index("set -euo pipefail")
    nxt = next((l for l in lines[i + 1:] if l.strip() and not l.lstrip().startswith("#")), "").split("#")[0].strip()
    um = next((n for n, l in enumerate(lines) if l.split("#")[0].strip() == "umask 022"), None)
    head = "\n".join(l for l in lines[:um + 1] if l.strip() != "{") if um is not None else "set -euo pipefail"
    d5 = os.path.join(SB, "um-" + key)
    rc, out = bash("umask 077\n" + head + '\nmkdir -p "%s/opt/swg-panel"\numask\nstat -c %%a "%s/opt/swg-panel"\n' % (d5, d5))
    check("[5] %s sets umask 022 before its first command" % SRCS[key], nxt == "umask 022" and rc == 0 and out.split() == ["0022", "755"], (nxt, rc, out))

print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d\n  " % len(FAILS) + "\n  ".join(FAILS)))
sys.exit(1 if FAILS else 0)
