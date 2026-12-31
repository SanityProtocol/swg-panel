#!/usr/bin/env python3
"""Self-test — MRTT from upstream, the panel's half (1.8.12 item 33, docs/MRTT-UPSTREAM-UPDATES-PLAN.md D1–D4, D7).

Upstream (ttrroyy/MRTT) releases its server as one archive, mrtt_server-v<X>.tar.gz, with a .sha256 beside it. The panel
no longer names a build of ours: it reads upstream's newest, and its operator's Update moves every MRTT server on it, as
a turn proxy's — the panel mirrors the version first, then stores it.

  [1] D1 newest   the 302 of releases/latest → mrtt-<X.Y[.Z]>; a -legacy Latest, an odd tag, no answer → "" (nothing offered)
  [2] D1 by line  _turn_latest_for and Settings' update check take upstream's newest for MRTT's LINE (mrtt@mrtt, the fork
                  alone, csqtt@mrtt); MRTT on 2.5's line (a switch pending) keeps 2.5's build; csqtt 2.1 keeps ours
  [3] order       _mrtt_ver_cmp by numbers (2.10 > 2.9, 2.1 = 2.1.0, a non-MRTT string below every MRTT one);
                  _turn_behind: a node OLDER than upstream's newest is behind, one NEWER (a deleted release) is not
  [4] D2 version  no file, an unreadable one, a wrong shape or value, one older than MRTT_BASE → MRTT_BASE; a stored newer one
                  wins; the csqtt reply names it;
                  /api/csqtt/versions lists it, the older mirrored versions (never a newer one) and the node's hold, newest
                  first; /api/csqtt/version holds a listed version and refuses one that is not
  [5] D3 Update   mirrored → stored (file, event "Updating MRTT"), holds untouched; already newest → ok, nothing done;
                  GitHub silent → a refusal (200 ok:false — a front replaces a 5xx with its own page), nothing stored;
                  the mirror failing → its reason, nothing stored; still downloading after the wait → "downloading",
                  then stored when it lands; a download failing then → ONE event, a second click meanwhile adding none;
                  the wait plus the Latest lookup stays under nginx's 60 s; the store only moves forward
  [6] D4 mirror   one download per version gives both arches (exact members, nothing else extracted; sums recorded for
                  the rollback menu; archive and temp files gone); a concurrent second caller joins it; a checksum
                  mismatch, no .sha256, a missing member, a member that is a link or reached through "../", an archive
                  over its cap, a member over its cap, and the decompressed-data stop → nothing stored, the reason said
  [7] D4 keys     the node door maps a csqtt request for mrtt-<X> to upstream's key (and 2.5.3 to ours); the prune's
                  needed set keeps MRTT's version, its holds and what nodes run under that key; the prune keeps the newest 5
  [8] D7 access   MRTT_REACH_FROM (2.1) and every newer MRTT version vouch on raw — MRTT_BASE moving on takes it from no node
                  held on 2.1 — an older one does not, nor any on wg
  [9] removed     (1.8.14, docs/MRTT-GONE-RELEASE-1814-PLAN.md) the author deleted the panel's own version: a node asking for it
                  makes the panel take his newest — mirrored, then stored, an event, nobody pressed anything; an HTTP error
                  that is not 404, no answer, a newest that is not newer or does not download, and a removed version only a
                  hold names → nothing stored; the reply names a node the newer version it runs, and its hold before both

Hermetic: curl is a fake (no network); one panel module, its stores in a temp dir.
Run: python3 tests/mrtt_upstream_selftest.py        (0 = pass)
     --plant NAME    the defect it names, planted → RED  (names: see PLANTS)
"""
import gzip, hashlib, importlib.machinery, importlib.util, io, json, os, shutil, subprocess, sys, tarfile, tempfile, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PLANT = sys.argv[sys.argv.index("--plant") + 1] if "--plant" in sys.argv else ""
PLANTS = {
    "legacy":    ('    m = re.search(r"/releases/tag/v(\\d{1,4}\\.\\d{1,4}(?:\\.\\d{1,4})?)$", (r.stdout or "").strip())',
                  '    m = re.search(r"/releases/tag/v([^/]+)$", (r.stdout or "").strip())'),
    "byfork":    ('        return _mrtt_latest() if _l == "mrtt" else _csqtt_current_version(_l)',
                  '        return _mrtt_latest() if fork.partition("@")[0] == "mrtt" else _csqtt_current_version(_l)'),
    "cmp":       ("    if inst.startswith(\"mrtt-\") and latest.startswith(\"mrtt-\"):\n", "    if False:\n"),
    "numcmp":    ("        return [int(x) for x in re.findall(r\"\\d+\", s[5:])] if s.startswith(\"mrtt-\") else []",
                  "        return [x for x in re.findall(r\"\\d+\", s[5:])] if s.startswith(\"mrtt-\") else []"),
    "base":      ('        v = v if isinstance(v, str) and _MRTT_VER_RE.match(v) else MRTT_BASE',
                  '        v = v if isinstance(v, str) else MRTT_BASE'),
    "floor":     ('        v = _MRTT_VER["v"] = v if _mrtt_ver_cmp(v, MRTT_BASE) > 0 else MRTT_BASE', '        v = _MRTT_VER["v"] = v'),
    "newer":     ('if _MRTT_VER_RE.match(t["tag"]) and _mrtt_ver_cmp(t["tag"], cur) < 0}', 'if _MRTT_VER_RE.match(t["tag"])}'),
    "nohold":    ("    if _MRTT_VER_RE.match(held or \"\"):\n        vs.add(held)\n", ""),
    "storefirst": ("        job = _mrtt_mirror_job(to)\n        if job is not None and not job[\"done\"].wait(MRTT_UPDATE_WAIT_S):",
                   "        _mrtt_store(to)\n        job = _mrtt_mirror_job(to)\n        if job is not None and not job[\"done\"].wait(MRTT_UPDATE_WAIT_S):"),
    "current":   ("        if _mrtt_ver_cmp(to, _mrtt_version()) <= 0:   # already the newest",
                  "        if to == \"\":   # already the newest"),
    "later":     ("                threading.Thread(target=_mrtt_store_when_in, args=(to, job), name=\"mrtt-update\", daemon=True).start()\n",
                  "                pass\n"),
    "twowait":   ('                first, job["update"] = not job.get("update"), True', '                first, job["update"] = True, True'),
    "code502":   ('            return 200, {"ok": False, **perr("GitHub did not answer', '            return 502, {"ok": False, **perr("GitHub did not answer'),
    "wait60":    ("MRTT_UPDATE_WAIT_S = 20 ", "MRTT_UPDATE_WAIT_S = 60 "),
    "backward":  ("    with _MRTT_STORE_LOCK:\n        if _mrtt_ver_cmp(to, _mrtt_version()) <= 0:\n            return \"\"\n",
                  "    with _MRTT_STORE_LOCK:\n"),
    "nosha":     ('        if _turn_sha256_file(arc) != want[0].lower():', '        if False:'),
    "prefix":    ("            if arch not in left or not m.isreg():", "            if arch not in left:"),
    "anyname":   ("            arch = m.name[len(prefix):] if m.name.startswith(prefix) else \"\"",
                  "            arch = m.name.rsplit(\"-\", 1)[-1]"),
    "bomb":      ("            raise ValueError(\"the archive unpacks to more than %d MB — not read further\" % (MRTT_UNPACKED_MAX >> 20))", "            pass"),
    "member":    ("            if m.size > MRTT_MEMBER_MAX:", "            if False:"),
    "onejob":    ("        job = _MRTT_JOBS.get(tag)\n        if job is None:", "        job = None\n        if job is None:"),
    "nosums":    ("            _TURN_SUMS.update({MRTT_OWNER + \"|\" + tag + \"|\" + a: s for a, s in sums.items()})", "            pass"),
    "door":      ("                owner = _csqtt_mirror_owner(tag)   # MRTT:", "                pass   # MRTT:"),
    "needed":    ("    add(MRTT_OWNER, _mrtt_version())          # MRTT's", "    pass          # MRTT's"),
    "neededrun": ('            add(MRTT_OWNER if c.get("line") == "mrtt" else _csqtt_mirror_owner(text(c.get("version"))), c.get("version"))',
                  '            add(CSQTT_MIRROR_OWNER, c.get("version"))'),
    "vouch":     ("    if csq and path == \"raw\" and str(version).startswith(\"mrtt-\") and _mrtt_ver_cmp(version, MRTT_REACH_FROM) > 0:", "    if False:"),
    "floorbase": ('    "mrtt":      {"raw": (MRTT_REACH_FROM,)},', '    "mrtt":      {"raw": (MRTT_BASE,)},'),
    "stay":      ("    elif gone and tag == _mrtt_version() and not _mrtt_mirrored(tag):", "    elif False:"),
    "anyerr":    ('        if r.returncode == 22 and (r.stdout or "").split()[-1:] == ["404"]:', '        if r.returncode == 22:'),
    "holdmoves": ("    elif gone and tag == _mrtt_version() and not _mrtt_mirrored(tag):", "    elif gone and not _mrtt_mirrored(tag):"),
    "notnewer":  ("    if _mrtt_ver_cmp(to, gone) <= 0:\n        return\n", "    if not to:\n        return\n"),
    "unmirrored": ("    if not _mrtt_mirror_wait(to, 1300):       # past", "    if True:       # past"),
    "nameold":   ("            if _MRTT_VER_RE.match(v) and _mrtt_ver_cmp(v, best) > 0:", "            if False:"),
    "holdlast":  ("        return held or best", "        return best"),
}
FAILS = []
def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:400]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)

src = open(os.path.join(ROOT, "swg-panel-server"), encoding="utf-8").read()
if PLANT:
    a, b = PLANTS[PLANT]
    assert src.count(a) == 1, "plant anchor not unique/absent — this run would measure nothing: " + PLANT
    src = src.replace(a, b)
TMP = tempfile.mkdtemp(prefix="mrtt-upstream-")
prog = os.path.join(TMP, "swg-panel-server"); open(prog, "w", encoding="utf-8").write(src)
os.environ["SWG_NO_REEXEC"] = "1"
ld = importlib.machinery.SourceFileLoader("mrtt_upstream_panel", prog)
P = importlib.util.module_from_spec(importlib.util.spec_from_loader(ld.name, ld))
try:
    ld.exec_module(P)
except SystemExit:
    pass

STATE = os.path.join(TMP, "state"); os.makedirs(STATE)
STATS = os.path.join(TMP, "stats"); os.makedirs(STATS)
P.TURN_BINS_DIR = os.path.join(STATE, "turn-bins")
P.TURN_SUMS_PATH = os.path.join(STATE, "turn-sums.json")
P.TURN_HOLDS_PATH = os.path.join(STATE, "turn-holds.json")
P.MRTT_VERSION_PATH = os.path.join(STATE, "mrtt-version.json")
P._TURN_SUMS.clear(); P._MRTT_VER.clear()
BASE = P.MRTT_BASE                               # the shipped one ([4]); the sections below run on a base of 2.1, whatever a card raises it to
P.MRTT_BASE = "mrtt-2.1"
NODES = os.path.join(STATE, "nodes.json"); ROSTER = os.path.join(STATE, "users.json")
json.dump({"n1": {"id": "n1", "name": "n1", "links": {}, "ifaces": {},
                  "csqtt": {"m1": {"listen": "0.0.0.0:46000", "tun_addr": "10.66.70.1/24", "fork": "mrtt", "line": "mrtt"}}}},
          open(NODES, "w"))
open(ROSTER, "w").write("{}\n")
SNAPS = {}
DEPS = {"fleet": {}, "nodes_path": NODES, "roster_path": ROSTER, "stats_dir": STATS, "node_snaps": SNAPS, "node_seen": {}}
P.Handler.deps = DEPS
LOG = []
P.log = lambda lvl, msg, *a: LOG.append(msg % a if a else msg)
P._turn_bins_prune_soon = lambda owner: None      # the prune is [7]'s, called directly
def events():
    p = P.events_path(ROSTER)
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []

# ── a fake GitHub ────────────────────────────────────────────────────────────────────────────────────────────────
GH = {"latest": "v2.3", "latest_rc": 0, "rel": {}, "dl": [], "slow": None, "sha_rc": {}, "http": {}}
def make_release(x, members=None, sha=None, raw=None):
    """upstream's archive for version x: the layout of v1.3–v2.1 unless `members` ({name: bytes | ("link", target)})."""
    if members is None:
        members = {"mrtt-server-v%s/%s" % (x, n): ("%s %s" % (n, x)).encode() * 50
                   for n in ("mrtt-server-linux-amd64", "mrtt-server-linux-arm64", "mrtt-server-linux-armv7",
                             "cascade-linux-amd64", "deploy.sh", "LICENSE")}
    if raw is None:
        bio = io.BytesIO()
        with tarfile.open(fileobj=bio, mode="w:gz") as tf:
            for n, body in members.items():
                ti = tarfile.TarInfo(n)
                if isinstance(body, tuple):
                    ti.type, ti.linkname = tarfile.SYMTYPE, body[1]
                    tf.addfile(ti)
                else:
                    ti.size, ti.mode = len(body), 0o755
                    tf.addfile(ti, io.BytesIO(body))
        raw = bio.getvalue()
    GH["rel"][x] = {"tgz": raw, "sha": (sha if sha is not None else hashlib.sha256(raw).hexdigest() + "  mrtt_server-v%s.tar.gz\n" % x)}
    return members
def fake_run(args, **kw):
    if not args or args[0] != "curl":
        return subprocess.CompletedProcess(args, 1, "", "")
    url = next(a for a in args if a.startswith("https://"))
    if url.endswith("/releases/latest"):
        return subprocess.CompletedProcess(args, GH["latest_rc"], "" if GH["latest_rc"] else
                                           "https://github.com/ttrroyy/MRTT/releases/tag/" + GH["latest"], "")
    x = url.split("/download/v", 1)[1].split("/", 1)[0] if "/download/v" in url else ""
    rel = GH["rel"].get(x)
    if url.endswith(".sha256"):
        rc = GH["sha_rc"].get(x, 0 if rel else 22)
        # as curl -f -w "\n%{http_code}" says it: the body only when it is a 2xx, the code always (000 = no answer)
        code = "200" if not rc else GH["http"].get(x, "404") if rc == 22 else "000"
        return subprocess.CompletedProcess(args, rc, (rel["sha"] if rel and not rc else "") + "\n" + code, "" if not rc else "curl: (%d) failed" % rc)
    if not rel:
        return subprocess.CompletedProcess(args, 22, "", "curl: (22) 404")
    GH["dl"].append(x)
    if GH["slow"]:
        GH["slow"].wait(10)
    open(args[args.index("-o") + 1], "wb").write(rel["tgz"])
    return subprocess.CompletedProcess(args, 0, "", "")
P.subprocess.run = fake_run
def settle(secs=15):
    """The download and its Update's waiter, finished — never a fixed sleep: their atomic_writes fsync, and on a busy disk
    that outlasts any short one (a 0.5-s sleep failed 1 run in 3)."""
    end = time.time() + secs
    while time.time() < end and any(t.name in ("mrtt-mirror", "mrtt-update") and t.is_alive() for t in threading.enumerate()):
        time.sleep(0.05)
def store(tag, arch):
    return P._turn_store_path(P.MRTT_OWNER, tag, arch)
def files_in(tag):
    d = os.path.dirname(store(tag, "amd64"))
    return sorted(os.listdir(d)) if os.path.isdir(d) else []

try:
    print("[1] D1 upstream's newest")
    for tag, want in (("v2.1", "mrtt-2.1"), ("v2.1.3", "mrtt-2.1.3"), ("v2.5.0-legacy", ""), ("v2.1-beta", ""), ("2.1", ""),
                      ("vX", "")):
        GH["latest"] = tag
        check("Latest %s → %r" % (tag, want), P._mrtt_latest() == want, P._mrtt_latest())
    GH["latest_rc"] = 6
    check("no answer from GitHub → \"\" (nothing offered)", P._mrtt_latest() == "")
    GH["latest_rc"] = 0; GH["latest"] = "v2.3"
    real_run = P.subprocess.run
    def raising(*a, **k): raise OSError("no curl")
    P.subprocess.run = raising
    check("curl missing → \"\"", P._mrtt_latest() == "")
    P.subprocess.run = real_run

    print("\n[2] D1 by line, not by fork")
    lt = {f: P._turn_latest_for(f) for f in ("mrtt@mrtt", "mrtt", "csqtt@mrtt", "mrtt@2.5", "csqtt")}
    check("mrtt@mrtt, the fork alone and csqtt@mrtt take upstream's newest",
          lt["mrtt@mrtt"] == lt["mrtt"] == lt["csqtt@mrtt"] == "mrtt-2.3", lt)
    check("MRTT on 2.5's line keeps 2.5's build; csqtt 2.1 keeps ours",
          lt["mrtt@2.5"] == P._csqtt_current_version("2.5") and lt["csqtt"] == P._csqtt_current_version(), lt)
    code, r = P.api("POST", "/api/turn/check-updates", {}, {"forks": [{"id": "mrtt", "owner": "ttrroyy/MRTT"},
                                                                     {"id": "csqtt", "owner": "amurcanov/csqtt"}]}, DEPS)
    l2 = (r.get("data") or {}).get("latest") or {}
    check("Settings' update check: MRTT → upstream's newest, csqtt → our build",
          code == 200 and l2.get("mrtt") == "mrtt-2.3" and l2.get("csqtt") == P._csqtt_current_version(), (code, l2))

    print("\n[3] ordering MRTT versions")
    c = P._mrtt_ver_cmp
    check("2.10 is newer than 2.9; 2.1 = 2.1.0; 1.0-1 newer than 1.0; 3 newer than 2.10",
          c("mrtt-2.10", "mrtt-2.9") > 0 and c("mrtt-2.1", "mrtt-2.1.0") == 0 and c("mrtt-1.0-1", "mrtt-1.0") > 0
          and c("mrtt-3.0", "mrtt-2.10") > 0 and c("mrtt-2.9", "mrtt-2.10") < 0)
    check("a string that is not an MRTT version is older than every one", c("2.5.3", "mrtt-0.1") < 0 and c("", "mrtt-1.0") < 0)
    check("a node older than upstream's newest is behind", P._turn_behind("mrtt-2.1", "mrtt-2.3") and P._turn_behind("mrtt-2.9", "mrtt-2.10"))
    check("a node NEWER than upstream's Latest (a release deleted) is not offered a downgrade",
          not P._turn_behind("mrtt-2.4", "mrtt-2.3") and not P._turn_behind("mrtt-2.10", "mrtt-2.9"))
    check("other versions keep their old rule", P._turn_behind("1.2.4", "1.2.4-2") and not P._turn_behind("v3.2.0", "3.2.0"))

    print("\n[4] D2 the panel's MRTT version")
    check("the shipped MRTT_BASE is the version the rig ran last (2.6)", BASE == "mrtt-2.6", BASE)
    check("no file → MRTT_BASE", P._mrtt_version() == P.MRTT_BASE == "mrtt-2.1", P._mrtt_version())
    for body in ("{not json", '["mrtt-2.2"]', '{"version": 22}', '{"version": "2.2"}', '{"version": "mrtt-2.2; rm -rf /"}'):
        open(P.MRTT_VERSION_PATH, "w").write(body); P._MRTT_VER.clear()
        check("a file holding %s → MRTT_BASE" % body, P._mrtt_version() == P.MRTT_BASE, P._mrtt_version())
    open(P.MRTT_VERSION_PATH, "w").write('{"version": "mrtt-1.9"}'); P._MRTT_VER.clear()
    check("a stored version OLDER than MRTT_BASE (a later release raised it) → MRTT_BASE", P._mrtt_version() == P.MRTT_BASE, P._mrtt_version())
    open(P.MRTT_VERSION_PATH, "w").write('{"version": "mrtt-2.2"}'); P._MRTT_VER.clear()
    check("a stored version wins over MRTT_BASE, and is the line's current", P._mrtt_version() == "mrtt-2.2"
          and P._csqtt_current_version("mrtt") == "mrtt-2.2", P._mrtt_version())
    SNAPS["n1"] = {"csqtt_lines": ["2.1", "2.5", "mrtt"], "csqtt": [{"iface": "m1", "fork": "mrtt", "line": "mrtt", "version": "mrtt-2.1"}]}
    rep = P._csqtt_reply({}, json.load(open(NODES)), "n1", snap=SNAPS["n1"])
    v = ((rep or {}).get("m1") or {}).get("ver")
    check("the csqtt reply names it to every MRTT server", v == "mrtt-2.2", rep)
    for t in ("mrtt-1.9", "mrtt-2.1", "mrtt-2.3"):              # mirrored: 1.9 and 2.1 older, 2.3 newer than the stored 2.2
        for a in P.TURN_ARCHES:
            os.makedirs(os.path.dirname(store(t, a)), exist_ok=True); open(store(t, a), "wb").write(b"x")
            P._TURN_SUMS[P.MRTT_OWNER + "|" + t + "|" + a] = "0" * 64
    code, r = P.api("GET", "/api/csqtt/versions", {"node": ["n1"], "iface": ["m1"]}, {}, DEPS)
    vs = (r.get("data") or {}).get("versions")
    check("the Version list: the panel's version, then the older ones the mirror keeps — never a newer one",
          code == 200 and vs == ["mrtt-2.2", "mrtt-2.1", "mrtt-1.9"], (code, r))
    code, r = P.api("POST", "/api/csqtt/version", {}, {"node": "n1", "iface": "m1", "ver": "mrtt-1.9"}, DEPS)
    check("a hold on a listed older version is taken", code == 200 and P._turn_hold_get("n1", "fork:csqtt@mrtt") == "mrtt-1.9", (code, r))
    code, r = P.api("POST", "/api/csqtt/version", {}, {"node": "n1", "iface": "m1", "ver": "mrtt-2.3"}, DEPS)
    check("a hold on a version not on the list is refused", code == 400 and P._turn_hold_get("n1", "fork:csqtt@mrtt") == "mrtt-1.9", (code, r))
    shutil.rmtree(os.path.join(P.TURN_BINS_DIR, P._turn_safe(P.MRTT_OWNER), "mrtt-1.9"))
    code, r = P.api("GET", "/api/csqtt/versions", {"node": ["n1"], "iface": ["m1"]}, {}, DEPS)
    check("…and the node's hold stays on the list after the prune took its files", (r.get("data") or {}).get("versions") == ["mrtt-2.2", "mrtt-2.1", "mrtt-1.9"], r)
    shutil.rmtree(os.path.join(P.TURN_BINS_DIR, P._turn_safe(P.MRTT_OWNER)))
    P._TURN_SUMS.clear()

    print("\n[5] D3 Update")
    os.remove(P.MRTT_VERSION_PATH); P._MRTT_VER.clear()
    make_release("2.3"); GH["latest"] = "v2.3"; GH["dl"].clear()
    code, r = P.api("POST", "/api/mrtt/update", {}, {}, DEPS)
    check("mirrored, then stored: ok, the file says mrtt-2.3, the hold is untouched",
          code == 200 and (r.get("data") or {}).get("state") == "updated" and P._mrtt_version() == "mrtt-2.3"
          and json.load(open(P.MRTT_VERSION_PATH)) == {"version": "mrtt-2.3"} and P._turn_hold_get("n1", "fork:csqtt@mrtt") == "mrtt-1.9",
          (code, r))
    check("…the panel has both arches before any node is named it", P._mrtt_mirrored("mrtt-2.3"), files_in("mrtt-2.3"))
    ev = [e for e in events() if e.get("verb") == "Updating MRTT"]
    check("…an event names the version", len(ev) == 1 and ev[0].get("name") == "mrtt-2.3" and ev[0].get("kind") == "panel", events())
    code, r = P.api("POST", "/api/mrtt/update", {}, {}, DEPS)
    check("already the newest (another tab, Settings after the sheet) → ok, nothing done",
          code == 200 and (r.get("data") or {}).get("state") == "current" and len(GH["dl"]) == 1
          and len([e for e in events() if e.get("verb") == "Updating MRTT"]) == 1, (code, r, GH["dl"]))
    GH["latest_rc"] = 6
    code, r = P.api("POST", "/api/mrtt/update", {}, {}, DEPS)
    check("GitHub silent → refused as 200 ok:false (never a 5xx a front would replace), nothing stored",
          code == 200 and r.get("ok") is False and "GitHub did not answer" in json.dumps(r) and P._mrtt_version() == "mrtt-2.3", (code, r))
    GH["latest_rc"] = 0
    make_release("2.4", sha="0" * 64 + "  mrtt_server-v2.4.tar.gz\n"); GH["latest"] = "v2.4"
    code, r = P.api("POST", "/api/mrtt/update", {}, {}, DEPS)
    check("the mirror failing (checksum) → its reason, nothing stored", code == 200 and r.get("ok") is False and "does not match" in json.dumps(r)
          and P._mrtt_version() == "mrtt-2.3" and not P._mrtt_mirrored("mrtt-2.4"), (code, r))
    check("Update's wait plus the Latest lookup (≤25 s) stays under nginx's 60-s proxy_read_timeout", P.MRTT_UPDATE_WAIT_S + 25 < 60,
          P.MRTT_UPDATE_WAIT_S)
    _wait = P.MRTT_UPDATE_WAIT_S
    make_release("2.5"); GH["latest"] = "v2.5"; GH["slow"] = threading.Event(); P.MRTT_UPDATE_WAIT_S = 0.3
    code, r = P.api("POST", "/api/mrtt/update", {}, {}, DEPS)
    check("still downloading after the wait → ok \"downloading\", with a note; nothing stored yet",
          code == 200 and (r.get("data") or {}).get("state") == "downloading" and "Downloading MRTT" in json.dumps(r)
          and P._mrtt_version() == "mrtt-2.3", (code, r))
    GH["slow"].set(); settle()
    check("…and stored when it lands", P._mrtt_version() == "mrtt-2.5" and json.load(open(P.MRTT_VERSION_PATH)) == {"version": "mrtt-2.5"},
          P._mrtt_version())
    make_release("2.6", sha="0" * 64 + "  x\n"); GH["latest"] = "v2.6"; GH["slow"] = threading.Event()
    code, r = P.api("POST", "/api/mrtt/update", {}, {}, DEPS)
    code2, r2 = P.api("POST", "/api/mrtt/update", {}, {}, DEPS)   # the operator clicks again while it downloads
    GH["slow"].set(); settle()
    ev = [e for e in events() if e.get("verb") == "MRTT update failed"]
    check("a download that fails after the reply → ONE event with its reason (the second click added none), nothing stored",
          (r.get("data") or {}).get("state") == "downloading" and (r2.get("data") or {}).get("state") == "downloading"
          and P._mrtt_version() == "mrtt-2.5" and len(ev) == 1
          and ev[-1].get("name") == "mrtt-2.6" and "does not match" in ev[-1].get("detail", ""), (r, r2, ev))
    GH["slow"] = None; P.MRTT_UPDATE_WAIT_S = _wait
    check("the store only moves forward (a late landing never moves it back)", P._mrtt_store("mrtt-2.4") == "" and P._mrtt_version() == "mrtt-2.5")

    print("\n[6] D4 the mirror")
    m = make_release("3.0"); GH["dl"].clear()
    th = [threading.Thread(target=lambda: P._mrtt_mirror_wait("mrtt-3.0", 5)) for _ in range(2)]
    GH["slow"] = threading.Event(); [t.start() for t in th]; time.sleep(0.2); GH["slow"].set(); [t.join() for t in th]; GH["slow"] = None
    check("two callers at once: ONE download", GH["dl"] == ["3.0"], GH["dl"])
    ok = all(open(store("mrtt-3.0", a), "rb").read() == m["mrtt-server-v3.0/mrtt-server-linux-" + a] for a in P.TURN_ARCHES)
    check("both arches from it, byte for byte; nothing else extracted; no archive or temp file left",
          ok and files_in("mrtt-3.0") == ["server-linux-amd64", "server-linux-arm64"], files_in("mrtt-3.0"))
    check("…their sums recorded: the rollback menu lists the version",
          [t["tag"] for t in P.turn_available_tags(P.MRTT_OWNER) if t["tag"] == "mrtt-3.0"] == ["mrtt-3.0"]
          and json.load(open(P.TURN_SUMS_PATH)).get(P.MRTT_OWNER + "|mrtt-3.0|arm64")
          == hashlib.sha256(m["mrtt-server-v3.0/mrtt-server-linux-arm64"]).hexdigest(), P._TURN_SUMS)
    check("a second ask is answered from the store (no download)", P._mrtt_mirror_wait("mrtt-3.0", 1) == "" and GH["dl"] == ["3.0"])
    sha = P.turn_sum(P.MRTT_OWNER, "mrtt-3.0", "amd64", need_file=True)
    check("turn_sum serves its hash", sha == hashlib.sha256(m["mrtt-server-v3.0/mrtt-server-linux-amd64"]).hexdigest(), sha)
    def refused(x, why, **kw):
        make_release(x, **kw)
        e = P._mrtt_mirror_wait("mrtt-" + x, 5)
        check("%s → not mirrored, said (%s)" % (why, e[:70]), e and not P._mrtt_mirrored("mrtt-" + x)
              and not [f for f in files_in("mrtt-" + x) if f.startswith("server-linux-")], (e, files_in("mrtt-" + x)))
        return e
    e = refused("3.1", "a checksum mismatch", sha="ab" * 32 + "  mrtt_server-v3.1.tar.gz\n")
    check("…named as one", "does not match" in e, e)
    GH["rel"].pop("3.2", None); GH["sha_rc"]["3.2"] = 22
    e = P._mrtt_mirror_wait("mrtt-3.2", 5)
    check("no .sha256 (or no release) → not mirrored, said as removed", "removed" in e and "sha256" in e and not P._mrtt_mirrored("mrtt-3.2"), e)
    e = refused("3.3", "a missing member", members={"mrtt-server-v3.3/mrtt-server-linux-amd64": b"a" * 100})
    check("…naming it", "mrtt-server-linux-arm64" in e, e)
    e = refused("3.4", "a member that is a link", members={"mrtt-server-v3.4/mrtt-server-linux-amd64": ("link", "/etc/passwd"),
                                                             "mrtt-server-v3.4/mrtt-server-linux-arm64": b"b" * 100})
    check("…passed over as not a program (never followed)", "holds no mrtt-server-v3.4/mrtt-server-linux-amd64" in e, e)
    refused("3.5", "members only reached through ../", members={"mrtt-server-v3.5/../mrtt-server-linux-amd64": b"a" * 100,
                                                                 "x/../mrtt-server-v3.5/mrtt-server-linux-arm64": b"b" * 100})
    check("…and nothing of them landed outside the store", not os.path.exists(os.path.join(P.TURN_BINS_DIR, P._turn_safe(P.MRTT_OWNER), "mrtt-server-linux-amd64")))
    P.MRTT_ARCHIVE_MAX = 100                # the test archive is a few hundred bytes compressed
    refused("3.6", "an archive over its cap")
    P.MRTT_ARCHIVE_MAX = 200 << 20; P.MRTT_MEMBER_MAX = 1000
    e = refused("3.7", "a member over its cap", members={"mrtt-server-v3.7/mrtt-server-linux-amd64": b"a" * 5000,
                                                         "mrtt-server-v3.7/mrtt-server-linux-arm64": b"b" * 100})
    P.MRTT_MEMBER_MAX = 100 << 20; P.MRTT_UNPACKED_MAX = 64 * 1024
    e = refused("3.8", "an archive that unpacks past the stop", members={"mrtt-server-v3.8/padding": b"\0" * (512 * 1024),
                                                                         "mrtt-server-v3.8/mrtt-server-linux-amd64": b"a" * 100,
                                                                         "mrtt-server-v3.8/mrtt-server-linux-arm64": b"b" * 100})
    check("…said as the stop", "unpacks to more than" in e, e)
    P.MRTT_UNPACKED_MAX = 1 << 30
    check("no archive or temp file is left by any of them", not [f for d in os.listdir(os.path.join(P.TURN_BINS_DIR, P._turn_safe(P.MRTT_OWNER)))
                                                               for f in os.listdir(os.path.join(P.TURN_BINS_DIR, P._turn_safe(P.MRTT_OWNER), d))
                                                               if ".dl." in f])
    check("a tag that is not an MRTT version is never fetched", P._mrtt_mirror_wait("v3.0", 1) and P._mrtt_mirror_wait("mrtt-../x", 1)
          and GH["dl"][-1] != "../x")

    print("\n[7] D4 the mirror keys")
    class Door:
        def __init__(s): s.sent, s.code, s.hdr, s.wfile = None, None, {}, io.BytesIO()
        def _node_token(s): return ("n1", {}, None)
        def _node_sig_ok(s, n, b): return True
        def _send(s, code, obj): s.code, s.sent = code, obj
        def send_response(s, c): s.code = c
        def send_header(s, k, v): s.hdr[k] = v
        def end_headers(s): pass
    from urllib.parse import urlparse
    d = Door(); P.Handler._node_turn_binary(d, urlparse("/api/node/turn-binary?owner=amurcanov%2Fcsqtt&tag=mrtt-3.0&arch=arm64"))
    check("the node door: a csqtt request for mrtt-3.0 is served from upstream's key",
          d.code == 200 and d.wfile.getvalue() == m["mrtt-server-v3.0/mrtt-server-linux-arm64"]
          and d.hdr.get("X-Turn-Sha256") == hashlib.sha256(m["mrtt-server-v3.0/mrtt-server-linux-arm64"]).hexdigest(), (d.code, d.sent))
    ASK = []
    real_sum = P.turn_sum
    P.turn_sum = lambda owner, tag, arch, need_file=False: ASK.append((owner, tag)) or ""
    P.Handler._node_turn_binary(Door(), urlparse("/api/node/turn-binary?owner=amurcanov%2Fcsqtt&tag=2.5.3&arch=amd64"))
    P.turn_sum = real_sum
    check("…and 2.5.3 from ours", ASK == [("amurcanov/csqtt", "2.5.3")], ASK)
    json.dump({"csqtt": [{"iface": "m1", "fork": "mrtt", "line": "mrtt", "version": "mrtt-1.8"},
                         {"iface": "c1", "fork": "csqtt", "line": "2.5", "version": "2.5.3"}]}, open(os.path.join(STATS, "stats-n1.json"), "w"))
    json.dump({"n2|fork:csqtt@mrtt": {"tag": "mrtt-1.7"}}, open(P.TURN_HOLDS_PATH, "w"))
    need = P._turn_bins_needed()
    check("the prune keeps under upstream's key: the panel's version, what a node runs, what one holds",
          {"mrtt-2.5", "mrtt-1.8", "mrtt-1.7"} <= need.get(P.MRTT_OWNER, set()) and "mrtt-1.8" not in need.get(P.CSQTT_MIRROR_OWNER, set())
          and "2.5.3" in need.get(P.CSQTT_MIRROR_OWNER, set()), need)
    base = os.path.join(P.TURN_BINS_DIR, P._turn_safe(P.MRTT_OWNER))
    shutil.rmtree(base)
    now = time.time()
    for i, t in enumerate(["mrtt-1.1", "mrtt-1.2", "mrtt-1.3", "mrtt-1.7", "mrtt-1.8", "mrtt-2.0", "mrtt-2.1", "mrtt-2.2", "mrtt-2.5"]):
        f = store(t, "amd64"); os.makedirs(os.path.dirname(f)); open(f, "wb").write(b"x")
        os.utime(f, (now - 7200 * (10 - i),) * 2); os.utime(os.path.dirname(f), (now - 7200 * (10 - i),) * 2)
    P._turn_bins_prune(P.MRTT_OWNER)
    left = sorted(os.listdir(base))
    check("the prune of upstream's key: the newest 5 by landing, and what is needed however old (1.7 held)",
          left == ["mrtt-1.7", "mrtt-1.8", "mrtt-2.0", "mrtt-2.1", "mrtt-2.2", "mrtt-2.5"], left)

    print("\n[8] D7 Device access")
    k = P.keyless_share_capable
    P.MRTT_BASE = BASE
    check("2.1, the shipped MRTT_BASE and every newer MRTT version vouch on raw, under either csqtt fork",
          k("mrtt", "raw", "mrtt-2.1") and k("mrtt", "raw", BASE) and k("mrtt", "raw", "mrtt-2.2") and k("mrtt", "raw", "mrtt-10.0") and k("csqtt", "raw", "mrtt-2.3"))
    check("an older MRTT version does not, nor any on wg, nor under a WDTT fork",
          not k("mrtt", "raw", "mrtt-2.0") and not k("mrtt", "raw", "mrtt-1.9") and not k("mrtt", "wg", "mrtt-2.2")
          and not k("qwdtt", "raw", "mrtt-2.2"))

    print("\n[9] the author removed the panel's own version")
    P.MRTT_BASE = "mrtt-2.1"
    os.makedirs(P.TURN_BINS_DIR, exist_ok=True)
    def fresh(latest, stored="", rel=()):
        """A panel that never had MRTT: no version file (or one), an empty mirror, no holds; upstream holds `rel` alone."""
        settle()
        shutil.rmtree(os.path.join(P.TURN_BINS_DIR, P._turn_safe(P.MRTT_OWNER)), ignore_errors=True)
        P._TURN_SUMS.clear(); P._MRTT_VER.clear(); GH["rel"].clear(); GH["sha_rc"].clear(); GH["http"].clear(); GH["dl"].clear()
        for f in (P.MRTT_VERSION_PATH, P.TURN_HOLDS_PATH):
            if os.path.exists(f): os.remove(f)
        if stored: open(P.MRTT_VERSION_PATH, "w").write(json.dumps({"version": stored}))
        for x in rel: make_release(x)
        GH["latest"], GH["latest_rc"] = latest, 0
    def ask(tag):                                  # a node asks its panel for the program, as every first install does
        d = Door(); P.Handler._node_turn_binary(d, urlparse("/api/node/turn-binary?owner=amurcanov%2Fcsqtt&tag=" + tag + "&arch=amd64"))
        settle(); return d.code
    ups = lambda: [e.get("name") for e in events() if e.get("verb") == "Updating MRTT"]
    fresh("v2.6", rel=["2.6"]); n0 = len(ups())
    c1 = ask("mrtt-2.1")
    check("a node asks for the removed 2.1: his newest, 2.6, is mirrored and becomes the panel's version, by itself",
          c1 == 404 and P._mrtt_version() == "mrtt-2.6" and P._mrtt_mirrored("mrtt-2.6")
          and json.load(open(P.MRTT_VERSION_PATH)) == {"version": "mrtt-2.6"}, (c1, P._mrtt_version(), LOG[-3:]))
    check("…one event says so, and the log says why", ups()[n0:] == ["mrtt-2.6"] and any("mrtt-2.1 was removed by its author" in l for l in LOG), (ups(), LOG[-4:]))
    v = ((P._csqtt_reply({}, json.load(open(NODES)), "n1", snap={"csqtt_lines": ["2.1", "2.5", "mrtt"], "csqtt": []}) or {}).get("m1") or {}).get("ver")
    check("…the node's next sync names it, and its ask is served", v == "mrtt-2.6" and ask("mrtt-2.6") == 200, v)
    for code in ("429", "503"):
        fresh("v2.6", rel=["2.6"]); GH["sha_rc"]["2.1"] = 22; GH["http"]["2.1"] = code
        ask("mrtt-2.1")
        check("HTTP %s is not a removal: nothing moves" % code, P._mrtt_version() == "mrtt-2.1" and not GH["dl"], (P._mrtt_version(), GH["dl"]))
    fresh("v2.6", rel=["2.6"]); GH["sha_rc"]["2.1"] = 6
    ask("mrtt-2.1")
    check("no answer from GitHub is not a removal", P._mrtt_version() == "mrtt-2.1" and not GH["dl"], P._mrtt_version())
    fresh("v2.6", rel=["2.6"]); GH["latest_rc"] = 6
    ask("mrtt-2.1")
    check("removed, and the newest not known: nothing moves", P._mrtt_version() == "mrtt-2.1" and not GH["dl"], P._mrtt_version())
    fresh("v2.6", stored="mrtt-2.8", rel=["2.6"])
    ask("mrtt-2.8")
    check("removed, and his newest is OLDER: not taken, not even downloaded", P._mrtt_version() == "mrtt-2.8" and not GH["dl"], (P._mrtt_version(), GH["dl"]))
    fresh("v2.6"); make_release("2.6", sha="ab" * 32 + "  mrtt_server-v2.6.tar.gz\n")
    ask("mrtt-2.1")
    check("removed, and his newest fails its checksum: not stored", P._mrtt_version() == "mrtt-2.1" and GH["dl"] == ["2.6"], (P._mrtt_version(), GH["dl"]))
    fresh("v2.9", stored="mrtt-2.6", rel=["2.6", "2.9"])
    ask("mrtt-2.2")
    check("a removed version only a hold names moves nothing", P._mrtt_version() == "mrtt-2.6" and not GH["dl"], (P._mrtt_version(), GH["dl"]))
    row = lambda v: {"csqtt": [{"iface": "m1", "fork": "mrtt", "line": "mrtt", "version": v}, {"iface": "c1", "line": "2.5", "version": "2.6.0"}]}
    t = P._csqtt_target
    check("a node that runs a newer MRTT than the panel's is named what it runs; an older or odd one, the panel's",
          t(row("mrtt-2.9"), "mrtt", "") == "mrtt-2.9" and t(row("mrtt-2.1"), "mrtt", "") == "mrtt-2.6"
          and t(row(""), "mrtt", "") == t(row("9.9"), "mrtt", "") == t({}, "mrtt", "") == t(None, "mrtt", "") == "mrtt-2.6",
          [t(row(x), "mrtt", "") for x in ("mrtt-2.9", "mrtt-2.1", "", "9.9")])
    check("…its hold before both", t(row("mrtt-2.9"), "mrtt", "mrtt-2.1") == "mrtt-2.1")
finally:
    shutil.rmtree(TMP, ignore_errors=True)

print()
if FAILS:
    print("FAIL (%d): %s" % (len(FAILS), "; ".join(FAILS)))
    sys.exit(1)
print("ALL PASS" + (" — but plant %r was planted and should have gone RED" % PLANT if PLANT else ""))
sys.exit(2 if PLANT else 0)
