#!/usr/bin/env python3
"""Self-test — uninstall's closing SUMMARY lists under "Kept" the data a run keeps for a re-install (1.8.12 card
item27-backlog; D7's real runs on alb-onyx, 2026-11-30; review F1–F5).

An unattended run keeps /var/lib/swg-panel + /etc/swg-panel (its default answer) and a csqtt server's password store,
each said once where it is decided, ~100 lines above the SUMMARY — whose "Kept" named only the journals, so a reader of
the summary alone (an app run's log tail) took the box for clean. Each site that keeps DATA adds its own line to
KEPT_DATA beside its own "Kept" line; the SUMMARY prints it under "Kept". Not DID_KEEP: that list is also read as
"something of swg's is still here" (_swg_left judges a dry run by it — review F1).

Every site below RUNS, as shipped, with stubs for the system and its paths in a sandbox:
  [1] rm_csqtt and rm_wdtt: a kept store is listed; a deleted one is not; a store that is not there is neither kept nor
      said (F4); DID_KEEP stays empty (F1)
  [2] apply_full_data_fate (Docker): CASE 1 keeps swg's Docker data — named by what it holds, never "the panel's" (F3);
      CASE 2 keeps the peers live (F2); CASE 3 keeps nothing
  [3] rm_panel's keep branch: the panel's data, named; nothing when neither dir is there
  [4] rm_leftovers' convert leftovers and the recovery archives: kept → listed, deleted → not
  [5] KEPT_DATA's life: set empty with DID_KEEP before the component loop; _swg_left's dry-run judgement ignores it;
      the SUMMARY prints DID_KEEP then KEPT_DATA under one "Kept"

Run: python3 tests/uninstall_summary_kept_selftest.py      (0 = pass)
     --perturb   each change taken back out must turn ITS OWN check red ("N plants, N caught")
"""
import os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PATH = os.environ.get("SWG_USK_UNINST") or os.path.join(ROOT, "uninstall.sh")
SRC = open(PATH, encoding="utf-8").read()

C1C = "[1] rm_csqtt: a kept store is listed, a deleted one not, a missing one neither kept nor said; DID_KEEP untouched"
C1W = "[1] rm_wdtt: the same"
C2 = "[2] apply_full_data_fate: CASE 1 lists swg's Docker data (named by what it holds), CASE 2 what stays live — WDTT and csqtt credentials named, nothing when nothing is there — CASE 3 nothing"
C3 = "[3] rm_panel: the kept panel data is listed, named; nothing when neither dir is there"
C4O = "[4] a convert's leftover server state: kept → listed, deleted → not"
C4A = "[4] the recovery archives: kept → listed, deleted → not"
C5I = "[5] KEPT_DATA is set empty with DID_KEEP, before the component loop"
C5S = "[5] _swg_left's dry-run judgement reads the kept components, never the kept data"
C5P = "[5] the SUMMARY prints DID_KEEP then KEPT_DATA under one \"Kept\""

PLANTS = [
    ("csqtt-line", '''    KEPT_DATA+=("$CSQTT_DIR/$iface — a csqtt server's password store")\n''', "", C1C),
    ("csqtt-guard", '''  elif [ -d "$CSQTT_DIR/$iface" ]; then   # none there: nothing kept, nothing said (as rm_wdtt)''', "  else", C1C),
    ("csqtt-didkeep", '''    KEPT_DATA+=("$CSQTT_DIR/$iface''', '''    DID_KEEP+=("$CSQTT_DIR/$iface''', C1C),
    ("wdtt-line", '''    KEPT_DATA+=("$WDTT_DIR/$iface — a WDTT server's identity + passwords")\n''', "", C1W),
    ("wdtt-guard", '''  elif [ -d "$WDTT_DIR/$iface" ]; then   # none there (a failed install, a hand deletion): nothing kept, nothing said''', "  else", C1W),
    ("docker-case1", '''; KEPT_DATA+=("swg's Docker data — $DOCKER_DIR/data$_env")''', "", C2),
    ("docker-label", '''KEPT_DATA+=("swg's Docker data — ''', '''KEPT_DATA+=("the Docker panel's data — ''', C2),
    ("docker-case2", '''    [ -n "$_what" ] && KEPT_DATA+=("$DOCKER_DIR/data/node-confs + node ($_what) — live")\n''', "", C2),
    ("docker-creds", '''    [ -d "$DOCKER_DIR/data/node/wdtt" ] && _what="${_what:+$_what, }WDTT identities + passwords"\n''', "", C2),
    ("docker-none", '''    [ -n "$_what" ] && KEPT_DATA+=''', '''    KEPT_DATA+=''', C2),
    ("panel", '''\n                         KEPT_DATA+=("the panel's data — $_kept"); }''', "; }", C3),
    ("orphan", '''; KEPT_DATA+=("$_sd — a server's state a convert left")''', "", C4O),
    ("archives", '''    KEPT_DATA+=("$_na recovery archive(s) — node token + interface keys"); fi''', "    fi", C4A),
    ("init", "\nKEPT_DATA=()\n", "\n", C5I),
    ("swg-left", '''if $DRYRUN; then [ "${#DID_KEEP[@]}" -gt 0 ]; return; fi''',
     '''if $DRYRUN; then [ $(( ${#DID_KEEP[@]} + ${#KEPT_DATA[@]} )) -gt 0 ]; return; fi''', C5S),
    ("summary", ''' ${KEPT_DATA[@]+"${KEPT_DATA[@]}"}; do echo''', "; do echo", C5P),
]

if "--perturb" in sys.argv:
    bad = 0
    for name, old, new, must in PLANTS:
        if SRC.count(old) != 1:
            print("  %-14s STALE ANCHOR (%d) — this plant would plant nothing" % (name, SRC.count(old))); bad += 1; continue
        d = tempfile.mkdtemp(prefix="usk-plant-")
        f = os.path.join(d, "uninstall.sh")
        open(f, "w", encoding="utf-8").write(SRC.replace(old, new))
        r = subprocess.run([sys.executable, __file__], env=dict(os.environ, SWG_USK_UNINST=f), capture_output=True, text=True, timeout=180)
        shutil.rmtree(d, ignore_errors=True)
        red = ("FAIL " + must) in r.stdout and r.returncode != 0
        print("  %-14s %s" % (name, "caught" if red else ("CRASHED" if "Traceback" in r.stderr else "NOT CAUGHT")))
        bad += not red
    print("%d plants, %d caught" % (len(PLANTS), len(PLANTS) - bad))
    sys.exit(1 if bad else 0)

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS " if ok else "  FAIL ") + name + (("  — " + str(detail)[:1500]) if detail and not ok else ""), flush=True)
    if not ok:
        FAILS.append(name)


def lift(name):
    m = re.search(r"^%s\(\)\{.*?^\}\n" % re.escape(name), SRC, re.S | re.M)
    return m.group(0) if m else ""


def between(a, b):
    """The source from a to b (b included) — or '' when either is gone (the check then fails, never crashes)."""
    i = SRC.find(a)
    j = SRC.find(b, i + 1) if i >= 0 else -1
    return SRC[i:j + len(b)] if i >= 0 and j >= 0 else ""


SB = tempfile.mkdtemp(prefix="usk-")
STUBS = r'''
set -uo pipefail
DRYRUN=false; SD="%(sb)s/units"; CSQTT_DIR="%(sb)s/csqtt"; WDTT_DIR="%(sb)s/wdtt"; DOCKER_DIR="%(sb)s/docker"
info(){ echo "INFO $*"; }; ok(){ echo "OK $*"; }; warn(){ echo "WARN $*"; }; run(){ echo "RUN $*"; }; rmrf(){ echo "RMRF $*"; }
b(){ printf '%%s' "$*"; }; c(){ :; }
_rm_egress_rules(){ :; }; rec_paths(){ :; }; ip(){ :; }; docker_running(){ return 1; }; _seal_archive(){ :; }; _seal_archives(){ :; }
ask_yn(){ local v="$3"; [ -n "${!v:-}" ] || printf -v "$v" '%%s' "$2"; }
DID_KEEP=(); KEPT_DATA=()
''' % {"sb": SB}
TAIL = '\nprintf "KEEP=%s\\n" "${DID_KEEP[@]-}"; printf "DATA=%s\\n" "${KEPT_DATA[@]-}"\n'


def bash(body, **env):
    r = subprocess.run(["bash", "-c", STUBS + body + TAIL], env=dict(os.environ, **{k: str(v) for k, v in env.items()}),
                       capture_output=True, text=True, timeout=60)
    keep = [l[5:] for l in r.stdout.splitlines() if l.startswith("KEEP=") and l[5:]]
    data = [l[5:] for l in r.stdout.splitlines() if l.startswith("DATA=") and l[5:]]
    return r.returncode, keep, data, r.stdout + r.stderr


def fresh(*dirs):
    shutil.rmtree(SB, ignore_errors=True)
    for d in dirs:
        os.makedirs(os.path.join(SB, d), exist_ok=True)


# ── [1] the fork servers' stores ─────────────────────────────────────────────────────────────────────────────────────
print("[1] rm_csqtt and rm_wdtt, run as shipped")
for name, fn, kind, var, label, must in (("csqtt", "rm_csqtt", "csqtt", "CSQTT_DATA_DEL", "a csqtt server's password store", C1C),
                                          ("wdtt", "rm_wdtt", "wdtt", "WDTT_DATA_DEL", "a WDTT server's identity + passwords", C1W)):
    FN = lift(fn)
    store = os.path.join(SB, kind, "c1")
    seen = {}
    for case, answer, there in (("kept", "no", True), ("deleted", "yes", True), ("missing", "no", False)):
        fresh("units", *((kind + "/c1",) if there else ()))
        unit = os.path.join(SB, "units", "swg-%s-c1.service" % kind)
        open(unit, "w").write("[Unit]\nDescription=swg-%s (fork) c1\n" % kind)
        rc, keep, data, out = bash(FN + 'rm_%s "%s"\n' % (kind, unit), **{var: answer})
        if case == "kept":
            seen[case] = rc == 0 and data == ["%s — %s" % (store, label)] and keep == [] and ("OK Kept " + store) in out
        elif case == "deleted":
            seen[case] = rc == 0 and data == [] and keep == [] and ("RMRF " + store) in out
        else:
            seen[case] = rc == 0 and data == [] and keep == [] and "Kept " + store not in out
        if not seen[case]:
            seen[case + " out"] = out[-600:]
    check(must, bool(FN) and all(v is True for k, v in seen.items() if not k.endswith(" out")), seen)

# ── [2] Docker ───────────────────────────────────────────────────────────────────────────────────────────────────────
print("\n[2] apply_full_data_fate, run as shipped")
FN = lift("apply_full_data_fate")
seen = {}
for case, dele, confs, dirs in (("CASE 1", "no", "no", ("docker/data/node-confs", "docker/data/node")),
                               ("CASE 2", "yes", "yes", ("docker/data/node-confs", "docker/data/node/wdtt")),
                               ("CASE 2, nothing of a node's", "yes", "yes", ("docker/data/lib",)),
                               ("CASE 3", "yes", "no", ("docker/data/node-confs", "docker/data/node"))):
    fresh(*dirs)
    open(os.path.join(SB, "docker", ".env"), "w").write("NODE_TOKEN=abc\n")
    rc, keep, data, out = bash(FN + "apply_full_data_fate\n", DOCKER_DATA_DEL=dele, DOCKER_KEEP_CONFS=confs)
    seen[case] = (rc, keep, data)
d = os.path.join(SB, "docker")
want = {"CASE 1": ["swg's Docker data — " + d + "/data + .env (node token)"],   # a node-only box: no "panel" in it (F3)
        "CASE 2": [d + "/data/node-confs + node (peers, turn-proxies, WDTT identities + passwords) — live"],   # F7: the credentials named
        "CASE 2, nothing of a node's": [], "CASE 3": []}                                                       # F6: nothing there, nothing listed
ok2 = bool(FN) and all(seen[c][0] == 0 and seen[c][1] == [] and seen[c][2] == want[c] for c in want)
check(C2, ok2, seen)

# ── [3] rm_panel's keep branch ───────────────────────────────────────────────────────────────────────────────────────
print("\n[3] rm_panel's keep branch, run as shipped")
SPAN = between('    _kept=""; [ -d /var/lib/swg-panel ]', "\n  fi\n")
SPAN = SPAN[:SPAN.rfind("\n  fi\n")] if SPAN else ""
SPAN = SPAN.replace("/var/lib/swg-panel", SB + "/lib").replace("/etc/swg-panel", SB + "/etc")
fresh("lib", "etc")
rc, keep, data, out = bash(SPAN + "\n")
both = data == ["the panel's data — %s/lib (users, peers, nodes, the nightly backups) and %s/etc (its login, certificate and address)" % (SB, SB)] and keep == []
fresh()
rc2, keep2, data2, out2 = bash(SPAN + "\n")
check(C3, bool(SPAN) and rc == 0 and both and rc2 == 0 and data2 == [], (data, data2, out[-300:]))

# ── [4] a convert's leftovers, the recovery archives ─────────────────────────────────────────────────────────────────
print("\n[4] the convert leftovers and the recovery archives, run as shipped")
LOOP = between("  for _sd in $(_fork_orphans); do", "; fi; done")
seen = {}
for answer in ("no", "yes"):
    fresh("csqtt/old1")
    rc, keep, data, out = bash('_fork_orphans(){ echo "%s/csqtt/old1"; }\n' % SB + LOOP + "\n", CSQTT_DATA_DEL=answer)
    seen[answer] = (rc, data)
check(C4O, bool(LOOP) and seen["no"] == (0, [SB + "/csqtt/old1 — a server's state a convert left"]) and seen["yes"] == (0, []), seen)
ARCH = between('if [ -n "$(_archives)" ]; then\n  _na=', "\nfi\n")
seen = {}
for answer in ("no", "yes"):
    fresh()
    rc, keep, data, out = bash('_archives(){ printf "%%s\\n" "%s/a1" "%s/a2"; }\nRUN_ARCHIVES=""\n' % (SB, SB) + ARCH, ARCHIVES_DEL=answer)
    seen[answer] = (rc, data)
check(C4A, bool(ARCH) and seen["no"] == (0, ["2 recovery archive(s) — node token + interface keys"]) and seen["yes"] == (0, []), seen)

# ── [5] KEPT_DATA's life ─────────────────────────────────────────────────────────────────────────────────────────────
print("\n[5] KEPT_DATA's life, as shipped")
i = SRC.find("DID_REMOVE=(); DID_KEEP=(); NOT_DONE=()")
k = SRC.find("\nKEPT_DATA=()\n", i)
j = SRC.find('then "${CFN[$i]}" "${CARG[$i]}"')
check(C5I, 0 < i < k < j, (i, k, j))
SL = lift("_swg_left")
seen = {}
for name, arrays in (("data only", 'KEPT_DATA=("x")'), ("a component", 'DID_KEEP=("swg-panel")')):
    rc, keep, data, out = bash(SL + "DRYRUN=true; %s\n_swg_left && echo LEFT=yes || echo LEFT=no\n" % arrays)
    seen[name] = "LEFT=yes" in out
check(C5S, bool(SL) and seen == {"data only": False, "a component": True}, seen)
SUM = between('if [ "${#DID_REMOVE[@]}" -gt 0 ]; then echo "  $(b Removed):"', "; done; fi\n# The list that has to exist")
SUM = SUM[:SUM.rfind("\n# The list")] if SUM else ""
outs = {}
for name, arrays in (("both", 'DID_REMOVE=("p"); DID_KEEP=("k1"); KEPT_DATA=("d1")'), ("data only", 'DID_REMOVE=(); KEPT_DATA=("d1")'),
                     ("none", 'DID_REMOVE=("p")')):
    rc, keep, data, out = bash(arrays + "\n" + SUM + "\n")
    outs[name] = [l.strip() for l in out.splitlines() if not l.startswith(("KEEP=", "DATA="))]
check(C5P, bool(SUM) and outs["both"][-3:] == ["Kept:", "• k1", "• d1"] and outs["data only"][-2:] == ["Kept:", "• d1"]
      and "Kept:" not in outs["none"], outs)

shutil.rmtree(SB, ignore_errors=True)
print("\n" + ("ALL PASS" if not FAILS else "FAILED: %d\n  " % len(FAILS) + "\n  ".join(FAILS)))
sys.exit(1 if FAILS else 0)
